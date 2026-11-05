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
   - Extraia os metadados confirmados da sessão (Jira ID, título do card, branch, link da PR, commits gerados e tempo decorrido no Toggl).
   - Formate a nota baseando-se no modelo:
     ```markdown
     # Card: <CARD-ID> - <Título>

     - **Card Jira:** [<CARD-ID>](https://cguru.atlassian.net/browse/<CARD-ID>)
     - **Data:** <AAAA-MM-DD>
     - **Status:** <Em Progresso | Code Review | QA | Concluído>
     - **Branch:** `<branch_name>`
     - **PR:** [<URL da PR>](<URL da PR>)
     - **Tempo Registrado:** <tempo decorrido no Toggl / Worklog>

     ---

     ## 🛠️ O que foi feito
     - <Bullet points objetivos das entregas técnicas>

     ## 📦 Commits Atômicos
     - `<hash>` - `<mensagem do commit>`
     ```
3. **Registrar na Nota Diária (`daily/AAAA-MM-DD.md`):**
   - Obtenha a data atual no fuso local (`date +%Y-%m-%d`).
   - Se a nota diária não existir, crie-a com o cabeçalho padrão:
     ```markdown
     # AAAA-MM-DD

     ## 🏢 ChatGuru
     - [[chatguru/cards/<CARD-ID>|<CARD-ID>]]: <Título ou resumo da entrega> (PR #<NUM>).

     ## 💡 Pessoal & Estudos

     ## 🧠 Reflexão / Retomada
     ```
   - Se já existir, localize a seção `## 🏢 ChatGuru` e anexe a linha referenciando o card com link bidirecional (`[[chatguru/cards/<CARD-ID>|<CARD-ID>]]`).

---

### Modo 2: Fechamento do Dia (Resumo Diário)
*(Acionado quando o usuário diz: "Feche meu dia", "Atualize o diário de hoje", etc.)*

1. Inspecione o histórico da sessão (ou commits recentes da data atual).
2. Abra a nota diária correspondente em `daily/AAAA-MM-DD.md`.
3. Preencha as atividades concluídas na seção `## 🏢 ChatGuru`.
4. Se o usuário mencionar estudos ou tarefas pessoais na conversa, anexe em `## 💡 Pessoal & Estudos`.
5. Apresente ao usuário um preview conciso do que foi gravado no diário.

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
