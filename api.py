"""Ponto de entrada da API. Monta o app FastAPI e inclui os routers de gestão e chat."""
from contextlib import asynccontextmanager

from fastapi import Depends, FastAPI
from fastapi.middleware.cors import CORSMiddleware

import config
from db import criar_tabelas
from routers.auth import router as auth_router
from routers.chat import router as chat_router
from routers.gestao import router as gestao_router
from seguranca import exigir_admin


@asynccontextmanager
async def lifespan(app: FastAPI):
    criar_tabelas()
    if not config.JWT_SECRET_KEY:
        print(
            "AVISO: JWT_SECRET_KEY não configurada no .env — login do admin vai falhar. "
            "Gere uma com: python -c \"import secrets; print(secrets.token_hex(32))\""
        )
    yield


app = FastAPI(title="Chatbot RAG - Reforma Tributária (SEFAZ-MA)", lifespan=lifespan)

# Front-end roda em outra porta (Vite) durante o desenvolvimento local.
# allow_credentials=True é obrigatório para o cookie de sessão do admin ir e
# voltar entre as duas portas — por isso allow_origins não pode ser "*".
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(auth_router)
# Protegido num único ponto (sem tocar rota por rota em routers/gestao.py),
# como o próprio router já antecipava no seu docstring.
app.include_router(gestao_router, dependencies=[Depends(exigir_admin)])
app.include_router(chat_router)
