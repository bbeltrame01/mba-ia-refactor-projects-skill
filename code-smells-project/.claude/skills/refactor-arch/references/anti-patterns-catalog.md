# Catálogo de anti-patterns (Fase 2)

Escala de severidade (MVC + SOLID):

- **CRITICAL** — falhas graves de arquitetura/segurança: exposição de dados sensíveis (credenciais hardcoded, SQL Injection), endpoints destrutivos sem proteção, ou violação total de separação de responsabilidades (God Class).
- **HIGH** — fortes violações de MVC/SOLID: lógica de negócio pesada em controllers/rotas, acoplamento sem DI, estado global mutável, segurança fraca (hash fraco, auth falsa).
- **MEDIUM** — padronização, duplicação, performance moderada (N+1), validação ausente, dependências vulneráveis.
- **LOW** — legibilidade, nomenclatura, magic numbers, `print` em vez de logging, imports mortos.

Regra de uso: um finding só existe se **o sinal foi confirmado no código** (`grep -n`/leitura). Cada finding cita arquivo e linhas exatas. Mascare valores de credenciais. Ocorrências repetidas do mesmo AP viram um finding com várias linhas.

---

## AP-01 · SQL Injection (SQL montado por concatenação) — CRITICAL
**Sinais:** `execute("... " + var)`, `execute(f"... {var}")`, `` `SELECT ... ${x}` ``, `"%s" % x` dentro de SQL, `.format(` em SQL; `LIKE '%" + termo + "%'`; login comparando `email = '" + email + "'`.
**Contra-sinal (não reportar):** placeholders `?`, `%s` com tupla de parâmetros, `:nome`, ORM com `filter_by`/`filter(Model.col == x)`.
**Impacto:** leitura/alteração/destruição arbitrária de dados; bypass de login.
**Playbook:** P-01.

## AP-02 · Credenciais/segredos hardcoded — CRITICAL
**Sinais:** `SECRET_KEY = "..."`, `password`/`passwd`/`pass`/`senha`/`api_key`/`token`/`secret`/`pk_live_`/`sk_` atribuídos a literais em código; usuários SMTP/DB em objetos de config; segredos retornados em respostas (ex.: `/health` com `secret_key`).
**Impacto:** vazamento por repositório/logs; chaves de produção comprometidas.
**Playbook:** P-02.

## AP-03 · Endpoints administrativos/sensíveis sem autenticação — CRITICAL
**Sinais:** rotas `/admin/*`, `reset`, `drop`, `delete`, `financial-report`, `query` executando SQL arbitrário (`cursor.execute(request...)`) ou apagando dados sem checar token/papel; ausência de middleware/decorator de auth no handler.
**Impacto:** qualquer cliente remoto apaga dados, executa SQL ou lê dados financeiros.
**Playbook:** P-03.

## AP-04 · God Class / God File — CRITICAL
**Sinais:** uma classe/arquivo que mistura 3+ responsabilidades: inicialização de banco + rotas + regra de negócio + pagamento/notificação; classe com `setupRoutes`+`initDb`+handlers; `models.py` com SQL, validação, formatação e regras de vários domínios; arquivo > ~250 linhas com múltiplos domínios.
**Impacto:** impossível testar em isolamento; qualquer mudança afeta tudo.
**Playbook:** P-04.

## AP-05 · Dados sensíveis expostos em logs/respostas — CRITICAL (cartão/segredo) ou HIGH (senha/hash)
**Sinais:** `console.log`/`print`/`logger` com número de cartão, chave de gateway, senha ou token; serializadores/`to_dict` e SELECT * devolvendo `senha`/`password`/hash na resposta da API.
**Impacto:** violação PCI/LGPD, vazamento de credenciais.
**Playbook:** P-02, P-07.

