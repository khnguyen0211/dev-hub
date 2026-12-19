---
packet: 0
kind: checkpoint
title: First CI deploy green (888d009 → a69489e), manual run and backup-check green; rollback fix for the proxy tag
project: dev-hub
thread: plan-006-continuous-deploy
author: agent @ dev-pc
created: 2026-12-19T23:53+07:00
date: 2026-12-19 23:53
refs:
  - plans/006-continuous-deploy/tasks.md
  - plans/007-off-site-backups/tasks.md
  - scripts/prod/update.sh
---

## Summary
The owner pushed `main` (`a69489e`) and asked whether CI/CD and the deploy work. They do: `check` green (full checks,
e2e, scripts, images), `deploy` ran by itself and deployed `888d009 → a69489e`, smoke GREEN; a manual run and
`backup-check` green. Checking the VPS found that the proxy's `:previous` tag failed with Docker's containerd store,
which would make every rollback refuse; fixed (T17), not pushed yet.

## Decisions
- Owner: back up the password later ("tôi làm sau"); noted in STATE.
- Agent: plan 006 I10 (manual run keeps the VPS-side skip; docs corrected), I11 (masked "devhub" in logs, left).

## Done
- `scripts/prod/update.sh`: `:previous` by name when the image record is gone; sandbox case 5b.
- Docs: manual-run wording in `deploy.yml`, `deploy_changes.py`, `deploy/CLAUDE.md`; plan 006 T8, T17, FR-8,
  AC-4, AC-5; plan 007 T8, AC-5; STATE.

## Evidence
- Verified: runs 50512580597 (`check`), 50512954349 (`deploy`), 50513497234 (manual), 50513433044 (`backup-check`),
  all success; VPS clone `a69489e` clean, server healthy, old images removed; compose recreate behaviour in a
  throwaway project; proxy `/srv` md5 equal; sandbox 16/16 (old `update.sh` fails 5b), offsite 12/12; `check.py` GREEN.
- Not verified: the first scheduled cron backup (19:30 UTC) and scheduled `backup-check` (02:00 UTC); a real
  rollback on production.

## Next
- Owner pushes `develop` and `main` for T17.

## Open questions
- Retention 7/4/6, immutability (plan 007 §9); the backup password copy (owner, later).
