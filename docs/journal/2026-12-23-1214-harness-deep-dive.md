---
packet: 0
kind: checkpoint
title: Harness deep dive, why 20 defects got through and what stops them now
project: dev-hub
thread: harness-escapes
author: agent @ dev-pc
created: 2026-12-23T12:14+07:00
date: 2026-12-23 12:14
refs:
  - docs/escapes.md
  - docs/decisions/0028-every-risky-change-is-attacked-before-main-and-known-gaps-have-one-register.md
  - docs/open-points.md
  - docs/reviews.md
  - docs/harness.md
---

## Summary
The owner asked why a good enough harness let I1 to I20 through, and to improve it so that other projects can reuse it. Each issue was traced
to its commit and to the gate that should have seen it. Seven classes of cause came out (`docs/escapes.md`), with one behind them: nobody
who had not written it was ever asked to break it. The gates are built and committed on `develop`; the second review and the merge are open.

## Decisions
- Owner: investigate and enhance, flexible, reusable elsewhere.
- Agent: ADR 0028. Review by risk, not by size; `reviewer` attacks first, then compares; one register for known gaps.
- Agent: the product defects found on the way are not fixed here; they are OP-1 to OP-5 and OP-9 to OP-11.

## Done
- Skill `.claude/skills/attack/`, `.claude/agents/reviewer.md` in two parts, `.claude/harness.json` (risky paths).
- `scripts/to_main.py`, `scripts/checks/ledger_checks.py`, `scripts/checks/contract_checks.py`, promises in `scripts/checks/plan_checks.py`, with tests.
- Test bar in `docs/conventions.md`, risk table in `docs/workflow.md`, reuse guide in `docs/harness.md` section 7.

## Evidence
- Blind replays on old commits, one run each: the old review method missed I2 and I3, the finished `reviewer` has both as blockers.
- `contract_checks.py` on `13f6b32` finds the cut lists and the four web calls of I16; on today's code only `search` (OP-1).
- First review of this change: 17 findings, 2 blockers, all worked on. `python scripts/check.py` GREEN after that. An empty repository with the copied
  harness: `check.py` GREEN, the gate refused a risky commit and merged after its review row.
- Shown on the test database: OP-1, OP-2, OP-3, OP-9, the server half of OP-10.
- Not verified: none.
- Still to do before `main`, so not a gap yet: the fixes of the first review were read by nobody else; `check.py --full` and `e2e.py` did not run on this commit.

## Next
1. `reviewer` on `1974d58..<harness commit>`: are the two blockers (risky paths, old way to `main` in the hook and the workflow) and the other 15 findings
   really fixed? No database for it while `check.py --full` runs.
2. Fix, commit, add the `change` row to `docs/reviews.md` (and a `waived` row for small fixes with tests).
3. `python scripts/check.py --full`, `DEVHUB_HTTP_PORT=8090 python -X utf8 scripts/e2e.py --down`, then `python scripts/to_main.py`. The owner pushes.
4. Ask the owner about OP-9 and OP-10 first, then the others; a small plan 010 for them would be the first to use the new gates.

## Open questions
- The repository is public: a push publishes `docs/open-points.md`, with OP-9 to OP-11 not fixed. Fix them first, or accept?
- Should CI run the gate too? A push to `main` deploys, so it is the owner's call.
