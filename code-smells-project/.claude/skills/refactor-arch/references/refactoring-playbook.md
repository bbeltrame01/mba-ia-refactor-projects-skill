# Playbook de refatoração (Fase 3)

Cada padrão mostra **antes/depois**. Os exemplos usam Python/Flask e Node/Express porque são os runtimes comuns, mas o raciocínio vale para qualquer stack: traduza para o idioma do projeto-alvo. Preserve sempre rotas, métodos, status e chaves do JSON.

Ordem recomendada de aplicação: P-02 → P-01 → P-06 → P-04/P-05 → P-03/P-12 → P-07 → P-08/P-09/P-10 → P-13 → P-11.

---

## P-01 · Queries parametrizadas (AP-01)

Antes (Python):
```python
cursor.execute("SELECT * FROM usuarios WHERE email = '" + email + "' AND senha = '" + senha + "'")
```
Depois:
```python
cursor.execute("SELECT * FROM usuarios WHERE email = ?", (email,))
# senha: busca por e-mail e confere o hash em código (ver P-06)
```
Busca com LIKE e filtros dinâmicos — monte a cláusula com fragmentos fixos e uma lista de parâmetros:
```python
sql, params = "SELECT * FROM produtos WHERE 1=1", []
if termo:
    sql += " AND (nome LIKE ? OR descricao LIKE ?)"; params += [f"%{termo}%"] * 2
if categoria:
    sql += " AND categoria = ?"; params.append(categoria)
cursor.execute(sql, params)
```
Node: `db.get("SELECT ... WHERE id = ?", [id], cb)` (nunca template string com a variável).
Identificadores dinâmicos (tabela/coluna) nunca vêm da entrada: use allowlist.

## P-02 · Configuração e segredos em módulo de config (AP-02, AP-10)

Antes:
```python
app.config["SECRET_KEY"] = "minha-chave-super-secreta-123"
app.run(host="0.0.0.0", port=5000, debug=True)
```
Depois (`src/config/settings.py`):
```python
import os

class Settings:
    SECRET_KEY = os.environ.get("SECRET_KEY", "")
    ADMIN_TOKEN = os.environ.get("ADMIN_TOKEN", "")
    DB_PATH = os.environ.get("DB_PATH", "loja.db")
    HOST = os.environ.get("HOST", "0.0.0.0")
    PORT = int(os.environ.get("PORT", "5000"))
    DEBUG = os.environ.get("DEBUG", "0").lower() in ("1", "true")
    ENABLE_ADMIN_QUERY = os.environ.get("ENABLE_ADMIN_QUERY", "0").lower() in ("1", "true")
```
Node (`src/config/settings.js`):
```js
module.exports = {
  port: Number(process.env.PORT || 3000),
  adminToken: process.env.ADMIN_TOKEN || '',
  paymentGatewayKey: process.env.PAYMENT_GATEWAY_KEY || '',
  smtpUser: process.env.SMTP_USER || '',
};
```
`/health` e qualquer resposta **nunca** devolvem `secret_key`, `debug` ou caminhos internos. Se a `SECRET_KEY` for necessária e ausente, gere uma efêmera em runtime (`secrets.token_hex(32)`) em vez de um literal.

## P-03 · Proteção mínima de endpoints sensíveis por token de admin (AP-03, AP-07)

Antes:
```python
@app.route("/admin/reset-db", methods=["POST"])
def reset_database(): ...   # qualquer um apaga tudo
```
Depois (`middlewares/auth.py`):
```python
import hmac
from functools import wraps
from flask import request, jsonify
from config.settings import Settings

def require_admin(fn):
    @wraps(fn)
    def wrapper(*args, **kwargs):
        expected = Settings.ADMIN_TOKEN
        given = request.headers.get("X-Admin-Token", "")
        if not expected or not hmac.compare_digest(given, expected):
            return jsonify({"erro": "Não autorizado", "sucesso": False}), 401
        return fn(*args, **kwargs)
    return wrapper
```
Node:
```js
const crypto = require('crypto');
module.exports = (adminToken) => (req, res, next) => {
  const given = Buffer.from(req.get('X-Admin-Token') || '');
  const expected = Buffer.from(adminToken || '');
  if (!expected.length || given.length !== expected.length || !crypto.timingSafeEqual(given, expected))
    return res.status(401).json({ error: 'Unauthorized' });
  next();
};
```
Regras: `ADMIN_TOKEN` ausente ⇒ 401 sempre. Endpoints que executam SQL arbitrário (`/admin/query`) ficam **desligados por padrão** (flag `ENABLE_ADMIN_QUERY`; desligado ⇒ 404) e, ligados, exigem o token. Aplique o middleware somente nas rotas sensíveis listadas nos findings AP-03; não proteja as demais (contrato preservado).

## P-04 · Quebrar God Class / God File por responsabilidade (AP-04, AP-16, AP-20)

