# Plan 004: Deploy dev-hub on one Akamai VPS — Tech design

Read with requirements.md. Every section D<n> is covered by tasks in tasks.md.

## D1. Overview

```
 owner's PC                          GitHub (private repo)            Akamai Linode 4 GB, sg-sin-2, Ubuntu 24.04
 ┌──────────────────────┐  git push  ┌───────────────────────┐        ┌───────────────────────────────────────────┐
 │ repo, Claude Code,   │──────────▶│ Actions: check.yml     │        │ Cloud Firewall: 22, 80, 443/tcp, 443/udp  │
 │ devhub CLI,          │           │ (fast checks,          │  git   │ ufw: same ports                           │
 │ smoke_prod.py        │           │  shellcheck, build)    │◀───────│ user devhub, ~/dev-hub (main)             │
 └─────────┬────────────┘           └───────────────────────┘  pull  │ docker compose: proxy (Caddy, TLS) ─▶     │
           │ HTTPS (web, /mcp, /api)  DNS: Cloudflare, DNS only       │   server ─▶ db (Postgres), volume blobs   │
           └────────────────────────────────────────────────────────▶│ .env (600): DB password, domain, R2 keys  │
                                                                      └──────────────────┬────────────────────────┘
                                                                                         ▼ S3 API (TLS)
                                                                         Cloudflare R2 bucket, keys devhub/prod/…
```

Nothing in the application changes. The plan adds: a bootstrap script for a fresh VPS, an update script, an outside
smoke test, a CI workflow, an ADR and the Akamai runbook. It reuses `compose.yaml`, `deploy/compose.prod.yaml`,
`deploy/Caddyfile`, `scripts/prod/start.sh`, `stop.sh`, `backup.sh` and `python -m app.cli` (`create-owner`,
`storage check`).

## D2. Architecture and modules

| Path | New or changed | Owns |
|---|---|---|
| `scripts/prod/bootstrap.sh` | new, bash, run once as root on the VPS | D5.1 |
| `scripts/prod/update.sh` | new, POSIX sh, run as `devhub` | D5.4 |
| `scripts/prod/start.sh`, `backup.sh`, `stop.sh` | unchanged unless shellcheck finds a problem | first start, backup, stop |
| `scripts/smoke_prod.py` | new, Python standard library only, run on the PC | D5.3 |
| `scripts/checks/tests/test_smoke_prod.py` | new, unit tests with a local fake HTTP server | D9 |
| `.github/workflows/check.yml` | new | D5.5 |
| `deploy/CLAUDE.md` | changed: section "Deploy on Akamai" replaces "Deploy to the VPS (owner)" | D5.2 |
| `docs/decisions/0012-one-vps-manual-deploy-ci-checks.md` | new ADR | D10 |

Rules and their enforcement:
- Scripts under 300 lines: enforced by the existing size check (`scripts/checks/harness_checks.py`, step "sizes").
- Shell scripts pass shellcheck: enforced by the CI job (D5.5); locally by the T7 command (shellcheck in Docker).
- `smoke_prod.py` uses the standard library only (it runs on any PC with Python): enforced by its unit test
  `test_uses_standard_library_only` (parses the imports, fails on anything outside `sys.stdlib_module_names`).

## D3. Data model

Not applicable: no table or migration changes. The first start applies migrations 0001–0004 to an empty database.

## D4. Contracts

Not applicable: no MCP tool or REST endpoint changes. `contracts/` is untouched.

## D5. Flows

### D5.1 Bootstrap (S1), `scripts/prod/bootstrap.sh`

Usage on the VPS as root: `bash bootstrap.sh` (copied there with `scp scripts/prod/bootstrap.sh root@<ip>:/root/`).
`set -euo pipefail`. Each step checks its own state first, so a second run changes nothing. Steps in order:

1. Refuse unless root and `/etc/os-release` says `ID=ubuntu` and `VERSION_ID="24.04"`.
2. `apt-get update`, `DEBIAN_FRONTEND=noninteractive apt-get -y full-upgrade`, install `ca-certificates curl git ufw
   unattended-upgrades`.
3. Enable security updates: write `/etc/apt/apt.conf.d/20auto-upgrades` with `APT::Periodic::Update-Package-Lists "1";`
   and `APT::Periodic::Unattended-Upgrade "1";`.
4. Swap: when `swapon --show` is empty, create `/swapfile` of 2 GiB (`fallocate`, mode 600, `mkswap`, `swapon`, line in
   `/etc/fstab`).
