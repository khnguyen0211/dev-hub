---
packet: 0
kind: checkpoint
title: Session close after the partial deploy of plan 005
project: dev-hub
thread: plan 005 project trees and sub-folders
created: 2026-12-19T16:15+07:00
refs:
  - docs/STATE.md
---

## Summary
State brought up to date for the next session: production runs `c650089` (plan 005 G1–G4, T10); the plan branch
holds four docs commits after `main` (deploy record, T18), not pushed.

## Decisions
- Owner 2026-12-19: prod data is test data and may be cleared if wrong; deploy early ("deploy luôn"); option B for
  which code runs (T18).

## Evidence
- Verified 16:1x: `/api/ready` 200, VPS at `c650089`, server and proxy healthy, no deploy process running;
  `python scripts/check.py` GREEN.
- Not verified: a signed-in push on prod that creates folders (CLI not signed in on this PC).

## Next
T9 records (G5); then G6; then G7 with T18 before T16 (`docs/STATE.md` "Next").

## Open questions
- Push `plan/005-project-trees-and-sub-folders`; review I1–I22 and D10.22–D10.24.
- Continuous deploy (ADR 0012 option B) after plan 005: backlog entry or ADR?
- Functional check on prod: sign this PC's CLI in, then a test project `plan-005-check` (keep or delete after).
