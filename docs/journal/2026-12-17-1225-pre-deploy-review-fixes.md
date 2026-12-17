---
packet: 0
kind: checkpoint
title: Pre-deploy review of plan 001, five findings fixed, per-environment scripts
project: dev-hub
thread: plan-001-mvp
author: claude-code@dev-pc
created: 2026-12-17T12:25+07:00
refs:
  - docs/STATE.md
  - plans/001-mvp-context-exchange/tasks.md
  - deploy/CLAUDE.md
---

## Summary
Reviewed the staging stack in a real browser before the first VPS deploy (owner: "fix đi chứ", VPS bought).
Five findings fixed, plus two more plural strings found while verifying. Per-environment scripts from the
earlier session (`scripts/dev`, `scripts/stg`, `scripts/prod`) reviewed and committed.

## Decisions
- Agent (tasks.md §3): fonts never inlined by Vite, CSP unchanged; readiness text translated in the web
  from `key` + `state` (no contract change); HSTS only on https; timestamped, non-overwriting backups.

## Done
- `web/vite.config.ts`, `web/e2e/s11-review.spec.ts` (console errors fail S11), `web/src/lib/format.ts`
  (`countOf`), `web/src/features/overview/readiness-text.ts`, plural fixes in builds, lineage, projects,
  status bar; `deploy/Caddyfile`; `scripts/prod/backup.sh`; `deploy/CLAUDE.md` backup section.

## Evidence
- Verified: `python scripts/check.py` GREEN; `DEVHUB_HTTP_PORT=8089 python scripts/e2e.py --down` GREEN
  (S1–S12, S11 now checks console errors); new `countOf` test failed before the fix; staging rebuilt with
  `scripts/stg/start.ps1`: 0 console errors, Vietnamese readiness seen, "1 file" seen in S11 screenshot;
  HSTS checked absent on http :8088 and present on https with site address `localhost`.
- Not verified: S11 console check was not run against the old build (the errors were seen by hand in the
  browser); `backup.sh` not run (needs the production compose and a Linux shell); production TLS.

## Next
Owner deploys to the VPS with `deploy/CLAUDE.md`, then AC-7. See `docs/STATE.md`.
