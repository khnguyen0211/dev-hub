# State

Overwritten by `/checkpoint`. At most 60 lines. Last update: 2026-12-25 00:21 (two environments and smaller builds, ADR 0034, wait for a review).

## Phase
Phase 1, MVP (ADR 0004, 0005, 0006 superseded by 0011). **dev-hub runs in production at https://dev-hub.cloud**
(plan 004, ADR 0012, deploys by ADR 0017). Plan 004 `plans/004-deploy-akamai/`: In progress, T1–T10 done, T11–T12
open on AC-5, AC-6, AC-8. Plans 001 (AC-7) and 002 (AC-9) close with it. Plan 003: Done.
**Plan 005**: In progress, left: the owner's steps 6–7 of `tasks.md` §2 (AC-10), then `Done`.
**Plan 006** `plans/006-continuous-deploy/`: Waiting for owner check; T1–T17 done, deployed as `503f624`.
**Plan 007** `plans/007-off-site-backups/`: Waiting for owner check; T1–T9 done, `backup-check` green on GitHub.
**Plan 008** `plans/008-invitation-email/` (mail service + invitation e-mail, Resend; ADR 0023): Waiting for owner check; T1–T11 done, T12 (production) is the owner's.
**Plan 009** `plans/009-fix-issues-and-technical-debt/` (20 known issues, a safety net, UI checks): Waiting for owner check: only AC-10 (one working day on production) is open. In production since 2026-12-23 (`c0409a7`), checked there read-only (`tasks.md` §3 T36).
**Plan 011** `plans/011-landing-page/` (the landing page at `/`, off by default): Waiting for owner check: live since 2026-12-24 00:35; left are AC-4 (signed in) and AC-5 (one push).

## Now
- **Release 0.5.0 is in production** (now `947f357`) since 2026-12-24 (CI deploy; schema stays 0006): the landing page (`DEVHUB_LANDING=on` on the VPS) and the fixes of OP-9 to OP-11
  (ADR 0030, 0031, 0032: a used `client_key` repeats only the same call; a pull leaves out files that tools obey; builds and runs are deleted on the web only). Smoke test GREEN after the switch.
- **On `develop`, not on `main`**: ADR 0034: `scripts/stg` is gone, the libraries are an image layer of their own (a changed line stores 1 MB of build cache, was 228), test runs remove old images. `check.py --full`, `e2e.py --down` and the upgrade rehearsal from `947f357` are green; the review is missing.
- **Waits for the owner's push**: `check.py --changed` (ADR 0033): here run the tests that a change can break, GitHub runs all. The push still deploys once (a new test under `server/`), with the same product.
- Landing page: a "Login" link in the thank-you, and a reload starts at the opening (plan 011 §9.6, §9.7); live and checked in Chrome 2026-12-24.
- **DevHub brand** (ADR 0024): web and invitation e-mail; **no real mail client yet** (plan 008 T12). Not changed: server error prose, plugin `displayName`, the CLI sign-in page.
- **Web (owner, 2026-12-21):** the menu and the web fixes are live and checked from 360×640 to 3840×2160, not on a real phone or tablet.
- Continuous deploy (ADR 0017, 0018): `check` (`check.py --full`, `e2e.py`, shellcheck, actionlint, deploy sandbox test, image build) green on a push
  to `main` → `deploy.yml` → `deploy_changes.py` (skips when nothing production runs changed) → forced command `devhub-ci-deploy` (= `ci_deploy.sh`) →
  the target commit's `update.sh` (ff, backup, build, start; previous images again when a start fails, schema unchanged) → `smoke_prod.py --commit`. A failed run opens an issue.
- Backups (ADR 0019): cron 19:30 UTC `scripts/prod/offsite_backup.sh run` → restic 0.19.1 to R2 `devhub-backups/prod` (encrypted, 7/4/6), status via forced
  command `backup-status` → `backup-check.yml` 02:00 UTC. Set up on prod 2026-12-19 (restore drilled).
