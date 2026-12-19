#!/usr/bin/env bash
# Sandbox test of scripts/prod/offsite_backup.sh and ci_deploy.sh "backup-status" (ADR 0019, plan 007): stub docker
# (restic answers from flags in $STATE) and crontab on PATH, HOME in a temporary folder. Never reaches R2 or a real
# container; runs on Linux (CI job `scripts`, or the VPS). The real repository is verified on the VPS (plan 007 T5).
# Usage: bash scripts/prod/tests/offsite_backup_sandbox_test.sh [folder holding offsite_backup.sh backup.sh ci_deploy.sh]
set -u
src=$(cd "${1:-$(dirname "$0")/..}" && pwd)
S=$(mktemp -d /tmp/devhub-offsite-sbx-XXXX)
export HOME=$S/home STATE=$S/state
mkdir -p "$HOME" "$STATE" "$S/bin" "$S/repo/scripts/prod"
pass=0; failn=0
ok() { echo "PASS  $*"; pass=$((pass + 1)); }
ko() { echo "FAIL  $*"; failn=$((failn + 1)); }
SECRET=sbx-secret-value-123

cat >"$S/bin/docker" <<'EOF'
#!/usr/bin/env bash
# Stub docker: logs every call; `run … restic/restic:…` answers like restic from flags; backup.sh's calls succeed.
echo "docker $*" >>"$STATE/calls"
if [ "$1" = compose ]; then echo dump; exit 0; fi
if [ "$1" = run ]; then
  for a in "$@"; do case $a in /backup/blobs-*) : >"backups/${a#/backup/}" ;; esac; done
  case "$*" in *restic/restic*) ;; *) exit 0 ;; esac
  # The env file restic would read: copied so the test can check what reached the container.
  prev=; for a in "$@"; do [ "$prev" = --env-file ] && { cp "$a" "$STATE/envfile-seen"; stat -c %a "$a" >"$STATE/envmode"; }; prev=$a; done
  case "$*" in
    *" cat config"*) [ -e "$STATE/repo-missing" ] && exit 10; [ -e "$STATE/wrong-password" ] && exit 12; exit 0 ;;
    *" init"*) echo init >>"$STATE/restic"; [ -e "$STATE/fail-init" ] && exit 1; rm -f "$STATE/repo-missing"; exit 0 ;;
    *" backup "*) echo backup >>"$STATE/restic"; [ -e "$STATE/fail-upload" ] && exit 1; exit 0 ;;
    *" forget "*) echo forget >>"$STATE/restic"; exit 0 ;;
    *" check "*) echo check >>"$STATE/restic"; exit 0 ;;
    *" snapshots "*) echo '[{"short_id":"abc12345","time":"x"}]'; exit 0 ;;
  esac
fi
exit 0
EOF
cat >"$S/bin/crontab" <<'EOF'
#!/usr/bin/env bash
if [ "${1:-}" = -l ]; then [ -e "$STATE/crontab" ] && cat "$STATE/crontab" && exit 0; echo "no crontab for $(id -un)" >&2; exit 1; fi
cat >"$STATE/crontab"
EOF
chmod +x "$S/bin/docker" "$S/bin/crontab"
export PATH=$S/bin:$PATH
cp "$src/offsite_backup.sh" "$src/backup.sh" "$S/repo/scripts/prod/"
cd "$S/repo" || exit 1
printf 'DEVHUB_S3_ENDPOINT_URL=https://acct.r2.example/\nDEVHUB_S3_BUCKET=bkt\nDEVHUB_S3_ACCESS_KEY_ID="kid"\nDEVHUB_S3_SECRET_ACCESS_KEY=%s\n' "$SECRET" >.env
ob() { DEVHUB_DEPLOY_LOCK=$S/lock DEVHUB_BACKUP_LOCK_WAIT=2 sh scripts/prod/offsite_backup.sh "$@" >"$S/out" 2>&1; }
reset() { sleep 1; rm -f "$STATE"/{calls,restic,fail-*,repo-missing,wrong-password,envfile-seen,envmode}; }

