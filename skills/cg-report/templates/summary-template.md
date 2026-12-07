---
type: monthly-report
period: "<AAAA-MM>"
date_range: "<YYYY-MM-DD> a <YYYY-MM-DD>"
scope: "<individual | squad | projeto | epico>"
author: "<Nome do Desenvolvedor ou Time>"
sources: ["jira", "github", "toggl", "obsidian"]
generated_at: "<AAAA-MM-DD HH:MM>"
tags:
  - chatguru
  - report
  - monthly
---

# Resumo Mensal — <Mês/Ano>

> **Escopo:** <Individual — Nome | Squad / Projeto / Épico>
> **Período:** `<YYYY-MM-DD>` a `<YYYY-MM-DD>`
> **Apresentação:** [apresentacao.html](./apresentacao.html) | [apresentacao.pdf](./apresentacao.pdf)

---

## 💬 TL;DR para Liderança (Pronto para Slack / E-mail)

> Segue o resumo das entregas de **<Mês/Ano>** (apresentação em anexo):
> - **<Iniciativa/Destaque 1>:** <Impacto principal em 1 linha>.
> - **<Iniciativa/Destaque 2>:** <Impacto principal em 1 linha>.
> - **Qualidade & Time:** <N> entregas concluídas, <N> PRs mergeadas, <N> bugs resolvidos e <N> Code Reviews realizados para o time.
> - **Foco em <Próximo Mês>:** <Principal prioridade>.

---

## 📊 Indicadores do Período

| Indicador | Quantidade | Observação |
| :--- | :---: | :--- |
| **Entregas Concluídas** | `<N>` | Cards finalizados / em QA |
| **Em Andamento / Review** | `<N>` | Cards ativos para o próximo ciclo |
| **PRs Mergeadas** | `<N>` | Repositório(s) `<repo>` |
| **Code Reviews Realizados** | `<N>` | PRs revisadas de colegas |
| **Bugs / Estabilidade** | `<N>` | Defeitos e incidentes corrigidos |

---

## 🚀 Principais Entregas por Iniciativa / Épico

### 1. <Nome da Iniciativa / Épico> (`<EPIC-KEY>`) — `<Status>`
- **Impacto para o Negócio / Operação:** <Descrição executiva do valor entregue>
- **Entregas:**
  - **[<CARD-ID>](https://cguru.atlassian.net/browse/<CARD-ID>):** <Descrição orientada a resultado> ([PR #<NUM>](<URL>))
  - **[<CARD-ID>](https://cguru.atlassian.net/browse/<CARD-ID>):** <Descrição orientada a resultado> ([PR #<NUM>](<URL>))

### 2. <Nome da Iniciativa 2> — `<Status>`
- **Impacto para o Negócio / Operação:** <Descrição executiva>
- **Entregas:**
  - **[<CARD-ID>](https://cguru.atlassian.net/browse/<CARD-ID>):** <Descrição> ([PR #<NUM>](<URL>))

---

## ✨ Destaques de Impacto (Problema → Solução → Resultado)

### <Título do Destaque 1>
- **Problema:** <Dor técnica ou de produto antes da entrega>
- **Solução:** <Resumo objetivo da implementação>
- **Resultado:** <Benefício entregue para clientes, operação ou engenharia>

---

## 🛡️ Qualidade, Sustentação & Colaboração

- **Composição das Entregas:** `<N>` Features/Evoluções · `<N>` Bugfixes · `<N>` Melhorias Técnicas/Infra
- **Revisões de Código:** `<N>` PRs revisadas de outros desenvolvedores
- **Destaques de Colaboração & Qualidade:**
  - <Ex: Revisões críticas garantindo isolamento multi-tenant e performance de queries>
  - <Ex: Correções preventivas de estabilidade e atualização de documentação de API>

---

## ⚠️ Desafios, Riscos & Aprendizados

- **<Desafio / Impedimento 1>:** <Como foi mitigado ou o que precisa de atenção da liderança>
- **<Aprendizado / Ponto de Melhoria>:** <Ação ou recomendação para os próximos ciclos>

---

## 🎯 Foco e Prioridades para <Próximo Mês>

- [ ] **[Alta]** <Entrega / Card em andamento ou prioridade #1>
- [ ] **[Média]** <Prioridade #2>
- [ ] **Pontos de Alinhamento com a Liderança:** <Decisões, dependências ou apoios necessários, se houver>

---

## ⏱️ Visão Interna — Distribuição de Tempo (Toggl / Jira Worklog)

> *Seção destinada apenas a referência pessoal / 1:1 (oculta na apresentação para líderes por padrão).*

| Frente / Categoria | Tempo Registrado | % do Total |
| :--- | :---: | :---: |
| <Épico / Iniciativa 1> | `<XXh YYm>` | `<XX%>` |
| <Sustentação & Bugfixes> | `<XXh YYm>` | `<XX%>` |
| <Reuniões, Reviews & Suporte> | `<XXh YYm>` | `<XX%>` |
| **Total Apurado** | **`<XXh YYm>`** | **100%** |
