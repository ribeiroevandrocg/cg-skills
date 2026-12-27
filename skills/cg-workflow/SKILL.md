---
name: cg-workflow
description: >-
  Orquestrador ponta a ponta do fluxo de engenharia da ChatGuru combinando `cg-jira`,
  `cg-git-commit`, `cg-github-pr` e controle de tempo no Toggl + Jira Worklog: inicia a tarefa
  coletando primeiro os dados do card no Jira e iniciando o timer no Toggl (`<CARD-ID>: <Título>`)
  antes de qualquer leitura de contexto ou operação local, para só então ler o contexto da tarefa,
  criar branch e mover para Em Progresso; ao concluir a implementação, audita o card contra o código
  local, cria commits atômicos em inglês e abre a PR em português mediante confirmação (mantendo o
  card em Em Progresso e o timer rodando até o CI validar); e somente mediante solicitação explícita
  do usuário, para o timer do Toggl, soma o tempo no Controle de Tempo do Jira (`jira_add_worklog`)
  e move para Code Review. Use quando o usuário pedir para iniciar um card, abrir PR, enviar para
  Code Review ou rodar o workflow de Git + Jira + Toggl + PR.
---

# ChatGuru End-to-End Workflow (`cg-workflow`)

Meta-skill orquestradora que conecta as três skills modulares do ecossistema ChatGuru e o controle de tempo (Toggl MCP + Jira Worklog) em uma execução sequencial, segura e padronizada de ponta a ponta:

1. **[`cg-jira`](../cg-jira/SKILL.md)** — Leitura do ticket, criação de branch, timer no Toggl (`time-entries`), soma incremental no Controle de Tempo do Jira (`jira_add_worklog`), validação de BDD/Critérios de Aceite, comentários e transição de status.
2. **[`cg-git-commit`](../cg-git-commit/SKILL.md)** — Criação de commits atômicos em inglês com escopo de arquivo sem menções de IA.
3. **[`cg-github-pr`](../cg-github-pr/SKILL.md)** — Preview obrigatório, confirmação do usuário e abertura da PR em português com ID do card.

> **Importante:** Antes de executar cada etapa abaixo, leia as instruções detalhadas da respectiva skill modular caso ainda não estejam carregadas no contexto da sessão.

---

## ⚡ Estratégia de Execução: Model Tiering, Subagentes & CodeGraph

Para manter latência mínima e evitar explosão no consumo de tokens de entrada:

1. **Isolamento de Contexto via Subagentes Especialistas:**
   - Em vez de saturar a janela de contexto da conversa principal executando diffs volumosos, buscas amplas ou dezenas de testes, delegue para subagentes especialistas (`invoke_subagent`):
     - **Subagente `cg-reviewer` (`TypeName: "cg-reviewer"`, `Model: 'pro'`):** Executa a checagem dos 5 guardrails da ChatGuru e conformidade com o card em seu próprio contexto, retornando apenas a tabela de conformidade e achados críticos (~1k tokens) para o orquestrador.
     - **Subagente `cg-builder` (`TypeName: "cg-builder"`, `Model: 'flash'`):** Implementa fatias verticais pontuais de forma isolada, testável e sem poluir o chat principal.
     - **Subagente `cg-investigator` (`TypeName: "cg-investigator"`, `Model: 'flash'`):** Realiza exploração pontual de arquivos e schemas com CodeGraph quando necessário.
2. **Uso do CodeGraph MCP (`codegraph_explore`):**
   - Sempre que precisar localizar funções, verificar impactos de alterações ou inspecionar símbolos durante o workflow (em repositórios com `.codegraph/`), utilize a ferramenta MCP `codegraph_explore` (ou `codegraph explore "<símbolo>"`) **antes** de `grep`/`find` ou `read_file` em arquivos grandes.
