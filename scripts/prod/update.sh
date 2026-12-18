#!/usr/bin/env sh
# Production: deploys the newest commit of main ON THE VPS, as devhub, by the owner (plan 004 D5.4, runbook
# deploy/CLAUDE.md "Update"). Backup → fast-forward pull of main → rebuild and start → readiness check.
# Stops at the first failure and says what to do. Going back to an older commit is a restore, never automated
# (migrations may not go back).
set -eu
cd "$(dirname "$0")/../.."
MIN_FREE_GB=15

fail() {
  echo "update.sh stopped: $*" >&2
  echo "Server log: docker compose -f compose.yaml -f deploy/compose.prod.yaml logs --tail 100 server" >&2
  echo "Backups (the newest is from this run when the backup step passed): ls -l backups/" >&2
  exit 1
}

[ -z "$(git status --porcelain)" ] || fail "the working tree has changes (git status); the VPS clone must stay clean"
branch=$(git rev-parse --abbrev-ref HEAD)
[ "$branch" = main ] || fail "the branch is $branch; run 'git checkout main' first"

# The backup and the image build need room; 80 GB fills with backups of a large cache (D12 F4).
free_kb=$(df -Pk . | awk 'NR == 2 { print $4 }')
[ "$free_kb" -ge $((MIN_FREE_GB * 1024 * 1024)) ] ||
  fail "less than $MIN_FREE_GB GB free on the disk (df -h); remove old files in backups/ or run 'docker system prune'"

old=$(git rev-parse --short HEAD)
echo "Current commit: $old"
sh scripts/prod/backup.sh || fail "the backup failed; nothing was changed"
git pull --ff-only origin main || fail "git pull --ff-only failed; nothing was changed after the backup"
new=$(git rev-parse --short HEAD)
if [ "$old" = "$new" ]; then
  echo "No new commit on main; rebuilding $new anyway."
else
  echo "Updating $old → $new:"
  git log --oneline "$old..$new"
fi
sh scripts/prod/start.sh || fail "the new version did not start; see the log, restore from backups/ if needed (runbook \"Restore\")"
# Each rebuild leaves the previous images behind; remove the unused ones so the disk does not fill (review).
docker image prune -f >/dev/null || echo "docker image prune failed; run it later by hand." >&2
echo "Update done: $new"
