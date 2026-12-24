# deploy/

How dev-hub runs: three containers from `compose.yaml` (repo root), the same images locally and on the VPS.
Rules: `.claude/rules/deploy.md`, `docs/security.md`. Production is reached only by the owner, or with the
owner's approval in the prompt.

## Files

| File | What |
|---|---|
| `../compose.yaml` | `db` (postgres:18.7-alpine, volume `pgdata`), `server` (`server/Dockerfile`, volume `blobs` at `/data`), `proxy` (`web/Dockerfile`: web app + Caddy) |
| `Caddyfile` | Proxy: security headers, `/api/*`, `/mcp` and the OAuth paths (`/.well-known/*`, `/register`, `/authorize`, `/token`, `/revoke`) to `server:8000`, the web app with SPA fallback, `/` as the landing page for visitors without a session when `DEVHUB_LANDING=on`; TLS when `DEVHUB_SITE_ADDRESS` is a domain |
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

## What runs in Docker on the PC (ADR 0034)

There are two environments: development on the PC and production on the VPS. Test stacks are not environments: a script makes them and takes them away.

| Compose project | Made by | Holds | Stays |
|---|---|---|---|
| `devhub-dev` | `scripts/dev/start.ps1` | Postgres only (:55433); server and web run on the host with hot reload, so a code change builds no image | Yes, `scripts/dev/reset.ps1` removes it |
| `devhub-test` | `check.py --full` | Postgres in memory (:55432) for the integration tests | Until Docker stops; no data on the disk |
| `devhub-e2e` | `scripts/e2e.py` | The whole product from the production images | Removed with `--down` |
| `devhub-rehearsal` | `scripts/upgrade_rehearsal.py` | The same, old code and new code in turn (:8091) | Always removed |
| `devhub` | `docker compose up` by hand; on the VPS this is production | The whole product (:8080) | Until `docker compose down -v`, on the PC only |

**Disk.** Only the last three build images. Both Dockerfiles keep the libraries in a layer of their own that our code and our version number do
not touch: one changed line stores about 1 MB of build cache, not 228. `e2e.py` and `upgrade_rehearsal.py` remove the images of older
versions at their end. The build cache is Docker's, for all projects of the PC: Docker Desktop → Settings → Docker Engine →
`"builder": {"gc": {"enabled": true, "defaultKeepStorage": "5GB"}}` (it comes with 20GB). Look with `docker system df`, clear with
`docker builder prune`. Not `docker system prune`: it also removes the stopped containers of other projects, and what is stored only in them.

## Deploy on Akamai (owner)

Production is one Linode behind the owner's domain (ADR 0012, plan 004). **Every step is the owner's**: the agent
never logs in to the server or the accounts. Never paste `.env` values, keys or passwords into a chat.
`<domain>` is the production domain (plan 004 requirements §9), `<ip>` the Linode's IPv4.

1. **Akamai Cloud Manager.**
   - Firewalls → Create: `devhub-fw` from the "Public Firewall Template" (SSH + ICMP, inbound policy DROP), then add
     inbound rules TCP 80, TCP 443 and UDP 443 from all IPv4 and IPv6. SSH from any address is the recommendation
     (your address changes; key-only login is the control).
   - Linodes → Create: region `SG, Singapore 2 (sg-sin-2)`, image Ubuntu 24.04 LTS, Shared CPU → Linode 4 GB, label
     `devhub-prod-sg`, a strong root password, **your SSH public key ticked**, Disk Encryption on, Backups off (plan 004
     §9.2: a test server; `backup.sh` + `scp` instead), firewall `devhub-fw`.
2. **Bootstrap**, from your PC: `scp scripts/prod/bootstrap.sh root@<ip>:/root/`, then `ssh root@<ip>` and
   `bash bootstrap.sh`. It installs updates, swap, the user `devhub` (asks for its sudo password), Docker, log
   rotation and ufw. At step 9 open a **second terminal**, run `ssh devhub@<ip>`, and type `yes` in the first one
   only when that works; it then turns off root login and passwords. Reboot when it says so. Locked out: Cloud
   Manager → the Linode → Launch LISH Console. Running it again is safe.
