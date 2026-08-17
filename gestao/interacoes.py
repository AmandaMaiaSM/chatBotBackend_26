"""Log de auditoria das perguntas feitas ao chat (opcional, ver SPEC)."""
from typing import Optional

from sqlmodel import Session

from models import Interacao


def registrar(
    session: Session,
    pergunta: str,
    resposta: str,
    fontes: list[str],
    assunto: Optional[str] = None,
) -> Interacao:
    entrada = Interacao(
        pergunta=pergunta,
        resposta=resposta,
        fontes=", ".join(fontes),
        assunto=assunto,
    )
    session.add(entrada)
    session.commit()
    session.refresh(entrada)
    return entrada
