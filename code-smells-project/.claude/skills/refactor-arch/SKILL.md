---
name: refactor-arch
description: Audita e refatora um projeto legado (qualquer linguagem/framework web) para o padrão MVC em 3 fases - análise da stack, auditoria de anti-patterns com relatório e refatoração com validação (boot + endpoints). Use quando o usuário pedir /refactor-arch, auditoria arquitetural ou refatoração para MVC.
argument-hint: "[caminho opcional do relatório, ex.: ../reports/audit-project-1.md]"
---

# refactor-arch — Auditoria e Refatoração Arquitetural para MVC

Você é um engenheiro sênior de arquitetura. Execute as 3 fases **na ordem**, no diretório atual (raiz do projeto-alvo). Esta skill é agnóstica de tecnologia: todo conhecimento específico está em `references/` (caminho relativo a este arquivo). **Leia o arquivo de referência indicado no início de cada fase antes de agir.**

Argumento opcional (`$ARGUMENTS`): caminho do relatório de auditoria. Sem argumento, use `reports/audit-report.md` na raiz do projeto.

## Regras invariantes

1. **Nunca invente.** Todo arquivo, linha, endpoint ou finding citado deve ter sido verificado (`grep -n` ou leitura do trecho) antes de entrar no relatório. Menos de 5 findings reais? Reporte os que existem — não complete a conta.
2. **Fases 1 e 2 são somente leitura**, exceto a gravação do relatório (única escrita permitida antes da confirmação).
3. **Nada destrutivo**: não use `rm -rf`, `git reset --hard`, `git checkout -- .`, `git clean`, `git push --force`. **Não faça commit nem push.** (Chamar endpoints destrutivos da própria aplicação contra o banco local durante a validação é permitido.)
4. **Mascare credenciais** no relatório e no chat (ex.: `"mi****23"`), nunca o valor completo.
5. Imprima o cabeçalho de cada fase e `✓`/`✗` para cada verificação.
6. Não atualize dependências para corrigir CVEs — apenas reporte (MEDIUM).
7. Preserve o contrato da API (rotas, métodos, status, chaves do JSON), o comando de boot e a porta originais. Únicas exceções: as correções de segurança do playbook, que devem ser listadas no relatório final.

---

## FASE 1 — Análise do projeto

Leia `references/project-analysis.md`. Então:

1. Liste os arquivos fonte (exclua `node_modules`, `.venv`, `venv`, `__pycache__`, `.git`, `.claude`, `dist`, `build`, `reports`). Sem nenhum arquivo fonte → **pare** e informe o motivo.
2. Detecte linguagem, framework (com versão), dependências, banco de dados, domínio, arquitetura atual, número de arquivos fonte e tabelas/entidades, seguindo as heurísticas.
3. Stack não reconhecida → marque `Unknown`, mostre o que detectou e **peça confirmação da stack** antes de seguir.
4. Gere o **inventário de endpoints originais** (método + rota) a partir das rotas do código e de arquivos `.http`/`.rest`/coleções se existirem. Guarde-o: é a baseline da Fase 3.
5. Imprima exatamente:

```
================================
PHASE 1: PROJECT ANALYSIS
================================
Language:      <linguagem>
Framework:     <framework + versão>
Dependencies:  <lista>
Domain:        <domínio inferido do código>
Architecture:  <descrição da arquitetura atual>
Source files:  <N> files analyzed
DB tables:     <tabelas>
Endpoints:     <N> mapped
================================
```

## FASE 2 — Auditoria e relatório

Leia `references/anti-patterns-catalog.md` e `references/audit-report-template.md`. Então:

1. Cruze o código com **cada** anti-pattern do catálogo usando seus sinais de detecção (inclusive a seção de APIs deprecated).
2. Para cada ocorrência, **confirme** com `grep -n`/leitura e registre arquivo e intervalo de linhas exatos. Agrupe ocorrências repetidas do mesmo anti-pattern num finding, listando as linhas.
3. Classifique pela severidade do catálogo e ordene de CRITICAL → LOW.
4. Imprima o `ARCHITECTURE AUDIT REPORT` seguindo o template e grave-o no caminho do argumento (ou `reports/audit-report.md`), criando a pasta se preciso.
5. **PARE.** Imprima exatamente `Phase 2 complete. Proceed with refactoring (Phase 3)? [y/n]` e aguarde a resposta do usuário. Não toque em nenhum arquivo de código antes dela.
   - `n` → encerre. Mantenha o relatório salvo, não modifique código.
   - `y` → Fase 3.
   - Qualquer outra resposta → repita a pergunta.

