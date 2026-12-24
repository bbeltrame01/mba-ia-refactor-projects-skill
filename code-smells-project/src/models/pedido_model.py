from src.database.connection import get_db


def _itens_por_pedido(pedido_ids):
    """Uma única query (JOIN) para todos os itens, evitando N+1."""
    if not pedido_ids:
        return {}
    marcadores = ",".join("?" * len(pedido_ids))
    rows = get_db().execute(
        "SELECT i.pedido_id, i.produto_id, i.quantidade, i.preco_unitario, p.nome AS produto_nome "
        "FROM itens_pedido i LEFT JOIN produtos p ON p.id = i.produto_id "
        f"WHERE i.pedido_id IN ({marcadores}) ORDER BY i.id",
        list(pedido_ids),
    ).fetchall()
    agrupados = {}
    for row in rows:
        agrupados.setdefault(row["pedido_id"], []).append({
            "produto_id": row["produto_id"],
            "produto_nome": row["produto_nome"] if row["produto_nome"] is not None else "Desconhecido",
            "quantidade": row["quantidade"],
            "preco_unitario": row["preco_unitario"],
        })
    return agrupados


def _montar_pedidos(rows):
    itens = _itens_por_pedido([row["id"] for row in rows])
    return [{
        "id": row["id"],
        "usuario_id": row["usuario_id"],
        "status": row["status"],
        "total": row["total"],
        "criado_em": row["criado_em"],
        "itens": itens.get(row["id"], []),
    } for row in rows]


def listar_por_usuario(usuario_id):
    rows = get_db().execute("SELECT * FROM pedidos WHERE usuario_id = ?", (usuario_id,)).fetchall()
    return _montar_pedidos(rows)


def listar_todos():
    rows = get_db().execute("SELECT * FROM pedidos").fetchall()
    return _montar_pedidos(rows)


def criar(usuario_id, itens):
    db = get_db()
    produtos = []
    total = 0
    for item in itens:
        produto = db.execute("SELECT * FROM produtos WHERE id = ?", (item["produto_id"],)).fetchone()
        if produto is None:
            return {"erro": "Produto " + str(item["produto_id"]) + " não encontrado"}
        if produto["estoque"] < item["quantidade"]:
            return {"erro": "Estoque insuficiente para " + produto["nome"]}
        total = total + (produto["preco"] * item["quantidade"])
        produtos.append(produto)

    try:
        cursor = db.execute(
            "INSERT INTO pedidos (usuario_id, status, total) VALUES (?, 'pendente', ?)",
            (usuario_id, total),
        )
        pedido_id = cursor.lastrowid
        for item, produto in zip(itens, produtos):
            db.execute(
                "INSERT INTO itens_pedido (pedido_id, produto_id, quantidade, preco_unitario) VALUES (?, ?, ?, ?)",
                (pedido_id, item["produto_id"], item["quantidade"], produto["preco"]),
            )
            db.execute(
                "UPDATE produtos SET estoque = estoque - ? WHERE id = ?",
                (item["quantidade"], item["produto_id"]),
            )
        db.commit()
    except Exception:
        db.rollback()
        raise
    return {"pedido_id": pedido_id, "total": total}


def atualizar_status(pedido_id, novo_status):
    db = get_db()
    db.execute("UPDATE pedidos SET status = ? WHERE id = ?", (novo_status, pedido_id))
    db.commit()
    return True
