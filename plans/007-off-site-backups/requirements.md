**Status:** Waiting for owner check — 2026-12-19 — owner's conditional go ("nếu ko tốn quá nhiều effort, ko impact lớn thì nên làm"); the agent judged effort small and impact low (§1) and built it; real backup and restore drill on production verified; the daily GitHub check needs the owner's push

# Plan 007: Daily backups with an encrypted off-site copy — Requirements

Phase 1. Production holds real data since plan 004. Backups existed only as a side effect of deploys
(`update.sh` → `backup.sh`), on the VPS disk only.

## 1. Request
Owner, 2026-12-19, about the open question "Backup ngoài VPS (lên R2)": "đánh giá impact xem ? theo tôi thấy backup
dữ liệu, đây cũng là một case phổ biến, chắc hẳn có rất nhiều best practice ? solution ? đã đc tạo ra phục vụ cho
việc này ? nếu ko tốn quá nhiều effort, ko impact lớn thì nên làm".

Assessment (agent, 2026-12-19), the basis of the go:
- Found on the VPS: no crontab, no timer, so the newest backup is as old as the last deploy.
- Best practice (3-2-1: three copies, two media, one off-site; encrypted; scheduled; retention; monitored; restores
  tested): restic to an S3-compatible bucket is the common tool for one server (client-side encryption, dedup,
  `forget` retention, `check`, exit codes for scripts). R2 is already configured on the VPS.
- Effort: one VPS script, one workflow, one forced-command word, tests and docs; no server code, no contract.
- Impact: a daily `pg_dump` and tar at 19:30 UTC (02:30 in Vietnam), seconds today; storage in R2's free tier.

## 2. Goals
- A backup of the database and the blob volume is taken every day without anyone, and a copy leaves the VPS,
  encrypted, so a lost disk or VPS loses at most one day.
- A failed or missing backup is noticed the same day (an issue), and a restore is proven to work.

## 3. Users and scenarios
- S1. Every day at 19:30 UTC cron runs `offsite_backup.sh run`: local pair, upload, retention, status `ok`.
- S2. The upload fails (R2 down, wrong key) → status `failed upload`; the daily check fails and opens the issue
  "Production backup failed".
- S3. Cron did not run (line removed, VPS off) → the check sees a status older than 26 h → issue.
- S4. A deploy runs at 19:30 → the backup waits for the deploy lock (up to 30 min), then runs.
- S5. The VPS is lost → on a new VPS the owner restores the newest snapshot with the password kept off the VPS.
- S6. First setup on a VPS: `offsite_backup.sh setup` creates the password, the repository and the cron line.

## 4. Functional requirements
- FR-1 (S1, S6): `scripts/prod/offsite_backup.sh setup | run | snapshots | restore <id|latest>`.
- FR-2 (S1): `run` takes the deploy lock, runs `backup.sh`, uploads the newest pair to the restic repository
  `s3:<endpoint>/<bucket>/<prefix>-backups/prod`, applies retention 7 daily / 4 weekly / 6 monthly grouped by host
  and tag, checks 10 % of the data on Sundays, writes `~/.devhub-backup-status`.
- FR-3 (S2, S3): the forced command answers `backup-status` with the status line; `backup-check.yml` (daily 02:00
  UTC and by hand) fails unless it is `ok` and younger than 26 h, and opens, comments or closes the issue.
- FR-4: credentials reach restic through a temporary env file (mode 600), never the command line; the password
  stays in `~/.config/devhub/backup-password` (mode 600).
- FR-5 (S5): `restore` writes the pair into `backups/restored-<id>/`; the runbook "Restore" takes it from there.

## 5. Non-functional requirements
- No server code, REST or MCP change; no new host package (restic runs from `restic/restic:0.19.1`).
- The backup never runs during a deploy (shared lock).
- Public Actions log: only the status line (state, time, snapshot id, pair name).

## 6. Out of scope
- Immutable backups (R2 bucket locks): they block restic's `prune` and lock-file deletion (§9 decision 2).
- Point-in-time recovery (WAL archiving with pgBackRest or WAL-G): a day of loss is accepted at this size.
- Backing up `.env`: the owner keeps a copy with the backup password.

## 7. Mockup
None: nothing visible changes.

## 8. Acceptance criteria
- AC-1 (S6): `setup` on production creates the repository and the cron line — verified (T5).
- AC-2 (S1): a real `run` uploads a snapshot and `check` finds no error — verified (T5).
- AC-3 (S5): restoring the snapshot gives byte-identical files and a database with the same rows — verified (T5).
- AC-4 (S2–S4): sandbox test 12 cases — verified (T3, T9).
- AC-5 (S3): `backup-status` through the forced command — verified (T6); `backup-check.yml` green on GitHub — after
  the owner's push.
- AC-6: the owner holds a copy of the backup password off the VPS — owner.

## 9. Decisions waiting for the owner
1. Retention 7 daily / 4 weekly / 6 monthly (data retention). Recommendation: keep.
2. Immutability: none now (a VPS takeover could delete the repository with its R2 key). Options: a second bucket
   with a lock rule and a copy job, or Linode Backups (about 5 USD/month). Recommendation: decide when real users
   arrive.
