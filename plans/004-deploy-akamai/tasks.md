# Plan 004: Deploy dev-hub on one Akamai VPS — Tasks

## 0. Conventions and stop points

Branch `plan/004-deploy-akamai` from `develop`. Commit per task group with `/checkpoint`. Check per task: the command in
the row, then `python scripts/check.py`. The agent never runs anything on the VPS or in Akamai/GitHub/Cloudflare
accounts: rows marked **owner** are the owner's, and their evidence is what the owner sends.

Stop points (ask the owner):
- Before T1 if the plan is not `Approved`.
- Before T8 (handover): the owner merges `plan/004-deploy-akamai` → `develop` → `main` and pushes to GitHub.
- At D5.2.6 (DNS) until the domain exists (requirements §9.1).
- Anything that would need the agent on the server, an account, or a secret: never; write it as a runbook step.

## 1. Tasks

| # | Task | Files | Design | Check | Status | Evidence |
|---|---|---|---|---|---|---|
| T1 | ADR 0012 (one VPS, manual deploy, CI checks only) and its index row | `docs/decisions/0012-one-vps-manual-deploy-ci-checks.md`, `docs/decisions/README.md` | D10 | `python scripts/check.py` (step "decisions") | [x] | 2026-12-18: ADR 0012 Accepted, index row; `check.py` step "decisions" PASS |
| T2 | `bootstrap.sh` as D5.1, steps 1–10, idempotent, SSH hardening only after the typed `yes`; D12 F5, F6, F7 | `scripts/prod/bootstrap.sh` | D5.1, D6, D7, D10.7 | shellcheck (T7 command) and `bash -n` clean; under 300 lines | [x] | 2026-12-18: shellcheck v0.11.0 exit 0, `bash -n` clean, 140 lines; F5 lock timeout + reboot notice, F6 `reload-or-restart` + `sshd -T` check, F7 `passwd -S`. Not run on a machine (D9: owner's first run) |
| T3 | `update.sh` as D5.4; review `start.sh`, `stop.sh`, `backup.sh` with shellcheck and fix what it reports; D12 F1, F2, F4, F7 (readiness loop, free disk, keep 3 backups, pinned alpine) | `scripts/prod/update.sh`, `scripts/prod/start.sh`, `scripts/prod/backup.sh`, `scripts/prod/stop.sh` | D5.4, D7 | shellcheck and `bash -n` clean | [x] | 2026-12-18: shellcheck exit 0 on all 5 scripts; `start.sh` readiness loop 30 × 3 s, exit 1 (F1, F2); `update.sh` 15 GB free check (F4); `backup.sh` keep 3 + cleanup trap + `alpine:3.23` (tag checked with `docker manifest inspect`): pruning tested with a stub `docker` (oldest pair removed; failed dump leaves no file) |
| T4 | `smoke_prod.py` as D5.3 with its unit tests (pass and fail case per check, URL rules, standard library only) | `scripts/smoke_prod.py`, `scripts/checks/tests/test_smoke_prod.py` | D5.3, D2, D9 | `python -m unittest discover -s scripts/checks/tests -t scripts`; `python scripts/smoke_prod.py http://localhost:8090` against `DEVHUB_HTTP_PORT=8090 docker compose up -d --build --wait` → GREEN with 7, 8 and HSTS as SKIP; prod-like run on the PC (D12 F3): `smoke_prod.py --insecure https://localhost` → GREEN with 8 as SKIP | [x] | 2026-12-18: 13 unit tests OK (4.8 s); `smoke_prod.py http://localhost:8090` GREEN (7, 8 SKIP); prod-like `--insecure https://localhost` with `compose.prod.yaml` GREEN (1–7 PASS, 8 SKIP), proxy log "certificate obtained successfully" on the read-only container (F3) |
| T5 | Runbook "Deploy on Akamai" in `deploy/CLAUDE.md` replacing "Deploy to the VPS (owner)": D5.2 steps 1–9, update (D5.4), backup and restore (existing text kept), teardown (D5.6); README "Connect a computer" points to it; D12 F8 (A record first) | `deploy/CLAUDE.md`, `README.md` | D5.2, D5.6, D8 | Read-through against D5.2 and D5.6: every step present, no secret value, no host or IP | [x] | 2026-12-18: "Deploy on Akamai" steps 1–9 match D5.2 1–9 (A record only first, F8); "Update" = `update.sh`; backup keep 3 + `scp`; "Teardown" = D5.6; no IP, host or secret value (grep); README points to the runbook |
| T6 | CI workflow as D5.5; re-verify each action SHA is the peeled commit of its tag (`git ls-remote https://github.com/<repo> refs/tags/<tag> refs/tags/<tag>^{}`) and record the date in §3 | `.github/workflows/check.yml` | D5.5, D10.3, D10.8 | actionlint in Docker (`rhysd/actionlint`, the newest release tag looked up in T6 and recorded in §3) reports nothing; real run is AC-1 | [x] | 2026-12-18: the 4 action SHAs equal their tags (`git ls-remote`, lightweight tags, no peeled entry); `rhysd/actionlint:1.7.12` (newest tag 2026-12-18): 0 errors |
| T7 | Local verification: shellcheck in Docker on `scripts/prod/*.sh`; the CI job `checks` replayed in a `ubuntu:24.04` container (install Python 3.13 with uv 0.11.7 and Node 24, `uv sync --frozen`, `npm ci`, `python scripts/check.py`) to catch Linux-only failures before the first push, fixing them in this task; `docker compose -f compose.yaml -f deploy/compose.prod.yaml config -q` with sample values; reviewer subagent on the diff (deploy, security) | `scripts/prod/bootstrap.sh`, `scripts/prod/update.sh`, `.github/workflows/check.yml` | D9, D6, D11 | the three commands green; reviewer: no blocker | [x] | 2026-12-18: shellcheck v0.11.0 exit 0 on the 5 scripts; CI job `checks` replayed in `ubuntu:24.04` (Python 3.13.13, uv 0.11.7, Node 24.24.0): `check.py` GREEN 21/21; prod compose `config -q` exit 0 and a clear error without the prod values; `check.py --full` GREEN; reviewer: 1 blocker + 14 items, all fixed (§3 I6–I8); restore runbook replayed on a local stack (marker row and blob back, smoke GREEN) |
| T8 | Docs and state: `docs/architecture.md` Deploy row (Akamai, manual), plan 001 AC-7 and plan 002 AC-9 point to this plan, roadmap status, `docs/STATE.md` next steps for the owner | `docs/architecture.md`, `plans/001-mvp-context-exchange/requirements.md`, `plans/002-object-storage/requirements.md`, `docs/roadmap.md`, `docs/STATE.md` | D1 | `python scripts/check.py` | [x] | 2026-12-18: `docs/architecture.md` Deploy row; plan 001 AC-7 and plan 002 AC-9 point to plan 004; roadmap In progress; `docs/STATE.md` next steps for the owner |
| T9 | **owner**: merge to `main`, create the private GitHub repository, push `main` and `develop`; CI green | — | D5.5 | AC-1 | [x] | 2026-12-18: merged `plan/004-deploy-akamai` → `develop` → `main` (agent, owner asked); repository `khnguyen0211/dev-hub` (private), pushed by the owner; first CI run red (runner shellcheck 0.9.0, SC2015), fixed in `fix/ci-shellcheck` (CI uses the v0.11.0 image); CI green on `main` and `develop` (AC-1) |
| T10 | **owner**: Akamai firewall and Linode, `bootstrap.sh`, deploy key, clone, `.env`, `storage check` (D5.2 steps 1–5) | — | D5.1, D5.2 | `storage check` PASS | [x] | 2026-12-18: owner created firewall `devhub-fw` (22, 80, 443/tcp, 443/udp, ICMP; inbound Drop) and the Linode (Ubuntu 24.04.5, no Backups); root key added after the first bootstrap run stopped on an empty `authorized_keys` (as designed); then the agent, with the owner's approval in the prompt, ran bootstrap step 9 and the rest over SSH: root and password logins refused from outside; deploy key (read-only), GitHub host key checked; `.env` (Postgres password generated on the VPS, R2 copied by the owner with a pipe); `storage check` 3 × PASS |
| T11 | **owner**: DNS, `start.sh`, `create-owner`, smoke test, web, MCP, CLI, storage status (D5.2 steps 6–9) | — | D5.2, D5.3 | AC-2 to AC-6 | [ ] | 2026-12-18: DNS A `dev-hub.cloud` at PA Việt Nam; `start.sh` up, Let's Encrypt certificate obtained on the read-only proxy (risk I5 did not occur); `smoke_prod.py https://dev-hub.cloud` GREEN 8/8 (AC-2); owner created the admin and a member; web, MCP from `dev-pc` and `test-pc` connected (AC-3, AC-4 partly). Open: AC-5 (300 MB build), AC-6 (storage status) |
| T12 | **owner**: `update.sh` once, `backup.sh` and `scp` of the dump | — | D5.4 | AC-7, AC-8 | [ ] | 2026-12-18: `update.sh` green (backup, pull, rebuild, ready in 11 s), data and devices kept, smoke GREEN (AC-7). Open: AC-8 (`scp` of a backup to the PC) |

## 2. Verification

- Agent, before handover: T4 local smoke GREEN, T7 commands green, `python scripts/check.py --full` GREEN, reviewer
  findings fixed or listed in §3.
- Owner, on the real server: AC-1 to AC-8 of `requirements.md`; then status `Done`.
- e2e (`scripts/e2e.py`) is not rerun: no application code changes in this plan; `check.py --full` covers the rest.

## 3. Decided during implementation

- I1 (T6): the CI job `images` uses `docker compose --env-file .env.example` with the three values as job `env`,
  instead of copying `.env.example` to `.env` and editing it (D5.5): same result, no file written, the same command
  the local check used. Decided by: agent.
- I2 (T4): `smoke_prod.py --insecure` exists only for `https://localhost` (Caddy's internal CA, D12 F3); any other host
  with `--insecure` is refused, so production is always checked with TLS verified. Decided by: agent.
- I3 (T4): when a request gets no answer, the failure is reported under the check's name ("no answer from <path>").
  Decided by: agent.
- I4 (harness, owner 2026-12-18 "đang develop ngay ở local mà cần gì? auto approve hết đi"): the guard no longer asks
  for the production compose file run on the PC; production is reached only through ssh, scp, rsync, `docker -H`,
  `docker --context` (newly caught), `docker context` or `DOCKER_HOST`, which still ask. Commit `58dfada`.
- I5 (T4, risk): Caddy runs with a read-only root; in the prod-like run only the local CA's trust-store install
  failed on `/tmp` (expected, localhost only). Getting a Let's Encrypt certificate is first exercised on the VPS
  (AC-2); if it fails on a read-only path, add a `tmpfs: /tmp` to the proxy in `deploy/compose.prod.yaml`.
- I6 (T7, reviewer blocker, owner 2026-12-18 "chỉ block và cần approve đối với các tác vụ GHI/SỬA/XÓA các external …
  còn local, approve tất"): the guard asks for `DOCKER_CONTEXT`/`DOCKER_HOST`/`DOCKER_CONFIG` anywhere in a command,
  `docker --config`, `docker context use|create|update|import|rm`, commands after `sudo`/`env`; `docker context
  ls|show|inspect` pass. MCP tools whose name is a write ask (matcher `mcp__.*`), reads pass. This PC has only local
  docker contexts (`default`, `desktop-linux`, checked 2026-12-18). Decided by: owner (policy), agent (rules).
- I7 (T7, reviewer): `bootstrap.sh` stops when a config file cannot be written, keeps changed provider config files
  (`--force-confold`), reloads ssh on the skip path too, needs a terminal for the SSH question and prints the monthly
  upkeep; `backup.sh` `umask 077` and cleans up on INT/TERM/HUP (tested with a stub `docker` and `kill -TERM`);
  `start.sh` prints the last curl error; `update.sh` runs `docker image prune -f` after a good start; CI checkout with
  `persist-credentials: false`. Decided by: agent.
- I8 (T7, reviewer): smoke check 7 accepts only 301/308 (D5.3) and compares the redirect host exactly; the runbook got
  the GitHub host-key check, explicit restore commands (replayed locally), `alpine:3.23` in the manual backup, why
  steps 5 and 8 use plain `docker compose`, and the monthly upkeep. `.claude/rules/deploy.md` names the IP, SSH login,
  keys and passwords as what never goes in a commit; the domain is public. Decided by: agent.

## 4. For a later plan

- Automatic deploy (CI builds images to a registry, the VPS pulls) if more people deploy.
- Scheduled `backup.sh` with an off-site copy (for example to R2 under `devhub/prod-backups/`) if the server outlives
  the trial.
- Uploads near 2 GB over the internet (resumable uploads, backlog).
