================================
ARCHITECTURE AUDIT REPORT
================================

Project: task-manager-api
Stack:   Python + Flask 3.0.0 (Flask-SQLAlchemy 3.1.1, flask-cors 4.0.0, SQLite)
Files:   15 analyzed | ~1158 lines of code
Date:    2026-11-02

## Summary
CRITICAL: 2 | HIGH: 5 | MEDIUM: 6 | LOW: 4

## Findings

### [CRITICAL] AP-02 · Credenciais/segredos hardcoded
File: app.py:13; services/notification_service.py:7-10
Description: `SECRET_KEY` fixa em app.py:13 (`"su****23"`) e credenciais SMTP em notification_service.py:9-10 (`email_user` e `email_password`, `"se****23"`).
Impact: vazamento por repositório; credenciais reutilizáveis.
Recommendation: `config/settings.py` lendo variáveis de ambiente; remover o serviço morto ou ler credenciais do ambiente (P-02).

### [CRITICAL] AP-03 · Endpoints destrutivos e relatórios sem autenticação
File: routes/user_routes.py:133-151; routes/report_routes.py:12-101, 103-155
Description: `DELETE /users/<id>` apaga o usuário e todas as suas tasks (user_routes.py:140-142), e `GET /reports/summary` e `GET /reports/user/<id>` expõem estatísticas, nomes e e-mails, sem token. Nenhuma rota do projeto verifica credenciais.
Impact: exclusão de dados e vazamento de informação por qualquer cliente.
Recommendation: `require_admin` com `ADMIN_TOKEN` (ausente ⇒ 401) nessas rotas (P-03).

### [HIGH] AP-05 · Hash de senha devolvido pela API
File: models/user.py:16-25; routes/user_routes.py:33, 85, 129, 209
Description: `User.to_dict` inclui o campo `password` (linha 21), que sai em `GET /users/<id>`, `POST /users`, `PUT /users/<id>` e na resposta de `/login`.
Impact: exposição de credenciais.
Recommendation: remover `password` da serialização (P-07).

### [HIGH] AP-06 · Senha com MD5 sem salt
File: models/user.py:27-32
Description: `set_password` e `check_password` usam `hashlib.md5(pwd.encode()).hexdigest()`.
Impact: hashes quebráveis com tabelas pré-computadas.
Recommendation: `generate_password_hash`/`check_password_hash` e seeds com hash (P-06).

### [HIGH] AP-07 · Token de login falso
File: routes/user_routes.py:207-211
Description: `/login` devolve `'fake-jwt-token-' + str(user.id)`, previsível e não verificável; a `SECRET_KEY` nunca assina nada.
Impact: qualquer cliente forja o token de qualquer usuário.
Recommendation: token assinado com `itsdangerous`, mantendo a chave `token` (P-06).

### [HIGH] AP-10 · Debug ligado com host 0.0.0.0
File: app.py:34
Description: `app.run(debug=True, host='0.0.0.0', port=5000)`.
Impact: debugger Werkzeug exposto na rede.
Recommendation: `DEBUG` por ambiente, desligado por padrão (P-02).

### [HIGH] AP-08 · Lógica de negócio nas rotas e camada de serviços morta
File: routes/task_routes.py:11-62, 85-154, 156-223, 273-298; routes/user_routes.py:153-183; routes/report_routes.py:12-101; services/notification_service.py:1-48
Description: as rotas implementam validação, regras de overdue, estatísticas e persistência diretamente (ex.: `get_tasks` serializa manualmente e consulta usuário/categoria, task_routes.py:11-62); `NotificationService` nunca é importado (grep sem ocorrências), e `utils/helpers.py` repete validações já feitas inline.
Impact: regras não testáveis sem HTTP e duplicadas; camada de serviços ignorada.
Recommendation: controllers/services finos e rotas só de mapeamento (P-05).

### [MEDIUM] AP-13 · Regra de overdue duplicada
File: routes/task_routes.py:30-38, 71-80, 283-287; routes/report_routes.py:33-43, 132-135; routes/user_routes.py:171-180; models/task.py:50-60
Description: a regra `due_date < agora e status não é done/cancelled` aparece 6 vezes nas rotas e uma vez em `Task.is_overdue`, que não é usado; listas de status e papéis também repetidas (task_routes.py:110, 177; user_routes.py:71, 120; models/task.py:39; helpers.py:75, 110-111).
Impact: comportamento inconsistente e correções em vários pontos.
Recommendation: um único `Task.is_overdue()` usado por todos (P-05, P-11).

