import os
import secrets


def _flag(name, default="0"):
    return os.environ.get(name, default).lower() in ("1", "true", "yes")


class Settings:
    # Sem SECRET_KEY no ambiente, usa uma chave efêmera (tokens deixam de valer ao reiniciar).
    SECRET_KEY = os.environ.get("SECRET_KEY") or secrets.token_hex(32)
    ADMIN_TOKEN = os.environ.get("ADMIN_TOKEN", "")
    SQLALCHEMY_DATABASE_URI = os.environ.get("DATABASE_URI", "sqlite:///tasks.db")
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    HOST = os.environ.get("HOST", "0.0.0.0")
    PORT = int(os.environ.get("PORT", "5000"))
    DEBUG = _flag("DEBUG")
    TOKEN_MAX_AGE_SECONDS = int(os.environ.get("TOKEN_MAX_AGE_SECONDS", str(8 * 3600)))
