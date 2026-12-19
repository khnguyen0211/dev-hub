---
packet: 0
kind: checkpoint
title: Plan 007 daily backups with an encrypted off-site copy (restic to R2), drilled on production
project: dev-hub
thread: plan-007-off-site-backups
author: agent @ dev-pc
created: 2026-12-19T23:34+07:00
date: 2026-12-19 23:34
refs:
  - plans/007-off-site-backups/tasks.md
  - docs/decisions/0019-daily-encrypted-off-site-backups-with-restic.md
  - scripts/prod/offsite_backup.sh
  - .github/workflows/backup-check.yml
---

## Summary
The owner asked for the impact and common practice of off-site backups, and to do it if effort and impact are
small. Found: no scheduled backup at all on the VPS (backups only at deploys). Built: a daily cron job
(`offsite_backup.sh run`: `backup.sh`, then restic 0.19.1 to R2, encrypted, retention 7/4/6, weekly check), a
read-only `backup-status` word in the forced command, and `backup-check.yml` that opens an issue when the newest
backup failed or is older than 26 h. Set up and drilled on production.

## Decisions
- Owner: "nếu ko tốn quá nhiều effort, ko impact lớn thì nên làm" (conditional go; the agent judged it met).
- Agent: ADR 0019 (amends 0012, 0017); plan 007 D10.1–D10.4, I1–I3. Waiting for the owner: retention 7/4/6,
  immutability (plan 007 §9), confirmation of the go.

## Done
- `scripts/prod/offsite_backup.sh`, `scripts/prod/ci_deploy.sh` (`backup-status`), `.github/workflows/backup-check.yml`,
  `scripts/prod/tests/offsite_backup_sandbox_test.sh` (in `check.yml`).
- Production: password `~/.config/devhub/backup-password`, repository `1b6806b7` under `devhub-backups/prod`, cron
  `30 19 * * *`, forced command reinstalled (`c4dad281…`).
- Docs: ADR 0019, `deploy/CLAUDE.md` "Off-site backups", `docs/security.md`, `docs/architecture.md`, roadmap.

## Evidence
- Verified: shellcheck 0, actionlint 0, sandbox 12/12 (deploy sandbox 15/15) on Linux; production setup and run
  (snapshots `0f0eb5ef`, `cace2f6e`), `check` no errors; restore drill: byte-identical files, scratch Postgres with
  the same rows as production; `backup-status` through the forced command; `check.py` GREEN.
- Not verified: `backup-check.yml` on GitHub (needs the owner's push); the cron run itself (first at 19:30 UTC, and
  it needs the commit deployed, I1).

## Next
- Owner: copy the backup password off the VPS; push `develop` and `main`; Actions → backup-check → Run workflow.

## Open questions
- Retention 7/4/6 and immutability (plan 007 §9).
