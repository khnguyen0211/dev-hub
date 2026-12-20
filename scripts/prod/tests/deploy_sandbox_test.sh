#!/usr/bin/env bash
# Sandbox test of scripts/prod/update.sh, start.sh, backup.sh and ci_deploy.sh (ADR 0018, plan 006 T12): a bare
# origin with four commits, a clone, stub docker and curl on PATH, HOME in a temporary folder. Never touches a real
# clone, container or log; runs on Linux (CI job `scripts`, or the VPS): needs git, flock, GNU tail.
# Usage: bash scripts/prod/tests/deploy_sandbox_test.sh [folder holding update.sh start.sh backup.sh ci_deploy.sh]
# Exit 0 when every case passes. The cases: deploy, the target's update.sh runs, build / names / start failures,
# rollback only with an unchanged schema, by hand, unknown commit, ci_deploy skip / deploy / failure / refusals.
set -u
src=$(cd "${1:-$(dirname "$0")/..}" && pwd)
S=$(mktemp -d /tmp/devhub-sbx-XXXX)
export HOME=$S/home STATE=$S/state
export DEVHUB_MIN_FREE_GB=0 # the real disk guard is the VPS's; a CI runner may have less than 15 GB free
mkdir -p "$HOME/.local/bin" "$STATE" "$S/bin"
pass=0; failn=0
ok() { echo "PASS  $*"; pass=$((pass + 1)); }
ko() { echo "FAIL  $*"; failn=$((failn + 1)); }

# --- stubs -------------------------------------------------------------------------------------------------------
cat >"$S/bin/docker" <<'EOF'
#!/usr/bin/env bash
# Stub docker: state in $STATE (running commit, schema revision, images, flags), calls logged to $STATE/calls.
echo "docker $*" >>"$STATE/calls"
flag() { [ -e "$STATE/$1" ]; }
if [ "$1" = compose ]; then
  shift; while [ "${1:-}" = -f ]; do shift 2; done
  case "$1" in
    exec)
      case "$*" in
        *psql*) cat "$STATE/rev" ;;
        *pg_dump*) echo dump ;;
      esac ;;
    ps) flag no-containers && exit 0; [ "$3" = server ] && echo cid-server; [ "$3" = proxy ] && echo cid-proxy; true ;;
    build) flag fail-build && exit 1; echo "built $DEVHUB_COMMIT" >"$STATE/built" ;;
    run) flag fail-names && { echo "names clash: A vs a"; exit 1; }; echo "no names clash" ;;
    up)
      if [[ "$*" == *--no-build* ]]; then echo "$DEVHUB_COMMIT" >"$STATE/running"; exit 0; fi
      flag migrate-on-up && echo rev-new >"$STATE/rev"
      flag fail-up && exit 1
      # long-ids: the image answers a longer short id than the one start.sh expects (git lengthens them over time).
      if flag long-ids; then git rev-parse --short=10 "$DEVHUB_COMMIT" >"$STATE/running"; else echo "$DEVHUB_COMMIT" >"$STATE/running"; fi ;;
    config)
      if [ "${2:-}" = --images ]; then printf 'postgres:18.7-alpine\ndevhub-server:0.3.0\ndevhub-proxy:0.3.0\n'
      else echo "      DEVHUB_PUBLIC_URL: https://sbx.example"; fi ;;
  esac
  exit 0
fi
case "$1" in
  inspect) case "$*" in *image.revision*) cat "$STATE/label" ;; *Config.Image*cid-server*) echo devhub-server:0.3.0 ;; *Config.Image*cid-proxy*) echo devhub-proxy:0.3.0 ;;
           *cid-server*) echo sha256:oldserver ;; *cid-proxy*) echo sha256:oldproxy ;; esac ;;
  tag) [ "$2" = sha256:oldproxy ] && [ -e "$STATE/proxy-image-gone" ] && { echo "No such image: $2" >&2; exit 1; }
       echo "$2 -> $3" >>"$STATE/tags" ;;
  images) printf 'devhub-server:0.3.0\ndevhub-server:0.1.0\ndevhub-server:previous\ndevhub-proxy:0.3.0\ndevhub-proxy:0.1.0\n' ;;
  rmi) echo "$2" >>"$STATE/rmi" ;;
  image) ;;
  run) for a in "$@"; do case $a in /backup/blobs-*) : >"backups/${a#/backup/}" ;; esac; done ;;