3. **Deploy key**, as `devhub`: `ssh-keygen -t ed25519 -f ~/.ssh/github_devhub -N ""`, then GitHub → the repository
   → Settings → Deploy keys → Add deploy key, paste the content of `~/.ssh/github_devhub.pub`, **Allow write access
   off**. Create `~/.ssh/config` with three lines: `Host github.com`, `  IdentityFile ~/.ssh/github_devhub`,
   `  IdentitiesOnly yes`. Trust GitHub's host key only after checking it: `ssh-keyscan -t ed25519 github.com >>
   ~/.ssh/known_hosts`, then `ssh-keygen -lf ~/.ssh/known_hosts` must show the ED25519 fingerprint published at
   docs.github.com → "GitHub's SSH key fingerprints". Then `git clone git@github.com:<owner>/<repo>.git ~/dev-hub &&
   cd ~/dev-hub && git checkout main`.
4. **`.env`**: `cp .env.example .env && chmod 600 .env`, then edit it on the VPS (`nano .env`):
   `POSTGRES_PASSWORD` = the output of `openssl rand -base64 32`, `DEVHUB_PUBLIC_URL=https://<domain>`,
   `DEVHUB_SITE_ADDRESS=<domain>`, `DEVHUB_STORAGE_REMOTE=s3` and the R2 values (section "Remote storage" below;
   the same bucket as before, objects go under `devhub/prod/`).
5. **R2 check**: `docker compose run --rm --no-deps server python -m app.cli storage check` → PASS. Steps 1–5 need
   no domain yet.
6. **DNS** (Cloudflare → the domain → DNS → Records): an **A** record for `<domain>` → `<ip>`, proxy status
   **DNS only** (grey cloud). No AAAA record for now: Let's Encrypt would try IPv6 first (plan 004 D12 F8). On the
   VPS, `getent hosts <domain>` must show `<ip>` before step 7.
7. **Start**: `sh scripts/prod/start.sh`. It builds the images (a few minutes the first time), starts the stack,
   waits until `https://<domain>/api/ready` answers (Caddy gets the certificate) and exits 1 if it never does.
8. **Admin user**: `docker compose exec server python -m app.cli create-owner --email <your e-mail> --name "<name>"`
   (asks for the password).
9. **Smoke test**, on your PC: `python scripts/smoke_prod.py https://<domain>` → `GREEN`. Then:
   - Web: sign in at `https://<domain>`, create a project.
   - Claude Code: `claude mcp add --transport http --scope user dev-hub https://<domain>/mcp`, then
     `claude mcp login dev-hub` (or `/mcp` → dev-hub → Authenticate) → sign in, name the device, Allow.
     `DEVHUB_PUBLIC_URL` must be exactly the origin you open: it is the OAuth issuer, and the address given to
     `claude mcp add` must be `<DEVHUB_PUBLIC_URL>/mcp` (the resource check refuses others).
   - CLI: `devhub login https://<domain>`, then publish a build and pull it into an empty folder.
   - Storage: `https://<domain>/api/v1/storage` in the signed-in browser shows `remote.state = "up"`, `waiting = 0`.
   - Optional: add the AAAA record (→ the Linode's IPv6) and run the smoke test again.

Invite other users from the project's Users panel; each computer connects as in step 9.

Steps 5 and 8 use plain `docker compose` on purpose: `run --no-deps` and `exec` need neither the published ports nor
the production values of the override. Every command that starts the stack (`up`) goes through `start.sh` or
`update.sh`, which add `-f deploy/compose.prod.yaml`; a plain `docker compose up` on the VPS would publish 8080.

Upkeep: unattended upgrades install Ubuntu's security fixes but never reboot, and do not update Docker's packages.
Once a month: `sudo apt-get update && sudo apt-get -y upgrade`, then `sudo reboot` when
`/var/run/reboot-required` exists (the containers start again by themselves).

## The landing page (plan 011)

`/` shows the landing page of dev-hub.cloud to a browser without a session cookie when `.env` says `DEVHUB_LANDING=on`; it is off by default, because the page is
about our own installation. On the VPS, once a release that has the page runs: add the line, then `sh scripts/prod/start.sh` (a changed variable makes the
proxy container again). Check: a private window at `https://<domain>/` shows the page, the signed-in browser its project. Off again: `DEVHUB_LANDING=off` and
`start.sh`; no release is needed. Signed-out users sign in at `https://<domain>/login`; the page has no link to it (owner).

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
   serves every environment: keys are `<prefix>/<DEVHUB_ENVIRONMENT>/…` (`prod`, or `dev`
   from `scripts/dev/start.ps1`; the e2e stack never uses these keys).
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

## E-mail (Resend, ADR 0023, plan 008)

The server e-mails the invitation link when `DEVHUB_MAIL_PROVIDER=resend`; without it everything works as before (the owner copies the
link). A mail that cannot be sent never fails an invitation: the web shows one red toast and the link is there. Resend Free (looked up
2026-12-20): 3,000 mails a month, 100 a day, 3 domains.

1. **Resend** → Domains → Add `dev-hub.cloud` (any region). Add every DNS record the page lists at the domain's DNS provider (names are
   relative: `send`, `resend._domainkey`, not the full name), plus the optional DMARC record: TXT `_dmarc` = `v=DMARC1; p=none;`. Wait until the
   domain says **Verified** (Restart re-checks). Domains → the domain → Configuration: open and click tracking **off** (the default; a click
   tracker would rewrite the invitation link).
