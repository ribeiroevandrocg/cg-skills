# Guia de Configuração dos Servidores MCP (Multi-Harness)

Este documento fornece exemplos prontos de configuração dos servidores MCP (*Model Context Protocol*) utilizados pelo ecossistema ChatGuru (`cg-skills`) para diferentes harnesses e ferramentas de IA.

---

## 🛠️ Servidores Utilizados e Documentações Oficiais

Abaixo estão os links oficiais dos pacotes e documentações dos servidores MCP:

| Servidor MCP | Documentação / Repositório Oficial | Descrição e Autenticação |
| :--- | :--- | :--- |
| **`jira`** | [`@rui.branco/jira-mcp` (npm)](https://www.npmjs.com/package/@rui.branco/jira-mcp) | Integração com Jira Cloud API. Exige `JIRA_HOST`, `JIRA_EMAIL` e `JIRA_API_TOKEN` gerado em [Atlassian Account Tokens](https://id.atlassian.com/manage-profile/security/api-tokens). |
| **`toggl`** | [`@togglhq/mcp` (GitHub)](https://github.com/toggl/mcp) | Servidor oficial da Toggl. Suporta autenticação interativa OAuth no primeiro comando ou via `TOGGL_API_TOKEN` obtido em [Toggl Profile](https://track.toggl.com/profile). |
| **`codegraph`** | [`colbymchenry/codegraph` (GitHub)](https://github.com/colbymchenry/codegraph) | Motor de AST e Knowledge Graph local com kernel em Rust. Executado localmente via `codegraph serve --mcp` com repositório indexado (`.codegraph/`). |
| **`context7`** | [Context7 Website & Docs](https://context7.com) | Documentações oficiais de bibliotecas atualizadas em tempo real. Exige API Key gratuita obtida no [Context7 Dashboard](https://context7.com/dashboard). |
| **`playwright`** | [`@playwright/mcp` (GitHub)](https://github.com/microsoft/playwright-mcp) | Servidor oficial de automação de browser mantido pelo time do Playwright/Microsoft. |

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
        "JIRA_HOST": "https://cguru.atlassian.net",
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
    "context7": {
      "command": "npx",
      "args": ["-y", "@upstash/context7-mcp"],
      "env": {
        "CONTEXT7_API_KEY": "<SEU_TOKEN_CONTEXT7>"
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
    "context7": {
      "command": "npx",
      "args": ["-y", "@upstash/context7-mcp"],
      "env": {
        "CONTEXT7_API_KEY": "<SEU_TOKEN_CONTEXT7>"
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

## 4. Codex / OpenAI CLI / Roo Code

Em clientes compatíveis com MCP via stdio, utilize a mesma estrutura de `command` e `args`:
- Comando: `npx -y @rui.branco/jira-mcp`
- Comando: `npx -y @togglhq/mcp`
- Comando: `codegraph serve --mcp`
- Comando: `npx -y @upstash/context7-mcp`
- Comando: `npx @playwright/mcp@latest`
