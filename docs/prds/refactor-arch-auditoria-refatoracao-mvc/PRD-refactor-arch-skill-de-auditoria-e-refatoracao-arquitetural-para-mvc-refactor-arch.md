### PRD: refactor-arch Skill de Auditoria e Refatoração Arquitetural para MVC (/refactor-arch)

Versão: 1.0
Data: 2026-11-02
Responsável: Bruno Beltrame

---

### Resumo

Skill de agente de IA (SKILL.md com 3 fases sequenciais mais arquivos de referência em Markdown) que analisa uma codebase detectando linguagem, framework e arquitetura, audita anti-patterns e code smells classificando por severidade com arquivo e linha exatos, gera um relatório de auditoria estruturado, refatora o projeto para o padrão MVC e valida que a aplicação continua funcionando. Deve ser agnóstica de tecnologia e funcionar nos 3 projetos legados fornecidos: code-smells-project (Python/Flask), ecommerce-api-legacy (Node.js/Express) e task-manager-api (Python/Flask).

---

### Contexto e problema

Público-alvo
- Desenvolvedor que herdou projetos legados com problemas de arquitetura, segurança e qualidade de código

Cenários de uso chave
- Executar o comando claude "/refactor-arch" dentro da pasta de um projeto legado e obter o resumo de análise (Fase 1)
- Revisar o relatório de auditoria com findings por severidade e confirmar (y/n) antes de qualquer modificação (Fase 2)
- Refatorar o projeto para MVC e validar boot da aplicação e endpoints originais (Fase 3)
- Copiar a pasta .claude/skills/refactor-arch/ para outro projeto e reutilizá-la sem adaptações de stack

Onde essa feature será implantada
- A skill vive em .claude/skills/refactor-arch/ dentro de cada um dos 3 projetos legados já existentes no repositório (code-smells-project, ecommerce-api-legacy, task-manager-api), criada primeiro em code-smells-project e depois copiada para os outros dois. Entregue em repositório público no GitHub (fork do repositório base).

Problemas priorizados
- Três projetos legados com problemas de arquitetura, segurança e qualidade de código; revisar e corrigir tudo manualmente levaria dias. Impacto: Esforço manual de dias por projeto para auditar e refatorar, sem um processo padronizado e repetível de auditoria. Prioridade: alta
- code-smells-project: SQL montado por concatenação de strings em quase todas as queries (incluindo login e busca) e endpoints administrativos sem autenticação (/admin/reset-db apaga os dados, /admin/query executa SQL arbitrário). Impacto: Vazamento ou adulteração de dados e perda total de dados por qualquer cliente remoto. Prioridade: alta
- code-smells-project: SECRET_KEY e debug hardcoded, /health devolve a secret_key, debug=True com host 0.0.0.0, conexão SQLite global compartilhada entre threads (check_same_thread=False), senhas em texto puro e retornadas pela API. Impacto: Exposição de segredos e do debugger Werkzeug, riscos de concorrência e de integridade. Prioridade: alta
- ecommerce-api-legacy: God class AppManager mistura inicialização do banco, rotas, lógica de negócio e pagamento; utils.js tem credenciais hardcoded (dbPass, paymentGatewayKey, smtpUser) e estado global mutável; número completo do cartão e chave do gateway são logados a cada checkout. Impacto: Exposição de credenciais e risco de compliance (PCI); monólito impossível de testar em isolamento. Prioridade: alta
- ecommerce-api-legacy: relatório financeiro e exclusão de usuário sem autenticação, exclusão deixa matrículas e pagamentos órfãos, hash de senha pseudo-criptográfico (badCrypto), checkout sem transação. Impacto: Exposição de dados financeiros e perda de integridade dos dados. Prioridade: alta
- task-manager-api: lógica de negócio dentro das rotas (regra de overdue duplicada em pelo menos 5 cópias, 5 a 7 segundo o overview), camada services não utilizada (NotificationService é código morto com credenciais SMTP hardcoded) e helpers quase todos sem uso. Impacto: Manutenção difícil e comportamento inconsistente. Prioridade: alta
- task-manager-api: senha com MD5 sem salt, User.to_dict retorna o hash, /login devolve token falso (fake-jwt-token-<id>) e nenhuma rota tem autorização. Impacto: Exposição de credenciais e ausência efetiva de autenticação e autorização. Prioridade: alta
- Queries N+1 em listagem de pedidos (code-smells-project), listagem de tasks e relatórios (task-manager-api) e relatório financeiro (ecommerce-api-legacy); callbacks aninhados sem tratamento de erro no relatório financeiro; cache global sem limite. Impacto: Crescimento de latência e memória; requisições penduradas em caso de erro de banco. Prioridade: media
- Dependências Python com CVEs conhecidos (Flask 3.0.0/3.1.1, flask-cors 4.0.0/5.0.1, marshmallow, requests, python-dotenv), sqlite3 do npm com repositório arquivado, sem lockfile Python; marshmallow, requests e python-dotenv declaradas e nunca importadas em task-manager-api. Impacto: Superfície de ataque e builds não reproduzíveis. Prioridade: media
- Nenhum dos projetos tem testes automatizados, CI/CD, containers ou migrations; uso de print em vez de logging; magic numbers e nomenclatura fraca; categoria CRUD dentro do módulo de relatórios em task-manager-api. Impacto: Cobertura de testes 0% nos 27 componentes analisados; baixa legibilidade e coesão. Prioridade: baixa

