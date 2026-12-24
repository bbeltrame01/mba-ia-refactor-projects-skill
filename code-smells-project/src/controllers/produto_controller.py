import logging

from flask import jsonify, request

from src.config.settings import CATEGORIAS_VALIDAS
from src.models import produto_model

logger = logging.getLogger(__name__)

NOME_MIN = 2
NOME_MAX = 200


def _numero(valor):
    return isinstance(valor, (int, float)) and not isinstance(valor, bool)


def _validar_produto(dados):
    """Regras comuns à criação e à atualização. Retorna (campos, erro)."""
    if not dados or not isinstance(dados, dict):
        return None, "Dados inválidos"
    if "nome" not in dados:
        return None, "Nome é obrigatório"
    if "preco" not in dados:
        return None, "Preço é obrigatório"
    if "estoque" not in dados:
        return None, "Estoque é obrigatório"

    nome = dados["nome"]
    preco = dados["preco"]
    estoque = dados["estoque"]
    categoria = dados.get("categoria", "geral")

    if not isinstance(nome, str):
        return None, "Nome deve ser texto"
    if not _numero(preco) or not _numero(estoque):
        return None, "Preço e estoque devem ser numéricos"
    if preco < 0:
        return None, "Preço não pode ser negativo"
    if estoque < 0:
        return None, "Estoque não pode ser negativo"

    return (nome, dados.get("descricao", ""), preco, estoque, categoria), None


def _validar_novo_produto(dados):
    """Regras comuns mais as que só a criação aplica: tamanho do nome e categoria."""
    campos, erro = _validar_produto(dados)
    if erro:
        return None, erro

    nome, _, _, _, categoria = campos
    if len(nome) < NOME_MIN:
        return None, "Nome muito curto"
    if len(nome) > NOME_MAX:
        return None, "Nome muito longo"
    if categoria not in CATEGORIAS_VALIDAS:
        return None, "Categoria inválida. Válidas: " + str(CATEGORIAS_VALIDAS)
    return campos, None


def listar_produtos():
    produtos = produto_model.listar()
    logger.info("Listando %d produtos", len(produtos))
    return jsonify({"dados": produtos, "sucesso": True}), 200


def buscar_produto(id):
    produto = produto_model.buscar_por_id(id)
    if produto:
        return jsonify({"dados": produto, "sucesso": True}), 200
    return jsonify({"erro": "Produto não encontrado", "sucesso": False}), 404


def criar_produto():
    campos, erro = _validar_novo_produto(request.get_json(silent=True))
    if erro:
        return jsonify({"erro": erro}), 400

    produto_id = produto_model.criar(*campos)
    logger.info("Produto criado com ID: %s", produto_id)
    return jsonify({"dados": {"id": produto_id}, "sucesso": True, "mensagem": "Produto criado"}), 201


def atualizar_produto(id):
    if not produto_model.buscar_por_id(id):
        return jsonify({"erro": "Produto não encontrado"}), 404

    campos, erro = _validar_produto(request.get_json(silent=True))
    if erro:
        return jsonify({"erro": erro}), 400

    produto_model.atualizar(id, *campos)
    return jsonify({"sucesso": True, "mensagem": "Produto atualizado"}), 200


def deletar_produto(id):
    if not produto_model.buscar_por_id(id):
        return jsonify({"erro": "Produto não encontrado"}), 404

    produto_model.deletar(id)
    logger.info("Produto %s deletado", id)
    return jsonify({"sucesso": True, "mensagem": "Produto deletado"}), 200


def buscar_produtos():
    termo = request.args.get("q", "")
    categoria = request.args.get("categoria", None)
    try:
        preco_min = float(request.args["preco_min"]) if request.args.get("preco_min") else None
        preco_max = float(request.args["preco_max"]) if request.args.get("preco_max") else None
    except ValueError:
        return jsonify({"erro": "preco_min e preco_max devem ser numéricos"}), 400

    resultados = produto_model.buscar(termo, categoria, preco_min, preco_max)
    return jsonify({"dados": resultados, "total": len(resultados), "sucesso": True}), 200
