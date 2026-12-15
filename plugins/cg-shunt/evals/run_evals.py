#!/usr/bin/env python3
"""Deterministic eval suite for cg-shunt PreToolUse hooks (Antigravity + Claude Code)."""

from __future__ import annotations

import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

EVALS_DIR = Path(__file__).resolve().parent
PLUGIN_DIR = EVALS_DIR.parent
FILE_HOOK = PLUGIN_DIR / "hooks" / "cg-check-file-size"
BASH_HOOK = PLUGIN_DIR / "hooks" / "cg-check-bash-read"
WORK_DIR = EVALS_DIR / ".tmp_fixtures"


def _write_lines(path: Path, n: int, prefix: str = "x = ") -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8") as fh:
        for i in range(1, n + 1):
            fh.write(f"{prefix}{i}\n")


def _run_hook(hook: Path, payload: dict | str, env_extra: dict[str, str] | None = None) -> tuple[int, dict]:
    env = os.environ.copy()
    # Clear any ambient CG_SHUNT_* vars for deterministic results
    for k in list(env):
        if k.startswith("CG_SHUNT_"):
            del env[k]
    if env_extra:
        env.update(env_extra)

    stdin_data = payload if isinstance(payload, str) else json.dumps(payload)
    proc = subprocess.run(
        [sys.executable, str(hook)],
        input=stdin_data,
        text=True,
        capture_output=True,
        env=env,
        timeout=5,
        check=False,
    )
    parsed = json.loads(proc.stdout) if proc.stdout.strip() else {}
    return proc.returncode, parsed


