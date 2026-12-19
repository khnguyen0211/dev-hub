---
packet: 0
kind: checkpoint
title: Git flow simplified, all work on develop (ADR 0016)
project: dev-hub
thread: harness
created: 2026-12-19T16:23+07:00
refs:
  - docs/decisions/0016-one-working-branch-develop-main-takes-tested-develop.md
  - docs/workflow.md
---

## Summary
The owner dropped work branches: every plan, feature and fix is committed on `develop`; `main` takes `develop`
after dev and test, and a later CD starts on a push to `main`.

## Decisions
- Owner: ADR 0016 supersedes ADR 0009 ("develop -> là nơi develop mọi feature, mọi plan … không tạo branch mới").
- Agent (rule 4): `main` by `git merge --ff-only develop` only, when the owner asks, at a checkpoint with
  `check.py --full` and `e2e.py` green; an urgent fix with a half-done group on `develop` is a stop point
  (finish it, or `git revert` and restore); SessionStart warns when the branch is not `develop`.

## Done
- ADR 0016, ADR 0009 superseded, index; `CLAUDE.md` rule 12 and hook table; `docs/workflow.md` §6;
  `docs/harness.md` components; plan template `tasks.md`; plan 005 `tasks.md` §0 and T17;
  `.claude/hooks/session_context.py` `branch_warning` with a test; STATE.
- `develop` fast-forwarded to the plan 005 branch (which already held `main`); the merged branch deleted locally
  (it was never on origin).

## Evidence
- Verified: hook tests 41 OK; `python scripts/check.py` GREEN.

## Next
Plan 005 T9 on `develop`.

## Open questions
- The owner pushes `develop`.