- Production: Akamai Linode 4 GB (`sg-sin-2`, Ubuntu 24.04.5, user `devhub`, SSH key only; the agent reaches it with the owner's key), `devhub-fw` + ufw,
  DNS at PA Việt Nam, Let's Encrypt via Caddy, R2 `devhub/prod/`. Runs **`947f357`, server 0.5.0**.
- Repository: **public** `khnguyen0211/dev-hub`; ruleset on `main` (no force push, no deletion), Actions pinned by SHA. Git flow: `docs/workflow.md` §6 (`python scripts/to_main.py`,
  the owner pushes). `docs/developer-guide/` is not the agent's.
- **Harness** (ADR 0028, 0029): risky changes are attacked before `main`; `.claude/harness.json` holds what is special here; `scripts/harness_export.py` takes the rest to another project, an existing one too (tried in copies of `video-optimization`, OP-18). Its hooks are off on this PC (`.claude/settings.local.json`). 
- Plugin 0.5.0 on GitHub's `main`, devices on older ones. This PC: MCP `dev-hub` → prod, `dev-hub-local` → :5173/mcp; hooks off. Dev: `scripts/dev/start.cmd` →
  http://localhost:5173 (hot reload); port 8080 is taken here: local stack and e2e use 8090.

## Next
0. Owner: push `develop` and `main`. Plan 011: open https://dev-hub.cloud signed in and on a real phone (OP-20), one push from a device; then plan 011 `Done`. Update the plugin to 0.5.0 on every device
   (older ones still write tools' files). Agent: the export into the real `video-optimization`, once its open changes are committed. Agent: `reviewer` on the commit of ADR 0034 (risky: both Dockerfiles, `scripts/prod/start.sh`), a row in `docs/reviews.md`, then `python scripts/to_main.py --tested`. The push deploys: the VPS builds all libraries once more.
1. Owner, plan 009: use production for one working day (AC-10): push a run, a push from a device, the web on a phone; then plan 009 `Done`. New feature ideas are parked (owner, 2026-12-23).
2. Owner: finish plan 008 T12: on the VPS `DEVHUB_MAIL_FROM` says `DevHub` and the server was restarted (2026-12-21, owner ran it); a new invitation must show that sender and the mark (AC-9). The same line in the local `.env`, then restart the dev server.
3. Owner: check plans 006 and 007 (then `Done`). Agent: read `~/.devhub-backup-status` and the `backup-check` run.
4. Owner: plan 005 T17 steps 6–7 (plugin 0.3.2, a push into `Logs/<ticket>/`, AC-10); plan 004 AC-5, AC-6, AC-8; then 004, 001, 002 `Done`.

## Waiting for the owner
- The new text of the landing page, written by the agent on the owner's request (`plans/011-landing-page/tasks.md` §3): above all its headline.
- Brand, optional: a crisp image of the Baton in the e-mail instead of cells (needs plan 008's no-image rule lifted); plugin `displayName` and the CLI sign-in page title (both need plugin 0.3.3); server error prose; a version bump to 0.3.1.
- **Later (owner, 2026-12-19): copy `~/.config/devhub/backup-password` off the VPS** from a terminal outside Claude; without it a lost VPS means
  unreadable R2 backups (plan 007 AC-6).
- Plan 008: Resend domain `dev-hub.cloud` was Partially Verified on 2026-12-20; sender `invite@dev-hub.cloud`.
- Decisions in `docs/open-points.md`: OP-1, OP-2, OP-5, OP-6, OP-8, OP-12.
- Delete the prod test leftovers (project `plan-005-check`, device `agent-test-pc`, admin `agent-test@dev-hub.local`)?
- OAuth metadata: add `none` (plan 003 I39)? "account" in join/connect pages vs `docs/glossary.md`?
- Review ADR 0017–0019 and the agent's decisions: plans 003 (I1–I22, I34–I40), 004 (I1–I8), 005 (I1–I33, FR-6), 006 (I1–I9), 007 (I1–I3), 008 (I1–I11); confirm
  the plan 007 go, retention 7/4/6, GHCR later (I8).
- Trim `~/.claude/CLAUDE.md` (`docs/harness.md` §6); change the web password if the one posted in the chat was used.
- Akamai trial: teardown before about 2027-02-25 (runbook "Teardown"; also remove the CI key and environment).
## Recent decisions
- ADR 0033 (2026-12-24): idea and table by the owner, mechanism by the agent. ADR 0030, 0031, 0032 (2026-12-23): see "Now". Design by the agent, the fixes ordered by the owner.
- ADR 0028, 0029: risky changes are attacked before `main`; the harness is exported by a script. ADR 0024: DevHub with the Baton mark.
