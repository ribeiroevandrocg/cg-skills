#!/usr/bin/env bash
set -e

# ChatGuru Skills Installer
# Configura os links simbólicos necessários para o Antigravity CLI

SKILLS_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)/skills"
AGENTS_DIR="$HOME/.agents/skills"
GEMINI_DIR="$HOME/.gemini/antigravity-cli/skills"

mkdir -p "$AGENTS_DIR"
mkdir -p "$GEMINI_DIR"

echo "Instalando ChatGuru Skills..."

for skill in "$SKILLS_DIR"/*; do
  if [ -d "$skill" ]; then
    skill_name=$(basename "$skill")
    echo "-> Vinculando skill: $skill_name"
    
    # Symlink em ~/.agents/skills
    ln -sfn "$skill" "$AGENTS_DIR/$skill_name"
    
    # Symlink em ~/.gemini/antigravity-cli/skills
    ln -sfn "$AGENTS_DIR/$skill_name" "$GEMINI_DIR/$skill_name"
  fi
done

echo "Instalação concluída com sucesso!"