---

### Objetivos e métricas

| Objetivo | Métrica | Meta |
| -------- | ------- | ---- |
| Análise manual documentada de cada projeto antes de criar a skill | Problemas documentados por projeto na seção Análise Manual do README.md | Mínimo de 5 por projeto, incluindo pelo menos 1 CRITICAL ou HIGH, 2 MEDIUM e 2 LOW (3 projetos) |
| Fase 1 detecta a stack corretamente | Projetos com stack detectada corretamente | 3/3 projetos (obrigatório) |
| Fase 2 encontra problemas suficientes | Quantidade de findings por projeto | Pelo menos 5 findings em 3/3 projetos (obrigatório) |
| Fase 2 identifica problemas graves | Findings CRITICAL ou HIGH por projeto | Pelo menos 1 em 3/3 projetos (obrigatório) |
| Fase 3 mantém a aplicação funcionando após a refatoração | Projetos que iniciam sem erros e cujos endpoints originais respondem | 3/3 projetos (obrigatório) |
| Fase 2 do projeto 1 cobre a análise manual | Problemas da análise manual de code-smells-project encontrados pela Fase 2 | Pelo menos 5 dos problemas documentados |
| Base de conhecimento da skill suficientemente ampla | Anti-patterns no catálogo e padrões de transformação no playbook | Pelo menos 8 anti-patterns (com CRITICAL, HIGH, MEDIUM e LOW e detecção de APIs deprecated) e pelo menos 8 padrões com exemplos de código antes/depois |
| Eliminar os problemas graves na refatoração | Findings CRITICAL ou HIGH remanescentes após a Fase 3, por projeto | Zero em 3/3 projetos |

---

### Escopo

