#!/usr/bin/env sh
# Production: daily backup with an encrypted off-site copy (ADR 0019, plan 007; runbook deploy/CLAUDE.md "Off-site
# backups"). Run ON THE VPS, as devhub, from the clone:
#   sh scripts/prod/offsite_backup.sh setup      once: backup password, restic repository, cron line (idempotent)
#   sh scripts/prod/offsite_backup.sh run        what cron runs daily: backup.sh, then the pair to the repository,
#                                                retention, a weekly integrity check, the status file
#   sh scripts/prod/offsite_backup.sh snapshots  lists the snapshots in the repository
#   sh scripts/prod/offsite_backup.sh restore <snapshot id | latest>
#                                                restores a pair into backups/restored-<id>/ (then runbook "Restore")
# The repository is restic (client-side encrypted, deduplicated) in the R2 bucket of .env, under
# <DEVHUB_S3_KEY_PREFIX>-backups/prod (outside the keys the server writes). restic runs from its pinned image.
# The password lives in ~/.config/devhub/backup-password only: the owner keeps a copy off the VPS, or a lost VPS
# means lost backups. Credentials reach the container through a temporary env file (mode 600), never the command line.
set -eu
cd "$(dirname "$0")/../.."
RESTIC_IMAGE=restic/restic:0.19.1
config_dir=$HOME/.config/devhub
password_file=$config_dir/backup-password
status_file=$HOME/.devhub-backup-status
lock=${DEVHUB_DEPLOY_LOCK:-$HOME/.devhub-deploy.lock}
lock_wait=${DEVHUB_BACKUP_LOCK_WAIT:-1800}
logs=$HOME/backup-logs
keep_logs=30
# shellcheck disable=SC2016 # $HOME and $(date) are for cron to expand, not this script
cron_line='30 19 * * * cd "$HOME/dev-hub" && sh scripts/prod/offsite_backup.sh run >>"$HOME/backup-logs/offsite-$(date +\%F).log" 2>&1'
# Retention (owner may change, plan 007 decision 1): 7 daily, 4 weekly, 6 monthly snapshots.
keep="--keep-daily 7 --keep-weekly 4 --keep-monthly 6"
envfile=

# Written to a temporary file then renamed, so a reader never sees a half-written or empty status (review).
write_status() {
  printf '%s %s %s %s\n' "$1" "$(date -u +%s)" "$(date -u +%FT%TZ)" "$2" >"$status_file.tmp" && mv -f "$status_file.tmp" "$status_file"
}
step=start
mode=${1:-}
# Every failure of `run` leaves "failed <step>" in the status file, which the daily check reads (backup-check.yml).
die() {
  echo "offsite_backup.sh stopped ($step): $*" >&2
  [ "$mode" != run ] || write_status failed "$step"
  exit 1
}
cleanup() { [ -z "$envfile" ] || rm -f "$envfile"; }
trap cleanup EXIT
trap 'step=interrupted; die "stopped by a signal"' INT TERM HUP

# One value of .env, read as docker compose reads it: the last line wins, an `export ` prefix and a CR (Windows line
# end) are dropped, a quoted value is taken between its quotes, an unquoted one ends before ` #` and loses trailing
# blanks. Never printed.
env_value() {
  v=$(tr -d '\r' <.env | sed -n "s/^[[:space:]]*\(export[[:space:]]\{1,\}\)\{0,1\}$1=//p" | tail -n 1)
  case $v in
    \"*) v=${v#\"}; v=${v%%\"*} ;;
    \'*) v=${v#\'}; v=${v%%\'*} ;;
    *) v=${v%%[[:space:]]#*}; v=$(printf '%s' "$v" | sed 's/[[:space:]]*$//') ;;
  esac
  printf '%s' "$v"
}

