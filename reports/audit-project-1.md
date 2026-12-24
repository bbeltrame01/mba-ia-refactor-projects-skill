================================
ARCHITECTURE AUDIT REPORT
================================

Project: code-smells-project
Stack:   Python + Flask 3.1.1 (flask-cors 5.0.1, sqlite3 stdlib)
Files:   4 analyzed | ~780 lines of code
Date:    2026-11-02

## Summary
CRITICAL: 4 | HIGH: 5 | MEDIUM: 4 | LOW: 3

## Findings

### [CRITICAL] AP-01 · SQL Injection (SQL montado por concatenação)
File: models.py:28, 48-50, 58-61, 68, 92, 109-111, 126-129, 140, 148-151, 155-166, 174, 188, 192, 220, 224, 279-281, 289-297
Description: Praticamente todas as queries concatenam entrada do usuário na string SQL, inclusive login (`WHERE email = '" + email + "' AND senha = '" + senha + "'`, linhas 109-111), busca (`LIKE '%" + termo + "%'`, linhas 289-297), INSERT/UPDATE de produtos e usuários e atualização de status (linhas 279-281).
Impact: leitura, alteração ou destruição arbitrária de dados e bypass total de login (`' OR '1'='1`).
Recommendation: queries parametrizadas com `?` e tupla/lista de parâmetros (playbook P-01); login buscando por e-mail e conferindo hash em código (P-06).

### [CRITICAL] AP-02 · Credenciais/segredos hardcoded e expostos
File: app.py:7; controllers.py:285-289
Description: `SECRET_KEY` fixa no código (`"mi****23"`, app.py:7) e a mesma chave é devolvida em claro pelo endpoint `/health` (`"secret_key"`, controllers.py:289), junto de `debug: True` e `db_path` (linhas 287-288).
Impact: qualquer cliente remoto lê o segredo da aplicação; chave versionada no repositório.
Recommendation: módulo `config/settings` lido de variáveis de ambiente e remoção de `secret_key`, `debug` e `db_path` do `/health` (P-02).

### [CRITICAL] AP-03 · Endpoints administrativos sem autenticação
File: app.py:47-57, 59-78
Description: `POST /admin/reset-db` apaga itens_pedido, pedidos, produtos e usuários (linhas 51-54) e `POST /admin/query` executa SQL arbitrário vindo do corpo da requisição (`cursor.execute(query)`, linha 69), sem qualquer verificação de token ou papel.
Impact: perda total de dados e execução de SQL arbitrário por qualquer cliente remoto.
Recommendation: middleware `require_admin` com token de `ADMIN_TOKEN` (ausente ⇒ 401) e `/admin/query` desligado por padrão por flag de ambiente (P-03).

### [CRITICAL] AP-04 · God File: models.py concentra 4 domínios, SQL, regra de negócio e serialização
File: models.py:1-314 (regras: 133-169, 235-273)
Description: um único módulo implementa acesso a dados, serialização manual e regras de negócio (cálculo de total/estoque em `criar_pedido`, tiers de desconto em `relatorio_vendas`) de produtos, usuários, pedidos e relatórios. app.py:11-78 mistura registro de rotas e handlers administrativos com acesso direto ao banco.
Impact: impossível testar em isolamento; qualquer mudança afeta todos os domínios.
Recommendation: separar em models por domínio, controllers, routes e composition root (P-04, P-05).

### [HIGH] AP-06 · Senhas em texto puro
File: models.py:109-111, 126-129; database.py:75-79
Description: a senha é gravada exatamente como recebida (INSERT em models.py:126-129) e comparada direto no SQL (`AND senha = '...'`, linha 110); os seeds gravam `admin123`, `123456`, `senha123` em texto puro (database.py:76-78).
Impact: vazamento do banco expõe todas as senhas.
Recommendation: `generate_password_hash`/`check_password_hash` (werkzeug) e seeds com hash (P-06).

### [HIGH] AP-05 · Senha devolvida nas respostas da API
File: models.py:83, 100
Description: `get_todos_usuarios` e `get_usuario_por_id` serializam o campo `senha`, que sai em `GET /usuarios` e `GET /usuarios/<id>` (controllers.py:128-144).
Impact: qualquer cliente lista as senhas de todos os usuários.
Recommendation: serialização por allowlist de campos, sem senha/hash (P-07).

