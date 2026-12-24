from flask import jsonify

from src.config.settings import Settings
from src.database.connection import get_db
from src.models import relatorio_model


def index():
    return jsonify({
        "mensagem": "Bem-vindo à API da Loja",
        "versao": Settings.VERSION,
        "endpoints": {
            "produtos": "/produtos",
            "usuarios": "/usuarios",
            "pedidos": "/pedidos",
            "login": "/login",
            "relatorios": "/relatorios/vendas",
            "health": "/health",
        },
    })


def health_check():
    get_db().execute("SELECT 1")
    return jsonify({
        "status": "ok",
        "database": "connected",
        "counts": relatorio_model.contagens(),
        "versao": Settings.VERSION,
        "ambiente": Settings.ENVIRONMENT,
    }), 200
