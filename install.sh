#!/usr/bin/env bash
set -e

# ChatGuru Skills Installer & Manager
# Configura e gerencia skills para múltiplos harnesses de IA:
# - Universal / Agentes (~/.agents/skills) -> symlink
# - Antigravity CLI (~/.gemini/antigravity-cli/skills) -> symlink
# - Claude Code (~/.claude/skills) -> symlink
# - Codex / OpenAI (~/.codex/skills) -> symlink
# - Cursor (~/.cursor/skills) -> symlink
# - Antigravity Builtin (~/.gemini/antigravity/builtin/skills) -> cópia física (não aceita symlink)

SKILLS_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)/skills"

# Diretórios que utilizam links simbólicos
SYMLINK_DIRS=(
  "$HOME/.agents/skills"
  "$HOME/.gemini/antigravity-cli/skills"
  "$HOME/.claude/skills"
  "$HOME/.codex/skills"
  "$HOME/.cursor/skills"
)

# Diretórios que exigem cópia física dos arquivos
COPY_DIRS=(
  "$HOME/.gemini/antigravity/builtin/skills"
)

usage() {
  echo "Uso: ./install.sh [OPÇÕES]"
  echo ""
  echo "Opções:"
  echo "  (sem argumentos)  Instala e atualiza as skills nos harnesses detectados"
  echo "  --uninstall       Remove todas as skills ChatGuru (cg-*) de todos os diretórios"
  echo "  --status          Lista o status atual das skills instaladas em cada harness"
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
  for dir in "${SYMLINK_DIRS[@]}" "${COPY_DIRS[@]}"; do
    if [ -d "$dir" ]; then
      for item in "$dir"/cg-*; do
        if [ -L "$item" ] || [ -d "$item" ] || [ -e "$item" ]; then
          echo "-> Removendo: $item"
          rm -rf "$item"
          removed_count=$((removed_count + 1))
        fi
      done
    fi
  done
  echo "Desinstalação concluída ($removed_count itens removidos)!"
  exit 0
fi

# Modo Status
if [ "$1" = "--status" ]; then
  echo "Status das ChatGuru Skills:"
  echo ""
  for dir in "${SYMLINK_DIRS[@]}"; do
    if [ -d "$dir" ]; then
      echo "📁 $dir (Symlinks):"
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

  for dir in "${COPY_DIRS[@]}"; do
    if [ -d "$dir" ]; then
      echo "📁 $dir (Cópias Físicas):"
      found=0
      for item in "$dir"/cg-*; do
        if [ -d "$item" ] && [ ! -L "$item" ]; then
          echo "   ✓ $(basename "$item") (diretório copiado)"
          found=1
        elif [ -L "$item" ]; then
          echo "   ⚠ $(basename "$item") (symlink legado - execute ./install.sh para substituir por cópia)"
          found=1
        fi
      done
      if [ "$found" -eq 0 ]; then
        echo "   (nenhuma cópia ativa)"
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

# 1. Instalação via links simbólicos
for dir in "${SYMLINK_DIRS[@]}"; do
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

    echo "-> Vinculando skills (symlink) em: $dir"
    for skill in "$SKILLS_DIR"/*; do
      if [ -d "$skill" ]; then
        skill_name=$(basename "$skill")
        ln -sfn "$skill" "$dir/$skill_name"
      fi
    done
    installed_harnesses=$((installed_harnesses + 1))
  fi
done

# 2. Instalação via cópia física (para harnesses que não suportam symlink como o builtin do Antigravity)
for dir in "${COPY_DIRS[@]}"; do
  parent_tool_dir="$(dirname "$dir")"
  if [ -d "$parent_tool_dir" ] || [ -d "$dir" ]; then
    mkdir -p "$dir"

    echo "-> Copiando skills (cópia física) em: $dir"
    for skill in "$SKILLS_DIR"/*; do
      if [ -d "$skill" ]; then
        skill_name=$(basename "$skill")
        target_path="$dir/$skill_name"
        # Remove symlink legado se existir para dar lugar à pasta física
        if [ -L "$target_path" ] || [ -d "$target_path" ]; then
          rm -rf "$target_path"
        fi
        cp -R "$skill" "$target_path"
      fi
    done
    installed_harnesses=$((installed_harnesses + 1))
  fi
done

echo ""
echo "Instalação concluída com sucesso em $installed_harnesses ambientes detectados!"
echo "Dica: use './install.sh --status' para inspecionar os links/cópias ou './install.sh --uninstall' para remover."
