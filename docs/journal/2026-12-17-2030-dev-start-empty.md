---
kind: checkpoint
thread: dev environment
date: 2026-12-17 20:30
---

## Summary
The owner wanted to try the app from scratch without the seeded sample data. Dev was reset and started with
only the owner account; a `-Empty` start option was added for that.

## Decisions
- `scripts/dev/start.ps1 -Empty` and `start-empty.cmd` instead of changing the default seeded start, which the
  page reviews rely on (agent). Staging keeps its sample data for AC-9 (agent).

## Done
- `scripts/dev/start.ps1`, `scripts/dev/start-empty.cmd`, `scripts/shared/review-common.ps1`
  (`Invoke-OwnerOnly`), `deploy/CLAUDE.md`; merged into `develop` (b266ff9).
- Found and fixed earlier: dev "server not ready" after `git checkout main` while Vite ran (Vite restarted on
  the old `vite.config.ts` without the `/api` proxy); fixed by restarting dev.

## Evidence
- Verified: reset exit 0; start `-Empty` printed "Owner … created"; login 200 through :5173, 0 projects,
  0 machines; `python scripts/check.py` GREEN.
- Not verified: `start-empty.cmd` by double-click (ran `start.ps1 -Empty -NoPopup`).

## Next
Unchanged: AC-9 on staging, merge `develop` into `main`, VPS deploy, AC-7.

## Open questions
405 instead of 404 for a wrong method (response-code change); token expiry; OAuth earlier in the roadmap;
harness note "stop dev before switching branches".
