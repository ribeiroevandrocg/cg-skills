# Contexto do Projeto: `cg-skills`

> **Instruções para Sessões de IA:** Leia este documento ao iniciar uma sessão nesta pasta para restaurar imediatamente o contexto do projeto, seu histórico e seus objetivos.

---

## 🎯 Objetivo do Projeto

Criar, testar, lapidar e manter um ecossistema de **skills modulares customizadas para o time de desenvolvimento da ChatGuru**. O projeto começa como um laboratório pessoal do desenvolvedor e será futuramente disponibilizado como repositório oficial da organização no GitHub (`org-chatguru`).

---

## 🏗️ Filosofia de Arquitetura: Decomposição Modular

Inicialmente, criamos uma skill única (`cg-git-jira`) para validar o fluxo. O projeto agora adota uma **arquitetura modular baseada no Princípio da Responsabilidade Única (SRP)**:

1. **`cg-jira`**: Especializada exclusivamente no Jira (leitura de tickets, extração de critérios BDD, comentários pós-PR e transições de status).
2. **`cg-git-commit`**: Especializada na criação de commits atômicos em inglês com escopo de arquivo, checklist estático pré-commit e sem menção de IA.
3. **`cg-github-pr`**: Especializada na abertura de PRs com GitHub CLI (`gh`), preview de segurança obrigatório e títulos em português com ID do card.
4. **`cg-workflow`**: Meta-skill orquestradora que combina as 3 em um fluxo ponta a ponta quando o desenvolvedor quiser resolver tudo de uma vez.
5. **`cg-code-review`**: Especializada na revisão técnica profunda nos padrões do `cg_platform` (Flask 3.1 Blueprints, isolamento multi-tenant `/tenant-scope`, MongoEngine `.only()`, índices, sinais CDC no Kafka, detector `.review/detect.py`).
6. **`cg-api-docs`**: Especializada na extração, auditoria e padronização de contratos HTTP (Flask Blueprints em `routes/routes_*.py` e Actions da API Pública `POST /api/v1`).

```text
cg-skills/
├── README.md                 # Visão geral, catálogo e roadmap
├── CONTEXT.md                # Este documento de contexto para agentes de IA
├── install.sh                # Instalador e criador de symlinks
└── skills/
    ├── cg-git-jira/          # (Legado/Compatibilidade) Versão monolítica inicial
    ├── cg-jira/              # [Ativa] Leitura de BDD, comentários e status Jira
    ├── cg-git-commit/        # [Ativa] Commits atômicos com escopo de arquivo
    ├── cg-github-pr/         # [Ativa] Montagem e abertura de PRs com gh
    ├── cg-workflow/          # [Ativa] Orquestrador ponta a ponta
    ├── cg-code-review/       # [Ativa] Auditoria técnica de padrões ChatGuru
    └── cg-api-docs/          # [Ativa] Documentação e contratos de rotas HTTP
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

4. **Jira:**
   - Usar `jira_get_ticket` para auditar os critérios de aceite e cenários BDD antes dos commits.
   - Usar `jira_add_comment` e `jira_transition` após a abertura da PR.

---

## ⚡ Estratégia de Seleção de Modelo (Model Tiering & Eficiência de Custos)

Para garantir máxima velocidade, precisão e redução de custos, o ecossistema adota a regra do **"Modelo Certo para a Etapa Certa"** aliada à **Busca Cirúrgica com CodeGraph**:

1. **Tarefas de Alto Raciocínio (`Model: 'pro'`):**
   - **Onde aplicar:** `cg-jira` (interpretação de regras de negócio, conformidade de cenários BDD contra o código-fonte) e `cg-code-review` (análise arquitetural e detecção de riscos/smells).
   - **Por quê:** Exigem raciocínio semântico profundo e capacidade crítica para evitar regressões ou omissões de requisitos.

2. **Tarefas Mecânicas / Operacionais (`Model: 'flash'` ou `'flash_lite'`):**
   - **Onde aplicar:** `cg-git-commit` (análise pontual de diffs e mensagens de commit), `cg-github-pr` (montagem de template e comandos `gh`), e automações repetitivas de terminal/API (comentários pós-PR e transição de status).
   - **Por quê:** São tarefas determinísticas e estruturadas. O modelo Flash responde com latência mínima e consome uma fração ínfima do custo de tokens.

3. **Eficiência de Contexto (CodeGraph MCP + Escopo Git Estrito):**
   - **Uso prioritário do CodeGraph:** Em repositórios indexados (onde existe `.codegraph/`, como o `cg_platform`), usar a ferramenta MCP `codegraph_explore` (ou `codegraph explore "<símbolo>"` via shell) **antes** de `grep`/`find` ou da leitura completa de arquivos grandes para localizar símbolos, rotas, models e caminhos de chamada.
   - **Zero-Bloat em Git/PR:** Em `cg-git-commit` e `cg-github-pr`, restringir o contexto exclusivamente a `git status`, `git diff` e `git log`, evitando carregar arquivos inteiros do repositório na memória da sessão.

4. **Diretriz para Construção e Lapidação das Skills:**
   - Na orquestração (`cg-workflow`) ou ao delegar subprocessos, instruir o uso de subagentes via `invoke_subagent` com `Model: "flash"` para as fases mecânicas (commits, publicação da PR e atualização pós-PR no Jira).
   - Reservar o modelo `pro` para validação de regras de negócio e revisão técnica.

---

## 🔗 Links e Integração Local

As skills em desenvolvimento aqui estão linkadas diretamente com o ambiente de execução do Antigravity CLI do usuário através do script `./install.sh`:

- `~/.gemini/antigravity-cli/skills/<skill-name>`  
  ↳ `~/.agents/skills/<skill-name>`  
  ↳ `/Users/ribeiroevandro/workspace/chatguru/cg-skills/skills/<skill-name>`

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