Incluso
- Análise manual dos 3 projetos (code-smells-project, ecommerce-api-legacy, task-manager-api) documentada na seção Análise Manual do README.md
- SKILL.md com 3 fases sequenciais: Fase 1 Análise, Fase 2 Auditoria (com pausa e confirmação) e Fase 3 Refatoração (com validação)
- Arquivos de referência em Markdown cobrindo: análise de projeto, catálogo de anti-patterns, template de relatório, guidelines de arquitetura MVC e playbook de refatoração
- Skill em .claude/skills/refactor-arch/ nos 3 projetos
- Execução da skill nos 3 projetos, com código refatorado commitado
- Relatórios de auditoria em reports/audit-project-1.md, audit-project-2.md e audit-project-3.md
- README.md atualizado com as seções Análise Manual, Construção da Skill, Resultados e Como Executar
- Repositório público no GitHub (fork do repositório base)
- Correções de segurança no código durante a Fase 3: proteção mínima de endpoints sensíveis (admin, relatório financeiro, exclusão de usuário) por middleware com token de admin lido de variável de ambiente, queries parametrizadas, segredos movidos para config/env, remoção da secret_key do /health, debug desligado por padrão, hash de senha forte e fim do log do número de cartão
- Tratamento de APIs deprecated em task-manager-api: Model.query.get() para db.session.get() e datetime.utcnow() com tratamento consistente de datas sem fuso
- /admin/query de code-smells-project protegido por token de admin e desligado por padrão por flag de ambiente
- task-manager-api: /login passa a emitir token assinado com itsdangerous (mantendo a chave token na resposta) e DELETE /users/<id> e /reports/* passam a exigir token de admin

Fora de escopo
- Encontrar todos os problemas dos projetos na análise manual (o enunciado diz que não é necessário, o foco é nos de maior impacto arquitetural)
- Autenticação completa de usuários (JWT real, controle por papéis)
- Atualização de dependências e correção de CVEs (apenas reportadas como finding MEDIUM no relatório)
- Criação de suíte de testes automatizados para os projetos legados
- Suporte a stacks além das 3 do desafio ou a outra ferramenta além do Claude Code
- Autorização nas demais rotas de task-manager-api (registrada no relatório como limitação aceita, severidade MEDIUM)

---

### Requisitos funcionais

#### FR-001 Fase 1: Análise do projeto
Detectar linguagem, framework, dependências, banco de dados e domínio da aplicação, mapear a arquitetura atual e imprimir um resumo do projeto.

**Fluxo principal**
- Usuário executa claude "/refactor-arch" na raiz do projeto
- Skill detecta linguagem, framework (com versão), dependências e banco de dados usando as heurísticas do arquivo de referência de análise
- Skill mapeia a arquitetura atual, o domínio, o número de arquivos fonte e as tabelas do banco
- Skill imprime o bloco PHASE 1: PROJECT ANALYSIS com Language, Framework, Dependencies, Domain, Architecture, Source files e DB tables
- Skill gera o inventário dos endpoints originais (método e rota) a partir das rotas do código e do api.http quando existir, para uso na validação da Fase 3

**Fluxos alternativos e exceções**
- Nenhum identificado

**Erros previstos**
- Sem arquivos fonte no diretório: a skill para e informa o motivo
- Stack não reconhecida: a skill marca Language/Framework como Unknown, mostra o que detectou e pede ao usuário que confirme a stack antes de seguir

**Prioridade:** alta

---

#### FR-002 Fase 2: Auditoria e relatório
Cruzar o código contra o catálogo de anti-patterns, classificar cada achado por severidade (CRITICAL, HIGH, MEDIUM, LOW) com arquivo e linhas exatos, incluindo detecção de APIs deprecated, e gerar o relatório no formato do template.

**Fluxo principal**
- Skill cruza o código com o catálogo de anti-patterns e seus sinais de detecção
- Skill classifica cada finding com a escala de severidade do enunciado
- Skill ordena os findings de CRITICAL para LOW
- Skill imprime o ARCHITECTURE AUDIT REPORT seguindo o template (projeto, stack, arquivos e linhas, resumo por severidade, findings com File, Description, Impact e Recommendation, total)
- Skill salva o relatório em arquivo: caminho opcional por argumento (ex.: /refactor-arch ../reports/audit-project-1.md) ou, sem argumento, reports/audit-report.md na raiz do projeto

**Fluxos alternativos e exceções**
- Menos de 5 findings encontrados: a skill reporta o que encontrou, sem inventar findings para atingir o mínimo

**Erros previstos**
- A gravação do relatório é a única escrita permitida antes da confirmação; nenhum arquivo de código pode ser alterado na Fase 2

**Prioridade:** alta

---

#### FR-003 Pausa e confirmação antes de modificar arquivos
Ao final da Fase 2 a skill deve pausar e pedir confirmação do usuário antes de qualquer modificação de arquivo.

**Fluxo principal**
- Skill exibe "Phase 2 complete. Proceed with refactoring (Phase 3)? [y/n]"
- Usuário revisa o relatório e responde y
- Skill inicia a Fase 3

**Fluxos alternativos e exceções**
- Usuário responde n: a skill encerra sem modificar nenhum arquivo de código e mantém o relatório salvo
- Resposta inválida (diferente de y ou n): a skill repete a pergunta

**Erros previstos**
- Nenhum identificado

**Prioridade:** alta

---

#### FR-004 Fase 3: Refatoração para MVC
Reestruturar o projeto para o padrão MVC aplicando o playbook de refatoração, com configuração extraída para módulo de config, models, views/routes, controllers, tratamento de erros centralizado e entry point claro.

**Fluxo principal**
- Skill verifica o estado do git; se houver alterações não commitadas, avisa e pede confirmação antes de modificar
- Skill cria a estrutura de diretórios MVC (exemplo do enunciado: src/config/settings.py, models/, views/routes.py, controllers/, middlewares/error_handler.py e app.py como composition root)
- Skill extrai a configuração hardcoded para o módulo de config
- Skill cria Models para abstrair os dados, separa Views/Routes e concentra o fluxo da aplicação em Controllers
- Skill centraliza o tratamento de erros e define um entry point claro
- Skill aplica as correções de segurança e de APIs deprecated descritas no FR-010
- Skill imprime PHASE 3: REFACTORING COMPLETE com a nova estrutura do projeto

**Fluxos alternativos e exceções**
- Usuário recusa seguir com alterações não commitadas no git: a skill encerra sem modificar nenhum arquivo

**Erros previstos**
- Nenhum identificado

**Prioridade:** alta

---

#### FR-005 Validação do resultado da refatoração
Ao fim da Fase 3 a skill valida que a aplicação inicia sem erros e que os endpoints originais continuam respondendo corretamente.

**Fluxo principal**
- Skill sobe a aplicação refatorada em segundo plano e verifica que o boot ocorre sem erros
- Skill chama os endpoints do inventário gerado na Fase 1, definindo um ADMIN_TOKEN temporário só para a validação, e compara status e chaves do JSON com a baseline
- Skill encerra a árvore de processos da aplicação conforme o sistema operacional (taskkill //T no Windows, kill do grupo de processos no Linux e macOS) e confirma que a porta foi liberada
- Skill reexecuta a auditoria da Fase 2 sobre o código refatorado para contar os CRITICAL e HIGH remanescentes
- Skill imprime o bloco Validation (boot sem erros, endpoints respondendo, zero CRITICAL ou HIGH remanescentes)

**Fluxos alternativos e exceções**
- Boot ou endpoint falha: a skill tenta corrigir e revalida, até 3 tentativas

**Erros previstos**
- Falha persiste após 3 tentativas: a skill para, mostra o erro e orienta como reverter via git

**Prioridade:** alta

---

#### FR-006 Arquivos de referência da skill
Conjunto de arquivos Markdown de referência que dão o conhecimento de domínio ao SKILL.md: heurísticas de análise de projeto; catálogo de anti-patterns; template de relatório; guidelines de arquitetura MVC; playbook de refatoração.

**Fluxo principal**
- Catálogo com no mínimo 8 anti-patterns, severidade distribuída entre CRITICAL, HIGH, MEDIUM e LOW, sinais de detecção específicos e detecção de APIs deprecated
- Playbook com no mínimo 8 padrões de transformação com exemplos de código antes/depois
- Guidelines com as regras do MVC alvo (camadas Models, Views/Routes e Controllers)
- Heurísticas de detecção de linguagem, framework, banco de dados e mapeamento de arquitetura
- Template padronizado do relatório de auditoria

**Fluxos alternativos e exceções**
- Nenhum identificado

**Erros previstos**
- Nenhum identificado

**Prioridade:** alta

---

#### FR-007 Skill agnóstica de tecnologia e copiável
A skill deve funcionar corretamente em Python/Flask (2 projetos) e Node.js/Express (1 projeto) e poder ser copiada para outro projeto sem acoplamento a um projeto específico.

**Fluxo principal**
- Criar a skill em code-smells-project/.claude/skills/refactor-arch/
- Copiar a pasta .claude/skills/refactor-arch/ para ecommerce-api-legacy e task-manager-api
- Executar a skill nos 3 projetos sem alterar seu conteúdo por projeto

**Fluxos alternativos e exceções**
- Nenhum identificado

**Erros previstos**
- Nenhum identificado

**Prioridade:** alta

---

#### FR-008 Execução da skill nos 3 projetos e entrega dos relatórios
Executar claude "/refactor-arch" em cada projeto, salvar o relatório de auditoria em reports/ e commitar o código refatorado.

**Fluxo principal**
- Entrar na pasta do projeto e executar claude "/refactor-arch"
- Verificar a Fase 1 (stack detectada), a Fase 2 (findings) e confirmar a Fase 3
- Verificar que a Fase 3 cria a estrutura MVC, a aplicação inicia sem erros e os endpoints originais respondem
- Salvar o relatório em reports/audit-project-1.md, audit-project-2.md ou audit-project-3.md
- Commitar o código refatorado no repositório

**Fluxos alternativos e exceções**
- Projeto 1: verificar que a Fase 2 encontra no mínimo 5 dos problemas da análise manual
- Projeto 3: verificar que a Fase 1 detecta Python/Flask e o domínio de Task Manager e que a Fase 2 identifica problemas mesmo em um projeto parcialmente organizado
- Se a skill não detectou problemas suficientes ou a refatoração falhou, ajustar os arquivos de referência e executar de novo (o enunciado prevê de 2 a 4 iterações)

**Erros previstos**
- Nenhum identificado

**Prioridade:** alta

---

#### FR-009 README.md atualizado
README.md do repositório com quatro seções: Análise Manual (problemas, severidade e justificativa), Construção da Skill (decisões de design, anti-patterns incluídos e por quê, como garantiu agnosticismo, desafios), Resultados (resumo dos relatórios, comparação antes/depois, checklist preenchido, screenshots ou logs das aplicações rodando) e Como Executar (pré-requisitos, comandos por projeto, como validar a refatoração).

**Fluxo principal**
- Documentar a análise manual dos 3 projetos
- Documentar a construção da skill
- Documentar resultados com evidências
- Documentar como executar e validar

**Fluxos alternativos e exceções**
- Nenhum identificado

**Erros previstos**
- Nenhum identificado

**Prioridade:** alta

---

#### FR-010 Correções de segurança e de APIs deprecated na Fase 3
Durante a Fase 3 a skill corrige os problemas de segurança e as APIs deprecated encontrados, preservando o contrato da API exceto pelas diferenças de segurança listadas no relatório.

**Fluxo principal**
- Substituir SQL concatenado por queries parametrizadas
- Mover segredos para config lida de variáveis de ambiente e remover a secret_key da resposta do /health
- Desligar debug por padrão
- Proteger endpoints sensíveis com middleware que exige o token de admin lido de ADMIN_TOKEN: code-smells-project POST /admin/reset-db e POST /admin/query; ecommerce-api-legacy GET /api/admin/financial-report e DELETE /api/users/:id; task-manager-api DELETE /users/<id>, GET /reports/summary e GET /reports/user/<id>
- Desligar /admin/query por padrão por flag de ambiente
- Trocar o hash de senha por hash forte sem dependência nova (werkzeug.security em Python, crypto.scrypt em Node) e atualizar os seeds para gravar senhas com hash
- Parar de retornar senha e hash nas respostas e de logar o número do cartão e a chave do gateway
- Em task-manager-api, fazer o /login emitir token assinado com itsdangerous, mantendo a chave token na resposta
- Em task-manager-api, trocar Model.query.get() por db.session.get() e datetime.utcnow() por um helper único que trate datas sem fuso de forma consistente

**Fluxos alternativos e exceções**
- Nenhum identificado

**Erros previstos**
- ADMIN_TOKEN não definido: os endpoints sensíveis sempre respondem 401 (bloqueio por padrão)

**Prioridade:** alta

---

### Requisitos não funcionais

Performance
- Não se aplica: execução sob demanda em CLI local, sem meta de latência

Disponibilidade
- Não se aplica: execução sob demanda em CLI local, sem meta de uptime

Segurança e autorização
- A skill não executa comandos destrutivos de shell ou git (ex.: rm -rf, git reset --hard); chamar endpoints destrutivos da própria aplicação durante a validação, contra o banco local, é permitido
- A skill não faz commit nem push por conta própria
- O relatório mascara os valores das credenciais hardcoded encontradas

Observabilidade
- A skill imprime o cabeçalho de cada fase e o resultado de cada verificação da validação (✓ ou ✗)

Confiabilidade e integridade de dados
- Depois da refatoração a aplicação deve iniciar sem erros e os endpoints originais devem continuar respondendo corretamente
- A Fase 2 deve pausar e pedir confirmação antes de modificar qualquer arquivo
- Cada finding do relatório deve trazer arquivo e linhas exatos

Compatibilidade e portabilidade
- A skill deve ser agnóstica de tecnologia e funcionar nos 3 projetos fornecidos (Python/Flask, Python/Flask e Node.js/Express)
- A skill deve ser copiável entre projetos sem acoplamento a um projeto específico
- A validação encerra processos conforme o sistema operacional (taskkill //T no Windows, kill do grupo de processos no Linux e macOS) e usa os runtimes disponíveis no host, sem fixar versão
- Ferramenta: Claude Code com Custom Skills (.claude/skills/)
- Arquivos de referência em formato Markdown
- A refatoração preserva o contrato da API: rotas, métodos HTTP, status codes e formato JSON das respostas
- Exceções permitidas apenas por correção de segurança: /health deixa de devolver a secret_key, senha e hash deixam de ser retornados, endpoints protegidos passam a responder 401 sem token

Compliance
- A definir (não levantado na entrevista)

Acessibilidade no frontend consumidor
- A definir (não levantado na entrevista)

---

### Arquitetura e abordagem

Abordagem
- Agente de IA executado sob demanda no Claude Code CLI local, com fluxo síncrono e sequencial em 3 fases, sem fila, mensageria ou cache. O SKILL.md orquestra as fases e os arquivos em references/ fornecem o conhecimento de domínio. MVC alvo: code-smells-project e ecommerce-api-legacy ganham src/ com config/, database/, models/, controllers/, routes ou views/, middlewares/error_handler e composition root; task-manager-api mantém o layout na raiz e acrescenta config/, controllers/ e middlewares/, com routes/ atuando como View e o CRUD de categorias separado de report_routes.py. Regra do playbook: preservar camadas existentes e criar só o que falta; em API JSON o módulo de rotas é a camada View. O comando de boot e a porta originais são preservados (python app.py, npm start; 5000 e 3000): o arquivo de entrada na raiz vira um shim que chama create_app(), e PORT, HOST e DEBUG passam a vir de variáveis de ambiente com os mesmos defaults, exceto debug, que fica desligado. Validação: baseline do app original antes da refatoração (status e chaves do JSON por endpoint), instalação de dependências em .venv ou npm install, um projeto por vez com checagem de porta livre, polling de readiness de até cerca de 30 s, smoke tests com curl (destrutivos por último, api.http no Express), encerramento da árvore de processos com taskkill e comparação com a baseline, listando no relatório as diferenças esperadas por correção de segurança.

Componentes
- SKILL.md (orquestração das 3 fases)
- references/project-analysis.md (heurísticas de linguagem, framework, banco, domínio e mapeamento de arquitetura)
- references/anti-patterns-catalog.md (mínimo 8 anti-patterns de CRITICAL a LOW, sinais de detecção e seção de APIs deprecated)
- references/audit-report-template.md (formato do relatório da Fase 2)
- references/mvc-architecture-guidelines.md (regras de Models, Views/Routes, Controllers, config, middlewares e entry point)
- references/refactoring-playbook.md (mínimo 8 padrões de transformação com código antes/depois)
- Inventário e baseline de endpoints: 19 em code-smells-project, 3 em ecommerce-api-legacy, 22 em task-manager-api
- Pasta reports/ com audit-project-1.md, audit-project-2.md e audit-project-3.md
- README.md com as seções Análise Manual, Construção da Skill, Resultados e Como Executar

Integrações
- Claude Code CLI (invocação claude "/refactor-arch")
- git (checagem de alterações pendentes e reversão em caso de falha)
- Runtimes do host: Python 3.13 e Node 25, com pip/venv e npm
- curl para os smoke tests dos endpoints
- Projetos-alvo: code-smells-project (Flask 3.1.1, sqlite3, flask-cors), ecommerce-api-legacy (Express 4, sqlite3 em memória), task-manager-api (Flask 3.0.0, Flask-SQLAlchemy, SQLite)
- Repositório público no GitHub (fork do repositório base)

### Decisões e trade-offs

#### Decisão: Estruturar a skill em SKILL.md (prompt com 3 fases sequenciais) mais arquivos de referência separados por área de conhecimento
- **Justificativa:** O SKILL.md é um prompt que instrui o agente sobre o que fazer, enquanto os arquivos de referência fornecem o conhecimento de domínio (dica final do enunciado).
- **Trade-off:** Mais arquivos para manter em sincronia nas 3 cópias da skill

#### Decisão: Fase 2 pausa e exige confirmação do usuário antes da Fase 3
- **Justificativa:** O humano deve revisar o relatório antes de qualquer modificação (obrigatório no enunciado).
- **Trade-off:** A execução deixa de ser 100% automática

#### Decisão: Criar a skill primeiro em code-smells-project e copiá-la para ecommerce-api-legacy e task-manager-api
- **Justificativa:** Provar que a skill é copiável e verdadeiramente agnóstica de tecnologia, funcionando nos 3 projetos.
- **Trade-off:** Ajustes posteriores na skill precisam ser recopiados para os 3 projetos

#### Decisão: Sinais de detecção específicos e acionáveis no catálogo de anti-patterns (ex.: query SQL dentro de loop for)
- **Justificativa:** Descrições vagas como código ruim não ajudam o agente a detectar (dica final do enunciado).
- **Trade-off:** O catálogo fica mais longo e pode deixar passar problemas fora dos sinais listados

#### Decisão: Usar a escala de severidade CRITICAL, HIGH, MEDIUM e LOW baseada em problemas de MVC e SOLID definida no enunciado
- **Justificativa:** Padronizar a auditoria e os relatórios gerados pela IA.
- **Trade-off:** Achados de outra natureza, como CVEs, precisam ser encaixados na escala

#### Decisão: Usar Claude Code como ferramenta
- **Justificativa:** É a referência dos exemplos do enunciado (.claude/skills/).
- **Trade-off:** A skill não é testada em Gemini CLI nem em Codex

#### Decisão: Refatorar no próprio diretório do projeto, com o git como rede de segurança
- **Justificativa:** O enunciado pede o código refatorado commitado no repositório.
- **Trade-off:** Uma falha deixa o projeto em estado intermediário até ser revertido

#### Decisão: Preservar o contrato da API e o comando de boot, com o arquivo de entrada como shim
- **Justificativa:** Permite comparar com a baseline e validar que os endpoints originais continuam respondendo.
- **Trade-off:** Limita mudanças estruturais mais profundas, como renomear rotas ou trocar o envelope de resposta

#### Decisão: Proteção mínima de endpoints sensíveis por token de admin, sem autenticação completa
- **Justificativa:** Atende a meta de zero CRITICAL ou HIGH sem ampliar o escopo.
- **Trade-off:** Não é um controle de acesso de produção; a limitação fica registrada no relatório

#### Decisão: Apenas reportar CVEs, sem atualizar dependências
- **Justificativa:** Evita quebras de comportamento por mudança de versão.
- **Trade-off:** As vulnerabilidades das dependências continuam depois da refatoração

#### Decisão: Hash de senha com werkzeug.security em Python e crypto.scrypt em Node
- **Justificativa:** Hash forte sem adicionar dependências novas aos projetos.
- **Trade-off:** Senhas já gravadas deixam de valer; os seeds precisam gravar senhas com hash

---

### Dependências

#### Técnica: Ferramenta de agente com Custom Skills
Claude Code com suporte a Custom Skills (.claude/skills/).

#### Técnica: Projetos-alvo fornecidos no repositório base
code-smells-project (Python/Flask), ecommerce-api-legacy (Node.js/Express) e task-manager-api (Python/Flask), que fazem o papel de sistema existente.

#### Técnica: Dependências de runtime dos projetos para validar o boot
Flask 3.1.1 e flask-cors 5.0.1 (code-smells-project); Flask 3.0.0, Flask-SQLAlchemy 3.1.1, flask-cors 4.0.0, marshmallow, requests e python-dotenv (task-manager-api); Express ^4.18.2 e sqlite3 ^5.1.6 com package-lock.json (ecommerce-api-legacy). A versão do Python não é declarada no repositório. Host atual: Python 3.13.5, Node v25.5.0 e curl 8.14.1; Flask ainda não instalado, então a skill instala as dependências em .venv antes de validar. O driver sqlite3 do npm é addon nativo com repositório arquivado e sua compatibilidade com Node 25 não foi testada.

#### Externa: Repositório público no GitHub
Fork público já criado: bbeltrame01/mba-ia-refactor-projects-skill (origin), a partir de devfullcycle/mba-ia-refactor-projects-skill (upstream). Recebe a skill, o código refatorado, os relatórios em reports/ e o README.md atualizado.

#### Técnica: Preparo de dados de task-manager-api
Segundo o README do projeto, seed.py precisa ser executado antes do primeiro uso; code-smells-project cria o schema e faz seed na primeira conexão; ecommerce-api-legacy usa SQLite em memória.

#### Externa: Conta do Claude Code e acesso ao GitHub
Fornecidos pelo próprio responsável do PRD; nenhum outro time precisa entregar algo.

#### Organizacional: Avaliação do desafio técnico do MBA
Única dependência organizacional; sem data de entrega registrada.

---

### Riscos e mitigação

#### A refatoração quebra a aplicação (boot ou endpoints originais)
- **Probabilidade:** media
- **Impacto:** Critério obrigatório da Fase 3 não atingido (precisa ser 3/3 projetos)
- **Mitigação:**
  - Gravar a baseline dos endpoints antes de refatorar
  - Baseline dos endpoints e git como ponto de retorno antes de modificar
  - Até 3 tentativas de correção na validação
- **Plano de contingência:** Reverter a pasta do projeto via git, ajustar o playbook e executar de novo

#### A skill não detecta findings suficientes (mínimo 5, com pelo menos 1 CRITICAL ou HIGH) em algum dos 3 projetos
- **Probabilidade:** baixa
- **Impacto:** Critério obrigatório da Fase 2 não atingido em algum projeto
- **Mitigação:**
  - Fazer a análise manual antes de criar a skill para guiar o catálogo
  - Sinais de detecção específicos e acionáveis no catálogo
- **Plano de contingência:** Ampliar o catálogo e executar de novo (2 a 4 iterações previstas no enunciado)

#### Ausência de testes automatizados nos projetos legados (0% de cobertura)
- **Probabilidade:** alta
- **Impacto:** Regressões só são detectadas pelos smoke tests
- **Mitigação:**
  - Comparar status e chaves do JSON com a baseline
  - Usar api.http como roteiro de chamadas
- **Plano de contingência:** QA manual guiado por roteiro de chamadas curl registrado no README

#### Falhas de ambiente: porta 5000 ocupada ou presa pelo reloader do Flask no Windows, seed.py esquecido, sqlite3 incompatível com Node 25
- **Probabilidade:** media
- **Impacto:** Falso negativo na validação, sem relação com a refatoração
- **Mitigação:**
  - Instalar dependências em .venv
  - Validar um projeto por vez com checagem de porta livre
  - Subir com DEBUG=0 e encerrar a árvore de processos com taskkill //T
  - Rodar o seed automaticamente quando existir
- **Plano de contingência:** Subir em outra porta via PORT, usar Node LTS 22 se o npm install falhar e reportar a falha como problema de ambiente, separada de falha da refatoração

#### Dependências com CVEs conhecidos e sem lockfile Python
- **Probabilidade:** media
- **Impacto:** Instalação não reproduzível e vulnerabilidades que permanecem
- **Mitigação:**
  - Registrar como finding MEDIUM no relatório
  - Manter as versões já fixadas no requirements.txt
- **Plano de contingência:** Gerar lock com pip freeze se a instalação divergir entre execuções

#### Alucinação no relatório: linhas ou arquivos errados nos findings
- **Probabilidade:** media
- **Impacto:** Checklist de arquivo e linhas exatos não atingido
- **Mitigação:**
  - O SKILL.md obriga conferir cada finding no arquivo (grep -n ou leitura do trecho) antes de reportar
- **Plano de contingência:** Corrigir a referência no relatório e executar a Fase 2 de novo

#### As 3 cópias da skill divergem entre os projetos
- **Probabilidade:** media
- **Impacto:** A skill deixa de ser comprovadamente agnóstica e copiável
- **Mitigação:**
  - Conferir as 3 cópias com diff -r antes de cada commit
- **Plano de contingência:** Recopiar a skill a partir de code-smells-project para os outros dois projetos

---

### Critérios de aceitação
Checklist objetivo que define se a feature está pronta.

- Fase 1 detecta linguagem, framework e domínio corretos nos 3 projetos: code-smells-project Python/Flask e-commerce; ecommerce-api-legacy Node.js/Express LMS com checkout; task-manager-api Python/Flask Task Manager
- A contagem de arquivos fonte da Fase 1 é igual à real: 4, 3 e 15 arquivos .py ou .js, sem contar dependências, .venv, node_modules e .claude
- O inventário de endpoints da Fase 1 tem 19, 3 e 22 endpoints, respectivamente
- A Fase 2 gera pelo menos 5 findings por projeto, com pelo menos 1 CRITICAL ou HIGH, nos 3 projetos
- Todo finding tem arquivo e linhas que conferem com o código
- O relatório segue o template, ordena os findings de CRITICAL a LOW e é salvo em reports/audit-project-N.md
- A seção de APIs deprecated aponta Model.query.get() e datetime.utcnow() em task-manager-api e informa nenhuma encontrada nos outros dois projetos
- A skill pede confirmação antes da Fase 3 e, com resposta n, nenhum arquivo de código é alterado
- A estrutura MVC tem configuração sem valores hardcoded, models, routes ou views, controllers, error handler centralizado e entry point único
- A aplicação sobe com o comando original (python app.py ou npm start) nos 3 projetos
- Todo endpoint da baseline responde com o mesmo status e as mesmas chaves no JSON, exceto as diferenças de segurança, cada uma listada no relatório
- Os endpoints sensíveis respondem 401 sem o token de admin: code-smells-project POST /admin/reset-db e POST /admin/query; ecommerce-api-legacy GET /api/admin/financial-report e DELETE /api/users/:id; task-manager-api DELETE /users/<id>, GET /reports/summary e GET /reports/user/<id>
- Nenhum finding CRITICAL ou HIGH permanece após a Fase 3 nos 3 projetos
- O catálogo tem pelo menos 8 anti-patterns distribuídos de CRITICAL a LOW e o playbook tem pelo menos 8 padrões com código antes e depois
- A análise manual tem pelo menos 5 problemas por projeto (1 CRITICAL ou HIGH, 2 MEDIUM, 2 LOW) e a Fase 2 do projeto 1 encontra pelo menos 5 deles
- O fork público contém a skill em .claude/skills/refactor-arch/ nos 3 projetos, o código refatorado commitado, os 3 relatórios em reports/ e o README.md com as 4 seções
- As 3 cópias de .claude/skills/refactor-arch/ têm conteúdo idêntico (diff -r sem diferenças)
- Após resposta n na confirmação, git status não mostra alteração em arquivos de código

---

### Testes e validação

Tipos de teste obrigatórios
- Smoke test de boot: a aplicação sobe com o comando original nos 3 projetos, sem Traceback ou erro no log
- Teste de regressão HTTP contra a baseline: status e chaves do JSON de cada endpoint comparados com a gravação feita antes da refatoração (19, 3 e 22 endpoints)
- Teste de segurança: endpoints sensíveis respondem 401 sem token, /health não expõe secret_key, senha e hash não aparecem nas respostas, número do cartão não aparece no log
- Verificação estática por grep: nenhum segredo hardcoded e nenhum SQL concatenado no código refatorado
- Reauditoria: Fase 2 executada de novo após a refatoração resulta em zero CRITICAL ou HIGH
- Conferência manual de uma amostra dos findings: arquivo e linhas batem com o código
- Teste da resposta n: após recusar a Fase 3, git status não mostra alteração em arquivos de código
- Teste de identidade das cópias da skill com diff -r entre os 3 projetos

Estratégia de validação
- Validação automática pela própria skill na Fase 3, comparando com a baseline, seguida do checklist do enunciado preenchido manualmente por projeto. Quando um critério falha, ajustar os arquivos de referência e executar de novo (2 a 4 iterações). Evidências na seção Resultados do README.md: logs da validação e saídas do curl, árvore de diretórios antes e depois e contagem de findings antes e depois.
