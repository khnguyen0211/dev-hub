#!/usr/bin/env sh
# Production: backs up the database and the file store together ON THE VPS (runbook deploy/CLAUDE.md).
# Run before every update (update.sh does). Writes devhub-<date-time>.dump and blobs-<date-time>.tgz into
# ./backups/; the time in the name keeps two backups of the same day apart. Never overwrites an existing backup.
# Keeps the newest DEVHUB_BACKUPS_KEEP pairs (default 20) so the disk does not fill (plan 004 D12 F4); every push
# to main deploys and backs up (ADR 0017), so a small number would rotate the last good backup out after a few
# deploys (plan 006 T11). Pairs hold the whole blob volume (up to the storage cache), so a size cap applies too:
# the oldest pairs go while backups/ is over DEVHUB_BACKUPS_MAX_GB (default 20); the newest pair always stays.
# update.sh refuses with less than 15 GB free. Copy a backup you want to keep longer to your PC with scp.
set -eu
# The dump holds the whole database: readable by devhub only.
umask 077
cd "$(dirname "$0")/../.."
keep=${DEVHUB_BACKUPS_KEEP:-20}
case $keep in '' | *[!0-9]* | 0) echo "DEVHUB_BACKUPS_KEEP must be a whole number of 1 or more." >&2; exit 1 ;; esac
max_gb=${DEVHUB_BACKUPS_MAX_GB:-20}
case $max_gb in '' | *[!0-9]* | 0) echo "DEVHUB_BACKUPS_MAX_GB must be a whole number of 1 or more." >&2; exit 1 ;; esac
mkdir -p backups
stamp=$(date +%F-%H%M%S)
dump="backups/devhub-$stamp.dump"
blobs="backups/blobs-$stamp.tgz"
if [ -e "$dump" ] || [ -e "$blobs" ]; then echo "A backup named $stamp exists already; try again in a second." >&2; exit 1; fi
# A failed step leaves no half-written pair behind.
trap 'rm -f "$dump" "$blobs"' EXIT
trap 'exit 1' INT TERM HUP
docker compose -f compose.yaml -f deploy/compose.prod.yaml exec -T db pg_dump -U devhub -Fc devhub > "$dump"
docker run --rm -v devhub_blobs:/data -v "$PWD/backups":/backup alpine:3.23 tar czf "/backup/blobs-$stamp.tgz" -C /data .
trap - EXIT INT TERM HUP
echo "Backup written: $dump $blobs"

# Remove the oldest pairs beyond $keep, then while backups/ is over $max_gb GB (never the newest pair). The glob
# sorts by name, and the names sort by time: oldest first.
remove_pair() {
  old_stamp=${1#backups/devhub-}
  old_stamp=${old_stamp%.dump}
  rm -f "$1" "backups/blobs-$old_stamp.tgz"
  echo "Removed old backup $old_stamp ($2)"
}
set -- backups/devhub-*.dump
excess=$(($# - keep))
while [ "$excess" -gt 0 ]; do
  remove_pair "$1" "keeping $keep"
  shift
  excess=$((excess - 1))
done
while [ "$#" -gt 1 ] && [ "$(du -sk backups | awk '{ print $1 }')" -gt $((max_gb * 1024 * 1024)) ]; do
  remove_pair "$1" "backups/ over $max_gb GB"
  shift
done
