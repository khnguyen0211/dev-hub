#!/usr/bin/env sh
# Continuous deploy (ADR 0017, plan 006): the forced command of the GitHub Actions key in ~devhub/.ssh/authorized_keys
#   restrict,command="/home/devhub/.local/bin/devhub-ci-deploy" ssh-ed25519 AAAA... devhub-ci-deploy
# It is installed OUTSIDE the clone, so it exists before main carries it and a pull never changes it mid-run; after
# each deploy it refreshes itself from the deployed main. The key can run nothing else: the command sent over SSH
# must be "deploy <commit>", or "backup-status" (ADR 0019: prints the status line offsite_backup.sh left, read only,
# for backup-check.yml). For "deploy <commit>":
#   - refuses a commit that is not on origin/main (exit 2);
#   - waits for a deploy already running (one lock, shared with update.sh), then skips when the clone already
#     contains the commit and the server answers the clone's commit (a newer, checked commit is running);
#   - otherwise runs `update.sh <commit>` OF THAT COMMIT (a copy, scripts/prod/.update-runner.sh, ADR 0018), which
#     deploys exactly that commit (never an unchecked newer one).
# update.sh runs in the background with its output in ~/deploy-logs/ on the VPS: a dropped SSH session cannot kill it
# half-way (SIGPIPE), and only its status lines reach the client, since the Actions log of a public repository is
# public and the full log can name projects and files (names check). Exit: 0 deployed or current, 1 failed, 2 refused.
# The last line on success is "DEPLOYED <short commit>", which the workflow checks from outside with smoke_prod.py.
set -eu
repo=${DEVHUB_REPO:-$HOME/dev-hub}
installed=${DEVHUB_CI_DEPLOY_BIN:-$HOME/.local/bin/devhub-ci-deploy}
lock=${DEVHUB_DEPLOY_LOCK:-$HOME/.devhub-deploy.lock}
logs=$HOME/deploy-logs
keep_logs=20
status_lines='^(Running the update\.sh|Current commit|Backup written|Updating |No new commit|no names clash|names clash|dev-hub is up|The server answers|The new version did not start|Update done|update\.sh stopped|Server log:|Backups )'
runner=scripts/prod/.update-runner.sh # git-ignored through .git/info/exclude; update.sh uses the same path

refuse() { echo "ci_deploy refused: $*" >&2; exit 2; }
fail() { echo "ci_deploy failed: $*" >&2; exit 1; }

# The command comes from the SSH client: split it into words without glob expansion, then accept one form only.
set -f
# shellcheck disable=SC2086 # word splitting is the point here; globbing is off
set -- ${SSH_ORIGINAL_COMMAND:-}
set +f
if [ "$#" -eq 1 ] && [ "$1" = backup-status ]; then
  # "BACKUP <ok|failed> <epoch> <time> <detail>", or "BACKUP none 0" before the first run. Reads one file, nothing else.
  status_file=${DEVHUB_BACKUP_STATUS:-$HOME/.devhub-backup-status}
  if [ -s "$status_file" ]; then echo "BACKUP $(head -n 1 "$status_file")"; else echo "BACKUP none 0"; fi
  exit 0
fi
[ "$#" -eq 2 ] && [ "$1" = deploy ] || refuse "expected 'deploy <commit>' or 'backup-status', got '${SSH_ORIGINAL_COMMAND:-}'"
sha=$2
case $sha in *[!0-9a-f]* | '') refuse "not a commit id: $sha" ;; esac
[ "${#sha}" -ge 7 ] && [ "${#sha}" -le 40 ] || refuse "a commit id has 7 to 40 hex digits: $sha"

# One deploy at a time (update.sh by hand takes the same lock); give up before the job's 45 min timeout.
exec 9>"$lock"
flock -w 1500 9 || fail "another deploy held the lock for 25 min"

cd "$repo" || fail "no clone at $repo"
git fetch --quiet origin main || fail "git fetch origin main failed"
git merge-base --is-ancestor "$sha" origin/main 2>/dev/null || refuse "commit $sha is not on origin/main"
sha=$(git rev-parse "$sha")
short=$(git rev-parse --short "$sha")

# Already current: the clone contains the commit and the server answers the clone's commit (start.sh's own check).
# The answered short id is resolved to a full one, so a short id of another length still compares (review #9).
head=$(git rev-parse --short HEAD)
if git merge-base --is-ancestor "$sha" HEAD; then
  url=$(docker compose -f compose.yaml -f deploy/compose.prod.yaml config | grep -m1 'DEVHUB_PUBLIC_URL:' | awk '{print $2}')
  answered=$(curl -fsS --max-time 5 "$url/api/v1/meta" 2>/dev/null |
    sed -n 's/.*"commit":"\{0,1\}\([0-9a-f]*\).*/\1/p') || answered=
  answered_full=
  [ -z "$answered" ] || answered_full=$(git rev-parse --quiet --verify "$answered^{commit}" 2>/dev/null) || answered_full=
  if [ -n "$answered_full" ] && [ "$answered_full" = "$(git rev-parse HEAD)" ]; then
    echo "The server already runs $head, which contains $short; nothing to deploy."
    echo "DEPLOYED $head"
    exit 0
  fi
fi

mkdir -p "$logs"
log=$logs/deploy-$(date +%F-%H%M%S)-$short.log
echo "Deploying $short (full log on the VPS: $log)"
# The deploy steps are those of the commit being deployed, not of the running one (ADR 0018).
grep -qxF "/$runner" .git/info/exclude 2>/dev/null || echo "/$runner" >>.git/info/exclude ||
  fail "cannot write .git/info/exclude in $repo"
git show "$sha:scripts/prod/update.sh" >"$runner" || fail "cannot read scripts/prod/update.sh of $short"
DEVHUB_UPDATE_RUNNER=$sha DEVHUB_DEPLOY_LOCK_HELD=1 nohup sh "$runner" "$sha" >"$log" 2>&1 </dev/null &
pid=$!
# Status lines only; if the client goes away, this pipe dies and update.sh keeps going (it holds the lock, fd 9).
tail -n +1 -f --pid="$pid" "$log" | grep --line-buffered -E "$status_lines" || true
if wait "$pid"; then rc=0; else rc=$?; fi
# shellcheck disable=SC2012 # names are ours (deploy-<date>-<sha>.log)
ls -1t "$logs"/deploy-*.log 2>/dev/null | tail -n +$((keep_logs + 1)) | xargs -r rm -f
[ "$rc" -eq 0 ] || fail "update.sh stopped (exit $rc); read $log on the VPS"

# The forced command follows main: a change to this script takes effect from the next deploy.
if [ -f scripts/prod/ci_deploy.sh ] && ! cmp -s scripts/prod/ci_deploy.sh "$installed"; then
  install -m 755 scripts/prod/ci_deploy.sh "$installed" && echo "Refreshed $installed from main." ||
    echo "Could not refresh $installed; copy scripts/prod/ci_deploy.sh there by hand." >&2
fi
echo "DEPLOYED $(git rev-parse --short HEAD)"
