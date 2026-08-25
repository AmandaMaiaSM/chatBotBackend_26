"""Atendimento: recupera trechos relevantes (de uma coleção ou de todas, se o
assunto não for informado), monta o prompt e chama o LLM. Devolve resposta +
fontes citadas.

Quatro desfechos possíveis:
1. Pergunta sobre a própria conversa (ex.: "resume o que a gente conversou") —
   responde com base no `historico` recebido, sem busca vetorial.
2. Esclarecimento — mensagem vaga (sem retrieval) ou pergunta que se encaixa em
   mais de uma coleção quando nenhum assunto foi escolhido (sem chamar o LLM).
3. Recusa — o LLM não achou a resposta nos trechos recuperados.
4. Resposta — citando só os trechos que o próprio modelo marcou como usados.
"""
from sqlmodel import Session

from gestao import colecoes as colecoes_gestao
from rag import conversa, reescrita, vectorstore
from rag.embeddings import obter_embed_model
from rag.llm import obter_llm, remover_raciocinio_interno
from rag.prompts import (
    FRASE_RECUSA,
    SYSTEM_PROMPT,
    SYSTEM_PROMPT_CONVERSA,
    extrair_fontes,
    extrair_fontes_citadas,
    extrair_indices_citados,
    montar_prompt_conversa,
    montar_prompt_usuario,
    remover_marcadores_citacao,
)
from schemas import TurnoHistorico
import config


def _recuperar_por_colecao(session: Session, pergunta: str, assunto: str | None) -> dict[str, list]:
    todas_colecoes = colecoes_gestao.listar_colecoes(session)
    alvo = [c for c in todas_colecoes if c["nome"] == assunto] if assunto else todas_colecoes

    embed_model = obter_embed_model()
    por_colecao: dict[str, list] = {}
    for colecao in alvo:
        try:
            index = vectorstore.obter_index(colecao["id"], embed_model)
            retriever = index.as_retriever(similarity_top_k=config.TOP_K)
            por_colecao[colecao["nome"]] = retriever.retrieve(pergunta)
        except Exception:
            # coleção sem documentos indexados ainda, ou índice vazio — ignora e segue
            continue
    return por_colecao


def _mesclar_top_k(por_colecao: dict[str, list]) -> list:
    todos = [r for trechos in por_colecao.values() for r in trechos]
    relevantes = [r for r in todos if (r.score or 0.0) >= config.SCORE_MINIMO]
    relevantes.sort(key=lambda r: r.score or 0.0, reverse=True)
    return relevantes[: config.TOP_K]


def _melhor_score_por_colecao(por_colecao: dict[str, list]) -> dict[str, float]:
    return {
        nome: max((r.score or 0.0) for r in trechos)
        for nome, trechos in por_colecao.items()
        if trechos
    }


def _detectar_colecoes_candidatas(por_colecao: dict[str, list]) -> list[str]:
    candidatas = {
        nome: score
        for nome, score in _melhor_score_por_colecao(por_colecao).items()
        if score >= config.SCORE_MINIMO
    }
    if len(candidatas) < 2:
        return []

    ranking = sorted(candidatas.items(), key=lambda kv: kv[1], reverse=True)
    topo = ranking[0][1]
    empatadas = [nome for nome, score in ranking if (topo - score) <= config.MARGEM_EMPATE_COLECOES]
    return empatadas if len(empatadas) >= 2 else []


def _responder_sobre_conversa(historico: list[TurnoHistorico], pergunta: str) -> dict:
    llm = obter_llm()
    prompt_usuario = montar_prompt_conversa(historico, pergunta)
    resposta_bruta = llm.complete(f"{SYSTEM_PROMPT_CONVERSA}\n\n{prompt_usuario}").text
    resposta = remover_raciocinio_interno(resposta_bruta)
    return {"resposta": resposta, "fontes": [], "tipo": "resposta"}


def responder(
    session: Session,
    pergunta: str,
    assunto: str | None = None,
    historico: list[TurnoHistorico] | None = None,
) -> dict:
    # Saudação/agradecimento são checados sempre na mensagem crua, mesmo no
    # meio de uma conversa — não precisam consultar a base nem chamar o LLM.
    categoria = conversa.classificar_conversa(pergunta)
    if categoria == "saudacao":
        return {"resposta": conversa.saudacao_por_horario(), "fontes": [], "tipo": "resposta"}
    if categoria == "agradecimento":
        return {"resposta": conversa.mensagem_agradecimento(), "fontes": [], "tipo": "resposta"}
    if categoria == "pergunta_sobre_conversa":
        return _responder_sobre_conversa(historico or [], pergunta)

    llm = obter_llm()

    # Sem histórico, `reformular_pergunta` devolve a pergunta como veio — o
    # comportamento abaixo (vaga/busca/prompt) fica idêntico ao que já
    # existia. Com histórico, uma pergunta de acompanhamento ("não entendi",
    # "e isso?") vira uma pergunta autônoma antes de qualquer outra checagem —
    # por isso o filtro de "vaga" roda depois, sobre a pergunta já reescrita.
    pergunta_efetiva = reescrita.reformular_pergunta(llm, historico or [], pergunta)

    if conversa.classificar_conversa(pergunta_efetiva) == "vaga":
        assuntos = [c["nome"] for c in colecoes_gestao.listar_colecoes(session)]
        return {
            "resposta": conversa.mensagem_pergunta_vaga(assuntos),
            "fontes": [],
            "tipo": "esclarecimento",
        }

    por_colecao = _recuperar_por_colecao(session, pergunta_efetiva, assunto)

    # Sem assunto escolhido, checar se a pergunta se encaixa em mais de uma
    # coleção antes de misturar tudo numa lista só (aí a proveniência se perde).
    if assunto is None:
        candidatas = _detectar_colecoes_candidatas(por_colecao)
        if candidatas:
            return {
                "resposta": conversa.mensagem_pergunta_ambigua(candidatas),
                "fontes": [],
                "tipo": "esclarecimento",
            }

    trechos = _mesclar_top_k(por_colecao)

    prompt_usuario = montar_prompt_usuario(pergunta_efetiva, trechos)
    resposta_bruta = llm.complete(f"{SYSTEM_PROMPT}\n\n{prompt_usuario}").text
    resposta_sem_think = remover_raciocinio_interno(resposta_bruta)

    recusou = FRASE_RECUSA in resposta_sem_think
    indices_citados = [] if recusou else extrair_indices_citados(resposta_sem_think, len(trechos))
    resposta = remover_marcadores_citacao(resposta_sem_think)

    if recusou:
        fontes = []
        tipo = "recusa"
    elif indices_citados:
        fontes = extrair_fontes_citadas(trechos, indices_citados)
        tipo = "resposta"
    elif trechos:
        # Fallback: o modelo não recusou mas também não marcou nenhuma fonte
        # válida — evita ficar sem fonte nenhuma por falha de formatação.
        fontes = extrair_fontes(trechos)
        tipo = "resposta"
    else:
        fontes = []
        tipo = "resposta"

    return {"resposta": resposta, "fontes": fontes, "tipo": tipo}