5. User `devhub`: create with `adduser --disabled-password --gecos ""` when missing, add to `sudo`; run `passwd devhub`
   (interactive: the password is for `sudo`, never for SSH); copy `/root/.ssh/authorized_keys` to
   `/home/devhub/.ssh/authorized_keys` (dir 700, file 600, owner devhub). Stop with an error when root's file is empty.
6. Docker from Docker's apt repository (docs.docker.com/engine/install/ubuntu, looked up 2026-12-18): key
   `https://download.docker.com/linux/ubuntu/gpg` to `/etc/apt/keyrings/docker.asc`, source line
   `deb [arch=<dpkg arch> signed-by=/etc/apt/keyrings/docker.asc] https://download.docker.com/linux/ubuntu noble stable`,
   packages `docker-ce docker-ce-cli containerd.io docker-buildx-plugin docker-compose-plugin`; add `devhub` to group
   `docker`.
7. Docker log rotation: `/etc/docker/daemon.json` = `{"log-driver": "json-file", "log-opts": {"max-size": "10m",
   "max-file": "3"}}`, then `systemctl restart docker` (only when the file changed).
8. ufw: `default deny incoming`, `default allow outgoing`, allow `OpenSSH`, `80/tcp`, `443/tcp`, `443/udp`, `ufw --force
   enable`. Note in the script: ports published by Docker bypass ufw; compose publishes only 80 and 443, and the Akamai
   Cloud Firewall is the outer layer.
9. SSH hardening last: print "Open a second terminal and run `ssh devhub@<ip>`; type yes when it works", read the
   answer; anything but `yes` stops here with nothing changed in SSH. Then write
   `/etc/ssh/sshd_config.d/10-devhub.conf` with `PermitRootLogin no`, `PasswordAuthentication no`,
   `KbdInteractiveAuthentication no`, run `sshd -t`, then `systemctl reload ssh`.
10. Print the next steps (runbook D5.2 from "deploy key").

### D5.2 First deploy (S2–S6), runbook in `deploy/CLAUDE.md`

1. Akamai: Cloud Firewall `devhub-fw` from the "Public Firewall Template" (SSH + ICMP, inbound DROP), then inbound
   rules TCP 80, TCP 443, UDP 443 from all addresses. Linode: region `SG, Singapore 2 (sg-sin-2)`, Ubuntu 24.04 LTS,
   Shared CPU → Linode 4 GB, Backups as decided (§9.2 of requirements), label `devhub-prod-sg`, the owner's SSH public
   key ticked, Disk Encryption on, Public Internet, Linode Interfaces, firewall `devhub-fw`, maintenance `Migrate`.
2. Bootstrap (D5.1), then log in as `devhub`.
3. Deploy key: `ssh-keygen -t ed25519 -f ~/.ssh/github_devhub -N ""`; GitHub repository → Settings → Deploy keys →
   Add, read-only, the `.pub` content; `~/.ssh/config` with `Host github.com` / `IdentityFile ~/.ssh/github_devhub` /
   `IdentitiesOnly yes`; `git clone git@github.com:<owner>/<repo>.git ~/dev-hub`; `git -C ~/dev-hub checkout main`.
4. `.env`: `cp .env.example .env`, `chmod 600 .env`, edit: `POSTGRES_PASSWORD` from `openssl rand -base64 32`,
   `DEVHUB_PUBLIC_URL=https://<domain>`, `DEVHUB_SITE_ADDRESS=<domain>`, `DEVHUB_STORAGE_REMOTE=s3`, the R2 endpoint,
   bucket and keys (same bucket as before, ADR 0008; keys under `devhub/prod/`). Never paste these into a chat.
5. R2 check: `docker compose run --rm --no-deps server python -m app.cli storage check` → PASS.
6. DNS (Cloudflare): A record `<subdomain>` → the Linode IPv4 (and AAAA → IPv6), proxy status **DNS only**.
   `getent hosts <domain>` on the VPS shows the address before step 7 (Caddy needs it for the certificate).
7. `sh scripts/prod/start.sh` → it builds, starts and checks `/api/ready` over https.
8. `docker compose exec server python -m app.cli create-owner --email <owner email> --name "<name>"`.
9. On the PC: `python scripts/smoke_prod.py https://<domain>`; then AC-3 to AC-6.

### D5.3 Smoke test, `scripts/smoke_prod.py <base-url>`

