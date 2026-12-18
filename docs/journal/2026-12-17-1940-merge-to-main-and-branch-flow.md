---
kind: checkpoint
thread: way of working (branches)
date: 2026-12-17 19:40
---

## Summary
The owner declared plans 001 and 002 clear and asked to merge them into `main`, create `develop` from `main`,
and work from now on in branches from `develop` only. Done locally; nothing pushed.

## Decisions
- ADR 0009 (owner): work branches (`plan/NNN-<slug>`, `feat/<slug>`, `fix/<slug>`) from `develop`, merged into
  `develop` with `--no-ff`; `develop` merged into `main`; no commits on `develop` or `main`.
- Branch names `feat/` and `fix/` for work outside a plan, `plan/NNN-` kept for plans (agent).
- Plan statuses stay "In progress": AC-7 and AC-9 are still open (agent; the owner may set Done).

## Done
- `main`: `--no-ff` merge of `plan/001-mvp-context-exchange`, then of `plan/002-object-storage` (84f5f2d);
  no conflict; `git diff main plan/002-object-storage` empty. `develop` created from `main`.
- This branch `feat/git-branch-flow`: `docs/decisions/0009-…`, index, `CLAUDE.md` rule 12,
  `docs/workflow.md` §6 Branches (Checkpoints is §7 now), `docs/STATE.md`.

## Evidence
- Verified: `git log --graph` shows the two merge commits; `python scripts/check.py` GREEN (this step).
- Not verified: `check.py --full` and e2e on `main` (same content as plan 002, last green at e8e6970).

## Next
Merge `feat/git-branch-flow` into `develop` (asked by the owner), then AC-9, VPS deploy from `main`, AC-7.

## Open questions
Set plans 001 and 002 Done now or after AC-9/AC-7; may the agent merge `develop` into `main` itself; `.vscode/`.
