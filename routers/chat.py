"""Rotas de chat: abertas, sem login (ver seção 'Separação de áreas e
autenticação' do SPEC). Ficam num APIRouter separado do de gestão."""
from fastapi import APIRouter, Depends
from sqlmodel import Session

from db import get_session
from gestao import interacoes as interacoes_gestao
from rag.query_engine import responder
from schemas import ChatRequisicao, ChatResposta

router = APIRouter(tags=["chat"])


@router.post("/chat", response_model=ChatResposta)
def chat(requisicao: ChatRequisicao, session: Session = Depends(get_session)):
    resultado = responder(session, requisicao.pergunta, requisicao.assunto, requisicao.historico)

    interacoes_gestao.registrar(
        session,
        pergunta=requisicao.pergunta,
        resposta=resultado["resposta"],
        fontes=[f["documento"] for f in resultado["fontes"]],
        assunto=requisicao.assunto,
    )

    return resultado


@router.get("/health")
def health():
    return {"status": "ok"}
