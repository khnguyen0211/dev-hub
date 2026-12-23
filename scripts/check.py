"""The one check command of the project (Definition of Done, Stop hook).

  python scripts/check.py           fast: harness guardrails, hook tests, then the fast code steps (scripts/checks/code_checks.py)
  python scripts/check.py --full    fast + the slow code steps (what they need runs first: the project's CLAUDE.md)
  python scripts/check.py --changed only the steps that what is not released yet can break (`tests_by_path` in .claude/harness.json);
                                    with --full also the slow ones among them. In doubt everything runs
  python scripts/check.py --jobs 1  one step after another (default: three lanes, scripts/checks/lanes.py)

Exit code 0 = green. Each step prints PASS or FAIL with its problems.
"""
from __future__ import annotations

import argparse
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

from checks import changed_paths as cp  # noqa: E402
from checks import code_checks as cc  # noqa: E402
from checks.console import use_utf8_console  # noqa: E402
from checks import harness_checks as hc  # noqa: E402
from checks.harness_config import check_config, config  # noqa: E402
from checks.lanes import DEFAULT_JOBS, run_lanes  # noqa: E402
from checks import ledger_checks as lc  # noqa: E402


def _unittest(folder: Path, top: Path) -> list[str]:
    """Each test file in its own process, a few at a time: most of the time they wait for git."""
    def one(file: Path) -> list[str]:
        done = subprocess.run([sys.executable, "-m", "unittest", "discover", "-s", str(folder), "-t", str(top), "-p", file.name],
                              cwd=ROOT, capture_output=True, text=True, encoding="utf-8", errors="replace")
        # Python 3.12 and newer end with 5 when a file holds no test: such a file checks nothing.
        return [] if done.returncode == 0 else [f"{file.name}:\n{done.stderr.strip()[-3000:]}"]

    files = sorted(folder.glob("test_*.py"))
    with ThreadPoolExecutor(max_workers=4) as pool:
        return [problem for found in pool.map(one, files) for problem in found] if files else [f"no tests in {folder}"]


def run_hook_tests() -> list[str]:
    return _unittest(ROOT / ".claude" / "hooks" / "tests", ROOT / ".claude" / "hooks" / "tests")


def run_check_tests() -> list[str]:
    """Tests of the checks themselves (scripts/checks/tests), so a check that passes everything is caught."""
    return _unittest(ROOT / "scripts" / "checks" / "tests", ROOT / "scripts")


def harness_steps() -> list[tuple[str, callable]]:
    return [
        ("sizes (CLAUDE.md, STATE.md, code files)", lambda: hc.check_sizes(ROOT)),
        ("path rules", lambda: hc.check_rules(ROOT)[0]),
        ("skills and agents", lambda: hc.check_skills_and_agents(ROOT)),
        ("settings and hooks", lambda: hc.check_settings(ROOT) + hc.check_git_hook(ROOT)),
        ("plans and roadmap", lambda: hc.check_plans(ROOT)),
        ("decisions", lambda: hc.check_decisions(ROOT)),
        ("reviews and open points", lambda: lc.check_reviews(ROOT) + lc.check_open_points(ROOT)
         + lc.check_risky_paths(ROOT)),
        ("hook tests", run_hook_tests),
        ("check tests", run_check_tests),
    ]


# The project's own steps, each a (label, callable) pair: scripts/checks/code_checks.py.
CODE_STEPS: list[tuple[str, callable]] = cc.code_steps()
FULL_STEPS: list[tuple[str, callable]] = cc.full_steps()


def all_steps() -> list[tuple[str, callable]]:
    steps = harness_steps() + CODE_STEPS + FULL_STEPS
    labels = [label for label, _ in steps]
    return [*steps[:1], ("tests by path", lambda: cp.check_tests_by_path(ROOT, labels)), *steps[1:]]


def narrowed(steps: list[tuple[str, callable]], full: bool) -> tuple[list[tuple[str, callable]], list[str]]:
    """(the steps that the change needs, what to say at the end)."""
    paths = cp.changed(ROOT)
    needs = cp.release_needs(ROOT, paths)
    notes = [f"Not run here, and needed before the release: {', '.join(needs)}"] if needs else []
    # A project may open or run only what the change reaches; the complete run of it is a command of its own.
    why = cp.everything_because(ROOT, paths)
    own = cc.changed_steps(None if why else paths) if full and hasattr(cc, "changed_steps") else []
    if why:
        return steps + own, [f"Nothing was left out: {why}", *notes]
    out = cp.left_out(ROOT, [label for label, _ in steps], paths)
    if out:
        notes.insert(0, "Left out, nothing they read has changed: " + ", ".join(label for label, _ in steps if label in out))
    return [step for step in steps if step[0] not in out] + own, notes


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--full", action="store_true", help="also run the slow steps")
    parser.add_argument("--changed", action="store_true", help="only the steps that the change can break")
    parser.add_argument("--notes", action="store_true", help="show pending notes (rule globs with no folder yet)")
    parser.add_argument("--jobs", type=int, default=DEFAULT_JOBS, help=f"lanes at the same time (default {DEFAULT_JOBS})")
    args = parser.parse_args()
    use_utf8_console()

    if problems := check_config(ROOT):  # every other step reads it
        print("\n      - ".join(["FAIL  harness configuration", *problems]) + "\n\nRED: nothing else ran")
        return 1
    slow = {label for label, _ in FULL_STEPS}
    steps = [step for step in all_steps() if args.full or step[0] not in slow]
    steps, notes = narrowed(steps, args.full) if args.changed else (steps, [])
    failed = run_lanes(steps, args.jobs, config(ROOT)["lanes"])
    if args.full and not FULL_STEPS:
        print("NOTE  no full-level suites registered yet (scripts/checks/code_checks.py `full_steps`)")
    if args.notes:
        for note in hc.check_rules(ROOT)[1]:
            print(f"NOTE  {note}")
    for note in notes:
        print(f"NOTE  {note}")
    print(f"\n{'GREEN' if not failed else f'RED: {failed} step(s) failed'}")
    return 0 if not failed else 1


if __name__ == "__main__":
    sys.exit(main())