### [HIGH] AP-09 · Conexão SQLite global compartilhada entre threads
File: database.py:4-5, 8, 10
Description: `db_connection` é variável global mutada por `global`, criada com `check_same_thread=False` e reutilizada por todas as requisições; `models.py` e `controllers.py:266` chamam `get_db()` diretamente (sem injeção).
Impact: condições de corrida, transações misturadas entre requisições e acoplamento oculto ao estado global.
Recommendation: conexão por requisição (`flask.g` + teardown) e schema/seed em `init_db()` chamado na factory (P-08).

### [HIGH] AP-10 · Debug ligado com host 0.0.0.0
File: app.py:8, 88; controllers.py:288
Description: `app.config["DEBUG"] = True` e `app.run(host="0.0.0.0", port=5000, debug=True)`; `/health` ainda anuncia `"debug": True` e `"ambiente": "producao"` (controllers.py:286-288).
Impact: o debugger Werkzeug fica exposto na rede (execução remota de código).
Recommendation: `DEBUG` vindo de ambiente, desligado por padrão (P-02).

### [HIGH] AP-08 · Lógica de negócio e validação dentro dos controllers
File: controllers.py:24-62, 64-96, 188-220, 237-252
Description: controllers validam payloads extensamente (categorias válidas, limites de nome/preço), orquestram pedidos e disparam "notificações" simuladas por `print` (e-mail, SMS e push, linhas 208-210; 247-250); a validação de criação e de atualização de produto é duplicada.
Impact: regras não testáveis sem HTTP e duplicadas; fluxo de notificação preso ao controller.
Recommendation: validação e regras em controllers finos/serviços; constantes compartilhadas (P-05, P-11).

### [MEDIUM] AP-12 · Queries N+1 na listagem de pedidos
File: models.py:171-201, 203-233 (consultas em loop: 187-193, 219-225; 154-156 em criar_pedido)
Description: para cada pedido executa uma query de itens e, para cada item, outra para o nome do produto (`cursor2`/`cursor3` dentro de `for`); `criar_pedido` relê o produto dentro do loop (linhas 154-156).
Impact: latência cresce linearmente com pedidos e itens.
Recommendation: um JOIN/`IN (...)` parametrizado agrupado em memória (P-10).

### [MEDIUM] AP-13 · Duplicação de código e regras
File: models.py:171-233, 4-22, 24-41, 285-314; controllers.py:28-50 vs 72-90
Description: `get_pedidos_usuario` e `get_todos_pedidos` repetem o mesmo bloco de ~30 linhas; o dicionário do produto é montado manualmente em 3 lugares; validação de produto duplicada entre criar e atualizar.
Impact: correções precisam ser replicadas em vários pontos.
Recommendation: helpers de serialização únicos e validação compartilhada (P-05, P-11).

### [MEDIUM] AP-14 · Validação fraca e tratamento de erro repetitivo que vaza detalhes
File: controllers.py:10-12, 20-22, 60-62, 94-96, 124-126, 132-134, 169-186, 239-240, 255
Description: cada handler tem `try/except Exception` devolvendo `str(e)` com 500; `request.get_json()` sem checar `None` em `login` e `atualizar_status_pedido` (`dados.get` estoura com corpo vazio); `preco < 0` com tipo não numérico gera 500; `float(preco_min)` sem tratamento (linhas 118-121).
Impact: 500 para entrada inválida e vazamento de mensagens internas.
Recommendation: `get_json(silent=True) or {}`, validação de tipos e error handler central (P-12).

### [MEDIUM] AP-15 · Dependências com versões com avisos conhecidos e sem lockfile
File: requirements.txt:1-2
Description: `flask==3.1.1` e `flask-cors==5.0.1` fixados sem lockfile; versões apontadas no PRD como tendo CVEs conhecidos (consultar `pip-audit` para a lista atual — IDs não verificados neste relatório).
Impact: superfície de ataque e builds não reproduzíveis.
Recommendation: apenas reportar (fora do escopo atualizar dependências); gerar lock com `pip freeze` se a instalação divergir.

### [LOW] AP-18 · Magic numbers/strings e nomes ruins
File: models.py:256-262; controllers.py:52, 242; app.py:88; models.py:24, 54, 65, 89 (parâmetro `id`)
Description: limiares de desconto `10000/5000/1000` e percentuais `0.1/0.05/0.02` soltos; listas de categorias e status inline; porta `5000` fixa; parâmetro `id` sombreia o builtin; `cursor2`/`cursor3` pouco expressivos.
Impact: regras difíceis de localizar e alterar.
Recommendation: constantes nomeadas e renomeação (P-11).

