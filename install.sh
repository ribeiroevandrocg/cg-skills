#!/usr/bin/env bash
set -e

# ChatGuru Skills Installer
# Configura links simbólicos para múltiplos harnesses de IA:
# - Antigravity CLI (~/.gemini/antigravity-cli/skills)
# - Universal / Agentes (~/.agents/skills)
# - Claude Code (~/.claude/skills)
# - Codex / OpenAI (~/.codex/skills)
# - Cursor (~/.cursor/skills)

SKILLS_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)/skills"

# Diretórios alvo por harness
TARGET_DIRS=(
  "$HOME/.agents/skills"
  "$HOME/.gemini/antigravity-cli/skills"
  "$HOME/.claude/skills"
  "$HOME/.codex/skills"
  "$HOME/.cursor/skills"
)

echo "Instalando ChatGuru Skills (Multi-Harness)..."

for dir in "${TARGET_DIRS[@]}"; do
  # Cria o diretório caso pertença a um harness já presente no sistema ou diretório universal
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
  fi
done

echo "Instalação concluída com sucesso em todos os ambientes detectados!"
