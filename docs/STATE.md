# State

Overwritten by `/checkpoint`. At most 60 lines. Last update: 2026-12-19 23:34 (plan 007 off-site backups set up and drilled on production; plan 006 review fixes; production runs `888d009`).

## Phase
Phase 1, MVP (ADR 0004, 0005, 0006 superseded by 0011). **dev-hub runs in production at https://dev-hub.cloud**
(plan 004, ADR 0012, deploys by ADR 0017). Plan 004 `plans/004-deploy-akamai/`: In progress, T1–T10 done, T11–T12
open on AC-5, AC-6, AC-8. Plans 001 (AC-7) and 002 (AC-9) close with it. Plan 003: Done.
**Plan 005**: In progress, left: the owner's steps 6–7 of `tasks.md` §2 (AC-10), then `Done`.
**Plan 006** `plans/006-continuous-deploy/`: Waiting for owner check (approval gate waived by the owner, reviews
afterwards). T1–T7, T9–T16 done (T11–T16: review fixes, ADR 0018); T8 (first GitHub Actions run) needs the owner's push.
**Plan 007** `plans/007-off-site-backups/`: Waiting for owner check (owner's conditional go); T1–T7, T9 done; T8
(`backup-check.yml` on GitHub) needs the push.

## Now
- Continuous deploy (ADR 0017, 0018): `check` (`check.py --full`, `e2e.py`, shellcheck, actionlint, deploy sandbox
  test, image build) green on a push to `main` → `deploy.yml` → `scripts/deploy_changes.py` (skip when nothing
  production runs changed) → SSH forced command `~/.local/bin/devhub-ci-deploy` (= repo `ci_deploy.sh`, installed
  2026-12-19 23:00) → the target commit's `update.sh` (ff, backup, build, names check, start; clone and tags put back
  on failure; previous images again when a start fails with the schema unchanged) → `smoke_prod.py --commit`. A
  failed run opens the issue "Production deploy failed". Verified: sandbox 15/15, prod skip; not yet run by GitHub.
- GitHub: ruleset on `main` (no force push, no deletion), Actions pinned by SHA (2026-12-19).
- Backups (ADR 0019): cron 19:30 UTC `scripts/prod/offsite_backup.sh run` → `backup.sh` → restic 0.19.1 to R2
  `devhub-backups/prod` (encrypted, 7/4/6), status via forced command `backup-status` → `backup-check.yml` 02:00 UTC.
  Set up on prod 2026-12-19 (snapshots `0f0eb5ef`, `cace2f6e`, restore drilled); the cron needs the commit deployed.
- Production: Akamai Linode 4 GB (`sg-sin-2`, Ubuntu 24.04.5, user `devhub`, SSH key only; the agent reaches it
  with the owner's key, host known by IP), `devhub-fw` + ufw, DNS at PA Việt Nam, Let's Encrypt via Caddy, R2
  `devhub/prod/`. Runs **`888d009`, server 0.3.0** since 2026-12-19 19:32.
- Test leftovers on prod: project `plan-005-check`, device `agent-test-pc`, admin `agent-test@dev-hub.local`.
- Repository: **public** `khnguyen0211/dev-hub` (seen 2026-12-19). Git flow ADR 0016: all work on `develop`,
  `main` by `--ff-only` when the owner asks. `main` = `origin/*` = `888d009`; `develop` ahead by plan 006 and 007
  commits, not pushed. `docs/developer-guide/` is untracked and not the agent's (left alone).
- Plugin: 0.3.2 on `main`, devices on 0.3.0. This PC: MCP `dev-hub` → prod, `dev-hub-local` → :5173/mcp; CLI on prod as the owner @ `agent-test-pc`; hooks
  off here. Agent SSH to the VPS approved by the owner (2026-12-18, 2026-12-19: "làm mọi thứ vs project này").
- Dev: `scripts/dev/start.cmd` → http://localhost:5173. Port 8080 is taken on this PC: local stack and e2e use 8090.

## Next
1. Owner: copy `~/.config/devhub/backup-password` off the VPS (plan 007 AC-6). Then `git checkout main && git merge
   --ff-only develop && git checkout develop && git push origin develop main` → `check` then `deploy` green (plan 006
   AC-4, AC-5); Actions → backup-check → Run workflow green (plan 007 T8); fill both T8, `Done`.
2. Owner, plan 005 T17 steps 6–7: plugin 0.3.2 on both devices, a push into a new `Logs/<ticket>/` (AC-10).
3. Owner: plan 004 AC-5, AC-6, AC-8; then plans 004, 001 and 002 `Done`.

## Waiting for the owner
- Review ADR 0017–0019, plans 006 (I1–I9), 007 (I1–I3); confirm the plan 007 go, retention 7/4/6, GHCR later (I8).
- The VPS IP was written in earlier `docs/STATE.md` versions, now in the history of a public repository
  (`.claude/rules/deploy.md` forbids it). Key-only SSH limits the risk; make the repo private again, or accept.
- FR-6 of plan 005: 0 to 100 files per run (I24). Confirm, then reworded.
- Delete the prod test leftovers (above)? Local `.env`: the Postgres password holds `@`, which `DEVHUB_DATABASE_URL` in `compose.yaml` does not encode.
- OAuth metadata: add `none` (plan 003 I39)? "account" in join/connect pages vs `docs/glossary.md`?
- Review of agent decisions: plan 003 I1–I22, I34–I40; plan 004 I1–I8; plan 005 I1–I33.
- Web nit: the rail breaks "dev-hub" over two lines at 1536 px. Trim `~/.claude/CLAUDE.md` (`docs/harness.md` §6);
  change the web password if the one posted in the chat was used.
- Akamai trial: teardown before about 2027-02-25 (runbook "Teardown"; also remove the CI key and environment).

## Recent decisions
- Owner 2026-12-19: off-site backups if effort and impact are small. Agent: ADR 0019, plan 007.
- Owner 2026-12-19: fix every item of the CI/CD review. Agent: ADR 0018, plan 006 I4–I9.
- Owner 2026-12-19: CI/CD deploys `main` on push; agent may SSH and do everything. Agent: ADR 0017, plan 006.
- Owner 2026-12-19: ADR 0016 (supersedes 0009): all work on `develop`, `main` by `--ff-only`.
