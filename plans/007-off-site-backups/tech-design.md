# Plan 007: Daily backups with an encrypted off-site copy — Tech design

Read with requirements.md and ADR 0019.

## D1. Overview
```
cron 19:30 UTC ─► offsite_backup.sh run ─► flock ~/.devhub-deploy.lock ─► backup.sh (local pair in backups/) ─► unlock
                    ─► timeout 1 h docker run restic/restic:0.19.1 backup <pair> ─► forget 7/4/6 --prune ─► (Sun) check 10 %
                    ─► ~/.devhub-backup-status "ok <epoch> <time> snapshot <id> pair <stamp>"   (any failure: "failed <step>")
backup-check.yml 02:00 UTC ─► ssh forced command "backup-status" ─► ok and < 26 h? ─no─► issue "Production backup failed"
```
Reuses `backup.sh` (the local pair), the deploy lock, the forced command and the issue pattern of `deploy.yml`.

## D2. Architecture and modules
- `scripts/prod/offsite_backup.sh`: subcommands `setup`, `run`, `snapshots`, `restore`. Enforced by: shellcheck and
  `scripts/prod/tests/offsite_backup_sandbox_test.sh` in the `scripts` job of `check.yml`.
- `scripts/prod/ci_deploy.sh`: one more accepted word, `backup-status` (reads one file). Enforced by: sandbox tests.
- `.github/workflows/backup-check.yml`: daily check and issue. Enforced by: actionlint in `check.yml`.

## D3. Data model
Not applicable (no database change). Files on the VPS: `~/.config/devhub/backup-password` (600),
`~/.devhub-backup-status`, `~/backup-logs/offsite-<date>.log` (newest 30), `~/.cache/devhub-restic/`.

## D4. Contracts
Not applicable (no MCP tool or REST endpoint). The forced command protocol gains `backup-status` (additive).

## D5. Flows
- S1, S2, S3, S4: as D1; the lock wait is 30 min (`DEVHUB_BACKUP_LOCK_WAIT`). Changed (T9): the lock covers only
  `backup.sh`; each restic call runs under `timeout` (`DEVHUB_BACKUP_TIMEOUT`, 3600 s).
- S5: new VPS (runbook "First deploy"), put the saved password at `~/.config/devhub/backup-password`, `.env` with the
  R2 keys, `offsite_backup.sh restore latest`, then runbook "Restore" with the pair from `backups/restored-latest/`,
  and only then `setup` (Changed, T9: a nightly run before the restore would make an empty database "latest").

## D6. Security impact
- Dumps hold personal data (names, e-mails, password hashes): restic encrypts them before they leave (AES-256);
  the password never leaves the VPS except in the owner's password manager.
- R2 credentials: the existing scoped key of the bucket; passed through an env file (600), not `docker run -e`.
- Threat left: whoever controls the VPS holds the R2 key and the password and can delete the repository
  (requirements §9 decision 2).
- The forced command stays read-only for `backup-status`; the public log shows state, time and snapshot id.

## D7. Failure behaviour
- Any step fails → status `failed <step>` (lock, local, config, upload, retention, check, interrupted), exit 1, log on the VPS;
  the daily check opens the issue. The local pair from `backup.sh` stays even when the upload fails.
- restic exit 10 at setup → `init`; 12 → stop (wrong password, never a second repository).

## D8. Configuration and deploy
- Reads `.env`: `DEVHUB_S3_ENDPOINT_URL`, `_BUCKET`, `_ACCESS_KEY_ID`, `_SECRET_ACCESS_KEY`, `_REGION` (default
  `auto`), `_KEY_PREFIX` (default `devhub`). Optional: `DEVHUB_BACKUP_LOCK_WAIT` (s), `DEVHUB_BACKUP_CHECK=1`.
- Cron line installed by `setup`: `30 19 * * *`. Image `restic/restic:0.19.1`.

## D9. Testing strategy
- Sandbox (stub docker and crontab): setup, wrong password, run, failed upload, lock, missing settings, check,
  restore arguments, `backup-status`.
- Production: real setup, run, restore drill into a scratch Postgres compared with production.

## D10. Decisions
- D10.1 restic 0.19.1 (newest release, 2026-07-05, looked up 2026-12-19) from its image, over rclone crypt (no
  dedup, no retention policy) and Linode Backups (same provider, whole disk). Decided by: agent.
- D10.2 Same bucket, separate prefix `<prefix>-backups/` (no new credential). Decided by: agent.
- D10.3 Monitoring by the forced command and a scheduled workflow (no new service or secret). Decided by: agent.
- D10.4 Retention 7/4/6 — requirements §9 decision 1. Decided by: agent, waiting for the owner.

## D11. Risks and open points
- The password is lost with the VPS if the owner did not copy it: AC-6, runbook, report.
- GitHub pauses schedules after 60 days without repository activity: then no check (no false alarm, no alarm).
- Blob tarballs compress, so restic deduplicates them poorly; fine at today's size, revisit when the volume grows
  (back up the volume folder instead of the tarball).
