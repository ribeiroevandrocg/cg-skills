#!/usr/bin/env bash
set -euo pipefail

# ChatGuru Skills Integrity & Quality Verifier
# Valida sintaxe shell/Python, JSON, frontmatter YAML, catálogo de docs e suítes de teste.

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$ROOT_DIR"

echo "==> 1. Verificando sintaxe Shell..."
bash -n install.sh verify.sh plugins/cg-shunt/evals/run.sh
if command -v shellcheck >/dev/null 2>&1; then
  shellcheck -S warning install.sh verify.sh plugins/cg-shunt/evals/run.sh
else
  echo "    (shellcheck não instalado; validação básica via bash -n OK)"
fi

echo "==> 2. Verificando sintaxe Python, JSON, frontmatter e integridade do catálogo..."
python3 - <<'PY'
from __future__ import annotations

import json
import py_compile
import re
import sys
from pathlib import Path

root = Path(".")
errors: list[str] = []

# 2a. Compilação Python (.py + hooks executáveis)
py_targets = sorted(
    [
        p
        for p in root.rglob("*.py")
        if ".git" not in p.parts and "__pycache__" not in p.parts and ".tmp_fixtures" not in p.parts
    ]
    + [
        root / "plugins/cg-shunt/hooks/cg-check-file-size",
        root / "plugins/cg-shunt/hooks/cg-check-bash-read",
    ]
)
for p in py_targets:
    try:
        py_compile.compile(str(p), doraise=True)
    except py_compile.PyCompileError as exc:
        errors.append(f"Python syntax error in {p}: {exc}")

# 2b. Validação JSON
for jp in sorted(root.rglob("*.json")):
    if ".git" in jp.parts or ".ruff_cache" in jp.parts:
        continue
    try:
        json.loads(jp.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        errors.append(f"Invalid JSON in {jp}: {exc}")

# 2c. Validação de frontmatter YAML em skills/*/SKILL.md e agents/*.md
def check_frontmatter(path: Path, expected_name: str) -> None:
    text = path.read_text(encoding="utf-8")
    m = re.match(r"\A---\n(.*?)\n---\n", text, flags=re.DOTALL)
    if not m:
        errors.append(f"Missing YAML frontmatter in {path}")
        return
    fm = m.group(1)
    name_m = re.search(r"^name:\s*['\"]?([^\n'\"]+?)['\"]?\s*$", fm, flags=re.MULTILINE)
    desc_m = re.search(r"^description:\s*(.+)$", fm, flags=re.MULTILINE)
    if not name_m:
        errors.append(f"Missing 'name' in frontmatter of {path}")
    elif name_m.group(1).strip() != expected_name:
        errors.append(f"Frontmatter name mismatch in {path}: got {name_m.group(1)!r}, expected {expected_name!r}")
    if not desc_m:
        errors.append(f"Missing 'description' in frontmatter of {path}")

skill_names: list[str] = []
for skill_dir in sorted((root / "skills").iterdir()):
    if not skill_dir.is_dir():
        continue
    skill_names.append(skill_dir.name)
    skill_md = skill_dir / "SKILL.md"
    if not skill_md.is_file():
        errors.append(f"Missing SKILL.md in {skill_dir}")
    else:
        check_frontmatter(skill_md, skill_dir.name)

agent_names: list[str] = []
for agent_md in sorted((root / "agents").glob("*.md")):
    agent_names.append(agent_md.stem)
    check_frontmatter(agent_md, agent_md.stem)

plugin_names = [p.name for p in sorted((root / "plugins").iterdir()) if p.is_dir()]
for plugin_name in plugin_names:
    pdir = root / "plugins" / plugin_name
    for req in ("plugin.json", "hooks.json", "README.md"):
        if not (pdir / req).is_file():
            errors.append(f"Plugin {plugin_name} missing required file {req}")

# 2d. Integridade do catálogo em README.md e CONTEXT.md
readme = (root / "README.md").read_text(encoding="utf-8")
context = (root / "CONTEXT.md").read_text(encoding="utf-8")
for kind, names in (("skill", skill_names), ("agent", agent_names), ("plugin", plugin_names)):
    for name in names:
        if name not in readme:
            errors.append(f"{kind} {name!r} not documented in README.md")
        if name not in context:
            errors.append(f"{kind} {name!r} not documented in CONTEXT.md")

if errors:
    for err in errors:
        print(f"ERROR: {err}", file=sys.stderr)
    sys.exit(1)

print(
    f"    OK ({len(py_targets)} Python targets, {len(skill_names)} skills, "
    f"{len(agent_names)} agents, {len(plugin_names)} plugins)"
)
PY

echo "==> 3. Verificando linter Python (ruff)..."
if command -v ruff >/dev/null 2>&1; then
  ruff check --isolated --select E,F,I,UP --ignore E501 \
    plugins/cg-shunt/hooks/_common.py \
    plugins/cg-shunt/hooks/cg-check-file-size \
    plugins/cg-shunt/hooks/cg-check-bash-read \
    plugins/cg-shunt/evals/run_evals.py \
    skills/cg-report/scripts/build_deck.py \
    skills/cg-report/scripts/test_build_deck.py
else
  echo "    (ruff não instalado; etapa ignorada)"
fi

echo "==> 4. Executando evals do plugin cg-shunt..."
bash plugins/cg-shunt/evals/run.sh

echo "==> 5. Executando testes unitários do cg-report (build_deck.py)..."
python3 -m unittest skills/cg-report/scripts/test_build_deck.py

echo ""
echo "✅ Todas as verificações do cg-skills passaram com sucesso!"
