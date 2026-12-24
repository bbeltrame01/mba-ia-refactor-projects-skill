# Guidelines de arquitetura MVC alvo (Fase 3)

Princípio: **preserve camadas existentes e crie apenas o que falta.** Em API JSON, não há templates: o módulo de **rotas é a camada View** (apresentação HTTP).

## Camadas e regras

### Models (dados)
- Responsabilidade: acesso a dados e regras do próprio dado (consultas, persistência, invariantes, serialização do registro).
- Um model/módulo por entidade de domínio (`produto_model`, `usuario_model`, `pedido_model`...).
- Recebem a conexão/sessão por parâmetro ou de uma factory (`database/`), **sem estado global mutável**.
- **Queries parametrizadas sempre.** Operações multi-passo dentro de transação.
- Nunca importam framework HTTP (`request`, `jsonify`, `res`).
- Nunca serializam campos sensíveis (senha, hash).

### Views / Routes (apresentação)
- Responsabilidade: mapear método+URL → função do controller, aplicar middlewares (auth/admin) e nada mais.
- Sem regra de negócio, sem SQL, sem acesso direto a models.
- Registro em um único lugar por domínio (`routes/produto_routes.py` / `register_routes(app)`).
- O contrato (rotas, métodos, status, formato JSON) permanece idêntico ao original.

### Controllers (fluxo)
- Responsabilidade: ler/validar entrada HTTP, chamar models (e services quando houver orquestração), escolher status e montar a resposta.
- Regras de negócio com mais de um passo ou reutilizáveis ficam em `services/` (ou no controller fino quando simples) — nunca em rota nem em model HTTP-aware.
- Não contêm SQL. Não criam conexões. Dependências chegam por parâmetro/import de módulo de composição.
- Não usam `try/except` genérico por handler: lançam erros de domínio tratados pelo error handler central.

### Config
- `config/settings.(py|js)`: **única** fonte de configuração. Lê `os.environ`/`process.env` com defaults seguros.
- Nenhum segredo, credencial, chave, host ou porta hardcoded fora daqui. Segredos sem default útil (vazio) → comportamento fechado (ex.: `ADMIN_TOKEN` ausente ⇒ 401).
- Defaults de execução preservados: mesma porta (`PORT`), `HOST` anterior, **`DEBUG` desligado**.

### Middlewares
- `middlewares/error_handler`: handler central (JSON `{"erro": ...}`/`{"error": ...}` no mesmo formato original; 404/405/500; nunca vaza stack/`str(e)` interno em 500 — registrar via logger).
- `middlewares/auth` (`require_admin`): compara o header `X-Admin-Token` (ou `Authorization: Bearer`) com `ADMIN_TOKEN` usando comparação em tempo constante; ausente/errado/`ADMIN_TOKEN` vazio ⇒ 401.

### Entry point / composition root
- Um `create_app()` (Python) ou `createApp()` (Node) monta config → banco → models → controllers → rotas → error handler.
- O arquivo de entrada original (`app.py`, `src/app.js`) vira um **shim fino** que chama a factory e inicia o servidor, para manter `python app.py` / `npm start` e a porta.

## Estruturas-alvo (exemplos; adapte aos nomes do domínio)

**Projeto sem camadas** (tudo em poucos arquivos / god class):
```
src/
├── config/settings.<ext>
├── database/<conexão + schema + seed>
├── models/<entidade>_model.<ext>
├── controllers/<entidade>_controller.<ext>
├── routes/<entidade>_routes.<ext>      # View
├── middlewares/{error_handler,auth}.<ext>
└── app.<ext>                           # composition root
<entry original>                         # shim
```

**Projeto parcialmente em camadas** (já tem models/routes/services/utils): mantenha `models/`, `routes/` (View), `utils/`; **acrescente** `config/`, `controllers/`, `middlewares/`; mova a lógica de negócio das rotas para `controllers/` (e `services/`), remova duplicações, separe domínios misturados (ex.: CRUD de categorias fora do módulo de relatórios) e ligue ou elimine código morto.

## Regras transversais

1. Dependência só aponta para dentro: routes → controllers → models → database. Models não conhecem controllers.
2. Sem estado global mutável por requisição; cache só com limite/expiração e encapsulado.
3. Logging via módulo de log (`logging`, logger) — sem `print`/`console.log` com dados sensíveis.
4. Datas: um único helper (`utc_now()`); nenhuma chamada a API deprecated.
5. Nomes expressivos; constantes nomeadas para magic numbers/status/papéis.
6. Não adicionar dependências novas (usar `werkzeug.security`, `itsdangerous` — já presentes com Flask —, `crypto.scrypt` do Node).
7. Nunca commitar; deixar o diff para revisão do usuário.