def main() -> int:
    if WORK_DIR.exists():
        shutil.rmtree(WORK_DIR)
    WORK_DIR.mkdir(parents=True)

    # Fixture repos: one WITH .codegraph, one WITHOUT .codegraph
    repo_cg = WORK_DIR / "repo_with_cg"
    (repo_cg / ".git").mkdir(parents=True)
    (repo_cg / ".codegraph").mkdir(parents=True)

    repo_plain = WORK_DIR / "repo_plain"
    (repo_plain / ".git").mkdir(parents=True)

    small_py = repo_cg / "small.py"
    large_py = repo_cg / "large.py"
    spaced_py = repo_cg / "sub dir" / "file with spaces.py"
    part1_py = repo_cg / "part1.py"
    part2_py = repo_cg / "part2.py"
    doc_med = repo_cg / "guide.md"
    doc_huge = repo_cg / "huge_guide.md"
    bin_file = repo_cg / "blob.dat"
    plain_large = repo_plain / "plain_large.py"

    _write_lines(small_py, 150)
    _write_lines(large_py, 500)
    _write_lines(spaced_py, 420)
    _write_lines(part1_py, 200)
    _write_lines(part2_py, 200)
    _write_lines(doc_med, 500, prefix="# line ")
    _write_lines(doc_huge, 950, prefix="# line ")
    _write_lines(plain_large, 500)
    bin_file.write_bytes(b"\x00\x01\x02" * 5000)

    # Exempt /tmp fixture
    tmp_large = Path("/tmp/cg_shunt_eval_exempt.py")
    _write_lines(tmp_large, 500)

    cases: list[tuple[str, Path, dict | str, dict[str, str] | None, str, list[str], list[str]]] = [
        # --- File Size Hook: Antigravity ---
        (
            "agy read_file small code file -> allow",
            FILE_HOOK,
            {"cwd": str(repo_cg), "toolCall": {"name": "read_file", "args": {"Path": str(small_py)}}},
            None,
            "allow",
            [],
            [],
        ),
        (
            "agy read_file large code file (full) -> deny + codegraph hint",
            FILE_HOOK,
            {"cwd": str(repo_cg), "toolCall": {"name": "read_file", "args": {"Path": str(large_py)}}},
            None,
            "deny",
            ["[cg-shunt]", "codegraph_explore", "cg-investigator", "StartLine/EndLine"],
            [],
        ),
        (
            "agy read_file large code file without .codegraph -> deny + grep_search hint",
            FILE_HOOK,
            {"cwd": str(repo_plain), "toolCall": {"name": "read_file", "args": {"Path": str(plain_large)}}},
            None,
            "deny",
            ["[cg-shunt]", "grep_search", "cg-investigator"],
            ["codegraph_explore"],
        ),
        (
            "agy read_file large code file with StartLine+EndLine <= 500 -> allow",
            FILE_HOOK,
            {"cwd": str(repo_cg), "toolCall": {"name": "read_file", "args": {"Path": str(large_py), "StartLine": 1, "EndLine": 200}}},
            None,
            "allow",
            [],
            [],
        ),
        (
            "agy read_file large code file with StartLine+EndLine > 500 -> deny",
            FILE_HOOK,
            {"cwd": str(repo_cg), "toolCall": {"name": "read_file", "args": {"Path": str(large_py), "StartLine": 1, "EndLine": 700}}},
            None,
            "deny",
            ["max slice"],
            [],
        ),
        (
            "agy read_file large code file with StartLine > 1 -> allow",
            FILE_HOOK,
            {"cwd": str(repo_cg), "toolCall": {"name": "read_file", "args": {"Path": str(large_py), "StartLine": 120}}},
            None,
            "allow",
            [],
            [],
        ),
        (
            "agy read_file large code file with StartLine=1 and no EndLine -> deny",
            FILE_HOOK,
            {"cwd": str(repo_cg), "toolCall": {"name": "read_file", "args": {"Path": str(large_py), "StartLine": 1}}},
            None,
            "deny",
            ["500 lines"],
            [],
        ),
        (
            "agy read_file with ByteOffset -> allow",
            FILE_HOOK,
            {"cwd": str(repo_cg), "toolCall": {"name": "read_file", "args": {"Path": str(large_py), "ByteOffset": 4096}}},
            None,
            "allow",
            [],
            [],
        ),
        (
            "agy view_file large file (AbsolutePath) -> deny",
            FILE_HOOK,
            {"cwd": str(repo_cg), "toolCall": {"name": "view_file", "args": {"AbsolutePath": str(large_py)}}},
            None,
            "deny",
            ["codegraph_explore"],
            [],
        ),
        (
            "agy view_file large file with slice -> allow",
            FILE_HOOK,
            {"cwd": str(repo_cg), "toolCall": {"name": "view_file", "args": {"AbsolutePath": str(large_py), "StartLine": 10, "EndLine": 80}}},
            None,
            "allow",
            [],
            [],
        ),
        (
            "agy read_file medium markdown doc (500 lines <= 800) -> allow",
            FILE_HOOK,
            {"cwd": str(repo_cg), "toolCall": {"name": "read_file", "args": {"Path": str(doc_med)}}},
            None,
            "allow",
            [],
            [],
        ),
        (
            "agy read_file huge markdown doc (950 lines > 800) -> deny",
            FILE_HOOK,
            {"cwd": str(repo_cg), "toolCall": {"name": "read_file", "args": {"Path": str(doc_huge)}}},
            None,
            "deny",
            ["950 lines", "800"],
            [],
        ),
        (
            "agy read_file binary file -> allow",
            FILE_HOOK,
            {"cwd": str(repo_cg), "toolCall": {"name": "read_file", "args": {"Path": str(bin_file)}}},
            None,
            "allow",
            [],
            [],
        ),
        (
            "agy read_file nonexistent file -> allow",
            FILE_HOOK,
            {"cwd": str(repo_cg), "toolCall": {"name": "read_file", "args": {"Path": str(repo_cg / "nope.py")}}},
            None,
            "allow",
            [],
            [],
        ),
        (
            "agy read_file exempt /tmp path -> allow",
            FILE_HOOK,
            {"cwd": str(repo_cg), "toolCall": {"name": "read_file", "args": {"Path": str(tmp_large)}}},
            None,
            "allow",
            [],
            [],
        ),
        (
            "agy read_file with CG_SHUNT_DISABLED=1 -> allow",
            FILE_HOOK,
            {"cwd": str(repo_cg), "toolCall": {"name": "read_file", "args": {"Path": str(large_py)}}},
            {"CG_SHUNT_DISABLED": "1"},
            "allow",
            [],
            [],
        ),
        (
            "agy read_file with CG_SHUNT_ALLOW_PATTERNS -> allow",
            FILE_HOOK,
            {"cwd": str(repo_cg), "toolCall": {"name": "read_file", "args": {"Path": str(large_py)}}},
            {"CG_SHUNT_ALLOW_PATTERNS": "large.py"},
            "allow",
            [],
            [],
        ),
        (
            "agy read_file with custom CG_SHUNT_MIN_LINES=100 -> deny small(150)",
            FILE_HOOK,
            {"cwd": str(repo_cg), "toolCall": {"name": "read_file", "args": {"Path": str(small_py)}}},
            {"CG_SHUNT_MIN_LINES": "100"},
            "deny",
            ["150 lines", "100"],
            [],
        ),
        (
            "malformed stdin -> fail open allow",
            FILE_HOOK,
            "{not-valid-json",
            None,
            "allow",
            [],
            [],
        ),
        # --- File Size Hook: Claude Code ---
        (
            "claude Read large file -> block + offset/limit",
            FILE_HOOK,
            {"tool_input": {"file_path": str(large_py)}},
            None,
            "block",
            ["[cg-shunt]", "offset/limit", "codegraph_explore"],
            [],
        ),
        (
            "claude Read large file with offset+limit -> allow",
            FILE_HOOK,
            {"tool_input": {"file_path": str(large_py), "offset": 1, "limit": 120}},
            None,
            "allow",
            [],
            [],
        ),
        (
            "claude Read large file with limit > 500 -> block",
            FILE_HOOK,
            {"tool_input": {"file_path": str(large_py), "limit": 700}},
            None,
            "block",
            ["max slice"],
            [],
        ),
        (
            "claude Read small file -> allow",
            FILE_HOOK,
            {"tool_input": {"file_path": str(small_py)}},
            None,
            "allow",
            [],
            [],
        ),
        # --- Bash Read Hook: Antigravity + Claude Code ---
        (
            "agy run_command cat large.py -> deny",
            BASH_HOOK,
            {"cwd": str(repo_cg), "toolCall": {"name": "run_command", "args": {"CommandLine": "cat large.py"}}},
            None,
            "deny",
            ["`cat`", "500 lines"],
            [],
        ),
        (
            "claude Bash cat large.py -> block",
            BASH_HOOK,
            {"tool_input": {"command": f"cat {large_py}"}},
            None,
            "block",
            ["`cat`", "500 lines"],
            [],
        ),
        (
            "agy run_command cat quoted path with spaces -> deny",
            BASH_HOOK,
            {"cwd": str(repo_cg), "toolCall": {"name": "run_command", "args": {"CommandLine": 'cat "sub dir/file with spaces.py"'}}},
            None,
            "deny",
            ["420 lines"],
            [],
        ),
        (
            "agy run_command cat small.py -> allow",
            BASH_HOOK,
            {"cwd": str(repo_cg), "toolCall": {"name": "run_command", "args": {"CommandLine": "cat small.py"}}},
            None,
            "allow",
            [],
            [],
        ),
        (
            "agy run_command piped cat large.py | grep x -> allow",
            BASH_HOOK,
            {"cwd": str(repo_cg), "toolCall": {"name": "run_command", "args": {"CommandLine": "cat large.py | grep x"}}},
            None,
            "allow",
            [],
            [],
        ),
        (
            "agy run_command redirect cat large.py > copy.py -> allow",
            BASH_HOOK,
            {"cwd": str(repo_cg), "toolCall": {"name": "run_command", "args": {"CommandLine": "cat large.py > copy.py"}}},
            None,
            "allow",
            [],
            [],
        ),
        (
            "agy run_command head large.py (default 10 lines) -> allow",
            BASH_HOOK,
            {"cwd": str(repo_cg), "toolCall": {"name": "run_command", "args": {"CommandLine": "head large.py"}}},
            None,
            "allow",
            [],
            [],
        ),
        (
            "agy run_command tail large.py (default 10 lines) -> allow",
            BASH_HOOK,
            {"cwd": str(repo_cg), "toolCall": {"name": "run_command", "args": {"CommandLine": "tail large.py"}}},
            None,
            "allow",
            [],
            [],
        ),
        (
            "agy run_command head -n 50 large.py -> allow",
            BASH_HOOK,
            {"cwd": str(repo_cg), "toolCall": {"name": "run_command", "args": {"CommandLine": "head -n 50 large.py"}}},
            None,
            "allow",
            [],
            [],
        ),
        (
            "agy run_command tail -30 large.py -> allow",
            BASH_HOOK,
            {"cwd": str(repo_cg), "toolCall": {"name": "run_command", "args": {"CommandLine": "tail -30 large.py"}}},
            None,
            "allow",
            [],
            [],
        ),
        (
            "agy run_command head -n 600 large.py (> max slice) -> deny",
            BASH_HOOK,
            {"cwd": str(repo_cg), "toolCall": {"name": "run_command", "args": {"CommandLine": "head -n 600 large.py"}}},
            None,
            "deny",
            ["`head`", "600"],
            [],
        ),
        (
            "agy run_command tail -n +1 large.py (full dump) -> deny",
            BASH_HOOK,
            {"cwd": str(repo_cg), "toolCall": {"name": "run_command", "args": {"CommandLine": "tail -n +1 large.py"}}},
            None,
            "deny",
            ["tail -n +1"],
            [],
        ),
        (
            "agy run_command tail -n +450 large.py (51 lines left) -> allow",
            BASH_HOOK,
            {"cwd": str(repo_cg), "toolCall": {"name": "run_command", "args": {"CommandLine": "tail -n +450 large.py"}}},
            None,
            "allow",
            [],
            [],
        ),
        (
            "agy run_command chained cd + cat large.py -> deny",
            BASH_HOOK,
            {"cwd": str(WORK_DIR), "toolCall": {"name": "run_command", "args": {"CommandLine": "cd repo_with_cg && cat large.py"}}},
            None,
            "deny",
            ["500 lines"],
            [],
        ),
        (
            "agy run_command multi-file cat part1.py part2.py (400 > 350) -> deny",
            BASH_HOOK,
            {"cwd": str(repo_cg), "toolCall": {"name": "run_command", "args": {"CommandLine": "cat part1.py part2.py"}}},
            None,
            "deny",
            ["2 files", "400 lines"],
            [],
        ),
        (
            "agy run_command nl -ba large.py -> deny",
            BASH_HOOK,
            {"cwd": str(repo_cg), "toolCall": {"name": "run_command", "args": {"CommandLine": "nl -ba large.py"}}},
            None,
            "deny",
            ["`nl`"],
            [],
        ),
        (
            "agy run_command env prefix LC_ALL=C cat large.py -> deny",
            BASH_HOOK,
            {"cwd": str(repo_cg), "toolCall": {"name": "run_command", "args": {"CommandLine": "LC_ALL=C cat large.py"}}},
            None,
            "deny",
            ["`cat`"],
            [],
        ),
        (
            "agy run_command normal git/pytest commands -> allow",
            BASH_HOOK,
            {"cwd": str(repo_cg), "toolCall": {"name": "run_command", "args": {"CommandLine": "git status && ruff check large.py"}}},
            None,
            "allow",
            [],
            [],
        ),
    ]

    passed = 0
    failed = 0

    try:
        for name, hook, payload, env_extra, exp_decision, must_contain, must_not_contain in cases:
            rc, out = _run_hook(hook, payload, env_extra)
            decision = out.get("decision")
            reason = out.get("reason", "")

            errors: list[str] = []
            if rc != 0:
                errors.append(f"exit code {rc} != 0")
            if decision != exp_decision:
                errors.append(f"decision={decision!r} != expected {exp_decision!r} (reason={reason!r})")
            for needle in must_contain:
                if needle not in reason:
                    errors.append(f"reason missing {needle!r}: {reason!r}")
            for needle in must_not_contain:
                if needle in reason:
                    errors.append(f"reason unexpectedly contains {needle!r}: {reason!r}")

            if errors:
                failed += 1
                print(f"FAIL: {name}")
                for e in errors:
                    print(f"      - {e}")
            else:
                passed += 1
                print(f"PASS: {name}")
    finally:
        shutil.rmtree(WORK_DIR, ignore_errors=True)
        tmp_large.unlink(missing_ok=True)

    print(f"\nResults: {passed} passed, {failed} failed ({passed + failed} total)")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
