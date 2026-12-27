# Contexto do Projeto: `cg-skills`

> **Instruções para Sessões de IA:** Leia este documento ao iniciar uma sessão nesta pasta para restaurar imediatamente o contexto do projeto, seu histórico e seus objetivos.

---

## 🎯 Objetivo do Projeto

Criar, testar, lapidar e manter um ecossistema de **skills modulares customizadas para o time de desenvolvimento da ChatGuru**. O projeto começa como um laboratório pessoal do desenvolvedor e será futuramente disponibilizado como repositório oficial da organização no GitHub (`org-chatguru`).

---

## 🏗️ Filosofia de Arquitetura: Decomposição Modular

Inicialmente, criamos uma skill única (`cg-git-jira`) para validar o fluxo. O projeto agora adota uma **arquitetura modular baseada no Princípio da Responsabilidade Única (SRP)**:

1. **`cg-jira`**: Especializada no Jira e controle de tempo (leitura de tickets, critérios BDD, fronteiras Out-of-Scope, timer no Toggl Track, worklog incremental no Jira, comentários pós-PR e transições de status).
2. **`cg-git-commit`**: Especializada na criação de commits atômicos em inglês com escopo de arquivo, checklist estático pré-commit e sem menção de IA.
3. **`cg-github-pr`**: Especializada na abertura de PRs com GitHub CLI (`gh`), preview de segurança obrigatório e títulos em português com ID do card.
4. **`cg-workflow`**: Meta-skill orquestradora ponta a ponta (inicia tarefa com branch + status + timer Toggl; suporte a refinamento técnico/grilling e fatiamento vertical; abre PR mantendo o card em `Em Progresso` e o timer ativo durante o CI; somente sob pedido explícito após CI verde encerra o timer, soma no Worklog do Jira, comenta a PR e move para `Code Review`).
5. **`cg-code-review`**: Especializada na revisão técnica e funcional nos padrões do `cg_platform` (confronto BDD vs PR, Flask Blueprints, `/tenant-scope`, MongoEngine `.only()`, índices, sinais CDC no Kafka, detector `.review/detect.py`, executável via subagente `cg-reviewer` com isolamento de contexto).
6. **`cg-api-docs`**: Especializada na extração, auditoria e padronização de contratos HTTP (Flask Blueprints em `routes/routes_*.py` e Actions da API Pública `POST /api/v1`).
7. **`cg-note`**: Especializada no registro de cards, especificações de arquitetura (`specs/`) e diário técnico no segundo cérebro Markdown/Obsidian (operação opt-in e não bloqueante para outros usuários).
8. **`cg-report`**: Especializada na geração de resumo mensal executivo (`resumo-mensal.md`) e apresentação 16:9 (`apresentacao.html` + `apresentacao.pdf` via `scripts/build_deck.py`), consolidando Jira MCP, GitHub CLI (`gh`), Toggl MCP (opcional) e Obsidian (`cg-note`, opt-in) com escopo individual ou por Squad/Projeto/Épico.

```text
cg-skills/
├── README.md                 # Visão geral, catálogo e roadmap
├── CONTEXT.md                # Este documento de contexto para agentes de IA
├── install.sh                # Instalador e gerenciador multi-harness (skills + agents + plugins)
├── docs/
│   ├── mcp-setup.md          # Guia de configuração dos MCPs para múltiplos clientes
│   └── examples/             # Gabarito de referências visuais (PRs, Code Review, Jira)
├── agents/                   # Subagentes especialistas declarativos (Antigravity/Multi-harness)
│   ├── cg-reviewer.md        # [Ativo] Auditor funcional e técnico dos 5 guardrails (Model: pro)
│   ├── cg-builder.md         # [Ativo] Implementador de fatias verticais cirúrgicas (Model: flash)
│   └── cg-investigator.md    # [Ativo] Explorador de schemas e rotas via CodeGraph (Model: flash)
├── plugins/                  # Plugins nativos com hooks de ciclo de vida (Antigravity + Claude Code)
│   └── cg-shunt/             # [Ativo] Guardrails PreToolUse contra leituras cegas de arquivos grandes
└── skills/
    ├── cg-git-jira/          # (Legado/Compatibilidade) Versão monolítica inicial
    ├── cg-jira/              # [Ativa] BDD, status Jira, timer Toggl e Jira Worklog
    ├── cg-git-commit/        # [Ativa] Commits atômicos com escopo de arquivo
    ├── cg-github-pr/         # [Ativa] Montagem e abertura de PRs com gh
    ├── cg-workflow/          # [Ativa] Orquestrador ponta a ponta com Toggl/Worklog
    ├── cg-code-review/       # [Ativa] Auditoria técnica e funcional de PRs
    ├── cg-api-docs/          # [Ativa] Documentação e contratos de rotas HTTP
    ├── cg-note/              # [Ativa] Diário técnico e notas no Obsidian (opt-in)
    └── cg-report/            # [Ativa] Resumo mensal executivo e apresentação HTML/PDF
```

