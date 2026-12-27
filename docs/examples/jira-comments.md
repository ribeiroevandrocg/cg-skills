# Exemplo: Comentários e Transições no Jira (`cg-jira` / `cg-workflow`)

Exemplos reais das mensagens registradas no Jira após a conclusão de etapas operacionais do fluxo de trabalho.

---

## 1. Comentário Pós-Abertura de PR (Mover para `Code Review`)

Publicado via `jira_add_comment` somente mediante solicitação explícita do desenvolvedor (após o CI ficar verde) ao mover o card para `Code Review`:

> **Pull Request Aberta no GitHub:**  
> 🔗 [#1728 - feat(SN-96): Implementar filtro por número, colunas de saúde e paginação](https://github.com/org-chatguru/cg-platform/pull/1728)  
> 
> **Resumo das Alterações:**
> - Suporte ao parâmetro de busca `phone` em `routes/routes_templates.py` com isolamento por conta.
> - Atualização da tabela de templates com colunas de saúde e contagem de envios.
> - Normalização dos bindings na barra de filtros e paginação assíncrona.
> - Testes unitários adicionados em `tests/tests_templates/`.

---

## 2. Comentário de Homologação (Mover para `QA`)

Publicado ao transicionar o card para o time de qualidade:

> **Roteiro de Homologação (QA):**
> 
> **Pré-requisitos:**
> - Aparelho conectado com templates aprovados pela Meta.
> 
> **Passo a Passo de Validação:**
> 1. Acessar a tela de templates e digitar `5511999999999` no filtro.
> 2. Confirmar que apenas templates associados ao aparelho são listados.
> 3. Limpar o filtro e garantir que a paginação volta ao estado inicial.
> 
> **Resultado Esperado:**
> - Tabela exibe status de saúde sem inconsistências e filtro responde sem erros de rede no console.
