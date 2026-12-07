---
name: cg-report
description: >-
  Geração de resumo mensal executivo em Markdown (`resumo-mensal.md`) e apresentação visual
  16:9 para liderança (`apresentacao.html` + `apresentacao.pdf`), consolidando entregas do
  Jira MCP, Pull Requests e Code Reviews do GitHub CLI (`gh`), horas do Toggl MCP (opcional) e
  notas do Obsidian (`cg-note`, opt-in). Suporta escopo individual (padrão) ou por
  Squad/Projeto/Épico. Use quando o usuário pedir resumo mensal, relatório do mês,
  retrospectiva mensal ou apresentação de resultados para líderes.
---

# ChatGuru Monthly Report & Executive Deck (`cg-report`)

Skill responsável por coletar, cruzar, deduplicar e traduzir o trabalho técnico de um período (mês fechado ou intervalo customizado) em dois artefatos prontos para comunicação com a liderança e acompanhamento em 1:1:

1. **`resumo-mensal.md`** — Resumo completo em Markdown com bloco TL;DR pronto para Slack/e-mail, indicadores, entregas agrupadas por iniciativa/épico, qualidade/colaboração, desafios, próximos passos e seção interna de tempo (Toggl / Jira Worklog).
2. **`apresentacao.html` + `apresentacao.pdf`** — Apresentação executiva widescreen (16:9) autossuficiente e interativa, renderizada deterministicamente via `scripts/build_deck.py` a partir de `report-data.json`, orientada a **valor de negócio e resultados (*outcomes > outputs*)**.

---

## ⚡ Estratégia de Execução: Model Tiering, Privacidade & Zero IA

1. **Alocação de Modelos (*Model Tiering*):**
   - **Fase 1 (Coleta de Dados):** Tarefa estruturada e mecânica — execute ou delegue com `Model: 'flash'`, consultando Jira MCP, `gh`, Toggl MCP e Obsidian em paralelo quando possível.
   - **Fase 2 (Deduplicação & Síntese Executiva):** Exige julgamento semântico para traduzir entregas técnicas em impacto de negócio — execute no modelo principal (`Model: 'pro'`).
   - **Fase 3 (Gravação & Renderização):** Tarefa determinística — grave `resumo-mensal.md` e `report-data.json` e execute `scripts/build_deck.py` (`Model: 'flash'`).
2. **Privacidade & Proteção de Dados:**
   - **Obsidian estritamente isolado:** No modo individual, leia **apenas** `daily/AAAA-MM-*.md` (somente seções `## 🏢 ChatGuru` e `## 🧠 Reflexão / Retomada`) e `chatguru/cards/*.md` do período. **NUNCA** leia nem inclua conteúdo de `pessoal/` ou da seção `## 💡 Pessoal & Estudos`.
   - **Modo Squad/Projeto/Épico:** Ignore o Obsidian local completamente para não misturar anotações pessoais com relatórios do time.
   - **Horas do Toggl ocultas nos slides por padrão:** Exiba horas apenas na seção interna do `resumo-mensal.md`. Só habilite `"include_hours": true` no deck quando o usuário pedir explicitamente (ex: *"inclua as horas nos slides"*).
   - **Sem PII de clientes:** Nunca exponha números de telefone, e-mails, CPFs, tokens ou nomes de clientes reais mencionados em cards de bug/suporte.
3. **Sem Menção de IA:** Nunca inclua rodapés como *"Gerado por IA"* ou qualquer referência a LLMs no resumo, JSON ou apresentação.

---

## 0. Resolução de Parâmetros e Destino

Antes de iniciar a coleta, determine e declare claramente os parâmetros da execução:

1. **Período (`START_DATE`..`END_DATE` e `PERIOD_KEY = AAAA-MM`):**
   - Se o usuário especificar mês/ano (ex: *"novembro de 2026"*, *"2026-11"*) ou intervalo customizado, utilize exatamente o intervalo informado.
   - Se o usuário não especificar, verifique a data atual (`date +%Y-%m-%d`):
     - Entre os dias **1 e 10** do mês: assuma o **mês anterior fechado** (ex: em `2026-12-07` → `2026-11-01` a `2026-11-30`).
     - A partir do dia **11**: assuma o **mês corrente até hoje** (ex: `2026-12-01` a `2026-12-18`).
   - Informe o período adotado no início da execução para evitar ambiguidade.