### [LOW] AP-19 · `print` em vez de logging
File: controllers.py:8, 11, 57, 61, 106, 161, 179, 182, 208-210, 219, 248, 250; app.py:56, 83-86
Description: eventos da aplicação, e-mail/SMS/push simulados e até e-mail de usuário (linhas 161, 179, 182) são impressos com `print`.
Impact: sem níveis, sem controle de saída, dado pessoal em stdout.
Recommendation: módulo `logging` (P-11).

### [LOW] AP-17 · Imports não usados
File: models.py:2; database.py:2
Description: `import sqlite3` em models.py e `import os` em database.py nunca são usados.
Impact: ruído e dependências desnecessárias.
Recommendation: remover (P-11).

## Deprecated APIs
- Nenhuma API deprecated encontrada.

## Accepted limitations (não corrigidas pela skill)
- CVEs de dependências apenas reportadas (AP-15).
- Autenticação completa/papéis fora do escopo: apenas token de admin nos endpoints sensíveis.

================================
Total: 16 findings
================================

Phase 2 complete. Proceed with refactoring (Phase 3)? [y/n]  → resposta: y

---

# Phase 3 — Resultado

## Re-audit (after Phase 3)
CRITICAL: 0 | HIGH: 0 | MEDIUM: 1 | LOW: 0
- Remanescente [MEDIUM] AP-15: `requirements.txt:1-2` (CVEs de dependências apenas reportados, por decisão do PRD).
- Verificação estática (grep em `src/` e `app.py`): nenhum segredo hardcoded, nenhum `print`, nenhum `global`, nenhum SQL concatenado com entrada do usuário. Dois `f"... {tabela}"` (`src/controllers/admin_controller.py:16`, `src/models/relatorio_model.py:36`) interpolam nomes de tabela de tuplas constantes no código (allowlist), não entrada do usuário.
- Aceito por desenho: `/admin/query` continua executando SQL arbitrário, mas fica desligado por padrão (`ENABLE_ADMIN_QUERY`) e exige `ADMIN_TOKEN`.

## Expected security differences (contrato original vs. refatorado)
| Endpoint | Antes | Depois |
|---|---|---|
| `GET /health` | devolvia `secret_key`, `debug`, `db_path` | essas 3 chaves removidas |
| `GET /usuarios`, `GET /usuarios/<id>` | devolvia `senha` | chave `senha` removida |
| `POST /admin/reset-db`, `POST /admin/query` | abertos | 401 sem `X-Admin-Token` válido (ou sem `ADMIN_TOKEN` configurado) |
| `POST /admin/query` | sempre ativo | 404 salvo `ENABLE_ADMIN_QUERY=1` |
| senhas | texto puro | hash `werkzeug` (seeds atualizados; bancos antigos com texto puro não autenticam mais) |
| debug | ligado | desligado por padrão (`DEBUG=1` para ligar) |

Mudanças de comportamento fora de segurança (registradas por honestidade): entrada com tipo inválido (ex.: `preco` string, `preco_min` não numérico, `itens` malformados) agora responde 400 em vez de 500; pedido com `quantidade` zero ou negativa agora responde 400 (antes 201, com total zerado ou negativo); erros 500 inesperados devolvem mensagem genérica.

## Validation log
Baseline gravada antes da refatoração (original, `python app.py`) e comparada com o refatorado (`python app.py`, `ADMIN_TOKEN` temporário, `ENABLE_ADMIN_QUERY=1`, banco novo). Evidências: `reports/evidence/p1-compare.txt`, `reports/evidence/p1-boot.log`.
- ✓ Application boots without errors (log sem `Traceback`/`Error`)
- ✓ 19 endpoints do inventário (22 chamadas de teste) respondem com mesmo status; 19 sem diferença de chaves + 3 diferenças esperadas (acima)
- ✓ `POST /admin/reset-db` e `POST /admin/query` → 401 sem token e com token inválido
- ✓ Tentativa de SQL injection no login (`' OR '1'='1`) → 401
- ✓ Porta 5000 liberada após `taskkill //T //F`
- ✓ Zero CRITICAL/HIGH remanescentes