3. **Alocação Inteligente de Modelos (`pro` vs `flash`):**
   - **Etapa 0 e 0.5 (Início da Tarefa, Timer Toggl & Grilling):** Coleta imediata do Jira e disparo do timer no Toggl antes de qualquer leitura de contexto (chamadas mecânicas de MCP/Git em `flash`); leitura de contexto, alinhamento e decisões de arquitetura no modelo principal (`pro`).
   - **Etapa 1 (Auditoria BDD vs. Código):** Executar no agente principal ou subagente `cg-reviewer` (`Model: 'pro'`) — exige raciocínio crítico sobre regras de negócio.
   - **Etapa 2 (Commits Atômicos):** Tarefa mecânica. Ao delegar para subagente (`invoke_subagent`), especificar `Model: "flash"`, limitando a análise a `git status` e `git diff`.
   - **Etapa 3 (Preview e Publicação da PR):** Montar o preview apenas com base nos commits gerados e resumo do card (sem reler o código). Após o "Sim" do usuário, executar o push e `gh pr create` (se via subagente, `Model: "flash"`). **Parar o fluxo aqui por padrão** — não parar o timer nem mover o card para Code Review automaticamente.
   - **Etapa 4 (Parada do Timer Toggl, Worklog, Comentário e Transição no Jira — Somente sob Pedido Explícito):** Operação direta via MCP Toggl e MCP Jira (se via subagente, `Model: "flash"`), acionada **exclusivamente** quando o usuário pedir explicitamente após o CI validar 100%.

---

## Fluxo Orquestrado (Início ao Fechamento)

### Etapa 0: Iniciar Tarefa ou Retomar Ajustes de Code Review (`cg-jira` + Toggl MCP + Obsidian Memory)
> Execute esta etapa quando o usuário pedir para **iniciar** um card (ex: *"iniciar SN-27"*, *"começar a trabalhar no SN-27"*) ou **retomar correções** após revisão de código. Caso o usuário já tenha concluído o desenvolvimento e peça apenas para **finalizar/entregar** o card, pule diretamente para a **Etapa 1**.
>
> **⚠️ Ordem Obrigatória (Antes de Qualquer Coisa):** Ao executar esta etapa, colete **primeiro** os dados do card no Jira (passo 1) e **inicie imediatamente** o timer no Toggl (passo 2). **NÃO** leia arquivos do código, **NÃO** consulte notas do Obsidian, **NÃO** execute `codegraph_explore` e **NÃO** rode comandos de git/branch antes de concluir a coleta no Jira e confirmar o timer ativo no Toggl. Somente após isso, prossiga para a leitura do contexto da tarefa.

1. **Coletar dados do card no Jira (1º passo obrigatório):** Consulte o card via `jira_get_ticket` para extrair `<Título do Card>`, requisitos e eventual **Épico Pai (`parent`)**.
2. **Iniciar o cronômetro no Toggl imediatamente (2º passo obrigatório):** Antes de ler qualquer contexto da tarefa ou operar no repositório, inicie o timer usando a ferramenta `time-entries` (`action: "start"`) do servidor MCP `toggl`:
   - Associe ao projeto **ChatGuru** (`project_id: 4801125`, consultável via `projects` -> `action: "list"`).
   - **ATENÇÃO AO SCHEMA:** Os campos devem ser informados obrigatoriamente dentro do objeto `data` (campos na raiz são ignorados pelo MCP, gerando `(Sem descrição)` e sem projeto):
     ```json
     {
       "action": "start",
       "data": {
         "description": "<CARD-ID>: <Título do Card>",
         "project_id": 4801125,
         "type": "activity"
       }
     }
     ```
   - Realize o handshake de confirmação (`confirm_token`) exigido pelo Toggl MCP até validar o timer em execução com descrição e projeto.
3. **Ler o contexto da tarefa (somente após o timer confirmado no Toggl):**
   - **Memória no Obsidian (Opt-in):** Verifique se `${OBSIDIAN_VAULT:-$HOME/Documents/notes}/chatguru/cards/<CARD-ID>.md` existe. Se existir, recupere o histórico técnico da última sessão (`🛠️ O que foi feito` e `📌 Pendências / Próximos Passos`) para orientar o plano de ação sem perder o contexto anterior.
   - **Exploração do código:** Caso exista `.codegraph/` no repositório, execute `codegraph_explore` para mapear e apontar ao desenvolvedor os arquivos e símbolos iniciais da tarefa (ou faça a leitura direcionada dos arquivos ligados aos requisitos do card).