Each check prints `PASS`/`FAIL <name>: <reason>`; the last line is `GREEN` or `RED: n check(s) failed`; exit 0 or 1.
Timeout 10 s per request, TLS verified (default context). Checks:

| # | Check | Pass when |
|---|---|---|
| 1 | `GET /` | 200, `Content-Type` starts with `text/html` |
| 2 | Headers on `/` | `Content-Security-Policy`, `X-Content-Type-Options: nosniff`, `X-Frame-Options: DENY`, `Referrer-Policy` present; no `Server` header; `Strict-Transport-Security` present (https only) |
| 3 | `GET /api/health`, `GET /api/ready` | both 200 |
| 4 | `GET /api/v1/meta` | 200, JSON object |
| 5 | `GET /.well-known/oauth-authorization-server` | 200, JSON `issuer` equals the base URL (no trailing slash difference) |
| 6 | `POST /mcp` with no token | 401 and a `WWW-Authenticate` header containing `resource_metadata` |
| 7 | `http://<host>/` (https only) | a 301/308 redirect to `https://<host>/` |
| 8 | TCP connect to the host on 5432, 8000, 8081 (https only) | each refused or timed out within 3 s |

When the base URL is `http://localhost…` or `http://127.0.0.1…`, checks 7 and 8 and the HSTS part of 2 are skipped
and printed as `SKIP` (this is how T4 is verified against the local stack). Any other `http://` URL is refused.

### D5.4 Update (S7), `scripts/prod/update.sh`

`set -eu`, from the repository root as `devhub`: refuse when `git status --porcelain` is not empty or the branch is not
`main`; print the current commit; `sh scripts/prod/backup.sh`; `git pull --ff-only origin main`; print the new commit
and `git log --oneline <old>..<new>`; `sh scripts/prod/start.sh`. A failure stops the script; the message says to read
`docker compose -f compose.yaml -f deploy/compose.prod.yaml logs --tail 100 server` and that the backup just made is in
`backups/`. Going back to an older commit is not automated (migrations may not go back): runbook "Restore".

### D5.5 CI, `.github/workflows/check.yml`

Triggers: `push` (all branches), `pull_request`. `permissions: contents: read`. `concurrency` per ref, cancel in
progress. Runner `ubuntu-24.04`. Actions pinned to the commit of their latest release (looked up 2026-12-18 with
`git ls-remote`; T6 re-checks each SHA is the peeled commit of the tag):

| Action | Tag | Commit |
|---|---|---|
| `actions/checkout` | v7.0.1 | `3d3c42e5aac5ba805825da76410c181273ba90b1` |
| `actions/setup-python` | v7.1.0 | `6d4fd22b20465ccc0f7354476588e8df7c9ca0e0` |
| `actions/setup-node` | v7.2.0 | `8fccf151e3ba8038c300f83b40c8fd1e94f9c5ce` |
| `astral-sh/setup-uv` | v10.4.2 | `36300bab3f61b84e19f32b6bd26b7897f3c7e951` |

Job `checks`: checkout; Python 3.13; uv `0.11.7` (same as `server/Dockerfile`); Node 24 with npm cache on
`web/package-lock.json`; `uv sync --frozen` in `server/`; `npm ci` in `web/`; `python scripts/check.py`.
Job `scripts`: `shellcheck scripts/prod/*.sh` (shellcheck preinstalled on the runner) and `bash -n` on each.
Job `images`: `cp .env.example .env`, set `POSTGRES_PASSWORD=ci-only`, `docker compose -f compose.yaml -f
deploy/compose.prod.yaml config -q` with `DEVHUB_PUBLIC_URL=https://hub.example.com` and
`DEVHUB_SITE_ADDRESS=hub.example.com`, then `docker compose build`. No secret is used by any job.

### D5.6 Teardown (S8), runbook

From the saved note of 2026-12-18 (checked against Akamai TechDocs): `backup.sh` and `scp` the dump to the PC; delete
the Linode (its backups go with it; powering off does not stop billing); delete the Recovery Image under Images (free,
kept up to 21 days); check Volumes, Object Storage, NodeBalancers, reserved IPs are empty; Billing → Accrued Charges
$0; optionally Administration → Account Settings → Close Account. Deadline about 2027-02-25 (credit expires
2027-03-01; whether the invoice of 2027-03-01 is paid by the credit is not documented). The R2 objects under
`devhub/prod/` stay; deleting them is the owner's decision.

## D6. Security impact

