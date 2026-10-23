# Contexto do Projeto: `cg-skills`

> **Instruções para Sessões de IA:** Leia este documento ao iniciar uma sessão nesta pasta para restaurar imediatamente o contexto do projeto, seu histórico e seus objetivos.

---

## 🎯 Objetivo do Projeto

Criar, testar, lapidar e manter um ecossistema de **skills modulares customizadas para o time de desenvolvimento da ChatGuru**. O projeto começa como um laboratório pessoal do desenvolvedor e será futuramente disponibilizado como repositório oficial da organização no GitHub (`org-chatguru`).

---

## 🏗️ Filosofia de Arquitetura: Decomposição Modular

Inicialmente, criamos uma skill única (`cg-git-jira`) para validar o fluxo. O projeto agora adota uma **arquitetura modular baseada no Princípio da Responsabilidade Única (SRP)**:

1. **`cg-jira`**: Especializada exclusivamente no Jira (leitura de tickets, extração de critérios BDD, comentários pós-PR e transições de status).
2. **`cg-git-commit`**: Especializada na criação de commits atômicos em inglês com escopo de arquivo e sem menção de IA.
3. **`cg-github-pr`**: Especializada na abertura de PRs com GitHub CLI (`gh`), preview de segurança obrigatório e títulos em português com ID do card.
4. **`cg-workflow`**: Meta-skill orquestradora que combina as 3 em um fluxo ponta a ponta quando o desenvolvedor quiser resolver tudo de uma vez.

```text
cg-skills/
├── README.md                 # Visão geral, catálogo e roadmap
├── CONTEXT.md                # Este documento de contexto para agentes de IA
├── install.sh                # Instalador e criador de symlinks
└── skills/
    ├── cg-git-jira/          # (Legado/Em migração) Versão monolítica inicial
    ├── cg-jira/              # [Planejada] Leitura de BDD, comentários e status Jira
    ├── cg-git-commit/        # [Planejada] Commits atômicos com escopo de arquivo
    ├── cg-github-pr/         # [Planejada] Montagem e abertura de PRs com gh
    └── cg-workflow/          # [Planejada] Orquestrador ponta a ponta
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

As skills em desenvolvimento aqui estão linkadas diretamente com o ambiente de execução do Antigravity CLI do usuário através do script `./install.sh`:

- `~/.gemini/antigravity-cli/skills/<skill-name>`  
  ↳ `~/.agents/skills/<skill-name>`  
  ↳ `/Users/ribeiroevandro/workspace/chatguru/cg-skills/skills/<skill-name>`

---

## 📋 Próximas Tarefas do Roadmap

1. [ ] Extrair `cg-git-commit` de `cg-git-jira`.
2. [ ] Extrair `cg-github-pr` de `cg-git-jira`.
3. [ ] Extrair `cg-jira` de `cg-git-jira`.
4. [ ] Implementar `cg-workflow` orquestrando as 3.
5. [ ] Rodar `./install.sh` para disponibilizar todas localmente.
