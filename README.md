# ChatGuru Agent Skills (`cg-skills`)

Repositório central de habilidades (*skills*) e automações para agentes de inteligência artificial (Antigravity, Claude Code, Cursor, etc.) utilizados no time de desenvolvimento da **ChatGuru**.

O objetivo deste projeto é padronizar, automatizar e elevar a qualidade do fluxo de desenvolvimento (Git, Jira, Code Review, testes e padrões arquiteturais) da ChatGuru através de **skills modulares e reutilizáveis**.

---

## 🏛️ Filosofia de Arquitetura: Modularidade em Primeiro Lugar

Em vez de uma única skill monolítica que tenta fazer tudo ao mesmo tempo, o ecossistema `cg-skills` é estruturado no **Princípio da Responsabilidade Única**:

- Cada skill executa **uma única tarefa do fluxo com excelência**.
- O desenvolvedor pode usar skills avulsas para etapas isoladas (ex: só commitar, só auditar o card ou só abrir a PR).
- Uma meta-skill orquestradora (`cg-workflow`) permite executar o fluxo completo de ponta a ponta quando desejado.

---

## 📦 Catálogo de Skills

| Skill | Escopo | Responsabilidade Principal |
| :--- | :--- | :--- |
| **`cg-jira`** | Jira / Toggl | Leitura de tickets, timer no Toggl + Worklog incremental no Jira, checagem de BDD/critérios de aceite, fronteiras Out-of-Scope, comentários e transição de status. |
| **`cg-git-commit`** | Git / Commits | Geração de commits atômicos em inglês com escopo de arquivo (`feat(module): ...`) e checklist pré-commit sem menções de IA. |
| **`cg-github-pr`** | GitHub / PR | Abertura de PR com `gh`, preview obrigatório com aprovação prévia e título padronizado em português com ID. |
| **`cg-workflow`** | Orquestração | Conecta `cg-jira` + `cg-git-commit` + `cg-github-pr` + Toggl/Worklog com suporte a alinhamento técnico (grilling), fatiamento vertical e subagentes especialistas. |
| **`cg-code-review`** | Qualidade / Arquitetura | Auditoria técnica nos padrões ChatGuru (Flask Blueprints, `/tenant-scope`, MongoEngine `.only()`, Kafka/SQS, `.review/detect.py`) via subagente isolado `cg-reviewer`. |
| **`cg-api-docs`** | API / Contratos | Extração, validação e padronização de documentação de rotas (`routes_*` e API Pública `/api/v1`). |
| **`cg-note`** | Diário / Obsidian | Registro de cards, especificações de arquitetura (`specs/`) e diário técnico no segundo cérebro Markdown (totalmente opt-in e não bloqueante). |
| **`cg-report`** | Relatório / Liderança | Consolida Jira, GitHub (`gh`), Toggl (opcional) e Obsidian (opt-in) em resumo mensal Markdown (`resumo-mensal.md`) e apresentação executiva 16:9 (`apresentacao.html` + `apresentacao.pdf`). |
| **`cg-git-jira`** *(legado)* | Monolítica | Versão inicial que agregava todas as etapas (mantida para compatibilidade durante a migração). |

---

## 🤖 Catálogo de Subagentes Especialistas (`agents/`)

Definições declarativas nativas para execução de tarefas pesadas em contexto isolado e seguro (sandboxed):

| Subagente | Modelo | Política | Responsabilidade Principal |
| :--- | :--- | :--- | :--- |
| **`cg-reviewer`** | `pro` | Sandboxed (Read-only) | Auditor técnico e funcional da ChatGuru. Confronta BDD vs PR diff, audita os 5 guardrails (`/tenant-scope`, auth decorators, pii-log, MongoEngine `.only()`, Kafka CDC) e devolve o veredito sintetizado (~1k tokens). |
| **`cg-builder`** | `flash` | Sandboxed (Write) | Implementador cirúrgico de fatias verticais pontuais (*Vertical Slicing*), focado na menor alteração necessária e aderente à arquitetura. |
| **`cg-investigator`** | `flash` | Sandboxed (Read-only) | Explorador estrutural de código, models MongoEngine, rotas e dependências utilizando CodeGraph MCP sem inchar o contexto principal. |

---

## 🛡️ Plugins & Guardrails (`plugins/`)

| Plugin | Harnesses | Responsabilidade Principal |
| :--- | :--- | :--- |
| **`cg-shunt`** | Antigravity + Claude Code | Hooks `PreToolUse` sem dependências externas que bloqueiam leituras cegas de arquivos grandes (> 350 linhas de código / > 800 linhas de docs) via `read_file`/`Read` ou `cat`/`head`/`tail`, redirecionando para `codegraph_explore`, `cg-investigator` (`flash`) ou leitura fatiada. Inclui suíte de 48 evals determinísticos (`bash plugins/cg-shunt/evals/run.sh`). |

