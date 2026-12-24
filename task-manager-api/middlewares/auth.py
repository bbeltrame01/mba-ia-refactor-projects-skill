import hmac
from functools import wraps

from flask import jsonify, request

from config.settings import Settings


def require_admin(view):
    """Exige o header X-Admin-Token igual a ADMIN_TOKEN. Sem ADMIN_TOKEN, bloqueia sempre."""
    @wraps(view)
    def wrapper(*args, **kwargs):
        expected = Settings.ADMIN_TOKEN
        given = request.headers.get('X-Admin-Token', '')
        if not expected or not hmac.compare_digest(given, expected):
            return jsonify({'error': 'Não autorizado'}), 401
        return view(*args, **kwargs)
    return wrapper
