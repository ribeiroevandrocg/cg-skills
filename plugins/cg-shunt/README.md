# `cg-shunt` — Guardrails `PreToolUse` Anti-Bloat de Contexto

Plugin multi-harness (**Antigravity** + **Claude Code**) inspirado no [`spotify/portal-ai-plugins/plugins/shunt`](https://github.com/spotify/portal-ai-plugins/tree/main/plugins/shunt), adaptado para a stack nativa da ChatGuru (**CodeGraph MCP** + subagente `cg-investigator` em `flash` + leitura fatiada), **sem dependências externas** (Python 3 stdlib apenas).

## O que ele faz

Intercepta tentativas cegas de ler arquivos grandes inteiros antes de executá-las:

1. **`cg-check-file-size`** (`read_file` / `view_file` no Antigravity; `Read` no Claude Code)
   - Bloqueia leitura completa de arquivos de código com **> 350 linhas** (e docs `.md`/`.txt`/`.rst` com **> 800 linhas**).
   - **Libera automaticamente:**
     - Leituras fatiadas (`StartLine`/`EndLine` ou `offset`/`limit` até 500 linhas, leituras abertas cuja cauda restante caiba em 500 linhas, ou `ByteOffset`).
     - Arquivos menores que o limiar, binários ou inexistentes.
     - Caminhos internos de agentes sob `$HOME` (`~/.gemini/`, `~/.agents/`, `~/.claude/`, `~/.codex/`, `~/.cursor/`) e diretórios temporários do sistema (`/tmp/`, `/private/tmp/`, `/var/folders/`).
   - **Redirecionamento inteligente:** detecta automaticamente se o repositório possui `.codegraph/` e orienta usar `codegraph_explore` primeiro, ou `cg-investigator` (`model: flash`), ou leitura fatiada.

2. **`cg-check-bash-read`** (`run_command` no Antigravity; `Bash` no Claude Code)
   - Bloqueia `cat`, `less`, `more`, `bat`, `nl` em arquivos grandes (incluindo concatenação de múltiplos arquivos que ultrapasse o limiar) e `head`/`tail` com fatias exageradas (`head -n 1000`, `tail -n +1`, `head -c 999999`).
   - **Libera automaticamente:**
     - Comandos com pipe (`cat big.py | grep foo`, `cat big.py | wc -l`) ou redirecionamento (`>`).
     - `head`/`tail` padrão (10 linhas) ou com `-n` dentro do limite (`head -n 50`).
     - Qualquer outro comando (`git`, `pytest`, `ruff`, `rg`, etc.), mantendo total compatibilidade com `token-optimizer` e `context-mode`.

## Variáveis de Ambiente

| Variável | Padrão | Descrição |
| :--- | :--- | :--- |
| `CG_SHUNT_MIN_LINES` | `350` | Limite de linhas para arquivos de código/dados |
| `CG_SHUNT_DOC_MIN_LINES` | `800` | Limite de linhas para arquivos de documentação (`.md`, `.mdx`, `.txt`, `.rst`) |
| `CG_SHUNT_MAX_SLICE` | `500` | Tamanho máximo permitido para uma fatia (`StartLine`..`EndLine` / `limit` / `head -n`) |
| `CG_SHUNT_MAX_BYTES` | `20000` | Tamanho máximo em bytes permitido para `head -c` / `tail -c` em arquivos grandes |
| `CG_SHUNT_ALLOW_PATTERNS` | *(vazio)* | Padrões glob/substring separados por vírgula sempre permitidos |
| `CG_SHUNT_DISABLED` | `0` | Defina como `1` para desabilitar os hooks temporariamente |

## Instalação

- **Antigravity:** executando `./install.sh` na raiz do `cg-skills`, o plugin é vinculado em `~/.gemini/config/plugins/cg-shunt` (pode ser ligado/desligado via `agy plugin disable cg-shunt` ou pela UI de plugins).
- **Claude Code:** compatível como plugin local via `.claude-plugin/plugin.json` e `hooks/hooks.json`.

## Testes (Evals Determinísticos)

```bash
bash plugins/cg-shunt/evals/run.sh
```