2. **API Keys** → Create: permission **Sending access**, domain `dev-hub.cloud`. The key starts with `re_` and is shown once.
3. On the VPS, `nano .env` (never paste the key in a chat): `DEVHUB_MAIL_PROVIDER=resend`, `DEVHUB_MAIL_FROM=DevHub <invite@dev-hub.cloud>`,
   `DEVHUB_RESEND_API_KEY=re_…`. Then `sh scripts/prod/start.sh`.
4. **Try it**: the web → a project → Users → invite a second address of yours. A green toast "Invitation e-mailed to …" and the mail arrives;
   in the mail client "show original" shows SPF, DKIM and DMARC as PASS.
5. **A red toast** ("Could not send the e-mail"): `docker compose -f compose.yaml -f deploy/compose.prod.yaml logs server | grep "mail not sent"`
   shows the provider, the HTTP `status` and an error `name` (no address, link or key): `403` the domain is not verified yet, or the account may
   only send test mail to itself; `401` wrong or restricted key; `429` the daily or monthly quota; `422` or `400` an address Resend refuses;
   `network` or `timeout` Resend cannot be reached. The invitation and its link exist anyway: copy the link from the page.
6. **Off again**: empty `DEVHUB_MAIL_PROVIDER` in `.env`, `sh scripts/prod/start.sh`. No data to clean (the mail service keeps none).

Before the domain is verified, `DEVHUB_MAIL_FROM=DevHub <onboarding@resend.dev>` sends only to the e-mail of your own Resend account. On the
owner's PC, `scripts/dev/start.ps1` copies the four `DEVHUB_MAIL_*` and `DEVHUB_RESEND_*` names from the repository `.env` into the dev
server (a value is never printed); the e2e stack never uses them (it talks to its own stand-in inside the server container).

## Continuous deploy (ADR 0017, 0018, plan 006)

