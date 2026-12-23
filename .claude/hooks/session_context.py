"""SessionStart hook (startup, resume, clear, compact): print where the project stands.

Plain stdout becomes context. Prints docs/STATE.md, a short git summary, the newest journal entry
and warnings (STATE older than the last commit, uncommitted changes). Never fails the session: a
missing file or git error only drops that part.
"""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from hooklib import config, git, project_root, read_input, say  # noqa: E402

STATE = "docs/STATE.md"
JOURNAL = "docs/journal"
MAX_STATE_LINES = 60
MAX_STATUS_LINES = 15


def newest_journal(root: Path) -> str | None:
    """The entry written last: one not committed yet, else the one git added last, else the last name.

    The name's time is typed by hand and can be wrong (2026-12-17: an entry named 23:40 was older than one named
    22:27), so git's order decides when it can.
    """
    folder = root / JOURNAL
    names = {p.name for p in folder.glob("*.md")} if folder.is_dir() else set()
    if not names:
        return None
    pending = git(root, "ls-files", "--others", "--exclude-standard", "--", JOURNAL).splitlines()
    pending += git(root, "diff", "--cached", "--name-only", "--diff-filter=A", "--", JOURNAL).splitlines()
    uncommitted = sorted(name for name in (Path(line.strip()).name for line in pending) if name in names)
    if uncommitted:
        return f"{JOURNAL}/{uncommitted[-1]}"
    for line in git(root, "log", "--diff-filter=A", "--format=", "--name-only", "--", JOURNAL).splitlines():
        name = Path(line.strip()).name
        if name in names:
            return f"{JOURNAL}/{name}"
    return f"{JOURNAL}/{max(names)}"


def state_is_stale(head_time: str, state_time: str) -> bool:
    """True when the newest commit is newer than the newest commit that touched STATE.md."""
    try:
        return int(head_time) > int(state_time or 0)
    except ValueError:
        return False


def branch_warning(branch: str, names: dict) -> str | None:
    """`names`: `git` of `.claude/harness.json`. The rule itself is docs/workflow.md section 6."""
    work, release = names.get("work_branch"), names.get("release_branch")
    if not work or branch in ("", work):  # not configured, no repository, or detached HEAD: nothing to say
        return None
    if branch == release:
        return (f"On {release}: it waits for the owner's push. Run `git checkout {work}` before any commit; {release} changes "
                f"only by `python scripts/to_main.py`, which the agent runs once {work} is tested (docs/workflow.md section 6).")
    return (f"On branch {branch}: work is committed on {work} only (docs/workflow.md section 6). Tell the owner; merge {branch} "
            f"into {work} only when the owner asks, then continue on {work}.")


def build(root: Path, source: str) -> str:
    parts = ["# Session context (from .claude/hooks/session_context.py)"]
    if source == "compact":
        parts.append("Context was just compacted. Re-read the files STATE names under 'Now' and 'Next' "
                     "before you continue; do not rely on the summary for exact paths or decisions.")
    state_file = root / STATE
    if state_file.is_file():
        lines = state_file.read_text(encoding="utf-8").splitlines()[:MAX_STATE_LINES]
        parts += [f"## {STATE}", *lines]
    else:
        parts.append(f"## {STATE} is missing: the project state is unknown. Tell the owner.")

    current = git(root, "branch", "--show-current").strip()
    branch = current or "(no branch)"
    status = git(root, "status", "--short").splitlines()
    log = git(root, "log", "--oneline", "-5").splitlines()
    parts += ["## Git", f"Branch: {branch}. Uncommitted files: {len(status)}."]
    parts += status[:MAX_STATUS_LINES]
    if len(status) > MAX_STATUS_LINES:
        parts.append(f"... {len(status) - MAX_STATUS_LINES} more")
    if log:
        parts += ["Last commits:", *log]

    journal = newest_journal(root)
    parts += ["## Journal", f"Newest entry: {journal}" if journal else "No journal entry yet."]

    warnings = [w for w in [branch_warning(current, config(root, "git"))] if w]
    head_time = git(root, "log", "-1", "--format=%ct").strip()
    state_time = git(root, "log", "-1", "--format=%ct", "--", STATE).strip()
    if head_time and state_is_stale(head_time, state_time):
        warnings.append("Commits are newer than docs/STATE.md: the state may be outdated. Check git log "
                        "against STATE before trusting it, and run /checkpoint at the next step boundary.")
    if status:
        warnings.append("Uncommitted changes exist from an earlier session: review them (git diff) before "
                        "new work; never discard them without the owner.")
    if warnings:
        parts += ["## Warnings", *[f"- {w}" for w in warnings]]
    return "\n".join(parts)


def main() -> int:
    try:
        data = read_input()
    except ValueError:
        data = {}
    say(build(project_root(), str(data.get("source", "startup"))))
    return 0


if __name__ == "__main__":
    sys.exit(main())
