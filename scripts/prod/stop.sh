#!/usr/bin/env sh
# Production: stops the containers ON THE VPS. Data stays in the volumes.
# Never add -v here: `docker compose down -v` deletes the database and the files.
set -eu
cd "$(dirname "$0")/../.."
docker compose -f compose.yaml -f deploy/compose.prod.yaml stop
