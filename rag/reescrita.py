"""Reescreve a última mensagem do usuário como uma pergunta autônoma e
completa, usando um histórico curto da conversa — só quando há histórico.

Roda ANTES de qualquer coisa em `query_engine.responder`: busca, filtro de
"vaga", desambiguação de coleção, fundamentação estrita e recusa continuam
recebendo uma pergunta pronta, exatamente como recebem hoje quando não há
histórico. Se a reescrita falhar por qualquer motivo, cai de volta pra
pergunta original — nunca quebra o chat por causa disso.
"""
from rag.llm import remover_raciocinio_interno
from schemas import TurnoHistorico
import config

_PROMPT_SISTEMA = """Você reescreve a ÚLTIMA mensagem de uma conversa como uma pergunta autônoma e completa, usando o histórico só para resolver pronomes, elipses ou referências vagas ("isso", "aquilo", "esse assunto", "explica melhor", "não entendi").

Regras:
1. Nunca responda a pergunta. Apenas reescreva-a.
2. Nunca invente informação que não esteja no histórico.
3. Se a última mensagem já for autônoma e completa, repita-a exatamente, sem mudar o sentido — mesmo que o histórico seja sobre um assunto totalmente diferente.
4. Ignore trocas do histórico que não tenham relação direta com a última mensagem. Na dúvida, prefira repetir a última mensagem sem alterações a forçar uma ligação que pode não existir.
5. Responda só com a pergunta reescrita, em português, sem comentários, sem aspas.
/no_think"""


def _montar_prompt_usuario(historico: list[TurnoHistorico], pergunta: str) -> str:
    trocas = "\n\n".join(
        f"Usuário: {turno.pergunta}\nAssistente: {turno.resposta}" for turno in historico
    )
    return (
        f"Histórico da conversa:\n\n{trocas}\n\n"
        f"Última mensagem do usuário: {pergunta}\n\n"
        "Pergunta reescrita:"
    )


def reformular_pergunta(llm, historico: list[TurnoHistorico], pergunta: str) -> str:
    if not historico:
        return pergunta

    historico_limitado = historico[-config.LIMITE_HISTORICO_CHAT :]
    prompt = f"{_PROMPT_SISTEMA}\n\n{_montar_prompt_usuario(historico_limitado, pergunta)}"
    try:
        bruto = llm.complete(prompt).text
    except Exception:
        return pergunta

    reescrita = remover_raciocinio_interno(bruto).strip().strip("\"'")
    return reescrita or pergunta
