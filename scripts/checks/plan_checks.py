"""Plan conformance: the code of a done task is where its plan says, or the difference is written down.

Plan 001 ticked tasks whose files never existed (T7 named `routes/{builds,runs,activity,overview}.py`) and
nothing noticed; the design drifted silently. For every plan that is being or has been implemented, each
path in the Files column of a ticked task (`[x]`) must exist, unless that path is named in the plan's
"Decided during implementation" section of tasks.md or in a `Changed:` note (to the next blank line) of
tech-design.md.
A path followed by `(deleted)` must not exist. Globs (`*`) are not checked; `{a,b}` is expanded.
"""

from __future__ import annotations

import re
from pathlib import Path

CHECKED_STATUSES = ("In progress", "Waiting for owner check", "Done")


def expand(path: str) -> list[str]:
    """`a/{b,c}.py` → [`a/b.py`, `a/c.py`] (one brace group at a time, nested groups too)."""
    match = re.search(r"\{([^{}]*)\}", path)
    if not match:
        return [path]
    return [p for option in match.group(1).split(",") for p in expand(path[:match.start()] + option + path[match.end():])]


def _exists(root: Path, path: str, task_files: list[str]) -> bool:
    """A path is from the repository root, or relative to the folder of the task's first path
    (`web/**` then `src/styles`; `server/app/x.py` then `routes.tsx`)."""
    if (root / path).exists():
        return True
    first = task_files[0] if task_files else ""
    base = first.split("*")[0].rstrip("/") if "*" in first else first.rsplit("/", 1)[0] if "/" in first else ""
    return bool(base) and (root / base / path).exists()


def recorded(plan: Path) -> set[str]:
    """Backticked tokens where a deviation counts as written down: tasks.md §3 (up to the next heading) and
    every `Changed:` note (to the next blank line) of tech-design.md. A path counts when its full path or its
    file name is one of these tokens exactly."""
    tasks = (plan / "tasks.md").read_text(encoding="utf-8")
    decided = re.search(r"^## 3\..*?(?=^## |\Z)", tasks, re.DOTALL | re.MULTILINE)
    design = (plan / "tech-design.md").read_text(encoding="utf-8")
    changed = re.findall(r"Changed:.*?(?:\n\s*\n|\Z)", design, re.DOTALL)
    text = (decided.group(0) if decided else "") + "\n".join(changed)
    return {p for span in re.findall(r"`([^`]+)`", text) for p in expand(span)}


def check_plan_files(root: Path, plan: Path, status: str) -> list[str]:
    if status not in CHECKED_STATUSES:
        return []
    written = recorded(plan)
    problems = []
    for line in (plan / "tasks.md").read_text(encoding="utf-8").splitlines():
        cells = [c.strip() for c in line.strip().strip("|").split("|")]
        if not re.match(r"^T\d+$", cells[0]):
            continue
        if len(cells) < 7:
            problems.append(f"plans/{plan.name} {cells[0]}: the task row needs the 7 columns of the template")
            continue
        if "[x]" not in cells[5].lower():
            continue
        task_files = [p for span in re.findall(r"`([^`]+)`", cells[2]) for p in expand(span)]
        # `path` (deleted): the task removes the file, so it must be gone (plan 003 removed the machines code).
        deleted = {p for span in re.findall(r"`([^`]+)`\s*\(deleted\)", cells[2]) for p in expand(span)}
        for path in task_files:
            if "*" in path or " " in path:
                continue
            if path in deleted:
                if (root / path).exists():
                    problems.append(f"plans/{plan.name} {cells[0]}: `{path}` is marked deleted but still exists")
                continue
            if not _exists(root, path, task_files) and path not in written and path.split("/")[-1] not in written:
                problems.append(f"plans/{plan.name} {cells[0]}: `{path}` does not exist; build it or record the "
                                "change in tasks.md §3 or a `Changed:` note of tech-design.md (in backticks)")
    return problems