4. **Preparar branch e atualizar status no Jira:**
   - Crie ou faça checkout da branch `<CARD-ID>` a partir da base correta (`origin/<EPIC_KEY>` ou `origin/development`).
   - Mova o status do card no Jira para **Em Progresso** (`In Progress`) via `jira_transition`.

---

### Etapa 0.5: Refinamento Técnico ("Grilling"), Fronteiras e Fatiamento Vertical (Opcional para Features / Tarefas Complexas)
> Utilize esta etapa quando o card for uma **Feature nova**, tiver múltiplos arquivos/camadas envolvidos ou requisitos de negócio abertos. Evite pular direto para a implementação sem alinhamento prévio.

1. **Alinhamento Técnico ("Grilling"):**
   - Investigue os modelos MongoEngine, Blueprints ou workers afetados via `codegraph_explore`.
   - Formule de 2 a 3 perguntas pontuais de arquitetura ao desenvolvedor, **sempre fornecendo alternativas e uma opção recomendada** (ex: *"Devemos criar uma collection nova ou embutir no documento X? (Recomendado: embutir)"*, *"A ação da API deve ser síncrona ou disparada via Kafka/SQS?"*).
2. **Definição de Fronteiras ("Out of Scope"):**
   - Estabeleça explicitamente o que **NÃO** faz parte da entrega deste card (ex: refatorações de código legado vizinho, mudanças de schema não essenciais). Isso protege a tarefa contra *scope creep*.
3. **Fatiamento Vertical (*Vertical Slicing*):**
   - Se a tarefa for ampla, planeje a execução em fatias verticais menores de ponta a ponta (ex: *Fatia 1: Schema MongoEngine + Rota de criação*; *Fatia 2: Rota de listagem com filtros e `.only()`*).
   - Após cada fatia, execute validação intermediária com o desenvolvedor antes de avançar para a próxima camada.
4. **Registro de Especificação no Obsidian (Opt-in via `cg-note`):**
   - Caso o vault exista, salve as decisões e contratos técnicos em `chatguru/specs/<CARD-ID>.md` ou na seção de escopo da nota do card.

---

### Etapa 1: Auditoria de Requisitos (`cg-jira`)
1. Obtenha o ID do card (informado pelo usuário ou extraído de `git branch --show-current`).
2. Consulte o ticket via `jira_get_ticket` para extrair **Objetivo**, **Regras**, **Cenários BDD**, **Critérios de Aceite** e o **Épico Pai (`parent`)**.
3. Se houver nota do card no Obsidian (`chatguru/cards/<CARD-ID>.md`), cruze também as pendências técnicas anotadas anteriormente.
4. Compare o `git status` e `git diff` atual com os requisitos do card e exiba a **Matriz de Conformidade**.
   - Se houver critérios críticos não atendidos ou erros evidentes no diff, avise o usuário antes de prosseguir para os commits.

### Etapa 2: Commits Atômicos (`cg-git-commit`)
1. Caso existam alterações não commitadas na working tree, agrupe-as em commits atômicos por responsabilidade.
2. Aplique estritamente o formato em inglês sem extensão de arquivo e sem `Co-Authored-By`:
   - `<type>(<arquivo_sem_extensao>): <imperative_description>`
3. Liste os commits gerados.

### Etapa 3: Preview e Abertura da PR (`cg-github-pr`)
1. Determine a branch base (`development` ou a branch do épico pai identificado na Etapa 1).
2. Monte e apresente o **Preview Obrigatório da PR**:
   - Lista de commits locais
   - Branch atual e Branch base (`-B`)
   - Assignee (`@me`)
   - Título em português: `<type>(<CARD-ID>): <Título do card>`
   - Body estruturado (Contexto, O que foi feito, Testes realizados)
   - Comando exato (`git push -u origin ... && gh pr create ...`)
