# deploy/

How dev-hub runs: three containers from `compose.yaml` (repo root), the same images locally and on the VPS.
Rules: `.claude/rules/deploy.md`, `docs/security.md`. Production is reached only by the owner, or with the
owner's approval in the prompt.

## Files

| File | What |
|---|---|
| `../compose.yaml` | `db` (postgres:18.7-alpine, volume `pgdata`), `server` (`server/Dockerfile`, volume `blobs` at `/data`), `proxy` (`web/Dockerfile`: web app + Caddy) |
| `Caddyfile` | Proxy: security headers, `/api/*`, `/mcp` and the OAuth paths (`/.well-known/*`, `/register`, `/authorize`, `/token`, `/revoke`) to `server:8000`, the web app with SPA fallback; TLS when `DEVHUB_SITE_ADDRESS` is a domain |
| `compose.prod.yaml` | Production override: publishes 80/443 only, requires `DEVHUB_PUBLIC_URL` and `DEVHUB_SITE_ADDRESS` |
| `compose.test.yaml` | Postgres on 127.0.0.1:55432 (tmpfs) for integration tests and local development |
| `../.env.example` | Every variable with a comment; copy to `.env` (never committed) |

Only the proxy publishes a port. The proxy runs as uid 1000 (fresh volumes get that owner; volumes made by an
older root image need `chown -R 1000 /data /config` once). The server runs as uid 10001 with a read-only root file system; upload parts
spool to `/data/tmp` on the blob volume. Migrations run at server start (`alembic upgrade head`); a failed
migration stops the container.

## Run locally

```sh
cp .env.example .env            # set POSTGRES_PASSWORD; DEVHUB_HTTP_PORT if 8080 is taken
docker compose up -d --build --wait
docker compose exec server python -m app.cli create-owner --email you@example.com --name "Your Name"   # asks for a password
# open http://localhost:8080 (or the DEVHUB_HTTP_PORT you chose)
```

End-to-end check against a fresh stack (project `devhub-e2e`, its own volumes):
`python scripts/e2e.py` (set `DEVHUB_HTTP_PORT` when 8080 is taken; `--down` removes it afterwards).

## Deploy to the VPS (owner)

1. On the VPS: Docker with the compose plugin; DNS of the domain points at it; ports 80 and 443 open.
2. Copy the repository (or pull it) and create `.env` with `POSTGRES_PASSWORD`, `DEVHUB_PUBLIC_URL=https://<domain>`
   and `DEVHUB_SITE_ADDRESS=<domain>`.
3. `docker compose -f compose.yaml -f deploy/compose.prod.yaml up -d --build --wait`
4. First time only: `docker compose exec server python -m app.cli create-owner --email <owner email>`.
5. Check: `curl -fsS https://<domain>/api/ready`, then sign in, create a project and invite users (Users panel).
6. Connect Claude Code on each computer: `claude mcp add --transport http --scope user dev-hub https://<domain>/mcp`,
   then `claude mcp login dev-hub` (opens the browser; inside a session: `/mcp` → Authenticate). `DEVHUB_PUBLIC_URL` must be exactly the origin users open: it is the OAuth issuer,
   and the address given to `claude mcp add` must be `<DEVHUB_PUBLIC_URL>/mcp` (the resource check refuses others).

## Remote storage (Cloudflare R2 or any S3-compatible service)

Files go to the bucket first and stay on the disk when it fails (ADR 0008). Without
`DEVHUB_STORAGE_REMOTE` the server keeps files on the `blobs` volume only.

1. Cloudflare dashboard → R2 → Create bucket: a name, location Automatic, no jurisdiction (it cannot be
   changed later), no public access, no r2.dev URL. No lifecycle rule is needed: R2 aborts unfinished multipart
   uploads after 7 days by default.
2. R2 → Manage API tokens → Create Account API token: permission "Object Read & Write", "Apply to specific
   buckets only" with this bucket. Copy the Access Key ID, the Secret Access Key (shown once) and the S3
   endpoint `https://<ACCOUNT_ID>.r2.cloudflarestorage.com`.