2. **Escopo (`scope`):**
   - **`individual` *(padrão)*:** Entregas e colaborações do usuário autenticado.
   - **`squad` / `projeto` / `epico`:** Ativado quando o usuário indicar projeto Jira (ex: `projeto SN`), épico (ex: `épico SN-22`) ou squad/time.
3. **Flags opcionais:**
   - `include_hours`: `false` por padrão nos slides (`true` apenas se solicitado explicitamente).
   - `theme`: `"light"` por padrão (ideal para projeção e PDF corporativo; suporta `"dark"` se o usuário pedir).
   - `export_pdf`: `true` por padrão (degrada graciosamente caso nenhum Chrome/Brave/Chromium headless esteja instalado).
4. **Diretório de Saída (`OUT_DIR`):**
   - Se o usuário informou um caminho explícito, utilize-o.
   - Caso contrário, verifique se `${OBSIDIAN_VAULT:-$HOME/Documents/notes}/chatguru` existe:
     - **Se existir:** `${OBSIDIAN_VAULT:-$HOME/Documents/notes}/chatguru/reports/<AAAA-MM>/` (para escopo squad/épico, adicione sufixo: `<AAAA-MM>-<slug>/`).
     - **Fallback (sem Obsidian):** `./reports/<AAAA-MM>/` no diretório de trabalho atual.

---

## 1. Fase 1: Coleta Multi-Fonte (Com Degradação Graciosa)

Execute a coleta nas 4 fontes abaixo. Se uma fonte opcional (Toggl ou Obsidian) estiver indisponível, prossiga normalmente registrando uma nota breve no resumo interno sobre quais fontes foram consolidadas.

### 1.1. Jira MCP (Fonte Primária de Entregas e Épicos)
1. Chame `jira_get_myself` para identificar o usuário (`displayName`, `accountId`).
2. Chame `jira_search` com `maxResults: 100` e os campos padrão (`summary, status, assignee, issuetype, priority, created, resolutiondate, updated, resolution, timetracking, parent, labels, components`):
   - **Importante (Meses Fechados):** Use `created <= "END_DATE" AND updated >= "START_DATE"` (em vez de `updated <= "END_DATE"`), pois o campo `updated` guarda apenas a última modificação e descartaria cards trabalhados no mês que receberam novas atualizações no mês seguinte. Na Fase 2, filtre e confirme pelo cruzamento com PRs, worklogs e notas quais cards tiveram atuação efetiva no período.
   - **Modo Individual:**
     ```jql
     (assignee = currentUser() OR worklogAuthor = currentUser()) AND created <= "END_DATE" AND updated >= "START_DATE" ORDER BY updated DESC
     ```
   - **Modo Projeto/Squad:**
     ```jql
     project = "<PROJECT_KEY>" AND created <= "END_DATE" AND updated >= "START_DATE" ORDER BY updated DESC
     ```
   - **Modo Épico:**
     ```jql
     (parent = "<EPIC_KEY>" OR "Epic Link" = "<EPIC_KEY>") AND created <= "END_DATE" AND updated >= "START_DATE" ORDER BY updated DESC
     ```
3. Se houver épicos pais (`parent.key`), agrupe os cards pelo épico correspondente. Cards sem épico podem ser agrupados por `components`, `labels` ou na iniciativa **"Sustentação & Melhorias Contínuas"**.

### 1.2. GitHub CLI (`gh`) (PRs Autorais & Code Reviews)
1. **PRs autorais criadas ou mergeadas no período** (deduplique por URL/número; atenção: `--merged` é booleano no `gh`, use `--merged-at` para intervalo de datas):
   - No modo individual (sem restringir `--owner` quando quiser incluir repositórios satélite como `org-chatguru-beta` ou ferramentas internas; filtre na síntese se necessário):
     ```bash
     gh search prs --author=@me --created=START_DATE..END_DATE \
       --json number,title,state,url,repository,createdAt,closedAt --limit 100
     gh search prs --author=@me --merged-at=START_DATE..END_DATE \
       --json number,title,state,url,repository,createdAt,closedAt --limit 100
     ```
   - No modo Squad/Projeto/Épico: filtre por organização/repositório (ex: `--repo=org-chatguru/cg-platform`) e cruze os `<CARD-ID>` dos títulos/branches com os tickets do Jira do escopo.
