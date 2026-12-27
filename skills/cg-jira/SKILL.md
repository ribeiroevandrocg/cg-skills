---
name: cg-jira
description: >-
  Gerenciamento e auditoria de cards no Jira da ChatGuru com apontamento automático de horas no
  Toggl e Worklog: leitura de tickets, extração de critérios de aceite e cenários BDD, matriz de
  conformidade contra o git diff, detecção de épico pai, início/parada de timer no Toggl MCP,
  registro incremental de Worklog no Jira (`jira_add_worklog`), comentários pós-PR e transição de
  status (Em Progresso, Code Review, QA, Blocked). Use quando o usuário mencionar um card do Jira
  (ex: SN-96, TECH-123), pedir para iniciar um card, validar requisitos/BDD, comentar ou mover status.
---

# ChatGuru Jira (`cg-jira`)

Skill dedicada à interação padronizada com o Jira e o Toggl no fluxo de engenharia da ChatGuru: leitura de requisitos, controle automático de tempo de atuação (Toggl MCP + Jira Worklog incremental), auditoria de código contra critérios de aceite/BDD, documentação pós-PR e movimentação de status.

## ⚡ Model Tiering & Eficiência de Contexto (CodeGraph)

- **Auditoria de Requisitos e BDD (`Model: 'pro'`):** A validação semântica entre os critérios do card e o código-fonte exige alto raciocínio crítico. Deve ser executada no modelo `pro`.
- **Ações Mecânicas Pós-PR e Timer (`Model: 'flash'`):** Operações diretas como iniciar/parar timer no Toggl (`time-entries`), registrar worklog (`jira_add_worklog`), postar comentário pós-PR (`jira_add_comment`) e transicionar status (`jira_transition`) podem ser delegadas ou executadas com modelo rápido (`flash`).
- **Busca Cirúrgica com CodeGraph MCP:**
  - Durante a auditoria de conformidade, baseie-se primeiro em `git status` e `git diff`.
  - Se precisar investigar símbolos, funções chamadas, models ou rotas além das linhas visíveis no diff (em repositórios com `.codegraph/`), **use obrigatoriamente a ferramenta MCP `codegraph_explore`** (ou `codegraph explore "<símbolo ou pergunta>"` via terminal) **antes** de ler arquivos inteiros ou rodar `grep`/`find`. Isso evita carregar arquivos monolíticos inteiros e reduz drasticamente o consumo de tokens.

---

## 1. Identificação do Card e Épico Pai

1. **Inferência do Card ID:**
   - Se o usuário informar o ID (ex: `SN-96`, `TECH-1234`), utilize-o diretamente.
   - Caso não informe, extraia automaticamente da branch atual executando `git branch --show-current` (padrão `[A-Z]+-[0-9]+`).
2. **Leitura do Ticket no Jira:**
   - Chame `jira_get_ticket` com o `issueKey` identificado.
   - Extraia e estruture:
     - **Resumo / Título** e **Status Atual**
     - **Épico / Card Pai (`parent`):** Caso exista (ex: `SN-22`), verifique se há uma branch remota correspondente (`git ls-remote --heads origin <EPIC_KEY>`) para orientar a branch base da PR.
     - **Objetivo e Regras de Negócio**
     - **Cenários BDD (`Dado / Quando / Então`)**
     - **Critérios de Aceite**
     - **Fronteiras e Fora de Escopo (`Out of Scope`):** Identifique o que explicitamente não deve ser alterado ou refatorado nesta demanda para evitar *scope creep*.
3. **Consulta de Memória no Segundo Cérebro (Obsidian — Opt-in):**
   - **Atenção ao iniciar/retomar um card (Seção 4.1):** Execute esta leitura **somente após** coletar os dados no Jira e confirmar o cronômetro iniciado no Toggl.
   - Verifique de forma não bloqueante se existe a nota do card no vault do Obsidian:
     `${OBSIDIAN_VAULT:-$HOME/Documents/notes}/chatguru/cards/<CARD-ID>.md`
   - Se o arquivo existir, leia-o cirurgicamente para recuperar o contexto prévio:
     - **Última Modificação** e o que já foi entregue (`🛠️ O que foi feito`).
     - **Pendências / Próximos Passos (`📌 Pendências / Próximos Passos`)**: essencial para dar continuidade imediata a tarefas pausadas ou correções de Code Review sem perder o fio da meada.
   - Se encontrar registros anteriores, informe concisamente o desenvolvedor:
     > *"Memória recuperada do Obsidian (última alteração: AAAA-MM-DD HH:MM). Pendências anteriores: [...]"*
   - Caso o arquivo ou o vault não existam, siga adiante normalmente sem emitir avisos ou erros.

