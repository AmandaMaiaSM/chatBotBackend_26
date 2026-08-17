"""Modelo de embeddings (bge-m3), servido pelo próprio Ollama."""
from llama_index.embeddings.ollama import OllamaEmbedding

import config

_embed_model: OllamaEmbedding | None = None


def obter_embed_model() -> OllamaEmbedding:
    global _embed_model
    if _embed_model is None:
        _embed_model = OllamaEmbedding(
            model_name=config.MODELO_EMBEDDING,
            base_url=config.OLLAMA_BASE_URL,
        )
    return _embed_model
