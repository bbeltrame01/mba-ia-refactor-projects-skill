================================
ARCHITECTURE AUDIT REPORT
================================

Project: ecommerce-api-legacy
Stack:   Node.js + Express ^4.18.2 (lock: 4.22.1) + sqlite3 ^5.1.6 (lock: 5.1.7, banco em memória)
Files:   3 analyzed | ~180 lines of code
Date:    2026-11-02

## Summary
CRITICAL: 4 | HIGH: 3 | MEDIUM: 3 | LOW: 3

## Findings

### [CRITICAL] AP-04 · God Class: AppManager mistura banco, rotas, negócio e pagamento
File: src/AppManager.js:4-139 (conexão: 7; schema/seed: 10-23; rotas e negócio: 25-137)
Description: a classe `AppManager` cria a conexão SQLite no construtor (linha 7), define schema e seed (`initDb`, 10-23), registra as 3 rotas e implementa checkout (validação, criação de usuário, "gateway" de pagamento, matrícula, auditoria — linhas 28-78), relatório financeiro (80-129) e exclusão de usuário (131-137), tudo em `setupRoutes`.
Impact: impossível testar em isolamento; qualquer mudança afeta todo o sistema; acoplamento rígido ao banco criado internamente.
Recommendation: separar em config, database, models, controllers, routes, middlewares e composition root (P-04, P-05).

### [CRITICAL] AP-02 · Credenciais e chaves hardcoded
File: src/utils.js:2-5; src/AppManager.js:18
Description: `config` guarda `dbUser`, `dbPass` (`"se****23"`), `paymentGatewayKey` (`"pk****ef"`, chave de produção) e `smtpUser` em literais (utils.js:2-5); o seed grava a senha de usuário em texto puro (`'123'`, AppManager.js:18).
Impact: vazamento por repositório e logs; chave de gateway de produção comprometida.
Recommendation: `config/settings.js` lendo `process.env` (P-02).

### [CRITICAL] AP-05 · Número do cartão e chave do gateway registrados em log
File: src/AppManager.js:45
Description: o `console.log` com template "Processando cartão ${cc} na chave ${config.paymentGatewayKey}" imprime o número completo do cartão e a chave do gateway a cada checkout.
Impact: violação de PCI-DSS/LGPD e vazamento de chave por logs.
Recommendation: logar apenas os últimos 4 dígitos, nunca a chave (P-07).

### [CRITICAL] AP-03 · Relatório financeiro e exclusão de usuário sem autenticação
File: src/AppManager.js:80-129, 131-137
Description: `GET /api/admin/financial-report` expõe nomes de alunos e receita por curso, e `DELETE /api/users/:id` apaga usuários, ambos sem token ou papel.
Impact: exposição de dados financeiros e exclusão de contas por qualquer cliente.
Recommendation: middleware `requireAdmin` com `ADMIN_TOKEN` (ausente ⇒ 401) nas duas rotas (P-03).

### [HIGH] AP-06 · Hash de senha pseudo-criptográfico
File: src/utils.js:17-23; src/AppManager.js:68
Description: `badCrypto` concatena 10.000 vezes dois caracteres do base64 da senha e devolve 10 caracteres (sem sal, determinístico, trivialmente reversível/colidível); usuários novos usam `badCrypto(p || "123456")`, ou seja, senha padrão previsível quando `pwd` é omitido.
Impact: senhas recuperáveis e com colisões; contas criadas com senha padrão.
Recommendation: `crypto.scrypt` com sal e comparação em tempo constante; seed com hash (P-06).

### [HIGH] AP-09 · Estado global mutável e cache sem limite
File: src/utils.js:9-10, 12-15, 25; src/AppManager.js:2, 59
Description: `globalCache` e `totalRevenue` são variáveis de módulo mutáveis; `logAndCache` grava chaves por usuário sem limite nem expiração (`last_checkout_<id>`) e nunca são lidas.
Impact: crescimento ilimitado de memória e acoplamento oculto por estado compartilhado.
Recommendation: remover o cache morto ou encapsular com limite/TTL (P-08).

### [HIGH] AP-11 · Checkout sem transação, exclusão deixa órfãos e callbacks sem tratamento de erro
File: src/AppManager.js:50-63, 131-137, 57-61, 92-93, 104-106
Description: matrícula, pagamento e auditoria são INSERTs encadeados sem `BEGIN/COMMIT`; falha no meio deixa matrícula sem pagamento. `DELETE /api/users/:id` apaga só o usuário e responde que "as matrículas e pagamentos ficaram sujos no banco" (linha 135) — o `err` é ignorado. No relatório, `err` não é verificado e `enrollments.length` (linha 93) quebra se a query falhar.
Impact: perda de integridade (órfãos) e requisições penduradas/travadas em erro de banco.
Recommendation: transação com `BEGIN/COMMIT/ROLLBACK` via helpers promisificados e exclusão em cascata explícita (P-09).

### [MEDIUM] AP-12 · Queries N+1 no relatório financeiro
File: src/AppManager.js:89-127 (queries em loop: 92, 104, 106)
Description: para cada curso consulta matrículas, e para cada matrícula consulta usuário e pagamento em callbacks aninhados.
Impact: número de queries cresce com cursos × matrículas.
Recommendation: um `JOIN` agregado em memória (P-10).

