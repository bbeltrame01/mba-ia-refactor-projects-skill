# Skill `refactor-arch` — Auditoria e Refatoração Arquitetural para MVC

Desafio técnico (MBA): uma Skill do Claude Code que analisa um projeto legado, audita anti-patterns, gera um relatório e, após confirmação, refatora para MVC e valida o resultado. O enunciado original está em [docs/Desafio.md](docs/Desafio.md) e o PRD em `docs/prds/`.

| Projeto | Stack | Relatório |
|---|---|---|
| `code-smells-project` | Python / Flask 3.1.1 — API de e-commerce | [reports/audit-project-1.md](reports/audit-project-1.md) |
| `ecommerce-api-legacy` | Node.js / Express 4 — LMS com checkout | [reports/audit-project-2.md](reports/audit-project-2.md) |
| `task-manager-api` | Python / Flask 3.0.0 — gerenciador de tarefas | [reports/audit-project-3.md](reports/audit-project-3.md) |

---

## 1. Análise Manual

Feita lendo todo o código dos três projetos antes de escrever a skill. Linhas conferidas com `grep -n`. Não é a lista completa de problemas, apenas os de maior impacto arquitetural (como o enunciado permite).

### 1.1 code-smells-project

| Sev. | Problema | Onde | Por que importa |
|---|---|---|---|
| CRITICAL | SQL montado por concatenação (login, busca, CRUD) | `models.py:28, 48-50, 109-111, 289-297` | SQL injection: bypass de login, leitura e destruição de dados |
| CRITICAL | `SECRET_KEY` hardcoded e devolvida no `/health` | `app.py:7`, `controllers.py:289` | Qualquer cliente lê o segredo da aplicação |
| CRITICAL | `/admin/reset-db` e `/admin/query` sem autenticação | `app.py:47-78` | Apagar tudo / executar SQL arbitrário remotamente |
| HIGH | Senhas em texto puro e devolvidas pela API | `models.py:83, 100, 126-129`, `database.py:76-78` | Vazamento imediato de todas as credenciais |
| HIGH | Debug ligado em `0.0.0.0` | `app.py:8, 88` | Debugger Werkzeug exposto (execução remota de código) |
| MEDIUM | N+1 na listagem de pedidos | `models.py:171-233` | Latência cresce com pedidos × itens |
| MEDIUM | Conexão SQLite global (`check_same_thread=False`) | `database.py:4-10` | Estado global compartilhado entre threads |
| LOW | Magic numbers (faixas de desconto) e `id` sombreando builtin | `models.py:256-262` | Regra difícil de localizar/alterar |
| LOW | `print` em vez de logging | `controllers.py:8, 57, 161, 208-210` | Sem níveis; e-mail do usuário em stdout |

### 1.2 ecommerce-api-legacy

| Sev. | Problema | Onde | Por que importa |
|---|---|---|---|
| CRITICAL | God class `AppManager` (banco + rotas + negócio + pagamento) | `src/AppManager.js:4-139` | Impossível testar em isolamento |
| CRITICAL | Credenciais e chave de gateway hardcoded | `src/utils.js:2-5` | Vazamento por repositório |
| CRITICAL | Cartão completo e chave do gateway no log | `src/AppManager.js:45` | Risco PCI/LGPD |
| CRITICAL | Relatório financeiro e exclusão de usuário sem auth | `src/AppManager.js:80-137` | Dados financeiros e contas expostos |
| HIGH | `badCrypto` como hash de senha | `src/utils.js:17-23` | Sem sal, 10 chars, previsível |
| HIGH | Checkout sem transação; exclusão deixa órfãos | `src/AppManager.js:50-63, 131-137` | Inconsistência de dados |
| MEDIUM | N+1 com callbacks aninhados e erros ignorados | `src/AppManager.js:89-127` | Latência e requisições penduradas |
| MEDIUM | Validação mínima, sem error handler central | `src/AppManager.js:35`, `src/app.js` | Erros inconsistentes |
| LOW | Variáveis `u, e, p, cid, cc` e regra mágica do cartão | `src/AppManager.js:29-33, 46` | Legibilidade |
| LOW | Estado global morto (`globalCache`, `totalRevenue`) | `src/utils.js:9-10` | Ruído / vazamento de memória |

### 1.3 task-manager-api

