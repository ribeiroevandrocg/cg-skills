---
name: cg-workflow
description: >-
  Orquestrador ponta a ponta do fluxo de engenharia da ChatGuru combinando `cg-jira`,
  `cg-git-commit` e `cg-github-pr`: audita o card no Jira contra o código local, cria commits
  atômicos em inglês com escopo de arquivo, solicita confirmação prévia para abrir a PR em
  português no GitHub e atualiza o Jira com comentário e status Code Review. Use quando o
  usuário pedir para executar o fluxo completo de uma tarefa, finalizar um card ou rodar o
  workflow completo de Git + Jira + PR.
---

# ChatGuru End-to-End Workflow (`cg-workflow`)

Meta-skill orquestradora que conecta as três skills modulares do ecossistema ChatGuru em uma execução sequencial, segura e padronizada de ponta a ponta:

1. **[`cg-jira`](../cg-jira/SKILL.md)** — Leitura do ticket, validação de BDD/Critérios de Aceite, comentários e transição de status.
2. **[`cg-git-commit`](../cg-git-commit/SKILL.md)** — Criação de commits atômicos em inglês com escopo de arquivo sem menções de IA.
3. **[`cg-github-pr`](../cg-github-pr/SKILL.md)** — Preview obrigatório, confirmação do usuário e abertura da PR em português com ID do card.

> **Importante:** Antes de executar cada etapa abaixo, leia as instruções detalhadas da respectiva skill modular caso ainda não estejam carregadas no contexto da sessão.

---

## ⚡ Estratégia de Execução: Model Tiering & CodeGraph

Para manter latência mínima e evitar explosão no consumo de tokens de entrada:

1. **Uso do CodeGraph MCP (`codegraph_explore`):**
   - Sempre que precisar localizar funções, verificar impactos de alterações ou inspecionar símbolos durante o workflow (em repositórios com `.codegraph/`), utilize a ferramenta MCP `codegraph_explore` (ou `codegraph explore "<símbolo>"`) **antes** de `grep`/`find` ou `read_file` em arquivos grandes.
2. **Alocação Inteligente de Modelos (`pro` vs `flash`):**
   - **Etapa 1 (Auditoria BDD vs. Código):** Executar no agente principal (`Model: 'pro'`) — exige raciocínio crítico sobre regras de negócio.
   - **Etapa 2 (Commits Atômicos):** Tarefa mecânica. Ao delegar para subagente (`invoke_subagent`), especificar `Model: "flash"`, limitando a análise a `git status` e `git diff`.
   - **Etapa 3 (Preview e Publicação da PR):** Montar o preview apenas com base nos commits gerados e resumo do card (sem reler o código). Após o "Sim" do usuário, executar o push e `gh pr create` (se via subagente, `Model: "flash"`).
   - **Etapa 4 (Comentário e Transição no Jira):** Operação direta via MCP Jira (se via subagente, `Model: "flash"`).

---

## Fluxo Orquestrado em 4 Etapas

### Etapa 1: Auditoria de Requisitos (`cg-jira`)
1. Obtenha o ID do card (informado pelo usuário ou extraído de `git branch --show-current`).
2. Consulte o ticket via `jira_get_ticket` para extrair **Objetivo**, **Regras**, **Cenários BDD**, **Critérios de Aceite** e o **Épico Pai (`parent`)**.
3. Compare o `git status` e `git diff` atual com os requisitos do card e exiba a **Matriz de Conformidade**.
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

### Etapa 4: Fechamento no Jira (`cg-jira`)
1. Publique um comentário no card via `jira_add_comment` com o link da PR e o resumo das alterações.
2. Exiba o comentário postado em bloco de citação (`>`) para o usuário.
3. Consulte `jira_get_transitions` e mova o card para **Code Review** (ex: transition ID `71`) via `jira_transition`.