---

## 🔌 Integração com Servidores MCP

O ecossistema `cg-skills` opera integrado a servidores MCP (*Model Context Protocol*) configurados no seu ambiente, garantindo precisão técnica, automação no Jira/Toggl e buscas semânticas sem sobrecarga de contexto.

### Servidores MCP Utilizados

| Servidor MCP | Pacote / Documentação Oficial | Papel no Fluxo ChatGuru |
| :--- | :--- | :--- |
| **`jira`** | [`@rui.branco/jira-mcp`](https://www.npmjs.com/package/@rui.branco/jira-mcp) | Comunicação direta com a API do Jira: leitura de tickets, extração de critérios BDD/regras, transição de status (`Em Progresso`, `Code Review`, `QA`, `Blocked`), postagem de comentários e registro de tempo (`jira_add_worklog`). Utilizado por `cg-jira` e `cg-workflow`. |
| **`toggl`** | [`@togglhq/mcp`](https://github.com/toggl/mcp) | Gestão de tempo automatizada oficial da Toggl: inicia o timer ao começar um card (`<CARD-ID>: <Título>`) e para o timer ao finalizar a tarefa, sincronizando o tempo decorrido com o Jira Worklog. Utilizado por `cg-jira` e `cg-workflow`. |
| **`codegraph`** | [`colbymchenry/codegraph`](https://github.com/colbymchenry/codegraph) | Indexação semântica baseada em AST e grafo de chamadas do repositório (`cg_platform`). Permite localizar rotas, models e funções em uma chamada única (`codegraph_explore`), evitando leituras massivas de arquivos monolíticos. |
| **`context7`** | [Context7 Docs](https://context7.com) / [`@upstash/context7-mcp`](https://github.com/upstash/context7) | Resolução de documentação técnica oficial atualizada de bibliotecas e frameworks (Flask, MongoEngine, Pydantic, etc.). |
| **`playwright`** | [`@playwright/mcp`](https://github.com/microsoft/playwright-mcp) | Servidor oficial da Microsoft/Playwright para automação e navegação web/browser, inspeção de acessibilidade e validação de telas. |

### Matriz de Integração (Skills ↔ MCPs)

```text
┌─────────────────┐     ┌────────────────────────────────────────────────────────┐
│   cg-workflow   │ ──► │ Orquestra: cg-jira + cg-git-commit + cg-github-pr       │
└────────┬────────┘     └────────────────────────────────────────────────────────┘
         │
         ├──► Jira MCP       (Leitura BDD, transições de status, worklog)
         ├──► Toggl MCP      (Timer start/stop sincronizado com card e reporte mensal)
         ├──► CodeGraph MCP  (Inspeção cirúrgica de símbolos e models)
         └──► GitHub CLI     (Validação, abertura segura de PR e métricas via gh)

┌─────────────────┐     ┌────────────────────────────────────────────────────────┐
│    cg-report    │ ──► │ Jira MCP + GitHub CLI + Toggl (opc.) + Obsidian (opt-in)│
└────────┬────────┘     └────────────────────────────────────────────────────────┘
         └──► resumo-mensal.md + report-data.json + apresentacao.html / .pdf
```

---

## ⚙️ Pré-requisitos e Setup do Ambiente

Para usufruir de todas as capacidades do ecossistema:

1. **GitHub CLI (`gh`):**
   * Deve estar instalado e autenticado (`gh auth login`).
   * Deve ter permissão para listar e abrir PRs no repositório `org-chatguru/cg-platform`.
2. **Node.js (v18+):**
   * Necessário para a execução dos servidores MCP via `npx` (`@rui.branco/jira-mcp`, `@togglhq/mcp`, `@playwright/mcp`).
3. **Configuração dos Servidores MCP:**
   * Certifique-se de configurar os servidores MCP no cliente ou harness de sua preferência (Jira, Toggl, CodeGraph, Context7, Playwright).
   * Consulte o guia detalhado com exemplos para cada harness em [docs/mcp-setup.md](docs/mcp-setup.md).
4. **Indexação com CodeGraph:**
   * No repositório `cg_platform`, mantenha a pasta `.codegraph/` atualizada para aproveitar a busca instantânea sem consumo excessivo de tokens.

---

## 🚀 Instalação e Compatibilidade Multi-Harness

As skills deste repositório seguem a **especificação aberta de Skills em Markdown com YAML frontmatter** e o protocolo aberto **MCP (Model Context Protocol)**. Por isso, são compatíveis tanto com o **Antigravity CLI** quanto com **Claude Code**, **Codex / OpenAI CLI**, **Cursor** ou qualquer outro harness moderno.

### 1. Instalação Automática

O repositório inclui um instalador inteligente que detecta quais ferramentas de IA estão instaladas na sua máquina e cria os links simbólicos necessários:

```bash
# Executar a partir da raiz do repositório cg-skills:
./install.sh

# Inspecionar vínculos/cópias instaladas ou remover tudo:
./install.sh --status
./install.sh --uninstall
```

O script detecta e vincula automaticamente (`skills/`, `agents/` e `plugins/` via symlink) em:
- **Universal / Agentes:** `~/.agents/{skills,agents}/`
- **Antigravity Config / CLI (Gemini):** `~/.gemini/config/{skills,agents,plugins}/` e `~/.gemini/antigravity-cli/{skills,agents}/`
- **Claude Code (Anthropic):** `~/.claude/{skills,agents}/`
- **Codex (OpenAI):** `~/.codex/{skills,agents}/`
- **Cursor:** `~/.cursor/{skills,agents}/`

Qualquer atualização nos arquivos de `skills/`, `agents/` ou `plugins/` tem efeito imediato nos destinos vinculados por symlink. Para o diretório embutido `~/.gemini/antigravity/builtin` (quando presente), o instalador realiza cópia física de `skills/` e `agents/` — reexecute `./install.sh` após atualizar arquivos para sincronizá-lo.

### 2. Configurando os Servidores MCP no seu Harness

Os servidores MCP (`jira`, `toggl`, `codegraph`, `context7`, `playwright`) funcionam em qualquer ferramenta compatível com o protocolo aberto:

* **Antigravity CLI:** `~/.gemini/config/mcp_config.json`
* **Claude Code / Desktop:** `~/.claude/claude_desktop_config.json` ou `claude mcp add`
* **Cursor:** `.cursor/mcp.json` ou Configurações Globais de MCP
* **Codex / Outros:** Configuração stdio padrão

📖 Para modelos JSON prontos de cada harness, consulte o guia dedicado em [docs/mcp-setup.md](docs/mcp-setup.md).

---

## 📖 Guia Prático de Uso e Passo a Passo

Você pode acionar as skills diretamente pelo comando `/nome-da-skill` no chat ou apenas descrevendo o que deseja fazer.

### Fluxo Recomendado no Dia a Dia (Ciclo de um Card)

```text
[1. Iniciar Card] ──► [2. Desenvolver + Code Review] ──► [3. Commits + PR + Jira] ──► [4. Homologação (QA)]
   (/cg-jira)              (/cg-code-review)                 (/cg-workflow)               (/cg-jira)
```

---

### Exemplos Práticos por Skill

#### 1. `cg-jira` — Gerenciar Cards, Requisitos, Status e Controle de Tempo (Toggl + Jira)
Use no início, durante ou após o desenvolvimento para interagir com o Jira e o Toggl sem sair do terminal.

* **Iniciar uma tarefa (cria a branch certa a partir de `development` ou do épico pai, move para *Em Progresso* e inicia o timer no Toggl como `<CARD-ID>: <Título>`):**
  ```text
  /cg-jira inicie o card SN-96
  ```
* **Validar se o código local atende todos os cenários BDD do card:**
  ```text
  /cg-jira valide se minhas alterações atendem os critérios do card SN-96
  ```
* **Enviar para QA com roteiro de testes gerado automaticamente:**
  ```text
  /cg-jira mova o card SN-96 para QA e adicione o roteiro de homologação
  ```
* **Registrar um bloqueio/impedimento:**
  ```text
  /cg-jira bloqueie o card SN-96 pois estamos aguardando a liberação do endpoint externo da Gupshup
  ```

---

#### 2. `cg-code-review` — Revisão de PR (Card Jira vs. PR) e Auditoria Técnica
Cruza os requisitos/BDD do card no Jira com o diff da PR (`gh pr view` / `gh pr diff` e branch local) para responder se a PR entrega o que o card pede, além de rodar o detector de risco do CI (`.review/detect.py`) e auditar regras críticas do `cg_platform` (`/tenant-scope`, `/auth-decorators`, `/pii-log`, projeção `.only()` no MongoEngine e sinais Kafka).

* **Revisar a PR de outro dev confrontando com o card do Jira (com a branch da PR em checkout):**
  ```text
  Analise o card SA-47 e a PR #1726, veja se ela entrega o que o card pede.
  ```
* **Revisar as alterações locais da sua própria branch antes de abrir PR:**
  ```text
  /cg-code-review
  ```
* **Revisar focando em um ponto específico:**
  ```text
  /cg-code-review verifique se as queries novas em routes_templates.py respeitam o isolamento multi-tenant e os índices do Mongo
  ```

---

#### 3. `cg-git-commit` — Commits Atômicos Padronizados
Roda os guardrails de Python e o linter do CI (`ruff`) apenas nos arquivos tocados e divide as alterações em commits atômicos em inglês (`<type>(<arquivo>): <description>`), sem menção de IA.

* **Gerar e executar os commits locais:**
  ```text
  /cg-git-commit
  ```

---

#### 4. `cg-github-pr` — Abertura Segura de Pull Request
Monta o preview completo da PR em português (`<type>(<CARD-ID>): <Título>`) usando o template de **Feature** ou **Bug**, aponta para `development` (ou branch do épico) com `--assignee @me` e **aguarda sua confirmação ("Sim")** antes de fazer `git push` e `gh pr create`.

* **Preparar e abrir a PR da branch atual:**
  ```text
  /cg-github-pr
  ```
* **Especificar a branch de um épico como base:**
  ```text
  /cg-github-pr abra a PR apontando para a branch do épico SN-22
  ```

---

#### 5. `cg-workflow` — Orquestração Segura de Início, PR e Code Review
Orquestra desde o início da atuação no card (criação da branch + status `Em Progresso` + timer no Toggl) até a publicação da PR e o envio explícito para revisão:
1. Audita o código contra o BDD do card no Jira (`cg-jira`);
2. Cria os commits atômicos em inglês validados pelo linter (`cg-git-commit`);
3. Exibe o preview da PR e aguarda seu **"Sim"** para publicar no GitHub (`cg-github-pr`) — **mantendo o card em `Em Progresso` e o timer no Toggl rodando** até o CI finalizar 100%;
4. **Somente mediante pedido explícito** (após CI verde), para o timer no Toggl, soma o tempo trabalhado no **Controle de Tempo (Worklog)** do Jira (`jira_add_worklog`), comenta o link da PR e move o card para **Code Review** (`cg-jira`).

* **Iniciar uma tarefa pelo workflow:**
  ```text
  /cg-workflow inicie o card SN-27
  ```
* **Preparar commits e abrir a PR (mantendo card em Em Progresso e timer ativo durante o CI):**
  ```text
  /cg-workflow abra a PR do card SN-27
  ```
* **Após CI 100% verde — mover para Code Review e parar o timer:**
  ```text
  /cg-workflow CI verde, mova o card SN-27 para Code Review e pare o timer
  ```

---

#### 6. `cg-api-docs` — Documentação de Rotas e Actions da API v1
Extrai parâmetros, decorators de autenticação, status HTTP, envelopes JSON e exemplos `cURL` tanto de Flask Blueprints (`routes/routes_*.py`) quanto de actions da API pública (`POST /api/v1`).

* **Documentar uma rota interna ou action da API v1:**
  ```text
  /cg-api-docs documente a rota modificada em routes_templates.py
  ```
  ```text
  /cg-api-docs gere a documentação da action chat_archive na API v1
  ```

---

#### 7. `cg-note` — Segundo Cérebro & Diário Técnico (Opt-in)
Registra o histórico técnico de cards em `chatguru/cards/<CARD>.md`, alimenta a timeline da nota diária em `daily/<DATA>.md` e permite registrar anotações em projetos pessoais (`pessoal/`). Se o usuário não tiver um vault do Obsidian configurado, a execução é encerrada silenciosamente sem travar nenhum comando.

* **Fechar o dia e resumir as atividades trabalhadas:**
  ```text
  /cg-note feche meu dia de hoje
  ```
* **Registrar o progresso de um card avulso:**
  ```text
  /cg-note registre a entrega do card SN-96 no Obsidian
  ```
* **Anotar um insight ou ideia em projeto pessoal:**
  ```text
  /cg-note anote essa ideia no projeto pessoal MeuApp
  ```

---

#### 8. `cg-report` — Resumo Mensal & Apresentação Executiva para Liderança
Consolida entregas do **Jira MCP**, PRs e Code Reviews do **GitHub CLI (`gh`)**, horas do **Toggl MCP** *(opcional)* e notas técnicas do **Obsidian** *(opt-in)* em um resumo executivo (`resumo-mensal.md`) e uma apresentação 16:9 interativa e exportável para PDF (`apresentacao.html` + `apresentacao.pdf`). Por padrão, as horas do Toggl ficam apenas na seção interna do Markdown (ocultas dos slides).

* **Gerar resumo mensal individual e apresentação para os líderes:**
  ```text
  /cg-report gere meu resumo mensal de novembro e a apresentação para os líderes
  ```
* **Gerar visão de Squad / Projeto ou Épico:**
  ```text
  /cg-report gere o resumo mensal do épico SN-22 em novembro
  ```
* **Incluir o slide de distribuição de horas na apresentação:**
  ```text
  /cg-report gere meu resumo de novembro incluindo as horas do Toggl nos slides
  ```

---

## 💡 Boas Práticas de Uso

1. **Use o Modelo Certo para cada Etapa (*Model Tiering*):**
   - **Tier de Alto Raciocínio (`Pro` / `Claude 3.5 Sonnet` / `o1`):** Ideal para `/cg-code-review`, validação de regras de negócio complexas no `/cg-jira` ou orquestração geral no `/cg-workflow`.
   - **Tier Rápido & Econômico (`Flash` / `Claude 3.5 Haiku` / `GPT-4o mini`):** Ideal para tarefas mecânicas, estruturadas e determinísticas como `/cg-git-commit`, `/cg-github-pr` ou `/cg-api-docs`. Economiza latência e custo de tokens.
2. **Mantenha o CodeGraph Ativo no `cg_platform`:**
   - Em qualquer harness, utilize a ferramenta MCP `codegraph_explore` para localizar símbolos, models e rotas cirurgicamente, evitando ler arquivos monolíticos inteiros e economizando milhões de tokens.
3. **Revisão Antes do Push:**
   - Nenhuma skill fará `git push` ou abrirá PR sem mostrar o comando exato e o corpo da descrição antes. Aproveite o preview do `cg-github-pr` para revisar se o checklist de artefatos (`one-click-to-go/dist`, `cachebuster`, `docker-compose`) foi atendido.
4. **Commits Limpos:**
   - Evite rodar `git add .` manualmente antes de chamar `/cg-git-commit`. Deixe que a skill inspecione o `git status` para separar cada arquivo/responsabilidade em commits atômicos independentes e barrar arquivos proibidos (`config.ini`, `.env`, `temporary/`).

---

## 🛠️ Roadmap de Lapidação

### Fase 1: Modularização do Core Flow (Concluída)
- [x] Implementação da skill monolítica inicial `cg-git-jira` (validada no card `SN-96` e PR #1728)
- [x] Repositório dedicado e versionado (`cg-skills`)
- [x] Script de instalação automatizada (`install.sh`)
- [x] Separar `cg-git-jira` em skills modulares:
  - [x] `cg-jira`: Foco exclusivo em leitura de critérios BDD, comentários e avanço de status
  - [x] `cg-git-commit`: Commits atômicos em inglês com escopo de arquivo
  - [x] `cg-github-pr`: Montagem de PR, preview de segurança e execução via `gh`
  - [x] `cg-workflow`: Orquestrador ponta a ponta que compõe as 3 skills acima

### Fase 2: Expansão do Ciclo de Tarefas (Concluída)
- [x] Suporte a transições adicionais do Jira:
  - Mover para `Em Progresso` no início da tarefa
  - Mover para `QA / Homologação` pós-aprovação
  - Registro de impedimentos (`Blocked`)
- [x] Checklist automatizado pré-commit (verificação de linters, imports não utilizados e formato)

### Fase 3: Skills Específicas do Ecossistema ChatGuru (Concluída)
- [x] `cg-code-review`: Auditoria de padrões ChatGuru (Flask Blueprints, isolamento multi-tenant, MongoEngine `.only()`, sinais CDC Kafka/SQS, detector `.review/detect.py` do CI).
- [x] `cg-api-docs`: Validação e padronização de contratos de rotas (`routes_*` e API Pública `/api/v1`).
- [x] Exemplos práticos estruturados em `docs/examples/` (PRs, Code Review e Jira).

### Fase 4: Automação e Qualidade Avançada (Em Progresso)
- [x] Pipeline de CI automatizada via GitHub Actions (`.github/workflows/ci.yml`) para validar a integridade de todas as skills (`SKILL.md`), plugins e scripts a cada PR.
- [x] Validador local de consistência (`verify.sh`).
- [ ] `cg-test-gen`: Geração guiada de testes unitários e de integração no padrão `cg_platform` a partir dos cenários BDD do card.

---

## 📄 Licença e Uso Interno

Uso restrito à equipe de engenharia da **ChatGuru**.