| Sev. | Problema | Onde | Por que importa |
|---|---|---|---|
| CRITICAL | Credenciais hardcoded (`SECRET_KEY`, SMTP) | `app.py:13`, `services/notification_service.py:7-10` | Vazamento por repositório |
| CRITICAL | `DELETE /users/<id>` e relatórios sem auth | `routes/user_routes.py:133-151`, `routes/report_routes.py:12-155` | Exclusão e vazamento por qualquer cliente |
| HIGH | MD5 sem sal e hash devolvido pela API | `models/user.py:21, 29-32` | Senhas quebráveis e expostas |
| HIGH | `/login` devolve `fake-jwt-token-<id>` | `routes/user_routes.py:207-211` | Token forjável |
| HIGH | Lógica de negócio nas rotas; `services/` nunca usado | `routes/task_routes.py:11-62`, `services/` | Regras não testáveis |
| MEDIUM | Regra de overdue copiada em 6 lugares | `routes/task_routes.py:30-38, 71-80, 283-287`, `report_routes.py:33-43, 132-135`, `user_routes.py:171-180` | Comportamento inconsistente |
| MEDIUM | N+1 e APIs deprecated (`Model.query.get`, `datetime.utcnow`) | `routes/task_routes.py:41-57`, 16 `query.get`, vários `utcnow` | Latência e quebra em versões futuras |
| LOW | CRUD de categorias dentro de `report_routes.py` | `routes/report_routes.py:157-223` | Baixa coesão |
| LOW | Imports e helpers mortos; `print` | `utils/helpers.py`, `routes/task_routes.py:7` | Ruído |

---

## 2. Construção da Skill

A skill vive em `.claude/skills/refactor-arch/` (idêntica nos 3 projetos):

```
.claude/skills/refactor-arch/
├── SKILL.md                              # orquestra as 3 fases (prompt)
└── references/
    ├── project-analysis.md               # heurísticas de stack, banco, domínio, arquitetura
    ├── anti-patterns-catalog.md          # 20 anti-patterns + APIs deprecated
    ├── audit-report-template.md          # formato do relatório
    ├── mvc-architecture-guidelines.md    # regras de Models / Views-Routes / Controllers
    └── refactoring-playbook.md           # 13 padrões com código antes/depois
```

**Decisões de design**
- `SKILL.md` é só o fluxo (o "o quê"); o conhecimento de domínio fica em `references/` (o "como"), lido no início de cada fase.
- Fase 2 termina em `[y/n]`: só a gravação do relatório é permitida antes da confirmação. A Fase 3 checa `git status`, grava uma **baseline** dos endpoints antes de editar e valida contra ela.
- Regras invariantes no topo do `SKILL.md`: nunca inventar finding, conferir cada linha com `grep -n`, mascarar credenciais, sem commit/push e sem comandos destrutivos, no máximo 3 tentativas de correção.
- Contrato preservado: rotas, métodos, status, chaves do JSON, comando de boot e porta. Diferenças só por segurança, listadas no relatório.

**Anti-patterns incluídos e por quê:** o catálogo cobre o que a análise manual encontrou (SQL injection, segredos, endpoints admin abertos, God class, hash fraco, token falso, estado global, debug ligado, falta de transação, N+1, duplicação, validação/erros, CVEs, código morto, magic numbers, `print`) e padrões comuns dessas famílias. Cada item tem **sinais de detecção acionáveis** (ex.: "`execute(` com `+`/f-string", "query dentro de `for`") e **contra-sinais** para evitar falso positivo. A seção de APIs deprecated cobre `Model.query.get`, `datetime.utcnow`, `new Buffer` etc.

**Agnosticismo de tecnologia:** nada na skill cita um projeto. As heurísticas são tabelas de sinais por linguagem/framework (Flask, Express, Django, Spring…); os padrões do playbook trazem exemplos em Python e Node e instruem a traduzir para o idioma do alvo. A skill foi escrita em `code-smells-project` e copiada sem alterações para os outros dois (`diff -r` sem diferenças).

**Desafios encontrados**
- Banco em memória no Node: a conexão precisa ser única (injetada) e as transações serializadas, senão requisições concorrentes se misturam.
- Preservar contrato × corrigir segurança: foi preciso listar explicitamente cada diferença esperada (chaves `senha`/`password`, `/health`, 401).
- Windows: o reloader do Flask deixa filhos presos na porta; o encerramento usa `taskkill //T //F` e confirma a porta livre.
- Layout parcial no projeto 3: o playbook manda preservar `models/` e `routes/` e criar só `config/`, `controllers/`, `middlewares/`.

