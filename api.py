"""Ponto de entrada da API. Monta o app FastAPI e inclui os routers de gestão e chat."""
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from db import criar_tabelas
from routers.chat import router as chat_router
from routers.gestao import router as gestao_router


@asynccontextmanager
async def lifespan(app: FastAPI):
    criar_tabelas()
    yield


app = FastAPI(title="Chatbot RAG - Reforma Tributária (SEFAZ-MA)", lifespan=lifespan)

# Front-end roda em outra porta (Vite) durante o desenvolvimento local.
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173"],
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(gestao_router)
app.include_router(chat_router)
