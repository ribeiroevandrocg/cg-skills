# ChatGuru Agent Skills (`cg-skills`)

Repositório central de habilidades (*skills*) e automações para agentes de inteligência artificial (Antigravity, Claude Code, Cursor, etc.) utilizados no time de desenvolvimento da **ChatGuru**.

O objetivo deste projeto é padronizar, automatizar e elevar a qualidade do fluxo de desenvolvimento (Git, Jira, Code Review, testes e padrões arquiteturais) da ChatGuru através de **skills modulares e reutilizáveis**.

---

## 🏛️ Filosofia de Arquitetura: Modularidade em Primeiro Lugar

Em vez de uma única skill monolítica que tenta fazer tudo ao mesmo tempo, o ecossistema `cg-skills` é estruturado no **Princípio da Responsabilidade Única**:

- Cada skill executa **uma única tarefa do fluxo com excelência**.
- O desenvolvedor pode usar skills avulsas para etapas isoladas (ex: só commitar, só auditar o card ou só abrir a PR).
- Uma meta-skill orquestradora (`cg-workflow`) permite executar o fluxo completo de ponta a ponta quando desejado.

---

## 📦 Catálogo de Skills

| Skill | Escopo | Responsabilidade Principal |
| :--- | :--- | :--- |
| **`cg-jira`** | Jira / Requisitos | Leitura de tickets, checagem de BDD/critérios de aceite, comentários e transição de status. |
| **`cg-git-commit`** | Git / Commits | Geração de commits atômicos em inglês com escopo de arquivo (`feat(module): ...`) e checklist pré-commit sem menções de IA. |
| **`cg-github-pr`** | GitHub / PR | Abertura de PR com `gh`, preview obrigatório com aprovação prévia e título padronizado em português com ID. |
| **`cg-workflow`** | Orquestração | Conecta `cg-jira` + `cg-git-commit` + `cg-github-pr` em um fluxo guiado ponta a ponta. |
| **`cg-code-review`** | Qualidade / Arquitetura | Auditoria técnica nos padrões ChatGuru (Flask Blueprints, `/tenant-scope`, MongoEngine `.only()`, Kafka/SQS, `.review/detect.py`). |
| **`cg-api-docs`** | API / Contratos | Extração, validação e padronização de documentação de rotas (`routes_*` e API Pública `/api/v1`). |
| **`cg-git-jira`** *(legado)* | Monolítica | Versão inicial que agregava todas as etapas (mantida para compatibilidade durante a migração). |

---

## 🚀 Instalação e Uso Local

### Para Antigravity CLI

O repositório inclui um instalador automático que cria os links simbólicos necessários:

```bash
# Executar a partir da raiz do repositório cg-skills:
./install.sh
```

Qualquer alteração feita nos arquivos dentro deste repositório terá efeito imediato nas sessões do Antigravity.

---

## 🛠️ Roadmap de Lapidação

### Fase 1: Modularização do Core Flow (Concluída)
- [x] Implementação da skill monolítica inicial `cg-git-jira` (validada no card `SN-96` e PR #1728)
- [x] Repositório dedicado e versionado (`cg-skills`)
- [x] Script de instalação automatizada (`install.sh`)
- [x] Separar `cg-git-jira` em skills modulares:
  - [x] `cg-jira`: Foco exclusivo em leitura de critérios BDD, comentários e avanço de status
  - [x] `cg-git-commit`: Commits atômicos em inglês com escopo de arquivo
  - [x] `cg-github-pr`: Montagem de PR, preview de segurança e execução via `gh`
  - [x] `cg-workflow`: Orquestrador ponta a ponta que compõe as 3 skills acima

### Fase 2: Expansão do Ciclo de Tarefas (Concluída)
- [x] Suporte a transições adicionais do Jira:
  - Mover para `Em Progresso` no início da tarefa
  - Mover para `QA / Homologação` pós-aprovação
  - Registro de impedimentos (`Blocked`)
- [x] Checklist automatizado pré-commit (verificação de linters, imports não utilizados e formato)

### Fase 3: Skills Específicas do Ecossistema ChatGuru (Concluída)
- [x] `cg-code-review`: Auditoria de padrões ChatGuru (Flask Blueprints, isolamento multi-tenant, MongoEngine `.only()`, sinais CDC Kafka/SQS, detector `.review/detect.py` do CI).
- [x] `cg-api-docs`: Validação e padronização de contratos de rotas (`routes_*` e API Pública `/api/v1`).

---

## 📄 Licença e Uso Interno

Uso restrito à equipe de engenharia da **ChatGuru**.
