"""The harness in an empty repository: exported, checked green there, and its gate refuses and lets through (docs/harness.md section 7).

A step of `check.py --full`: it runs every shared test a second time, in the other repository, so it takes too long for each change.
It works in a temporary folder and leaves nothing behind.
"""

from __future__ import annotations

import json
import subprocess
import sys
import tempfile
from pathlib import Path


class Failed(Exception):
    """What went wrong there, with the end of its output."""


def _run(root: Path, *args: str, expect: int = 0) -> str:
    done = subprocess.run([*args], cwd=root, capture_output=True, text=True, encoding="utf-8", errors="replace")
    if done.returncode != expect:
        raise Failed(f"`{' '.join(args[-3:])}` ended with {done.returncode}, not {expect}:\n{(done.stdout + done.stderr)[-3000:]}")
    return done.stdout.strip()


def _git(root: Path, *args: str) -> str:
    return _run(root, "git", "-c", "user.name=t", "-c", "user.email=t@example.com", "-c", "commit.gpgsign=false", *args)


def _review_row(root: Path, covers: str, kind: str) -> None:
    with (root / "docs" / "reviews.md").open("a", encoding="utf-8", newline="\n") as reviews:
        reviews.write(f"| 2026-01-01 | `{covers}` | {kind} | r | nothing |\n")


def _rehearse(root: Path) -> None:
    config = root / ".claude" / "harness.json"
    settings = json.loads(config.read_text(encoding="utf-8"))
    settings["risky"] = {"data": ["src/store/"], **settings["risky"]}
    config.write_text(json.dumps(settings), encoding="utf-8")
    store = root / "src" / "store" / "a.py"
    store.parent.mkdir(parents=True)
    store.write_text("A = 1\n", encoding="utf-8")
    _git(root, "init", "-qb", "develop")
    _git(root, "config", "core.hooksPath", ".githooks")
    _git(root, "add", "-A")
    _git(root, "add", "--chmod=+x", ".githooks/pre-push")
    _git(root, "commit", "-qm", "feat: start")
    _git(root, "branch", "main")
    first = _git(root, "rev-parse", "--short", "HEAD")
    _run(root, sys.executable, "scripts/check.py")

    store.write_text("A = 2\n", encoding="utf-8")
    _review_row(root, first, "whole")
    _git(root, "commit", "-qam", "fix: store")
    second = _git(root, "rev-parse", "--short", "HEAD")
    if "fix: store" not in _run(root, sys.executable, "scripts/to_main.py", expect=1):
        raise Failed("the gate refused, but did not name the risky commit without a review")
    _review_row(root, f"{first}..{second}", "change")
    _git(root, "commit", "-qam", "docs: review")
    _run(root, sys.executable, "scripts/to_main.py")
    if _git(root, "rev-parse", "main") != _git(root, "rev-parse", "develop"):
        raise Failed("the gate said yes and main does not hold develop")


def check_rehearsal() -> list[str]:
    from harness_export import export

    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as folder:
        export(Path(folder), "sample-project")
        try:
            _rehearse(Path(folder))
        except Failed as problem:
            return [str(problem)]
    return []
