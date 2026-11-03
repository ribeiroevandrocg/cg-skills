# Guia de Configuração dos Servidores MCP (Multi-Harness)

Este documento fornece exemplos prontos de configuração dos servidores MCP (*Model Context Protocol*) utilizados pelo ecossistema ChatGuru (`cg-skills`) para diferentes harnesses e ferramentas de IA.

---

## 🛠️ Servidores Utilizados e Tokens Necessários

Antes de configurar o seu cliente, certifique-se de possuir:
- **Jira:** Email e API Token da Atlassian (com acesso à instância da ChatGuru).
- **Toggl:** API Token da conta Toggl Track.
- **Context7:** API Key da plataforma Context7.
- **Node.js (v18+):** Para execução de pacotes via `npx`.
- **CodeGraph:** CLI do codegraph instalado e repositório indexado (`.codegraph/`).

---

## 1. Antigravity CLI (Gemini)

Arquivo: `~/.gemini/config/mcp_config.json`

```json
{
  "mcpServers": {
    "jira": {
      "command": "npx",
      "args": ["-y", "@rui.branco/jira-mcp"]
    },
    "toggl": {
      "command": "npx",
      "args": ["-y", "@togglhq/mcp"]
    },
    "codegraph": {
      "command": "codegraph",
      "args": ["serve", "--mcp"]
    },
    "context7": {
      "serverUrl": "https://mcp.context7.com/mcp",
      "headers": {
        "Authorization": "Bearer <SEU_TOKEN_CONTEXT7>"
      }
    },
    "playwright": {
      "command": "npx",
      "args": ["@playwright/mcp@latest"]
    }
  }
}
```

---

## 2. Claude Code / Claude Desktop (Anthropic)

Arquivo: `~/.claude/claude_desktop_config.json` (ou `~/.claude.json` / `claude mcp add` no CLI)

```json
{
  "mcpServers": {
    "jira": {
      "command": "npx",
      "args": ["-y", "@rui.branco/jira-mcp"],
      "env": {
        "JIRA_HOST": "https://chatguru.atlassian.net",
        "JIRA_EMAIL": "seu-email@chatguru.com.br",
        "JIRA_API_TOKEN": "<SEU_TOKEN_JIRA>"
      }
    },
    "toggl": {
      "command": "npx",
      "args": ["-y", "@togglhq/mcp"],
      "env": {
        "TOGGL_API_TOKEN": "<SEU_TOKEN_TOGGL>"
      }
    },
    "codegraph": {
      "command": "codegraph",
      "args": ["serve", "--mcp"]
    },
    "playwright": {
      "command": "npx",
      "args": ["@playwright/mcp@latest"]
    }
  }
}
```

---

## 3. Cursor IDE

Arquivo: `.cursor/mcp.json` (no projeto) ou nas Configurações Globais (`Cursor Settings` > `Features` > `MCP`):

```json
{
  "mcpServers": {
    "jira": {
      "command": "npx",
      "args": ["-y", "@rui.branco/jira-mcp"]
    },
    "toggl": {
      "command": "npx",
      "args": ["-y", "@togglhq/mcp"]
    },
    "codegraph": {
      "command": "codegraph",
      "args": ["serve", "--mcp"]
    },
    "playwright": {
      "command": "npx",
      "args": ["@playwright/mcp@latest"]
    }
  }
}
```

---

## 4. Codex / OpenAI CLI / Roo Code

Em clientes compatíveis com MCP via stdio, utilize a mesma estrutura de `command` e `args`:
- Comando: `npx -y @rui.branco/jira-mcp`
- Comando: `npx -y @togglhq/mcp`
- Comando: `codegraph serve --mcp`
- Comando: `npx @playwright/mcp@latest`
