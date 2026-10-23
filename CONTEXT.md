# Contexto do Projeto: `cg-skills`

> **Instruções para Sessões de IA:** Leia este documento ao iniciar uma sessão nesta pasta para restaurar imediatamente o contexto do projeto, seu histórico e seus objetivos.

---

## 🎯 Objetivo do Projeto

Criar, testar, lapidar e manter um ecossistema de **skills customizadas para o time de desenvolvimento da ChatGuru**. O projeto começa como um laboratório pessoal do desenvolvedor e será futuramente disponibilizado como repositório oficial da organização no GitHub (`org-chatguru`).

---

## 🏗️ Estrutura Atual do Repositório

```text
cg-skills/
├── README.md                 # Visão geral, catálogo e guia de instalação
├── CONTEXT.md                # Este documento de contexto para agentes de IA
├── skills/
│   └── cg-git-jira/
│       └── SKILL.md          # Skill do fluxo completo Git + Jira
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

## 🔗 Links e Integração Local

As skills em desenvolvimento aqui estão linkadas diretamente com o ambiente de execução do Antigravity CLI do usuário:

- `~/.gemini/antigravity-cli/skills/cg-git-jira`  
  ↳ `~/.agents/skills/cg-git-jira`  
  ↳ `/Users/ribeiroevandro/workspace/chatguru/cg-skills/skills/cg-git-jira`

Qualquer edição em `skills/cg-git-jira/SKILL.md` reflete instantaneamente nos agentes ativos.

---

## 📋 Próximos Passos Sugeridos

1. Criar um script `install.sh` para facilitar a instalação para qualquer desenvolvedor do time.
2. Adicionar suporte a outros fluxos Jira (ex: mover para `Em Progresso` no início da tarefa, mover para `QA` após aprovação).
3. Desenvolver a próxima skill: `cg-code-review` (revisão de padrões de código específicos da ChatGuru, como queries MongoEngine, handlers Tornado/Flask e boas práticas de Docker).
