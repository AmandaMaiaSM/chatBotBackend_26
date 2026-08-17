"""Rotas da área de gestão: coleções, documentos e histórico.

Fica num APIRouter separado do chat de propósito: na Fase 2, basta acrescentar
um middleware/dependency de autenticação neste router (login de admin) sem
tocar nas rotas de chat, que continuam abertas.
"""
from pathlib import Path

from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException, UploadFile
from sqlmodel import Session

import ingest
from db import get_session
from gestao import colecoes as colecoes_gestao
from gestao import documentos as documentos_gestao
from gestao import historico as historico_gestao
from models import AcaoHistorico
from rag import vectorstore
from schemas import (
    ColecaoCriar,
    ColecaoDetalheResposta,
    ColecaoResposta,
    DocumentoResposta,
    HistoricoResposta,
    MensagemResposta,
)

router = APIRouter(prefix="/colecoes", tags=["gestao"])


@router.post("", response_model=ColecaoResposta)
def criar_colecao(dados: ColecaoCriar, session: Session = Depends(get_session)):
    colecao_existente = colecoes_gestao.listar_colecoes(session)
    if any(c["nome"] == dados.nome for c in colecao_existente):
        raise HTTPException(status_code=400, detail="Já existe uma coleção com esse nome.")
    colecao = colecoes_gestao.criar_colecao(session, dados.nome, dados.descricao)
    return {**colecao.model_dump(), "n_documentos": 0}


@router.get("", response_model=list[ColecaoResposta])
def listar_colecoes(session: Session = Depends(get_session)):
    return colecoes_gestao.listar_colecoes(session)


@router.get("/{colecao_id}", response_model=ColecaoDetalheResposta)
def detalhar_colecao(colecao_id: int, session: Session = Depends(get_session)):
    colecao = colecoes_gestao.obter_colecao(session, colecao_id)
    if colecao is None:
        raise HTTPException(status_code=404, detail="Coleção não encontrada.")
    documentos = documentos_gestao.listar_documentos(session, colecao_id)
    n_documentos = len(documentos)
    return {**colecao.model_dump(), "n_documentos": n_documentos, "documentos": documentos}


@router.post("/{colecao_id}/documentos", response_model=DocumentoResposta)
async def anexar_documento(
    colecao_id: int,
    background_tasks: BackgroundTasks,
    arquivo: UploadFile,
    session: Session = Depends(get_session),
):
    colecao = colecoes_gestao.obter_colecao(session, colecao_id)
    if colecao is None:
        raise HTTPException(status_code=404, detail="Coleção não encontrada.")

    conteudo = await arquivo.read()
    caminho = documentos_gestao.validar_e_salvar_arquivo(colecao.nome, arquivo, conteudo)
    documento = documentos_gestao.criar_documento(session, colecao_id, arquivo.filename or caminho.name, caminho)

    historico_gestao.registrar(
        session,
        colecao_id=colecao_id,
        documento_id=documento.id,
        acao=AcaoHistorico.adicionado,
        observacao=f"Arquivo '{documento.nome_arquivo}' anexado.",
    )

    background_tasks.add_task(ingest.ingerir_documento, colecao_id, documento.id)

    return documento


@router.put("/{colecao_id}/documentos/{documento_id}", response_model=DocumentoResposta)
async def substituir_documento(
    colecao_id: int,
    documento_id: int,
    background_tasks: BackgroundTasks,
    arquivo: UploadFile,
    observacao: str | None = None,
    session: Session = Depends(get_session),
):
    colecao = colecoes_gestao.obter_colecao(session, colecao_id)
    if colecao is None:
        raise HTTPException(status_code=404, detail="Coleção não encontrada.")
    documento_existente = documentos_gestao.obter_documento(session, documento_id)
    if documento_existente is None or documento_existente.colecao_id != colecao_id:
        raise HTTPException(status_code=404, detail="Documento não encontrado nesta coleção.")

    conteudo = await arquivo.read()
    caminho = documentos_gestao.validar_e_salvar_arquivo(colecao.nome, arquivo, conteudo)
    documento = documentos_gestao.substituir_arquivo(
        session, documento_id, arquivo.filename or caminho.name, caminho
    )

    historico_gestao.registrar(
        session,
        colecao_id=colecao_id,
        documento_id=documento_id,
        acao=AcaoHistorico.substituido,
        observacao=observacao or f"Arquivo substituído por '{documento.nome_arquivo}'.",
    )

    background_tasks.add_task(ingest.ingerir_documento, colecao_id, documento_id)

    return documento


@router.delete("/{colecao_id}/documentos/{documento_id}", response_model=MensagemResposta)
def excluir_documento(colecao_id: int, documento_id: int, session: Session = Depends(get_session)):
    colecao = colecoes_gestao.obter_colecao(session, colecao_id)
    if colecao is None:
        raise HTTPException(status_code=404, detail="Coleção não encontrada.")
    documento = documentos_gestao.obter_documento(session, documento_id)
    if documento is None or documento.colecao_id != colecao_id:
        raise HTTPException(status_code=404, detail="Documento não encontrado nesta coleção.")

    nome_arquivo = documento.nome_arquivo

    # Ordem importa: apaga os vetores no Chroma antes de apagar o registro do
    # SQLite, senão perdemos a referência de qual documento_id filtrar.
    vectorstore.remover_vetores_do_documento(colecao_id, documento_id)
    documentos_gestao.excluir_arquivo_e_registro(session, documento)

    historico_gestao.registrar(
        session,
        colecao_id=colecao_id,
        documento_id=documento_id,
        acao=AcaoHistorico.removido,
        observacao=f"Arquivo '{nome_arquivo}' removido.",
    )
    colecoes_gestao.marcar_atualizada(session, colecao_id)

    return {"mensagem": f"Documento '{nome_arquivo}' removido."}


@router.delete("/{colecao_id}", response_model=MensagemResposta)
def excluir_colecao(colecao_id: int, session: Session = Depends(get_session)):
    colecao = colecoes_gestao.obter_colecao(session, colecao_id)
    if colecao is None:
        raise HTTPException(status_code=404, detail="Coleção não encontrada.")

    nome = colecao.nome
    for documento in documentos_gestao.listar_documentos(session, colecao_id):
        Path(documento.caminho).unlink(missing_ok=True)

    vectorstore.excluir_colecao(colecao_id)
    colecoes_gestao.excluir_colecao(session, colecao_id)

    return {"mensagem": f"Coleção '{nome}' removida."}


@router.get("/{colecao_id}/historico", response_model=list[HistoricoResposta])
def listar_historico(colecao_id: int, session: Session = Depends(get_session)):
    colecao = colecoes_gestao.obter_colecao(session, colecao_id)
    if colecao is None:
        raise HTTPException(status_code=404, detail="Coleção não encontrada.")
    return historico_gestao.listar(session, colecao_id)
