---
packet: 0
kind: checkpoint
title: Repository layer in every module (ADR 0007); the harness now checks layers and plan conformance
project: dev-hub
thread: plan-001-mvp
author: claude-code@dev-pc
created: 2026-12-17T13:00+07:00
refs:
  - docs/decisions/0007-every-module-has-a-repository-layer-rules-are-checked.md
  - docs/harness.md
  - plans/001-mvp-context-exchange/tasks.md
---

## Summary
The owner asked why the harness, the plan and the tech design did not catch the missing repository layer
and the pre-deploy UI/deploy findings. Root cause: the tech design was right (D2.1 named `repository.py` per
module) but the rule lived only in words; no check compared the code with the design, ticked tasks were not
compared with the files they named, the reviewer reviewed diffs rather than conformance, and S11 ignored
console errors. Fixed the harness first (checks that failed on the old code), then the code.

## Decisions
- Owner: standardise the repository layer ("chuẩn hóa lại tầng repository và đừng quên test lại") → ADR 0007.
- Agent (tasks.md §3): `write_or_conflict` / `commit_or_conflict` for integrity races (409, never 500);
  `PlannedFile.version` typed `int`; plan 001 route and tool grouping recorded as `Changed:` in tech-design.

## Done
- Harness: `scripts/checks/architecture_checks.py`, `scripts/checks/plan_checks.py`, tests in
  `scripts/checks/tests/`, steps in `scripts/check.py`; reviewer step 0 (conformance) and 5 (runtime); plan
  skill self-review (enforcement, runtime) and templates; `docs/workflow.md` self-review; rules server, web.
- Server: `repository.py` in activity, builds, identity, projects, runs; files `add_revision`; services free
  of statements; `/api/ready` through `Services.ping()`; two integration tests for the conflict paths.
- Docs: ADR 0007, `docs/architecture.md`, `server/CLAUDE.md`, `docs/harness.md` lesson.

## Evidence
- Verified: architecture check failed on the old code (109 problems, 5 modules without repository, SQL in an
  adapter) and the plan check failed on 7 unrecorded drifts; both pass now. `python scripts/check.py --full`
  GREEN (incl. 36+2 integration tests, contract snapshots unchanged); `DEVHUB_HTTP_PORT=8089 python
  scripts/e2e.py --down` GREEN (S1–S12); staging rebuilt on its existing data: ready, 0 console errors.
- Found and fixed during verification: inserts without a flush broke foreign-key order (integration tests
  caught it; SQLAlchemy orders inserts only through relationships).
- Not verified: the two new conflict tests also passed on the old code (they guard the refactor, they are not
  bug repros); production VPS.

## Next
Owner review; then the first VPS deploy (`deploy/CLAUDE.md`). See `docs/STATE.md`.

## Review (reviewer subagent, 2026-12-17)

No blockers. Fixed before commit:
- `write_or_conflict` / `commit_or_conflict` caught every `IntegrityError`; now only the expected SQLSTATE
  (unique 23505 by default, foreign key 23503 for folder delete) is a conflict, the violation is logged, any
  other is raised (a bug no longer looks like a retryable 409). Unit tests `tests/unit/test_db_conflicts.py`.
- Architecture check bypasses closed: package-form and relative imports, `models.X(...)`, session aliases,
  `connection()`, files in module sub-folders, adapters committing; `request.session` no longer flagged.
  `upload.py` now calls `Services.release_connection()`. 6 new check tests.
- Plan check: exact backticked tokens only, `[X]` counted, §3 cut at the next heading, short task rows fail.
- `server/CLAUDE.md` no longer claims every race is a 409 (create project, machine, member still 500).
- ADR 0007 and the server rule name both helpers; delete summary pluralises.
Evidence: `python scripts/check.py --full` GREEN (20 steps); `DEVHUB_HTTP_PORT=8089 python scripts/e2e.py
--down` GREEN S1–S12.
Open (owner): turn the other check-then-insert races into 409 too (changes response codes).
