# Heurísticas de análise de projeto (Fase 1)

Objetivo: descobrir linguagem, framework, banco, domínio e arquitetura **a partir de evidências no disco**, sem presumir nada sobre o projeto.

## 1. Arquivos fonte (contagem)

Conte somente código-fonte da aplicação, por extensão: `.py`, `.js`, `.ts`, `.mjs`, `.cjs`, `.java`, `.kt`, `.go`, `.rb`, `.php`, `.cs`, `.rs`.
Exclua: `node_modules/`, `.venv/`, `venv/`, `__pycache__/`, `.git/`, `.claude/`, `dist/`, `build/`, `vendor/`, `reports/`, `docs/`, migrations geradas e lockfiles.
Inclua `__init__.py` vazios e scripts auxiliares (ex.: `seed.py`): são arquivos fonte do projeto.

Comando de apoio (ajuste as extensões ao que encontrou):
`find . -type f \( -name '*.py' -o -name '*.js' \) -not -path '*/node_modules/*' -not -path '*/.venv/*' -not -path '*/.claude/*' -not -path '*/__pycache__/*'`

## 2. Linguagem

| Evidência | Linguagem |
|---|---|
| `requirements.txt`, `pyproject.toml`, `Pipfile`, `*.py` | Python |
| `package.json`, `*.js`/`*.ts` | Node.js (JavaScript/TypeScript) |
| `pom.xml`, `build.gradle`, `*.java` | Java |
| `go.mod`, `*.go` | Go |
| `Gemfile`, `*.rb` | Ruby |
| `composer.json`, `*.php` | PHP |
| `*.csproj`, `*.cs` | C# |

Sem nenhum arquivo reconhecido → `Unknown`.

## 3. Framework e versão

Leia o manifesto de dependências (a versão fixada é a fonte; em Node prefira `package-lock.json` para a versão resolvida) **e** confirme nos imports/uso:

| Sinal (import / dependência) | Framework |
|---|---|
| `from flask import Flask`, `Flask(__name__)`, `flask` | Flask |
| `flask_sqlalchemy`, `db.Model` | Flask-SQLAlchemy (ORM) |
| `from fastapi import FastAPI` | FastAPI |
| `django`, `urls.py`, `settings.py` | Django |
| `require('express')`, `express()` | Express |
| `@nestjs/core`, decorators `@Controller` | NestJS |
| `koa`, `fastify`, `hapi` | Koa / Fastify / Hapi |
| `@SpringBootApplication` | Spring Boot |
| `gin-gonic/gin`, `net/http` | Gin / stdlib Go |
| `Rails.application`, `config/routes.rb` | Rails |
| `Route::` (Laravel) | Laravel |

Dependências a listar: apenas as **declaradas** no manifesto; sinalize as declaradas e nunca importadas (`grep` pelo nome do módulo).

## 4. Banco de dados

| Sinal | Banco |
|---|---|
| `sqlite3`, `sqlite:///`, `.db`, `:memory:` | SQLite (arquivo ou memória) |
| `psycopg2`, `pg`, `postgres://` | PostgreSQL |
| `mysql`, `mysql2`, `pymysql` | MySQL/MariaDB |
| `pymongo`, `mongoose` | MongoDB |
| `redis` | Redis |

Tabelas/entidades: `CREATE TABLE`, `__tablename__`, `db.Model`, `@Entity`, `mongoose.Schema`, arquivos de migration. Liste os nomes reais.

## 5. Domínio

Infira dos nomes de tabelas, rotas e variáveis (ex.: `produtos/pedidos/usuarios` → e-commerce; `courses/enrollments/payments` → LMS com checkout; `tasks/categories/users` → gerenciador de tarefas). Descreva em uma linha, em português, citando as entidades principais.

## 6. Mapeamento da arquitetura atual

Responda com evidências (arquivo → responsabilidade):

- **Onde estão as rotas?** (`@app.route`, `add_url_rule`, `app.get/post`, `Router`).
- **Onde está a lógica de negócio?** (dentro de handlers? em services? em models?)
- **Onde está o acesso a dados?** (SQL cru, ORM, repositórios)
- **Onde está a configuração?** (hardcoded no entry point? módulo de config? `.env`?)
- **Existe tratamento de erro centralizado?** (`errorhandler`, middleware de 4 argumentos)
- **Camadas já existentes** (models/, routes/, services/, utils/) e se são de fato usadas (`grep` dos imports) — camadas existentes e usadas devem ser preservadas na Fase 3.

Classifique em uma frase: *monolítica em N arquivos sem camadas*, *god class mistura rotas+SQL+negócio*, *parcialmente em camadas (models/routes) com lógica de negócio nas rotas*, *MVC adequado* etc.

## 7. Inventário de endpoints (baseline)

1. Extraia **método + rota** de cada registro de rota no código (`grep -n` por `route(`, `add_url_rule`, `app.get(`, `app.post(`, `app.put(`, `app.delete(`, `router.`, `@GetMapping`...). Um `route` com `methods=[...]` múltiplos conta um endpoint por método.
2. Cruze com `api.http`, `*.rest`, coleções Postman/Insomnia e README, se existirem; use-os para montar corpos de requisição.
3. Para cada endpoint registre: método, rota (com exemplo de parâmetro), corpo de exemplo, e se é destrutivo (DELETE, reset, drop).
4. Informe o total no bloco da Fase 1 (`Endpoints: N mapped`).

## 8. Portas, boot e ambiente

- Comando de boot original: `python app.py`, `npm start` (`scripts.start`), `flask run`, `node src/app.js`... Preserve-o.
- Porta/host: procure `app.run(`, `.listen(`, `PORT`. Registre defaults.
- Seed/pré-requisitos: `seed.py`, `npm run seed`, README. Registre quando o seed é necessário antes do primeiro uso.
