#!/usr/bin/env sh
# Production: run ON THE VPS, from the repository folder, by the owner (runbook deploy/CLAUDE.md).
# Needs .env with POSTGRES_PASSWORD, DEVHUB_PUBLIC_URL=https://<domain>, DEVHUB_SITE_ADDRESS=<domain>.
# Builds the same images as the local stack and e2e.py, applies migrations on start, then waits until /api/ready answers over https.
# Exits 1 when it never does, so update.sh stops (plan 004 D12 F1, F2).
set -eu
cd "$(dirname "$0")/../.."
[ -f .env ] || { echo "Missing .env (copy .env.example and fill in the production values)." >&2; exit 1; }
compose() { docker compose -f compose.yaml -f deploy/compose.prod.yaml "$@"; }

# The image carries the commit it was built from (plan 005 FR-16); update.sh passes the one it pulled.
DEVHUB_COMMIT=${DEVHUB_COMMIT:-$(git rev-parse --short HEAD)}
export DEVHUB_COMMIT
# DEVHUB_START_NO_BUILD=1: start the images already tagged (update.sh, when it starts the previous version again
# after a failed deploy, ADR 0018); otherwise build them from the clone.
if [ -n "${DEVHUB_START_NO_BUILD:-}" ]; then
  compose up -d --no-build --wait
else
  compose up -d --build --wait
fi
url=$(compose config | grep -m1 'DEVHUB_PUBLIC_URL:' | awk '{print $2}')

# `up --wait` only waits for the proxy's internal health check; Caddy gets the TLS certificate in the background,
# so the first https answer can take a while on a new domain. Try every 3 s for up to 90 s.
tries=0
until last_error=$(curl -fsS --max-time 5 -o /dev/null "$url/api/ready" 2>&1); do
  tries=$((tries + 1))
  if [ "$tries" -ge 30 ]; then
    echo "dev-hub did not answer $url/api/ready within 90 s. Last error: $last_error" >&2
    echo "Check DNS (getent hosts <domain>), then the logs:" >&2
    echo "  docker compose -f compose.yaml -f deploy/compose.prod.yaml logs --tail 100 proxy server" >&2
    exit 1
  fi
  sleep 3
done
meta=$(curl -fsS --max-time 5 "$url/api/v1/meta") || { echo "$url/api/v1/meta did not answer; see the server's logs." >&2; exit 1; }
answered=$(printf '%s' "$meta" | sed -n 's/.*"commit":"\{0,1\}\([0-9a-f]*\).*/\1/p')
# Short ids of one commit can differ in length (git lengthens them as the repository grows): one must start the other.
same_commit() { [ -n "$1" ] && [ -n "$2" ] && { case $1 in "$2"*) true ;; *) case $2 in "$1"*) true ;; *) false ;; esac ;; esac; }; }
if ! same_commit "$answered" "$DEVHUB_COMMIT"; then
  echo "The server answers commit ${answered:-none}, expected $DEVHUB_COMMIT; the new container did not replace the old one." >&2
  echo "  docker compose -f compose.yaml -f deploy/compose.prod.yaml ps; ... logs --tail 100 server" >&2
  exit 1
fi
echo "dev-hub is up: $url (commit $DEVHUB_COMMIT)"
echo "First deploy only: docker compose exec server python -m app.cli create-owner --email <owner email> --name \"<name>\""