---

## 📌 Histórico e Validação da Skill `cg-git-jira`

- **Origem:** Criada para resolver a falta de padronização nos commits, PRs e atualização de cards do Jira no projeto `cg_platform`.
- **Validação em Produção:**
  - Testada com o card real `SN-96` (filtro de telefone, colunas de status e paginação em templates de mensagens).
  - Gerou 3 commits atômicos em inglês com escopo de arquivo (`refactor(list)`, `refactor(routes_templates)`, `fix(filters_bar)`).
  - Abriu a Pull Request #1728 no repositório `org-chatguru/cg-platform` apontando para a branch do épico `SN-22`.
  - Comentou na issue do Jira e moveu o status para `Code Review` (transition ID `71`).

---

## 📐 Regras e Padrões Obrigatórios da ChatGuru

Toda skill ou funcionalidade deve respeitar estes princípios consolidados:

1. **Commits sempre em inglês:**
   - `<type>(<scope_sem_extensao>): <descricao_no_imperativo>`
   - Exemplo: `feat(routes_templates): add phone filter support`
   - Sem co-autoria de IA (`Co-Authored-By` proibido).

2. **Pull Requests sempre em português:**
   - Título: `<type>(<CARD_ID>): <Título do card>`
   - Exemplo: `feat(SN-96): Implementar filtro por número, colunas de saúde e paginação`
   - Sempre incluir `--assignee @me`.
   - Branch base: `development` ou branch do épico pai (ex: `SN-22`).

3. **Confirmação Prévia Obrigatória:**
   - Nunca disparar `git push` ou `gh pr create` sem antes mostrar a prévia detalhada e receber confirmação explícita do usuário ("Sim").

4. **Jira & Toggl:**
   - Usar `jira_get_ticket` para auditar os critérios de aceite e cenários BDD antes dos commits.
   - Gerenciar tempo automaticamente com Toggl MCP (`<CARD-ID>: <Título>`) e registrar no Controle de Tempo do Jira (`jira_add_worklog`).
   - Ao abrir a PR, manter o card em `Em Progresso` e o timer rodando até o CI validar; usar `jira_add_comment`, `jira_add_worklog` e `jira_transition` para `Code Review` **somente mediante solicitação explícita** do usuário.

---

## ⚡ Estratégia de Seleção de Modelo (Model Tiering & Eficiência de Custos)

Para garantir máxima velocidade, precisão e redução de custos, o ecossistema adota a regra do **"Modelo Certo para a Etapa Certa"** aliada à **Busca Cirúrgica com CodeGraph**:

1. **Tier de Alto Raciocínio (`Model: 'pro'` / `Claude 3.5 Sonnet` / `o1`):**
   - **Onde aplicar:** `cg-jira` (interpretação de regras de negócio, conformidade de cenários BDD contra o código-fonte), `cg-code-review` (análise arquitetural e detecção de riscos/smells) e `cg-report` (Fase 2: curadoria e tradução de entregas técnicas para impacto de negócio).
   - **Por quê:** Exigem raciocínio semântico profundo e capacidade crítica para evitar regressões, omissões de requisitos ou relatórios meramente técnicos.

2. **Tier Rápido & Econômico (`Model: 'flash'` / `Claude 3.5 Haiku` / `GPT-4o mini`):**
   - **Onde aplicar:** `cg-git-commit` (análise pontual de diffs e mensagens de commit), `cg-github-pr` (montagem de template e comandos `gh`), `cg-report` (Fase 1 de coleta multi-fonte e Fase 3 de persistência/renderização via `build_deck.py`) e automações repetitivas de terminal/API (comentários pós-PR, transição de status, Toggl e Worklog).
   - **Por quê:** São tarefas determinísticas e estruturadas. Modelos desse tier respondem com latência mínima e consomem uma fração ínfima do custo de tokens.

