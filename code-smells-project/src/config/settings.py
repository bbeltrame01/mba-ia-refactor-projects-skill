import os


def _flag(name, default="0"):
    return os.environ.get(name, default).lower() in ("1", "true", "yes")


class Settings:
    SECRET_KEY = os.environ.get("SECRET_KEY", "")
    ADMIN_TOKEN = os.environ.get("ADMIN_TOKEN", "")
    ENABLE_ADMIN_QUERY = _flag("ENABLE_ADMIN_QUERY")
    DB_PATH = os.environ.get("DB_PATH", "loja.db")
    HOST = os.environ.get("HOST", "0.0.0.0")
    PORT = int(os.environ.get("PORT", "5000"))
    DEBUG = _flag("DEBUG")
    ENVIRONMENT = os.environ.get("APP_ENV", "producao")
    VERSION = "1.0.0"


CATEGORIAS_VALIDAS = ["informatica", "moveis", "vestuario", "geral", "eletronicos", "livros"]
STATUS_PEDIDO_VALIDOS = ["pendente", "aprovado", "enviado", "entregue", "cancelado"]

# (faturamento acima de, percentual de desconto), do maior para o menor
FAIXAS_DESCONTO = ((10000, 0.10), (5000, 0.05), (1000, 0.02))
