# State

Overwritten by `/checkpoint`. At most 60 lines. Last update: 2026-12-21 00:55 (plan 008 built and verified: the mail service, invitation e-mail, toast; waits for the owner's Resend set-up).

## Phase
Phase 1, MVP (ADR 0004, 0005, 0006 superseded by 0011). **dev-hub runs in production at https://dev-hub.cloud**
(plan 004, ADR 0012, deploys by ADR 0017). Plan 004 `plans/004-deploy-akamai/`: In progress, T1–T10 done, T11–T12
open on AC-5, AC-6, AC-8. Plans 001 (AC-7) and 002 (AC-9) close with it. Plan 003: Done.
**Plan 005**: In progress, left: the owner's steps 6–7 of `tasks.md` §2 (AC-10), then `Done`.
**Plan 006** `plans/006-continuous-deploy/`: Waiting for owner check; T1–T17 done, deployed as `503f624`.
**Plan 007** `plans/007-off-site-backups/`: Waiting for owner check; T1–T9 done, `backup-check` green on GitHub.
**Plan 008** `plans/008-invitation-email/` (mail service + invitation e-mail, Resend; ADR 0023): Waiting for owner check; T1–T11 done, T12 (production) is the owner's.

## Now
- Continuous deploy (ADR 0017, 0018): `check` (`check.py --full`, `e2e.py`, shellcheck, actionlint, deploy sandbox
  test, image build) green on a push to `main` → `deploy.yml` → `scripts/deploy_changes.py` (skip when nothing
  production runs changed) → SSH forced command `~/.local/bin/devhub-ci-deploy` (= repo `ci_deploy.sh`, installed
  2026-12-19 23:00) → the target commit's `update.sh` (ff, backup, build, names check, start; clone and tags put back
  on failure; previous images again when a start fails with the schema unchanged) → `smoke_prod.py --commit`. A
  failed run opens the issue "Production deploy failed". Verified on GitHub 2026-12-19: `888d009 → a69489e`.
- GitHub: ruleset on `main` (no force push, no deletion), Actions pinned by SHA (2026-12-19).
- Backups (ADR 0019): cron 19:30 UTC `scripts/prod/offsite_backup.sh run` → `backup.sh` → restic 0.19.1 to R2
  `devhub-backups/prod` (encrypted, 7/4/6), status via forced command `backup-status` → `backup-check.yml` 02:00 UTC.
  Set up on prod 2026-12-19 (snapshots `0f0eb5ef`, `cace2f6e`, restore drilled); first cron run 19:30 UTC tonight.
- Production: Akamai Linode 4 GB (`sg-sin-2`, Ubuntu 24.04.5, user `devhub`, SSH key only; the agent reaches it
  with the owner's key, host known by IP), `devhub-fw` + ufw, DNS at PA Việt Nam, Let's Encrypt via Caddy, R2
  `devhub/prod/`. Runs **`503f624`, server 0.3.0** since 2026-12-20 00:00 (CI deploy).
- Test leftovers on prod: project `plan-005-check`, device `agent-test-pc`, admin `agent-test@dev-hub.local`.
- Repository: **public** `khnguyen0211/dev-hub` (seen 2026-12-19). Git flow ADR 0016: all work on `develop`,
  `main` by `--ff-only` when the owner asks. `main` = `develop` = `origin/*` = `503f624` (owner pushed
  2026-12-20 00:00). `docs/developer-guide/` is untracked and not the agent's (left alone).
- Plugin: 0.3.2 on `main`, devices on 0.3.0. This PC: MCP `dev-hub` → prod, `dev-hub-local` → :5173/mcp; CLI on prod as the owner @ `agent-test-pc`; hooks
  off here. Agent SSH to the VPS approved by the owner (2026-12-18, 2026-12-19: "làm mọi thứ vs project này").
- Dev: `scripts/dev/start.cmd` → http://localhost:5173. Port 8080 is taken on this PC: local stack and e2e use 8090.

## Next
1. Owner: push `develop` and `main` (CI deploys with mail off: no setting yet). Then plan 008 T12: runbook `deploy/CLAUDE.md` "E-mail (Resend)":
   domain Verified, key "Sending access", 3 lines in the VPS `.env`, `sh scripts/prod/start.sh`, invite your own address (AC-9).
2. Owner: check plans 006 and 007 (then `Done`). Agent: read `~/.devhub-backup-status` and the `backup-check` run (first cron 19:30 UTC).
3. Owner: plan 005 T17 steps 6–7 (plugin 0.3.2, a push into `Logs/<ticket>/`, AC-10); plan 004 AC-5, AC-6, AC-8; then 004, 001, 002 `Done`.

## Waiting for the owner
- **Later (owner, 2026-12-19 "tôi làm sau"): copy `~/.config/devhub/backup-password` off the VPS** from a terminal
  outside Claude (`ssh devhub@<ip> cat …`); without it a lost VPS means unreadable R2 backups (plan 007 AC-6).
- Plan 008: Resend domain `dev-hub.cloud` was Partially Verified on 2026-12-20 (DNS records all public); sender `invite@dev-hub.cloud`;
  the 5 s wait (recommended). Local test: `.env` has the 4 mail names; fill `DEVHUB_MAIL_FROM` and the key, run `scripts\dev\start.cmd` (not first start).
- Review ADR 0017–0019, plans 006 (I1–I9), 007 (I1–I3); confirm the plan 007 go, retention 7/4/6, GHCR later (I8).
- The VPS IP was written in earlier `docs/STATE.md` versions, now in the history of a public repository
  (`.claude/rules/deploy.md` forbids it). Key-only SSH limits the risk; make the repo private again, or accept.
- Delete the prod test leftovers (above)? Local `.env`: the Postgres password holds `@`, which `DEVHUB_DATABASE_URL` in `compose.yaml` does not encode.
- OAuth metadata: add `none` (plan 003 I39)? "account" in join/connect pages vs `docs/glossary.md`?
- Review of agent decisions: plan 003 I1–I22, I34–I40; plan 004 I1–I8; plan 005 I1–I33; plan 005 FR-6 (I24).
- Web nit: the rail breaks "dev-hub" over two lines at 1536 px. Trim `~/.claude/CLAUDE.md` (`docs/harness.md` §6);
  change the web password if the one posted in the chat was used.
- Akamai trial: teardown before about 2027-02-25 (runbook "Teardown"; also remove the CI key and environment).

## Recent decisions
- Owner 2026-12-20: plan 008 = mail foundation + invitation e-mail; link through Resend accepted; mail is only a sender, failure = one
  toast, swappable provider, fallback later (ADR 0023, supersedes 0022). Agent: stateless `ctx.mail`, `urllib`, 5 s wait.
- Owner 2026-12-19: off-site backups (ADR 0019, plan 007); CI/CD review items (ADR 0018); CD from `main` (ADR 0017).