esac
exit 0
EOF
cat >"$S/bin/curl" <<'EOF'
#!/usr/bin/env bash
for a in "$@"; do url=$a; done
case $url in
  */api/ready) exit 0 ;;
  */api/v1/meta) printf '{"server_version":"0.3.0","commit":"%s"}' "$(cat "$STATE/running")" ;;
esac
EOF
chmod +x "$S/bin/docker" "$S/bin/curl"
export PATH=$S/bin:$PATH

# --- repositories: bare origin with c1 c2 c3 c4 (c3's update.sh prints a marker) --------------------------------
git init -q --bare -b main "$S/origin.git"
git init -q -b main "$S/work"; cd "$S/work" || exit 1
git config user.email sbx@example; git config user.name sbx
mkdir -p scripts/prod deploy
cp "$src"/update.sh "$src"/start.sh "$src"/backup.sh "$src"/ci_deploy.sh scripts/prod/
echo "services: {}" >compose.yaml; echo "services: {}" >deploy/compose.prod.yaml; echo "backups/" >.gitignore
echo ".env" >>.gitignore
commit() { echo "$1" >"file-$1"; git add -A; git commit -qm "$1"; }
commit c1; git remote add origin "$S/origin.git"; git push -q origin main
git clone -q "$S/origin.git" "$S/clone"; touch "$S/clone/.env"
commit c2
# shellcheck disable=SC2016 # $old is text of the script being edited, not a variable here
sed -i 's/^echo "Current commit: \$old"$/echo "Current commit: $old"; echo MARKER-C3-UPDATE/' scripts/prod/update.sh
commit c3; commit c4; git push -q origin main
c() { git -C "$S/work" rev-parse "$1"; }
s() { git -C "$S/work" rev-parse --short "$1"; }
C1=$(c HEAD~3); C2=$(c HEAD~2); C3=$(c HEAD~1); C4=$(c HEAD)
cd "$S/clone" || exit 1
reset_state() { sleep 1; rm -f "$STATE"/{fail-*,migrate-on-up,long-ids,calls,tags,rmi,built}; echo rev-1 >"$STATE/rev"; echo "$1" >"$STATE/running"; echo "$1" >"$STATE/label"; }
head_is() { [ "$(git rev-parse HEAD)" = "$1" ]; }
upd() { DEVHUB_DEPLOY_LOCK=$S/lock sh scripts/prod/update.sh "$@" >"$S/out" 2>&1; }

# 1. happy path c1 → c2; old image tags removed, current and :previous kept; backup written
reset_state "$(s "$C1")"
if upd "$C2" && head_is "$C2" && [ "$(cat "$STATE/running")" = "$(s "$C2")" ] && grep -q 'devhub-server:0.1.0' "$STATE/rmi" &&
   ! grep -qE '0\.3\.0|previous' "$STATE/rmi" && grep -q 'sha256:oldserver -> devhub-server:previous' "$STATE/tags" &&
   ls backups/devhub-*.dump >/dev/null 2>&1 && [ -z "$(git status --porcelain)" ]; then ok "1 deploy c2, old tags removed, clone clean"
else ko "1"; cat "$S/out"; fi

# 2. the target's update.sh runs (c3 prints a marker; the clone's c2 version does not)
reset_state "$(s "$C2")"
if upd "$C3" && grep -q MARKER-C3-UPDATE "$S/out" && grep -q "Running the update.sh of" "$S/out" && head_is "$C3"; then ok "2 target's update.sh runs"
else ko "2"; cat "$S/out"; fi

