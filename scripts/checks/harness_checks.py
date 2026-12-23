"""Guardrails of the harness: each function returns a list of problems (empty = pass).

They turn rules of CLAUDE.md, docs/workflow.md and docs/harness.md into checks a machine runs.
"""
from __future__ import annotations

import json
import os
import re
from pathlib import Path

from checks.plan_checks import check_plan_files, check_promises

PLAN_FILES = {"requirements.md", "tech-design.md", "tasks.md"}
PLAN_STATUSES = ("Draft", "Waiting for approval", "Approved", "In progress", "Waiting for owner check", "Done",
                 "Dropped")
CODE_SUFFIXES = {".py", ".ts", ".tsx", ".js", ".mjs", ".cjs", ".ps1", ".sh"}
SKIP_DIRS = {".git", "node_modules", ".venv", "dist", "build", "__pycache__", "mockups", "test-output", "data",
             "storybook-static", "playwright-report"}
MAX_CODE_LINES = 300
MAX_CLAUDE_MD = 200
MAX_STATE = 60
MAX_SKILL = 500


def frontmatter(text: str) -> dict[str, str] | None:
    """Top-level keys of a YAML front matter block (simple `key: value` and list keys)."""
    match = re.match(r"^---\n(.*?)\n---\n", text, re.DOTALL)
    if not match:
        return None
    keys: dict[str, str] = {}
    for line in match.group(1).splitlines():
        found = re.match(r"^([A-Za-z_-]+):\s*(.*)$", line)
        if found:
            keys[found.group(1)] = found.group(2).strip()
    return keys


def _lines(path: Path) -> int:
    return len(path.read_text(encoding="utf-8", errors="replace").splitlines())


# Files a tool writes (not hand-written code): no size limit. Listed by path so no file can opt out by itself.
GENERATED = {"web/src/api/api-types.ts"}


def _generated(path: Path, root: Path) -> bool:
    return path.relative_to(root).as_posix() in GENERATED


def _code_files(root: Path) -> list[Path]:
    """Code files below `root`. Skipped folders are never entered: walking node_modules took 25 s for nothing."""
    found = []
    for folder, folders, files in os.walk(root):
        folders[:] = [name for name in folders if name not in SKIP_DIRS]
        found += [Path(folder, name) for name in files if Path(name).suffix in CODE_SUFFIXES]
    return found


def check_sizes(root: Path) -> list[str]:
    problems = []
    if _lines(root / "CLAUDE.md") >= MAX_CLAUDE_MD:
        problems.append(f"CLAUDE.md has {_lines(root / 'CLAUDE.md')} lines (limit {MAX_CLAUDE_MD - 1})")
    state = root / "docs" / "STATE.md"
    if not state.is_file():
        problems.append("docs/STATE.md is missing")
    elif _lines(state) > MAX_STATE:
        problems.append(f"docs/STATE.md has {_lines(state)} lines (limit {MAX_STATE})")
    for path in _code_files(root):
        count = _lines(path)
        if count > MAX_CODE_LINES and not _generated(path, root):
            problems.append(f"{path.relative_to(root).as_posix()} has {count} lines (limit {MAX_CODE_LINES})")
    return problems


def check_rules(root: Path) -> tuple[list[str], list[str]]:
    """Problems, and notes for globs whose folder does not exist yet (pending, not a failure)."""
    problems, notes = [], []
    for rule in sorted((root / ".claude" / "rules").glob("*.md")):
        text = rule.read_text(encoding="utf-8")
        name = rule.relative_to(root).as_posix()
        if frontmatter(text) is None or "paths" not in frontmatter(text):
            problems.append(f"{name} has no `paths:` front matter (it would load in every session)")
            continue
        globs = re.findall(r'^\s+-\s+"([^"]+)"', text.split("---")[1], re.MULTILINE)
        if not globs:
            problems.append(f"{name}: `paths:` lists no quoted glob")
        for glob in globs:
            fixed = glob.split("*")[0].rstrip("/")
            if fixed and not (root / fixed).exists():
                notes.append(f"{name}: `{glob}` matches nothing yet ({fixed} does not exist)")
    return problems, notes