A push to `main` deploys itself: `check` passes (full checks with Postgres, e2e S1–S26 with the browser walks and the UI layout check,
shellcheck, actionlint, the deploy sandbox test, the image build) → `.github/workflows/deploy.yml` (environment
`production`) asks `scripts/deploy_changes.py` whether anything production runs changed since the commit the server
answers (docs, plans, mockups, evals, plugin, CI and harness files do not count; a manual run skips this check) → runs
`ssh … "deploy <commit>"` → the VPS runs the forced command `~/.local/bin/devhub-ci-deploy` (a copy of
`scripts/prod/ci_deploy.sh`) → the `update.sh` **of that commit** (copied to `scripts/prod/.update-runner.sh`,
ignored through `.git/info/exclude`) → the runner runs `smoke_prod.py --commit` (the running commit when skipped).
A failed run opens the GitHub issue "Production deploy failed" (or comments on the open one); the next green run
closes it. A redeploy by hand:
GitHub → Actions → deploy → Run workflow, branch `main` (refused unless `check` passed for that commit; when the
server already runs that commit the VPS answers "nothing to deploy" and restarts nothing: after a `.env` change run
`sh scripts/prod/start.sh` on the VPS instead). Each run
deploys exactly its commit (`update.sh <commit>`). The Actions log (public: the repository is public) shows only
`update.sh`'s status lines; the full log is `~/deploy-logs/deploy-<date>-<commit>.log` on the VPS (newest 20), named
in the run. `update.sh` runs detached, so cancelling the run does not stop a deploy half-way. One lock
(`~/.devhub-deploy.lock`) covers CI and `update.sh` by hand. A failed run is red; the table under "Update" says what
to do.

| Piece | Where |
|---|---|
| GitHub environment `production` | Settings → Environments; deployment branches: `main` only. Secrets `DEPLOY_SSH_KEY` (private key), `DEPLOY_HOST`, `DEPLOY_USER`, `DEPLOY_KNOWN_HOSTS` (the line of `ssh-keyscan -t ed25519 <ip>`, after its fingerprint matched `ssh-keygen -lF <ip>` on the PC) |
| Forced command | `~devhub/.ssh/authorized_keys`: `restrict,command="/home/devhub/.local/bin/devhub-ci-deploy" ssh-ed25519 AAAA… devhub-ci-deploy` |
| Installed script | `install -m 755 scripts/prod/ci_deploy.sh ~/.local/bin/devhub-ci-deploy` (once; later deploys refresh it from `main`) |

Rotate the key: `ssh-keygen -t ed25519 -N "" -C devhub-ci-deploy -f <tmp>/id` on the PC, replace the
`devhub-ci-deploy` line on the VPS, `gh secret set DEPLOY_SSH_KEY --env production < <tmp>/id`, delete `<tmp>`.
Stop continuous deploy: delete that line (the runs then fail at SSH), or disable the workflow in Actions.

## Update (owner, on the VPS)

The same steps by hand, when Actions is down: `cd ~/dev-hub && sh scripts/prod/update.sh` (the tip of `main`; it
first switches to the `update.sh` of that commit). It refuses on a changed working tree, a branch other than `main`
or less than 15 GB free; then fast-forwards to the commit, backs up (`backup.sh`), builds the new server image and
runs `python -m app.cli names check` in it against the running database (read only, never migrates), then rebuilds
and starts (`start.sh`) and waits for `/api/ready`. It stops at the first failure and prints the log command. The
clone's HEAD is always the commit that runs: a failure before the start puts the clone back. Before the deploy it
tags the running images `devhub-server:previous` and `devhub-proxy:previous` and reads the schema revision
(`alembic_version`); when the new version does not start and the revision did not change, it starts the previous
images again (`DEVHUB_START_NO_BUILD=1 start.sh`) and still reports the failure. After a good deploy it removes tags
of older versions (`devhub-server:0.1.0`). Migrations
run at server start. The image carries the commit it was built from (`DEVHUB_COMMIT`, plan 005 FR-16): `start.sh`
stops unless `/api/v1/meta` answers the commit just pulled, and the web rail shows `0.3.1 · <commit>`. After the
update, from the PC: `python scripts/smoke_prod.py https://dev-hub.cloud --commit <commit>`.

