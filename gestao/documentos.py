"""Upload, validação e ciclo de vida dos documentos anexados a uma coleção."""
import re
import unicodedata
import uuid
from pathlib import Path
from typing import Optional

import filetype
from fastapi import HTTPException, UploadFile
from sqlmodel import Session, select

import config
from models import Documento, StatusIndexacao

TIPOS_MIME_PERMITIDOS = {
    "application/pdf": ".pdf",
    "application/vnd.openxmlformats-officedocument.wordprocessingml.document": ".docx",
}


def _sanitizar_nome(nome_original: str) -> str:
    nome = unicodedata.normalize("NFKD", nome_original).encode("ascii", "ignore").decode()
    nome = re.sub(r"[^a-zA-Z0-9._-]+", "_", nome).strip("_")
    return nome or "arquivo"


def validar_e_salvar_arquivo(colecao_nome: str, arquivo: UploadFile, conteudo: bytes) -> Path:
    """Valida tamanho e tipo real do arquivo (não confia só na extensão) e grava em disco."""
    tamanho_mb = len(conteudo) / (1024 * 1024)
    if tamanho_mb > config.TAMANHO_MAX_UPLOAD_MB:
        raise HTTPException(
            status_code=413,
            detail=f"Arquivo maior que o limite de {config.TAMANHO_MAX_UPLOAD_MB}MB.",
        )

    tipo_detectado = filetype.guess(conteudo)
    mime_detectado = tipo_detectado.mime if tipo_detectado else None
    if mime_detectado not in TIPOS_MIME_PERMITIDOS:
        raise HTTPException(
            status_code=400,
            detail="Tipo de arquivo não suportado. Envie um PDF ou Word (.docx).",
        )

    extensao = TIPOS_MIME_PERMITIDOS[mime_detectado]
    nome_seguro = _sanitizar_nome(arquivo.filename or "documento")
    if not nome_seguro.lower().endswith(extensao):
        nome_seguro += extensao

    pasta_colecao = config.UPLOAD_DIR / _sanitizar_nome(colecao_nome)
    pasta_colecao.mkdir(parents=True, exist_ok=True)

    caminho = pasta_colecao / f"{uuid.uuid4().hex[:8]}_{nome_seguro}"
    caminho.write_bytes(conteudo)
    return caminho


def criar_documento(session: Session, colecao_id: int, nome_arquivo: str, caminho: Path) -> Documento:
    documento = Documento(
        colecao_id=colecao_id,
        nome_arquivo=nome_arquivo,
        caminho=str(caminho),
        status_indexacao=StatusIndexacao.pendente,
    )
    session.add(documento)
    session.commit()
    session.refresh(documento)
    return documento


def listar_documentos(session: Session, colecao_id: int) -> list[Documento]:
    return list(
        session.exec(select(Documento).where(Documento.colecao_id == colecao_id)).all()
    )


def obter_documento(session: Session, documento_id: int) -> Optional[Documento]:
    return session.get(Documento, documento_id)


def atualizar_status(
    session: Session,
    documento_id: int,
    status: StatusIndexacao,
    erro_mensagem: Optional[str] = None,
) -> None:
    documento = session.get(Documento, documento_id)
    if documento is None:
        return
    documento.status_indexacao = status
    documento.erro_mensagem = erro_mensagem
    session.add(documento)
    session.commit()


def excluir_arquivo_e_registro(session: Session, documento: Documento) -> None:
    """Apaga o arquivo do disco e a linha do SQLite. Vetores no Chroma são
    responsabilidade do chamador (rag.vectorstore) — este módulo não conhece o RAG."""
    Path(documento.caminho).unlink(missing_ok=True)
    session.delete(documento)
    session.commit()


def substituir_arquivo(session: Session, documento_id: int, novo_nome_arquivo: str, novo_caminho: Path) -> Documento:
    documento = session.get(Documento, documento_id)
    if documento is None:
        raise HTTPException(status_code=404, detail="Documento não encontrado.")

    caminho_antigo = Path(documento.caminho)
    documento.nome_arquivo = novo_nome_arquivo
    documento.caminho = str(novo_caminho)
    documento.status_indexacao = StatusIndexacao.pendente
    documento.erro_mensagem = None
    session.add(documento)
    session.commit()
    session.refresh(documento)

    if caminho_antigo.exists() and caminho_antigo != novo_caminho:
        caminho_antigo.unlink(missing_ok=True)

    return documento
