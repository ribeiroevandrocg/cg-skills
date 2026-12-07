# Exemplo: Resumo Mensal Executivo (`cg-report`)

Este documento exemplifica a saída estruturada gerada pelo `cg-report` em `resumo-mensal.md` (ex: *"/cg-report gere meu resumo mensal de novembro e a apresentação para os líderes"*). Junto com este arquivo, a skill também gera `report-data.json`, `apresentacao.html` e `apresentacao.pdf`.

---

# Resumo Mensal — Novembro 2026

> **Escopo:** Individual — Desenvolvedor
> **Período:** `2026-11-01` a `2026-11-30`
> **Apresentação:** [apresentacao.html](./apresentacao.html) | [apresentacao.pdf](./apresentacao.pdf)

---

## 💬 TL;DR para Liderança (Pronto para Slack / E-mail)

> Segue o resumo das entregas de **Novembro/2026** (apresentação em anexo):
> - **Gestão de Templates WhatsApp (`SN-22`):** Concluímos filtro por número, colunas de saúde e paginação server-side, reduzindo drasticamente o tempo de diagnóstico operacional.
> - **Performance & Multi-Tenant (`TECH-40`):** Otimizamos consultas críticas com projeção `.only()` e revisão de índices MongoEngine nas rotas de maior volume.
> - **Qualidade & Time:** 12 entregas concluídas, 16 PRs mergeadas, 5 bugs resolvidos e 14 Code Reviews realizados para o time.
> - **Foco em Dezembro:** Finalizar homologação de QA do épico `SN-22` e avançar nos cards de observabilidade da API v1.

---

## 📊 Indicadores do Período

| Indicador | Quantidade | Observação |
| :--- | :---: | :--- |
| **Entregas Concluídas** | `12` | Cards finalizados / em QA |
| **Em Andamento / Review** | `2` | Cards ativos para o próximo ciclo |
| **PRs Mergeadas** | `16` | Repositório `org-chatguru/cg-platform` |
| **Code Reviews Realizados** | `14` | PRs revisadas de colegas |
| **Bugs / Estabilidade** | `5` | Defeitos e regressões corrigidos |

---

## 🚀 Principais Entregas por Iniciativa / Épico

### 1. Gestão de Templates WhatsApp (`SN-22`) — `Concluído`
- **Impacto para o Negócio / Operação:** Operadores conseguem filtrar templates por telefone e identificar rapidamente itens bloqueados ou com saúde degradada.
- **Entregas:**
  - **[SN-96](https://cguru.atlassian.net/browse/SN-96):** Filtro por número, colunas de saúde e paginação server-side ([PR #1728](https://github.com/org-chatguru/cg-platform/pull/1728))
  - **[SN-101](https://cguru.atlassian.net/browse/SN-101):** Correção de reset de página ao alternar filtros combinados ([PR #1744](https://github.com/org-chatguru/cg-platform/pull/1744))

### 2. Performance & Isolamento Multi-Tenant (`TECH-40`) — `Em Progresso`
- **Impacto para o Negócio / Operação:** Menor consumo de memória nas listagens de alto volume e blindagem adicional de escopo por conta.
- **Entregas:**
  - **[TECH-412](https://cguru.atlassian.net/browse/TECH-412):** Aplicação de projeção `.only()` nas listagens de templates e chats ([PR #1752](https://github.com/org-chatguru/cg-platform/pull/1752))

---

## ✨ Destaques de Impacto (Problema → Solução → Resultado)

### Diagnóstico Rápido de Saúde de Templates
- **Problema:** Equipes de operação precisavam abrir templates individualmente para detectar bloqueios da Meta/Gupshup.
- **Solução:** Listagem renovada com filtro por número ativo, colunas de status de saúde e paginação otimizada no backend.
- **Resultado:** Diagnóstico imediato em tela única e redução de chamados recorrentes de suporte.

---

## 🛡️ Qualidade, Sustentação & Colaboração

- **Composição das Entregas:** `6` Features/Evoluções · `4` Bugfixes · `2` Melhorias Técnicas/Infra
- **Revisões de Código:** `14` PRs revisadas de outros desenvolvedores
- **Destaques de Colaboração & Qualidade:**
  - Revisões focadas em isolamento multi-tenant (`/tenant-scope`), prevenção de PII em logs e performance de queries.
  - Atualização de contratos da API v1 para reduzir dúvidas de integração externa.

---

## ⚠️ Desafios, Riscos & Aprendizados

- **Dependência de homologação em endpoint externo:** Mitigada com feature flag e roteiro estruturado de QA para evitar bloqueio de outras entregas da sprint.

---

## 🎯 Foco e Prioridades para Dezembro 2026

- [ ] **[Alta]** Concluir rodada final de homologação do épico `SN-22`
- [ ] **[Média]** Ampliar cobertura de testes de integração nas actions da API v1
- [ ] **Pontos de Alinhamento com a Liderança:** Validar priorização dos cards de observabilidade para o próximo trimestre.

---

## ⏱️ Visão Interna — Distribuição de Tempo (Toggl / Jira Worklog)

> *Seção destinada apenas a referência pessoal / 1:1 (oculta na apresentação para líderes por padrão).*

| Frente / Categoria | Tempo Registrado | % do Total |
| :--- | :---: | :---: |
| Gestão de Templates (`SN-22`) | `64h 30m` | `56%` |
| Performance & Sustentação (`TECH-40`) | `32h 00m` | `28%` |
| Code Reviews, Reuniões & Suporte | `18h 30m` | `16%` |
| **Total Apurado** | **`115h 00m`** | **100%** |
