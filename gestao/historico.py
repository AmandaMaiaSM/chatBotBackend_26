"""Registro e consulta do histórico de atualizações de uma coleção."""
from typing import Optional

from sqlmodel import Session, select

from models import AcaoHistorico, Historico


def registrar(
    session: Session,
    colecao_id: int,
    acao: AcaoHistorico,
    documento_id: Optional[int] = None,
    observacao: Optional[str] = None,
    autor: Optional[str] = None,
) -> Historico:
    entrada = Historico(
        colecao_id=colecao_id,
        documento_id=documento_id,
        acao=acao,
        observacao=observacao,
        autor=autor,
    )
    session.add(entrada)
    session.commit()
    session.refresh(entrada)
    return entrada


def listar(session: Session, colecao_id: int) -> list[Historico]:
    return list(
        session.exec(
            select(Historico)
            .where(Historico.colecao_id == colecao_id)
            .order_by(Historico.data.desc())
        ).all()
    )
