# 0012. Run production on one VPS, deployed by hand; CI only checks

- Status: Accepted; "no automatic deploy" and "CI never reaches the VPS" superseded by 0017 (2026-12-19); "stg on the PC" removed by 0034
- Date: 2026-12-18
- Decided by: owner (plan 004, 2026-12-18: "ko cần quá phức tạp … happy case thôi", "tương tác trên server sẽ do
  tôi làm, bạn ko đc tự access vào server", no staging, CI fast checks only)

## Context
Phase 1 ends only when dev-hub is used from more than one computer, which needs a server on the internet. The
stack is already three containers in Docker Compose (ADR 0002), the same images locally, on stg and in production.
The users are the owner and a few teammates; there is no load target. The owner has an Akamai trial (Linode 4 GB,
`sg-sin-2`, credit until 2027-03-01) and a private GitHub repository for the code. CLAUDE.md rule 8: production is
reached only by the owner.

## Decision
- Production is one Linode (Ubuntu 24.04) running `compose.yaml` + `deploy/compose.prod.yaml`; Caddy terminates
  TLS for the owner's domain (`dev-hub.cloud`, DNS on Cloudflare, DNS only); files go to R2 first (ADR 0008).
- The VPS holds a clone of `main` pulled with a read-only deploy key; images are built on the VPS. There is no
  container registry and no automatic deploy.
- Every change on the server is a script the owner runs: `scripts/prod/bootstrap.sh` once on a fresh machine,
  `scripts/prod/update.sh` (backup, fast-forward pull, rebuild, readiness check) for each deploy, `backup.sh`,
  `stop.sh`. The steps around them are the runbook in `deploy/CLAUDE.md`.
- GitHub Actions (`.github/workflows/check.yml`) runs on every push and pull request: `python scripts/check.py`,
  shellcheck of `scripts/prod/*.sh`, the production image build. It holds no secret and never reaches the VPS.
- `scripts/smoke_prod.py <url>` checks the public surface from outside after each deploy.
- No staging environment: what passes locally (`check.py --full`, e2e, stg on the PC) is deployed.

## Consequences
- Easier: no deploy credential outside the VPS, nothing in CI that can change production, one place to look.
- Harder: a deploy needs the owner at a terminal; the VPS builds images (2 GiB swap covers the web build); an
  update has a short downtime while containers are replaced; going back to an older commit is a restore from
  the backup taken by `update.sh`, since migrations may not go back.
- Must do: keep the runbook in step with the scripts; tear the Linode down before the trial ends (about
  2027-02-25, plan 004 D5.6).
- Undo: a later ADR for continuous deploy (CI builds images to a registry, the VPS pulls them), which needs a
  registry and a deploy credential in GitHub.

## Alternatives considered
- CI builds to GHCR and deploys over SSH: needs a VPS SSH key in GitHub secrets and a registry; more moving parts
  than one owner needs, and the owner keeps the server to themselves.
- A staging VPS: twice the cost and upkeep for a handful of users; stg on the PC runs the same images.
- A managed platform (Kubernetes, App Platform): far more than three containers need, and the trial is a VPS.
