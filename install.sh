#!/usr/bin/env bash
set -e

# ChatGuru Skills Installer & Manager
# Configura e gerencia links simbólicos para múltiplos harnesses de IA:
# - Universal / Agentes (~/.agents/skills)
# - Antigravity CLI (~/.gemini/antigravity-cli/skills)
# - Claude Code (~/.claude/skills)
# - Codex / OpenAI (~/.codex/skills)
# - Cursor (~/.cursor/skills)

SKILLS_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)/skills"

TARGET_DIRS=(
  "$HOME/.agents/skills"
  "$HOME/.gemini/antigravity-cli/skills"
  "$HOME/.claude/skills"
  "$HOME/.codex/skills"
  "$HOME/.cursor/skills"
)

usage() {
  echo "Uso: ./install.sh [OPÇÕES]"
  echo ""
  echo "Opções:"
  echo "  (sem argumentos)  Instala e atualiza os symlinks nos harnesses detectados"
  echo "  --uninstall       Remove todos os symlinks das skills ChatGuru (cg-*) de todos os diretórios"
  echo "  --status          Lista o status atual dos links em cada harness"
  echo "  --help            Exibe esta ajuda"
  exit 0
}

if [ "$1" = "--help" ] || [ "$1" = "-h" ]; then
  usage
fi

# Modo Desinstalação
if [ "$1" = "--uninstall" ]; then
  echo "Desinstalando ChatGuru Skills (cg-*)..."
  removed_count=0
  for dir in "${TARGET_DIRS[@]}"; do
    if [ -d "$dir" ]; then
      for link in "$dir"/cg-*; do
        if [ -L "$link" ] || [ -e "$link" ]; then
          echo "-> Removendo: $link"
          rm -rf "$link"
          removed_count=$((removed_count + 1))
        fi
      done
    fi
  done
  echo "Desinstalação concluída ($removed_count links removidos)!"
  exit 0
fi

# Modo Status
if [ "$1" = "--status" ]; then
  echo "Status dos Links ChatGuru Skills:"
  echo ""
  for dir in "${TARGET_DIRS[@]}"; do
    if [ -d "$dir" ]; then
      echo "📁 $dir:"
      found=0
      for link in "$dir"/cg-*; do
        if [ -L "$link" ]; then
          target=$(readlink "$link")
          echo "   ✓ $(basename "$link") -> $target"
          found=1
        fi
      done
      if [ "$found" -eq 0 ]; then
        echo "   (nenhum link ativo)"
      fi
    else
      echo "⚪ $dir (diretório não existe)"
    fi
    echo ""
  done
  exit 0
fi

# Modo Instalação Padrão
echo "Instalando ChatGuru Skills (Multi-Harness)..."
installed_harnesses=0

for dir in "${TARGET_DIRS[@]}"; do
  parent_tool_dir="$(dirname "$dir")"
  if [ -d "$parent_tool_dir" ] || [ "$dir" = "$HOME/.agents/skills" ]; then
    mkdir -p "$dir"
    
    # Remove symlinks quebrados ou órfãos
    for link in "$dir"/cg-*; do
      if [ -L "$link" ] && [ ! -e "$link" ]; then
        echo "-> Removendo link órfão: $(basename "$link") em $dir"
        rm -f "$link"
      fi
    done

    echo "-> Vinculando skills em: $dir"
    for skill in "$SKILLS_DIR"/*; do
      if [ -d "$skill" ]; then
        skill_name=$(basename "$skill")
        ln -sfn "$skill" "$dir/$skill_name"
      fi
    done
    installed_harnesses=$((installed_harnesses + 1))
  fi
done

echo ""
echo "Instalação concluída com sucesso em $installed_harnesses ambientes detectados!"
echo "Dica: use './install.sh --status' para inspecionar os links ou './install.sh --uninstall' para remover."
