# Plan 007: Daily backups with an encrypted off-site copy — Tasks

## 0. Conventions and stop points
Work on `develop` (ADR 0016). Stop points: pushing is the owner's; copying the backup password off the VPS is the
owner's.

## 1. Tasks

| # | Task | Files | Design | Check | Status | Evidence |
|---|---|---|---|---|---|---|
| T1 | Backup script | `scripts/prod/offsite_backup.sh` | D2, D5, D7, D8 | shellcheck v0.11.0 | [x] | `sc 0` |
| T2 | `backup-status` in the forced command | `scripts/prod/ci_deploy.sh` | D2, D6 | shellcheck | [x] | `sc 0` |
| T3 | Sandbox test, in CI | `scripts/prod/tests/offsite_backup_sandbox_test.sh`, `.github/workflows/check.yml` | D9 | cases on Linux (VPS `/tmp`) | [x] | first `pass 9, fail 0`; after T9 `pass 12, fail 0`; deploy sandbox still `pass 15, fail 0`; sandboxes removed |
| T4 | Daily check workflow | `.github/workflows/backup-check.yml` | D2, D5 | actionlint 1.7.12 | [x] | `actionlint 0` |
| T5 | Production: setup, first run, restore drill | `scripts/prod/offsite_backup.sh` | D5, D9 | real R2 | [x] | repository `1b6806b7` created, cron line `30 19 * * *`; snapshot `0f0eb5ef` (109 KiB added, 64 KiB stored), `check` "no errors were found"; restore: sha256 of dump and tarball equal to the local pair; scratch Postgres after `pg_restore`: "3 users, 2 projects, 38 blobs, 1 builds, rev 0005" = production; temporary copy and restored files removed, clone clean |
| T6 | Production: forced command with `backup-status` | `scripts/prod/ci_deploy.sh` | D6 | sha256, SSH_ORIGINAL_COMMAND | [x] | installed = repo `c4dad281…`; `backup-status` → `BACKUP ok 1797697007 … snapshot 0f0eb5ef …`; `deploy <888d009>` → `DEPLOYED 888d009`; `backup-status x` → exit 2 |
| T7 | Docs: ADR 0019, runbook, security, architecture, roadmap | `docs/decisions/0019-daily-encrypted-off-site-backups-with-restic.md`, `deploy/CLAUDE.md`, `docs/security.md`, `docs/architecture.md`, `docs/roadmap.md` | D8 | `python scripts/check.py` | [x] | GREEN |
| T9 | Reviewer findings: `init` failure stops setup; lock released after `backup.sh` and restic under `timeout` 1 h; ADR 0019 amends 0017, README rows, `deploy.yml` comment; runbook "lost VPS" restores before `setup`; `--group-by` on `snapshots --latest`; `.env` read as compose (CRLF, `export`, ` #`, prefix slashes); atomic status, `failed interrupted`, stale env files removed; check step errors and future dates; commented cron line, `crontab -l` errors, time zone note; restore refuses an existing folder, `backups/` read only except restore | `scripts/prod/offsite_backup.sh`, `scripts/prod/tests/offsite_backup_sandbox_test.sh`, `.github/workflows/backup-check.yml`, `.github/workflows/deploy.yml`, `deploy/CLAUDE.md`, `docs/decisions/0019-daily-encrypted-off-site-backups-with-restic.md`, `docs/decisions/README.md` | D5–D7 | shellcheck, actionlint, sandbox, production | [x] | `sc 0`, `al 0`, sandbox `pass 12, fail 0`; production with the final script: `setup` → "The repository exists and opens", "The cron line exists already"; `run` → snapshot `cace2f6e`, status ok; clone clean |
| T8 | `backup-check.yml` green on GitHub (AC-5) | `.github/workflows/backup-check.yml` | D5 | Actions → backup-check → Run workflow | [x] | run 50513433044 (`workflow_dispatch`, 2026-12-19) success: `BACKUP ok 1797697922 2026-12-19T16:32:02Z snapshot cace2f6e …`; the deploy of `a69489e` put `offsite_backup.sh` in the clone the cron uses |

## 2. Verification
- Owner: copy the password off the VPS (runbook "Off-site backups"), AC-6.
- After the push: Actions → backup-check → Run workflow → green; the next morning the scheduled run is green.

## 3. Decided during implementation
- I1. Until the commit is deployed, the cron line points at a script the clone does not have yet: a night without
  the deploy logs "cannot open" on the VPS and leaves the status of the T5 run; the check would turn red after 26 h.
  Decided by: agent (the owner's push deploys it the same day).

- I2. `forget` keeps "oldest daily snapshot" while fewer days exist than the policy asks (restic fills the empty
  slots): two snapshots of 2026-12-19 are both kept; normal, extra same-day snapshots go once days accumulate.
  Decided by: agent.
- I3. `environment: production` on the read-only check may record a daily deployment entry; accepted (no lighter way
  to give the job the SSH secret without a second copy of it). Decided by: agent.

## 4. For a later plan
- Immutable copy (requirements §9 decision 2).
- Back up the blob volume folder instead of its tarball when it grows (dedup).
