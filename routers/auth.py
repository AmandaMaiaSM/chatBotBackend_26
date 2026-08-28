"""Rotas de autenticação do admin: login/logout/sessão atual. Router público —
POST /login e /logout não exigem sessão prévia; GET /me exige, pois é usada
pelo frontend para checar se já existe uma sessão válida."""
from fastapi import APIRouter, Depends, HTTPException, Response

import config
from schemas import LoginRequisicao, MensagemResposta, SessaoResposta
from seguranca import criar_token_acesso, exigir_admin, verificar_senha

router = APIRouter(prefix="/auth", tags=["auth"])


@router.post("/login", response_model=SessaoResposta)
def login(dados: LoginRequisicao, response: Response):
    credenciais_validas = dados.usuario == config.ADMIN_USUARIO and verificar_senha(
        dados.senha, config.ADMIN_SENHA_HASH
    )
    if not credenciais_validas:
        raise HTTPException(status_code=401, detail="Usuário ou senha inválidos.")

    token = criar_token_acesso(dados.usuario)
    response.set_cookie(
        key=config.COOKIE_NOME,
        value=token,
        httponly=True,
        secure=config.COOKIE_SECURE,
        samesite=config.COOKIE_SAMESITE,
        max_age=config.JWT_EXPIRA_MINUTOS * 60,
        path="/",
    )
    return {"usuario": dados.usuario}


@router.post("/logout", response_model=MensagemResposta)
def logout(response: Response):
    response.delete_cookie(config.COOKIE_NOME, path="/")
    return {"mensagem": "Sessão encerrada."}


@router.get("/me", response_model=SessaoResposta)
def me(usuario: str = Depends(exigir_admin)):
    return {"usuario": usuario}
