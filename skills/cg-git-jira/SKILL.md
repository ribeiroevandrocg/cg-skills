---
name: cg-git-jira
description: >-
  [Legado - Prefira usar `cg-workflow`, `cg-jira`, `cg-git-commit` ou `cg-github-pr`]
  Fluxo de trabalho integrado Git + Jira para a ChatGuru: leitura e validação de cards no Jira
  (critérios de aceite e BDD), geração de commits atômicos em inglês com escopo de arquivo,
  confirmação prévia obrigatória e abertura de PRs com GitHub CLI (`gh`), e atualização de status no Jira.
---

# ChatGuru Git + Jira Workflow (Legado)

> **Nota de Migração:** Esta skill monolítica foi decomposta em skills modulares seguindo o Princípio da Responsabilidade Única. Prefira acionar **`cg-workflow`** (para o fluxo completo) ou as skills individuais **`cg-jira`**, **`cg-git-commit`** e **`cg-github-pr`**.

Guia operacional e padronizado para o ciclo completo de desenvolvimento de tarefas no ChatGuru: leitura do card Jira, conferência de código contra os critérios de aceite, commits semânticos atômicos, abertura de PR e transição de status no Jira.

## Regras Inegociáveis

1. **Commits sempre em inglês:**
   - Formato: `<type>(<scope_or_file_without_ext>): <imperative_description>`
   - O escopo deve ser o nome do arquivo principal sem extensão ou módulo lógico (ex: `feat(routes_templates): add phone filter support`, `fix(filters_bar): resolve selection binding`, `refactor(list): remove placeholder button`).
   - Commits atômicos agrupando alterações com a mesma responsabilidade.
2. **Confirmação Prévia Obrigatória para PR:**
   - **NUNCA** execute `git push` ou `gh pr create` antes de mostrar para o usuário:
     - Lista dos commits locais
     - Branch base (`-B`)
     - Título da PR
     - Descrição estruturada (Body)
     - Comando exato a ser executado
   - Aguarde o "Sim" ou confirmação explícita do usuário antes de rodar os comandos.
3. **PR sempre em português com ID do card:**
   - O título da PR deve ser em português e conter o ID do card entre parênteses para facilitar a busca no GitHub:
     - Formato: `<type>(<CARD-ID>): <Título do card ou descrição clara>`
     - Exemplo: `feat(SN-96): Implementar filtro por número, colunas de saúde e número e paginação na listagem de templates`
   - Parâmetro `--assignee @me` sempre presente.
   - Branch base: por padrão `-B development`, ou a branch do épico (ex: `-B SN-22`) se informado ou indicado no parent do card.
4. **Sem créditos ou menções de IA:**
   - Nunca adicionar `Co-Authored-By` ou referências a LLM/IA nos commits ou descrições de PR.

---

## As 4 Etapas do Fluxo

### Etapa 1: Leitura e Validação do Card Jira
1. Quando o usuário mencionar um card (ex: `SN-96`, `TECH-1234`):
   - Chame a ferramenta `jira_get_ticket` com o `issueKey`.
   - Extraia as seções essenciais: **Objetivo**, **Regras**, **Cenários BDD** e **Critérios de Aceite**.
2. Analise o estado atual do repositório (`git status`, `git diff`).
3. Apresente ao usuário uma matriz de conformidade confrontando o que foi implementado no código contra cada critério do card.

### Etapa 2: Criação dos Commits
1. Identifique os arquivos modificados e divida-os em commits atômicos e lógicos.
2. Use mensagens em inglês no imperativo, minúsculas após os dois pontos, sem ponto final:
   - `feat(arquivo): add ...`
   - `fix(arquivo): fix ...`
   - `refactor(arquivo): refactor ...`
   - `style(arquivo): adjust styling ...`
   - `test(arquivo): add tests for ...`
3. Execute os commits locais (`git add <arquivos> && git commit -m "..."`).

### Etapa 3: Proposta e Abertura de Pull Request
1. Monte e exiba a proposta completa da PR para o usuário:
   - **Branch Base (`-B`):** `development` ou branch do épico
   - **Branch Atual:** `git branch --show-current`
   - **Assignee:** `@me`
   - **Título:** `<type>(<CARD-ID>): <Título do card>`
   - **Body (Descrição):**
     - O que foi feito (bullet points objetivos)
     - Testes realizados
   - **Comando:** `git push -u origin <branch> && gh pr create --title "..." --assignee @me -B <base> --body "..."`
2. **Espere a confirmação do usuário.**
3. Após o "Sim", execute o comando e retorne a URL da PR criada.

### Etapa 4: Atualização no Jira (Pós-PR)
1. Adicione um comentário no card Jira via `jira_add_comment`:
   - Inclua o link da PR criada.
   - Liste resumidamente as alterações contempladas.
   - Reproduza o comentário em bloco de citação (`>`) na resposta ao usuário.
2. Verifique as transições do card via `jira_get_transitions`.
3. Mova o card para **Code Review** (ou o status correspondente) via `jira_transition`.
