"""The one way to bring `develop` into `main` (ADR 0016, 0021, 0028). It asks what the checks cannot see, then merges.

  python scripts/to_main.py            refuses, or runs the fast-forward merge and stays on main for the owner's push
  python scripts/to_main.py --look     only shows what stands in the way

It refuses when: the work is not on a clean `develop`; a commit touches a risky path (`.claude/harness.json`) and no
row of `docs/reviews.md` covers it; a point of `docs/open-points.md` is due. The tests are not run here: `check.py --full`
and `e2e.py` are green before (docs/workflow.md section 6). It never pushes.
"""

from __future__ import annotations

import argparse
import subprocess
import sys
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

from checks import ledger_checks as lc  # noqa: E402
from checks.console import use_utf8_console  # noqa: E402


def git(root: Path, *args: str) -> tuple[int, str]:
    done = subprocess.run(["git", *args], cwd=root, capture_output=True, text=True, encoding="utf-8", errors="replace")
    return done.returncode, (done.stdout + done.stderr).strip()


def obstacles(root: Path, today: date) -> list[str]:
    found = []
    branch = git(root, "branch", "--show-current")[1]
    if branch != "develop":
        found.append(f"the branch is {branch!r}, not develop")
    if git(root, "status", "--porcelain")[1]:
        found.append("the working tree is not clean")
    found += lc.check_reviews(root) + lc.check_open_points(root) + lc.check_risky_paths(root)
    if found and any("docs/" in item for item in found):
        return found  # a register that cannot be read says nothing
    if commits := lc.unreviewed(root):
        found.append("not reviewed (run the `reviewer` agent, then add a row to docs/reviews.md; a row `waived` needs its "
                     "reason):\n      " + "\n      ".join(commits))
    if due := lc.due_now(root, today):
        found.append("open points due (docs/open-points.md: close them, or the owner accepts them):\n      " + "\n      ".join(due))
    return found


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--look", action="store_true", help="show what stands in the way, change nothing")
    args = parser.parse_args()
    use_utf8_console()
    found = obstacles(ROOT, date.today())
    if waiting := lc.for_the_owner(ROOT):
        print("Waits for the owner (name them in the report):\n      " + "\n      ".join(waiting))
    for item in found:
        print(f"  - {item}")
    if found or args.look:
        print("NOT READY" if found else "READY")
        return 1 if found else 0
    for command in (("checkout", "main"), ("merge", "--ff-only", "develop")):
        code, output = git(ROOT, *command)
        print(output)
        if code != 0:
            print(f"`git {' '.join(command)}` failed: stop and ask the owner, never force")
            return 1
    print("main holds develop. The owner pushes; `git checkout develop` before the next work.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
