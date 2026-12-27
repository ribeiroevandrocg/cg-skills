#!/usr/bin/env bash
set -e

# ChatGuru Skills, Agents & Plugins Installer & Manager
# Configura e gerencia skills, subagentes especialistas e plugins para múltiplos harnesses de IA:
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

print_status_group() {
  local dir="$1"
  local label="$2"
  local kind="$3"         # dir | file
  local empty_msg="$4"
  local optional="${5:-0}"

  if [ ! -d "$dir" ]; then
    [ "$optional" -eq 0 ] && echo "   [$label]: diretório inexistente"
    return
  fi

  echo "   [$label]:"
  local found=0
  for item in "$dir"/cg-*; do
    if [ -L "$item" ]; then
      echo "     ✓ $(basename "$item") -> $(readlink "$item")"
      found=1
    elif [ "$kind" = "dir" ] && [ -d "$item" ]; then
      echo "     ✓ $(basename "$item") (diretório)"
      found=1
    elif [ "$kind" = "file" ] && [ -f "$item" ]; then
      echo "     ✓ $(basename "$item") (arquivo)"
      found=1
    fi
  done
  [ "$found" -eq 0 ] && echo "     ($empty_msg)"
}

prune_broken_links() {
  local target_dir="$1"
  for link in "$target_dir"/cg-*; do
    if [ -L "$link" ] && [ ! -e "$link" ]; then
      echo "-> Removendo link órfão: $(basename "$link") em $target_dir"
      rm -f "$link"
    fi
  done
}

sync_symlinks() {
  local src_dir="$1"
  local target_dir="$2"
  local kind="$3" # dir | file

  [ -d "$src_dir" ] || return 0
  mkdir -p "$target_dir"
  prune_broken_links "$target_dir"

  for item in "$src_dir"/*; do
    if { [ "$kind" = "dir" ] && [ -d "$item" ]; } || { [ "$kind" = "file" ] && [ -f "$item" ]; }; then
      ln -sfn "$item" "$target_dir/$(basename "$item")"
    fi
  done
}

copy_entries() {
  local src_dir="$1"
  local target_dir="$2"
  local kind="$3" # dir | file

  [ -d "$src_dir" ] || return 0
  mkdir -p "$target_dir"

  for item in "$src_dir"/*; do
    if [ "$kind" = "dir" ] && [ -d "$item" ]; then
      local target_path="$target_dir/$(basename "$item")"
      rm -rf "$target_path"
      cp -R "$item" "$target_path"
    elif [ "$kind" = "file" ] && [ -f "$item" ]; then
      local target_path="$target_dir/$(basename "$item")"
      rm -rf "$target_path"
      cp "$item" "$target_path"
    fi
  done
}

if [ "${1:-}" = "--help" ] || [ "${1:-}" = "-h" ]; then
  usage
fi

# Modo Desinstalação
if [ "${1:-}" = "--uninstall" ]; then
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
if [ "${1:-}" = "--status" ]; then
  echo "Status das ChatGuru Skills & Subagents:"
  echo ""
  for base in "${HARNESS_DIRS[@]}"; do
    if [ -d "$base" ]; then
      echo "📁 $base:"
      print_status_group "$base/skills" "Skills" "dir" "nenhuma skill ativa"
      print_status_group "$base/agents" "Subagents" "file" "nenhum agente ativo"
      print_status_group "$base/plugins" "Plugins" "dir" "nenhum plugin cg-* ativo" 1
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
    sync_symlinks "$SKILLS_SRC" "$base/skills" "dir"
    sync_symlinks "$AGENTS_SRC" "$base/agents" "file"
    echo "-> Vinculados skills e agents (symlinks) em: $base"
    installed_harnesses=$((installed_harnesses + 1))
  fi
done

# 2. Instalação de plugins nativos via links simbólicos
if [ -d "$PLUGINS_SRC" ]; then
  for base in "${PLUGIN_HARNESS_DIRS[@]}"; do
    if [ -d "$base" ]; then
      sync_symlinks "$PLUGINS_SRC" "$base/plugins" "dir"
      echo "-> Vinculados plugins nativos (symlinks) em: $base/plugins"
    fi
  done
fi

# 3. Instalação via cópia física (harnesses como builtin do Antigravity)
for base in "${COPY_BASE_DIRS[@]}"; do
  if [ -d "$base" ]; then
    echo "-> Copiando skills e agents (cópia física) em: $base"
    copy_entries "$SKILLS_SRC" "$base/skills" "dir"
    copy_entries "$AGENTS_SRC" "$base/agents" "file"
    installed_harnesses=$((installed_harnesses + 1))
  fi
done

echo ""
echo "Instalação concluída com sucesso em $installed_harnesses ambientes detectados!"
echo "Dica: use './install.sh --status' para inspecionar os links/cópias ou './install.sh --uninstall' para remover."
