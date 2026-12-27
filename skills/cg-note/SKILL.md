---
name: cg-note
description: >-
  Gerenciamento de anotações técnicas, registro de cards e diário de trabalho integrado ao
  Obsidian (ou segundo cérebro Markdown). Opera de forma totalmente opt-in e não bloqueante:
  cria e atualiza notas de cards da ChatGuru (`chatguru/cards/<CARD>.md`), anexa atividades na
  nota diária (`daily/AAAA-MM-DD.md`) e permite salvar ideias ou notas em projetos pessoais
  (`pessoal/`). Use quando o usuário pedir para registrar o trabalho no diário, fechar o dia,
  salvar uma nota de projeto ou quando chamada como etapa final do `cg-workflow`.
---

# ChatGuru Note & Diary (`cg-note`)

Skill responsável por registrar o histórico de desenvolvimento técnico e reflexões em vaults Markdown (como o Obsidian), integrando a timeline diária aos cards trabalhados e projetos pessoais.

## 🧠 Estratégia de Modelo (Model Tiering)

- **Tier recomendado:** `flash` (rápido e econômico). A criação/anexação de notas estruturadas em Markdown, specs de alinhamento e entradas cronológicas no diário é determinística e não exige raciocínio pesado de arquitetura.

## ⚡ Princípio Fundamental: Operação Opt-in & Não Bloqueante

1. **Detecção Graciosa do Vault:**
   - O diretório padrão do vault é determinado por:
     1. Variável de ambiente `OBSIDIAN_VAULT` (se definida);
     2. Fallback padrão: `$HOME/Documents/notes`.
   - Se o diretório do vault não existir na máquina do usuário, a skill **encerra silenciosamente** (ou informa com um aviso simples) **sem gerar erro e sem travar** qualquer fluxo principal (`cg-workflow`).
2. **Sem Fricção para outros Desenvolvedores:**
   - Desenvolvedores que não possuem o vault configurado continuam utilizando Git, Jira, Toggl e PRs com 100% das funcionalidades intactas.
3. **Preservação de Conteúdo Manual:**
   - Ao editar notas existentes (especialmente a nota diária), **nunca** apague anotações manuais que o usuário já tenha escrito. Sempre anexe novas entradas nas seções correspondentes.

---

## 🏛️ Estrutura de Destinos no Vault

Quando o vault existir, os arquivos são organizados por contexto:

```text
$OBSIDIAN_VAULT/
├── daily/AAAA-MM-DD.md             # Linha do tempo única (o dia como um todo)
├── chatguru/
│   ├── cards/<CARD-ID>.md          # Nota técnica detalhada do card (SN-96, TECH-6800)
│   ├── specs/<CARD-ID>.md          # Especificações de arquitetura e fatiamento vertical
│   └── docs/                       # Documentações internas de arquitetura
└── pessoal/
    ├── projetos/<NomeProjeto>.md   # Ideias e projetos próprios livres
    └── notas/                      # Insights e pensamentos avulsos
```

---

## 🛠️ Modos de Operação

### Modo 1: Registrar Conclusão / Progresso de Card ChatGuru
*(Acionado diretamente ou automaticamente no final do `cg-workflow`)*

1. Verifique se `$OBSIDIAN_VAULT/chatguru/cards` existe. Se não existir, ignore.
2. **Criar ou Atualizar a Nota do Card (`chatguru/cards/<CARD-ID>.md`):**
   - Extraia os metadados da sessão (Jira ID, título do card, branch, link da PR, commits gerados e tempo decorrido no Toggl).
   - Obtenha a data (`date +%Y-%m-%d`) e hora local atual (`date +%H:%M`).
   - **Regra de Concisão e Escopo (Delta da Sessão):**
     - O link da PR já dá acesso à árvore completa de commits e ao diff consolidado.
     - **Nunca** copie todo o histórico passado da branch ou todos os commits antigos da PR.
     - Em `🛠️ O que foi feito`, registre **apenas as alterações e entregas realizadas na sessão atual**.
     - Em `📦 Commits da Sessão`, liste apenas os commits produzidos nesta intervenção (ou deixe vazio se não houver commits novos).
     - Sempre inclua ou atualize o campo `- **Última Modificação:** <AAAA-MM-DD HH:MM>`.
   - Formate a nota baseando-se no modelo:
     ```markdown
     # Card: <CARD-ID> - <Título>

     - **Card Jira:** [<CARD-ID>](https://cguru.atlassian.net/browse/<CARD-ID>)
     - **Data:** <AAAA-MM-DD>
     - **Última Modificação:** <AAAA-MM-DD HH:MM>
     - **Status:** <Em Progresso | Code Review | QA | Concluído>
     - **Branch:** `<branch_name>`
     - **PR:** [<URL da PR>](<URL da PR>)
     - **Tempo Registrado:** <tempo decorrido no Toggl / Worklog>

     ---

     ## 🛠️ O que foi feito
     - <Bullet points objetivos apenas do que foi trabalhado nesta sessão>

     ## 📦 Commits da Sessão
     - `<hash>` - `<mensagem do commit>`

     ## 📌 Pendências / Próximos Passos
     - <Se houver itens a retomar>
     ```
