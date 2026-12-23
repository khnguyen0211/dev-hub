"""Guardrails of the harness: each function returns a list of problems (empty = pass).

They turn rules of CLAUDE.md, docs/workflow.md and docs/harness.md into checks a machine runs.
"""
from __future__ import annotations

import json
import os
import re
from pathlib import Path

from checks.harness_config import config, git, read, without_older
from checks.plan_checks import check_plan_files, check_promises

PLAN_FILES = {"requirements.md", "tech-design.md", "tasks.md"}
PLAN_STATUSES = ("Draft", "Waiting for approval", "Approved", "In progress", "Waiting for owner check", "Done",
                 "Dropped")
HOOKS = {"guard.py": "PreToolUse", "check_on_stop.py": "Stop", "session_context.py": "SessionStart", "pre_compact.py": "PreCompact"}
HOOK_MANAGERS = {"lefthook": ("lefthook.yml", "lefthook.yaml", ".lefthook.yml"), "pre-commit": (".pre-commit-config.yaml",)}
BUILD_FOLDERS = (".git", "node_modules", ".venv", "venv", "dist", "build", "target", "bin", "obj", "__pycache__", ".next")
MAX_CLAUDE_MD = 199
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
    return len(read(path).splitlines())


def git_top(root: Path) -> Path | None:
    """The top folder of the repository `root` is in, None outside of one."""
    code, top = git(root, "rev-parse", "--show-toplevel")
    return Path(top) if code == 0 else None


def _code_files(root: Path, code: dict) -> list[Path]:
    """The project's code files. Git says what belongs to it: what git ignores (build output, environments) is on this disk only, so a
    check that reads it is red here and green in a clone. `skip_folders` is for foreign code that is committed."""
    exit_code, listed = git(root, "ls-files", "-z", "--cached", "--others", "--exclude-standard")
    if exit_code == 0:
        names = [name for name in listed.split("\0") if name]
    else:  # no repository yet: walk, and never enter the usual build folders (walking node_modules took 25 s for nothing)
        names = []
        for folder, folders, files in os.walk(root):
            folders[:] = [name for name in folders if name not in (*code["skip_folders"], *BUILD_FOLDERS)]
            names += [Path(folder, name).relative_to(root).as_posix() for name in files]
    foreign = set(code["skip_folders"])
    return [root / name for name in names if Path(name).suffix in code["suffixes"] and not foreign & set(Path(name).parts[:-1])]


def check_sizes(root: Path) -> list[str]:
    code = config(root)["code"]
    problems = [] if (root / "docs" / "STATE.md").is_file() else ["docs/STATE.md is missing"]
    return problems + [f"{name} has {count} lines (limit {limit})" for name, (count, limit) in too_large(root, code).items()]


def too_large(root: Path, code: dict) -> dict[str, tuple[int, int]]:
    """File → (its lines, its limit), for the files above it."""
    # `generated`: files a tool writes, listed by path so that no file can opt out by itself.
    # `known_large`: what was too large when the limit came; it may not grow past that size.
    limits = {root / "CLAUDE.md": MAX_CLAUDE_MD, root / "docs" / "STATE.md": MAX_STATE}
    limits |= {path: code["max_lines"] for path in _code_files(root, code)}
    found = {}
    for path, limit in limits.items():
        name = path.relative_to(root).as_posix()
        limit = code.get("known_large", {}).get(name, limit)
        if name not in code["generated"] and path.is_file() and (count := _lines(path)) > limit:
            found[name] = (count, limit)
    return found


def check_rules(root: Path) -> tuple[list[str], list[str]]:
    """Problems, and notes for globs whose folder does not exist yet (pending, not a failure)."""
    problems, notes = [], []
    for rule in sorted((root / ".claude" / "rules").glob("*.md")):
        text = read(rule)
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
    return without_older(root, problems), notes


