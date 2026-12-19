# 0019. Back up production daily, with an encrypted off-site copy (restic to R2), checked every day

- Status: Accepted (the retention 7/4/6 and the immutability question wait for the owner: plan 007 §9)
- Date: 2026-12-19
- Decided by: owner, the goal ("nếu ko tốn quá nhiều effort, ko impact lớn thì nên làm", after asking for the
  impact and the common practice). The design and the assessment by the agent under rule 4 (plan 007).
- Amends: ADR 0012 (backups were taken by `update.sh` only and stayed on the VPS) and ADR 0017 (the forced command
  accepted only `deploy <commit>`; it now also answers the read-only `backup-status`).

## Context
`backup.sh` wrote a database dump and a blob tarball into `backups/` on the VPS, only when a deploy ran. No cron job
or timer existed, so the newest backup was as old as the last deploy, and a lost disk or VPS lost every backup.

## Decision
- `scripts/prod/offsite_backup.sh run`, from cron at 19:30 UTC, takes the deploy lock, runs `backup.sh`, and uploads
  that pair with **restic 0.19.1** (image `restic/restic:0.19.1`) to a repository in the existing R2 bucket under
  `<DEVHUB_S3_KEY_PREFIX>-backups/prod`. restic encrypts on the VPS; the password is
  `~/.config/devhub/backup-password`, and the owner keeps a copy off the VPS.
- Retention: 7 daily, 4 weekly, 6 monthly snapshots (`forget --group-by host,tags --prune`); `check
  --read-data-subset=10%` on Sundays.
- The result goes to `~/.devhub-backup-status`. The forced command of the CI key answers `backup-status` with it
  (read only), and `.github/workflows/backup-check.yml` fails daily at 02:00 UTC unless it is `ok` and younger than
  26 h, opening the issue "Production backup failed" (closed by the next green check).
- `setup` creates the password, the repository and the cron line; `restore <id|latest>` brings a pair back.
- Only `backup.sh` holds the deploy lock; the upload runs after it is released, under a timeout (1 h), so a hung
  network never blocks a deploy.

## Consequences
- At most one day of data is lost with the VPS, provided the password copy exists.
- A silent backup failure becomes an issue within a day; a restore was drilled once (plan 007 T5) and is a runbook
  step.
- Whoever controls the VPS can also delete the repository (same R2 key): no immutable copy yet.
- No server, contract or host package change; R2 use stays in the free tier at today's size.

## Alternatives considered
- rclone with crypt to R2 plus a lifecycle rule: encrypted, but no deduplication, retention policy or integrity check.
- Linode Backups: managed whole-disk snapshots, but the same provider and account, and the restore is a whole VPS.
- pgBackRest or WAL-G (point-in-time recovery): minutes of loss instead of a day, but WAL archiving to run and watch;
  worth it when the data is worth it.
- R2 bucket locks on the repository prefix: immutable, but restic's `prune` and lock files need deletes.