# 3. build fails → clone back on c3, running untouched
reset_state "$(s "$C3")"; touch "$STATE/fail-build"
if ! upd "$C4" && head_is "$C3" && [ "$(cat "$STATE/running")" = "$(s "$C3")" ] && grep -q "did not build" "$S/out"; then ok "3 build failure puts the clone back"
else ko "3"; cat "$S/out"; fi

# 4. names check fails → clone back
reset_state "$(s "$C3")"; touch "$STATE/fail-names"
if ! upd "$C4" && head_is "$C3" && grep -q "names clash" "$S/out" && grep -q 'devhub-server:previous -> devhub-server:0.3.0' "$STATE/tags"; then ok "4 names clash puts the clone and the image tags back"
else ko "4"; cat "$S/out"; fi

# 5. start fails, schema unchanged → previous images start again, clone back
reset_state "$(s "$C3")"; touch "$STATE/fail-up"
if ! upd "$C4" && head_is "$C3" && [ "$(cat "$STATE/running")" = "$(s "$C3")" ] && grep -q "runs again" "$S/out" &&
   grep -q 'devhub-server:previous -> devhub-server:0.3.0' "$STATE/tags" && grep -q -- '--no-build' "$STATE/calls"; then ok "5 failed start, same schema: rolled back"
else ko "5"; cat "$S/out"; fi

# 5b. the proxy's image record is gone (containerd store, container not recreated): saved by name, rollback works
reset_state "$(s "$C3")"; git reset -q --hard "$C3"; touch "$STATE/fail-up" "$STATE/proxy-image-gone"
if ! upd "$C4" && head_is "$C3" && grep -q "runs again" "$S/out" && grep -q 'devhub-proxy:0.3.0 -> devhub-proxy:previous' "$STATE/tags" &&
   grep -q 'sha256:oldserver -> devhub-server:previous' "$STATE/tags"; then ok "5b proxy image record gone: saved by name, rolled back"
else ko "5b"; cat "$S/out"; fi
rm -f "$STATE/proxy-image-gone"

# 6. start fails after migrating → no automatic rollback, says restore
reset_state "$(s "$C3")"; touch "$STATE/fail-up" "$STATE/migrate-on-up"
if ! upd "$C4" && grep -q "schema changed (rev-1 → rev-new)" "$S/out" && ! grep -q -- '--no-build' "$STATE/calls" && head_is "$C4"; then ok "6 failed start, schema changed: no rollback, restore asked, clone on the migrated commit"
else ko "6"; cat "$S/out"; fi
git reset -q --hard "$C3"

# 7. manual update.sh without a commit deploys the tip c4
reset_state "$(s "$C3")"
if upd && head_is "$C4" && [ "$(cat "$STATE/running")" = "$(s "$C4")" ]; then ok "7 by hand: tip of main"
else ko "7"; cat "$S/out"; fi

# 8. a commit not on origin/main is refused, nothing changes
reset_state "$(s "$C4")"
if ! upd 0123456789abcdef0123456789abcdef01234567 && head_is "$C4" && grep -q "not on origin/main" "$S/out"; then ok "8 unknown commit refused"
else ko "8"; cat "$S/out"; fi

# 13. the new image answers a longer short id than git's --short: start.sh still accepts it
reset_state "$(s "$C3")"; touch "$STATE/long-ids"; git reset -q --hard "$C3"
if upd "$C4" && head_is "$C4" && grep -q "dev-hub is up" "$S/out"; then ok "13 longer short id accepted"
else ko "13"; cat "$S/out"; fi

# 14. no saved images (nothing ran before): a failed start is not rolled back, and says why
reset_state "$(s "$C3")"; git reset -q --hard "$C3"; touch "$STATE/fail-up" "$STATE/no-containers"
if ! upd "$C4" && grep -q "not both saved" "$S/out" && ! grep -q -- '--no-build' "$STATE/calls"; then ok "14 nothing saved: no rollback, clear message"
else ko "14"; cat "$S/out"; fi
rm -f "$STATE/no-containers"