## AP-06 · Armazenamento de senha fraco ou em texto puro — HIGH
**Sinais:** coluna `senha`/`password` gravada com valor recebido; `md5`, `sha1`, `hashlib.md5(`, base64 "criptografia" (`badCrypto`), hash sem salt; comparação de senha por `WHERE senha = '...'`.
**Impacto:** quebra trivial de senhas.
**Playbook:** P-06.

## AP-07 · Autenticação falsa / sem autorização — HIGH
**Sinais:** token constante ou previsível (`'fake-jwt-token-' + id`), `/login` sem emissão assinada; nenhuma rota verifica token/papel; `SECRET_KEY` definida mas nunca usada para assinar.
**Impacto:** qualquer cliente se passa por qualquer usuário.
**Playbook:** P-03, P-06.

## AP-08 · Lógica de negócio em controllers/rotas (Fat Controller) — HIGH
**Sinais:** handlers de rota com regra de domínio (cálculo de overdue, descontos, validação extensa, orquestração de múltiplas entidades, transações) em vez de delegar; `request.get_json()` seguido de dezenas de linhas de `if` e acesso a dados/ORM; camada `services/` inexistente ou **não importada** (código morto).
**Impacto:** não testável sem HTTP; regras duplicadas.
**Playbook:** P-05.

## AP-09 · Estado global mutável / conexão global compartilhada — HIGH
**Sinais:** `global x` de conexão de banco (`db_connection = None` + `global`), `check_same_thread=False`, variáveis de módulo mutadas por requisições (`globalCache = {}`, `totalRevenue`), cache sem limite/expiração.
**Impacto:** race conditions, vazamento de memória, acoplamento oculto.
**Playbook:** P-08.

## AP-10 · Configuração insegura de execução — HIGH
**Sinais:** `debug=True`/`DEBUG = True`, `host="0.0.0.0"` com debug, `app.run(... debug=True)`, ambiente `"producao"` hardcoded junto de `debug: True`.
**Impacto:** debugger interativo (execução remota de código) exposto.
**Playbook:** P-02.

## AP-11 · Operação multi-passo sem transação / sem integridade — HIGH
**Sinais:** várias escritas encadeadas (INSERT matrícula → INSERT pagamento → estoque) sem `BEGIN/COMMIT/ROLLBACK`; DELETE de pai sem apagar dependentes (órfãos); `commit` parcial; callbacks aninhados sem tratamento de `err`.
**Impacto:** dados inconsistentes e órfãos; requisição pendurada em erro.
**Playbook:** P-09.

## AP-12 · Queries N+1 — MEDIUM
**Sinais:** `execute`/`query.get`/`filter_by(...).all()` **dentro de loop** `for`/`forEach`/callback por item; consulta por linha para buscar nome relacionado; contagem por categoria/usuário em loop.
**Impacto:** latência cresce linearmente com os dados.
**Playbook:** P-10.

## AP-13 · Duplicação de código/regra — MEDIUM
**Sinais:** mesmo bloco (>=5 linhas) ou mesma regra (ex.: overdue `due_date < now and status not in (done, cancelled)`) repetido em ≥3 lugares; validações copiadas entre create/update; serialização manual repetida de campos.
**Impacto:** comportamento inconsistente, correção em N lugares.
**Playbook:** P-05, P-11.

## AP-14 · Validação ausente/fraca nas rotas e tratamento de erro ruim — MEDIUM
**Sinais:** `request.get_json()` usado sem checar `None` (`dados.get` com corpo vazio); `except:` nu ou `except Exception as e: return str(e)` (vaza detalhe interno); `try/except` repetido em cada handler; tipos não validados (`preco < 0` com string); `int(request.args...)` sem tratamento; `err` ignorado em callbacks.
**Impacto:** 500 em entrada inválida, vazamento de stack/mensagens internas, erros engolidos.
**Playbook:** P-07, P-12.

