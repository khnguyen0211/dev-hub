#!/usr/bin/env sh
# Production: backs up the database and the file store together ON THE VPS (runbook deploy/CLAUDE.md).
# Run before every update. Writes devhub-<date-time>.dump and blobs-<date-time>.tgz into ./backups/; the time
# in the name keeps two backups of the same day apart. Never overwrites an existing backup.
set -eu
cd "$(dirname "$0")/../.."
mkdir -p backups
stamp=$(date +%F-%H%M%S)
dump="backups/devhub-$stamp.dump"
blobs="backups/blobs-$stamp.tgz"
if [ -e "$dump" ] || [ -e "$blobs" ]; then echo "A backup named $stamp exists already; try again in a second." >&2; exit 1; fi
docker compose -f compose.yaml -f deploy/compose.prod.yaml exec -T db pg_dump -U devhub -Fc devhub > "$dump"
docker run --rm -v devhub_blobs:/data -v "$PWD/backups":/backup alpine tar czf "/backup/blobs-$stamp.tgz" -C /data .
echo "Backup written: $dump $blobs"