# 15. backup retention: 25 old pairs → the newest 20 stay; then the size cap removes the oldest, never the newest
git reset -q --hard "$C4"; rm -rf backups; mkdir -p backups
for i in $(seq 10 34); do : >"backups/devhub-2020-01-01-0000$i.dump"; : >"backups/blobs-2020-01-01-0000$i.tgz"; done
sleep 1; sh scripts/prod/backup.sh >"$S/out" 2>&1
count=$(find backups -name 'devhub-*.dump' | wc -l)
rm -rf backups; mkdir -p backups
for i in 11 12 13; do : >"backups/devhub-2020-01-01-0000$i.dump"; fallocate -l 400M "backups/blobs-2020-01-01-0000$i.tgz"; done
sleep 1; DEVHUB_BACKUPS_MAX_GB=1 sh scripts/prod/backup.sh >>"$S/out" 2>&1
left=$(find backups -name 'devhub-*.dump' | wc -l)
if [ "$count" -eq 20 ] && [ "$left" -eq 3 ] && [ ! -e backups/devhub-2020-01-01-000011.dump ] &&
   [ -e backups/devhub-2020-01-01-000013.dump ] && grep -q "over 1 GB" "$S/out"; then ok "15 backups: 20 kept, size cap drops the oldest"
else ko "15 (count $count, left $left)"; cat "$S/out"; ls backups; fi
rm -rf backups

# --- ci_deploy.sh (forced command) ----------------------------------------------------------------------------
cp "$src/ci_deploy.sh" "$HOME/.local/bin/devhub-ci-deploy"
ci() { SSH_ORIGINAL_COMMAND="$1" DEVHUB_REPO=$S/clone sh "$HOME/.local/bin/devhub-ci-deploy" >"$S/out" 2>&1; }

# 9. skip: the server answers a short id of another length than git's --short
git reset -q --hard "$C2"; reset_state "$(git rev-parse --short=10 HEAD)"
if ci "deploy $C1" && grep -q "nothing to deploy" "$S/out" && grep -q "^DEPLOYED " "$S/out"; then ok "9 skip with a 10-char short id"
else ko "9"; cat "$S/out"; fi

# 10. deploy through the forced command runs the target's update.sh (c3 marker) and ends DEPLOYED <c3>
reset_state "$(s "$C2")"
if ci "deploy $C3" && grep -q "MARKER-C3-UPDATE" "$HOME"/deploy-logs/*.log && grep -q "^DEPLOYED $(s "$C3")$" "$S/out" &&
   [ -z "$(git status --porcelain)" ]; then ok "10 ci_deploy runs the target's update.sh"
else ko "10"; cat "$S/out"; fi

# 11. ci_deploy with a failing start reports exit 1 and keeps c3 running
reset_state "$(s "$C3")"; touch "$STATE/fail-up"
ci "deploy $C4"; rc=$?
if [ "$rc" -eq 1 ] && [ "$(cat "$STATE/running")" = "$(s "$C3")" ] && grep -q "ci_deploy failed" "$S/out" && ! grep -q "^DEPLOYED" "$S/out"; then ok "11 ci_deploy failure: exit 1, c3 runs"
else ko "11 (rc $rc)"; cat "$S/out"; fi

# 12. malformed commands still refused (exit 2)
bad=0; for cmd in "" "ls" "deploy" "deploy xyz1234" "deploy $C1; id"; do ci "$cmd"; [ $? -eq 2 ] || bad=1; done
if [ "$bad" -eq 0 ]; then ok "12 malformed commands refused"; else ko "12"; fi

echo "pass $pass, fail $failn"
rm -rf "$S"
[ "$failn" -eq 0 ]
