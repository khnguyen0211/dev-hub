# State

Overwritten by `/checkpoint`. At most 60 lines. Last update: 2026-12-23 (landing page: mockup G-8 chosen, plan 011 waits for approval; before that the exported harness, 15:54).

## Phase
Phase 1, MVP (ADR 0004, 0005, 0006 superseded by 0011). **dev-hub runs in production at https://dev-hub.cloud**
(plan 004, ADR 0012, deploys by ADR 0017). Plan 004 `plans/004-deploy-akamai/`: In progress, T1–T10 done, T11–T12
open on AC-5, AC-6, AC-8. Plans 001 (AC-7) and 002 (AC-9) close with it. Plan 003: Done.
**Plan 005**: In progress, left: the owner's steps 6–7 of `tasks.md` §2 (AC-10), then `Done`.
**Plan 006** `plans/006-continuous-deploy/`: Waiting for owner check; T1–T17 done, deployed as `503f624`.
**Plan 007** `plans/007-off-site-backups/`: Waiting for owner check; T1–T9 done, `backup-check` green on GitHub.
**Plan 008** `plans/008-invitation-email/` (mail service + invitation e-mail, Resend; ADR 0023): Waiting for owner check; T1–T11 done, T12 (production) is the owner's.
**Plan 009** `plans/009-fix-issues-and-technical-debt/` (20 known issues, a safety net, UI checks): Waiting for owner check: only AC-10 (one working day on production) is open. **In production since 2026-12-23 11:46 as `c0409a7`** (server 0.4.0, schema 0006, plugin 0.4.1), checked there read-only (`tasks.md` §3 T36).

## Now
- **DevHub brand** (ADR 0024): web (`df72803`) and the invitation e-mail (`invitations/mail_brand.py`, plan 008 I11: the Baton drawn with table
  cells, no image; Outlook on Windows shows the name only). Rendered in Chromium light, dark and 390 px; **no real mail client yet** (T12).
  **Not changed (owner: UI and web only):** server error prose, plugin `displayName`, the CLI sign-in page title (`loopback.py`).
- **Menu (owner, 2026-12-21):** brand and picker fixed at the top, the foot at the bottom, only the pages between scroll (`rail-scroll`, `100dvh`);
  checked from 360×640 to 3840×2160; not on a real phone or tablet. On a 27" screen the content pages keep a narrow left column (unchanged).
- **Web fixes (owner, 2026-12-21):** the build chain shows a 7-digit commit (`shortCommit`, full id on hover) and cuts long text; a wide table in a stretched panel scrolls at the panel's bottom edge; with no build or run the command is in the middle section with a copy icon (`CopyField iconOnly`). `check.py --full` and `e2e.py` green.
- Continuous deploy (ADR 0017, 0018): `check` (`check.py --full`, `e2e.py`, shellcheck, actionlint, deploy sandbox test, image build) green on a push
  to `main` → `deploy.yml` → `deploy_changes.py` (skips when nothing production runs changed) → forced command `devhub-ci-deploy` (= `ci_deploy.sh`) →
  the target commit's `update.sh` (ff, backup, build, start; previous images again when a start fails, schema unchanged) → `smoke_prod.py --commit`. A failed run opens an issue.
- Backups (ADR 0019): cron 19:30 UTC `scripts/prod/offsite_backup.sh run` → restic 0.19.1 to R2 `devhub-backups/prod` (encrypted, 7/4/6), status via forced
  command `backup-status` → `backup-check.yml` 02:00 UTC. Set up on prod 2026-12-19 (restore drilled).
