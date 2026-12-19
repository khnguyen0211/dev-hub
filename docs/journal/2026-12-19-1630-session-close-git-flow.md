---
packet: 0
kind: checkpoint
title: Session close, git flow ADR 0016 in force
project: dev-hub
thread: harness
created: 2026-12-19T16:30+07:00
refs:
  - docs/decisions/0016-one-working-branch-develop-main-takes-tested-develop.md
  - docs/workflow.md
  - docs/STATE.md
---

## Summary
End of the session that deployed plan 005 G1–G4 and T10, added T18 and simplified the git flow. The next session
starts on `develop` with plan 005 T9.

## Decisions
- Owner: ADR 0016. Every commit goes on `develop`; no branch is created; `main` changes only by
  `git merge --ff-only develop`, done by the agent when the owner asks, with `check.py --full` and `e2e.py` green and
  no task group half done; the owner pushes `develop` and `main`; a later CD starts on a push to `main`.

## Done
- STATE "Now" states the git flow with the release command; "Waiting" asks about the 12 old local branches.

## Evidence
- Verified: working tree clean before this entry; `develop` = `6146746` + this checkpoint; `main` (`c650089`) is an
  ancestor of `develop`, so the next release is a fast-forward; every old local branch is merged into `develop`
  (`git branch --no-merged develop` prints nothing); `python scripts/check.py` GREEN.
- Not verified: the SessionStart warning in a live session (hooks are off on this PC; unit test passes).

## Next
Plan 005 T9 (G5) on `develop`, then G6, then G7 (T18 before T16).

## Open questions
- Push `develop` (origin/develop is `66781b1`).
- Delete the 12 merged local branches with `git branch -d`?
- Continuous deploy (ADR 0012 option B) after plan 005: backlog or ADR?
