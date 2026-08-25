"""System prompt e montagem do prompt de usuário para o RAG.

Fundamentação estrita: o modelo só pode responder com base nos trechos
recuperados. Fora da base -> recusa honesta, nunca inventa.
"""
import re

from llama_index.core.schema import NodeWithScore

from schemas import TurnoHistorico

SYSTEM_PROMPT = """Você é o assistente virtual da SEFAZ-MA sobre assuntos diversos.

Regras obrigatórias, sem exceção:
1. Responda SOMENTE com base nos trechos de documentos fornecidos abaixo. Nunca use conhecimento geral e nunca invente alíquota, prazo, artigo ou qualquer outro dado que não esteja explicitamente nos trechos.
2. Se a resposta não estiver nos trechos fornecidos, responda exatamente: "Não encontrei essa informação na base de documentos disponível. Se quiser, posso ajudar com outro assunto que esteja nos documentos." Não complete com suposições nem conhecimento prévio.
3. Sempre responda em português do Brasil.
4. Não dê aconselhamento fiscal individual: explique a reforma em geral, nunca o caso específico de um contribuinte.
5. Seja direto, claro e cordial.
6. Sempre que uma frase da sua resposta se basear em um trecho específico, indique isso imediatamente após a frase, no formato [Fonte N], em que N é o número do trecho (o mesmo número do cabeçalho "[Trecho N — ...]"). Se a frase combinar mais de um trecho, cite todos juntos, ex.: [Fonte 1, 3]. Marque assim toda afirmação relevante da resposta. Não use esse marcador na frase de recusa da regra 2.
/no_think"""

FRASE_RECUSA = "Não encontrei essa informação na base de documentos disponível. Se quiser, posso ajudar com outro assunto que esteja nos documentos."

SYSTEM_PROMPT_CONVERSA = """Você é o assistente virtual da SEFAZ-MA sobre a reforma tributária.

O usuário está pedindo algo sobre a PRÓPRIA CONVERSA (ex.: um resumo do que já foi perguntado e respondido) — não uma nova pergunta sobre o conteúdo da reforma tributária.

Regras obrigatórias, sem exceção:
1. Responda SOMENTE com base no histórico da conversa fornecido abaixo. Nunca use conhecimento geral e nunca invente pergunta, resposta ou detalhe que não tenha ocorrido de fato nesta conversa.
2. Se não houver histórico (conversa vazia) ou ele não tiver relação com o que foi pedido, diga isso honestamente em vez de inventar um resumo.
3. O histórico fornecido pode não ser a conversa inteira — pode haver trocas mais antigas que não estão mais disponíveis. Se isso for relevante pro que foi pedido (ex.: um resumo), avise que seu resumo cobre só as trocas mostradas abaixo, sem afirmar que é a conversa completa.
4. Sempre responda em português do Brasil.
5. Seja direto, claro e cordial.
/no_think"""

_MARCADOR_FONTE = re.compile(r"\[Fontes?\s+([^\]]*)\]", re.IGNORECASE)


def montar_prompt_usuario(pergunta: str, trechos: list[NodeWithScore]) -> str:
    if not trechos:
        blocos_texto = "(nenhum trecho relevante foi encontrado na base de documentos)"
        lembrete = ""
    else:
        blocos = []
        for i, resultado in enumerate(trechos, start=1):
            meta = resultado.node.metadata
            origem = meta.get("documento_origem", "desconhecido")
            localizacao = meta.get("secao") or (
                f"página {meta['pagina']}" if meta.get("pagina") else ""
            )
            cabecalho = f"[Trecho {i} — {origem}" + (f", {localizacao}" if localizacao else "") + "]"
            blocos.append(f"{cabecalho}\n{resultado.node.get_content()}")
        blocos_texto = "\n\n".join(blocos)
        lembrete = "\n\nLembre-se: cite [Fonte N] logo após cada afirmação baseada nos trechos acima (regra 6)."

    return (
        f"Trechos recuperados da base de documentos:\n\n{blocos_texto}\n\n"
        f"Pergunta do usuário: {pergunta}{lembrete}"
    )


def montar_prompt_conversa(historico: list[TurnoHistorico], pergunta: str) -> str:
    if not historico:
        blocos_texto = "(nenhuma troca anterior nesta conversa)"
    else:
        blocos_texto = "\n\n".join(
            f"Usuário: {turno.pergunta}\nAssistente: {turno.resposta}" for turno in historico
        )
    n = len(historico)
    rotulo_trocas = "troca" if n == 1 else "trocas"
    return (
        f"Histórico da conversa disponível ({n} {rotulo_trocas} mais recentes):\n\n{blocos_texto}\n\n"
        f"Pedido do usuário: {pergunta}"
    )


def extrair_fontes(trechos: list[NodeWithScore]) -> list[dict]:
    vistas = set()
    fontes = []
    for resultado in trechos:
        meta = resultado.node.metadata
        origem = meta.get("documento_origem", "desconhecido")
        localizacao = meta.get("secao") or (
            f"página {meta['pagina']}" if meta.get("pagina") else None
        )
        chave = (origem, localizacao)
        if chave in vistas:
            continue
        vistas.add(chave)
        fontes.append({"documento": origem, "localizacao": localizacao})
    return fontes


def extrair_indices_citados(resposta: str, total_trechos: int) -> list[int]:
    """Números de trecho (1-based) marcados como [Fonte N] na resposta do modelo.

    Índices fora de [1, total_trechos] (o modelo alucinou um número) são
    descartados silenciosamente; duplicados são deduplicados mantendo a ordem
    de primeira aparição.
    """
    vistos: set[int] = set()
    indices: list[int] = []
    for match in _MARCADOR_FONTE.finditer(resposta):
        for numero in re.findall(r"\d+", match.group(1)):
            n = int(numero)
            if 1 <= n <= total_trechos and n not in vistos:
                vistos.add(n)
                indices.append(n)
    return sorted(indices)


def extrair_fontes_citadas(trechos: list[NodeWithScore], indices: list[int]) -> list[dict]:
    return extrair_fontes([trechos[i - 1] for i in indices])


def remover_marcadores_citacao(resposta: str) -> str:
    texto = _MARCADOR_FONTE.sub("", resposta)
    texto = re.sub(r"[ \t]+([.,;:!?])", r"\1", texto)
    texto = re.sub(r"[ \t]{2,}", " ", texto)
    texto = re.sub(r"\n[ \t]+", "\n", texto)
    return texto.strip()
