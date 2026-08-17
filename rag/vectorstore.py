"""Camada de acesso ao Chroma. Uma coleção Chroma por `colecao` de assunto
(ex.: `colecao_3`), não uma única coleção filtrada por metadado — isso
facilita isolar, apagar e reindexar por assunto, e combina com o escopo
incremental (novo assunto = nova coleção, sem mexer nas demais).

Trocar por outro banco vetorial (ex.: pgvector) depois é só reimplementar
este módulo — o resto do RAG não conhece o Chroma diretamente.
"""
import chromadb
from chromadb.api.models.Collection import Collection
from llama_index.core import VectorStoreIndex
from llama_index.vector_stores.chroma import ChromaVectorStore

import config

_cliente: chromadb.ClientAPI | None = None


def obter_cliente() -> chromadb.ClientAPI:
    global _cliente
    if _cliente is None:
        _cliente = chromadb.PersistentClient(path=str(config.CHROMA_PATH))
    return _cliente


def _nome_colecao_chroma(colecao_id: int) -> str:
    return f"colecao_{colecao_id}"


def obter_chroma_collection(colecao_id: int) -> Collection:
    return obter_cliente().get_or_create_collection(_nome_colecao_chroma(colecao_id))


def obter_index(colecao_id: int, embed_model) -> VectorStoreIndex:
    chroma_collection = obter_chroma_collection(colecao_id)
    vector_store = ChromaVectorStore(chroma_collection=chroma_collection)
    return VectorStoreIndex.from_vector_store(vector_store=vector_store, embed_model=embed_model)


def remover_vetores_do_documento(colecao_id: int, documento_id: int) -> None:
    """Apaga todos os chunks de um documento antes de reindexar — evita vetores
    obsoletos ('fantasmas') quando um arquivo é substituído."""
    chroma_collection = obter_chroma_collection(colecao_id)
    chroma_collection.delete(where={"documento_id": documento_id})


def excluir_colecao(colecao_id: int) -> None:
    try:
        obter_cliente().delete_collection(_nome_colecao_chroma(colecao_id))
    except Exception:
        # coleção nunca chegou a ter documentos indexados no Chroma — nada a apagar
        pass