# The env file restic reads in its container: the R2 credentials of .env and the repository address.
prepare_env() {
  step=config
  [ -f .env ] || die "no .env in $(pwd)"
  endpoint=$(env_value DEVHUB_S3_ENDPOINT_URL); bucket=$(env_value DEVHUB_S3_BUCKET)
  key_id=$(env_value DEVHUB_S3_ACCESS_KEY_ID); secret=$(env_value DEVHUB_S3_SECRET_ACCESS_KEY)
  region=$(env_value DEVHUB_S3_REGION); prefix=$(env_value DEVHUB_S3_KEY_PREFIX)
  # The server strips blanks and slashes around the prefix (remote_config.py); so does this, to stay outside its keys.
  prefix=$(printf '%s' "${prefix:-devhub}" | sed 's#^[[:space:]/]*##; s#[[:space:]/]*$##'); prefix=${prefix:-devhub}
  [ -n "$endpoint" ] && [ -n "$bucket" ] && [ -n "$key_id" ] && [ -n "$secret" ] ||
    die "remote storage is not set in .env (DEVHUB_S3_ENDPOINT_URL, _BUCKET, _ACCESS_KEY_ID, _SECRET_ACCESS_KEY; runbook \"Remote storage\")"
  [ -f "$password_file" ] || die "no backup password at $password_file; run: sh scripts/prod/offsite_backup.sh setup"
  mkdir -p "$config_dir" "$HOME/.cache/devhub-restic"
  rm -f "$config_dir"/restic-env.* # left by a run that was killed (SIGKILL skips the EXIT trap)
  envfile=$(umask 077 && mktemp "$config_dir/restic-env.XXXXXX")
  {
    echo "AWS_ACCESS_KEY_ID=$key_id"
    echo "AWS_SECRET_ACCESS_KEY=$secret"
    echo "AWS_DEFAULT_REGION=${region:-auto}"
    echo "RESTIC_REPOSITORY=s3:${endpoint%/}/$bucket/$prefix-backups/prod"
    echo "RESTIC_PASSWORD_FILE=/run/restic-password"
    echo "RESTIC_CACHE_DIR=/cache"
    echo "HOME=/tmp"
  } >"$envfile"
}

# restic in its image, as devhub (files it restores belong to devhub), with its cache and backups/ mounted (read only
# except for a restore). A hung network cannot keep it forever: `timeout` stops it (docker passes the signal on).
backups_mount=ro
restic_timeout=${DEVHUB_BACKUP_TIMEOUT:-3600}
restic() {
  timeout --kill-after=60 "$restic_timeout" docker run --rm --user "$(id -u):$(id -g)" --env-file "$envfile" \
    -v "$password_file:/run/restic-password:ro" -v "$HOME/.cache/devhub-restic:/cache" \
    -v "$PWD/backups:/backups:$backups_mount" "$RESTIC_IMAGE" -o "s3.region=${region:-auto}" "$@"
}

cmd_setup() {
  step=password
  mkdir -p "$config_dir" "$logs" backups
  chmod 700 "$config_dir"
  if [ ! -f "$password_file" ]; then
    (umask 077 && head -c 32 /dev/urandom | base64 >"$password_file")
    echo "Created the backup password: $password_file. Keep a copy OFF the VPS now (runbook \"Off-site backups\")."
  fi
  prepare_env
  step=repository
  if restic cat config >/dev/null 2>&1; then rc=0; else rc=$?; fi
  case $rc in
    0) echo "The repository exists and opens with this password." ;;
    10) restic init || die "restic init failed; check that the R2 key may write to the bucket"; echo "Created the repository." ;;
    12) die "the repository exists but this password does not open it; put the right one in $password_file" ;;
    *) die "restic could not open the repository (exit $rc); check the R2 settings in .env and the network" ;;
  esac
  step=cron
  # "no crontab for <user>" is the only `crontab -l` failure that means "empty"; any other one stops (never overwrite).
  if current=$(crontab -l 2>"$config_dir/crontab.err"); then :; else
    grep -q '^no crontab for' "$config_dir/crontab.err" || die "crontab -l failed: $(cat "$config_dir/crontab.err")"
    current=
  fi
  rm -f "$config_dir/crontab.err"
  [ "$(date +%Z)" = UTC ] || echo "Note: the VPS time zone is $(date +%Z), not UTC; the job runs at 19:30 $(date +%Z)." >&2
  if printf '%s\n' "$current" | grep -q '^[^#]*scripts/prod/offsite_backup.sh run'; then
    echo "The cron line exists already."
  else
    printf '%s\n%s\n' "$current" "$cron_line" | sed '/^$/d' | crontab - && echo "Installed the daily cron line (19:30 UTC)."
  fi
}

