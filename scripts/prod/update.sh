#!/usr/bin/env sh
# Production: deploys a commit of main ON THE VPS, as devhub (plan 004 D5.4, runbook deploy/CLAUDE.md "Update").
# `sh scripts/prod/update.sh` deploys the newest commit of main (by hand); `sh scripts/prod/update.sh <commit>`
# deploys exactly that commit, which must be on origin/main (continuous deploy, ci_deploy.sh, ADR 0017).
# Steps: fetch → run the update.sh OF THE COMMIT BEING DEPLOYED (ADR 0018) → fast-forward to the commit → backup →
# names check in the new image → rebuild and start → readiness and commit check.
# One deploy at a time: the lock ~/.devhub-deploy.lock (ci_deploy.sh takes it first and sets DEVHUB_DEPLOY_LOCK_HELD).
# Invariant: the clone's HEAD is the commit that runs. A failure before the start puts the clone back; a start that
# fails is undone automatically only when the database schema did not change (the previous images run again);
# otherwise going back is a restore by hand (runbook "Restore"), since migrations may not go back.
set -eu
cd "$(dirname "$0")/../.."
MIN_FREE_GB=${DEVHUB_MIN_FREE_GB:-15} # the sandbox test lowers it: a CI runner's disk is not the VPS's
target=${1:-}
compose="docker compose -f compose.yaml -f deploy/compose.prod.yaml"
# Copies of the target commit's update.sh and start.sh; git-ignored through .git/info/exclude (local to the VPS clone).
runner=scripts/prod/.update-runner.sh
start_runner=scripts/prod/.start-runner.sh

fail() {
  echo "update.sh stopped: $*" >&2
  echo "Server log: docker compose -f compose.yaml -f deploy/compose.prod.yaml logs --tail 100 server" >&2
  echo "Backups (the newest is from this run when the backup step passed): ls -l backups/" >&2
  exit 1
}

if [ -z "${DEVHUB_DEPLOY_LOCK_HELD:-}" ]; then
  exec 9>"${DEVHUB_DEPLOY_LOCK:-$HOME/.devhub-deploy.lock}"
  flock -n 9 || fail "another deploy is running (lock ~/.devhub-deploy.lock); wait for it, then run update.sh again"
fi
case $target in *[!0-9a-f]*) fail "not a commit id: $target" ;; esac
[ -z "$(git status --porcelain)" ] || fail "the working tree has changes (git status); the VPS clone must stay clean"
branch=$(git rev-parse --abbrev-ref HEAD)
[ "$branch" = main ] || fail "the branch is $branch; run 'git checkout main' first"

# The backup and the image build need room; 80 GB fills with backups of a large cache (D12 F4).
free_kb=$(df -Pk . | awk 'NR == 2 { print $4 }')
[ "$free_kb" -ge $((MIN_FREE_GB * 1024 * 1024)) ] ||
  fail "less than $MIN_FREE_GB GB free on the disk (df -h); remove old files in backups/ or run 'docker system prune'"

git fetch --quiet origin main || fail "git fetch origin main failed; nothing was changed"
[ -n "$target" ] || target=$(git rev-parse origin/main)
git merge-base --is-ancestor "$target" origin/main 2>/dev/null || fail "commit $target is not on origin/main; nothing was changed"
target=$(git rev-parse "$target")

