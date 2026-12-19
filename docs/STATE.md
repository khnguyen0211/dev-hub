# State

Overwritten by `/checkpoint`. At most 60 lines. Last update: 2026-12-19 19:45 (plan 006 continuous deploy built; production runs `888d009`, deployed through the CI key).

## Phase
Phase 1, MVP (ADR 0004, 0005, 0006 superseded by 0011). **dev-hub runs in production at https://dev-hub.cloud**
(plan 004, ADR 0012, deploys by ADR 0017). Plan 004 `plans/004-deploy-akamai/`: In progress, T1–T10 done, T11–T12
open on AC-5, AC-6, AC-8. Plans 001 (AC-7) and 002 (AC-9) close with it. Plan 003: Done.
**Plan 005**: In progress, left: the owner's steps 6–7 of `tasks.md` §2 (AC-10), then `Done`.
**Plan 006** `plans/006-continuous-deploy/`: Waiting for owner check (approval gate waived by the owner, reviews
afterwards). T1–T7 done; T8 (first GitHub Actions run) needs the owner's push.

## Now
- Continuous deploy (ADR 0017): `check` green on a push to `main` → `.github/workflows/deploy.yml` (environment
  `production`, 4 secrets set) → SSH forced command `~/.local/bin/devhub-ci-deploy` (= `scripts/prod/ci_deploy.sh`)
  → `update.sh <commit>` (exact commit, detached, log `~/deploy-logs/`) → `smoke_prod.py --commit`. Verified: CI-key
  refusals, a real deploy `1c7dba6 → 888d009`, skip; reviewer findings fixed and tested in a VPS sandbox (plan 006
  T9–T10). Not yet run by GitHub; the first run uses the clone's old `update.sh` (pulls the tip).
- Production: Akamai Linode 4 GB (`sg-sin-2`, Ubuntu 24.04.5, user `devhub`, SSH key only; the agent reaches it
  with the owner's key, host known by IP), `devhub-fw` + ufw, DNS at PA Việt Nam, Let's Encrypt via Caddy, R2
  `devhub/prod/`. Runs **`888d009`, server 0.3.0** since 2026-12-19 19:32.
- Test leftovers on prod: project `plan-005-check`, device `agent-test-pc`, unused admin user
  `agent-test@dev-hub.local`. Test data, may be cleared.
- Repository: **public** `khnguyen0211/dev-hub` (seen 2026-12-19). Git flow ADR 0016: all work on `develop`,
  `main` by `--ff-only` when the owner asks. `main` = `origin/*` = `888d009`; `develop` ahead by the plan 006 commit,
  not pushed.
- Plugin: 0.3.2 on `main`. Devices still run 0.3.0.
- This PC: MCP `dev-hub` → production, `dev-hub-local` → http://localhost:5173/mcp; repo CLI signed in to production
  as the owner @ `agent-test-pc`; all hooks off here (`.claude/settings.local.json`).
- Agent access to the VPS: SSH approved by the owner (2026-12-18, 2026-12-19: "làm mọi thứ vs project này").
- Dev: `scripts/dev/start.cmd` → http://localhost:5173. Port 8080 is taken on this PC: local stack and e2e use 8090.

## Next
1. Owner: `git checkout main && git merge --ff-only develop && git checkout develop && git push origin develop main`
   → Actions: `check` then `deploy` green (plan 006 AC-4), then a manual run (AC-5); fill T8, status `Done`.
2. Owner, plan 005 T17 steps 6–7: plugin 0.3.2 on both devices, a push into a new `Logs/<ticket>/` (AC-10).
3. Owner: plan 004 AC-5, AC-6, AC-8; then plans 004, 001 and 002 `Done`.

## Waiting for the owner
- Review ADR 0017 and plan 006 (I1, I2).
- The VPS IP was written in earlier `docs/STATE.md` versions, now in the history of a public repository
  (`.claude/rules/deploy.md` forbids it). Key-only SSH limits the risk; make the repo private again, or accept.
- FR-6 of plan 005: 0 to 100 files per run (I24). Confirm, then reworded.
- Delete the prod test leftovers (above)?
- Local `.env`: the Postgres password holds `@`, which `DEVHUB_DATABASE_URL` in `compose.yaml` does not encode.
- OAuth metadata: add `none` (plan 003 I39)? "account" in join/connect pages vs `docs/glossary.md`?
- Review of agent decisions: plan 003 I1–I22, I34–I40; plan 004 I1–I8; plan 005 I1–I33; plan 006 I1–I2.
- Web nit seen on prod: the rail breaks "dev-hub" over two lines next to `0.3.0 · <commit>` at 1536 px.
- Trim `~/.claude/CLAUDE.md` (`docs/harness.md` §6); change the web password if the one posted in the chat was used.
- Akamai trial: teardown before about 2027-02-25 (runbook "Teardown"; also remove the CI key and environment).

## Recent decisions
- Owner 2026-12-19: CI/CD deploys `main` on push; agent may SSH and do everything; plan reviewed afterwards.
  Agent: ADR 0017 (forced SSH command, `workflow_run` after `check`, builds stay on the VPS), plan 006 I1–I2.
- Agent 2026-12-19: I33 (plan 005) CLI prints UTF-8, plugin 0.3.2.
- Owner 2026-12-19: ADR 0016 (supersedes 0009): all work on `develop`, `main` by `--ff-only`.
- Owner 2026-12-18: ADR 0012 one VPS (deploy by hand superseded by 0017); ADR 0011 users, devices and OAuth.
