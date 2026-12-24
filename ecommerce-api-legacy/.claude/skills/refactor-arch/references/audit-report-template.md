# Template do relatório de auditoria (Fase 2)

Imprima no chat **e** grave neste formato no caminho do relatório (`$ARGUMENTS` ou `reports/audit-report.md`). Substitua tudo entre `<>`. Não deixe campos vazios; não invente findings.

````markdown
================================
ARCHITECTURE AUDIT REPORT
================================

Project: <nome da pasta do projeto>
Stack:   <linguagem> + <framework> <versão>
Files:   <N> analyzed | ~<L> lines of code
Date:    <AAAA-MM-DD>

## Summary
CRITICAL: <n> | HIGH: <n> | MEDIUM: <n> | LOW: <n>

## Findings

### [CRITICAL] <AP-xx · nome do anti-pattern>
File: <caminho/arquivo.ext>:<linha-inicial>-<linha-final>   (várias ocorrências: `a.py:28, 43-47; b.py:10`)
Description: <o que foi encontrado, citando o trecho; credenciais mascaradas, ex.: "mi****23">
Impact: <consequência concreta>
Recommendation: <ação objetiva; referencie o padrão do playbook, ex.: P-01>

### [HIGH] ...
(todos os CRITICAL primeiro, depois HIGH, MEDIUM, LOW)

## Deprecated APIs
- <API deprecated> — `<arquivo>:<linhas>` → <substituição>
(ou: "Nenhuma API deprecated encontrada.")

## Accepted limitations (não corrigidas pela skill)
- <ex.: CVEs de dependências apenas reportadas; autorização completa fora do escopo>

================================
Total: <N> findings
================================

Phase 2 complete. Proceed with refactoring (Phase 3)? [y/n]
````

## Regras de preenchimento

1. **Ordenação**: CRITICAL → HIGH → MEDIUM → LOW; dentro da severidade, por impacto.
2. **Arquivo e linhas exatos**: toda linha citada foi conferida (`grep -n`/leitura) imediatamente antes de escrever o relatório. Use o intervalo mínimo que cobre o problema.
3. **Credenciais mascaradas**: mostre no máximo 2 primeiros caracteres + `****` + 2 últimos (ou só `****`).
4. **Contagens** no Summary devem bater exatamente com o número de findings listados.
5. **Mínimos esperados** (não forçados): ≥ 5 findings e ≥ 1 CRITICAL/HIGH. Se houver menos, reporte o que existe e diga isso explicitamente.
6. A linha final `Phase 2 complete...` é impressa no chat; no arquivo salvo ela não é necessária.
7. Após a Fase 3, **acrescente** ao mesmo arquivo as seções `## Re-audit (after Phase 3)` (contagem por severidade) e `## Expected security differences` (lista de diferenças de contrato por correção de segurança) e `## Validation log` (boot, endpoints, ✓/✗).
