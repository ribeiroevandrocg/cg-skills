---
name: cg-api-docs
description: >-
  Validação, geração e padronização de contratos de API e documentação de rotas na ChatGuru:
  suporta tanto Flask Blueprints internos (`routes/routes_*.py`) quanto Actions da API Pública
  v1 (`POST /api/v1` em `data/api.py` / `routes/routes_api.py`). Extrai parâmetros, autenticação,
  envelopes JSON, códigos HTTP e exemplos cURL. Use quando o usuário pedir para documentar uma
  rota/action, validar contrato de API ou atualizar documentação técnica.
---

# ChatGuru API Docs (`cg-api-docs`)

Skill responsável por extrair, auditar e padronizar contratos de rotas HTTP e actions da API pública no ecossistema `cg_platform`.

## ⚡ Model Tiering & Eficiência de Contexto (CodeGraph)

- **Modelo Recomendado (`Model: 'flash'`):** A extração de parâmetros de rotas e formatação de documentação é uma tarefa estruturada. Quando delegada via `invoke_subagent`, utilize `Model: "flash"` (use `Model: "pro"` se for solicitada análise de quebra de compatibilidade em clientes da `/api/v1`).
- **Localização Cirúrgica com CodeGraph MCP:**
  - Se o usuário indicar uma URL, `action` da `/api/v1` ou nome de handler (e existir `.codegraph/` no repositório), use **obrigatoriamente** a ferramenta MCP `codegraph_explore` (ou `codegraph explore "<rota_ou_action>"`) para localizar a implementação exata e os schemas Pydantic (`schemas/`) envolvidos sem varrer o repositório inteiro.
  - Caso esteja documentando alterações locais, baseie-se diretamente no `git diff`.

---

## 🏛️ Os 2 Padrões de Endpoints do `cg_platform`

Identifique primeiro qual dos dois padrões o endpoint segue:

### Padrão 1: Rotas Web / AJAX da Plataforma (`routes/routes_<dominio>.py`)
- **Arquitetura:** Flask Blueprints registrados em `app.py` (ou `routes/super_routes_<dominio>.py` sob `/admin/...`).
- **Autenticação:** Cookie de sessão validado por decorators (`@is_logged_in`, `@is_admin_or_above`, `@check_permission('<perm>')`, `@is_super_admin`, `@is_super_level_gte(n)`, ou `@require_cors` para o SPA `one-click-to-go`).
- **Entrada:** `request.args` (GET), `request.form` (POST form/jQuery) ou `request.get_json()` validado com Pydantic (`schemas/<dominio>/`) ou `ObjectId.is_valid`.
- **Saída JSON Padronizada:**
  - Envelope: `{'result': 'success' | 'error', 'description': '<msg traduzida>', 'code': <http_status>}`.
  - Listas paginadas: `schema.base_response.PageResponse`.

### Padrão 2: API Pública de Integrações (`POST /api/v1` — `Api.call_v1`)
- **Arquitetura:** Endpoint único `POST /api/v1` despachado pelo parâmetro `action` (`ALLOWED_ACTIONS` em `data/api.py` ou `routes/routes_api.py`).
- **Autenticação Obrigatória (Query ou Form):** `key` (chave da coleção `apis`), `account_id` (ObjectId da conta) e `phone_id` (ObjectId do aparelho ativo da conta).
- **Identificação de Chat (`Api._resolve_chat`):** Resolução via `chat_number` ou `bsuid`.
- **Regra de Ouro de Contrato:** Respostas devem ser **estritamente aditivas e retrocompatíveis** (`result`, `code`, `description`, `chat_id`, `message_id`...) pois mudanças quebram integrações de clientes em produção. Erros são auditados em `ApiLog.log_this`.

---

## Templates Padronizados de Documentação

### Template A: Rota de Plataforma (Flask Blueprint)

```markdown
## `<METHOD>` `<URI_PATH>`

**Descrição:** <Resumo claro do que o endpoint faz>  
**Blueprint / Handler:** `routes/routes_<dominio>.py` → `<funcao_handler>`  
**Decorators de Auth:** `@is_logged_in`, `<@is_admin_or_above | @check_permission(...)>`  
**Auditoria (`Log.log`):** `<Sim (título do log) | Não>`

### Parâmetros de Entrada (`<query | form | json>`)

| Parâmetro | Tipo | Obrigatório | Default | Validação / Descrição |
| :--- | :--- | :---: | :---: | :--- |
| `page` | `int` | Não | `1` | Página da listagem |
| `phone` | `str` | Não | `""` | Filtro por telefone da conta |

### Respostas (Envelope Padrão)

#### ✅ Sucesso (`200 OK`)
```json
{
  "result": "success",
  "description": "Operação realizada com sucesso.",
  "code": 200
}
```

#### ❌ Erros (`400` / `403` / `404` / `422`)
| Status HTTP | Condição | Payload de Retorno |
| :---: | :--- | :--- |
| `400` | ID inválido (`ObjectId.is_valid == False`) | `{"result": "error", "description": "...", "code": 400}` |
| `404` | Recurso não encontrado na conta (`session['account_id']`) | `{"result": "error", "description": "...", "code": 404}` |
```

---

### Template B: Action da API Pública (`POST /api/v1?action=<nome_action>`)

```markdown
## Action API v1: `<nome_da_action>` (`POST /api/v1`)

**Descrição:** <Resumo claro da ação para integradores externos>  
**Implementação:** `data/api.py` (`Api.call_v1`)

### Parâmetros (Aceitos via Query String ou Form Data)

| Parâmetro | Tipo | Obrigatório | Descrição |
| :--- | :--- | :---: | :--- |
| `key` | `str` | Sim | Chave de API da conta |
| `account_id` | `ObjectId` | Sim | ID da conta ChatGuru |
| `phone_id` | `ObjectId` | Sim | ID do telefone ativo pertencente à conta |
| `action` | `str` | Sim | Valor fixo: `<nome_da_action>` |
| `chat_number` | `str` | Condicional | Número do chat (ou `bsuid`) resolvido por `Api._resolve_chat` |

### Exemplo de Chamada (cURL)

```bash
curl -s -X POST "https://<host>/api/v1" \
  -d "action=<nome_da_action>&account_id=<ACCOUNT_ID>&key=<API_KEY>&phone_id=<PHONE_ID>&chat_number=5511999999999"
```

### Respostas

#### ✅ Sucesso (`200 OK`)
```json
{
  "result": "success",
  "code": 200,
  "description": "...",
  "chat_id": "..."
}
```

#### ❌ Erro (`400 Bad Request`)
```json
{
  "result": "error",
  "code": 400,
  "description": "<mensagem traduzida do erro>"
}
```
```
