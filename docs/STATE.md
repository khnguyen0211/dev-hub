# State

Overwritten by `/checkpoint`. At most 60 lines. Last update: 2026-12-18 16:14 (plan 004 T1–T8 done, owner's turn).

## Phase
Phase 1, MVP (ADR 0004, 0005, 0006 superseded by 0011). Plans 001 (AC-7) and 002 (AC-9) wait for the first deploy,
which plan 004 `plans/004-deploy-akamai/` does: **In progress**, agent tasks T1–T8 done, owner tasks T9–T12 open.
Plan 003: Done, merged into `develop`.

## Now
Plan 004 work merged into `develop` and `main` (owner, 2026-12-18); no remote yet, the owner creates the private
GitHub repository and pushes. Domain `dev-hub.cloud` (owner, bought
2026-12-18). Everything the owner needs on the server is ready and checked locally:
- `scripts/prod/bootstrap.sh` (fresh Ubuntu 24.04 VPS, SSH hardening after a typed yes), `update.sh` (backup → pull
  → start → ready), `start.sh` (waits for `/api/ready`, exits 1), `backup.sh` (keeps 3, cleans up on failure).
- `scripts/smoke_prod.py <url>` (outside smoke test, standard library), GREEN on a local and a prod-like TLS stack.
- `.github/workflows/check.yml` (fast checks, shellcheck, image build; pinned actions; no secret), actionlint clean,
  the `checks` job replayed in `ubuntu:24.04` GREEN.
- Runbook `deploy/CLAUDE.md` "Deploy on Akamai" (steps 1–9), Update, Back up and restore (restore replayed locally),
  Teardown. ADR 0012.
- Guard (owner 2026-12-18): local work runs without prompts; only another machine, history rewrites and MCP writes
  to external systems ask (`.claude/hooks/guard_rules.py`, `docs/security.md`).
- `python scripts/check.py --full` GREEN (2026-12-18 16:10).
- Dev: `scripts/dev/start.cmd` → http://localhost:5173. Port 8080 is taken on this PC: local stack and e2e use 8090.

## Next
1. Owner (T9): create the private GitHub repository, `git remote add origin …`, push `main` and `develop`; the CI
   run is AC-1. The agent guides the server steps live (owner: "vừa làm vừa hướng dẫn tôi").
2. Owner (T10): Akamai firewall + Linode, `bootstrap.sh`, deploy key, clone, `.env`, `storage check`
   (`deploy/CLAUDE.md` "Deploy on Akamai" steps 1–5).
3. Owner (T11): DNS A record `dev-hub.cloud` → the Linode IPv4 (DNS only), `start.sh`, `create-owner`, then
   `python scripts/smoke_prod.py https://dev-hub.cloud` and AC-3 to AC-6 (steps 6–9).
4. Owner (T12): `update.sh` once, `backup.sh` + `scp` (AC-7, AC-8). Agent: debug from the output the owner pastes,
   then set plan 004 (and 001, 002) `Done`.
5. Later: `evals/run.py` (scenario runner), plan 003 `tasks.md` §4 items.

## Waiting for the owner
- Plan 004 §9.4: GitHub repository name. (§9.2 Backups off, §9.3 SSH from any address: owner 2026-12-18.)
- The same prompt policy in `~/.claude` for other projects (only this repository's guard was changed).
- OAuth metadata lists `client_secret_post`/`basic`, not `none` (SDK default, D4.2): add `none`? (plan 003 I39)
- "account" in the join and connect pages and in `has_account` versus `docs/glossary.md`: allow it or rename.
- Review of the agent decisions I1–I22 and I34–I40 (plan 003 `tasks.md` §3), plan 004 I1–I8.
- Rename `claude-cloud/` to `dev-hub/` in the docs; trim `~/.claude/CLAUDE.md` (`docs/harness.md` §6).
- Akamai trial: teardown before about 2027-02-25 (runbook "Teardown"; auto memory reminds from 2027-02-15).

## Recent decisions
- Owner 2026-12-18: plan 004 approved with fixes F1–F8 (tech design D12); domain `dev-hub.cloud`; prompts only for
  external writes (plan 004 tasks §3 I4, I6).
- ADR 0012 one VPS, manual deploy, CI only checks; ADR 0011 users, devices and OAuth; ADR 0009 branches.
