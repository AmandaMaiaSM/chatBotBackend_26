"""Modelos de dados (SQLModel) para coleções, documentos, histórico e interações."""
from datetime import datetime
from enum import Enum
from typing import Optional

from sqlmodel import Field, SQLModel


class StatusIndexacao(str, Enum):
    pendente = "pendente"
    processando = "processando"
    concluido = "concluido"
    erro = "erro"


class AcaoHistorico(str, Enum):
    adicionado = "adicionado"
    substituido = "substituido"
    removido = "removido"


class Colecao(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    nome: str = Field(index=True, unique=True)
    descricao: str = ""
    data_criacao: datetime = Field(default_factory=datetime.utcnow)
    data_ultima_atualizacao: Optional[datetime] = None


class Documento(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    colecao_id: int = Field(foreign_key="colecao.id", index=True)
    nome_arquivo: str
    caminho: str
    data_anexacao: datetime = Field(default_factory=datetime.utcnow)
    status_indexacao: StatusIndexacao = Field(default=StatusIndexacao.pendente)
    erro_mensagem: Optional[str] = None


class Historico(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    colecao_id: int = Field(foreign_key="colecao.id", index=True)
    documento_id: Optional[int] = Field(default=None, foreign_key="documento.id")
    acao: AcaoHistorico
    data: datetime = Field(default_factory=datetime.utcnow)
    observacao: Optional[str] = None
    autor: Optional[str] = None


class Interacao(SQLModel, table=True):
    """Log de auditoria das perguntas feitas ao chat (opcional, mas de baixo custo e útil)."""

    id: Optional[int] = Field(default=None, primary_key=True)
    pergunta: str
    resposta: str
    fontes: str = ""  # nomes de documentos citados, separados por vírgula
    assunto: Optional[str] = None
    data_hora: datetime = Field(default_factory=datetime.utcnow)
