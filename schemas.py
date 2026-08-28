"""Schemas Pydantic/SQLModel usados nas requisições e respostas da API."""
from datetime import datetime
from typing import Literal, Optional

from pydantic import BaseModel

from models import AcaoHistorico, StatusIndexacao


class ColecaoCriar(BaseModel):
    nome: str
    descricao: str = ""


class ColecaoResposta(BaseModel):
    id: int
    nome: str
    descricao: str
    data_criacao: datetime
    data_ultima_atualizacao: Optional[datetime] = None
    n_documentos: int = 0


class DocumentoResposta(BaseModel):
    id: int
    colecao_id: int
    nome_arquivo: str
    data_anexacao: datetime
    status_indexacao: StatusIndexacao
    erro_mensagem: Optional[str] = None


class ColecaoDetalheResposta(ColecaoResposta):
    documentos: list[DocumentoResposta] = []


class HistoricoResposta(BaseModel):
    id: int
    documento_id: Optional[int] = None
    acao: AcaoHistorico
    data: datetime
    observacao: Optional[str] = None
    autor: Optional[str] = None


class TurnoHistorico(BaseModel):
    pergunta: str
    resposta: str


class ChatRequisicao(BaseModel):
    pergunta: str
    assunto: Optional[str] = None
    historico: list[TurnoHistorico] = []


class FonteResposta(BaseModel):
    documento: str
    localizacao: Optional[str] = None


class ChatResposta(BaseModel):
    resposta: str
    fontes: list[FonteResposta]
    tipo: Literal["resposta", "esclarecimento", "recusa"] = "resposta"


class MensagemResposta(BaseModel):
    mensagem: str


class LoginRequisicao(BaseModel):
    usuario: str
    senha: str


class SessaoResposta(BaseModel):
    usuario: str