3. **Eficiência de Contexto (CodeGraph MCP + Guardrails `cg-shunt` + Escopo Git Estrito):**
   - **Uso prioritário do CodeGraph:** Em repositórios indexados (onde existe `.codegraph/`, como o `cg_platform`), usar a ferramenta MCP `codegraph_explore` (ou `codegraph explore "<símbolo>"` via shell) **antes** de `grep`/`find` ou da leitura completa de arquivos grandes para localizar símbolos, rotas, models e caminhos de chamada.
   - **Hard Gate com `cg-shunt`:** O plugin `plugins/cg-shunt/` aplica hooks `PreToolUse` (Antigravity e Claude Code) que bloqueiam leituras cegas de arquivos > 350 linhas (ou docs > 800 linhas) via `read_file`/`view_file`/`Read` ou `cat`/`head`/`tail` no terminal, redirecionando automaticamente para `codegraph_explore`, `cg-investigator` (`flash`) ou leitura fatiada.
   - **Zero-Bloat em Git/PR:** Em `cg-git-commit` e `cg-github-pr`, restringir o contexto exclusivamente a `git status`, `git diff` e `git log`, evitando carregar arquivos inteiros do repositório na memória da sessão.

4. **Diretriz para Construção e Lapidação das Skills:**
   - Na orquestração (`cg-workflow`) ou ao delegar subprocessos, instruir o uso de subagentes via `invoke_subagent` com o tier rápido (`flash`/`haiku`) para as fases mecânicas (commits, publicação da PR e atualização pós-PR no Jira/Toggl).
   - Reservar o modelo avançado (`pro`/`sonnet`) para validação de regras de negócio e revisão técnica.

---

## 🔗 Links e Integração Multi-Harness

As skills em desenvolvimento aqui são agnósticas e linkadas diretamente nos ambientes detectados via `./install.sh`:

- **Universal:** `~/.agents/skills/<skill-name>`
- **Antigravity CLI:** `~/.gemini/antigravity-cli/skills/<skill-name>`
- **Claude Code:** `~/.claude/skills/<skill-name>`
- **Codex (OpenAI):** `~/.codex/skills/<skill-name>`
- **Cursor IDE:** `~/.cursor/skills/<skill-name>`
  ↳ Todas apontando para: `/Users/ribeiroevandro/workspace/chatguru/cg-skills/skills/<skill-name>`

---

## 📋 Roadmap Completo de Evolução

### Fase 1: Modularização do Core Flow (Concluída)
- [x] Implementação da skill monolítica inicial `cg-git-jira` (validada no card `SN-96` e PR #1728)
- [x] Repositório dedicado e versionado (`cg-skills`)
- [x] Script de instalação automatizada (`install.sh`)
- [x] Separar `cg-git-jira` em skills modulares:
  - [x] `cg-jira`: Foco exclusivo em leitura de critérios BDD, comentários e avanço de status
  - [x] `cg-git-commit`: Commits atômicos em inglês com escopo de arquivo
  - [x] `cg-github-pr`: Montagem de PR, preview de segurança e execução via `gh`
  - [x] `cg-workflow`: Orquestrador ponta a ponta que compõe as 3 skills acima
- [x] Rodar `./install.sh` para disponibilizar todas localmente

### Fase 2: Expansão do Ciclo de Tarefas (Concluída)
- [x] Suporte a transições adicionais do Jira (`Em Progresso`, `QA / Homologação`, `Blocked`)
- [x] Checklist automatizado pré-commit (linters, imports não utilizados e formatação)

### Fase 3: Skills Específicas do Ecossistema ChatGuru (Concluída)
- [x] `cg-code-review`: Auditoria de padrões ChatGuru (Flask Blueprints, isolamento multi-tenant, MongoEngine `.only()`, sinais CDC Kafka/SQS, detector `.review/detect.py` do CI)
- [x] `cg-api-docs`: Validação e padronização de contratos de rotas (`routes_*` e API Pública `/api/v1`)
- [x] Exemplos práticos estruturados em `docs/examples/` (PRs, Code Review e Jira)

### Fase 4: Automação e Qualidade Avançada (Em Progresso)
- [x] Pipeline de CI via GitHub Actions (`.github/workflows/ci.yml`) para validação sintática das skills, plugins e testes
- [x] Script de verificação local de integridade (`verify.sh`)
- [ ] `cg-test-gen`: Scaffold de testes automatizados a partir dos cenários BDD do Jira
