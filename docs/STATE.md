# State

Overwritten by `/checkpoint`. At most 60 lines. Last update: 2026-12-19 00:15 (plan 005 drafted).

## Phase
Phase 1, MVP (ADR 0004, 0005, 0006 superseded by 0011). **dev-hub runs in production at https://dev-hub.cloud**
(plan 004, ADR 0012). Plan 004 `plans/004-deploy-akamai/`: In progress, T1–T10 done, T11–T12 open on AC-5, AC-6,
AC-8. Plans 001 (AC-7) and 002 (AC-9) close with it. Plan 003: Done.
**Plan 005** `plans/005-project-trees-and-sub-folders/`: Waiting for approval (branch
`plan/005-project-trees-and-sub-folders`; mockup round 2 approved).

## Now
- Production: one Akamai Linode 4 GB (`sg-sin-2`, Ubuntu 24.04.5, user `devhub`, SSH key only, no root login, no
  Akamai Backups), firewall `devhub-fw` + ufw; DNS A record at PA Việt Nam; Let's Encrypt through Caddy; R2 on
  (`devhub/prod/`, `storage check` PASS). Smoke test GREEN 8/8 (2026-12-18). `update.sh` ran green once.
- Repository: private `khnguyen0211/dev-hub`; `main` deployed (`0407c64`); `develop` has the merge of
  `fix/state-after-first-deploy` (`3922e4a`, docs only, not pushed).
- Users on prod: the owner (admin) and one member; project `fanatec-core`; devices `dev-pc` and `test-pc` connected.
- This PC: Claude Code MCP `dev-hub` → production, `dev-hub-local` → http://localhost:5173/mcp. All hooks are off on
  this PC (`.claude/settings.local.json`, owner 2026-12-18); the committed guard still applies elsewhere.
- Agent access to the VPS: the owner approved SSH by the agent on 2026-12-18; secrets and passwords stay the owner's
  to type (R2 keys, admin password, sudo).
- Dev: `scripts/dev/start.cmd` → http://localhost:5173. Port 8080 is taken on this PC: local stack and e2e use 8090.

## Next
1. Owner reviews plan 005 (requirements §9 has 7 decisions; ADR 0014 Proposed). After `Approved`: T1 (checks before
   code), then groups G2–G7 of `tasks.md`, each closed with `/checkpoint`.
2. Owner: plan 004 AC-5, AC-6, AC-8; then plans 004, 001 and 002 `Done`.
3. Deploy of a change: branch → `develop` → `main` (agent, when asked), `git push origin main develop` (owner), CI
   green, `update.sh` on the VPS, then `python scripts/smoke_prod.py https://dev-hub.cloud`.
4. Later: `evals/run.py` (scenario runner), plan 003 `tasks.md` §4 items.

## Waiting for the owner
- Plan 005 approval and its §9 decisions (error contract ADR 0014, archive kinds, build text preview, `mkdir --open`
  removed, limits, Files tree markers, `names check` in `update.sh`).
- Change the web password if the one posted in the chat was used.
- The same no-prompt policy in `~/.claude` for other projects (only this repository is set).
- OAuth metadata lists `client_secret_post`/`basic`, not `none` (SDK default, D4.2): add `none`? (plan 003 I39)
- "account" in the join and connect pages and in `has_account` versus `docs/glossary.md`: allow it or rename.
- Review of the agent decisions I1–I22 and I34–I40 (plan 003 `tasks.md` §3), plan 004 I1–I8.
- Trim `~/.claude/CLAUDE.md` (`docs/harness.md` §6). (The `claude-cloud/` rename is plan 005 T15.)
- Akamai trial: teardown before about 2027-02-25 (runbook "Teardown"; auto memory reminds from 2027-02-15).

## Recent decisions
- Owner 2026-12-18/19: a push creates folders when the project allows it (ADR 0013, partly supersedes 0005); builds
  and runs hold files only, archives never opened (ADR 0015); every error states cause and fix (ADR 0014, shape
  Proposed); mockup 005 round 2 approved.
- Owner 2026-12-18: deploy by clone + build on the VPS; no Akamai Backups; agent may operate the VPS over SSH.
- ADR 0012 one VPS, manual deploy, CI only checks; ADR 0011 users, devices and OAuth; ADR 0009 branches.
