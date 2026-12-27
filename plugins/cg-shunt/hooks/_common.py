"""Shared helpers for cg-shunt PreToolUse hooks (Antigravity + Claude Code)."""

from __future__ import annotations

import fnmatch
import json
import os
import sys
from collections.abc import Callable
from pathlib import Path
from typing import Any

DEFAULT_MIN_LINES = 350
DEFAULT_DOC_MIN_LINES = 800
DEFAULT_MAX_SLICE = 500
DEFAULT_MAX_BYTES = 20000
MAX_STDIN_BYTES = 2 * 1024 * 1024

DOC_EXTENSIONS = frozenset({".md", ".mdx", ".txt", ".rst"})
BINARY_EXTENSIONS = frozenset(
    {
        ".png",
        ".jpg",
        ".jpeg",
        ".gif",
        ".webp",
        ".bmp",
        ".ico",
        ".svg",
        ".pdf",
        ".mp3",
        ".mp4",
        ".wav",
        ".mov",
        ".avi",
        ".zip",
        ".tar",
        ".gz",
        ".bz2",
        ".xz",
        ".7z",
        ".woff",
        ".woff2",
        ".ttf",
        ".otf",
        ".pyc",
        ".pyo",
        ".so",
        ".dylib",
        ".dll",
        ".exe",
        ".sqlite",
        ".db",
    }
)

EXEMPT_ABS_PREFIXES = (
    "/tmp/",
    "/private/tmp/",
    "/var/folders/",
)

EXEMPT_HOME_DIRS = (
    ".gemini",
    ".agents",
    ".claude",
    ".codex",
    ".cursor",
)


def is_disabled() -> bool:
    val = os.environ.get("CG_SHUNT_DISABLED", "").strip().lower()
    return val in {"1", "true", "yes", "on"}


def env_int(name: str, default: int) -> int:
    raw = os.environ.get(name, "").strip()
    if not raw:
        return default
    try:
        val = int(raw)
        return val if val > 0 else default
    except ValueError:
        return default


def read_stdin_json() -> dict[str, Any] | None:
    try:
        raw = sys.stdin.buffer.read(MAX_STDIN_BYTES + 1)
    except OSError:
        return None
    if not raw or len(raw) > MAX_STDIN_BYTES:
        return None
    try:
        parsed = json.loads(raw.decode("utf-8", errors="replace"))
    except (ValueError, UnicodeDecodeError):
        return None
    return parsed if isinstance(parsed, dict) else None


def detect_harness(payload: dict[str, Any]) -> str | None:
    if isinstance(payload.get("toolCall"), dict):
        return "antigravity"
    if isinstance(payload.get("tool_input"), dict):
        return "claude"
    return None


def emit(obj: dict[str, Any]) -> None:
    sys.stdout.write(json.dumps(obj, ensure_ascii=False))
    sys.stdout.flush()


def allow() -> None:
    emit({"decision": "allow"})


def deny(harness: str, reason: str) -> None:
    decision = "deny" if harness == "antigravity" else "block"
    emit({"decision": decision, "reason": reason})


def resolve_path(raw_path: str, cwd: str | None) -> Path | None:
    if not raw_path:
        return None
    expanded = os.path.expanduser(raw_path)
    p = Path(expanded)
    if not p.is_absolute() and cwd:
        p = Path(cwd) / p
    try:
        return p.resolve()
    except OSError:
        return p


def is_exempt_path(path: Path) -> bool:
    normalized = path.as_posix()
    if any(normalized.startswith(prefix) for prefix in EXEMPT_ABS_PREFIXES):
        return True

    try:
        home_prefix = Path.home().resolve().as_posix().rstrip("/")
    except (OSError, RuntimeError):
        home_prefix = os.path.expanduser("~").rstrip("/")

    if any(normalized.startswith(f"{home_prefix}/{d}/") for d in EXEMPT_HOME_DIRS):
        return True

    if path.suffix.lower() in BINARY_EXTENSIONS:
        return True

    custom = os.environ.get("CG_SHUNT_ALLOW_PATTERNS", "").strip()
    if custom:
        for pat in (p.strip() for p in custom.split(",") if p.strip()):
            if fnmatch.fnmatch(normalized, pat) or fnmatch.fnmatch(path.name, pat) or pat in normalized:
                return True

    return False


def is_binary_file(path: Path) -> bool:
    try:
        with path.open("rb") as fh:
            chunk = fh.read(1024)
        return b"\x00" in chunk
    except OSError:
        return True


def count_lines(path: Path) -> int:
    lines = 0
    last_byte = b""
    try:
        with path.open("rb") as fh:
            while True:
                chunk = fh.read(65536)
                if not chunk:
                    break
                lines += chunk.count(b"\n")
                last_byte = chunk[-1:]
    except OSError:
        return 0
    if last_byte and last_byte != b"\n":
        lines += 1
    return lines


def threshold_for(path: Path) -> int:
    if path.suffix.lower() in DOC_EXTENSIONS:
        return env_int("CG_SHUNT_DOC_MIN_LINES", DEFAULT_DOC_MIN_LINES)
    return env_int("CG_SHUNT_MIN_LINES", DEFAULT_MIN_LINES)


def has_codegraph(cwd: str | None, file_path: Path | None) -> bool:
    starts: list[Path] = []
    if file_path is not None:
        starts.append(file_path.parent)
    if cwd:
        starts.append(Path(cwd))

    seen: set[Path] = set()
    for start in starts:
        cur = start
        for _ in range(15):
            if cur in seen:
                break
            seen.add(cur)
            if (cur / ".codegraph").is_dir():
                return True
            if (cur / ".git").exists():
                break
            parent = cur.parent
            if parent == cur:
                break
            cur = parent
    return False


def build_redirect_reason(
    *,
    harness: str,
    summary: str,
    cwd: str | None,
    file_path: Path | None,
    source: str,
) -> str:
    cg = has_codegraph(cwd, file_path)
    slice_hint = "StartLine/EndLine" if harness == "antigravity" else "offset/limit"
    search_tool = "grep_search" if harness == "antigravity" else "Grep"

    if cg:
        alternatives = (
            f"Use codegraph_explore to locate symbols/call paths, delegate summarization to "
            f"subagent cg-investigator (model: flash), or read only the needed section with {slice_hint}."
        )
    else:
        alternatives = (
            f"Use {search_tool} to locate the relevant section, delegate summarization to "
            f"subagent cg-investigator (model: flash), or read only the needed section with {slice_hint}."
        )

    if source == "bash":
        alternatives += " (Piped filters like `grep`/`rg` or small `head -n`/`tail -n` slices are allowed.)"

    return f"[cg-shunt] {summary}. {alternatives}"


def run_hook(handler: Callable[[str, dict[str, Any], str | None], int]) -> int:
    """Shared bootstrap and fail-open wrapper for PreToolUse hooks."""
    try:
        if is_disabled():
            allow()
            return 0

        payload = read_stdin_json()
        if payload is None:
            allow()
            return 0

        harness = detect_harness(payload)
        if harness is None:
            allow()
            return 0

        cwd = payload.get("cwd") if isinstance(payload.get("cwd"), str) else None
        return handler(harness, payload, cwd)
    except Exception:  # noqa: BLE001 — fail open so a hook bug never blocks tool calls
        allow()
        return 0
