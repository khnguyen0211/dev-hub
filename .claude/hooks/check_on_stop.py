"""Stop hook: keep the work verified and the state current.

1. Code changed (uncommitted) → run `python scripts/check.py --changed`; red → block the stop once with the
   failing output, so Claude fixes it or tells the owner why not.
2. Otherwise, commits newer than docs/STATE.md → block once with a reminder to /checkpoint.
`stop_hook_active` (set when Claude is already continuing because of this hook) always allows the
stop, so the hook never loops.
"""
from __future__ import annotations

import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from hooklib import config, emit, git, project_root, read_input  # noqa: E402

CHECK_TIMEOUT = 280
TAIL_LINES = 40


def changed_paths(porcelain: str) -> list[str]:
    """Paths from `git status --porcelain` (renames give the new path)."""
    paths = []
    for line in porcelain.splitlines():
        if len(line) > 3:
            paths.append(line[3:].split(" -> ")[-1].strip().strip('"'))
    return paths


def code_changed(paths: list[str], code: dict) -> bool:
    """`code` of `.claude/harness.json`: its folders and suffixes. Without it every change counts, so nothing goes unchecked."""
    if not code:
        return bool(paths)
    folders, suffixes = tuple(code.get("folders", [])), (*code.get("suffixes", []), *code.get("config_suffixes", []))
    return any(p.startswith(folders) or p.endswith(suffixes) for p in paths)


def decide(stop_hook_active: bool, code_has_changed: bool, run_checks, state_stale: bool) -> str | None:
    """The reason to block the stop, or None to let Claude stop."""
    if stop_hook_active:
        return None
    if code_has_changed:
        ok, output = run_checks()
        if not ok:
            tail = "\n".join(output.splitlines()[-TAIL_LINES:])
            return ("Stop check: `python scripts/check.py --changed` is red after your changes. Fix it before you stop, "
                    "or tell the owner exactly what fails and why you leave it.\n" + tail)
    if state_stale:
        return ("Stop check: there are commits newer than docs/STATE.md. If a step just ended, run /checkpoint. "
                "If not, say in your answer that the state will be updated at the next step boundary.")
    return None


def check_command(check: Path) -> list[str]:
    """A project that keeps a check.py of its own may not know `--changed`."""
    known = check.is_file() and "--changed" in check.read_text(encoding="utf-8", errors="replace")
    return [sys.executable, str(check), *(["--changed"] if known else [])]


def run_checks(root: Path):
    try:
        done = subprocess.run(check_command(root / "scripts" / "check.py"), cwd=root, capture_output=True,
                              text=True, encoding="utf-8", errors="replace", timeout=CHECK_TIMEOUT)
    except subprocess.TimeoutExpired:
        return False, f"check.py did not finish within {CHECK_TIMEOUT} s"
    return done.returncode == 0, done.stdout + done.stderr


def main() -> int:
    data = read_input()
    root = project_root()
    if not git(root, "rev-parse", "--git-dir").strip():
        return 0
    paths = changed_paths(git(root, "status", "--porcelain"))
    head_time = git(root, "log", "-1", "--format=%ct").strip()
    state_time = git(root, "log", "-1", "--format=%ct", "--", "docs/STATE.md").strip()
    stale = bool(head_time) and int(head_time) > int(state_time or 0)
    reason = decide(bool(data.get("stop_hook_active")), code_changed(paths, config(root, "code")), lambda: run_checks(root), stale)
    if reason:
        emit({"decision": "block", "reason": reason})
    return 0


if __name__ == "__main__":
    sys.exit(main())