3. **AGUARDE A CONFIRMAÇÃO EXPLÍCITA DO USUÁRIO.** Nunca faça push ou crie a PR sem o "Sim" do usuário.
4. Após a confirmação, execute o comando e capture a URL da PR criada.
5. **⚠️ Regra de Parada Obrigatória Pós-PR (CI em Andamento):**
   - **NUNCA** mova o card para **Code Review** e **NUNCA** pare o timer do Toggl automaticamente após abrir ou atualizar a PR. O CI ainda não rodou 100% e podem surgir novos ajustes antes da revisão formal.
   - Informe ao usuário a URL da PR criada e sinalize explicitamente que o **card permanece em `Em Progresso`** e o **timer no Toggl continua ativo** aguardando a validação do CI.
   - Só avance para a **Etapa 4** quando o usuário solicitar explicitamente (ex: *"CI verde, pode mover para Code Review e parar o timer"*).

### Etapa 4: Envio para Code Review e Sincronização de Tempo (`cg-jira` — ⚠️ Somente sob Solicitação Explícita)
> **Gatilho Obrigatório:** Execute esta etapa **APENAS** quando o usuário pedir explicitamente para mover o card para **Code Review** e/ou **parar o timer no Toggl** (ex: após confirmar que o CI passou 100% e não há mais alterações pendentes). **Jamais execute automaticamente ao final da Etapa 3.**
> Caso o usuário peça apenas uma das ações (por exemplo, somente parar o timer ou somente mover para Code Review), execute estritamente o que foi solicitado sem disparar a outra ação sem confirmação.

1. **Parar Timer no Toggl (quando solicitado explicitamente):**
   - Verifique o timer em execução com `time-entries` (`action: "tracking-get-tracked-time-entry"`).
   - Se houver timer rodando para `<CARD-ID>`, encerre-o com `time-entries` (`action: "stop"`, confirmando via `confirm_token`) e apure a duração da sessão no formato do Jira (`Xh Ym`, ex: `1h 20m` ou `35m`).
2. **Atualizar "Controle de Tempo" no Jira (Soma Incremental, após parar o timer):**
   - Registre o tempo da sessão no Jira via `jira_add_worklog` (`issueKey: "<CARD-ID>"`, `timeSpent: "<Xh Ym>"`).
   - O Jira soma automaticamente cada novo worklog ao tempo já registrado anteriormente no card — garantindo que, se o card voltar de **Code Review** para novas correções, o tempo das novas sessões seja somado ao histórico existente sem sobrescrever nada.
3. **Comentar e Mover para Code Review (quando solicitado explicitamente):**
   - Publique um comentário no card via `jira_add_comment` com o link da PR e o resumo das alterações.
   - Exiba o comentário postado em bloco de citação (`>`) para o usuário.
   - Consulte `jira_get_transitions` e mova o card para **Code Review** (ex: transition ID `71`) via `jira_transition`.

### Etapa 5: Registro no Diário / Segundo Cérebro (`cg-note` — Opt-in)
> Esta etapa é executada de forma **opcional e transparente**. Se o usuário não tiver um vault do Obsidian configurado, ela é ignorada silenciosamente sem travar o fechamento do card.

1. Verifique se o diretório do vault existe (`${OBSIDIAN_VAULT:-$HOME/Documents/notes}`).
2. Se existir a pasta `chatguru/cards`:
   - Salve/atualize a nota técnica em `chatguru/cards/<CARD-ID>.md` com os dados consolidados da entrega (resumo, link da PR, commits e tempo decorrido).
   - Anexe a referência com link bidirecional (`[[chatguru/cards/<CARD-ID>|<CARD-ID>]]`) na seção `## 🏢 ChatGuru` da nota diária em `daily/<AAAA-MM-DD>.md`.
3. Caso o vault não exista, conclua a execução normalmente sem emitir erros.