### [MEDIUM] AP-12 · Queries N+1
File: routes/task_routes.py:41-57; routes/report_routes.py:55-61, 160-164; routes/user_routes.py:22
Description: `get_tasks` faz `User.query.get`/`Category.query.get` por task; o resumo faz `Task.query.filter_by` por usuário; `GET /categories` conta tasks por categoria em loop; `GET /users` acessa `len(u.tasks)` (lazy load) por usuário.
Impact: latência cresce com o volume.
Recommendation: JOIN/`joinedload` ou agregações com `group_by` (P-10).

### [MEDIUM] AP-DEP · APIs deprecated (Model.query.get e datetime.utcnow)
File: `Model.query.get()` em routes/report_routes.py:105, 192, 213; routes/task_routes.py:42, 51, 67, 117, 122, 158, 188, 195, 227; routes/user_routes.py:29, 94, 136, 155. `datetime.utcnow()` em models/category.py:11; models/task.py:15, 16, 52; models/user.py:14; routes/report_routes.py:35, 42, 45, 71, 133; routes/task_routes.py:31, 72, 215, 285; routes/user_routes.py:172; services/notification_service.py:35; utils/helpers.py:38; seed.py:66-67, 69-70, 74
Description: `Query.get()` é API legada no SQLAlchemy 2.0 e `datetime.utcnow()` é deprecated desde o Python 3.12.
Impact: warnings hoje e quebra em versões futuras.
Recommendation: `db.session.get(Model, id)` e um helper único `utc_now()` com datas sem fuso (P-13).

### [MEDIUM] AP-14 · Validação fraca e `except:` nu
File: routes/task_routes.py:62, 113, 137, 182, 204, 236, 261, 264; routes/user_routes.py:130, 149; routes/report_routes.py:186, 196-197, 207, 221; utils/helpers.py:46, 49, 88
Description: 12 blocos `except:` sem tipo (9 nas rotas e 3 em helpers.py) engolem erros (task_routes.py:62 devolve "Erro interno" genérico para qualquer falha); `priority < 1` com valor não numérico estoura (linhas 113, 182); `int(priority)`/`int(user_id)` na busca sem tratamento gera 500 (261, 264); `update_category` testa `'name' in data` sem checar `data is None` (report_routes.py:196-197).
Impact: erros engolidos, 500 para entrada inválida.
Recommendation: validação de tipos, exceções específicas e error handler central (P-12).

### [MEDIUM] AP-15 · Dependências com avisos conhecidos, sem lockfile e declaradas sem uso
File: requirements.txt:1-6
Description: `flask==3.0.0`, `flask-cors==4.0.0`, `requests==2.31.0`, `marshmallow==3.20.1`, `python-dotenv==1.0.0` (versões apontadas no PRD como tendo CVEs conhecidos; IDs não verificados aqui — usar `pip-audit`); sem lockfile; `marshmallow`, `requests` e `python-dotenv` nunca são importados (grep sem ocorrências).
Impact: superfície de ataque e builds não reproduzíveis.
Recommendation: apenas reportar (fora do escopo atualizar).

### [MEDIUM] AP-07 · Demais rotas sem autorização (limitação aceita)
File: routes/task_routes.py:11-299; routes/user_routes.py:10-183; routes/report_routes.py:157-223
Description: mesmo após proteger as rotas sensíveis, as rotas restantes (incl. `PUT /users/<id>` que altera `role`, user_routes.py:119-122) continuam sem autorização.
Impact: escalonamento de privilégio possível; aceito por estar fora do escopo.
Recommendation: autenticação/autorização completa em iteração futura.

### [LOW] AP-17 · Código morto e imports não usados
File: services/notification_service.py:1-48; utils/helpers.py:9-116; app.py:7; routes/task_routes.py:7; routes/user_routes.py:5-6; routes/report_routes.py:7-8; models/task.py:3
Description: `NotificationService` nunca é importado; em helpers só `parse_date` é referenciado (dentro do próprio `process_task_data`, que também não é usado) e `format_date`/`calculate_percentage` são importados em report_routes.py:7 sem uso; imports `os, sys, json` (app.py:7), `json, os, sys, time` (task_routes.py:7), `hashlib, json` (user_routes.py:6), `json` (report_routes.py:8) e `json` (models/task.py:3) não são usados.
Impact: ruído e falsa sensação de cobertura.
Recommendation: remover/ligar (P-11).