2. **Code Reviews realizados (impacto colaborativo no time):**
   - Busque com `--updated=>=START_DATE` (para não perder PRs revisadas no mês que foram mergeadas/atualizadas depois) e confirme a data real de submissão (`submitted_at`) via `gh api`:
     ```bash
     gh search prs --reviewed-by=@me --owner=org-chatguru --updated=">=START_DATE" \
       --json number,title,author,url,repository --limit 100
     # Para cada PR de outro autor, confirme submitted_at no período:
     gh api "repos/<OWNER>/<REPO>/pulls/<NUM>/reviews" \
       --jq '[.[] | select(.user.login == "<ME>") | {state: .state, at: .submitted_at}]'
     ```
   - Filtre fora PRs em que o próprio usuário seja o `author` e contabilize apenas revisões cuja `submitted_at` esteja dentro de `START_DATE..END_DATE`.
3. **Fallback:** Se `gh search prs` falhar por permissão ou filtro de organização, use `gh pr list --author @me --state all --limit 100 --json number,title,state,url,createdAt,mergedAt` no repositório atual.

### 1.3. Toggl MCP *(Opcional / Graceful Fallback)*
1. Chame a ferramenta `time-entries` do servidor MCP `toggl` com `action: "list"` **sem travar `project_id`**, para capturar também entradas eventualmente registradas sem projeto associado (agrupando por projeto no pós-processamento):
   ```json
   {
     "action": "list",
     "data": {
       "date_from": "START_DATE",
       "date_to": "END_DATE"
     }
   }
   ```
   *(Se `truncated: true` for retornado em um mês muito cheio, divida a consulta em duas quinzenas: `01..15` e `16..fim`.)*
2. Extraia o `<CARD-ID>` via regex `[A-Z]+-[0-9]+` da descrição de cada entrada e some as durações por card/épico e por categoria sem card (*Reuniões & Alinhamentos*, *Code Review & Suporte*, *Outros*).
3. Se o Toggl retornar `401` ou não estiver configurado, não trave o fluxo — utilize `timetracking` do Jira como fallback parcial ou omita a seção de horas.

### 1.4. Obsidian Vault (`cg-note`) *(Opt-in — Somente Modo Individual)*
1. Verifique se `${OBSIDIAN_VAULT:-$HOME/Documents/notes}` existe. Se não existir, siga adiante silenciosamente.
2. Leia apenas:
   - Notas diárias do período: `daily/<AAAA-MM>-*.md` — **exclusivamente** as seções `## 🏢 ChatGuru` e `## 🧠 Reflexão / Retomada`.
   - Notas de cards atualizadas no período: `chatguru/cards/*.md` cujo campo `Última Modificação` ou data de arquivo esteja no mês alvo.
3. Extraia contexto qualitativo que normalmente não aparece em títulos de PR/Jira: decisões de arquitetura, gargalos resolvidos, bloqueios superados, pendências relevantes e aprendizados técnicos.

---

## 2. Fase 2: Deduplicação, Curadoria Executiva e Prévia Obrigatória

1. **Chave de Unificação (`<CARD-ID>`):**
   - Combine ticket do Jira + PR(s) do GitHub + nota do Obsidian + horas do Toggl sob o mesmo `<CARD-ID>` para **nunca contar em duplicidade** (ex: 1 card com 3 PRs = 1 entrega concluída e 3 PRs mergeadas).
   - PRs sem card associado (ex: hotfixes rápidos, ajustes de CI/docs) são contabilizadas em *Melhorias Técnicas / Sustentação*.
2. **Classificação das Entregas (`breakdown`):**
   - `feature`: Novas funcionalidades, evoluções de produto, integrações, novas telas/APIs.
   - `bug`: Correções de defeitos, incidentes de produção, regressões.
   - `tech`: Refatorações, performance, segurança/multi-tenant, testes, documentação, infra/CI.