Antes (Node):
```js
class AppManager {
  constructor() { this.db = new sqlite3.Database(':memory:'); }
  initDb() { /* schema + seed */ }
  setupRoutes(app) { app.post('/api/checkout', /* 50 linhas de negócio+SQL+pagamento */); ... }
}
```
Depois:
```
src/config/settings.js
src/database/{connection.js, schema.js}
src/models/{user,course,enrollment,payment,audit}_model.js
src/controllers/{checkout,admin,user}_controller.js
src/routes/index.js            # View
src/middlewares/{auth,errorHandler}.js
src/app.js                     # composition root (createApp)
```
A conexão é criada em `database/connection.js` e **injetada** nos models (`createUserModel(db)`), controllers recebem os models. Separe domínios misturados (ex.: CRUD de categorias fora de `report_routes`).

## P-05 · Mover lógica de negócio das rotas para controllers/services e eliminar duplicação (AP-08, AP-13)

Antes (a mesma regra em 5 rotas):
```python
if t.due_date:
    if t.due_date < datetime.utcnow():
        if t.status != 'done' and t.status != 'cancelled':
            task_data['overdue'] = True
```
Depois — regra única no model e rota fina:
```python
# models/task.py
def is_overdue(self):
    return bool(self.due_date and self.due_date < utc_now()
                and self.status not in ('done', 'cancelled'))

# controllers/task_controller.py
def get_task(task_id):
    task = db.session.get(Task, task_id)
    if not task:
        raise NotFound("Task não encontrada")
    data = task.to_dict(); data['overdue'] = task.is_overdue()
    return jsonify(data), 200

# routes/task_routes.py
task_bp.add_url_rule('/tasks/<int:task_id>', view_func=task_controller.get_task, methods=['GET'])
```
Mantenha exatamente as chaves do JSON de cada rota (algumas incluem `overdue`, outras não).

## P-06 · Hash de senha forte sem dependência nova (AP-05, AP-06)

Antes: `hashlib.md5(pwd.encode()).hexdigest()` / senha em texto puro / `badCrypto`.
Depois (Python):
```python
from werkzeug.security import generate_password_hash, check_password_hash
user.password = generate_password_hash(pwd)          # scrypt/pbkdf2 com salt
ok = check_password_hash(user.password, pwd)
```
Node:
```js
const crypto = require('crypto');
function hashPassword(pwd) {
  const salt = crypto.randomBytes(16).toString('hex');
  return `${salt}:${crypto.scryptSync(pwd, salt, 64).toString('hex')}`;
}
function verifyPassword(pwd, stored) {
  const [salt, hash] = stored.split(':');
  const given = crypto.scryptSync(pwd, salt, 64);
  return crypto.timingSafeEqual(given, Buffer.from(hash, 'hex'));
}
```
**Atualize os seeds** para gravar senhas já com hash (senhas antigas deixam de valer — registrar como limitação). Login: busque por e-mail e verifique o hash em código, nunca no SQL. `/login` com token assinado (Flask): `itsdangerous.URLSafeTimedSerializer(SECRET_KEY).dumps({"uid": user.id})`, mantendo a chave `token` na resposta.

## P-07 · Parar de expor dados sensíveis em respostas e logs (AP-05, AP-14)

Antes:
```python
"senha": row["senha"]            # em listagens/consultas
console.log(`Processando cartão ${cc} na chave ${config.paymentGatewayKey}`);
```
Depois: serialize com **allowlist** de campos (sem senha/hash) e logue apenas dado não sensível:
```js
logger.info('Processando pagamento', { last4: cc.slice(-4) });   // nunca cartão inteiro nem chave
```
Respostas de erro 500 devolvem mensagem genérica; o detalhe vai para o logger.

## P-08 · Remover estado global mutável / conexão global (AP-09, AP-16)

Antes:
```python
db_connection = None
def get_db():
    global db_connection
    if db_connection is None:
        db_connection = sqlite3.connect(db_path, check_same_thread=False)
```
Depois — conexão por requisição (Flask `g`) fechada no teardown, ou pool/objeto injetado:
```python
from flask import g
def get_db():
    if "db" not in g:
        g.db = sqlite3.connect(Settings.DB_PATH)
        g.db.row_factory = sqlite3.Row
    return g.db

def close_db(_exc=None):
    db = g.pop("db", None)
    if db is not None:
        db.close()
# app.teardown_appcontext(close_db); schema/seed em init_db() chamado na factory
```
Banco **em memória** (ex.: `:memory:` no Node) existe só enquanto a conexão vive: mantenha **uma** conexão criada na composition root e injetada, não global de módulo. Caches globais: encapsule em classe com limite (LRU/TTL) ou remova se não são lidos.

## P-09 · Transações e integridade referencial (AP-11)

