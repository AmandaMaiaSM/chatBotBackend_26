"""Monta Documents do LlamaIndex a partir do texto extraído e divide em chunks.

Decisão de chunking (fase 1): SentenceSplitter do LlamaIndex, respeitando
parágrafos/sentenças, sobre unidades já pré-segmentadas por página (PDF) ou
por seção/heading (Word) — dá uma noção de estrutura sem precisar de parsing
de layout mais pesado (fica como melhoria futura se a qualidade não bastar).
"""
from pathlib import Path

from llama_index.core import Document as LlamaDocument
from llama_index.core.node_parser import SentenceSplitter
from llama_index.core.schema import BaseNode

import config
from rag.parsing import extrair_paginas_pdf, extrair_secoes_docx

EXTENSOES_SUPORTADAS = {".pdf", ".docx"}


def montar_documentos(
    caminho: Path,
    nome_arquivo: str,
    colecao_nome: str,
    documento_id: int,
    data_anexacao: str,
) -> list[LlamaDocument]:
    extensao = caminho.suffix.lower()
    metadados_base = {
        "assunto": colecao_nome,
        "documento_origem": nome_arquivo,
        "documento_id": documento_id,
        "data_anexacao": data_anexacao,
    }

    documentos: list[LlamaDocument] = []

    if extensao == ".pdf":
        for pagina in extrair_paginas_pdf(caminho):
            documentos.append(
                LlamaDocument(
                    text=pagina["texto"],
                    metadata={**metadados_base, "pagina": pagina["pagina"]},
                )
            )
    elif extensao == ".docx":
        for secao in extrair_secoes_docx(caminho):
            documentos.append(
                LlamaDocument(
                    text=secao["texto"],
                    metadata={**metadados_base, "secao": secao["secao"] or ""},
                )
            )
    else:
        raise ValueError(f"Extensão não suportada: {extensao}")

    return documentos


def dividir_em_chunks(documentos: list[LlamaDocument]) -> list[BaseNode]:
    splitter = SentenceSplitter(
        chunk_size=config.CHUNK_SIZE,
        chunk_overlap=config.CHUNK_OVERLAP,
    )
    return splitter.get_nodes_from_documents(documentos)
