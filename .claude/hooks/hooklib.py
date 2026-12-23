"""Shared helpers for the Claude Code hooks: stdin input, project root, configuration, git, output.

Standard library only, so the hooks run before any project environment exists.
"""
from __future__ import annotations

import json
import os
import subprocess
import sys
from pathlib import Path


def read_input() -> dict:
    """The JSON object Claude Code sends on stdin. Raises on bad input (a guard must fail closed)."""
    raw = sys.stdin.read()
    data = json.loads(raw) if raw.strip() else {}
    if not isinstance(data, dict):
        raise ValueError("hook input is not a JSON object")
    return data


def project_root() -> Path:
    """The repository root: CLAUDE_PROJECT_DIR when set, else two levels above this file."""
    env = os.environ.get("CLAUDE_PROJECT_DIR")
    return Path(env) if env else Path(__file__).resolve().parents[2]


def config(root: Path, section: str) -> dict:
    """One section of `.claude/harness.json`, or {} when it is missing or broken: a hook still does what it can.
    scripts/check.py names the fault."""
    try:
        found = json.loads((root / ".claude" / "harness.json").read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}
    part = found.get(section) if isinstance(found, dict) else None
    return part if isinstance(part, dict) else {}


def git(root: Path, *args: str, timeout: int = 20) -> str:
    """Run git in the repository and return stdout; empty string when git fails or is missing."""
    try:
        done = subprocess.run(["git", "-C", str(root), *args], capture_output=True, text=True,
                              encoding="utf-8", errors="replace", timeout=timeout)
    except (OSError, subprocess.SubprocessError):
        return ""
    return done.stdout if done.returncode == 0 else ""


def emit(payload: dict) -> None:
    """Print a JSON answer for Claude Code."""
    sys.stdout.reconfigure(encoding="utf-8")
    print(json.dumps(payload, ensure_ascii=False))


def say(text: str) -> None:
    """Print plain text (SessionStart and PreCompact use stdout as context)."""
    sys.stdout.reconfigure(encoding="utf-8")
    print(text)