3. **Registrar na Nota Diária (`daily/AAAA-MM-DD.md`):**
   - Obtenha a data atual (`date +%Y-%m-%d`) e o horário (`date +%H:%M`).
   - Se a nota diária não existir, crie-a com o cabeçalho padrão:
     ```markdown
     # AAAA-MM-DD

     ## 🏢 ChatGuru
     - HH:MM | [[chatguru/cards/<CARD-ID>|<CARD-ID>]]: <Resumo conciso da entrega da sessão> (PR #<NUM>).

     ## 💡 Pessoal & Estudos

     ## 🧠 Reflexão / Retomada
     ```
   - Se já existir:
     - Localize a seção `## 🏢 ChatGuru`.
     - Anexe a linha com o carimbo de horário local: `- HH:MM | [[chatguru/cards/<CARD-ID>|<CARD-ID>]]: <Resumo da sessão> (PR #<NUM>).`
     - O horário funciona como marcador cronológico da jornada diária.

---

### Modo 2: Fechamento do Dia (Resumo Diário)
*(Acionado quando o usuário diz: "Feche meu dia", "Atualize o diário de hoje", etc.)*

1. Inspecione o histórico da sessão (ou commits recentes da data atual).
2. Obtenha a hora local atual (`HH:MM`).
3. Abra a nota diária correspondente em `daily/AAAA-MM-DD.md`.
4. Preencha ou anexe as atividades concluídas na seção `## 🏢 ChatGuru` com o prefixo de horário (`- HH:MM | ...`).
5. Se o usuário mencionar estudos ou tarefas pessoais na conversa, anexe em `## 💡 Pessoal & Estudos` (com `- HH:MM | ...`).
6. Apresente ao usuário um preview conciso do que foi gravado no diário.

---

### Modo 3: Anotação em Projeto Pessoal
*(Acionado quando o usuário diz: "Guarde essa ideia no projeto pessoal X", "Anote isso nas minhas notas", etc.)*

1. Verifique a existência de `$OBSIDIAN_VAULT/pessoal`.
2. Se for um projeto:
   - Crie ou anexe à nota `$OBSIDIAN_VAULT/pessoal/projetos/<NomeDoProjeto>.md`.
   - Formato livre, sem amarras de Jira ou BDD.
3. Se for um insight rápido ou nota solta:
   - Salve em `$OBSIDIAN_VAULT/pessoal/notas/<Titulo>.md` ou anexe na seção `## 💡 Pessoal & Estudos` do dia atual.
4. Confirme para o usuário o caminho do arquivo onde o registro foi salvo.

---

### Modo 4: Consultar Memória Prévia de Card ou Docs Técnicos
*(Acionado quando o usuário ou outra skill pede para verificar o contexto de um card, retomar trabalho ou consultar arquitetura interna)*

1. **Consulta Cirúrgica de Card (`chatguru/cards/<CARD-ID>.md`):**
   - Verifique se `$OBSIDIAN_VAULT/chatguru/cards/<CARD-ID>.md` existe.
   - Se existir, leia o arquivo e extraia:
     - Última data e horário de modificação.
     - Resumo do que foi feito (`🛠️ O que foi feito`).
     - Pendências e próximos passos registrados (`📌 Pendências / Próximos Passos`).
   - Apresente um resumo sucinto ao desenvolvedor para restabelecer a continuidade.
2. **Consulta a Guias de Arquitetura (`chatguru/docs/`):**
   - Se a tarefa envolver padrões de projeto específicos (ex: autenticação, websockets, mongodb), verifique se há arquivos em `$OBSIDIAN_VAULT/chatguru/docs/`.
   - Incorpore as decisões técnicas já documentadas para evitar que a IA tome caminhos divergentes do padrão da empresa.
3. **Opt-in Total:** Se a pasta ou o arquivo não existirem, o agente segue o fluxo habitual sem alertar erro.

---

### Modo 5: Salvar Especificação Técnica / Alinhamento de Card ("to-spec")
*(Acionado quando o usuário ou o `cg-workflow` conclui uma etapa de refinamento técnico/grilling antes da implementação)*

1. Verifique se `$OBSIDIAN_VAULT/chatguru` existe e crie a pasta `specs/` se necessário (`mkdir -p "$OBSIDIAN_VAULT/chatguru/specs"`).
2. Salve a especificação técnica em `chatguru/specs/<CARD-ID>.md` estruturada com:
   ```markdown
   # Especificação Técnica: <CARD-ID> - <Título>

   - **Card:** [<CARD-ID>](https://cguru.atlassian.net/browse/<CARD-ID>)
   - **Data de Alinhamento:** <AAAA-MM-DD HH:MM>
   - **Branch:** `<branch_name>`

   ## 🎯 Objetivo & Problema
   - <Contexto do card e o problema a ser resolvido>

   ## 💡 Solução & Decisões Arquiteturais
   - <Decisões tomadas no alinhamento: schemas, collections, endpoints, fila síncrona/assíncrona>

   ## 🍰 Fatiamento Vertical (Vertical Slicing)
   - **Fatia 1:** <Camada inicial testável, ex: Schema + Rota de criação>
   - **Fatia 2:** <Próxima camada, ex: Rota de listagem com filtros>
   - **Fatia 3:** <Workers / Tarefas assíncronas / Frontend>

   ## 🚫 Fora de Escopo (Out of Scope)
   - <O que explicitamente NÃO será feito neste card para blindar contra scope creep>
   ```
3. Confirme de forma concisa para o desenvolvedor que a especificação técnica foi registrada no vault.
