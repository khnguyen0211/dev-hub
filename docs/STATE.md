# State

Overwritten by `/checkpoint`. At most 60 lines. Last update: 2026-12-19 19:24 (plan 005 deployed: production runs `1c7dba6`; CLI UTF-8 fix I33, plugin 0.3.2 on `develop`).

## Phase
Phase 1, MVP (ADR 0004, 0005, 0006 superseded by 0011). **dev-hub runs in production at https://dev-hub.cloud**
(plan 004, ADR 0012). Plan 004 `plans/004-deploy-akamai/`: In progress, T1–T10 done, T11–T12 open on AC-5, AC-6,
AC-8. Plans 001 (AC-7) and 002 (AC-9) close with it. Plan 003: Done.
**Plan 005** `plans/005-project-trees-and-sub-folders/`: In progress. G1–G7 done; T17 steps 1–5 done by the agent
2026-12-19 (deploy of `1c7dba6`); I33 (plugin 0.3.2) committed on `develop` after the deploy, not pushed. Left: the
owner's steps 6–7 of `tasks.md` §2 (AC-10), then status `Done`.

## Now
- Production: Akamai Linode 4 GB (`sg-sin-2`, Ubuntu 24.04.5, user `devhub`, SSH key only; the agent reaches it as
  `ssh devhub@104.64.217.20`, the host key is known by IP, not by name), `devhub-fw` + ufw, DNS at PA Việt Nam, Let's
  Encrypt via Caddy, R2 `devhub/prod/`. Runs **`1c7dba6`, server 0.3.0** since 2026-12-19 ~19:00 (`update.sh`: backup
  `backups/devhub-2026-12-19-115913.dump` + blobs tgz, `names check` clean; smoke GREEN 9/9; alembic 0005; storage check PASS).
- Production checks of plan 005 (signed in, project `plan-005-check`, owner's device `agent-test-pc`): S1–S6 pass
  (`tasks.md` T17 evidence). Test leftovers on prod: project `plan-005-check`, device `agent-test-pc` (owner's
  account), unused admin user `agent-test@dev-hub.local` (made by the agent; owner chose it, then the sign-in rule
  stopped its use). Test data, may be cleared.
- Repository: private `khnguyen0211/dev-hub`. **Git flow ADR 0016**: commit all work on `develop`, never create a
  branch, never commit on `main`; release = `git checkout main && git merge --ff-only develop && git checkout
  develop` only when the owner asks, with `check.py --full` + `e2e.py` green. `main` = `origin/main` = `1c7dba6`
  (deployed); `develop` one commit ahead (I33), not pushed.
- Plugin: 0.3.2 on `develop` (CLI prints UTF-8 whatever the code page); `main` holds 0.3.1, which crashes
  `devhub --json` refusals on Windows pipes. Devices still run 0.3.0.
- This PC: MCP `dev-hub` → production (not signed in here), `dev-hub-local` → http://localhost:5173/mcp; the repo's CLI
  (`python -m devhub_cli`) is signed in to production as the owner @ `agent-test-pc`; all hooks off here
  (`.claude/settings.local.json`, owner 2026-12-18).
- Agent access to the VPS: SSH approved by the owner (2026-12-18, again 2026-12-19 for the deploy); secrets and
  passwords stay the owner's to type; the agent never types a password into a production sign-in page.
- Dev: `scripts/dev/start.cmd` → http://localhost:5173. Port 8080 is taken on this PC: local stack and e2e use 8090.

## Next
1. Owner: release I33 (`--ff-only` to `main`, `git push origin develop main`) so devices get plugin 0.3.2; no
   server change, so no deploy is needed (`update.sh` would rebuild the same server code).
2. Owner, T17 steps 6–7 (`tasks.md` §2): `claude plugin update dev-hub` on `dev-pc` and `test-pc` (0.3.2), then a
   push into a new `Logs/<ticket>/` from Claude Code (AC-10). Then plan 005 `Done` (status line + roadmap).
3. Owner: plan 004 AC-5, AC-6, AC-8; then plans 004, 001 and 002 `Done`.

## Waiting for the owner
- FR-6 says a run takes "1 to 100" files; the code keeps 0 to 100 (I24: MCP `push_run` logs optional since 0.1.0).
  Confirm, then FR-6 is reworded.
- Delete the prod test leftovers (project `plan-005-check` on the web, device `agent-test-pc` in My devices, user
  `agent-test@dev-hub.local` by SQL: no delete command exists)?
- Continuous deploy: option B of ADR 0012 after plan 005; backlog or ADR?
- Local `.env`: the Postgres password holds `@`, which `DEVHUB_DATABASE_URL` in `compose.yaml` does not encode.
- OAuth metadata: add `none` (plan 003 I39)? "account" in join/connect pages vs `docs/glossary.md`?
- Review of agent decisions: plan 003 I1–I22, I34–I40; plan 004 I1–I8; plan 005 I1–I33.
- Web nit seen on prod: the rail breaks "dev-hub" over two lines next to `0.3.0 · 1c7dba6` at 1536 px.
- Trim `~/.claude/CLAUDE.md` (`docs/harness.md` §6); change the web password if the one posted in the chat was used.
- Akamai trial: teardown before about 2027-02-25 (runbook "Teardown"; auto memory reminds from 2027-02-15).

## Recent decisions
- Agent 2026-12-19: I33 (plan 005 `tasks.md` §3) CLI prints UTF-8, e2e never forces it, plugin 0.3.2.
- Owner 2026-12-19: deploy plan 005 by the agent over SSH ("cho phép ssh, run scripts"); a test user for prod checks.
- Owner 2026-12-19: ADR 0016 (supersedes 0009): all work on `develop`, `main` by `--ff-only`. Agent: plan 005 I1–I32.
- Owner 2026-12-19: plan 005 approved; ADR 0013, 0014, 0015; option B "which code runs" (T18).
- Owner 2026-12-18: ADR 0012 one VPS, manual deploy, CI only checks; ADR 0011 users, devices and OAuth.