| Threat (docs/security.md) | Control in this plan |
|---|---|
| Internet scanning of the VPS | Akamai Cloud Firewall and ufw allow only 22, 80, 443/tcp, 443/udp; compose publishes only the proxy; smoke check 8 proves 5432, 8000, 8081 are closed from outside |
| Secrets in the repo or logs | `.env` only on the VPS, mode 600, gitignored; CI uses no secret; the runbook says never paste `.env` values in a chat; the deploy key's private half stays on the VPS |
| Stolen SSH credential | Key-only login, no root login, after the owner confirms key login works (D5.1 step 9); unattended security upgrades |
| Supply chain | Actions pinned by commit; Docker from Docker's signed repository; images pinned in compose (unchanged) |
| Confidential files in a remote bucket | Unchanged (ADR 0008); production keys under `devhub/prod/` |
| A leaked deploy key | Read-only on one repository; revocable in GitHub settings |
| TLS | Caddy obtains and renews the certificate; HSTS on https; smoke checks 2 and 7 |

The agent never reaches the server: every command on the VPS is in the runbook for the owner (CLAUDE.md rule 8).

## D7. Failure behaviour

| Failure | Behaviour |
|---|---|
| DNS not yet pointing at the VPS | Caddy cannot get a certificate; `start.sh` fails at `curl https://…/api/ready`; runbook step D5.2.6 checks DNS first |
| R2 misconfigured | `storage check` fails before the start; if it is wrong anyway, uploads still succeed on the disk (ADR 0008) and `GET /api/v1/storage` shows `last_error = "config: …"` |
| Build runs out of memory | 2 GiB swap (D5.1 step 4); the error shows in `docker compose build` |
| `update.sh` fails after the pull | The old containers keep running unless `up` replaced them; the backup of this run is in `backups/`; runbook "Restore" |
| Bootstrap interrupted | Re-run: every step checks its state first |
| SSH lock-out | Hardening only after the owner confirms key login; Akamai's LISH console is the way back in |

## D8. Configuration and deploy

No new setting. Production `.env` values (all existing, `.env.example`): `POSTGRES_PASSWORD`, `DEVHUB_PUBLIC_URL`,
`DEVHUB_SITE_ADDRESS`, `DEVHUB_STORAGE_REMOTE=s3`, `DEVHUB_S3_ENDPOINT_URL`, `DEVHUB_S3_BUCKET`,
`DEVHUB_S3_ACCESS_KEY_ID`, `DEVHUB_S3_SECRET_ACCESS_KEY`; `DEVHUB_ENVIRONMENT` stays at its default `prod`.
Containers, volumes and migrations: unchanged; the first start applies migrations to an empty database.

## D9. Testing strategy

| Level | What | Where |
|---|---|---|
| Unit | `smoke_prod.py`: every check passes against a fake server that behaves, and each one fails against a fake that breaks it (missing header, wrong issuer, 200 instead of 401, no redirect); URL rules (localhost http skips, other http refused); standard library only | `scripts/checks/tests/test_smoke_prod.py` (run by `python scripts/check.py`, step "check tests") |
| Local | `smoke_prod.py http://localhost:8090` against the local stack (`DEVHUB_HTTP_PORT=8090 docker compose up -d --build --wait`) | T4 evidence |
| Static | shellcheck and `bash -n` on `scripts/prod/*.sh` | CI job `scripts`; locally `docker run --rm -v "$PWD:/mnt" -w /mnt koalaman/shellcheck:v0.11.0 scripts/prod/*.sh` |
| CI | The workflow itself | First push to GitHub (AC-1) |
| Real | Bootstrap, deploy, smoke, MCP, CLI, update, backup on the VPS | Owner (AC-2 to AC-8) |