| `update.sh` stops with | Then |
|---|---|
| "names clash in the data (listed above)" | The old containers keep running on the old image and schema; the clone is back on the old commit. Rename one of each listed pair (web, or `devhub` push and delete), then deploy again (Actions → deploy → Run workflow) |
| "the new server image did not build" | Nothing changed (the clone is back on the old commit); read the build output, fix on `develop`, deploy again |
| "<new> did not start; <old> runs again (schema … unchanged)" | Production is back on the old version. Read the full log (`~/deploy-logs/`) and the server's logs, fix on `develop`, deploy again |
| "the new version did not start and the database schema changed" | Not undone automatically (old code is never started on a newer schema). From 0005 to 0006 (release 0.3.1): "Back from schema 0006" below, which loses nothing. Any other schema: restore the backup this run wrote (below), or fix forward on `develop` |
| "<x> did not start, and <y> did not start again either" | Restore from `backups/` (below) |
| nothing: it runs, but behaves wrongly | `git revert` on `develop`, then a release. The revert keeps `server/migrations/versions/0006_run_counter_and_search_vector.py`: without that file older code cannot start on schema 0006 |
| "the server answers commit <x>, expected <y>" | The new container did not replace the old one: `docker compose -f compose.yaml -f deploy/compose.prod.yaml ps`, then the server's logs |
Going back to an older commit is a restore (below), never an older commit on the newer database; the one exception is the
next paragraph. Then run the smoke test from the PC.

**Back from schema 0006** (plan 009 D8.3; every step rehearsed by `scripts/upgrade_rehearsal.py`), in the clone on the VPS.
Stop the server first: a server that fails to start restarts by itself and migrates to 0006 again.

```sh
C="docker compose -f compose.yaml -f deploy/compose.prod.yaml"
$C stop server
$C run --rm --no-deps server alembic downgrade 0005
$C exec -T db psql -U devhub -d devhub -tAc "select version_num from alembic_version"   # must say 0005
git reset --hard <old commit>
sh scripts/prod/start.sh
```

Runs, files and builds stay; only the counter of run numbers is dropped, and the next upgrade fills it again.

## Back up and restore

A backup is the database and the blob volume taken together. With a remote bucket, the bucket holds the
files the volume no longer has (cache evicted); the volume still holds every file waiting for the remote. `scripts/prod/backup.sh` does both into
`backups/` (gitignored), with date and time in the names so a second backup the same day never overwrites the
first. By hand:

```sh
stamp=$(date +%F-%H%M%S)
docker compose exec -T db pg_dump -U devhub -Fc devhub > devhub-$stamp.dump
docker run --rm -v devhub_blobs:/data -v "$PWD":/backup alpine:3.23 tar czf /backup/blobs-$stamp.tgz -C /data .
```

Scripts for each environment: `scripts/dev/` (hot reload on the host; the first start after `reset` seeds
sample data as users An and Binh, `start-empty.cmd` creates only the admin An; `DEVHUB_PUBLIC_URL` is the Vite
origin `http://localhost:5173`, so connect Claude Code to `http://localhost:5173/mcp`), `scripts/prod/` (`bootstrap.sh` once, `start.sh`, `update.sh`, `stop.sh`, `backup.sh`, `ci_deploy.sh` the forced command,
run on the VPS; `tests/deploy_sandbox_test.sh` tests them with stub docker, in CI).
The sign-in of the seeded users is in `.local/<env>/login.txt` (gitignored).

Migration 0004 (plan 003) drops the plan 001 machines and their tokens: after it runs on a server that held data,
every user is an owner of every existing project, and each computer connects again (`claude mcp login dev-hub`,
`devhub login`). Run it on production only with the owner (backup first). Going back from plan 003 is
restoring that backup (below), not `alembic downgrade`: the downgrade of 0004 refuses while any device,
invitation or role exists, since machines cannot hold them (plan 003 I32); only an empty test database passes
`DEVHUB_DOWNGRADE_DROPS_DATA=1`.

`backup.sh` keeps the newest 20 pairs (`DEVHUB_BACKUPS_KEEP`; every deploy writes one, ADR 0018), then drops the oldest
while `backups/` is over 20 GB (`DEVHUB_BACKUPS_MAX_GB`; the newest pair always stays). They stay on the VPS disk only,
so copy one to your PC to keep it longer:
`scp devhub@<ip>:dev-hub/backups/devhub-<stamp>.dump .` and the `blobs-<stamp>.tgz` of the same stamp.

