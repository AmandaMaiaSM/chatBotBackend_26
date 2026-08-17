"""LLM de geração (Qwen3 via Ollama), com tratamento do 'thinking mode'.

Qwen3 pode gerar um bloco <think>...</think> com o raciocínio interno antes da
resposta. Pedimos para desabilitar via '/no_think' no prompt e, como
salvaguarda, removemos qualquer bloco desse tipo que ainda vier na resposta —
esse conteúdo nunca deve vazar para o usuário final.
"""
import re

from llama_index.llms.ollama import Ollama

import config

_BLOCO_THINK = re.compile(r"<think>.*?</think>", re.DOTALL | re.IGNORECASE)

_llm: Ollama | None = None


def obter_llm() -> Ollama:
    global _llm
    if _llm is None:
        _llm = Ollama(
            model=config.MODELO_LLM,
            base_url=config.OLLAMA_BASE_URL,
            request_timeout=180.0,
        )
    return _llm


def remover_raciocinio_interno(texto: str) -> str:
    return _BLOCO_THINK.sub("", texto).strip()