### [LOW] AP-18 · Magic numbers/strings
File: routes/task_routes.py:110, 113, 177, 182; models/task.py:39, 46; routes/user_routes.py:64, 71, 115, 120
Description: status, faixa de prioridade 1-5, papéis e tamanho mínimo de senha soltos nas rotas, apesar de `VALID_STATUSES`, `VALID_ROLES` e `MIN_PASSWORD_LENGTH` existirem sem uso em utils/helpers.py:110-116.
Impact: regras divergentes e difíceis de alterar.
Recommendation: constantes únicas (P-11).

### [LOW] AP-19 · `print` em vez de logging
File: routes/task_routes.py:149, 153, 219, 234; routes/user_routes.py:83, 89, 147; utils/helpers.py:39-41
Description: eventos de aplicação por `print`.
Impact: sem níveis e sem controle de saída.
Recommendation: módulo `logging` (P-11).

### [LOW] AP-20 · CRUD de categorias dentro do módulo de relatórios
File: routes/report_routes.py:157-223
Description: `GET/POST/PUT/DELETE /categories` vivem em `report_routes.py`, blueprint `reports`.
Impact: baixa coesão e difícil descoberta.
Recommendation: `category_routes`/`category_controller` próprios (P-04).

## Deprecated APIs
- `Model.query.get()` — 16 ocorrências (ver AP-DEP) → `db.session.get(Model, id)`
- `datetime.utcnow()` — ver AP-DEP → helper `utc_now()`

## Accepted limitations (não corrigidas pela skill)
- CVEs de dependências apenas reportadas (AP-15).
- Autorização completa nas demais rotas fora do escopo (AP-07).

================================
Total: 17 findings
================================

Phase 2 complete. Proceed with refactoring (Phase 3)? [y/n]  → resposta: y

---

# Phase 3 — Resultado

## Re-audit (after Phase 3)
CRITICAL: 0 | HIGH: 0 | MEDIUM: 2 | LOW: 0
- Remanescentes [MEDIUM]: AP-15 (`requirements.txt:1-6`, CVEs apenas reportados) e AP-07 (rotas restantes sem autorização, limitação aceita pelo PRD; `PUT /users/<id>` ainda aceita `role`).
- Verificação estática: nenhum `utcnow`, `.query.get(`, `md5`, `fake-jwt`, `except:` nem `print(` fora de `seed.py`; `python -W error::DeprecationWarning -c "import app"` sem avisos.

## Expected security differences (contrato original vs. refatorado)
| Endpoint | Antes | Depois |
|---|---|---|
| `GET /users/<id>`, `POST /users`, `PUT /users/<id>`, `POST /login` (campo `user`) | devolvia `password` (hash MD5) | chave `password` removida |
| `POST /login` | `token` = `fake-jwt-token-<id>` | `token` assinado com `itsdangerous` (chave `token` mantida) |
| `DELETE /users/<id>`, `GET /reports/summary`, `GET /reports/user/<id>` | abertos | 401 sem `X-Admin-Token` válido (ou sem `ADMIN_TOKEN`) |
| senhas | MD5 sem sal | `werkzeug.security` (seed atualizado; bancos antigos devem ser repopulados com `python seed.py`) |
| debug | ligado | desligado por padrão |

Mudanças fora de segurança: `priority`/`user_id` não numéricos na busca ou prioridade não numérica agora respondem 400 (antes 500); falhas de banco respondem `{"error": "Erro interno"}` via handler central; `/health` usa UTC; `NotificationService` (nunca importado, com credenciais SMTP) e `utils/helpers.py` (sem uso) foram removidos; CRUD de categorias saiu de `report_routes.py` para `category_routes.py`.

## Validation log
Evidências: `reports/evidence/p3-compare.txt`, `reports/evidence/p3-boot.log`.
- ✓ Application boots without errors (`python app.py`, porta 5000, após `python seed.py`)
- ✓ 25 chamadas de teste cobrindo os 22 endpoints: mesmo status em todas; 21 sem diferença de chaves + 4 diferenças esperadas (campo `password`)
- ✓ `DELETE /users/<id>`, `GET /reports/summary`, `GET /reports/user/<id>` → 401 sem token
- ✓ `/login` devolve token assinado; resposta sem hash
- ✓ Porta 5000 liberada
- ✓ Zero CRITICAL/HIGH remanescentes
