**Status:** In progress — 2026-12-18 — first deploy of dev-hub on one Akamai VPS, happy case

# Plan 004: Deploy dev-hub on one Akamai VPS — Requirements

Phase 1 (MVP). The code of plans 001–003 is done and merged into `develop`; the phase-1 exit criteria need dev-hub
used for real from more than one computer, which needs a server on the internet. This plan absorbs plan 001 AC-7
(first VPS deploy) and plan 002 AC-9 (remote storage on a real deployment): the owner decided not to run a separate
staging environment (owner, 2026-12-18: "ko cần, vì quy mô nhỏ, server hạn chế, nên khi dev - test local ổn, thì
push và đẩy lên luôn").

## 1. Request

Owner, 2026-12-18:

> plan tiếp theo sẽ là deploy với akamai … ko cần quá phức tạp, hay cover quá chuyên sâu, happy case thôi.
> deploy dự án lên đó, có thể truy cập thông qua webpage, claude local có thể connect đến qua mcp, tương tác.
> chỉ vậy thôi. ko cần phải quá phức tạp, hay quá nhiều server, cũng ko phục vụ lượng lớn users hay traffic khủng.
> chỉ cần làm case phổ thông, nhưng phải chuẩn chỉnh.
> về phần task, có thể chuẩn bị các script deploy, cicd, test, check gì đó, còn tương tác trên server sẽ do tôi
> làm, bạn ko đc tự access vào server.

Answers to the scope questions (owner, 2026-12-18): a domain will exist, created later; the code goes to the owner's
personal GitHub (private repository); remote storage (R2) is on from the start; no staging environment; CI runs the
fast checks only.

Context from the same day: the Akamai account is a trial (credit $100, expires 2027-03-01) and will most likely be
cancelled before that date; the VPS chosen is Linode 4 GB shared CPU, region SG Singapore 2 (`sg-sin-2`), Ubuntu
24.04 LTS, disk encryption on.

## 2. Goals

1. dev-hub runs on one VPS behind HTTPS on the owner's domain, with the same images as local (`compose.yaml` +
   `deploy/compose.prod.yaml`), files stored in R2 first (ADR 0008).
2. The owner signs in on the web; Claude Code on the owner's PC connects over MCP and works with it; the `devhub` CLI
   signs in and moves a build.
3. Every step on the server is a script or a runbook line the owner runs; the agent never touches the server.
4. Each push to GitHub runs the fast checks in CI; a deploy is a manual, repeatable `update.sh`.
5. Backup, update and teardown (end of the trial) are written down and work.

## 3. Users and scenarios

| # | Who, where | Steps |
|---|---|---|
| S1 | Owner, PC + Akamai Cloud Manager | Creates the firewall and the Linode (runbook), copies `bootstrap.sh` to it, runs it as root: user `devhub`, SSH keys only, ufw, Docker, swap, log rotation |
| S2 | Owner, VPS as `devhub` | Adds a read-only deploy key to the GitHub repository, clones `main`, writes `.env` (database password, domain, R2), checks R2 with `storage check`, runs `start.sh`, creates the admin user |
| S3 | Owner, PC | Points the DNS record at the VPS (Cloudflare, DNS only); runs `python scripts/smoke_prod.py https://<domain>`: green |
| S4 | Owner, browser | Signs in at `https://<domain>`, creates a project |
| S5 | Owner, Claude Code on the PC | `claude mcp add --transport http --scope user dev-hub https://<domain>/mcp`, `/mcp` → Authenticate → Allow; pushes a file in one session and reads it in another |
| S6 | Owner, PC | `devhub login https://<domain>`; publishes a build file (about 300 MB) and pulls it back; the SHA-256 matches |
| S7 | Owner, VPS | A new commit on `main`: `scripts/prod/update.sh` backs up, pulls, rebuilds, checks ready |
| S8 | Owner, VPS + PC | `scripts/prod/backup.sh`, downloads the dump to the PC; before 2027-02-25 tears everything down (runbook) |
| S9 | GitHub Actions | On every push and pull request: `python scripts/check.py`, shellcheck of the production scripts, the production images build |

## 4. Functional requirements

