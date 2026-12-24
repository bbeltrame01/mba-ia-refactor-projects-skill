from werkzeug.security import check_password_hash, generate_password_hash

from src.database.connection import get_db

# Nunca inclui senha/hash na serialização.
COLUNAS_PUBLICAS = ("id", "nome", "email", "tipo", "criado_em")


def _serializar(row):
    return {coluna: row[coluna] for coluna in COLUNAS_PUBLICAS}


def listar():
    rows = get_db().execute("SELECT * FROM usuarios").fetchall()
    return [_serializar(row) for row in rows]


def buscar_por_id(usuario_id):
    row = get_db().execute("SELECT * FROM usuarios WHERE id = ?", (usuario_id,)).fetchone()
    return _serializar(row) if row else None


def autenticar(email, senha):
    # O e-mail não é único no schema: confere a senha de cada usuário com esse e-mail.
    rows = get_db().execute("SELECT * FROM usuarios WHERE email = ? ORDER BY id", (email,)).fetchall()
    for row in rows:
        if check_password_hash(row["senha"], senha):
            return {"id": row["id"], "nome": row["nome"], "email": row["email"], "tipo": row["tipo"]}
    return None


def criar(nome, email, senha, tipo="cliente"):
    db = get_db()
    cursor = db.execute(
        "INSERT INTO usuarios (nome, email, senha, tipo) VALUES (?, ?, ?, ?)",
        (nome, email, generate_password_hash(senha), tipo),
    )
    db.commit()
    return cursor.lastrowid
