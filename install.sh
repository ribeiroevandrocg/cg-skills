#!/usr/bin/env bash
set -e

# ChatGuru Skills & Agents Installer & Manager
# Configura e gerencia skills e subagentes especialistas para múltiplos harnesses de IA:
# - Universal / Agentes (~/.agents)
# - Antigravity CLI (~/.gemini/antigravity-cli)
# - Antigravity Config (~/.gemini/config)
# - Claude Code (~/.claude)
# - Codex / OpenAI (~/.codex)
# - Cursor (~/.cursor)
# - Antigravity Builtin (~/.gemini/antigravity/builtin) -> cópia física

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
SKILLS_SRC="$SCRIPT_DIR/skills"
AGENTS_SRC="$SCRIPT_DIR/agents"
PLUGINS_SRC="$SCRIPT_DIR/plugins"

# Diretórios base de harnesses suportados (usando symlinks)
HARNESS_DIRS=(
  "$HOME/.agents"
  "$HOME/.gemini/antigravity-cli"
  "$HOME/.gemini/config"
  "$HOME/.claude"
  "$HOME/.codex"
  "$HOME/.cursor"
)

# Harnesses com descoberta automática de plugins nativos (<base>/plugins/<name>)
PLUGIN_HARNESS_DIRS=(
  "$HOME/.gemini/config"
)

# Diretórios que exigem cópia física dos arquivos
COPY_BASE_DIRS=(
  "$HOME/.gemini/antigravity/builtin"
)

usage() {
  echo "Uso: ./install.sh [OPÇÕES]"
  echo ""
  echo "Opções:"
  echo "  (sem argumentos)  Instala e atualiza skills, subagentes e plugins nos harnesses detectados"
  echo "  --uninstall       Remove todas as skills, subagentes e plugins ChatGuru (cg-*) de todos os diretórios"
  echo "  --status          Lista o status atual das skills, agentes e plugins em cada harness"
  echo "  --help            Exibe esta ajuda"
  exit 0
}

if [ "$1" = "--help" ] || [ "$1" = "-h" ]; then
  usage
fi

# Modo Desinstalação
if [ "$1" = "--uninstall" ]; then
  echo "Desinstalando ChatGuru Skills, Agents & Plugins (cg-*)..."
  removed_count=0
  for base in "${HARNESS_DIRS[@]}" "${COPY_BASE_DIRS[@]}"; do
    for subdir in skills agents plugins; do
      target_dir="$base/$subdir"
      if [ -d "$target_dir" ]; then
        for item in "$target_dir"/cg-*; do
          if [ -L "$item" ] || [ -d "$item" ] || [ -f "$item" ]; then
            echo "-> Removendo: $item"
            rm -rf "$item"
            removed_count=$((removed_count + 1))
          fi
        done
      fi
    done
  done
  echo "Desinstalação concluída ($removed_count itens removidos)!"
  exit 0
fi

# Modo Status
if [ "$1" = "--status" ]; then
  echo "Status das ChatGuru Skills & Subagents:"
  echo ""
  for base in "${HARNESS_DIRS[@]}"; do
    if [ -d "$base" ]; then
      echo "📁 $base:"
      # Skills
      if [ -d "$base/skills" ]; then
        echo "   [Skills]:"
        found=0
        for item in "$base/skills"/cg-*; do
          if [ -L "$item" ]; then
            echo "     ✓ $(basename "$item") -> $(readlink "$item")"
            found=1
          elif [ -d "$item" ]; then
            echo "     ✓ $(basename "$item") (diretório)"
            found=1
          fi
        done
        [ "$found" -eq 0 ] && echo "     (nenhuma skill ativa)"
      else
        echo "   [Skills]: diretório inexistente"
      fi

      # Agents
      if [ -d "$base/agents" ]; then
        echo "   [Subagents]:"
        found=0
        for item in "$base/agents"/cg-*; do
          if [ -L "$item" ]; then
            echo "     ✓ $(basename "$item") -> $(readlink "$item")"
            found=1
          elif [ -f "$item" ]; then
            echo "     ✓ $(basename "$item") (arquivo)"
            found=1
          fi
        done
        [ "$found" -eq 0 ] && echo "     (nenhum agente ativo)"
      else
        echo "   [Subagents]: diretório inexistente"
      fi

      # Plugins (quando o harness suporta plugins nativos)
      if [ -d "$base/plugins" ]; then
        echo "   [Plugins]:"
        found=0
        for item in "$base/plugins"/cg-*; do
          if [ -L "$item" ]; then
            echo "     ✓ $(basename "$item") -> $(readlink "$item")"
            found=1
          elif [ -d "$item" ]; then
            echo "     ✓ $(basename "$item") (diretório)"
            found=1
          fi
        done
        [ "$found" -eq 0 ] && echo "     (nenhum plugin cg-* ativo)"
      fi
    else
      echo "⚪ $base (diretório não existe)"
    fi
    echo ""
  done

  for base in "${COPY_BASE_DIRS[@]}"; do
    if [ -d "$base" ]; then
      echo "📁 $base (Cópias Físicas):"
      for subdir in skills agents; do
        if [ -d "$base/$subdir" ]; then
          echo "   [$subdir]:"
          found=0
          for item in "$base/$subdir"/cg-*; do
            if [ -e "$item" ] && [ ! -L "$item" ]; then
              echo "     ✓ $(basename "$item") (copiado)"
              found=1
            elif [ -L "$item" ]; then
              echo "     ⚠ $(basename "$item") (symlink legado)"
              found=1
            fi
          done
          [ "$found" -eq 0 ] && echo "     (nenhum item copiado)"
        fi
      done
    else
      echo "⚪ $base (diretório não existe)"
    fi
    echo ""
  done
  exit 0