def check_skills_and_agents(root: Path) -> list[str]:
    problems = []
    for skill in sorted((root / ".claude" / "skills").glob("*/SKILL.md")):
        meta = frontmatter(read(skill)) or {}
        folder, name = skill.parent.name, skill.relative_to(root).as_posix()
        if meta.get("name") != folder:
            problems.append(f"{name}: front matter name is {meta.get('name')!r}, not {folder!r}")
        if not meta.get("description"):
            problems.append(f"{name}: no description")
        if _lines(skill) >= MAX_SKILL:
            problems.append(f"{name} has {_lines(skill)} lines (limit {MAX_SKILL - 1})")
    for agent in sorted((root / ".claude" / "agents").glob("*.md")):
        meta = frontmatter(read(agent)) or {}
        if meta.get("name") != agent.stem or not meta.get("description"):
            problems.append(f"{agent.relative_to(root).as_posix()}: needs name (= file name) and description")
    return without_older(root, problems)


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
                if event == "PreToolUse" and "guard.py" in json.dumps(hook) and hook.get("onFailure") != "block":
                    problems.append("settings.json PreToolUse: the guard must set onFailure \"block\" (fail closed)")
    # A project that kept its own settings.json has the hook files and no hook: nothing guards, and nothing says so.
    for script, event in HOOKS.items():
        wired = json.dumps(settings.get("hooks", {}).get(event, []))
        if (root / ".claude" / "hooks" / script).is_file() and script not in wired:
            problems.append(f"settings.json {event}: does not run .claude/hooks/{script}")
    return problems


def _runs_our_hook(root: Path, active: Path) -> bool:
    """`active` is what git runs. A hook manager puts its own runner there; then what counts is the file that this runner reads."""
    if active.resolve() == (root / ".githooks" / "pre-push").resolve():
        return True
    runner, sources = read(active), [active]
    if active.parent.name == "_":  # husky
        sources.append(active.parent.parent / active.name)
    sources += [root / name for manager, names in HOOK_MANAGERS.items() if manager in runner for name in names]
    return any(".githooks/pre-push" in line for path in sources if path.is_file() for line in read(path).splitlines()
               if not line.lstrip().startswith("#"))


def check_git_hook(root: Path) -> list[str]:
    """`.githooks/pre-push` works only when git is told to use it: a new clone, or a project with its own hooks folder, is not.
    CI pushes nothing and is not asked."""
    if os.environ.get("CI") or not (root / ".githooks" / "pre-push").is_file() or (top := git_top(root)) is None:
        return []
    if not top.samefile(root):
        return [f".githooks/pre-push: git works from {top}, so neither this hook nor the gate holds for a folder below it"]
    active = root / git(root, "rev-parse", "--git-path", "hooks/pre-push")[1]
    if active.is_file() and _runs_our_hook(root, active):
        return []
    return ["git does not run .githooks/pre-push, so an agent can push: `git config core.hooksPath .githooks`, or call it from the "
            f"project's own {active.relative_to(root) if active.is_relative_to(root) else active}"]


def check_plans(root: Path) -> list[str]:
    problems = []
    roadmap = read(root / "docs" / "roadmap.md") if (root / "docs" / "roadmap.md").is_file() else ""
    older = config(root).get("older_files", [])
    for plan in sorted(p for p in (root / "plans").glob("*") if p.is_dir() and f"plans/{p.name}" not in older):
        name = plan.name
        if not re.match(r"^\d{3}-[a-z0-9-]+$", name):
            problems.append(f"plans/{name}: name must be NNN-kebab-slug")
            continue
        files = {p.name for p in plan.iterdir() if p.is_file()}
        if files != PLAN_FILES:
            problems.append(f"plans/{name}: files {sorted(files)} must be exactly {sorted(PLAN_FILES)}")
            continue
        first = read(plan / "requirements.md").splitlines()[0:3]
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
    index = read(folder / "README.md") if (folder / "README.md").is_file() else ""
    for adr in sorted(folder.glob("[0-9][0-9][0-9][0-9]-*.md")):
        text = read(adr)
        if not re.search(r"^- Status: (Proposed|Accepted|Rejected|Superseded by \d{4})", text, re.MULTILINE):
            problems.append(f"docs/decisions/{adr.name}: needs a `- Status:` line")
        if f"({adr.name})" not in index:
            problems.append(f"docs/decisions/{adr.name}: missing from the index in docs/decisions/README.md")
    return without_older(root, problems)
