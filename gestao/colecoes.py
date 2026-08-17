"""Regras de negócio para coleções (bases de conhecimento por assunto)."""
from datetime import datetime
from typing import Optional

from sqlmodel import Session, select

from models import Colecao, Documento, Historico


def criar_colecao(session: Session, nome: str, descricao: str) -> Colecao:
    colecao = Colecao(nome=nome, descricao=descricao)
    session.add(colecao)
    session.commit()
    session.refresh(colecao)
    return colecao


def listar_colecoes(session: Session) -> list[dict]:
    colecoes = session.exec(select(Colecao)).all()
    resultado = []
    for colecao in colecoes:
        n_documentos = len(
            session.exec(
                select(Documento).where(Documento.colecao_id == colecao.id)
            ).all()
        )
        resultado.append({**colecao.model_dump(), "n_documentos": n_documentos})
    return resultado


def obter_colecao(session: Session, colecao_id: int) -> Optional[Colecao]:
    return session.get(Colecao, colecao_id)


def marcar_atualizada(session: Session, colecao_id: int) -> None:
    colecao = session.get(Colecao, colecao_id)
    if colecao is None:
        return
    colecao.data_ultima_atualizacao = datetime.utcnow()
    session.add(colecao)
    session.commit()


def excluir_colecao(session: Session, colecao_id: int) -> None:
    """Remove a coleção e seus documentos/histórico do SQLite. Arquivos em disco
    e vetores no Chroma são responsabilidade do chamador (ver routers/gestao.py)."""
    for documento in session.exec(
        select(Documento).where(Documento.colecao_id == colecao_id)
    ).all():
        session.delete(documento)
    for historico in session.exec(
        select(Historico).where(Historico.colecao_id == colecao_id)
    ).all():
        session.delete(historico)
    colecao = session.get(Colecao, colecao_id)
    if colecao is not None:
        session.delete(colecao)
    session.commit()