3. **Tradução Técnica → Linguagem de Liderança (*Outcomes > Outputs*):**
   - Agrupe as entregas em **3 a 6 Iniciativas / Épicos** claros.
   - Reescreva jargão técnico (*"refactored routes_templates.py with .only() projection"*) em valor de negócio (*"Otimização da listagem de templates com filtro por número e menor carga no banco de dados"*).
   - Selecione **2 a 3 Destaques de Impacto (`highlights`)** no formato **Problema → Solução → Resultado** para dar profundidade estratégica à apresentação.
   - Dê visibilidade ao "trabalho invisível": quantidade de Code Reviews feitos para colegas, desbloqueios técnicos e prevenção de riscos.
4. **Checkpoint de Prévia Obrigatória (Human-in-the-Loop):**
   - Antes de gravar os arquivos finais e gerar o PDF, apresente ao usuário uma prévia concisa no chat contendo:
     - Período, escopo e fontes efetivamente consolidadas;
     - KPIs apurados (Entregas concluídas, Em andamento/QA, PRs mergeadas, Code Reviews, Bugs);
     - Lista das Iniciativas/Épicos e os 2–3 Destaques selecionados;
     - Desafios e Próximos Passos identificados;
     - Confirmação do caminho de destino (`OUT_DIR`) e se `include_hours` ficará desativado nos slides.
   - Pergunte se o usuário deseja **aprovar e gerar os arquivos** ou **ajustar algum item** (ex: incluir iniciativas fora do Jira como reuniões de arquitetura, mentoria ou incidentes, ou remover algo sensível).

---

## 3. Fase 3: Geração dos Artefatos Finais

Após a confirmação do usuário (ou diretamente se o usuário explicitamente pediu geração sem prévia):

1. Crie o diretório de saída (`mkdir -p "<OUT_DIR>"`).
2. **Grave `resumo-mensal.md`:**
   - Siga fielmente a estrutura de [`templates/summary-template.md`](./templates/summary-template.md).
   - Inclua o bloco **TL;DR para Slack / E-mail** no topo (pronto para copiar e enviar junto com o PDF aos líderes).
   - Inclua a seção interna de **Distribuição de Tempo (Toggl / Jira Worklog)** quando houver dados coletados.
3. **Grave `report-data.json`:**
   - Siga estritamente o contrato de [`templates/deck-schema.json`](./templates/deck-schema.json).
   - Respeite limites de densidade visual para slides limpos:
     - `kpis`: exatamente 4 cards (máximo 4).
     - `executive_summary`: 3 a 4 bullets objetivos (1–2 linhas cada).
     - `initiatives`: 1 a 8 iniciativas (o gerador pagina automaticamente em grupos de 4 por slide; até 4 entregas listadas por iniciativa).
     - `highlights`: 2 a 3 destaques no formato Problema → Solução → Resultado.
     - `challenges` e `next_steps`: até 5 itens concisos cada.
4. **Execute o gerador determinístico `scripts/build_deck.py`:**
   - Localize o diretório da própria skill (mesma pasta deste `SKILL.md`) e execute:
     ```bash
     python3 "<SKILL_DIR>/scripts/build_deck.py" \
       "<OUT_DIR>/report-data.json" \
       --out-html "<OUT_DIR>/apresentacao.html" \
       --out-pdf "<OUT_DIR>/apresentacao.pdf"
     ```
   - O script usa **apenas a biblioteca padrão do Python 3** (zero dependências externas) e detecta automaticamente Google Chrome / Brave / Chromium headless para produzir o PDF 16:9. Caso nenhum navegador headless esteja disponível, gera o `apresentacao.html` com botão embutido **Exportar PDF** (`Cmd+P` / `Ctrl+P`).
5. **Entrega ao Usuário:**
   - Liste todos os arquivos gerados com links clicáveis (`resumo-mensal.md`, `report-data.json`, `apresentacao.html` e `apresentacao.pdf` se exportado).
   - Exiba o bloco **TL;DR pronto para enviar no Slack/e-mail** aos líderes.
   - Lembre o usuário que, se quiser editar qualquer texto depois, basta ajustar o `report-data.json` e re-executar `build_deck.py` (sem precisar refazer a coleta).