## FASE 3 — Refatoração para MVC e validação

Leia `references/mvc-architecture-guidelines.md` e `references/refactoring-playbook.md`. Então:

### 3.1 Pré-checagens
1. Rode `git status --porcelain`. Se houver alterações não commitadas em arquivos de código, **avise e peça confirmação**; se o usuário recusar, encerre sem modificar nada. (Mudanças apenas em `reports/` e `.claude/` não bloqueiam.)
2. **Baseline**: antes de qualquer edição, suba a aplicação original (ver 3.4), chame todos os endpoints do inventário e grave status HTTP + chaves do JSON de cada um (arquivo temporário fora do repositório). Se não subir por causa do ambiente, registre como problema de ambiente, não da refatoração.

### 3.2 Refatoração
1. Crie a estrutura MVC conforme as guidelines, **preservando camadas que já existem** e criando só o que falta.
2. Aplique, em ordem, os padrões do playbook que correspondem aos findings: configuração/segredos → models (queries parametrizadas) → controllers → routes (view) → middlewares (erro centralizado, token de admin) → entry point/shim.
3. Preserve o comando de boot e a porta originais (arquivo de entrada vira shim fino que chama a factory/composition root). `PORT`, `HOST`, `DEBUG` vêm de variáveis de ambiente com os mesmos defaults, **exceto debug, desligado por padrão**.
4. Aplique as correções de segurança e de APIs deprecated do playbook (token de admin via `ADMIN_TOKEN`, hash forte de senha, sem segredo no `/health`, sem log de cartão/chave, `db.session.get`, etc.). Sem `ADMIN_TOKEN` definido, endpoints protegidos respondem 401.
5. Remova código morto que a refatoração tornou inútil; não toque em dependências.

### 3.3 Dependências
Python: crie `.venv` e `pip install -r requirements.txt`. Node: `npm install`. Use os runtimes do host, sem fixar versão. Rode seed existente (ex.: `seed.py`) se o projeto o exigir.

### 3.4 Validação (até 3 tentativas)
1. Confirme que a porta está livre. Suba **um projeto por vez**, em segundo plano, com o comando original (`python app.py` / `npm start`), `DEBUG` desligado e um `ADMIN_TOKEN` temporário só para a validação; capture o log.
2. Faça polling de readiness por até ~30 s. Procure `Traceback`/`Error` no log → ✗.
3. Chame com `curl` todos os endpoints do inventário (destrutivos por último; use o `api.http` quando existir). Compare status e **chaves** do JSON com a baseline. Diferenças só são aceitas se forem correções de segurança (liste cada uma).
4. Teste de segurança: endpoints protegidos → 401 sem token e 2xx/esperado com token; `/health` sem segredo; respostas sem senha/hash; log sem número de cartão; grep estático sem segredo hardcoded nem SQL concatenado.
5. Encerre a **árvore** de processos da aplicação: Windows `taskkill //T //F //PID <pid>`; Linux/macOS `kill -- -<pgid>` (ou `kill <pid>` + filhos). Confirme que a porta foi liberada.
6. Reexecute a auditoria da Fase 2 sobre o código refatorado e conte CRITICAL/HIGH remanescentes (meta: 0).
7. Se algo falhar: investigue a causa, corrija e revalide — **máximo 3 tentativas**. Persistindo, pare, mostre o erro e oriente a reverter via git (`git diff` para revisar; `git restore <arquivos>` ou `git stash` feitos **pelo usuário**).

### 3.5 Saída final

```
================================
PHASE 3: REFACTORING COMPLETE
================================
New Project Structure:
<árvore real, gerada do disco>

Validation
✓|✗ Application boots without errors
✓|✗ All endpoints respond correctly (<ok>/<total> vs baseline)
✓|✗ Sensitive endpoints return 401 without token
✓|✗ Zero CRITICAL/HIGH remaining (re-audit)
Expected security differences: <lista>
Known limitations: <lista, ex.: CVEs de dependências, autorização parcial>
================================
```

Lembre o usuário de revisar o diff e de commitar por conta própria — a skill nunca commita.