# The steps below belong to the commit being deployed: run its update.sh, not the one of the running commit, so a
# fix to these steps takes effect in the deploy that ships it (ADR 0018). ci_deploy.sh starts the runner directly.
if [ "${DEVHUB_UPDATE_RUNNER:-}" != "$target" ]; then
  grep -qxF "/$runner" .git/info/exclude 2>/dev/null || echo "/$runner" >>.git/info/exclude ||
    fail "cannot write .git/info/exclude; nothing was changed"
  git show "$target:scripts/prod/update.sh" >"$runner" || fail "cannot read update.sh of $target; nothing was changed"
  if ! cmp -s "$runner" "$0"; then
    echo "Running the update.sh of ${target%"${target#???????}"}."
    DEVHUB_UPDATE_RUNNER=$target DEVHUB_DEPLOY_LOCK_HELD=1 exec sh "$runner" "$target"
  fi
fi

old_full=$(git rev-parse HEAD)
old=$(git rev-parse --short HEAD)
echo "Current commit: $old"

# What runs now, to come back to it: the alembic revision of the database, and the image of each built service.
schema_revision() {
  $compose exec -T db psql -U devhub -d devhub -tAc 'select version_num from alembic_version' 2>/dev/null | tr -d '[:space:]' || true
}
rev_before=$(schema_revision)
saved_images=
saved_count=0
for service in server proxy; do
  id=$($compose ps -q "$service" 2>/dev/null | head -n 1)
  [ -n "$id" ] || continue
  name=$(docker inspect -f '{{.Config.Image}}' "$id") || continue
  image=$(docker inspect -f '{{.Image}}' "$id") || continue
  # A fixed tag keeps the image from `docker image prune` until the next successful deploy replaces it.
  # With Docker's containerd image store, the image record of a container that a rebuild did not recreate (same
  # content, e.g. the proxy when web/ did not change) can be gone while the container runs: then its name, which
  # points at the last build of that same content, is saved instead (first CI deploy, 2026-12-19).
  if docker tag "$image" "${name%%:*}:previous" 2>/dev/null || docker tag "$name" "${name%%:*}:previous"; then
    saved_images="$saved_images $name"
    saved_count=$((saved_count + 1))
  fi
done
# The commit the previous server image answers (its label), for start.sh's check when it runs again.
old_label=$(docker inspect -f '{{index .Config.Labels "org.opencontainers.image.revision"}}' devhub-server:previous 2>/dev/null) || old_label=
restore_tags() { for name in $saved_images; do docker tag "${name%%:*}:previous" "$name"; done; }

# Puts the clone back on the running commit (an ancestor of origin/main: nothing is lost, the next deploy goes
# forward again), points the image tags back at the running images (the build moved them, and a plain `up -d`
# would start the unchecked image), and stops. Used for every failure before the new containers start.
undo_and_fail() {
  git reset --hard --quiet "$old_full" || echo "Could not put the clone back on $old; run: git reset --hard $old" >&2
  restore_tags || echo "Could not tag the running images back (docker images '*:previous')" >&2
  fail "$*"
}

git merge --ff-only --quiet "$target" || fail "git merge --ff-only $target failed; nothing was changed"
new=$(git rev-parse --short HEAD)
if [ "$old" = "$new" ]; then
  echo "No new commit to deploy; rebuilding $new anyway."
else
  echo "Updating $old → $new:"
  git log --oneline "$old..$new"
fi

sh scripts/prod/backup.sh || undo_and_fail "the backup failed; nothing was changed"
# Before the new version migrates: names that clash (letter case, or a folder and a file) would stop migration 0005
# with the server down. `run` replaces the image's CMD (where `alembic upgrade head` lives), so this never migrates;
# --no-deps uses the running database (plan 005 D8).
# The image that runs `names check` is the one start.sh starts (same commit, from the build cache; FR-16).
DEVHUB_COMMIT=$new
export DEVHUB_COMMIT
$compose build server || undo_and_fail "the new server image did not build; the running version was not touched"
$compose run --rm --no-deps server python -m app.cli names check ||
  undo_and_fail "names clash in the data (listed above); the running version was not touched. Rename one of each pair, then deploy again"

if ! sh scripts/prod/start.sh; then
  rev_after=$(schema_revision)
  [ "$saved_count" -eq 2 ] && [ -n "$old_label" ] ||
    fail "the new version did not start, and the running images were not both saved before the deploy, so it is not undone automatically; restore from backups/ (runbook \"Restore\")"
  [ -n "$rev_before" ] && [ -n "$rev_after" ] ||
    fail "the new version did not start, and the schema revision could not be read (before: ${rev_before:-none}, after: ${rev_after:-none}), so it is not undone automatically; restore from backups/ (runbook \"Restore\")"
  [ "$rev_after" = "$rev_before" ] ||
    fail "the new version did not start and the database schema changed ($rev_before → $rev_after), so it is not undone automatically; restore from backups/ (runbook \"Restore\")"
  echo "The new version did not start; the schema is unchanged ($rev_before): starting $old again."
  # This commit's start.sh knows DEVHUB_START_NO_BUILD; the old commit's may not (review): keep a copy before reset.
  grep -qxF "/$start_runner" .git/info/exclude 2>/dev/null || echo "/$start_runner" >>.git/info/exclude || true
  cp scripts/prod/start.sh "$start_runner" || fail "cannot copy start.sh; restore by hand (runbook \"Restore\")"
  git reset --hard --quiet "$old_full" || fail "could not put the clone back on $old; restore by hand (runbook \"Restore\")"
  restore_tags || fail "could not tag the previous images back; restore by hand (runbook \"Restore\")"
  DEVHUB_COMMIT=$old_label DEVHUB_START_NO_BUILD=1 sh "$start_runner" ||
    fail "$new did not start, and $old did not start again either; restore from backups/ (runbook \"Restore\")"
  fail "$new did not start; $old runs again (schema $rev_before unchanged). Fix on develop, then deploy again"
fi

# Each rebuild leaves the previous images behind: remove the dangling ones, and the tags of older versions
# (devhub-server:0.1.0 after 0.3.0), keeping the images now running and the :previous ones (review, plan 006 T11).
docker image prune -f >/dev/null || echo "docker image prune failed; run it later by hand." >&2
current=$($compose config --images 2>/dev/null | tr '\n' ' ') || current=
[ -n "${current# }" ] || { echo "Update done: $new (old images kept: compose config --images answered nothing)"; exit 0; }
docker images --format '{{.Repository}}:{{.Tag}}' --filter reference=devhub-server --filter reference=devhub-proxy |
  while read -r ref; do
    case " $current " in *" $ref "*) continue ;; esac
    case $ref in *:previous | *'<none>'*) continue ;; esac
    docker rmi "$ref" >/dev/null 2>&1 || echo "Could not remove the old image $ref; remove it later by hand." >&2
  done
echo "Update done: $new"
