---
name: cg-code-review
description: >-
  Auditoria técnica e funcional de Pull Requests e código nos padrões da ChatGuru (cg-platform):
  cruza os requisitos/BDD do card no Jira com o diff da PR (`gh pr view` / `gh pr diff` e branch
  local) para validar se a PR entrega o que o card pede, além de auditar isolamento multi-tenant
  (/tenant-scope), decorators de auth (/auth-decorators), PII em logs (/pii-log), MongoEngine
  (`.only()`, índices, N+1), Kafka/SQS e detector `.review/detect.py`. Use quando o usuário
  pedir code review, revisar uma PR com card (ex: "Analise o card SA-47 e a PR #1726, veja se
  ela entrega o que o card pede") ou auditar alterações locais.
---

# ChatGuru Code Review (`cg-code-review`)

Skill de revisão **funcional (Card Jira vs. PR)** e **técnica (Arquitetura `cg_platform`)** para validar tanto PRs de outros desenvolvedores do time quanto alterações locais antes de abrir uma PR.

## ⚡ Model Tiering & Eficiência de Contexto (Subagente `cg-reviewer` + CodeGraph)

- **Modelo Obrigatório (`Model: 'pro'`):** Cruzar regras de negócio/BDD do Jira com o código e detectar falhas de isolamento multi-tenant, race conditions ou gargalos MongoEngine exige raciocínio analítico profundo. Execute sempre no modelo `pro`.
- **Subagente Especialista `cg-reviewer` (Isolamento de Contexto):**
  - Para evitar queimar 50k–100k tokens na conversa principal lendo diffs volumosos e outputs do CodeGraph, delegue a auditoria para o subagente nativo `cg-reviewer` (`agents/cg-reviewer.md`) via `invoke_subagent`:
    ```json
    {
      "TypeName": "cg-reviewer",
      "Role": "ChatGuru Code Reviewer",
      "Model": "pro",
      "Prompt": "Execute a revisão funcional e técnica do card <CARD-ID> e PR #<NUM> seguindo as regras de cg-reviewer.md. Retorne apenas o Veredito Executivo, Matriz de Conformidade e Achados por Severidade."
    }
    ```
  - O subagente consome os tokens de inspeção no seu sandbox e devolve para o chat principal apenas a síntese final com os achados (~1k tokens).
- **Inspeção Cirúrgica (Jira + GitHub CLI + Branch Local + CodeGraph):**
  1. **Leitura do Card Jira:** Chame `jira_get_ticket` com o ID do card (ex: `SA-47`, informado no prompt ou obtido via `git branch --show-current`) para extrair **Objetivo**, **Regras de Negócio**, **Cenários BDD**, **Critérios de Aceite** e eventuais itens explicitamente **Fora de Escopo**.
  2. **Escopo da PR (`gh` ou Git Local):**
     - Se o número da PR foi informado (ex: `PR #1726`), execute:
       ```bash
       gh pr view <PR_NUM> --json title,body,baseRefName,headRefName,files,commits
       gh pr diff <PR_NUM>
       ```
     - Caso seja uma revisão sem PR aberta ainda, use `git diff --stat` e `git diff` contra a branch base.
  3. **Detector de Risco do CI (quando na branch local do `cg_platform`):**
     - Se `.review/detect.py` existir no repositório, colete os fatos determinísticos comparando com a branch base da PR:
       ```bash
       python3 .review/detect.py --base origin/<baseRefName> --pretty
       ```
  4. **CodeGraph MCP (`codegraph_explore`):**
     - Quando precisar verificar a definição de um `Document` MongoEngine (`meta['indexes']`, campos, sinais) ou rastrear quem chama uma função alterada na branch local, **utilize obrigatoriamente a ferramenta MCP `codegraph_explore`** (ou `codegraph explore "<símbolo>"`) se `.codegraph/` existir no repositório.
     - **Nunca** leia arquivos monolíticos inteiros (ex: `data/message.py` ou `app.py`) sem necessidade.

---

## 🎯 Eixo 1: Conformidade Funcional & Fronteiras de Escopo (Card Jira vs. PR)

Sempre que houver um card Jira associado (informado pelo usuário ou inferido da branch), avalie item por item se a PR cumpre o que foi especificado:

1. Confronte cada **Regra de Negócio**, **Cenário BDD (`Dado / Quando / Então`)** e **Critério de Aceite** do card com as alterações reais da PR.
2. **Respeito às Fronteiras e Fora de Escopo (*Out of Scope*):**
   - Verifique se a PR se conteve dentro do objetivo do card e evitou *scope creep*.
   - Caso encontre imperfeições em código legado vizinho que não foram alteradas pela PR e estão fora do escopo, **nunca classifique como BLOQUEIO**; aponte apenas como `🟢 SUGESTÃO` de débito técnico futuro.
3. Monte a **Matriz de Entrega (Card vs. PR)**:
   - `✅ Atendido`: O critério foi implementado corretamente (cite `arquivo:linha` onde está a lógica).
   - `⚠️ Parcial / Com Ressalva`: O fluxo principal foi feito, mas faltou uma regra secundária, tratamento de borda ou critério do BDD.
   - `❌ Não Entregue`: Requisito explícito do card que não foi contemplado na PR.

---

## 🔍 Eixo 2: Checklist Técnico por Camada (`cg_platform`)

Audite o código alterado na PR contra as regras de engenharia da ChatGuru:

### 1. Segurança e Multi-Tenant — 🔴 BLOQUEIO se Violado
- **Isolamento por Conta (`/tenant-scope`):**
  - Não existe filtro automático de tenant. Toda query que recebe um ID vindo do cliente (`request.form`, `request.args`, `request.get_json()`, path param) **DEVE** amarrar o documento à conta da sessão: `Model.objects(id=obj_id, account=ObjectId(session['account_id']))`.
  - Models sem campo `account` direto (`Chat`, `Message`) devem ser filtrados por `phone__in=<phones da conta>` ou `account_id`, ou validar ownership explícito antes do uso (`if obj.account.id != ObjectId(session['account_id']): raise Forbidden()`).
  - Operações em massa (`.update()`, `.delete()`) precisam conter o filtro da conta na mesma query.
  - Eventos publicados em fila/tópico (`dispatch_event`, `publish_message`) devem carregar `account_id=`.
- **Autenticação e Ordem de Decorators (`/auth-decorators`):**
  - Ordem obrigatória em Blueprints: `@bp.route(...)` → `@is_logged_in` → decorator de papel (`@is_admin_or_above`, `@check_permission('x')`, `@is_super_admin`, `@is_super_level_gte(n)`). Sem `@is_logged_in` antes, os decorators de papel quebram com `KeyError` em `session`.
  - Ações cross-account ou destrutivas de super admin devem usar `@is_super_level_gte(n)` e registrar `Log.log(...)`.
  - Endpoints do onboarding (`one-click-to-go`) precisam de `@require_cors`.
- **Segredos, CSRF e Injeção (`/secrets`, `/csrf`, `/injection`):**
  - Nenhum segredo em código/teste/log; comparação de segredo sempre com `hmac.compare_digest(a, b)`.
  - Como não há CSRF token global no monolito, endpoints que mudam estado via sessão devem aceitar apenas `POST` (nunca `GET` com efeito colateral).
  - Proibido `__raw__`/`$where`/`$regex` com input do usuário sem `re.escape`, e proibido `Markup()`/`|safe` com dado de usuário (XSS).
- **Vazamento de Exceção e Envelope (`/no-exception-leak`):**
  - Resposta de erro nunca deve expor `str(e)` de exceção inesperada ao cliente. Logar com `logger.exception(...)` e retornar mensagem traduzida com `_('...')` e status HTTP real (`jsonify({'result': 'error', 'description': _('...'), 'code': 404}), 404` — nunca HTTP 200 para erro em código novo).
- **PII e LGPD em Logs (`/pii-log`):**
  - Nunca logar texto de mensagem, nome, telefone, e-mail ou payload bruto de webhook. Usar `from log.redact import pii_ref` (`pii_ref(phone_number)`) e logar apenas IDs (`chat_id`, `account_id`).

### 2. Rotas HTTP e Convenções Flask (`routes_*`)
- **Blueprints Obrigatórios:** Nenhuma rota nova com `@app.route` em `app.py`. Toda rota nova vai em `routes/routes_<dominio>.py` (ou `routes/super_routes_<dominio>.py` com path `/admin/...`) registrada via `app.register_blueprint`.
- **Validação, Auditoria e i18n:**
  - Validar `ObjectId.is_valid(x)` antes de consultar o Mongo; usar Pydantic (`schemas/<dominio>/`) para payloads JSON complexos.
  - Mutações devem registrar `Log.log(request=request, session=session, title='...', details=str(obj.id))`.
  - Strings de usuário sempre com `_('...')` (`flask_babel`). Com variáveis, usar `_('Erro: %(error)s', error=...)` — **nunca** f-string dentro de `_()`.
  - Proibido `print()`; usar `logger = get_logger(__name__)`.

### 3. Dados — MongoEngine & MongoDB (`data/`)
- **Limites e Projeção:** Proibido query sem limite em listagens/exportações. Exigir `.limit()`/paginação, `.only(...)` com os campos estritamente usados, e `.no_dereference()` / `.as_pymongo()` em leituras massivas.
- **Prevenção de N+1:** Proibido `Model.objects(...)` ou dereferência de `ReferenceField` dentro de loop. Carregar em lote com `__in` (padrão `_chunked`).
- **Índices e `read_preference`:**
  - Toda query nova deve casar com índice existente em `meta['indexes']` (ex: índices de `Chat` começam por `phone`).
  - `read_preference(SECONDARY_PREFERRED)` apenas em leituras tolerantes a atraso; **nunca** antes de escrita ou read-after-write.
- **Atomicidade e Defaults:**
  - Atualização concorrente deve ser atômica com guarda (`Model.objects(id=..., status='pending').update_one(set__status='fetched')`).
  - Campos de data devem usar `default=datetime.datetime.now` (callable sem parênteses), **nunca** `default=datetime.now()`.
- **Atenção aos Sinais CDC (Kafka):**
  - `.save()` em `User`, `Phone`, `Account`, `Api`, `Bot` e `Quick` dispara sinal com flush síncrono no Kafka (`*_migration`). Evite `.save()` em loop; lembre que `.update()` não dispara o sinal CDC.

### 4. Workers — `service_tasks`, Kafka e SQS
- **Ciclo de Vida e Threads:** Em tasks multi-thread, usar `while not stop_event.is_set():` e `stop_event.wait(s)` (nunca `time.sleep` seco). Fechar o consumer no `finally: consumer.close()`.
- **Idempotência e Timeout:** Garantir que reprocessar a mesma mensagem não duplique efeitos (`MessageDeduplicationId` real no SQS FIFO); exigir `timeout=` explícito em toda chamada HTTP (`helper/rest_client` ou `requests`); validar `prefix == config.APP_PREFIX`.

### 5. Frontend (`templates/`, `static/`, `one-click-to-go/`) e Testes (`tests/`)
- **Frontend:** Templates estendem `default-layout.html`; alterações em JS/CSS versionados em `static/` exigem atualizar o cachebuster; alterações em `one-click-to-go/src` exigem rebuildar `dist/`.
- **Testes:** Bug fix deve ter teste que falha sem a correção (`test_should_<resultado>_when_<condicao>`); usar `tests.bakery.baker.make`; toda rota nova com ID do cliente exige teste garantindo que outra conta recebe `403`/`404`.

---

## 📋 Formato de Saída do Review

Estruture a resposta em 3 blocos claros:

### 1. Veredito Executivo
Responda diretamente se a PR entrega o que o card pede e qual é a recomendação (**✅ Aprovada**, **⚠️ Aprovada com Ressalvas** ou **🔴 Solicitar Alterações**).

### 2. Matriz de Conformidade Funcional (`<CARD-ID>` vs. `PR #<NUM>`)
Tabela ou lista comparando cada critério de aceite / cenário BDD do card com a implementação da PR (`✅ Atendido`, `⚠️ Parcial`, `❌ Não entregue`).

### 3. Achados Técnicos por Severidade
Classifique cada achado em **🔴 BLOQUEIO**, **🟡 IMPORTANTE** ou **🟢 SUGESTÃO**, citando o ID da regra e o link clicável do arquivo e linha:

```markdown
**🔴 BLOQUEIO** `/tenant-scope` — [routes_tags.py:113](file:///.../routes/routes_tags.py#L113)
`Tag.objects(id=tag_id).delete()` apaga tag de qualquer conta. Filtrar por
`account=ObjectId(session['account_id'])` e responder 404 se não encontrar.
- **Teste sugerido:** tag da conta B + sessão da conta A → 404 e tag intacta.
```