Antes:
```js
db.run("INSERT INTO enrollments ...", cb1 /* aninha INSERT payments, INSERT audit */);
db.run("DELETE FROM users WHERE id = ?", [id], () => res.send("... ficaram sujos no banco"));
```
Depois:
```js
await run('BEGIN');
try {
  const enr = await run('INSERT INTO enrollments (user_id, course_id) VALUES (?, ?)', [userId, cid]);
  await run('INSERT INTO payments (enrollment_id, amount, status) VALUES (?, ?, ?)', [enr.lastID, price, 'PAID']);
  await run('COMMIT');
} catch (e) { await run('ROLLBACK'); throw e; }
```
Exclusão em cascata explícita dentro da transação (pagamentos → matrículas → usuário). Python: `with conn:` (commit/rollback automático). Mantenha mensagens/status originais de sucesso; o corpo de texto de `DELETE /api/users/:id` pode deixar de mencionar "sujos" — registre se mudar.

## P-10 · Eliminar N+1 com JOIN / consulta em lote (AP-12)

Antes:
```python
for row in pedidos:
    cursor2.execute("SELECT * FROM itens_pedido WHERE pedido_id = " + str(row["id"]))
    for item in itens:
        cursor3.execute("SELECT nome FROM produtos WHERE id = " + str(item["produto_id"]))
```
Depois:
```python
cursor.execute("""
    SELECT i.pedido_id, i.produto_id, i.quantidade, i.preco_unitario, p.nome AS produto_nome
    FROM itens_pedido i LEFT JOIN produtos p ON p.id = i.produto_id
    WHERE i.pedido_id IN ({})""".format(",".join("?" * len(ids))), ids)
# agrupar por pedido_id em dict e montar a resposta com as mesmas chaves
```
ORM: `joinedload`/`selectinload` ou `group_by` com `func.count`. Node: um `JOIN` + agregação em memória, ou `IN (...)` parametrizado. `produto_nome` ausente continua `"Desconhecido"`.

## P-11 · Constantes nomeadas, logging e limpeza (AP-13, AP-17, AP-18, AP-19)

Antes:
```python
if faturamento > 10000: desconto = faturamento * 0.1
print("Produto criado com ID: " + str(id))
import json, os, sys   # nunca usados
```
Depois:
```python
DISCOUNT_TIERS = ((10000, 0.10), (5000, 0.05), (1000, 0.02))
def calcular_desconto(faturamento):
    return next((faturamento * rate for limit, rate in DISCOUNT_TIERS if faturamento > limit), 0)

logger.info("Produto criado id=%s", id)
```
Remova imports e funções sem referência (confirme com `grep` antes), renomeie variáveis de uma letra (`u,e,p,cid,cc` → `name,email,password,course_id,card_number`) e centralize listas de status/papéis/limites em `constants`.

## P-12 · Tratamento de erro centralizado e validação de entrada (AP-14)

Antes:
```python
def listar_produtos():
    try: ...
    except Exception as e:
        return jsonify({"erro": str(e)}), 500          # repetido em cada handler
dados = request.get_json(); dados.get("sql")           # estoura se corpo vazio
```
Depois:
```python
# middlewares/error_handler.py
class AppError(Exception):
    def __init__(self, message, status=400): self.message, self.status = message, status

def register_error_handlers(app):
    @app.errorhandler(AppError)
    def _app_error(e): return jsonify({"erro": e.message, "sucesso": False}), e.status
    @app.errorhandler(404)
    def _nf(_e): return jsonify({"erro": "Recurso não encontrado"}), 404
    @app.errorhandler(Exception)
    def _unexpected(e):
        app.logger.exception("unhandled")
        return jsonify({"erro": "Erro interno do servidor"}), 500
```
Express: middleware de 4 argumentos `(err, req, res, next)` registrado por último; handlers `async` com wrapper que chama `next(err)`. Use `request.get_json(silent=True) or {}` e valide tipos antes de comparar. **Mantenha o formato da chave de erro de cada projeto** (`erro` vs `error`) e os status originais (400/404/401/500).

## P-13 · APIs deprecated (catálogo → substituição)

Antes:
```python
user = User.query.get(user_id)
created_at = db.Column(db.DateTime, default=datetime.utcnow)
if t.due_date < datetime.utcnow(): ...
```
Depois — helper único (`utils/time.py`) e `db.session.get`:
```python
from datetime import datetime, timezone

def utc_now():
    """UTC 'naive' (sem tzinfo) — mantém compatibilidade com colunas DateTime já gravadas sem fuso."""
    return datetime.now(timezone.utc).replace(tzinfo=None)

user = db.session.get(User, user_id)
created_at = db.Column(db.DateTime, default=utc_now)
```
Todas as datas do projeto passam por `utc_now()`; nunca misture naive com aware em comparações. Node: `new Buffer(x)` → `Buffer.from(x)`.

---

## Checklist de fim de refatoração
- [ ] Nenhum segredo hardcoded fora de `config/` (grep por `password|secret|key|token` com literal).
- [ ] Nenhum SQL concatenado (grep por `execute(` + `+`/`f"`/`${`).
- [ ] Endpoints sensíveis → 401 sem token; `ADMIN_TOKEN` vazio → 401.
- [ ] `/health` sem segredo; respostas sem senha/hash; logs sem cartão/chave.
- [ ] Entry point original preservado (`python app.py` / `npm start`), mesma porta, debug desligado.
- [ ] Contrato idêntico à baseline, exceto as diferenças de segurança listadas.
