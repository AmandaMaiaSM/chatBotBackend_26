"""Configuração central do backend, lida a partir de variáveis de ambiente (.env)."""
from pathlib import Path

from dotenv import load_dotenv
import os

BASE_DIR = Path(__file__).resolve().parent

load_dotenv(BASE_DIR / ".env")


def _env_int(nome: str, padrao: int) -> int:
    return int(os.getenv(nome, str(padrao)))


def _env_float(nome: str, padrao: float) -> float:
    return float(os.getenv(nome, str(padrao)))


MODELO_LLM = os.getenv("MODELO_LLM", "qwen3:8b")
MODELO_EMBEDDING = os.getenv("MODELO_EMBEDDING", "bge-m3")
OLLAMA_BASE_URL = os.getenv("OLLAMA_BASE_URL", "http://localhost:11434")

UPLOAD_DIR = Path(os.getenv("UPLOAD_DIR", str(BASE_DIR / "data" / "uploads")))
CHROMA_PATH = Path(os.getenv("CHROMA_PATH", str(BASE_DIR / "storage" / "chroma")))
SQLITE_PATH = Path(os.getenv("SQLITE_PATH", str(BASE_DIR / "storage" / "gestao.db")))

CHUNK_SIZE = _env_int("CHUNK_SIZE", 512)
CHUNK_OVERLAP = _env_int("CHUNK_OVERLAP", 80)
TOP_K = _env_int("TOP_K", 4)

# Score do LlamaIndex/Chroma = exp(-distância L2), intervalo (0, 1], maior = mais
# relevante. Não é similaridade de cosseno normalizada — calibrar com perguntas
# reais antes de travar em produção (ver README/plano de qualidade do chat).
SCORE_MINIMO = _env_float("SCORE_MINIMO", 0.5)

# Diferença máxima entre o melhor score da 1ª e da 2ª coleção candidata para
# considerar a pergunta ambígua entre assuntos (só usado quando nenhum assunto
# é escolhido explicitamente).
MARGEM_EMPATE_COLECOES = _env_float("MARGEM_EMPATE_COLECOES", 0.05)

# Quantos turnos (pergunta+resposta) do histórico da conversa entram no prompt
# de reescrita de perguntas de acompanhamento (rag/reescrita.py).
LIMITE_HISTORICO_CHAT = _env_int("LIMITE_HISTORICO_CHAT", 3)

TAMANHO_MAX_UPLOAD_MB = _env_int("TAMANHO_MAX_UPLOAD_MB", 20)
EXTENSOES_PERMITIDAS = {".pdf", ".docx"}

# Autenticação do admin (Fase 3). Vazio por padrão de propósito: scripts que
# importam config/db sem precisar de auth (ingest.py, reindexar_documentos.py)
# não devem quebrar por isso — a validação acontece em seguranca.py, no
# momento em que a chave é de fato usada (login/decodificação de token).
ADMIN_USUARIO = os.getenv("ADMIN_USUARIO", "admin")
ADMIN_SENHA_HASH = os.getenv("ADMIN_SENHA_HASH", "")

JWT_SECRET_KEY = os.getenv("JWT_SECRET_KEY", "")
JWT_ALGORITHM = os.getenv("JWT_ALGORITHM", "HS256")
JWT_EXPIRA_MINUTOS = _env_int("JWT_EXPIRA_MINUTOS", 480)

COOKIE_NOME = os.getenv("COOKIE_NOME", "chatbot_admin_token")
COOKIE_SECURE = os.getenv("COOKIE_SECURE", "false").lower() == "true"
COOKIE_SAMESITE = os.getenv("COOKIE_SAMESITE", "lax")

UPLOAD_DIR.mkdir(parents=True, exist_ok=True)
CHROMA_PATH.mkdir(parents=True, exist_ok=True)
SQLITE_PATH.parent.mkdir(parents=True, exist_ok=True)
