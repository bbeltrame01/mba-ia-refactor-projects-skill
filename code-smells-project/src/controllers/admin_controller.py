import logging

from flask import jsonify, request

from src.config.settings import Settings
from src.database.connection import get_db

logger = logging.getLogger(__name__)

TABELAS_RESET = ("itens_pedido", "pedidos", "produtos", "usuarios")


def reset_database():
    db = get_db()
    for tabela in TABELAS_RESET:
        db.execute(f"DELETE FROM {tabela}")
    db.commit()
    logger.warning("Banco de dados resetado via /admin/reset-db")
    return jsonify({"mensagem": "Banco de dados resetado", "sucesso": True}), 200


def executar_query():
    if not Settings.ENABLE_ADMIN_QUERY:
        return jsonify({"erro": "Recurso desabilitado"}), 404

    dados = request.get_json(silent=True) or {}
    query = dados.get("sql", "")
    if not query:
        return jsonify({"erro": "Query não informada"}), 400

    db = get_db()
    try:
        cursor = db.execute(query)
        if query.strip().upper().startswith("SELECT"):
            return jsonify({"dados": [dict(row) for row in cursor.fetchall()], "sucesso": True}), 200
        db.commit()
        return jsonify({"mensagem": "Query executada", "sucesso": True}), 200
    except Exception as exc:
        db.rollback()
        logger.warning("Falha em /admin/query: %s", exc)
        return jsonify({"erro": "Falha ao executar a query"}), 500
