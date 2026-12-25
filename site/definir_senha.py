"""Define o usuário e a senha da tela de entrada do site Senhor Mercado.

Grava site/js/acesso.js com um resumo (PBKDF2-SHA256, 300 mil rodadas) do usuário e da senha.
A senha não é gravada em lugar nenhum. Depois, envie o arquivo ao GitHub (git add, commit e push).

    python site/definir_senha.py              pergunta o usuário e a senha
    python site/definir_senha.py --desligar   tira a senha (a tela volta a pedir para criar o acesso)
"""
from __future__ import annotations

import argparse
import getpass
import hashlib
import json
import secrets
import sys
import unicodedata
from datetime import date
from pathlib import Path

ITER = 300_000
ARQ = Path(__file__).resolve().parent / "js" / "acesso.js"

DESLIGADO = """// Acesso ao site Senhor Mercado.
// null = ainda sem senha: a tela de entrada pede para criar o acesso.
// Para definir a senha, rode  python site/definir_senha.py  ou use o botão 🔑 da tela de entrada.
// O arquivo guarda só um resumo (PBKDF2-SHA256) do usuário e da senha; a senha não fica gravada.
window.SM_ACESSO = null;
"""


def segredo(usuario: str, senha: str) -> bytes:
    """Igual ao site: usuário sem diferença de maiúsculas, senha exata, os dois juntos."""
    u = unicodedata.normalize("NFC", usuario).strip().lower()
    return (u + "\0" + unicodedata.normalize("NFC", senha)).encode("utf-8")


def config(usuario: str, senha: str, salt: bytes | None = None, iteracoes: int = ITER) -> dict:
    salt = salt or secrets.token_bytes(16)
    resumo = hashlib.pbkdf2_hmac("sha256", segredo(usuario, senha), salt, iteracoes)
    return {"v": 1, "alg": "PBKDF2-SHA256", "iter": iteracoes, "salt": salt.hex(), "hash": resumo.hex()}


def arquivo(c: dict) -> str:
    return (f"// Acesso ao site Senhor Mercado, gerado em {date.today():%d/%m/%Y}.\n"
            "// Guarda só um resumo (PBKDF2-SHA256) do usuário e da senha; a senha não fica gravada.\n"
            "// Para trocar, rode  python site/definir_senha.py  ou use o botão 🔑 da tela de entrada.\n"
            f"window.SM_ACESSO = {json.dumps(c, separators=(',', ':'))};\n")


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--desligar", action="store_true", help="tira a senha do site")
    a = ap.parse_args()
    if a.desligar:
        ARQ.write_text(DESLIGADO, encoding="utf-8")
        print(f"Senha retirada: {ARQ}")
        return 0
    usuario = input("Usuário: ").strip()
    if len(usuario) < 3:
        print("O usuário precisa ter pelo menos 3 letras.")
        return 1
    senha = getpass.getpass("Senha (não aparece enquanto você digita): ")
    if len(senha) < 6:
        print("A senha precisa ter pelo menos 6 caracteres.")
        return 1
    if getpass.getpass("Repita a senha: ") != senha:
        print("As duas senhas não são iguais.")
        return 1
    ARQ.write_text(arquivo(config(usuario, senha)), encoding="utf-8")
    print(f"Pronto: {ARQ}")
    print("Para valer no site publicado, envie o arquivo ao GitHub:")
    print('  git add site/js/acesso.js && git commit -m "Senha do site" && git push')
    return 0


if __name__ == "__main__":
    sys.exit(main())
