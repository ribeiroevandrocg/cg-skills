---
name: cg-code-review
description: >-
  Auditoria técnica e Code Review especializado nos padrões reais da ChatGuru (cg-platform:
  Flask 3.1 + MongoEngine 0.29 + Kafka/SQS + Jinja/Vue): isolamento multi-tenant (/tenant-scope),
  decorators de auth (/auth-decorators), PII em logs (/pii-log), projeção `.only()` e índices
  no MongoDB, sinais CDC no Kafka, detector de risco `.review/detect.py` e testes. Use quando
  o usuário pedir code review, revisão de PR, análise de risco ou auditoria de padrões ChatGuru.
---

# ChatGuru Code Review (`cg-code-review`)

Skill de revisão técnica profunda alinhada à arquitetura real do `cg_platform` (Flask 3.1 + gunicorn gthread + MongoEngine 0.29 + Kafka/Redpanda + SQS/ElasticMQ + Pusher/Soketi + Jinja/Vue + SPA `one-click-to-go`) e às regras de bloqueio do CI.

## ⚡ Model Tiering & Eficiência de Contexto (CodeGraph + Detector CI)

- **Modelo Obrigatório (`Model: 'pro'`):** A detecção de falhas de isolamento multi-tenant, race conditions, gargalos MongoEngine e semântica de filas exige raciocínio analítico profundo. Execute sempre no modelo `pro`.
- **Inspeção Cirúrgica via CodeGraph MCP + Detector do CI:**
  1. Comece analisando o `git diff --stat` e `git diff` dos arquivos alterados.
  2. Se estiver no `cg_platform` e existir `.review/detect.py`, colete os fatos determinísticos de risco antes de julgar:
     ```bash
     python3 .review/detect.py --pretty
     ```
  3. Quando precisar verificar a definição de um `Document` MongoEngine (`meta['indexes']`, campos, sinais) ou rastrear chamadas de uma função alterada, **utilize obrigatoriamente a ferramenta MCP `codegraph_explore`** (ou `codegraph explore "<símbolo>"` no terminal) se `.codegraph/` existir no repositório.
  4. **Nunca** leia arquivos monolíticos inteiros (ex: `data/message.py` com ~6k linhas ou `app.py`) sem necessidade.

---

## 🔍 Checklist Oficial por Camada (Com IDs de Regra)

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

Classifique cada achado em **🔴 BLOQUEIO**, **🟡 IMPORTANTE** ou **🟢 SUGESTÃO**, citando o ID da regra e o link clicável do arquivo e linha:

```markdown
**🔴 BLOQUEIO** `/tenant-scope` — [routes_tags.py:113](file:///.../routes/routes_tags.py#L113)
`Tag.objects(id=tag_id).delete()` apaga tag de qualquer conta. Filtrar por
`account=ObjectId(session['account_id'])` e responder 404 se não encontrar.
- **Teste sugerido:** tag da conta B + sessão da conta A → 404 e tag intacta.
```
