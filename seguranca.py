"""Hash de senha e JWT para o login do admin (Fase 3). Usuário único fixo via
.env — sem tabela de usuários no banco."""
from datetime import datetime, timedelta, timezone

import bcrypt
import jwt
from fastapi import HTTPException, Request

import config


def gerar_hash_senha(senha: str) -> str:
    return bcrypt.hashpw(senha.encode("utf-8"), bcrypt.gensalt()).decode("utf-8")


def verificar_senha(senha: str, hash_armazenado: str) -> bool:
    if not hash_armazenado:
        return False
    return bcrypt.checkpw(senha.encode("utf-8"), hash_armazenado.encode("utf-8"))


def criar_token_acesso(usuario: str) -> str:
    if not config.JWT_SECRET_KEY:
        raise RuntimeError(
            "JWT_SECRET_KEY não configurada. Gere uma com: "
            "python -c \"import secrets; print(secrets.token_hex(32))\" e coloque no .env."
        )
    expira_em = datetime.now(timezone.utc) + timedelta(minutes=config.JWT_EXPIRA_MINUTOS)
    payload = {"sub": usuario, "exp": expira_em}
    return jwt.encode(payload, config.JWT_SECRET_KEY, algorithm=config.JWT_ALGORITHM)


def exigir_admin(request: Request) -> str:
    token = request.cookies.get(config.COOKIE_NOME)
    if not token:
        raise HTTPException(status_code=401, detail="Não autenticado.")

    try:
        payload = jwt.decode(token, config.JWT_SECRET_KEY, algorithms=[config.JWT_ALGORITHM])
    except jwt.ExpiredSignatureError:
        raise HTTPException(status_code=401, detail="Sessão expirada.")
    except jwt.InvalidTokenError:
        raise HTTPException(status_code=401, detail="Token inválido.")

    return payload["sub"]