## AP-15 · Dependências com CVE conhecido / sem lockfile / não usadas — MEDIUM
**Sinais:** versões fixadas em `requirements.txt`/`package.json` de pacotes com avisos conhecidos (ex.: Flask 3.0.0, flask-cors 4.0.0/5.0.1, requests 2.31.0, marshmallow 3.20.1, python-dotenv 1.0.0); pacote nativo arquivado (`sqlite3` npm); ausência de lockfile Python; dependência declarada e nunca importada (`grep`).
**Observação:** apenas **reportar**; não atualizar versões nesta skill. Cite a versão exata encontrada e recomende `pip-audit`/`npm audit` para a lista de CVEs atual — não invente IDs de CVE.
**Playbook:** — (somente relatório).

## AP-16 · Camada Model anêmica / acoplamento sem DI — MEDIUM
**Sinais:** `models` como funções soltas que chamam `get_db()` global; controllers instanciando dependências (`new Foo()`, imports de conexão) em vez de recebê-las; `AppManager` criando o próprio `sqlite3.Database`.
**Impacto:** impossível trocar/mocar o banco; testes exigem banco real.
**Playbook:** P-04, P-08.

## AP-17 · Código morto e imports não usados — LOW
**Sinais:** módulos/classes nunca importados (`grep -rn "NomeDoModulo"` sem resultados fora do próprio arquivo); funções helper sem referência; `import json, os, sys` sem uso; variáveis exportadas e nunca lidas (`totalRevenue`).
**Playbook:** P-11.

## AP-18 · Magic numbers/strings e nomenclatura ruim — LOW
**Sinais:** literais repetidos de domínio (`['pending','in_progress','done','cancelled']`, faixas `1..5`, limiares `10000/5000/1000` com percentuais, `"producao"`); variáveis de uma letra (`u`, `e`, `p`, `cid`, `cc`) em fluxo de negócio; `data`/`dados` genéricos.
**Playbook:** P-11.

## AP-19 · `print`/`console.log` em vez de logging — LOW
**Sinais:** `print(` / `console.log(` para eventos de aplicação (inclusive "ENVIANDO EMAIL/SMS" simulados); ausência de módulo `logging`/logger configurado.
**Playbook:** P-11.

## AP-20 · Mistura de responsabilidades de domínio num módulo — LOW
**Sinais:** CRUD de uma entidade (ex.: categorias) dentro do módulo de outra (ex.: `report_routes`); blueprint/arquivo com nome que não reflete o conteúdo.
**Playbook:** P-04.

---

## APIs deprecated (seção obrigatória do relatório)

Procure no código **e** confirme a linha. Se nada for encontrado, o relatório deve dizer "Nenhuma API deprecated encontrada".

| Sinal | Substituição | Severidade típica |
|---|---|---|
| SQLAlchemy `Model.query.get(id)` (legacy, 2.0) | `db.session.get(Model, id)` | MEDIUM |
| `datetime.utcnow()` / `datetime.utcfromtimestamp()` (deprecated no Python 3.12) | helper único `utc_now()` (ver P-13) | MEDIUM |
| `flask.json.JSONEncoder` / `app.json_encoder` | `app.json` provider | MEDIUM |
| `@app.before_first_request` (removido no Flask 2.3) | init na factory | MEDIUM |
| `request.json` sem `silent`/checagem (comportamento 415/400 em Flask ≥2.1) | `request.get_json(silent=True)` | LOW |
| Node `new Buffer(` / `Buffer()` sem `from`/`alloc` | `Buffer.from` / `Buffer.alloc` | MEDIUM |
| Node `fs.exists`, `url.parse`, `crypto.createCipher` | `fs.existsSync`/`access`, `new URL`, `createCipheriv` | MEDIUM |
| `body-parser` standalone no Express ≥4.16 | `express.json()` | LOW |
| `var` e callbacks aninhados quando há `util.promisify`/async disponível | `const/let`, `async/await` | LOW |

Reporte somente o que for confirmado por `grep -n` no código analisado.
