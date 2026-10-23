# ChatGuru Agent Skills (`cg-skills`)

Repositório central de habilidades (*skills*) e automações para agentes de inteligência artificial (Antigravity, Claude Code, Cursor, etc.) utilizados no time de desenvolvimento da **ChatGuru**.

O objetivo deste projeto é padronizar, automatizar e elevar a qualidade do fluxo de desenvolvimento (Git, Jira, Code Review, testes e padrões arquiteturais) da ChatGuru.

---

## 📦 Catálogo de Skills

### 1. `cg-git-jira`
> **Localização:** [`skills/cg-git-jira/SKILL.md`](skills/cg-git-jira/SKILL.md)

Automatiza o ciclo de vida de uma tarefa Jira e fluxo Git:
- **Leitura e Validação:** Lê o card via API do Jira, extrai cenários BDD e critérios de aceite, confrontando com o código modificado.
- **Commits Padronizados:** Gera commits atômicos em inglês com escopo de arquivo (`feat(routes_templates): add phone filter support`).
- **Abertura de PR Segura:** Exibe pré-visualização completa dos commits, título em português com ID do card (`feat(SN-96): ...`), descrição e comando de execução, exigindo confirmação prévia explícita.
- **Atualização no Jira:** Comenta no card com o link da PR e avança o status da tarefa para `Code Review`.

---

## 🚀 Instalação e Uso Local

### Para Antigravity CLI

As skills deste repositório podem ser integradas ao Antigravity através de links simbólicos:

```bash
# 1. Garantir que as pastas de destino existam
mkdir -p ~/.agents/skills
mkdir -p ~/.gemini/antigravity-cli/skills

# 2. Criar symlink da skill desejada
ln -sf $(pwd)/skills/cg-git-jira ~/.agents/skills/cg-git-jira
ln -sf ~/.agents/skills/cg-git-jira ~/.gemini/antigravity-cli/skills/cg-git-jira
```

Qualquer alteração feita nos arquivos dentro deste repositório terá efeito imediato nas sessões do Antigravity.

---

## 🛠️ Roadmap de Lapidação

Antes de publicar e compartilhar com a equipe da ChatGuru:
- [x] Implementação inicial da skill `cg-git-jira`
- [x] Validação em produção (testado com sucesso no card `SN-96` e PR #1728)
- [x] Centralização em repositório dedicado (`cg-skills`)
- [ ] Script de instalação automática (`install.sh` / `setup.sh`)
- [ ] Suporte a outros status de transição do Jira (ex: QA, Blocked, Done)
- [ ] Criação de novas skills institucionais:
  - `cg-code-review`: checklist de padrões ChatGuru (MongoDB/MongoEngine, Docker, async, etc.)
  - `cg-api-docs`: padronização de OpenAPI/Swagger e contratos de API

---

## 📄 Licença e Uso Interno

Uso restrito à equipe de engenharia da **ChatGuru**.
