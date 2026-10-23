---
name: cg-github-pr
description: >-
  Montagem e abertura de Pull Requests padronizadas na ChatGuru via GitHub CLI (`gh`): título
  sempre em português com ID do card (`<type>(<CARD-ID>): <Título>`), detecção da branch base
  (`development` ou branch do épico), `--assignee @me` e confirmação prévia obrigatória antes
  do `git push` e `gh pr create`. Use quando o usuário pedir para abrir, criar, montar ou
  atualizar uma PR.
---

# ChatGuru GitHub PR (`cg-github-pr`)

Skill responsável pela preparação, pré-visualização obrigatória de segurança e abertura/atualização de Pull Requests no GitHub utilizando o GitHub CLI (`gh`).

## ⚡ Model Tiering & Economia de Contexto

- **Modelo Recomendado (`Model: 'flash'` ou `'flash_lite'`):** A montagem do template da PR e execução dos comandos `git push` e `gh pr create` são tarefas operacionais e determinísticas. Quando delegada via `invoke_subagent`, utilize `Model: "flash"`.
- **Escopo Estrito de Leitura (Zero-Bloat):**
  - Construa o título e o corpo da PR baseando-se **apenas** no histórico de commits da branch (`git log origin/<base>..HEAD --oneline`), no resumo de arquivos (`git diff --stat origin/<base>...HEAD`) e nos dados do card Jira já carregados na sessão.
  - **Não** releia arquivos inteiros do código-fonte nem execute buscas pelo repositório para redigir a descrição da PR.

---

## Regras Inegociáveis

1. **Confirmação Prévia Obrigatória (Safety Gate):**
   - **NUNCA** execute `git push` ou `gh pr create` sem antes apresentar a prévia completa da PR ao usuário e receber confirmação explícita ("Sim", "Pode abrir", "Confirmo").
2. **Título Sempre em Português com ID do Card:**
   - Formato: `<type>(<CARD-ID>): <Título do card ou descrição clara em português>`
   - Exemplo: `feat(SN-96): Implementar filtro por número, colunas de saúde e número e paginação na listagem de templates`
   - O `<type>` segue o padrão semântico (`feat`, `fix`, `refactor`, `style`, `test`, `chore`, `docs`) refletindo a entrega principal do card.
3. **Parâmetros Obrigatórios do `gh pr create`:**
   - Sempre incluir `--assignee @me`.
   - Definir explicitamente a branch base com `-B <base_branch>`:
     - Se o card pertencer a um épico que possui branch própria no repositório (ex: `SN-22`), usar `-B <EPIC-ID>`.
     - Caso contrário, usar `-B development` por padrão.
4. **Proibição de Créditos de IA:**
   - Nunca incluir rodapés, assinaturas ou menções de geração por IA/LLM no corpo ou título da PR.

---

## Passo a Passo de Execução

### 1. Coleta de Contexto Git
1. Identifique a branch atual (`git branch --show-current`).
2. Liste os commits locais que entrarão na PR em relação à branch base (`git log origin/<base>..HEAD --oneline`).
3. Verifique se já existe PR aberta para a branch (`gh pr view --json url,state 2>/dev/null || true`).

### 2. Apresentação do Preview Obrigatório
Exiba ao usuário a proposta estruturada antes de qualquer comando remoto:

- **Branch Atual:** `<branch_atual>`
- **Branch Base (`-B`):** `<development_ou_epico>`
- **Assignee:** `@me`
- **Commits Incluídos:** (lista dos commits locais)
- **Título da PR:** `<type>(<CARD-ID>): <Título em português>`
- **Descrição (Body):**
  ```markdown
  ## 📌 Contexto
  - **Card Jira:** [<CARD-ID>](https://chatguru.atlassian.net/browse/<CARD-ID>)

  ## 🛠️ O que foi feito
  - <Resumo objetivo das alterações implementadas em bullet points>

  ## ✅ Testes realizados
  - <Cenários validados e verificações executadas>
  ```
- **Comando Exato a ser executado:**
  ```bash
  git push -u origin <branch_atual> && gh pr create --title "<titulo>" --assignee @me -B <base> --body "<body_formatado>"
  ```

**PARE e aguarde a confirmação explícita do usuário.**

### 3. Publicação da PR
1. Assim que o usuário confirmar, execute o `git push` e o `gh pr create` (ou `gh pr edit` caso a PR já exista).
2. Retorne a URL oficial da PR gerada no GitHub.
