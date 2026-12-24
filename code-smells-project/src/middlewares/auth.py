import hmac
from functools import wraps

from flask import jsonify, request

from src.config.settings import Settings


def require_admin(view):
    """Exige o header X-Admin-Token igual a ADMIN_TOKEN. Sem ADMIN_TOKEN, bloqueia sempre."""
    @wraps(view)
    def wrapper(*args, **kwargs):
        esperado = Settings.ADMIN_TOKEN
        recebido = request.headers.get("X-Admin-Token", "")
        if not esperado or not hmac.compare_digest(recebido, esperado):
            return jsonify({"erro": "Não autorizado", "sucesso": False}), 401
        return view(*args, **kwargs)
    return wrapper
