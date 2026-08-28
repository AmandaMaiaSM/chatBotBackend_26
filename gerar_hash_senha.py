"""Gera o hash bcrypt da senha do admin para colar em ADMIN_SENHA_HASH no .env.

Uso: python gerar_hash_senha.py
"""
from getpass import getpass

from seguranca import gerar_hash_senha


def main() -> None:
    senha = getpass("Senha do admin: ")
    confirmacao = getpass("Confirme a senha: ")
    if senha != confirmacao:
        print("Senhas não conferem.")
        return

    print("\nCole no .env:")
    print(f"ADMIN_SENHA_HASH={gerar_hash_senha(senha)}")


if __name__ == "__main__":
    main()
