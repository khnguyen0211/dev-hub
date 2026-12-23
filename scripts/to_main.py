"""The one way to bring tested work to the release branch (docs/workflow.md section 6). It asks what the checks cannot see, then merges.

  python scripts/to_main.py            refuses, or runs the fast-forward merge and stays on the release branch for the owner's push
  python scripts/to_main.py --look     only shows what stands in the way
  python scripts/to_main.py --tested   the complete tests that it asked for are green

The branches are `git` in `.claude/harness.json` (`develop` and `main` by default); with one branch for both there is nothing to
merge and this is the question before a push. It refuses when: the work is not on a clean work branch; the release branch has a
commit of its own; a commit touches a risky path and no row of `docs/reviews.md` covers it; a point of `docs/open-points.md` is
due; the change needs complete tests on this computer (section 4) and nobody said that they are green. It runs no test and never pushes.
"""

from __future__ import annotations

import argparse
import subprocess
import sys
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

from checks import changed_paths as cp  # noqa: E402
from checks import ledger_checks as lc  # noqa: E402
from checks.console import use_utf8_console  # noqa: E402
from checks.harness_config import branches, check_config  # noqa: E402


def git(root: Path, *args: str) -> tuple[int, str]:
    done = subprocess.run(["git", *args], cwd=root, capture_output=True, text=True, encoding="utf-8", errors="replace")
    return done.returncode, (done.stdout + done.stderr).strip()


def _own_commits(root: Path, work: str, release: str) -> list[str]:
    """A release branch, here or on the server as last fetched, that is not part of the work branch: no fast-forward."""
    if git(root, "rev-parse", "--verify", "--quiet", f"refs/heads/{release}")[0] != 0:
        return [f"there is no branch {release}"]
    there = [("refs/heads/", release), ("refs/remotes/", f"origin/{release}")]
    return [f"{name} has commits that {work} does not have: stop and ask the owner, never force" for folder, name in there
            if git(root, "rev-parse", "--verify", "--quiet", folder + name)[0] == 0
            and git(root, "merge-base", "--is-ancestor", folder + name, "HEAD")[0] != 0]


def obstacles(root: Path, today: date) -> list[str]:
    if broken := check_config(root):
        return broken
    work, release = branches(root)
    found = []
    branch = git(root, "branch", "--show-current")[1]
    if branch != work:
        return [f"the branch is {branch!r}, not {work}"]  # what follows would speak of another branch
    if git(root, "status", "--porcelain")[1]:
        found.append("the working tree is not clean")
    found += _own_commits(root, work, release)
    if broken := lc.check_reviews(root) + lc.check_open_points(root) + lc.check_risky_paths(root):
        return found + broken  # a register that cannot be read says nothing
    found += lc.reused_numbers(root, release)
    if commits := lc.unreviewed(root):
        found.append("not reviewed (run the `reviewer` agent, then add a row to docs/reviews.md; a row `waived` needs its "
                     "reason):\n      " + "\n      ".join(commits))
    if due := lc.due_now(root, today):
        found.append("open points due (docs/open-points.md: close them, or the owner accepts them):\n      " + "\n      ".join(due))
    return found


def merge(root: Path) -> int:
    work, release = branches(root)
    if work == release:
        print(f"{release} is ready. The owner pushes.")
        return 0
    for command in (("checkout", release), ("merge", "--ff-only", work)):
        code, output = git(root, *command)
        print(output)
        if code != 0:
            print(f"`git {' '.join(command)}` failed: stop and ask the owner, never force")
            git(root, "checkout", work)  # nobody continues to work on the release branch by accident
            return 1
    print(f"{release} holds {work}. The owner pushes; `git checkout {work}` before the next work.")
    return 0


def main(arguments: list[str] | None = None, root: Path = ROOT) -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--look", action="store_true", help="show what stands in the way, change nothing")
    parser.add_argument("--tested", action="store_true", help="the complete tests that this change needs were run on these commits and are green")
    args = parser.parse_args(arguments)
    use_utf8_console()
    found = obstacles(root, date.today())
    if not args.tested and not check_config(root) and (needs := cp.release_needs(root, cp.changed(root))):
        found.append("needs the complete tests on this computer; when they are green, say so with --tested:\n      " + "\n      ".join(needs))
    if waiting := lc.for_the_owner(root):
        print("Waits for the owner (name them in the report):\n      " + "\n      ".join(waiting))
    for item in found:
        print(f"  - {item}")
    if found or args.look:
        print("NOT READY" if found else "READY")
        return 1 if found else 0
    return merge(root)


if __name__ == "__main__":
    sys.exit(main())