# 1. setup on a new VPS: password (mode 600), repository created, cron line installed; again: nothing doubled
reset; touch "$STATE/repo-missing"
# shellcheck disable=SC2016 # the expected cron line is literal text ($HOME and $(date) are for cron)
if ob setup && [ "$(stat -c %a "$HOME/.config/devhub/backup-password")" = 600 ] && grep -q init "$STATE/restic" &&
   [ "$(grep -c 'offsite_backup.sh run' "$STATE/crontab")" -eq 1 ] && ob setup && [ "$(grep -c 'offsite_backup.sh run' "$STATE/crontab")" -eq 1 ] &&
   grep -q "exists and opens" "$S/out" &&
   grep -qxF '30 19 * * * cd "$HOME/dev-hub" && sh scripts/prod/offsite_backup.sh run >>"$HOME/backup-logs/offsite-$(date +\%F).log" 2>&1' "$STATE/crontab"
then ok "1 setup creates password, repository, one cron line (exact text, % escaped)"
else ko "1"; cat "$S/out"; fi

# 2. setup with a password that does not open the repository: refused, nothing created
reset; touch "$STATE/wrong-password"
if ! ob setup && grep -q "does not open it" "$S/out" && ! grep -q init "$STATE/restic" 2>/dev/null; then ok "2 wrong password refused"
else ko "2"; cat "$S/out"; fi

# 2b. init fails (R2 key without write): setup stops, no cron line
reset; rm -f "$STATE/crontab"; touch "$STATE/repo-missing" "$STATE/fail-init"
if ! ob setup && grep -q "restic init failed" "$S/out" && [ ! -e "$STATE/crontab" ]; then ok "2b failed init stops setup before cron"
else ko "2b"; cat "$S/out"; fi
rm -f "$STATE/repo-missing"; ob setup

# 2c. a commented-out cron line does not count as installed; other entries are kept
reset; printf 'MAILTO=""\n# 30 19 * * * sh scripts/prod/offsite_backup.sh run\n5 4 * * * echo other\n' >"$STATE/crontab"
if ob setup && grep -q '^30 19 .*offsite_backup.sh run' "$STATE/crontab" && grep -q 'echo other' "$STATE/crontab"; then ok "2c commented line ignored, other entries kept"
else ko "2c"; cat "$S/out"; cat "$STATE/crontab"; fi

# 3. run: local pair, upload of that pair, retention grouped by host and tag, status ok; secret only in the env file
reset
if ob run && grep -q "^ok " "$HOME/.devhub-backup-status" && grep -q "snapshot abc12345" "$HOME/.devhub-backup-status" &&
   grep -q -- 'backup --host devhub-prod --tag devhub /backups/devhub-.*\.dump /backups/blobs-.*\.tgz' "$STATE/calls" &&
   grep -q -- 'forget --host devhub-prod --tag devhub --group-by host,tags --keep-daily 7 --keep-weekly 4 --keep-monthly 6 --prune' "$STATE/calls" &&
   ! grep -q "$SECRET" "$STATE/calls" && grep -q -- '/backups:ro restic' "$STATE/calls" && grep -q "AWS_SECRET_ACCESS_KEY=$SECRET" "$STATE/envfile-seen" &&
   grep -q "AWS_ACCESS_KEY_ID=kid$" "$STATE/envfile-seen" && [ "$(cat "$STATE/envmode")" = 600 ] &&
   grep -q "RESTIC_REPOSITORY=s3:https://acct.r2.example/bkt/devhub-backups/prod" "$STATE/envfile-seen" &&
   [ -z "$(ls "$HOME/.config/devhub"/restic-env.* 2>/dev/null)" ]; then ok "3 run uploads the pair, keeps 7/4/6, secret not on the command line, env file removed"