`bootstrap.sh` is not run by the agent (it changes a machine's SSH and firewall); its first real run is the owner's.

## D10. Decisions

- **D10.1** One VPS on Akamai (Linode 4 GB, `sg-sin-2`), Docker Compose as today. Decided by: owner (2026-12-18).
- **D10.2** Deploy by hand with `update.sh` from a clone of `main`; images built on the VPS; no CD, no registry.
  Alternatives: CI builds images to GHCR and SSHs into the VPS (needs a VPS SSH key in GitHub secrets and a registry;
  more moving parts for one owner). Decided by: owner ("tương tác trên server sẽ do tôi làm"), recorded in ADR 0012.
- **D10.3** CI runs the fast checks, shellcheck and the image build; `--full` and e2e stay local. Decided by: owner (5).
- **D10.4** No staging environment. Decided by: owner (4).
- **D10.5** R2 on from the first start, same bucket, prefix `devhub/prod/`. Decided by: owner (3), ADR 0008.
- **D10.6** A read-only GitHub deploy key on the VPS rather than a personal access token. Reason: scoped to one
  repository, read-only, no expiry to manage, revocable. Decided by: agent.
- **D10.7** 2 GiB swap, Docker log rotation 10 MB × 3, unattended security upgrades, ufw as a second layer behind the
  Akamai firewall. Decided by: agent.
- **D10.8** Actions pinned by commit SHA (table D5.5), looked up 2026-12-18. Decided by: agent.
- **D10.9** shellcheck locally through `koalaman/shellcheck:v0.11.0`; T7 confirms the tag exists on Docker Hub before
  use and records the result. Decided by: agent.

## D11. Risks and open points

| Risk | How we notice | Fallback |
|---|---|---|
| `check.py` has a Windows-only assumption and fails on Linux CI | First CI run (T6) | Fix in this plan (task T6 owns it) |
| A 300 MB upload through Caddy over the internet hits a timeout | AC-5 | Record it; resumable uploads (backlog) |
| The domain arrives late | Deploy stops at D5.2.6 | Everything before it (bootstrap, clone, `.env`, `storage check`) is done in advance |
| The trial ends before real use | Memory note and runbook deadline 2027-02-25 | Teardown D5.6 |

## D12. Fixes from the review before implementation (F1–F8)

The agent read the deploy files against this design on 2026-12-18 and found these; the owner added them to the scope
("F1-F8 fix issues thì bổ sung vào đi"). Each changes the section named.

| # | Found | Change | Section, task |
|---|---|---|---|
| F1 | `start.sh` ends with `curl -fsS "$url/api/ready" && echo …`: under `set -e` a failure inside an `&&` list does not stop the script, so a server that is not ready still exits 0 and `update.sh` would report success | `start.sh` checks readiness in a loop and exits 1 when it never answers | D5.4, T3 |
| F2 | `up --wait` waits only for the health check on the internal `:8081`; Caddy gets the certificate in the background, so the first `curl https://…` can fail before the certificate exists | The loop of F1 tries every 3 s for up to 90 s, then prints the proxy log command | D5.4, T3 |
| F3 | Caddy's TLS path (certificate storage on a read-only container with volumes, HSTS, the http → https redirect) never ran: local and stg use `:80` | T4 also runs the stack prod-like on the PC with `DEVHUB_SITE_ADDRESS=localhost` and `DEVHUB_PUBLIC_URL=https://localhost` (Caddy's internal CA); `smoke_prod.py --insecure https://localhost` passes checks 1–7 (check 8 skipped for localhost) | D5.3, D9, T4 |
| F4 | `backup.sh` before every update archives the whole blob volume (cache up to 10 GB) and nothing removes old backups: the 80 GB disk fills after a few updates | `update.sh` refuses when the free disk is below 15 GB; `backup.sh` keeps the newest 3 backup pairs (`DEVHUB_BACKUPS_KEEP`, default 3) and deletes older ones after a new pair is written | D5.4, T3 |
| F5 | On a fresh Ubuntu 24.04, `unattended-upgrades` often holds the dpkg lock right after boot, so `apt-get` fails | Every `apt-get` gets `-o DPkg::Lock::Timeout=300`; bootstrap prints a reboot notice when `/var/run/reboot-required` exists | D5.1, T2 |
| F6 | Ubuntu 24.04 starts `ssh` through `ssh.socket`; `systemctl reload ssh` fails when the service is not running, and nothing checks the effective settings | `systemctl reload-or-restart ssh`, then `sshd -T` must show `permitrootlogin no` and `passwordauthentication no`, else the script stops with the LISH hint. The file name `10-devhub.conf` sorts before `50-cloud-init.conf`, and sshd keeps the first value it reads | D5.1, T2 |
| F7 | A second bootstrap asks `passwd` again; `backup.sh` runs the unpinned `alpine` image | `passwd` only when `passwd -S devhub` does not show `P`; `backup.sh` uses `alpine:3.23` | D5.1, T2, T3 |
| F8 | An AAAA record makes Let's Encrypt try IPv6 first; if IPv6 through Docker is not reachable the certificate fails | Runbook: A record only for the first start; AAAA after the smoke test is green, then the smoke test again | D5.2, T5 |

