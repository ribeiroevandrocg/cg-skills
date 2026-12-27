#!/usr/bin/env python3
"""Deterministic eval suite for cg-shunt PreToolUse hooks (Antigravity + Claude Code)."""

from __future__ import annotations

import json
import os
import shutil
import subprocess
import sys
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

EVALS_DIR = Path(__file__).resolve().parent
PLUGIN_DIR = EVALS_DIR.parent
FILE_HOOK = PLUGIN_DIR / "hooks" / "cg-check-file-size"
BASH_HOOK = PLUGIN_DIR / "hooks" / "cg-check-bash-read"
WORK_DIR = EVALS_DIR / ".tmp_fixtures"


@dataclass(frozen=True)
class EvalCase:
    name: str
    hook: Path
    payload: dict[str, Any] | str
    expected_decision: str
    env_extra: dict[str, str] | None = None
    must_contain: tuple[str, ...] = field(default_factory=tuple)
    must_not_contain: tuple[str, ...] = field(default_factory=tuple)


def _write_lines(path: Path, n: int, prefix: str = "x = ") -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8") as fh:
        for i in range(1, n + 1):
            fh.write(f"{prefix}{i}\n")


def _run_hook(hook: Path, payload: dict[str, Any] | str, env_extra: dict[str, str] | None = None) -> tuple[int, dict]:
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
    huge_py = repo_cg / "huge.py"
    repo_tmp_py = repo_cg / "tmp" / "dump.py"
    spaced_py = repo_cg / "sub dir" / "file with spaces.py"
    part1_py = repo_cg / "part1.py"
    part2_py = repo_cg / "part2.py"
    doc_med = repo_cg / "guide.md"
    doc_huge = repo_cg / "huge_guide.md"
    bin_file = repo_cg / "blob.dat"
    plain_large = repo_plain / "plain_large.py"

    _write_lines(small_py, 150)
    _write_lines(large_py, 500)
    _write_lines(huge_py, 950)
    _write_lines(repo_tmp_py, 500)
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

    cases: list[EvalCase] = [
        # --- File Size Hook: Antigravity ---
        EvalCase(
            name="agy read_file small code file -> allow",
            hook=FILE_HOOK,
            payload={"cwd": str(repo_cg), "toolCall": {"name": "read_file", "args": {"Path": str(small_py)}}},
            expected_decision="allow",
        ),
        EvalCase(
            name="agy read_file large code file (full) -> deny + codegraph hint",
            hook=FILE_HOOK,
            payload={"cwd": str(repo_cg), "toolCall": {"name": "read_file", "args": {"Path": str(large_py)}}},
            expected_decision="deny",
            must_contain=("[cg-shunt]", "codegraph_explore", "cg-investigator", "StartLine/EndLine"),
        ),
        EvalCase(
            name="agy read_file large code file without .codegraph -> deny + grep_search hint",
            hook=FILE_HOOK,
            payload={"cwd": str(repo_plain), "toolCall": {"name": "read_file", "args": {"Path": str(plain_large)}}},
            expected_decision="deny",
            must_contain=("[cg-shunt]", "grep_search", "cg-investigator"),
            must_not_contain=("codegraph_explore",),
        ),
        EvalCase(
            name="agy read_file large code file with StartLine+EndLine <= 500 -> allow",
            hook=FILE_HOOK,
            payload={"cwd": str(repo_cg), "toolCall": {"name": "read_file", "args": {"Path": str(large_py), "StartLine": 1, "EndLine": 200}}},
            expected_decision="allow",
        ),
        EvalCase(
            name="agy read_file large code file with StartLine+EndLine > 500 -> deny",
            hook=FILE_HOOK,
            payload={"cwd": str(repo_cg), "toolCall": {"name": "read_file", "args": {"Path": str(large_py), "StartLine": 1, "EndLine": 700}}},
            expected_decision="deny",
            must_contain=("max slice",),
        ),
        EvalCase(
            name="agy read_file large code file with StartLine > 1 and remaining <= 500 -> allow",
            hook=FILE_HOOK,
            payload={"cwd": str(repo_cg), "toolCall": {"name": "read_file", "args": {"Path": str(large_py), "StartLine": 120}}},
            expected_decision="allow",
        ),
        EvalCase(
            name="agy read_file huge code file with StartLine=2 and no EndLine (949 > 500) -> deny",
            hook=FILE_HOOK,
            payload={"cwd": str(repo_cg), "toolCall": {"name": "read_file", "args": {"Path": str(huge_py), "StartLine": 2}}},
            expected_decision="deny",
            must_contain=("949 remaining lines", "max slice: 500"),
        ),
        EvalCase(
            name="agy read_file huge code file with StartLine=600 and no EndLine (351 <= 500) -> allow",
            hook=FILE_HOOK,
            payload={"cwd": str(repo_cg), "toolCall": {"name": "read_file", "args": {"Path": str(huge_py), "StartLine": 600}}},
            expected_decision="allow",
        ),
        EvalCase(
            name="agy read_file large code file with StartLine=1 and no EndLine -> deny",
            hook=FILE_HOOK,
            payload={"cwd": str(repo_cg), "toolCall": {"name": "read_file", "args": {"Path": str(large_py), "StartLine": 1}}},
            expected_decision="deny",
            must_contain=("500 lines",),
        ),
        EvalCase(
            name="agy read_file with ByteOffset -> allow",
            hook=FILE_HOOK,
            payload={"cwd": str(repo_cg), "toolCall": {"name": "read_file", "args": {"Path": str(large_py), "ByteOffset": 4096}}},
            expected_decision="allow",
        ),
        EvalCase(
            name="agy view_file large file (AbsolutePath) -> deny",
            hook=FILE_HOOK,
            payload={"cwd": str(repo_cg), "toolCall": {"name": "view_file", "args": {"AbsolutePath": str(large_py)}}},
            expected_decision="deny",
            must_contain=("codegraph_explore",),
        ),
        EvalCase(
            name="agy view_file large file with slice -> allow",
            hook=FILE_HOOK,
            payload={"cwd": str(repo_cg), "toolCall": {"name": "view_file", "args": {"AbsolutePath": str(large_py), "StartLine": 10, "EndLine": 80}}},
            expected_decision="allow",
        ),
        EvalCase(
            name="agy read_file medium markdown doc (500 lines <= 800) -> allow",
            hook=FILE_HOOK,
            payload={"cwd": str(repo_cg), "toolCall": {"name": "read_file", "args": {"Path": str(doc_med)}}},
            expected_decision="allow",
        ),
        EvalCase(
            name="agy read_file huge markdown doc (950 lines > 800) -> deny",
            hook=FILE_HOOK,
            payload={"cwd": str(repo_cg), "toolCall": {"name": "read_file", "args": {"Path": str(doc_huge)}}},
            expected_decision="deny",
            must_contain=("950 lines", "800"),
        ),
        EvalCase(
            name="agy read_file binary file -> allow",
            hook=FILE_HOOK,
            payload={"cwd": str(repo_cg), "toolCall": {"name": "read_file", "args": {"Path": str(bin_file)}}},
            expected_decision="allow",
        ),
        EvalCase(
            name="agy read_file nonexistent file -> allow",
            hook=FILE_HOOK,
            payload={"cwd": str(repo_cg), "toolCall": {"name": "read_file", "args": {"Path": str(repo_cg / "nope.py")}}},
            expected_decision="allow",
        ),
        EvalCase(
            name="agy read_file exempt /tmp path -> allow",
            hook=FILE_HOOK,
            payload={"cwd": str(repo_cg), "toolCall": {"name": "read_file", "args": {"Path": str(tmp_large)}}},
            expected_decision="allow",
        ),
        EvalCase(
            name="agy read_file local repo/tmp/dump.py is NOT exempt -> deny",
            hook=FILE_HOOK,
            payload={"cwd": str(repo_cg), "toolCall": {"name": "read_file", "args": {"Path": str(repo_tmp_py)}}},
            expected_decision="deny",
            must_contain=("500 lines",),
        ),
        EvalCase(
            name="agy read_file with CG_SHUNT_DISABLED=1 -> allow",
            hook=FILE_HOOK,
            payload={"cwd": str(repo_cg), "toolCall": {"name": "read_file", "args": {"Path": str(large_py)}}},
            env_extra={"CG_SHUNT_DISABLED": "1"},
            expected_decision="allow",
        ),
        EvalCase(
            name="agy read_file with CG_SHUNT_ALLOW_PATTERNS -> allow",
            hook=FILE_HOOK,
            payload={"cwd": str(repo_cg), "toolCall": {"name": "read_file", "args": {"Path": str(large_py)}}},
            env_extra={"CG_SHUNT_ALLOW_PATTERNS": "large.py"},
            expected_decision="allow",
        ),
        EvalCase(
            name="agy read_file with custom CG_SHUNT_MIN_LINES=100 -> deny small(150)",
            hook=FILE_HOOK,
            payload={"cwd": str(repo_cg), "toolCall": {"name": "read_file", "args": {"Path": str(small_py)}}},
            env_extra={"CG_SHUNT_MIN_LINES": "100"},
            expected_decision="deny",
            must_contain=("150 lines", "100"),
        ),
        EvalCase(
            name="malformed stdin -> fail open allow",
            hook=FILE_HOOK,
            payload="{not-valid-json",
            expected_decision="allow",
        ),
        # --- File Size Hook: Claude Code ---
        EvalCase(
            name="claude Read large file -> block + offset/limit",
            hook=FILE_HOOK,
            payload={"tool_input": {"file_path": str(large_py)}},
            expected_decision="block",
            must_contain=("[cg-shunt]", "offset/limit", "codegraph_explore"),
        ),
        EvalCase(
            name="claude Read large file with offset+limit -> allow",
            hook=FILE_HOOK,
            payload={"tool_input": {"file_path": str(large_py), "offset": 1, "limit": 120}},
            expected_decision="allow",
        ),
        EvalCase(
            name="claude Read large file with limit > 500 -> block",
            hook=FILE_HOOK,
            payload={"tool_input": {"file_path": str(large_py), "limit": 700}},
            expected_decision="block",
            must_contain=("max slice",),
        ),
        EvalCase(
            name="claude Read huge file with offset=2 and no limit (949 > 500) -> block",
            hook=FILE_HOOK,
            payload={"tool_input": {"file_path": str(huge_py), "offset": 2}},
            expected_decision="block",
            must_contain=("949 remaining lines", "max slice: 500"),
        ),
        EvalCase(
            name="claude Read small file -> allow",
            hook=FILE_HOOK,
            payload={"tool_input": {"file_path": str(small_py)}},
            expected_decision="allow",
        ),
        # --- Bash Read Hook: Antigravity + Claude Code ---
        EvalCase(
            name="agy run_command cat large.py -> deny",
            hook=BASH_HOOK,
            payload={"cwd": str(repo_cg), "toolCall": {"name": "run_command", "args": {"CommandLine": "cat large.py"}}},
            expected_decision="deny",
            must_contain=("`cat`", "500 lines"),
        ),
        EvalCase(
            name="claude Bash cat large.py -> block",
            hook=BASH_HOOK,
            payload={"tool_input": {"command": f"cat {large_py}"}},
            expected_decision="block",
            must_contain=("`cat`", "500 lines"),
        ),
        EvalCase(
            name="agy run_command cat quoted path with spaces -> deny",
            hook=BASH_HOOK,
            payload={"cwd": str(repo_cg), "toolCall": {"name": "run_command", "args": {"CommandLine": 'cat "sub dir/file with spaces.py"'}}},
            expected_decision="deny",
            must_contain=("420 lines",),
        ),
        EvalCase(
            name="agy run_command cat small.py -> allow",
            hook=BASH_HOOK,
            payload={"cwd": str(repo_cg), "toolCall": {"name": "run_command", "args": {"CommandLine": "cat small.py"}}},
            expected_decision="allow",
        ),
        EvalCase(
            name="agy run_command piped cat large.py | grep x -> allow",
            hook=BASH_HOOK,
            payload={"cwd": str(repo_cg), "toolCall": {"name": "run_command", "args": {"CommandLine": "cat large.py | grep x"}}},
            expected_decision="allow",
        ),
        EvalCase(
            name="agy run_command redirect cat large.py > copy.py -> allow",
            hook=BASH_HOOK,
            payload={"cwd": str(repo_cg), "toolCall": {"name": "run_command", "args": {"CommandLine": "cat large.py > copy.py"}}},
            expected_decision="allow",
        ),
        EvalCase(
            name="agy run_command head large.py (default 10 lines) -> allow",
            hook=BASH_HOOK,
            payload={"cwd": str(repo_cg), "toolCall": {"name": "run_command", "args": {"CommandLine": "head large.py"}}},
            expected_decision="allow",
        ),
        EvalCase(
            name="agy run_command tail large.py (default 10 lines) -> allow",
            hook=BASH_HOOK,
            payload={"cwd": str(repo_cg), "toolCall": {"name": "run_command", "args": {"CommandLine": "tail large.py"}}},
            expected_decision="allow",
        ),
        EvalCase(
            name="agy run_command head -n 50 large.py -> allow",
            hook=BASH_HOOK,
            payload={"cwd": str(repo_cg), "toolCall": {"name": "run_command", "args": {"CommandLine": "head -n 50 large.py"}}},
            expected_decision="allow",
        ),
        EvalCase(
            name="agy run_command tail -30 large.py -> allow",
            hook=BASH_HOOK,
            payload={"cwd": str(repo_cg), "toolCall": {"name": "run_command", "args": {"CommandLine": "tail -30 large.py"}}},
            expected_decision="allow",
        ),
        EvalCase(
            name="agy run_command head -n 600 large.py (> max slice) -> deny",
            hook=BASH_HOOK,
            payload={"cwd": str(repo_cg), "toolCall": {"name": "run_command", "args": {"CommandLine": "head -n 600 large.py"}}},
            expected_decision="deny",
            must_contain=("`head`", "600"),
        ),
        EvalCase(
            name="agy run_command head -c 1000 large.py (<= max bytes) -> allow",
            hook=BASH_HOOK,
            payload={"cwd": str(repo_cg), "toolCall": {"name": "run_command", "args": {"CommandLine": "head -c 1000 large.py"}}},
            expected_decision="allow",
        ),
        EvalCase(
            name="agy run_command head -c 999999 large.py (> max bytes) -> deny",
            hook=BASH_HOOK,
            payload={"cwd": str(repo_cg), "toolCall": {"name": "run_command", "args": {"CommandLine": "head -c 999999 large.py"}}},
            expected_decision="deny",
            must_contain=("`head -c`", "999999 bytes", "max bytes: 20000"),
        ),
        EvalCase(
            name="agy run_command tail -n +1 large.py (full dump) -> deny",
            hook=BASH_HOOK,
            payload={"cwd": str(repo_cg), "toolCall": {"name": "run_command", "args": {"CommandLine": "tail -n +1 large.py"}}},
            expected_decision="deny",
            must_contain=("tail -n +1",),
        ),
        EvalCase(
            name="agy run_command tail -n +300 huge_guide.md (651 > max slice 500) -> deny",
            hook=BASH_HOOK,
            payload={"cwd": str(repo_cg), "toolCall": {"name": "run_command", "args": {"CommandLine": "tail -n +300 huge_guide.md"}}},
            expected_decision="deny",
            must_contain=("tail -n +300", "limit: 500"),
        ),
        EvalCase(
            name="agy run_command tail -n +450 large.py (51 lines left) -> allow",
            hook=BASH_HOOK,
            payload={"cwd": str(repo_cg), "toolCall": {"name": "run_command", "args": {"CommandLine": "tail -n +450 large.py"}}},
            expected_decision="allow",
        ),
        EvalCase(
            name="agy run_command chained cd + cat large.py -> deny",
            hook=BASH_HOOK,
            payload={"cwd": str(WORK_DIR), "toolCall": {"name": "run_command", "args": {"CommandLine": "cd repo_with_cg && cat large.py"}}},
            expected_decision="deny",
            must_contain=("500 lines",),
        ),
        EvalCase(
            name="agy run_command multi-file cat part1.py part2.py (400 > 350) -> deny",
            hook=BASH_HOOK,
            payload={"cwd": str(repo_cg), "toolCall": {"name": "run_command", "args": {"CommandLine": "cat part1.py part2.py"}}},
            expected_decision="deny",
            must_contain=("2 files", "400 lines"),
        ),
        EvalCase(
            name="agy run_command nl -ba large.py -> deny",
            hook=BASH_HOOK,
            payload={"cwd": str(repo_cg), "toolCall": {"name": "run_command", "args": {"CommandLine": "nl -ba large.py"}}},
            expected_decision="deny",
            must_contain=("`nl`",),
        ),
        EvalCase(
            name="agy run_command env prefix LC_ALL=C cat large.py -> deny",
            hook=BASH_HOOK,
            payload={"cwd": str(repo_cg), "toolCall": {"name": "run_command", "args": {"CommandLine": "LC_ALL=C cat large.py"}}},
            expected_decision="deny",
            must_contain=("`cat`",),
        ),
        EvalCase(
            name="agy run_command normal git/pytest commands -> allow",
            hook=BASH_HOOK,
            payload={"cwd": str(repo_cg), "toolCall": {"name": "run_command", "args": {"CommandLine": "git status && ruff check large.py"}}},
            expected_decision="allow",
        ),
    ]

    passed = 0
    failed = 0

    try:
        for case in cases:
            rc, out = _run_hook(case.hook, case.payload, case.env_extra)
            decision = out.get("decision")
            reason = out.get("reason", "")

            errors: list[str] = []
            if rc != 0:
                errors.append(f"exit code {rc} != 0")
            if decision != case.expected_decision:
                errors.append(f"decision={decision!r} != expected {case.expected_decision!r} (reason={reason!r})")
            for needle in case.must_contain:
                if needle not in reason:
                    errors.append(f"reason missing {needle!r}: {reason!r}")
            for needle in case.must_not_contain:
                if needle in reason:
                    errors.append(f"reason unexpectedly contains {needle!r}: {reason!r}")

            if errors:
                failed += 1
                print(f"FAIL: {case.name}")
                for e in errors:
                    print(f"      - {e}")
            else:
                passed += 1
                print(f"PASS: {case.name}")
    finally:
        shutil.rmtree(WORK_DIR, ignore_errors=True)
        tmp_large.unlink(missing_ok=True)

    print(f"\nResults: {passed} passed, {failed} failed ({passed + failed} total)")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
