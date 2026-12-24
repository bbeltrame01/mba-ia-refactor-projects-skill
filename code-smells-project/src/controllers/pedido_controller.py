import logging

from flask import jsonify, request

from src.config.settings import STATUS_PEDIDO_VALIDOS
from src.models import pedido_model

logger = logging.getLogger(__name__)


def _id_valido(valor):
    return isinstance(valor, int) or (isinstance(valor, str) and valor.isdecimal())


def _itens_validos(itens):
    return isinstance(itens, list) and all(
        isinstance(item, dict)
        and _id_valido(item.get("produto_id"))
        and isinstance(item.get("quantidade"), (int, float))
        and item["quantidade"] > 0
        for item in itens
    )


def criar_pedido():
    dados = request.get_json(silent=True)
    if not dados or not isinstance(dados, dict):
        return jsonify({"erro": "Dados inválidos"}), 400

    usuario_id = dados.get("usuario_id")
    itens = dados.get("itens", [])
    if not usuario_id:
        return jsonify({"erro": "Usuario ID é obrigatório"}), 400
    if not itens:
        return jsonify({"erro": "Pedido deve ter pelo menos 1 item"}), 400
    if not _itens_validos(itens):
        return jsonify({"erro": "Itens inválidos: informe produto_id e quantidade positivos"}), 400

    resultado = pedido_model.criar(usuario_id, itens)
    if "erro" in resultado:
        return jsonify({"erro": resultado["erro"], "sucesso": False}), 400

    logger.info("Pedido %s criado para usuario %s (notificações e-mail/SMS/push enfileiradas)",
                resultado["pedido_id"], usuario_id)
    return jsonify({"dados": resultado, "sucesso": True, "mensagem": "Pedido criado com sucesso"}), 201


def listar_pedidos_usuario(usuario_id):
    return jsonify({"dados": pedido_model.listar_por_usuario(usuario_id), "sucesso": True}), 200


def listar_todos_pedidos():
    return jsonify({"dados": pedido_model.listar_todos(), "sucesso": True}), 200


def atualizar_status_pedido(pedido_id):
    dados = request.get_json(silent=True) or {}
    novo_status = dados.get("status", "")
    if novo_status not in STATUS_PEDIDO_VALIDOS:
        return jsonify({"erro": "Status inválido"}), 400

    pedido_model.atualizar_status(pedido_id, novo_status)
    if novo_status == "aprovado":
        logger.info("Pedido %s aprovado: preparar envio", pedido_id)
    if novo_status == "cancelado":
        logger.info("Pedido %s cancelado: devolver estoque", pedido_id)
    return jsonify({"sucesso": True, "mensagem": "Status atualizado"}), 200
