#!/usr/bin/env sh
# Production: backs up the database and the file store together ON THE VPS (runbook deploy/CLAUDE.md).
# Run before every update (update.sh does). Writes devhub-<date-time>.dump and blobs-<date-time>.tgz into
# ./backups/; the time in the name keeps two backups of the same day apart. Never overwrites an existing backup.
# Keeps the newest DEVHUB_BACKUPS_KEEP pairs (default 3) so the disk does not fill (plan 004 D12 F4); copy a
# backup you want to keep longer to your PC with scp.
set -eu
# The dump holds the whole database: readable by devhub only.
umask 077
cd "$(dirname "$0")/../.."
keep=${DEVHUB_BACKUPS_KEEP:-3}
case $keep in '' | *[!0-9]* | 0) echo "DEVHUB_BACKUPS_KEEP must be a whole number of 1 or more." >&2; exit 1 ;; esac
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

# Remove the oldest pairs beyond $keep. The glob sorts by name, and the names sort by time: oldest first.
set -- backups/devhub-*.dump
excess=$(($# - keep))
for old in "$@"; do
  [ "$excess" -gt 0 ] || break
  old_stamp=${old#backups/devhub-}
  old_stamp=${old_stamp%.dump}
  rm -f "$old" "backups/blobs-$old_stamp.tgz"
  echo "Removed old backup $old_stamp (keeping $keep)"
  excess=$((excess - 1))
done