- Production: Akamai Linode 4 GB (`sg-sin-2`, Ubuntu 24.04.5, user `devhub`, SSH key only; the agent reaches it with the owner's key), `devhub-fw` + ufw,
  DNS at PA Việt Nam, Let's Encrypt via Caddy, R2 `devhub/prod/`. Runs **`c0409a7`, server 0.4.0** (CI deploy 2026-12-23 11:46).
- Repository: **public** `khnguyen0211/dev-hub`; ruleset on `main` (no force push, no deletion), Actions pinned by SHA. Git flow: `docs/workflow.md` §6 (`python scripts/to_main.py`,
  the owner pushes). `docs/developer-guide/` is not the agent's.
- **Harness** (ADR 0028, 0029): risky changes are attacked before `main`; `.claude/harness.json` holds what is special here; `scripts/harness_export.py` takes the rest to another project, an existing one too (tried in copies of `video-optimization`, OP-18). Its hooks are off on this PC (`.claude/settings.local.json`). `develop` is ahead of `main` by this work only (no product code).
- Plugin 0.4.1 on GitHub's `main`, devices on 0.3.0. This PC: MCP `dev-hub` → prod, `dev-hub-local` → :5173/mcp; hooks off. Dev: `scripts/dev/start.cmd` →
  http://localhost:5173 (hot reload); port 8080 is taken here: local stack and e2e use 8090.

## Next
0. Owner: answer on OP-9, OP-10, OP-11 (data lost with a repeated key; a hook that arrives by `pull`; deletes by a device token). Then the agent writes plan 010. Do not push `develop` before: the repository is public and the register names them.
   Agent: the export into the real `video-optimization`, once its open changes are committed; `python scripts/to_main.py` (the landing page session has committed, the tree is clean).
1. Owner, plan 009: use production for one working day (AC-10): push a run, a push from a device, the web on a phone; then plan 009 `Done`. New feature ideas are parked (owner, 2026-12-23).
2. Owner: finish plan 008 T12: on the VPS `DEVHUB_MAIL_FROM` says `DevHub` and the server was restarted (2026-12-21, owner ran it); a new invitation must show that sender and the mark (AC-9). The same line in the local `.env`, then restart the dev server.
3. Owner: check plans 006 and 007 (then `Done`). Agent: read `~/.devhub-backup-status` and the `backup-check` run.
4. Owner: plan 005 T17 steps 6–7 (plugin 0.3.2, a push into `Logs/<ticket>/`, AC-10); plan 004 AC-5, AC-6, AC-8; then 004, 001, 002 `Done`.

## Waiting for the owner
- **Plan 011** `plans/011-landing-page/` (the landing page at `/`, mockup `mockups/011-landing-page/round-6/g-8.html`): approve it and answer `requirements.md` §9 (address behind Contact, sign-in link, off by default, Vietnamese). Then a new session starts with T1. No nginx: Caddy serves it, one line in `.env` on the VPS.
- Brand, optional: a crisp image of the Baton in the e-mail instead of cells (needs plan 008's no-image rule lifted); plugin `displayName` and the CLI sign-in page title (both need plugin 0.3.3); server error prose; a version bump to 0.3.1.
- **Later (owner, 2026-12-19): copy `~/.config/devhub/backup-password` off the VPS** from a terminal outside Claude; without it a lost VPS means
  unreadable R2 backups (plan 007 AC-6).
- Plan 008: Resend domain `dev-hub.cloud` was Partially Verified on 2026-12-20; sender `invite@dev-hub.cloud`. Local test: fill `DEVHUB_MAIL_FROM` and the
  key in `.env`, run `scripts\dev\start.cmd` (not first start).
- Decisions in `docs/open-points.md`: OP-1, OP-2, OP-5, OP-6, OP-8 to OP-12 (OP-9 and OP-10 first).
- Delete the prod test leftovers (project `plan-005-check`, device `agent-test-pc`, admin `agent-test@dev-hub.local`)?
- OAuth metadata: add `none` (plan 003 I39)? "account" in join/connect pages vs `docs/glossary.md`?
- Review ADR 0017–0019 and the agent's decisions: plans 003 (I1–I22, I34–I40), 004 (I1–I8), 005 (I1–I33, FR-6), 006 (I1–I9), 007 (I1–I3), 008 (I1–I11); confirm
  the plan 007 go, retention 7/4/6, GHCR later (I8).
- Trim `~/.claude/CLAUDE.md` (`docs/harness.md` §6); change the web password if the one posted in the chat was used.
- Akamai trial: teardown before about 2027-02-25 (runbook "Teardown"; also remove the CI key and environment).
## Recent decisions
- ADR 0029 (2026-12-23): the harness is shared files plus one configuration, exported by a script. ADR 0028: risky changes are attacked before `main`; known gaps in `docs/open-points.md`; why defects got through in `docs/escapes.md`.
- Owner 2026-12-21: the e-mail too (agent: the Baton as table cells, plan 008 I11). DevHub with the Baton mark and the T2 wordmark, web only for now, a handoff instead of a plan (ADR 0024). Agent: Syne 800 self-hosted,
  the version line under the name in the rail, a title per route.