3. In `.env`: `DEVHUB_STORAGE_REMOTE=s3`, `DEVHUB_S3_ENDPOINT_URL`, `DEVHUB_S3_BUCKET`,
   `DEVHUB_S3_ACCESS_KEY_ID`, `DEVHUB_S3_SECRET_ACCESS_KEY` (`.env.example` lists the optional ones). One bucket
   serves every environment: keys are `<prefix>/<DEVHUB_ENVIRONMENT>/…` (`prod`, `stg` from
   `scripts/stg/start.ps1`, `dev`; the e2e stack never uses these keys).
4. Check the connection without opening `.env` (Docker reads it):
   `docker compose run --rm --no-deps server python -m app.cli storage check` lists the bucket, writes one small
   object `<prefix>/<environment>/_probe/check`, reads it back and compares it.
5. Restart (`up -d`), push a file, then `GET /api/v1/storage` as the owner: `remote.state` is `up`, `waiting`
   is 0. Files the hub already held are sent by the sync job.

While the remote is down uploads still succeed (`remote.state = "down"`, `waiting` grows); files not on the
disk answer 503 `storage_unavailable` until it is back. A wrong setting never stops the server: the status
shows `last_error = "config: <setting>"`.

### Switching provider (R2 → AWS S3 or another)

1. Create the new bucket and a scoped key. 2. Copy with metadata (the SHA-256 is kept in it):
   `rclone copy -M old:<bucket> new:<bucket>`. 3. Check the copy against what the hub recorded:
   `docker compose run --rm --no-deps -e DEVHUB_S3_ENDPOINT_URL=… -e DEVHUB_S3_REGION=… -e DEVHUB_S3_BUCKET=… -e
   DEVHUB_S3_ACCESS_KEY_ID=… -e DEVHUB_S3_SECRET_ACCESS_KEY=… server python -m app.cli storage verify --deep`
   (rclone alone compares only sizes for R2 multipart objects). 4. Put the new keys in `.env`, restart. 5. Run
   `rclone copy -M` once more for objects written in between, then `storage verify` with the live keys. The old
   bucket is never written; delete it only after the owner decides.

## Update

1. Back up first (below). 2. Pull the new code. 3. Same `up -d --build --wait` command; migrations run on start.
4. Check `/api/ready` and the server log: `docker compose logs --tail 100 server`.

## Back up and restore

A backup is the database and the blob volume taken together. With a remote bucket, the bucket holds the
files the volume no longer has (cache evicted); the volume still holds every file waiting for the remote. `scripts/prod/backup.sh` does both into
`backups/` (gitignored), with date and time in the names so a second backup the same day never overwrites the
first. By hand:

```sh
stamp=$(date +%F-%H%M%S)
docker compose exec -T db pg_dump -U devhub -Fc devhub > devhub-$stamp.dump
docker run --rm -v devhub_blobs:/data -v "$PWD":/backup alpine tar czf /backup/blobs-$stamp.tgz -C /data .
```

Scripts for each environment: `scripts/dev/` (hot reload on the host; the first start after `reset` seeds
sample data as users An and Binh, `start-empty.cmd` creates only the admin An; `DEVHUB_PUBLIC_URL` is the Vite
origin `http://localhost:5173`, so connect Claude Code to `http://localhost:5173/mcp`), `scripts/stg/` (the
production images on this machine, port 8088), `scripts/prod/` (`start.sh`, `stop.sh`, `backup.sh`, run on the VPS).
The sign-in of the seeded users is in `.local/<env>/login.txt` (gitignored).

Migration 0004 (plan 003) drops the plan 001 machines and their tokens: after it runs on a server that held data,
every user is an owner of every existing project, and each computer connects again (`claude mcp login dev-hub`,
`devhub login`). Run it on staging or production only with the owner (backup first). Going back from plan 003 is
restoring that backup (below), not `alembic downgrade`: the downgrade of 0004 refuses while any device,
invitation or role exists, since machines cannot hold them (plan 003 I32); only an empty test database passes
`DEVHUB_DOWNGRADE_DROPS_DATA=1`.

Restore into a stopped stack: recreate the volumes, `pg_restore -U devhub -d devhub --clean` from the dump,
untar the blobs into `devhub_blobs`, start. Never run `docker compose down -v` on the VPS: it deletes the data.