cmd_run() {
  # A deploy writes its own backup and replaces containers: wait for it instead of running alongside.
  step=lock
  exec 9>"$lock"
  flock -w "$lock_wait" 9 || die "a deploy held the lock for $lock_wait s"
  started=$(date -u +%FT%TZ)
  echo "Backup started $started"
  step=local
  sh scripts/prod/backup.sh || die "backup.sh failed"
  # Only backup.sh must not overlap a deploy; the upload reads the pair it wrote (backup.sh keeps the newest pair).
  # Releasing the lock here means a slow or hung upload never blocks a deploy (review).
  exec 9>&-
  # shellcheck disable=SC2012 # names are ours (devhub-<date-time>.dump)
  dump=$(ls -1 backups/devhub-*.dump | tail -n 1); stamp=${dump#backups/devhub-}; stamp=${stamp%.dump}
  prepare_env
  step=upload
  restic backup --host devhub-prod --tag devhub "/backups/devhub-$stamp.dump" "/backups/blobs-$stamp.tgz" ||
    die "restic backup failed"
  step=retention
  # Snapshots differ in file names (the time is in them): group by host and tag, not by path.
  # shellcheck disable=SC2086 # $keep is a list of flags
  restic forget --host devhub-prod --tag devhub --group-by host,tags $keep --prune ||
    die "restic forget/prune failed"
  step=check
  if [ "$(date -u +%u)" = 7 ] || [ -n "${DEVHUB_BACKUP_CHECK:-}" ]; then
    restic check --read-data-subset=10% || die "restic check found a problem"
  fi
  id=$(restic snapshots --host devhub-prod --tag devhub --group-by host,tags --latest 1 --json |
    sed -n 's/.*"short_id":"\([0-9a-f]*\)".*/\1/p' | tail -n 1)
  write_status ok "snapshot ${id:-unknown} pair $stamp"
  # shellcheck disable=SC2012 # names are ours (offsite-<date>.log)
  ls -1t "$logs"/offsite-*.log 2>/dev/null | tail -n +$((keep_logs + 1)) | xargs -r rm -f
  echo "Backup done: pair $stamp, snapshot ${id:-unknown}"
}

case ${1:-} in
  setup) cmd_setup ;;
  run) cmd_run ;;
  snapshots) prepare_env; restic snapshots --host devhub-prod --tag devhub ;;
  restore)
    target=${2:-}
    case $target in latest | [0-9a-f]*) ;; *) die "usage: offsite_backup.sh restore <snapshot id | latest>" ;; esac
    case $target in *[!0-9a-z]*) die "not a snapshot id: $target" ;; esac
    [ ! -e "backups/restored-$target" ] || die "backups/restored-$target exists; move it away first (two snapshots would mix)"
    mkdir -p backups
    prepare_env
    step=restore
    backups_mount=rw
    restic restore "$target" --host devhub-prod --tag devhub --target "/backups/restored-$target"
    echo "Restored into backups/restored-$target/ (the pair is under backups/ inside it); restore with runbook \"Restore\"."
    ;;
  *) echo "usage: sh scripts/prod/offsite_backup.sh setup | run | snapshots | restore <snapshot id | latest>" >&2; exit 2 ;;
esac
