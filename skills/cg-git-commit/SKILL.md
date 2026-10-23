---
name: cg-git-commit
description: >-
  Criação de commits atômicos padronizados para a ChatGuru: mensagens sempre em inglês no
  imperativo com escopo do arquivo sem extensão (`<type>(<arquivo>): <description>`), checagem
  dos guardrails e lint do CI (`ruff`) nos arquivos alterados e proibição estrita de
  Co-Authored-By ou menções de IA. Use sempre que o usuário pedir para commitar alterações,
  organizar commits atômicos ou gerar mensagens de commit no padrão ChatGuru.
---

# ChatGuru Git Commit (`cg-git-commit`)

Skill responsável por inspecionar alterações locais, validar os guardrails e linters do CI da ChatGuru e criar commits semânticos atômicos.

## ⚡ Model Tiering & Economia de Contexto

- **Modelo Recomendado (`Model: 'flash'` ou `'flash_lite'`):** A inspeção de diffs e geração de commits atômicos é uma tarefa estruturada e determinística. Quando delegada via `invoke_subagent`, utilize sempre `Model: "flash"`.
- **Escopo Estrito de Leitura (Zero-Bloat):**
  - Leia **exclusivamente** a saída de `git status --short`, `git diff --stat` e `git diff` dos arquivos alterados.
  - **NUNCA** leia arquivos inteiros não modificados nem faça buscas amplas pelo repositório apenas para gerar mensagens de commit.
  - Caso precise pontualmente entender a assinatura ou contexto imediato de um símbolo alterado em projetos indexados (`.codegraph/`), consulte via MCP `codegraph_explore` em vez de abrir o arquivo completo.

---

## Regras Inegociáveis

1. **Idioma e Formato:**
   - **Sempre em inglês**, no modo imperativo, letra minúscula após os dois pontos, ≤ 72 caracteres no título e **sem ponto final**.
   - Formato: `<type>(<scope_sem_extensao>): <imperative_description>`
   - O `<scope_sem_extensao>` deve ser o nome do arquivo principal modificado sem extensão ou o módulo lógico direto.
   - Exemplos reais validados:
     - `feat(routes_templates): add phone filter support`
     - `fix(filters_bar): resolve selection binding`
     - `refactor(list): remove placeholder button`
     - `perf(chat): add phone status index to query`
2. **Tipos Semânticos Permitidos (`<type>`):**
   - `feat`: Nova funcionalidade visível (rota, action da API, tela, worker).
   - `fix`: Correção de bug ou regressão.
   - `perf`: Otimização de performance (índice, projeção `.only()`, paginação, redução de queries).
   - `refactor`: Refatoração estrutural sem alterar comportamento externo.
   - `style`: Ajustes visuais, CSS, templates ou lint/formatação (`ruff`) sem mudança de lógica.
   - `test`: Adição ou ajuste de testes/fixtures.
   - `chore`: Configurações, dependências ou scripts de manutenção.
   - `build`: `Dockerfile`, `requirements`, `docker-compose`.
   - `ci`: Workflows em `.github/workflows/*`.
   - `docs`: Documentação técnica, de API ou skills.
3. **Commits Atômicos e Stage Seletivo:**
   - Agrupe as alterações por responsabilidade única.
   - Use sempre `git add <arquivos_especificos>` — **nunca** use `git add .` ou `git add -A` cegamente (o `cg_platform` gera artefatos locais em `log/`, `temporary/`, `htmlcov/`).
   - Nunca misture reformatação em massa (`style`) com mudança de lógica (`feat`/`fix`).
4. **Proibição de Créditos de IA:**
   - **NUNCA** adicione `Co-Authored-By`, emojis ou qualquer menção a IA/LLM nas mensagens de commit.

---

## Passo a Passo de Execução

### 1. Inspeção, Guardrails ChatGuru e Lint do CI
1. Execute `git status --short` e `git diff` (staged e unstaged) para mapear todas as mudanças.
2. **Arquivos Proibidos:** Garanta que jamais entrem no commit:
   - `config.ini`, `test_config.ini`, `.env`, dumps/CSVs de clientes, arquivos em `temporary/`, `log/` ou `htmlcov/`.
3. **Guardrails Mecânicos do `cg_platform` (Bloqueio Imediato se Violados no Diff):**
   - **Proibido `@app.route` novo em `app.py`:** Toda rota nova deve ir em um Blueprint em `routes/routes_<dominio>.py`.
   - **Proibido Debugger:** Nenhum `breakpoint()`, `pdb.set_trace()`, `ipdb.set_trace()`, `console.log` ou `debugger`.
   - **Proibido `default=datetime.now()` em `data/`:** Avaliado uma única vez no import; deve ser o callable sem parênteses `default=datetime.datetime.now`.
   - **Proibido `print(` novo em código de aplicação (`routes/`, `data/`, `services/`, `helper/`, `service_tasks/`, `use_case/`, `app.py`):** Exigir `logger = get_logger(__name__)` sem PII.
   - **Proibido marcadores de conflito:** `<<<<<<<`, `=======`, `>>>>>>>`.
4. **Validação Estática e Lint do CI (Apenas nos Arquivos Modificados):**
   - **Arquivos Python (`.py`):**
     - Valide a sintaxe com `python3 -m py_compile <arquivos_py_modificados>`.
     - Execute a mesma regra de lint do CI (`.github/workflows/ci.yml`) apenas nos arquivos `.py` alterados:
       - Se existir `.claude/skills/run-tests/run-tests.sh`:
         ```bash
         .claude/skills/run-tests/run-tests.sh --lint <arquivos_py_modificados>
         ```
       - Ou diretamente via `ruff` (no host ou via `docker compose exec -T webapp`):
         ```bash
         ruff check --select E,F \
           --ignore E701,E703,E401,E722,E711,E712,E402,E731,E721,F401,F403,F405,F523,F541,F632,F811,F841 \
           --exclude 'tests/tests_temp/,zled_scripts/,TECH*' \
           <arquivos_py_modificados>
         ```
   - **Arquivos JSON (`.json`):**
     - Valide com `python3 -m json.tool <arquivo.json> >/dev/null`.
5. **Bloqueio Preventivo:** Se qualquer guardrail ou lint falhar nas linhas alteradas, alerte o usuário indicando arquivo e linha exatos antes de realizar o commit.

### 2. Agrupamento e Execução dos Commits
1. Divida os arquivos modificados em unidades lógicas e atômicas.
2. Para cada grupo atômico, execute:
   ```bash
   git add <arquivos_do_grupo> && git commit -m "<type>(<arquivo_sem_extensao>): <imperative_description>"
   ```
3. Ao finalizar, exiba o resumo dos commits gerados (`git log -n <N> --oneline`) para conferência do usuário.