## Off-site backups (ADR 0019, plan 007)

Every day at 19:30 UTC cron runs `sh scripts/prod/offsite_backup.sh run`: `backup.sh` (the pair above, under the
deploy lock, so after any running deploy), then, with the lock released, the pair goes to a restic repository in the R2 bucket of `.env`, under
`<DEVHUB_S3_KEY_PREFIX>-backups/prod`, encrypted on the VPS. Retention: 7 daily, 4 weekly, 6 monthly; 10 % of the
data is read back on Sundays. Log: `~/backup-logs/offsite-<date>.log`; result: `~/.devhub-backup-status`.
`backup-check.yml` reads it every day at 02:00 UTC through the forced command (`backup-status`) and opens the issue
"Production backup failed" when the newest backup failed or is older than 26 h.

| Do | Command (on the VPS, in `~/dev-hub`) |
|---|---|
| Set up (a new VPS, once; idempotent) | `sh scripts/prod/offsite_backup.sh setup`: password, repository, cron line |
| **Keep the password off the VPS** (owner, once) | `cat ~/.config/devhub/backup-password` into your password manager, with a copy of `.env`. Without it the off-site copy cannot be read |
| Back up now | `sh scripts/prod/offsite_backup.sh run` (`DEVHUB_BACKUP_CHECK=1` adds the integrity check) |
| List | `sh scripts/prod/offsite_backup.sh snapshots` |
| Restore a pair | `sh scripts/prod/offsite_backup.sh restore latest` (or a snapshot id) → `backups/restored-latest/backups/devhub-<stamp>.dump` and `blobs-<stamp>.tgz`; then "Restore" below with that stamp, after moving the pair into `backups/` |

A lost VPS: build a new one (sections above), put the saved password at `~/.config/devhub/backup-password` (mode 600)
and `.env`, then `restore latest` and "Restore" **first**, and only then `setup` (it finds the repository and adds the
cron line). In the other order a nightly run could make an empty database the "latest" snapshot; when in doubt, pick
the id from `snapshots`.

Restore (owner, on the VPS, from `~/dev-hub`; `<stamp>` names the pair to restore). It replaces the database and
the blob volume, so take a fresh `backup.sh` first when the current data may still matter:

```sh
P="docker compose -f compose.yaml -f deploy/compose.prod.yaml"
$P down                                          # removes the containers, keeps the volumes
docker volume rm devhub_pgdata devhub_blobs      # the data being replaced
$P up -d --wait db                               # a new, empty database
$P exec -T db pg_restore -U devhub -d devhub --clean --if-exists < backups/devhub-<stamp>.dump
docker run --rm -v devhub_blobs:/data -v "$PWD/backups":/backup alpine:3.23 tar xzf /backup/blobs-<stamp>.tgz -C /data
sh scripts/prod/start.sh
```

When the backup was taken before an update that changed the database, go back to the code of that time first:
`git checkout <commit printed by update.sh as "Current commit">` before `start.sh`, and `git checkout main` again
before the next `update.sh`. Never run `docker compose down -v` on the VPS: it deletes the data.

## Teardown at the end of the Akamai trial (owner, before about 2027-02-25)

The trial credit ends on 2027-03-01 (plan 004 D5.6).

1. `sh scripts/prod/backup.sh`, then `scp` the newest dump and blobs archive to your PC.
2. Cloud Manager → Linodes → `devhub-prod-sg` → Delete (its backups go with it; powering off does not stop billing).
3. Images: delete any Recovery Image (kept up to 21 days).
4. Volumes, Object Storage, NodeBalancers, Firewalls and reserved IPs: empty or deleted.
5. Billing → Accrued Charges shows $0; optionally Administration → Account Settings → Close Account.
6. Cloudflare: remove the A (and AAAA) record. GitHub: remove the deploy key, the environment `production` with its SSH key, and disable
   the workflows `deploy` and `backup-check` (else every push and every night ends red).

The R2 objects under `devhub/prod/` stay; deleting them is the owner's decision.
