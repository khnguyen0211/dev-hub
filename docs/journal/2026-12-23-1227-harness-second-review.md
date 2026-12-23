---
packet: 0
kind: review
title: Second review of the harness, no blocker, what to fix and how to make it generic
project: dev-hub
thread: harness-escapes
author: agent @ dev-pc
created: 2026-12-23T12:27+07:00
date: 2026-12-23 12:27
refs:
  - docs/decisions/0028-every-risky-change-is-attacked-before-main-and-known-gaps-have-one-register.md
  - docs/harness.md
---

## Summary
The review the entry before calls lost did finish. `reviewer` on `1974d58..88bcea9`: no blocker, both earlier blockers fixed, 9 to fix, 5 small ones, and
a list of what is tied to this project. "Shown" is what the reviewer ran in scratch repositories. The author has not checked the findings yet.

## Decisions
None.

## Done
Nothing is fixed yet.

## Evidence
Defects, to fix:

1. `.claude/harness.json` "this gate" names `guard.py` but not `guard_rules.py`, `.claude/settings.json`, `check.py`, `plan_checks.py`, `contract_checks.py` (read).
2. `docs/STATE.md`, `docs/harness.md` section 1 and ADR 0021 (index) still tell the merge without the gate; the hook test passes with the old text (read).
3. `reviewer.md` reads the plan before the attack, which its part one warns of (read).
4. `to_main.py`: a diverged `main` is READY in `--look`; the real run fails and stays on `main` (shown).
5. `check_promises`: any existing file counts as proof; a test title with spaces never does (shown).
6. Journal parser: one-line "Verified: x. Not verified: y", indented or numbered items, no colon, "Not run:" pass unseen (shown).
7. The number of a closed point can be used again below `Next number` (shown).
8. `to_main.py`: a register row with too few cells ends in an IndexError (shown).
9. Tests: 28 of 45 deliberate errors survive. `to_main.main()` has no test; also the branch check, the form checks, a failed `git log`, the last
   `whole` row, `design` rows, proofs at `Done`, the web exception, the end of a call's arguments (shown).
10. Small: brackets inside strings, template literals and `GET<T>(` in `calls()`; a cap without `limit`; `int` of a bad plan name, `None:` under a
    bad table; a branch named `docs/x`; the template names the wrong check file.

Generality:

- Tied without need: branch names and "never push" (`to_main.py`, `session_context.py`, `pre-push`, plan template); file suffixes and folders
  (`harness_checks.py`, `check_on_stop.py`); lane names; Vietnamese, MCP, Postgres, Docker in skills, `docs/workflow.md`, `docs/conventions.md`.
- `docs/harness.md` section 7 leaves out `settings.json`, `extract_transcript.py`, `context-packet.md`, `decisions/README.md`, `roadmap.md`.
- Pull requests: a squash or a merge commit undoes the coverage by hash; numbers and registers with one writer conflict. A team uses the
  approval of the pull request and its tracker instead.
- Lenses to add or widen: surroundings (install, upgrade, downgrade, rights, versions); cut off in the middle; resources over time (memory, wear,
  clocks); a wrong result that looks right (units, time zones, late data); callers you cannot see; who cannot use it; who can change
  what we ship. One line: choose the three lenses that weigh most for this kind of product, and say why.
- Too much: 14 of the last 17 commits are risky, so the path list no longer tells them apart; the git rule stands in five places; a small project needs
  only `open-points.md`; a one-page plan should be possible.
- Not verified: none.

## Next
1. Check each finding, then fix 1 to 10 with a test each. Say in the report which ones are left out and why.
2. Make it generic: git flow, languages and folders to `.claude/harness.json`; the lenses as above, short, with the rule when to stop (entry before, "Next" 2);
   narrow the risky paths; a small set and a full set in `docs/harness.md` section 7; one place for the git rule.
3. Replay the changed lenses on `be19676` and `cfd7a7f`; results into `docs/escapes.md`.
4. Rows in `docs/reviews.md` (this review is a `change` row), `check.py --full`, `DEVHUB_HTTP_PORT=8090 python -X utf8 scripts/e2e.py --down`, `python scripts/to_main.py`.

## Open questions
- Plan 010 for OP-9 to OP-11 before the next push, or make the repository private?