---

## 2. Matriz de Conformidade & Fronteiras (Código vs. Card)

Quando acionada para validar o desenvolvimento antes do commit ou PR:
1. Inspecione as alterações atuais com `git status` e `git diff` (incluindo staged e unstaged).
2. Confronte cada **Critério de Aceite** e **Cenário BDD** do card com o código implementado.
3. Apresente ao usuário uma tabela ou lista clara:
   - `[x]` Critério atendido (citando o arquivo/função correspondente).
   - `[ ]` Critério pendente ou parcialmente atendido (alertando o que falta antes de seguir).
4. **Demarcação de Fora de Escopo (`Out of Scope`):**
   - Aponte os itens ou arquivos tocados apenas tangencialmente que estão fora do escopo funcional do card, garantindo alinhamento mútuo antes do commit e da PR.

---

## 3. Comentário Pós-PR no Jira

Após a abertura ou atualização de uma Pull Request:
1. Adicione um comentário estruturado no card via `jira_add_comment` contendo:
   - Link direto da Pull Request criada no GitHub.
   - Resumo objetivo em bullet points das entregas técnicas realizadas.
2. **Menções a Usuários no Jira:**
   - **Sempre utilize `@Nome Completo`** diretamente no texto (ex: `@Laura Pereira Borges`, `@Cleber Delgado`, `@Wesley Sousa dos Santos`).
   - **NUNCA utilize** marcações do tipo `[~accountid:...]` ou `[~username]`, pois o Jira Cloud renderiza essa sintaxe como texto puro literal e não ativa a menção/notificação do usuário.
3. **Transparência obrigatória:** Reproduza na resposta ao usuário o texto exato do comentário postado utilizando bloco de citação (`>`).
4. **Sem menção de IA:** Nunca inclua referências a agentes de IA ou LLMs no comentário.

---

## 4. Sub-Fluxos de Transição de Status e Controle de Tempo (Toggl + Jira Worklog)

Sempre consulte as transições disponíveis primeiro via `jira_get_transitions` para obter o `transitionId` exato da instância antes de chamar `jira_transition`.

> **Protocolo `confirm_token` do Toggl MCP:** As ações de mutação no Toggl (`start`, `stop`) exigem handshake em duas chamadas: chame primeiro sem `confirm_token` para obter o token retornado pela ferramenta e, em seguida, chame novamente passando o `confirm_token` recebido para efetivar a operação. Caso o MCP retorne `401 Not authenticated`, acione a ferramenta `auth` do servidor `toggl` para autenticar.

### 4.1. Iniciar Tarefa ou Retomar Correções (`Em Progresso` / `In Progress`)
Quando o desenvolvedor pedir para iniciar um card (ex: *"iniciar SN-27"* ou *"começar a atuar no SN-27"*) ou retomar ajustes após Code Review:

> **⚠️ Ordem Obrigatória (Antes de Qualquer Coisa):** Primeiro colete os dados do card no Jira (passo 1) e inicie imediatamente o cronômetro no Toggl (passo 2). **NÃO** leia notas do Obsidian, **NÃO** explore o código (`codegraph_explore`, `read_file`, `grep`) e **NÃO** execute operações locais de branch antes de confirmar o timer ativo no Toggl.

1. **Coletar dados do Jira:** Chame `jira_get_ticket` para ler o resumo (`<Título do Card>`), requisitos e identificar se há um épico pai (`parent`).
2. **Iniciar Cronômetro no Toggl (`time-entries` -> `start`) — imediatamente após coletar o Jira:**
   - Obtenha o `project_id` do projeto **ChatGuru** (consulte via `projects` com `action: "list"` caso necessário; o ID no workspace ChatGuru é `4801125`).
   - Inicie o registro de tempo usando a ferramenta `time-entries` do servidor MCP `toggl`.
   - **IMPORTANTE (Estrutura do MCP Toggl):** Os parâmetros de início **DEVEM** ser passados obrigatoriamente dentro do campo `data`. Passá-los fora de `data` faz com que o servidor MCP ignore os campos silenciosamente, iniciando o timer como `(Sem descrição)` e sem projeto.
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
   - Complete o handshake de mutação enviando o `confirm_token` retornado até certificar-se de que o timer está ativo com a descrição e o projeto configurados.
3. **Ler o contexto da tarefa (somente após o timer confirmado no Toggl):**
   - Consulte a memória do card no Obsidian (Seção 1, item 3, opt-in) para recuperar histórico e pendências da sessão anterior.
   - Se existir `.codegraph/` no repositório, execute `codegraph_explore` com os termos/rotas/models citados no card para indicar ao desenvolvedor os arquivos exatos de ponto de partida.
