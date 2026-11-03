# Exemplo: Pull Request Formatada (`cg-github-pr`)

Este documento apresenta exemplos do corpo (body) de Pull Requests padronizadas na ChatGuru, divididas por categoria de entrega.

---

## Exemplo 1: PR de Nova Funcionalidade (`feat`)

**Título da PR:** `feat(SN-96): Implementar filtro por telefone, colunas de saude e paginacao na listagem de templates`

```markdown
## 📌 Contexto
- **Card Jira:** [SN-96](https://cguru.atlassian.net/browse/SN-96)
- **Branch Base:** `development` (ou branch de integração do épico `SN-22`)

## 🛠️ Resumo e Mudanças
- `routes/routes_templates.py`: Adicionado suporte ao parâmetro de query `phone` filtrando por aparelhos ativos da conta da sessão (`account_id`).
- `templates/modules/_templates_list.html`: Inclusão das colunas de saúde e contadores de envio com badges visuais.
- `static/js/filters_bar.js`: Atualização do data-binding para persistir o filtro na paginação assíncrona.

## ✅ Testes Realizados
- `tests/tests_templates/test_routes_templates.py`: Cobertura de cenários de sucesso, filtro por número inválido e rejeição de dados de outras contas (404).
- `ruff check`: Limpo nos arquivos alterados conforme regras do CI.

## 🚀 Como Testar
1. Acesse o menu **Modelos de Mensagem**.
2. Digite um número de telefone com ou sem DDI no campo de busca.
3. Verifique se apenas os templates associados àquele número são exibidos na listagem.
4. Navegue entre as páginas e certifique-se de que o filtro continua ativo.
```

---

## Exemplo 2: PR de Correção de Bug (`fix`)

**Título da PR:** `fix(TECH-6799): Evita travamento de worker com resync repetido de templates`

```markdown
## 📌 Contexto
- **Card Jira:** [TECH-6799](https://cguru.atlassian.net/browse/TECH-6799)
- **Branch Base:** `development`

## 🐛 Problema e Causa Raiz
- **Sintoma:** O worker de mensageria travava durante picos de envio de templates não homologados.
- **Causa Raiz:** Quando uma variante local não existia no cache, a função `sync_templates()` era chamada de forma síncrona dentro da única thread do consumer em `service_tasks/tasks/send_message.py:84`.

## 🛠️ Correção Aplicada
- Substituída a sincronização síncrona por uma emissão de evento de fallback assíncrono, abortando o envio com erro explícito sem prender a thread de processamento.

## ✅ Testes Realizados
- Criado teste `tests/service_tasks/test_send_message_sync_timeout.py` simulando falha de rede externa na Gupshup e garantindo que a fila prossegue consumindo.
- Lint estático executado com sucesso.

## 🚀 Como Testar
- Disparar uma mensagem utilizando um template com variante deliberadamente ausente no banco local e confirmar que o consumer permanece saudável processando as mensagens seguintes.
```