| # | Requirement | Scenario |
|---|---|---|
| FR-1 | `scripts/prod/bootstrap.sh` prepares a fresh Ubuntu 24.04 VPS as in D5.1, can run twice without harm, and never disables password or root SSH login before the owner confirms that key login as `devhub` works | S1 |
| FR-2 | `scripts/prod/update.sh` runs backup → fast-forward pull of `main` → `start.sh`, and stops at the first failure with what to do | S7 |
| FR-3 | `scripts/smoke_prod.py <url>` checks the public surface (D5.3) from outside, standard library only, exit code 0 only when every check passes | S3 |
| FR-4 | `.github/workflows/check.yml` runs the fast checks, shellcheck and the image build on push and pull request; it holds no secret | S9 |
| FR-5 | `deploy/CLAUDE.md` has a runbook for Akamai: firewall, Linode, bootstrap, deploy key, `.env`, R2, DNS, first start, admin, smoke, connect Claude Code and the CLI, update, backup and restore, teardown | S1–S8 |
| FR-6 | ADR 0012 records the deploy topology and the manual-deploy decision | all |

## 5. Non-functional requirements

- Scale: one VPS, a handful of users and devices; no load target.
- Security: only 22, 80, 443 (TCP) and 443 (UDP) reachable; SSH by key only, no root login; secrets only in `.env` on
  the VPS (mode 600) and in GitHub as nothing at all (CI needs none); the deploy key is read-only and lives on the VPS.
- Reliability: Docker restarts the containers after a reboot (`restart: unless-stopped`); Akamai backups daily;
  `backup.sh` before every update.
- Disk: container logs rotated (10 MB × 3 per container); the 10 GB blob cache fits the 80 GB disk.
- Scripts and the smoke test stay under 300 lines; shell scripts pass shellcheck.

## 6. Out of scope

- Automatic deploy from CI (CD), container registry, blue-green or zero-downtime updates: a single owner deploys by
  hand (ADR 0012).
- Staging environment (owner's decision above), monitoring and alerting beyond Akamai's default alerts, log shipping.
- Off-site copy of the database dump other than the owner downloading it; scheduled `backup.sh` (Akamai daily backups
  cover the machine during the trial).
- Uploads close to the 2 GB limit over the internet: AC-5 uses about 300 MB; larger sizes go to the backlog item
  "resumable uploads".
- Moving to another provider after the trial.

## 7. Mockup

None: no screen changes.

## 8. Acceptance criteria

| # | Criterion | Verified by |
|---|---|---|
| AC-1 | The CI workflow is green on the owner's GitHub repository for the commit that is deployed | GitHub Actions run (owner sends the link or a screenshot) |
| AC-2 | `python scripts/smoke_prod.py https://<domain>` from the owner's PC prints GREEN | Owner runs it, pastes the output |
| AC-3 | The owner signs in on the web over HTTPS and creates a project | Manual (owner) |
| AC-4 | Claude Code on the PC connects with `/mcp` → Authenticate; one session pushes a text file, a second session reads it back | Manual (owner), same steps as plan 003 AC-4 |
| AC-5 | `devhub login`, `publish-build` of a file of about 300 MB, `pull-build` into a second, empty folder: SHA-256 equal | Manual (owner) |
| AC-6 | `GET /api/v1/storage` as admin shows `remote.state = "up"` and `waiting = 0` after AC-4 and AC-5 (plan 002 AC-9) | Manual (owner): open `https://<domain>/api/v1/storage` in the signed-in browser |
| AC-7 | `scripts/prod/update.sh` runs once green on the VPS (with no new commit it still backs up, rebuilds and checks ready) | Owner pastes the last lines |
| AC-8 | A backup is written by `backup.sh` and copied to the PC with `scp` | Owner |

Plan 001 AC-7 and plan 002 AC-9 are closed by AC-2 to AC-6 of this plan.

## 9. Decisions of the owner

Approved by the owner on 2026-12-18 ("plan 04 đã ok rồi, F1-F8 fix issues thì bổ sung vào đi"), with the fixes F1–F8
of the review before implementation (tech design D12).

1. **Domain name**: `dev-hub.cloud` (owner, 2026-12-18: "tên domain: dev-hub.cloud, tôi vừa mua domain này"). The site
   runs on the domain itself. DNS on Cloudflare, record A first (AAAA only after the smoke test is green, D12 F8),
   proxy status **DNS only**.
Items 2 and 3 answered by the owner on 2026-12-18 ("ko bật backup gì cả, test thử thôi. ssh mọi địa chỉ, vì tôi đi
nhiều nơi, dùng nhiều wifi ko có IP cố định"); item 4 is chosen by the owner when creating the repository.

2. **Akamai Backups** ($5/month, not encrypted at rest): **off** (owner: a test server). `backup.sh` before each
   update is the only backup; copy one to the PC with `scp` when the data matters.
3. **SSH source** in the Akamai firewall: **any address** (owner: no fixed IP). Recommendation was the same:
   any address, because the owner's address changes; key-only login and no root login are the controls.
4. **Repository name** on GitHub and its default branch. Recommendation: private repository `dev-hub`, default
   branch `main`; `develop` pushed too.
