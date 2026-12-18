# State

Overwritten by `/checkpoint`. At most 60 lines. Last update: 2026-12-18 18:32 (dev-hub live on dev-hub.cloud).

## Phase
Phase 1, MVP (ADR 0004, 0005, 0006 superseded by 0011). **dev-hub runs in production at https://dev-hub.cloud**
(plan 004, ADR 0012). Plan 004 `plans/004-deploy-akamai/`: In progress, T1–T10 done, T11–T12 open on AC-5, AC-6,
AC-8. Plans 001 (AC-7) and 002 (AC-9) close with it. Plan 003: Done.

## Now
- Production: one Akamai Linode 4 GB (`sg-sin-2`, Ubuntu 24.04.5, user `devhub`, SSH key only, no root login, no
  Akamai Backups), firewall `devhub-fw` + ufw; DNS A record at PA Việt Nam; Let's Encrypt through Caddy; R2 on
  (`devhub/prod/`, `storage check` PASS). Smoke test GREEN 8/8. `update.sh` ran green once.
- Repository: private `khnguyen0211/dev-hub`, `main` = `develop` = deployed (`0407c64`); CI green on both.
- Users on prod: the owner (admin) and one member; project `fanatec-core`; devices `dev-pc` and `test-pc` connected.
- This PC: Claude Code MCP `dev-hub` → production, `dev-hub-local` → http://localhost:5173/mcp. All hooks are off on
  this PC (`.claude/settings.local.json`, owner 2026-12-18); the committed guard still applies elsewhere.
- Agent access to the VPS: the owner approved SSH by the agent on 2026-12-18 ("bạn tự truy cập vào ssh rồi thao tác
  các action còn lại đi"); secrets and passwords stay the owner's to type (R2 keys, admin password, sudo).
- Dev: `scripts/dev/start.cmd` → http://localhost:5173. Port 8080 is taken on this PC: local stack and e2e use 8090.

## Next
1. Owner: AC-5 (CLI `publish-build` of ~300 MB on `dev-pc`, `pull-build` on `test-pc`, SHA-256 equal), AC-6
   (`https://dev-hub.cloud/api/v1/storage`: `remote.state = "up"`, `waiting = 0`), AC-8 (`scp` a backup to the PC).
   Then the agent sets plan 004, 001 and 002 `Done`.
2. Deploy of a change: branch → `develop` → `main` (agent), `git push origin main develop` (owner), CI green, then
   `ssh devhub@<ip> "cd ~/dev-hub && sh scripts/prod/update.sh"`, then `python scripts/smoke_prod.py https://dev-hub.cloud`.
3. Backlog item "Sub-folders from agents" (`docs/roadmap.md`): noted, not started (owner: "note lại đi, chưa làm ngay").
4. Later: `evals/run.py` (scenario runner), plan 003 `tasks.md` §4 items.

## Waiting for the owner
- Sub-folders from agents: choose among proposals 1–4 in the roadmap item (agent recommends 1 + 2 + 4).
- Change the web password if the one posted in the chat was used.
- The same no-prompt policy in `~/.claude` for other projects (only this repository is set).
- OAuth metadata lists `client_secret_post`/`basic`, not `none` (SDK default, D4.2): add `none`? (plan 003 I39)
- "account" in the join and connect pages and in `has_account` versus `docs/glossary.md`: allow it or rename.
- Review of the agent decisions I1–I22 and I34–I40 (plan 003 `tasks.md` §3), plan 004 I1–I8.
- Rename `claude-cloud/` to `dev-hub/` in the docs; trim `~/.claude/CLAUDE.md` (`docs/harness.md` §6).
- Akamai trial: teardown before about 2027-02-25 (runbook "Teardown"; auto memory reminds from 2027-02-15).

## Recent decisions
- Owner 2026-12-18: deploy by clone + build on the VPS (not Docker Hub); no Akamai Backups; SSH from any address;
  agent may operate the VPS over SSH; all hooks off on this PC; sub-folder fix noted for later.
- ADR 0012 one VPS, manual deploy, CI only checks; ADR 0011 users, devices and OAuth; ADR 0009 branches.
