---
packet: 0
kind: checkpoint
title: Plan 006 T17 deployed by CI (503f624); both previous images saved
project: dev-hub
thread: plan-006-continuous-deploy
author: agent @ dev-pc
created: 2026-12-20T00:01+07:00
date: 2026-12-20 00:01
refs:
  - plans/006-continuous-deploy/tasks.md
---

## Summary
The owner pushed `503f624`. `check` and `deploy` (run 50514401211) green: "1 runtime file(s) changed since a69489e",
`a69489e → 503f624`, smoke GREEN. The deploy log has no "No such image"; the VPS holds `devhub-proxy:previous` and
`devhub-server:previous`, so a rollback can run.

## Decisions
None.

## Done
- `docs/STATE.md`, plan 006 T17 evidence.

## Evidence
- Verified: GitHub runs above; VPS clone `503f624` clean, 3 containers healthy, image tags listed.
- Not verified: first scheduled backup (19:30 UTC) and `backup-check` (02:00 UTC); a real rollback on production.

## Next
- Agent, next session: read the first scheduled backup status and `backup-check` run.

## Open questions
- Owner check of plans 006 and 007; retention 7/4/6, immutability; backup password copy (owner, later).
