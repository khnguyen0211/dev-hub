"""Does a push to main change what production runs? (ADR 0018, plan 006 T11; used by .github/workflows/deploy.yml)

  python3 scripts/deploy_changes.py <running commit> <target commit>

Prints `deploy` or `skip` on the first line, then the reason. `skip` only when every file changed between the commit
the server answers and the target is outside what the VPS builds or reads (docs, plans, mockups, evals, the plugin,
contract snapshots, the harness, CI files, scripts other than scripts/prod/, Markdown guides). Anything unknown
(no running commit, not an ancestor, git fails) means `deploy`: deploying needlessly costs a short restart, skipping
wrongly leaves production behind. A manual run of the workflow skips this check (the VPS still skips a commit the
server already runs). Standard library only.
"""

from __future__ import annotations

import re
import subprocess
import sys
from collections.abc import Iterable, Sequence
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

# Paths the production images, compose files and VPS scripts never read. Everything else counts as runtime.
NOT_RUNTIME = re.compile(
    r"^(docs|plans|mockups|evals|test-output|clients|contracts|\.claude|\.github)/"
    r"|^scripts/(?!prod/)|^scripts/prod/tests/"
    r"|(^|/)CLAUDE\.md$"
    r"|^[^/]+\.md$"
    r"|^cspell\.json$"
)


def runtime_paths(paths: Iterable[str]) -> list[str]:
    """The changed paths that can change what production runs."""
    return [p for p in paths if p and not NOT_RUNTIME.search(p)]


def _git(*args: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run(["git", *args], cwd=ROOT, capture_output=True, text=True, encoding="utf-8", errors="replace")


def decide(running: str, target: str, git=_git) -> tuple[str, str]:  # type: ignore[no-untyped-def]
    """('deploy' | 'skip', reason). `git` is injectable for tests."""
    if not re.fullmatch(r"[0-9a-f]{7,40}", running or ""):
        return "deploy", f"the server answers no commit id ({running or 'none'})"
    if git("merge-base", "--is-ancestor", running, target).returncode != 0:
        return "deploy", f"the running commit {running} is not an ancestor of {target[:7]}"
    # --no-renames: a file moved out of server/ into docs/ must count as deleted from server/ (review).
    diff = git("diff", "--no-renames", "--name-only", running, target)
    if diff.returncode != 0:
        return "deploy", f"git diff {running}..{target[:7]} failed"
    changed = [line.strip() for line in diff.stdout.splitlines() if line.strip()]
    runtime = runtime_paths(changed)
    if runtime:
        shown = ", ".join(runtime[:10]) + (f" and {len(runtime) - 10} more" if len(runtime) > 10 else "")
        return "deploy", f"{len(runtime)} runtime file(s) changed since {running}: {shown}"
    return "skip", f"only non-runtime files changed since {running} ({len(changed)} file(s)); production keeps {running}"


def main(argv: Sequence[str] | None = None) -> int:
    args = list(sys.argv[1:] if argv is None else argv)
    if len(args) != 2:
        print("usage: deploy_changes.py <running commit> <target commit>", file=sys.stderr)
        return 2
    verdict, reason = decide(args[0].strip().lower(), args[1].strip().lower())
    print(verdict)
    print(reason)
    return 0


if __name__ == "__main__":
    sys.exit(main())
