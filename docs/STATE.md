# State

Overwritten by `/checkpoint`. At most 60 lines. Last update: 2026-12-21 01:36 (the web shows DevHub: Baton mark, T2 wordmark, a tab title per page; e2e green; the e-mail brand step is next).

## Phase
Phase 1, MVP (ADR 0004, 0005, 0006 superseded by 0011). **dev-hub runs in production at https://dev-hub.cloud**
(plan 004, ADR 0012, deploys by ADR 0017). Plan 004 `plans/004-deploy-akamai/`: In progress, T1–T10 done, T11–T12
open on AC-5, AC-6, AC-8. Plans 001 (AC-7) and 002 (AC-9) close with it. Plan 003: Done.
**Plan 005**: In progress, left: the owner's steps 6–7 of `tasks.md` §2 (AC-10), then `Done`.
**Plan 006** `plans/006-continuous-deploy/`: Waiting for owner check; T1–T17 done, deployed as `503f624`.
**Plan 007** `plans/007-off-site-backups/`: Waiting for owner check; T1–T9 done, `backup-check` green on GitHub.
**Plan 008** `plans/008-invitation-email/` (mail service + invitation e-mail, Resend; ADR 0023): Waiting for owner check; T1–T11 done, T12 (production) is the owner's.

## Now
- **DevHub brand** (ADR 0024; mockup `mockups/010-brand-presentation/`, instructions `HANDOFF.md`): the web shows **DevHub** (`PRODUCT_NAME`), the Baton mark
  and the T2 wordmark (Syne 800, `@fontsource/syne` 5.3.1); the tab reads `DevHub - <page>`; the favicon follows the browser theme; the rail's version
  line sits under the name. Built in `df72803`; `check.py --full` and `e2e.py` (S1–S19, 6 browser tests) green. **Not changed:** the invitation e-mail
  (`mail_content.py` still says `dev-hub`), server prose, plugin `displayName`: handoff scopes B and D.
- Continuous deploy (ADR 0017, 0018): `check` (`check.py --full`, `e2e.py`, shellcheck, actionlint, deploy sandbox test, image build) green on a push
  to `main` → `deploy.yml` → `deploy_changes.py` (skips when nothing production runs changed) → forced command `devhub-ci-deploy` (= `ci_deploy.sh`) →
  the target commit's `update.sh` (ff, backup, build, start; previous images again when a start fails, schema unchanged) → `smoke_prod.py --commit`.
  A failed run opens the issue "Production deploy failed".
- Backups (ADR 0019): cron 19:30 UTC `scripts/prod/offsite_backup.sh run` → restic 0.19.1 to R2 `devhub-backups/prod` (encrypted, 7/4/6), status via forced
  command `backup-status` → `backup-check.yml` 02:00 UTC. Set up on prod 2026-12-19 (restore drilled).
- Production: Akamai Linode 4 GB (`sg-sin-2`, Ubuntu 24.04.5, user `devhub`, SSH key only; the agent reaches it with the owner's key), `devhub-fw` + ufw,
  DNS at PA Việt Nam, Let's Encrypt via Caddy, R2 `devhub/prod/`. Runs **`503f624`, server 0.3.0** (CI deploy 2026-12-20 00:00).
- Repository: **public** `khnguyen0211/dev-hub`; ruleset on `main` (no force push, no deletion), Actions pinned by SHA. Git flow ADR 0016, 0021: all work on
  `develop`, the agent merges tested `develop` into `main` (`--ff-only`), the owner pushes. `docs/developer-guide/` is untracked, not the agent's.
- Plugin 0.3.2 on `main`, devices on 0.3.0. This PC: MCP `dev-hub` → prod, `dev-hub-local` → :5173/mcp; hooks off. Dev: `scripts/dev/start.cmd` →
  http://localhost:5173 (hot reload); port 8080 is taken here: local stack and e2e use 8090.

## Next
1. Agent, **before the owner's plan 008 T12**: the e-mail step of `mockups/010-brand-presentation/HANDOFF.md` scope B (subject, text, footer, header words, the
   unit test, `mail_stub.py:17`, runbook From name `DevHub <…>`), after the owner answers O2–O6 or accepts the defaults.
2. Owner: push `develop` and `main`. Then plan 008 T12: runbook `deploy/CLAUDE.md` "E-mail (Resend)" (domain Verified, key "Sending access", 3 lines in the
   VPS `.env` with the From name `DevHub <invite@dev-hub.cloud>`, `sh scripts/prod/start.sh`, invite your own address, AC-9).
3. Owner: check plans 006 and 007 (then `Done`). Agent: read `~/.devhub-backup-status` and the `backup-check` run.
4. Owner: plan 005 T17 steps 6–7 (plugin 0.3.2, a push into `Logs/<ticket>/`, AC-10); plan 004 AC-5, AC-6, AC-8; then 004, 001, 002 `Done`.

## Waiting for the owner
- Brand (`HANDOFF.md` "Open decisions"): O2 an image of the Baton in the e-mail (default: none), O3 server prose that may reach the web, O4 plugin
  `displayName` (needs 0.3.3), O5 a version bump to 0.3.1, O6 where the e-mail change goes (default: its own commit). O1 (the font) was settled by use.
- **Later (owner, 2026-12-19): copy `~/.config/devhub/backup-password` off the VPS** from a terminal outside Claude; without it a lost VPS means
  unreadable R2 backups (plan 007 AC-6).
- Plan 008: Resend domain `dev-hub.cloud` was Partially Verified on 2026-12-20; sender `invite@dev-hub.cloud`. Local test: fill `DEVHUB_MAIL_FROM` and the
  key in `.env`, run `scripts\dev\start.cmd` (not first start).
- The VPS IP was written in earlier `docs/STATE.md` versions, now in the history of a public repository (`.claude/rules/deploy.md` forbids it).
  Key-only SSH limits the risk; make the repo private again, or accept.
- Delete the prod test leftovers (project `plan-005-check`, device `agent-test-pc`, admin `agent-test@dev-hub.local`)? Local `.env`: the Postgres password holds `@`, which `DEVHUB_DATABASE_URL` in `compose.yaml` does not encode.
- OAuth metadata: add `none` (plan 003 I39)? "account" in join/connect pages vs `docs/glossary.md`?
- Review ADR 0017–0019 and the agent's decisions: plans 003 (I1–I22, I34–I40), 004 (I1–I8), 005 (I1–I33, FR-6), 006 (I1–I9), 007 (I1–I3), 008 (I1–I10); confirm
  the plan 007 go, retention 7/4/6, GHCR later (I8).
- Trim `~/.claude/CLAUDE.md` (`docs/harness.md` §6); change the web password if the one posted in the chat was used.
- Akamai trial: teardown before about 2027-02-25 (runbook "Teardown"; also remove the CI key and environment).

## Recent decisions
- Owner 2026-12-21: DevHub with the Baton mark and the T2 wordmark, web only for now, a handoff instead of a plan (ADR 0024). Agent: Syne 800 self-hosted,
  the version line under the name in the rail, a title per route.
- Owner 2026-12-20: plan 008 = mail foundation + invitation e-mail; mail is only a sender, failure = one toast, swappable provider (ADR 0023).
- Owner 2026-12-19: off-site backups (ADR 0019); CI/CD review items (ADR 0018); CD from `main` (ADR 0017).