4. Verifique se a working tree tem alterações rastreadas pendentes (`git status --porcelain --untracked-files=no`). Se houver, avise antes de trocar de branch.
5. Determine a branch base correta:
   - Se houver épico pai com branch de integração remota (`git ls-remote --exit-code --heads origin <EPIC_KEY>`), use `BASE="<EPIC_KEY>"`.
   - Caso contrário, use `BASE="development"` (ou `main` apenas se o usuário indicar hotfix explícito).
6. Sincronize a base e crie/faça checkout da branch padronizada (`<CARD-ID>` ou `<CARD-ID>-<sufixo>`):
   ```bash
   git fetch origin "$BASE" --quiet
   # Se a branch já existir localmente ou no origin, faça switch; caso contrário, crie a partir de origin/$BASE sem rastrear a base:
   git switch "<CARD-ID>" 2>/dev/null || git switch -c "<CARD-ID>" --no-track "origin/$BASE"
   ```
7. Consulte `jira_get_transitions` e, caso o card ainda não esteja em **Em Progresso** (`In Progress`), mova-o via `jira_transition`.

### 4.2. Enviar para Revisão (`Code Review`) e Sincronizar Tempo *(⚠️ Somente sob Solicitação Explícita)*
> **Importante:** Abrir ou atualizar uma PR **NÃO** deve disparar esta etapa automaticamente. Enquanto o CI não concluir 100%, o card deve permanecer em **Em Progresso** e o timer no Toggl deve continuar rodando para contabilizar eventuais ajustes. Execute apenas quando o desenvolvedor pedir explicitamente (ex: *"CI verde, mova para Code Review e pare o timer"*).

Quando solicitado explicitamente pelo desenvolvedor:
1. **Parar Cronômetro no Toggl e Apurar Tempo da Sessão:**
   - Consulte o timer em andamento via `time-entries` com `action: "tracking-get-tracked-time-entry"`.
   - Caso haja um timer ativo referente ao `<CARD-ID>`, pare-o chamando `time-entries` com `action: "stop"` (realizando o handshake de `confirm_token`).
   - Calcule a duração da sessão encerrada (ou obtenha do retorno do `stop` / `list` de hoje para `<CARD-ID>`) e converta para o formato do Jira (`Xh Ym`, ex: `1h 25m` ou `45m`, mínimo de `1m` quando houver tempo registrado).
2. **Somar Tempo no "Controle de Tempo" do Jira (`jira_add_worklog`):**
   - Chame `jira_add_worklog` passando:
     - `issueKey`: `<CARD-ID>`
     - `timeSpent`: duração apurada no formato Jira (ex: `"1h 25m"`)
     - `comment`: `"Atuação no card <CARD-ID> (sincronizado via Toggl)"`
   - Como o Jira acumula automaticamente cada entrada de worklog no campo **Controle de Tempo**, novas demandas ou correções após Code Review basta repetirem o ciclo (iniciar timer -> parar timer -> `jira_add_worklog`), somando o novo período ao total já existente no card.
3. Registre o comentário pós-PR (Seção 3) via `jira_add_comment` e exiba-o em bloco de citação (`>`).
4. Consulte `jira_get_transitions` e mova o card para **Code Review** (ex: transition ID `71`) via `jira_transition`.

### 4.3. Enviar para Homologação (`QA` / `Homologação`)
Quando a PR for aprovada/mergeada ou o desenvolvedor solicitar envio para QA:
1. Verifique se há algum timer residual ativo para o `<CARD-ID>` no Toggl (`tracking-get-tracked-time-entry`). Se houver, pare-o (`stop`) e adicione o worklog correspondente via `jira_add_worklog`.
2. Adicione um comentário estruturado via `jira_add_comment` com o **Roteiro de Homologação (QA)** derivado dos Cenários BDD do card (pré-condições, passos de teste e resultado esperado) e exiba-o em bloco de citação (`>`).
3. Consulte `jira_get_transitions` e mova o card para **QA / Homologação** via `jira_transition`.

### 4.4. Registrar Impedimento (`Blocked` / `Impedido`)
Quando o desenvolvedor relatar um bloqueio técnico, dependência externa ou dúvida de negócio:
1. Se houver um timer ativo para o `<CARD-ID>` no Toggl, pare-o (`stop`) e registre o tempo parcial trabalhado até o momento no Jira via `jira_add_worklog`.
2. Confirme o motivo claro do bloqueio (e o card/time bloqueador, se houver).
3. Publique um comentário detalhando o impedimento via `jira_add_comment` e exiba-o em bloco de citação (`>`).
4. Consulte `jira_get_transitions` e mova o card para **Blocked** (`Impedido`) via `jira_transition`.
