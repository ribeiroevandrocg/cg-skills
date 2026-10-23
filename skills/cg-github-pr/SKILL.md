---
name: cg-github-pr
description: >-
  Montagem e abertura de Pull Requests padronizadas na ChatGuru via GitHub CLI (`gh`): título
  sempre em português com ID do card (`<type>(<CARD-ID>): <Título>`), templates específicos
  para Bug e Feature, detecção da branch base (`development` ou branch do épico),
  `--assignee @me` e confirmação prévia obrigatória antes do `git push` e `gh pr create`.
  Use quando o usuário pedir para abrir, criar, montar ou atualizar uma PR.
---

# ChatGuru GitHub PR (`cg-github-pr`)

Skill responsável pela preparação, checklist técnico, pré-visualização obrigatória de segurança e abertura/atualização de Pull Requests no GitHub utilizando o GitHub CLI (`gh`).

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
   - O `<type>` segue o padrão semântico (`feat`, `fix`, `perf`, `refactor`, `style`, `test`, `chore`, `docs`) refletindo a entrega principal do card.
3. **Parâmetros Obrigatórios do `gh pr create`:**
   - Sempre incluir `--assignee @me`.
   - Definir explicitamente a branch base com `-B <base_branch>`:
     - Se o card pertencer a um épico que possui branch de integração própria no repositório (ex: `SN-22`, `TECH-6724`), usar `-B <EPIC-ID>`.
     - Caso contrário, usar `-B development` por padrão (`main` só recebe PR de release `development -> main`).
4. **Proibição de Créditos de IA:**
   - **NUNCA** incluir rodapés (`Generated with...`), assinaturas ou menções de IA/LLM no corpo ou título da PR.

---

## Passo a Passo de Execução

### 1. Coleta de Contexto Git e Checklist Técnico
1. Identifique a branch atual (`git branch --show-current`) e sincronize referências da base (`git fetch origin <base> --quiet`).
2. Liste os commits locais (`git log --oneline origin/<base>..HEAD`) e os arquivos tocados (`git diff --stat origin/<base>...HEAD`).
3. Verifique se já existe PR aberta para a branch (`gh pr list --head "$(git branch --show-current)" --state open --json number,url`).
4. **Checklist de Artefatos do `cg_platform` (alerte no preview se aplicável):**
   - Tocou em `one-click-to-go/src/`? Verifique se `one-click-to-go/dist/` foi rebuildado (`npm run build`) e commitado.
   - Alterou JS/CSS em `static/`? Verifique se o cachebuster/versão foi atualizado nos templates.
   - Criou worker novo em `service_tasks/tasks/`? Verifique se foi registrado em `_docker/docker-compose/local/apps.yaml` e `homol/apps.yaml`.

### 2. Escolha do Template de Descrição (Body)

Escolha o template adequado conforme a natureza da tarefa:

#### Opção A: Para Features / Melhorias (`feat`, `refactor`, `perf`)
```markdown
## 📌 Contexto
- **Card Jira:** [<CARD-ID>](https://cguru.atlassian.net/browse/<CARD-ID>)

## 🛠️ Resumo e Mudanças
- `<caminho/arquivo.py>`: <resumo objetivo do que mudou>
- <impacto em models/índices/workers se houver>

## ✅ Testes Realizados
- <arquivos de teste executados e cenários BDD validados>

## 🚀 Como Testar
- <passo a passo objetivo de validação>
```

#### Opção B: Para Correção de Bugs (`fix`)
```markdown
## 📌 Contexto
- **Card Jira:** [<CARD-ID>](https://cguru.atlassian.net/browse/<CARD-ID>)

## 🐛 Problema e Causa Raiz
- **Sintoma:** <o que acontecia>
- **Causa Raiz:** <por que acontecia — `arquivo:função` e fluxo>

## 🛠️ Correção Aplicada
- <o que mudou e por que essa abordagem foi escolhida>

## ✅ Testes Realizados
- <teste que reproduz o bug e passa com a correção + lint nos arquivos alterados>

## 🚀 Como Testar
- <passo a passo objetivo para reproduzir e validar a correção>
```

### 3. Apresentação do Preview Obrigatório
Exiba ao usuário a proposta estruturada antes de qualquer comando remoto:

- **Branch Atual:** `<branch_atual>`
- **Branch Base (`-B`):** `<development_ou_epico>`
- **Assignee:** `@me`
- **Commits Incluídos:** (lista dos commits locais)
- **Título da PR:** `<type>(<CARD-ID>): <Título em português>`
- **Descrição (Body):** (bloco markdown renderizado conforme Opção A ou B)
- **Comando Exato a ser executado:**
  ```bash
  git push -u origin <branch_atual> && gh pr create --title "<titulo>" --assignee @me -B <base> --body "<body_formatado>"
  ```

**PARE e aguarde a confirmação explícita do usuário.**

### 4. Publicação da PR
1. Assim que o usuário confirmar, execute o `git push` e o `gh pr create` (ou `gh pr edit` caso a PR já exista).
2. Retorne a URL oficial da PR gerada no GitHub.