fi

# Modo Instalação Padrão
echo "Instalando ChatGuru Skills & Subagents (Multi-Harness)..."
installed_harnesses=0

# 1. Instalação via links simbólicos
for base in "${HARNESS_DIRS[@]}"; do
  if [ -d "$base" ] || [ "$base" = "$HOME/.agents" ]; then
    mkdir -p "$base/skills" "$base/agents"

    # --- Sincronizar Skills ---
    # Remove symlinks quebrados ou órfãos
    for link in "$base/skills"/cg-*; do
      if [ -L "$link" ] && [ ! -e "$link" ]; then
        echo "-> Removendo link órfão: $(basename "$link") em $base/skills"
        rm -f "$link"
      fi
    done

    for skill in "$SKILLS_SRC"/*; do
      if [ -d "$skill" ]; then
        skill_name=$(basename "$skill")
        ln -sfn "$skill" "$base/skills/$skill_name"
      fi
    done

    # --- Sincronizar Subagents ---
    for link in "$base/agents"/cg-*; do
      if [ -L "$link" ] && [ ! -e "$link" ]; then
        echo "-> Removendo link órfão: $(basename "$link") em $base/agents"
        rm -f "$link"
      fi
    done

    if [ -d "$AGENTS_SRC" ]; then
      for agent in "$AGENTS_SRC"/*; do
        if [ -f "$agent" ]; then
          agent_name=$(basename "$agent")
          ln -sfn "$agent" "$base/agents/$agent_name"
        fi
      done
    fi

    echo "-> Vinculados skills e agents (symlinks) em: $base"
    installed_harnesses=$((installed_harnesses + 1))
  fi
done

# 2. Instalação de plugins nativos via links simbólicos
if [ -d "$PLUGINS_SRC" ]; then
  for base in "${PLUGIN_HARNESS_DIRS[@]}"; do
    if [ -d "$base" ]; then
      mkdir -p "$base/plugins"

      for link in "$base/plugins"/cg-*; do
        if [ -L "$link" ] && [ ! -e "$link" ]; then
          echo "-> Removendo link órfão: $(basename "$link") em $base/plugins"
          rm -f "$link"
        fi
      done

      for plugin in "$PLUGINS_SRC"/*; do
        if [ -d "$plugin" ]; then
          plugin_name=$(basename "$plugin")
          ln -sfn "$plugin" "$base/plugins/$plugin_name"
        fi
      done

      echo "-> Vinculados plugins nativos (symlinks) em: $base/plugins"
    fi
  done
fi

# 3. Instalação via cópia física (harnesses como builtin do Antigravity)
for base in "${COPY_BASE_DIRS[@]}"; do
  if [ -d "$base" ]; then
    mkdir -p "$base/skills" "$base/agents"

    echo "-> Copiando skills e agents (cópia física) em: $base"
    for skill in "$SKILLS_SRC"/*; do
      if [ -d "$skill" ]; then
        skill_name=$(basename "$skill")
        target_path="$base/skills/$skill_name"
        rm -rf "$target_path"
        cp -R "$skill" "$target_path"
      fi
    done

    if [ -d "$AGENTS_SRC" ]; then
      for agent in "$AGENTS_SRC"/*; do
        if [ -f "$agent" ]; then
          agent_name=$(basename "$agent")
          target_path="$base/agents/$agent_name"
          rm -rf "$target_path"
          cp "$agent" "$target_path"
        fi
      done
    fi
    installed_harnesses=$((installed_harnesses + 1))
  fi
done

echo ""
echo "Instalação concluída com sucesso em $installed_harnesses ambientes detectados!"
echo "Dica: use './install.sh --status' para inspecionar os links/cópias ou './install.sh --uninstall' para remover."