def check_skills_and_agents(root: Path) -> list[str]:
    problems = []
    for skill in sorted((root / ".claude" / "skills").glob("*/SKILL.md")):
        meta = frontmatter(skill.read_text(encoding="utf-8")) or {}
        folder = skill.parent.name
        if meta.get("name") != folder:
            problems.append(f"skill {folder}: front matter name is {meta.get('name')!r}")
        if not meta.get("description"):
            problems.append(f"skill {folder}: no description")
        if _lines(skill) >= MAX_SKILL:
            problems.append(f"skill {folder}: SKILL.md has {_lines(skill)} lines (limit {MAX_SKILL - 1})")
    for agent in sorted((root / ".claude" / "agents").glob("*.md")):
        meta = frontmatter(agent.read_text(encoding="utf-8")) or {}
        if meta.get("name") != agent.stem or not meta.get("description"):
            problems.append(f"agent {agent.stem}: needs name (= file name) and description")
    return problems


def check_settings(root: Path) -> list[str]:
    problems = []
    try:
        settings = json.loads((root / ".claude" / "settings.json").read_text(encoding="utf-8"))
    except (OSError, ValueError) as error:
        return [f".claude/settings.json: {error}"]
    for event, groups in settings.get("hooks", {}).items():
        for group in groups:
            for hook in group.get("hooks", []):
                for arg in hook.get("args", []):
                    if arg.startswith("${CLAUDE_PROJECT_DIR}/"):
                        target = root / arg.removeprefix("${CLAUDE_PROJECT_DIR}/")
                        if not target.is_file():
                            problems.append(f"settings.json {event}: {target.relative_to(root)} does not exist")
                if event == "PreToolUse" and hook.get("onFailure") != "block":
                    problems.append("settings.json PreToolUse: the guard must set onFailure \"block\" (fail closed)")
    return problems


def check_plans(root: Path) -> list[str]:
    problems = []
    roadmap = (root / "docs" / "roadmap.md").read_text(encoding="utf-8") if (root / "docs" / "roadmap.md").is_file() else ""
    for plan in sorted(p for p in (root / "plans").glob("*") if p.is_dir()):
        name = plan.name
        if not re.match(r"^\d{3}-[a-z0-9-]+$", name):
            problems.append(f"plans/{name}: name must be NNN-kebab-slug")
        files = {p.name for p in plan.iterdir() if p.is_file()}
        if files != PLAN_FILES:
            problems.append(f"plans/{name}: files {sorted(files)} must be exactly {sorted(PLAN_FILES)}")
            continue
        first = (plan / "requirements.md").read_text(encoding="utf-8").splitlines()[0:3]
        status = next((re.match(r"^\*\*Status:\*\*\s*([A-Za-z ]+?)\s*(—|$)", line) for line in first
                       if line.startswith("**Status:**")), None)
        if not status or status.group(1) not in PLAN_STATUSES:
            problems.append(f"plans/{name}: requirements.md needs `**Status:** <{' | '.join(PLAN_STATUSES)}> — …` at the top")
            continue
        row = re.search(rf"^\|\s*{name[:3]}\s*\|.*\|\s*([A-Za-z ]+?)\s*\|\s*$", roadmap, re.MULTILINE)
        if not row or row.group(1) != status.group(1):
            problems.append(f"plans/{name}: docs/roadmap.md plan table must show status {status.group(1)!r}")
        problems += check_plan_files(root, plan, status.group(1)) + check_promises(root, plan, status.group(1))
    return problems


def check_decisions(root: Path) -> list[str]:
    problems = []
    folder = root / "docs" / "decisions"
    index = (folder / "README.md").read_text(encoding="utf-8") if (folder / "README.md").is_file() else ""
    for adr in sorted(folder.glob("[0-9][0-9][0-9][0-9]-*.md")):
        text = adr.read_text(encoding="utf-8")
        if not re.search(r"^- Status: (Proposed|Accepted|Rejected|Superseded by \d{4})", text, re.MULTILINE):
            problems.append(f"docs/decisions/{adr.name}: needs a `- Status:` line")
        if f"({adr.name})" not in index:
            problems.append(f"docs/decisions/{adr.name}: missing from the index in docs/decisions/README.md")
    return problems
