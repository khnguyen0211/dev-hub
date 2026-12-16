"""The one check command of dev-hub (Definition of Done, Stop hook).

  python scripts/check.py           fast: harness guardrails + hook tests (+ code lint/unit once code exists)
  python scripts/check.py --full    fast + integration, contract and e2e suites (registered by plan 001)

Exit code 0 = green. Each step prints PASS or FAIL with its problems.
"""
from __future__ import annotations

import argparse
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

from checks import harness_checks as hc  # noqa: E402


def run_hook_tests() -> list[str]:
    done = subprocess.run([sys.executable, "-m", "unittest", "discover", "-s", str(ROOT / ".claude" / "hooks" / "tests"),
                           "-p", "test_*.py"], cwd=ROOT, capture_output=True, text=True, encoding="utf-8",
                          errors="replace")
    return [] if done.returncode == 0 else [done.stderr.strip()[-3000:]]


def harness_steps() -> list[tuple[str, callable]]:
    return [
        ("sizes (CLAUDE.md, STATE.md, code files)", lambda: hc.check_sizes(ROOT)),
        ("path rules", lambda: hc.check_rules(ROOT)[0]),
        ("skills and agents", lambda: hc.check_skills_and_agents(ROOT)),
        ("settings and hooks", lambda: hc.check_settings(ROOT)),
        ("plans and roadmap", lambda: hc.check_plans(ROOT)),
        ("decisions", lambda: hc.check_decisions(ROOT)),
        ("hook tests", run_hook_tests),
    ]


# Plan 001 registers the code steps here (server lint/types/unit; web lint/types/unit) and FULL_STEPS
# (integration against Postgres, contract snapshots, e2e). Each is a (label, callable) pair.
CODE_STEPS: list[tuple[str, callable]] = []
FULL_STEPS: list[tuple[str, callable]] = []


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--full", action="store_true", help="also run integration, contract and e2e suites")
    parser.add_argument("--notes", action="store_true", help="show pending notes (rule globs with no folder yet)")
    args = parser.parse_args()
    sys.stdout.reconfigure(encoding="utf-8")

    steps = harness_steps() + CODE_STEPS + (FULL_STEPS if args.full else [])
    failed = 0
    for label, step in steps:
        problems = step()
        print(f"{'PASS' if not problems else 'FAIL'}  {label}")
        for problem in problems:
            print(f"      - {problem}")
        failed += bool(problems)
    if args.full and not FULL_STEPS:
        print("NOTE  no full-level suites registered yet (plan 001 adds them)")
    if args.notes:
        for note in hc.check_rules(ROOT)[1]:
            print(f"NOTE  {note}")
    print(f"\n{'GREEN' if not failed else f'RED: {failed} step(s) failed'}")
    return 0 if not failed else 1


if __name__ == "__main__":
    sys.exit(main())
