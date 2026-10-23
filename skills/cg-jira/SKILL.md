---
name: cg-jira
description: >-
  Gerenciamento e auditoria de cards no Jira da ChatGuru: leitura de tickets, extração de
  critérios de aceite e cenários BDD, matriz de conformidade contra o git diff, detecção de
  épico pai, comentários pós-PR e transição de status (Em Progresso, Code Review, QA, Blocked).
  Use quando o usuário mencionar um card do Jira (ex: SN-96, TECH-123), pedir para validar
  requisitos/BDD, comentar em card ou mover status no Jira.
---

# ChatGuru Jira (`cg-jira`)

Skill dedicada à interação padronizada com o Jira no fluxo de engenharia da ChatGuru: leitura de requisitos, auditoria de código contra critérios de aceite/BDD, documentação pós-PR e movimentação de status.

## ⚡ Model Tiering & Eficiência de Contexto (CodeGraph)

- **Auditoria de Requisitos e BDD (`Model: 'pro'`):** A validação semântica entre os critérios do card e o código-fonte exige alto raciocínio crítico. Deve ser executada no modelo `pro`.
- **Ações Mecânicas Pós-PR (`Model: 'flash'`):** Operações diretas como postar comentário pós-PR (`jira_add_comment`) e transicionar status (`jira_transition`) podem ser delegadas ou executadas com modelo rápido (`flash`).
- **Busca Cirúrgica com CodeGraph MCP:**
  - Durante a auditoria de conformidade, baseie-se primeiro em `git status` e `git diff`.
  - Se precisar investigar símbolos, funções chamadas, models ou rotas além das linhas visíveis no diff (em repositórios com `.codegraph/`), **use obrigatoriamente a ferramenta MCP `codegraph_explore`** (ou `codegraph explore "<símbolo ou pergunta>"` via terminal) **antes** de ler arquivos inteiros ou rodar `grep`/`find`. Isso evita carregar arquivos monolíticos inteiros e reduz drasticamente o consumo de tokens.

---

## 1. Identificação do Card e Épico Pai

1. **Inferência do Card ID:**
   - Se o usuário informar o ID (ex: `SN-96`, `TECH-1234`), utilize-o diretamente.
   - Caso não informe, extraia automaticamente da branch atual executando `git branch --show-current` (padrão `[A-Z]+-[0-9]+`).
2. **Leitura do Ticket:**
   - Chame `jira_get_ticket` com o `issueKey` identificado.
   - Extraia e estruture:
     - **Resumo / Título** e **Status Atual**
     - **Épico / Card Pai (`parent`):** Caso exista (ex: `SN-22`), verifique se há uma branch remota correspondente (`git ls-remote --heads origin <EPIC_KEY>`) para orientar a branch base da PR.
     - **Objetivo e Regras de Negócio**
     - **Cenários BDD (`Dado / Quando / Então`)**
     - **Critérios de Aceite**

---

## 2. Matriz de Conformidade (Código vs. Card)

Quando acionada para validar o desenvolvimento antes do commit ou PR:
1. Inspecione as alterações atuais com `git status` e `git diff` (incluindo staged e unstaged).
2. Confronte cada **Critério de Aceite** e **Cenário BDD** do card com o código implementado.
3. Apresente ao usuário uma tabela ou lista clara:
   - `[x]` Critério atendido (citando o arquivo/função correspondente).
   - `[ ]` Critério pendente ou parcialmente atendido (alertando o que falta antes de seguir).

---

## 3. Comentário Pós-PR no Jira

Após a abertura ou atualização de uma Pull Request:
1. Adicione um comentário estruturado no card via `jira_add_comment` contendo:
   - Link direto da Pull Request criada no GitHub.
   - Resumo objetivo em bullet points das entregas técnicas realizadas.
2. **Transparência obrigatória:** Reproduza na resposta ao usuário o texto exato do comentário postado utilizando bloco de citação (`>`).
3. **Sem menção de IA:** Nunca inclua referências a agentes de IA ou LLMs no comentário.

---

## 4. Transição de Status do Card

Sempre consulte as transições disponíveis primeiro via `jira_get_transitions` para obter o `transitionId` exato antes de chamar `jira_transition`:

- **Iniciar Tarefa (`Em Progresso` / `In Progress`):** Quando o desenvolvedor começar a atuar no card.
- **Enviar para Revisão (`Code Review` — ex: ID `71`):** Imediatamente após abrir a PR e registrar o comentário com o link.
- **Homologação (`QA` / `Homologação`):** Quando a PR for aprovada/mergeada conforme o fluxo do time.
- **Impedimento (`Blocked`):** Caso o usuário relate bloqueio técnico ou de negócio (registre também o motivo via `jira_add_comment`).
