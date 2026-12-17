#!/usr/bin/env sh
# Production: run ON THE VPS, from the repository folder, by the owner (runbook deploy/CLAUDE.md).
# Needs .env with POSTGRES_PASSWORD, DEVHUB_PUBLIC_URL=https://<domain>, DEVHUB_SITE_ADDRESS=<domain>.
# Builds the same images as dev/stg, applies migrations on start, then checks /api/ready over https.
set -eu
cd "$(dirname "$0")/../.."
[ -f .env ] || { echo "Missing .env (copy .env.example and fill in the production values)." >&2; exit 1; }
docker compose -f compose.yaml -f deploy/compose.prod.yaml up -d --build --wait
url=$(docker compose -f compose.yaml -f deploy/compose.prod.yaml config | grep -m1 'DEVHUB_PUBLIC_URL:' | awk '{print $2}')
curl -fsS "$url/api/ready" && echo && echo "dev-hub is up: $url"
echo "First deploy only: docker compose exec server python -m app.cli create-owner --email <owner email>"