---

## 3. Resultados

### 3.1 Findings antes/depois

| Projeto | Fase 2 (CRIT/HIGH/MED/LOW) | Total | Após Fase 3 (CRIT/HIGH/MED/LOW) |
|---|---|---|---|
| code-smells-project | 4 / 5 / 4 / 3 | 16 | 0 / 0 / 1 / 0 |
| ecommerce-api-legacy | 4 / 3 / 3 / 3 | 13 | 0 / 0 / 1 / 0 |
| task-manager-api | 2 / 5 / 6 / 4 | 17 | 0 / 0 / 2 / 0 |

Os MEDIUM remanescentes são CVEs/dependências (apenas reportados, por escopo) e, no projeto 3, autorização nas demais rotas (limitação aceita).

### 3.2 Estrutura antes/depois

**code-smells-project** — antes: `app.py controllers.py database.py models.py`
```
app.py                       # shim: python app.py (porta 5000)
src/
├── app.py                   # create_app() — composition root
├── config/settings.py
├── database/connection.py   # conexão por requisição + schema + seed com hash
├── models/{produto,usuario,pedido,relatorio}_model.py
├── controllers/{produto,usuario,pedido,relatorio,health,admin}_controller.py
├── routes/routes.py         # View
└── middlewares/{auth,error_handler}.py
```

**ecommerce-api-legacy** — antes: `src/{app.js, AppManager.js, utils.js}`
```
src/
├── app.js                   # createApp() + listen (npm start, porta 3000)
├── config/settings.js
├── database/{connection,schema}.js
├── models/{user,course,enrollment,payment,audit}Model.js
├── controllers/{checkout,admin}Controller.js
├── routes/index.js          # View
├── middlewares/{auth,errorHandler}.js
└── utils/{logger,password}.js
```

**task-manager-api** — antes: `app.py database.py models/ routes/ services/ utils/`
```
app.py                       # create_app() — composition root (python app.py, porta 5000)
config/settings.py           # novo
controllers/                 # novo: task, user, category, report, system
middlewares/                 # novo: auth, error_handler
models/                      # preservado (Task.is_overdue como regra única)
routes/                      # View: task, user, category (novo), report, system
services/report_service.py   # substitui notification_service.py (código morto)
utils/{constants,time_utils}.py
```

### 3.3 Validação (logs em [reports/evidence/](reports/evidence/))

Para cada projeto: baseline do app **original** → refatorado com `ADMIN_TOKEN` temporário → comparação de status e chaves JSON.

| Projeto | Boot | Chamadas | Iguais à baseline | Diferenças esperadas | 401 sem token |
|---|---|---|---|---|---|
| code-smells-project | ✓ sem Traceback | 22 (19 endpoints) | 19 | 3 (`/health`, `senha` ×2) | ✓ reset-db, query |
| ecommerce-api-legacy | ✓ | 7 (3 endpoints) | 7 | 0 | ✓ relatório, delete |
| task-manager-api | ✓ | 25 (22 endpoints) | 21 | 4 (`password`) | ✓ delete, summary, user report |

Também verificado: SQL injection no login → 401; log do checkout sem cartão/chave; login do projeto 3 devolve token assinado; `python -W error::DeprecationWarning -c "import app"` sem avisos; cascata de exclusão no projeto 2; portas 5000/3000 liberadas após cada teste. Detalhes e diferenças de cada projeto estão no fim de cada relatório.

### 3.4 Checklist dos critérios de aceite