### [MEDIUM] AP-14 · Validação mínima e ausência de error handler central
File: src/AppManager.js:35, 37-38, 133-136; src/app.js:6-14
Description: o checkout só checa presença de campos (linha 35), sem validar formato de e-mail, cartão ou tipo de `c_id`; respostas de erro são strings soltas (`"Erro DB"`); não existe middleware de erro e `DELETE` sempre responde sucesso mesmo com `err`.
Impact: entradas inválidas chegam ao banco e erros inconsistentes para o cliente.
Recommendation: validação no controller e `errorHandler` Express centralizado (P-12).

### [MEDIUM] AP-15 · Dependência nativa arquivada
File: package.json:10-11 (package-lock.json: sqlite3 5.1.7)
Description: `sqlite3` (addon nativo, `TryGhost/node-sqlite3`) está com o repositório arquivado no GitHub (consulta à API pública em 2026-11-02); sem `npm audit` neste relatório (IDs de CVE não verificados). `express ^4.18.2` resolvido para 4.22.1 no lock.
Impact: sem correções futuras e risco de incompatibilidade com runtimes novos (Node 25 não testado).
Recommendation: apenas reportar (fora do escopo trocar a dependência).

### [LOW] AP-18 · Nomes de uma letra e regras mágicas no checkout
File: src/AppManager.js:29-33, 46; src/utils.js:19
Description: `u`, `e`, `p`, `cid`, `cc` em fluxo de negócio; regra mágica de pagamento `cc.startsWith("4")` e strings `'PAID'`/`'DENIED'` soltas (linha 46); `10000` iterações fixas (utils.js:19).
Impact: baixa legibilidade.
Recommendation: nomes expressivos e constantes (P-11).

### [LOW] AP-19 · `console.log` em vez de logger
File: src/AppManager.js:45; src/utils.js:13; src/app.js:13
Description: logs de aplicação por `console.log`, sem níveis nem estrutura.
Impact: sem controle de saída.
Recommendation: logger simples encapsulado (P-11).

### [LOW] AP-17 · Código morto
File: src/utils.js:2-3, 5, 10, 25; src/AppManager.js:2
Description: `totalRevenue` é importado (AppManager.js:2) e nunca usado; `dbUser`, `dbPass`, `smtpUser` nunca são lidos; `globalCache` é exportado e nunca consultado.
Impact: ruído e falsa sensação de funcionalidade.
Recommendation: remover (P-11).

## Deprecated APIs
- Nenhuma API deprecated encontrada.

## Accepted limitations (não corrigidas pela skill)
- Dependências apenas reportadas (AP-15).
- Proteção por token de admin não é controle de acesso de produção.

================================
Total: 13 findings
================================

Phase 2 complete. Proceed with refactoring (Phase 3)? [y/n]  → resposta: y

---

# Phase 3 — Resultado

## Re-audit (after Phase 3)
CRITICAL: 0 | HIGH: 0 | MEDIUM: 1 | LOW: 0
- Remanescente [MEDIUM] AP-15: `package.json:10-11` (`sqlite3` arquivado; apenas reportado).
- Verificação estática: nenhum segredo hardcoded em `src/`; único `console.log` está em `src/utils/logger.js:5` (logger central); log do checkout contém só `cardLast4`.

## Expected security differences (contrato original vs. refatorado)
| Endpoint | Antes | Depois |
|---|---|---|
| `GET /api/admin/financial-report` | aberto | 401 sem `X-Admin-Token` válido (ou sem `ADMIN_TOKEN`) |
| `DELETE /api/users/:id` | aberto | 401 sem token; com token apaga usuário, matrículas e pagamentos em transação |
| `POST /api/checkout` | logava cartão completo e chave do gateway | loga só os 4 últimos dígitos |
| senhas | `badCrypto` (10 chars, sem sal) / senha padrão `123456` | `crypto.scrypt` com sal; sem `pwd`, senha aleatória |

Mudanças fora de segurança: o texto do `DELETE` mudou (já não diz que dados "ficaram sujos"); pagamento recusado não cria mais o usuário (a criação ocorre na transação do checkout); o relatório não lista mais matrículas órfãs como "Unknown" depois de exclusões; ordem dos cursos no relatório agora é determinística; `DELETE /api/users/:id` com id não numérico responde 400 (antes 200, sem apagar nada).

## Validation log
Evidências: `reports/evidence/p2-compare.txt`, `reports/evidence/p2-boot.log` (cartão e chave ausentes do log).
- ✓ Application boots without errors (`npm start`, porta 3000)
- ✓ 7 chamadas de teste (checkout inválido/curso inexistente/ok/usuário existente/recusado, relatório, exclusão): mesmo status e mesmas chaves da baseline (0 diferenças)
- ✓ `GET /api/admin/financial-report` e `DELETE /api/users/:id` → 401 sem token
- ✓ Cascata verificada: após `DELETE /api/users/1` o relatório não tem mais a matrícula do usuário
- ✓ Porta 3000 liberada
- ✓ Zero CRITICAL/HIGH remanescentes
