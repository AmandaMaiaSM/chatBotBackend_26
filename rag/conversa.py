"""Reconhece mensagens conversacionais simples (saudação, agradecimento, mensagem
vaga) para responder direto, sem gastar uma consulta ao RAG (retrieval + LLM)
para isso.

Match de saudação/agradecimento é feito na mensagem inteira normalizada — de
propósito. Uma mensagem como "Oi, qual a alíquota do Split Payment?" tem uma
pergunta real junto e não deve cair aqui; ela segue pelo fluxo normal de
`query_engine.responder`.

Mensagem "vaga" (ex.: "me ajuda") é outra categoria de bypass: pergunta curta,
sem "?" e sem palavra interrogativa, que não dá pra buscar na base sem chutar
o assunto — melhor pedir pro usuário especificar do que arriscar.
"""
import re
import unicodedata
from datetime import datetime
from typing import Literal, Optional

Categoria = Literal["saudacao", "agradecimento", "vaga", "pergunta_sobre_conversa"]

SAUDACOES = {
    "oi",
    "ola",
    "bom dia",
    "boa tarde",
    "boa noite",
    "tudo bem",
    "e ai",
    "eae",
    "oii",
    "oie",
}

AGRADECIMENTOS = {
    "obrigado",
    "obrigada",
    "muito obrigado",
    "muito obrigada",
    "valeu",
    "vlw",
    "obg",
}

PALAVRAS_INTERROGATIVAS = {
    "que",
    "qual",
    "quais",
    "quando",
    "como",
    "quanto",
    "quantos",
    "quantas",
    "onde",
    "porque",
    "quem",
}

# Mensagens com menos tokens que isso, sem "?" e sem palavra interrogativa, são
# consideradas vagas demais para buscar na base sem chutar o assunto.
LIMITE_PALAVRAS_VAGA = 3

PALAVRAS_RESUMO_CONVERSA = {
    "resume",
    "resumo",
    "recapitula",
    "recapitule",
    "relembra",
    "relembre",
    "sintetiza",
    "sintetize",
}

PALAVRAS_REFERENCIA_CONVERSA = {
    "conversa",
    "conversamos",
    "conversou",
    "falamos",
    "falou",
    "perguntei",
    "perguntamos",
    "disse",
    "dissemos",
}

# Frases inteiras pedindo um resumo/recapitulação da própria conversa — check
# direto por substring, cobre variações que o par palavra-resumo + palavra-
# referência abaixo não pegaria sozinho.
FRASES_SOBRE_CONVERSA = {
    "o que a gente conversou",
    "o que a gente ja conversou",
    "o que voce ja disse",
    "o que voce disse",
    "sobre o que conversamos",
    "resumo da conversa",
    "resumo da nossa conversa",
    "resumo do que conversamos",
    "do que a gente falou",
    "o que ja foi dito",
    "o que eu perguntei",
    "o que a gente falou",
}


def _normalizar(texto: str) -> str:
    texto = unicodedata.normalize("NFKD", texto).encode("ascii", "ignore").decode()
    texto = texto.lower().strip()
    texto = re.sub(r"[^\w\s]", "", texto)
    texto = re.sub(r"\s+", " ", texto)
    return texto


def _construir_padrao_frases(frases: set[str]) -> re.Pattern:
    """Casa uma ou mais frases do conjunto, separadas por espaço, do início ao
    fim da string — cobre tanto "boa tarde" sozinho quanto "oi boa tarde"
    (saudação composta, ex.: "oi, boa tarde!" já normalizado).
    """
    alternativas = "|".join(re.escape(f) for f in sorted(frases, key=len, reverse=True))
    return re.compile(rf"^(?:{alternativas})(?:\s+(?:{alternativas}))*$")


_PADRAO_SAUDACAO = _construir_padrao_frases(SAUDACOES)
_PADRAO_AGRADECIMENTO = _construir_padrao_frases(AGRADECIMENTOS)


def _eh_vaga(pergunta: str) -> bool:
    if "?" in pergunta:
        return False
    normalizado = _normalizar(pergunta)
    if not normalizado:
        return True
    tokens = normalizado.split()
    if len(tokens) >= LIMITE_PALAVRAS_VAGA:
        return False
    return not (set(tokens) & PALAVRAS_INTERROGATIVAS)


def _eh_pergunta_sobre_conversa(pergunta: str) -> bool:
    normalizado = _normalizar(pergunta)
    if any(frase in normalizado for frase in FRASES_SOBRE_CONVERSA):
        return True
    tokens = set(normalizado.split())
    # Exige as duas categorias juntas — só "resume" sozinho não basta, senão
    # "resume o imposto seletivo" (uma pergunta de conteúdo normal) cairia
    # aqui por engano em vez de ir pro RAG.
    return bool(tokens & PALAVRAS_RESUMO_CONVERSA) and bool(tokens & PALAVRAS_REFERENCIA_CONVERSA)


def classificar_conversa(pergunta: str) -> Optional[Categoria]:
    normalizado = _normalizar(pergunta)
    if _PADRAO_SAUDACAO.fullmatch(normalizado):
        return "saudacao"
    if _PADRAO_AGRADECIMENTO.fullmatch(normalizado):
        return "agradecimento"
    if _eh_pergunta_sobre_conversa(pergunta):
        return "pergunta_sobre_conversa"
    if _eh_vaga(pergunta):
        return "vaga"
    return None


def saudacao_por_horario(agora: Optional[datetime] = None) -> str:
    hora = (agora or datetime.now()).hour
    if 5 <= hora < 12:
        return "Bom dia! 😊 Como posso ajudar você hoje?"
    if 12 <= hora < 18:
        return "Boa tarde! 😊 Como posso ajudar você?"
    return "Boa noite! 🌙 Como posso ajudar você?"


def mensagem_agradecimento() -> str:
    return "De nada! 😊 Fico à disposição se tiver mais alguma dúvida sobre a reforma tributária."


def mensagem_pergunta_vaga(assuntos: list[str]) -> str:
    base = "Pode me dizer mais sobre o que você gostaria de saber?"
    if assuntos:
        return f"{base} Temos informações sobre: {', '.join(assuntos)}."
    return base


def mensagem_pergunta_ambigua(colecoes_candidatas: list[str]) -> str:
    return (
        "Poderia especificar a qual assunto você se refere? Temos informações "
        f"sobre {', '.join(colecoes_candidatas)}."
    )