| Critério | Status |
|---|---|
| Fase 1 detecta linguagem/framework/domínio nos 3 projetos | ✓ |
| Contagem de arquivos fonte 4 / 3 / 15 | ✓ |
| Inventário de endpoints 19 / 3 / 22 | ✓ |
| Fase 2 ≥ 5 findings e ≥ 1 CRITICAL/HIGH nos 3 projetos | ✓ (16 / 13 / 17) |
| Arquivo e linhas conferidos com o código | ✓ (conferidos com `grep -n` ao escrever; amostragem independente não feita) |
| Relatório no template, CRITICAL → LOW, em `reports/audit-project-N.md` | ✓ |
| APIs deprecated: `query.get` e `utcnow` no projeto 3; "nenhuma" nos outros | ✓ |
| Skill pede confirmação antes da Fase 3 | ✓ (pausa em `[y/n]`; respondido `y`) |
| Com `n`, nenhum arquivo de código alterado | ⚠ não exercitado; até o `y`, `git status` mostrava só arquivos novos (`reports/`, `.claude/`, `docs/`) |
| Estrutura MVC, config sem hardcode, error handler central, entry point único | ✓ |
| Aplicação sobe com `python app.py` / `npm start` | ✓ |
| Endpoints da baseline iguais, exceto diferenças de segurança listadas | ✓ |
| Endpoints sensíveis → 401 sem token | ✓ |
| Zero CRITICAL/HIGH após a Fase 3 | ✓ (reauditoria por grep e leitura) |
| Catálogo ≥ 8 anti-patterns (20) e playbook ≥ 8 padrões (13) | ✓ |
| Análise manual ≥ 5 por projeto com 1 CRIT/HIGH, 2 MED, 2 LOW | ✓ |
| Skill idêntica nos 3 projetos (`diff -r`) | ✓ |
| Skill invocada via `claude "/refactor-arch"` em cada projeto | ⚠ **pendente**: as fases foram executadas seguindo o `SKILL.md` na sessão de desenvolvimento, não pelo CLI interativo |
| Código refatorado commitado | ✓ |
| Fork público atualizado com a entrega | ⚠ **pendente**: falta o `git push` |

---

## 4. Como Executar

**Pré-requisitos:** Claude Code, git, Python 3.10+ (testado com 3.13), Node.js (testado com 25.5) e npm, curl.

**Rodar a skill** (Windows PowerShell ou bash; use um repositório limpo para poder reverter com git):
```bash
cd code-smells-project
claude "/refactor-arch ../reports/audit-project-1.md"
```
```bash
cd ../ecommerce-api-legacy
claude "/refactor-arch ../reports/audit-project-2.md"
```
```bash
cd ../task-manager-api
claude "/refactor-arch ../reports/audit-project-3.md"
```
A skill imprime a Fase 1, o relatório da Fase 2 e pergunta `[y/n]`; só com `y` ela refatora e valida. Ela nunca faz commit — revise o `git diff` e commite você mesmo.

**Subir os projetos refatorados** (comandos e portas originais):
```bash
# code-smells-project (5000)
python -m venv .venv && .venv/Scripts/pip install -r requirements.txt   # Linux/macOS: .venv/bin/pip
ADMIN_TOKEN=meu-token .venv/Scripts/python app.py                       # Linux/macOS: .venv/bin/python
```
```bash
# ecommerce-api-legacy (3000)
npm install && ADMIN_TOKEN=meu-token npm start
```
```bash
# task-manager-api (5000)
python -m venv .venv && .venv/Scripts/pip install -r requirements.txt
.venv/Scripts/python seed.py && ADMIN_TOKEN=meu-token .venv/Scripts/python app.py
```
Variáveis: `ADMIN_TOKEN` (endpoints protegidos respondem 401 sem ele), `PORT`, `HOST`, `DEBUG` (desligado por padrão), `SECRET_KEY`; no projeto 1 também `ENABLE_ADMIN_QUERY=1` para habilitar `/admin/query`. Banco antigo (`loja.db`, `instance/tasks.db`) com senhas em texto/MD5 precisa ser recriado.

**Validar a refatoração**
1. Boot sem erros no log (sem `Traceback`/`Error`).
2. Smoke test com curl, destrutivos por último (Express: use `ecommerce-api-legacy/api.http`):
```bash
curl -i localhost:5000/health
curl -i -X POST localhost:5000/admin/reset-db                              # 401 sem token
curl -i -X POST localhost:5000/admin/reset-db -H "X-Admin-Token: meu-token" # 200
```
3. Compare status e chaves do JSON com a baseline do app original (`git stash`/checkout do commit anterior, feito por você).
4. Confirme a segurança: respostas sem `senha`/`password`, `/health` sem `secret_key`, log do checkout sem número de cartão.
5. Encerre o servidor e confirme a porta livre: Windows `taskkill //T //F //PID <pid>`; Linux/macOS `kill -- -<pgid>`.
