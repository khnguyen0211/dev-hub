"""Naming check of scripts/check.py (plan 003, tech design D2.3 rule A8, AC-7).

ADR 0011: a user is the only subject of roles and tokens; a device is a label. No machine identity may stay in
code, contracts, UI or harness texts: no `machine_id`, `MachineTag`, `is_machine`, "Members (machines)". The word
survives only where it names a computer as a place ("the dev machine", "on this machine"), which is the allowed
phrase list below; a file that cannot avoid the word needs an entry in `ALLOWED_FILES` with its reason.

Reports while plan 003 replaces machines (T2–T12) and fails from T13 (`ENFORCE = True`).
"""

from __future__ import annotations

import re
from pathlib import Path

ENFORCE = False
SCOPES = ("server/app", "web/src", "clients/claude-code-plugin", "contracts", ".claude/rules", ".claude/skills",
          ".claude/agents")
SUFFIXES = {".py", ".ts", ".tsx", ".css", ".json", ".md"}
SKIPPED = ("web/src/api/api-types.ts",)  # generated from contracts/openapi.json, which is checked itself
SKIPPED_PARTS = ("node_modules", "__pycache__", ".venv", "/dist/")
WORD = re.compile(r"machine", re.IGNORECASE)
# A computer as a place in the workflow (docs/glossary.md "Where work happens"), never a subject of rights.
PLACE = re.compile(
    r"\b(dev|test|build|another|other|this|that|each|every|any|one|a|your|their|the user's|same|real|local|remote|"
    r"second|new|developer's|tester's)\s+machines?\b", re.IGNORECASE)
# path → reason, for a file that cannot avoid the word.
ALLOWED_FILES: dict[str, str] = {}


def check_text(rel: str, text: str) -> list[str]:
    if rel in ALLOWED_FILES:
        return []
    problems = []
    for number, line in enumerate(text.splitlines(), 1):
        if not WORD.search(line):
            continue
        rest = PLACE.sub("", line)
        if WORD.search(rest):
            problems.append(f"{rel}:{number} names a machine: use user or device (docs/glossary.md, ADR 0011)")
    return problems


def check_naming(root: Path) -> list[str]:
    problems: list[str] = []
    for scope in SCOPES:
        base = root / scope
        if not base.exists():
            continue
        for path in sorted(p for p in base.rglob("*") if p.is_file() and p.suffix in SUFFIXES):
            rel = path.relative_to(root).as_posix()
            if rel in SKIPPED or any(part in f"/{rel}" for part in SKIPPED_PARTS):
                continue
            problems += check_text(rel, path.read_text(encoding="utf-8", errors="replace"))
    return problems