else ko "3"; cat "$S/out"; cat "$STATE/calls"; fi

# 4. upload fails: status "failed upload", exit 1
reset; touch "$STATE/fail-upload"
if ! ob run && grep -q "^failed .* upload$" "$HOME/.devhub-backup-status"; then ok "4 failed upload recorded"
else ko "4"; cat "$S/out"; cat "$HOME/.devhub-backup-status"; fi

# 5. a deploy holds the lock: run gives up after the wait, status "failed lock", no backup taken
reset; exec 8>"$S/lock"; flock 8
if ! ob run && grep -q "^failed .* lock$" "$HOME/.devhub-backup-status" && ! grep -q backup "$STATE/restic" 2>/dev/null; then ok "5 deploy lock respected"
else ko "5"; cat "$S/out"; fi
exec 8>&-

# 6. no remote storage in .env: clear message, status "failed config"
reset; cp .env .env.full; grep -v SECRET .env.full >.env
if ! ob run && grep -q "remote storage is not set" "$S/out" && grep -q "^failed .* config$" "$HOME/.devhub-backup-status"; then ok "6 missing R2 settings stop with a cause"
else ko "6"; cat "$S/out"; fi
mv .env.full .env

# 6b. .env written on Windows (CRLF), with `export`, a comment and a prefix with slashes: read as compose reads it
reset; cp .env .env.full
printf 'DEVHUB_S3_ENDPOINT_URL=https://acct.r2.example/ # the endpoint\r\nexport DEVHUB_S3_BUCKET=bkt\r\nDEVHUB_S3_ACCESS_KEY_ID="kid"\r\nDEVHUB_S3_SECRET_ACCESS_KEY=%s\r\nDEVHUB_S3_KEY_PREFIX= /hub/ \r\n' "$SECRET" >.env
if ob run && grep -qx "RESTIC_REPOSITORY=s3:https://acct.r2.example/bkt/hub-backups/prod" "$STATE/envfile-seen" &&
   grep -qx "AWS_SECRET_ACCESS_KEY=$SECRET" "$STATE/envfile-seen"; then ok "6b CRLF, export, comment, prefix slashes"
else ko "6b"; cat "$S/out"; cat "$STATE/envfile-seen"; fi
mv .env.full .env

# 7. the weekly integrity check runs when asked (Sundays, or DEVHUB_BACKUP_CHECK)
reset
if DEVHUB_BACKUP_CHECK=1 ob run && grep -q check "$STATE/restic"; then ok "7 integrity check runs"
else ko "7"; cat "$S/out"; fi

# 8. restore refuses anything but an id or "latest"
reset
if ! ob restore '../x' && ! ob restore '' && ob restore latest && grep -q -- 'restore latest .*--target /backups/restored-latest' "$STATE/calls" &&
   grep -q -- '/backups:rw restic' "$STATE/calls" && mkdir -p backups/restored-latest && ! ob restore latest && grep -q "exists" "$S/out"; then ok "8 restore arguments checked, existing folder refused"
else ko "8"; cat "$S/out"; fi

# 9. ci_deploy.sh backup-status: the status line, "none" before any run, extra words refused
cp "$src/ci_deploy.sh" "$S/ci"
if SSH_ORIGINAL_COMMAND=backup-status sh "$S/ci" | grep -q '^BACKUP ok [0-9]* ' &&
   SSH_ORIGINAL_COMMAND=backup-status DEVHUB_BACKUP_STATUS=$S/none sh "$S/ci" | grep -qx 'BACKUP none 0' &&
   { SSH_ORIGINAL_COMMAND="backup-status; id" sh "$S/ci" >/dev/null 2>&1; [ $? -eq 2 ]; }; then ok "9 backup-status answers, refuses extras"
else ko "9"; fi

echo "pass $pass, fail $failn"
cd / && rm -rf "$S"
[ "$failn" -eq 0 ]
