---
packet: 0
kind: checkpoint
title: Plan 009 runs in production
project: dev-hub
thread: plan-009-issues-and-debt
author: agent @ dev-pc
created: 2026-12-23T11:48+07:00
date: 2026-12-23 11:48
refs:
  - plans/009-fix-issues-and-technical-debt/tasks.md
  - deploy/CLAUDE.md
  - scripts/smoke_prod.py
---

## Summary
The owner pushed the three releases at once; CI, deploy and the checks on production are green and no stored data changed.

## Decisions
- none

## Done
- D8.4, D8.2 steps 6 to 8 (read-only part).

## Evidence
- `check`, `deploy`, `smoke_prod.py --commit c0409a7`: GREEN.
- 59 API answers before and after the deploy are identical; schema 0006; the server log has no warning.
- Not tried on production: a write (push, delete), a phone.

## Next
1. Owner: one working day on production (AC-10), then `Done`.
