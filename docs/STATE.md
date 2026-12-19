# State

Overwritten by `/checkpoint`. At most 60 lines. Last update: 2026-12-19 14:54 (plan 005 G4 done: folders from a push; plugin 0.3.0 (T10) done; G5 T9 next).

## Phase
Phase 1, MVP (ADR 0004, 0005, 0006 superseded by 0011). **dev-hub runs in production at https://dev-hub.cloud**
(plan 004, ADR 0012). Plan 004 `plans/004-deploy-akamai/`: In progress, T1–T10 done, T11–T12 open on AC-5, AC-6,
AC-8. Plans 001 (AC-7) and 002 (AC-9) close with it. Plan 003: Done.
**Plan 005** `plans/005-project-trees-and-sub-folders/`: In progress (approved 2026-12-19; branch
`plan/005-project-trees-and-sub-folders`). G1 (T1), G2 (T2–T4 errors), G3 (T5–T6 names, kinds, migration 0005), G4 (T7–T8 folders from a push,
`PATCH /projects/{p}`, `created_folders`, `kind`) and T10 (plugin 0.3.0) done and committed, not pushed. T9 next.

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
1. Plan 005 T9 (G5): module `server/app/modules/records/` (`RecordPolicy`, `RECORD_RULES`, `RecordIntake`,
   `RecordReader`), builds and runs use it, run limit 100, `GET …/builds/{v}/files/{name}/lines`, `not_readable`,
   MCP `list_builds`/`list_runs`/`read_run_log`/`push_run` (tech design D5.3, `tasks.md` row T9); `runs/service.py`
   (272 lines) split. Then the skill names the run limit (I21). Close G5 with `/checkpoint`.
2. G6: T11 web `Tree` + `lib/tree-model.ts`, T12 structure panel (setting switch, `is_open` controls removed:
   `web/src/features/projects/structure-panel.tsx`, `files/file-inspector.tsx`, `files-page.tsx` still use it).
3. G7: T13 e2e S17/S18, T14 scenario evals (`push_files`, `get_project` texts changed), T15 docs + `claude-cloud/`
   rename + `SERVER_VERSION` 0.3.0, T16 `check.py --full`, `e2e.py`, browser, reviewer. T17 deploy is the owner's.
4. Stop point before T17 at the latest: the read-only production precheck of `tasks.md` §0 (owner, or agent over
   SSH with approval in the prompt); any row printed → design the clash away with the owner.
5. Owner: plan 004 AC-5, AC-6, AC-8; then plans 004, 001 and 002 `Done`. Deploy of a change: branch → `develop` → `main` (agent, when asked), `git push origin main develop` (owner), CI
   green, `update.sh` on the VPS, then `python scripts/smoke_prod.py https://dev-hub.cloud`.

## Waiting for the owner
- Review and push of `plan/005-project-trees-and-sub-folders` (G1–G4, T10 committed; nothing pushed).
- Who runs the production precheck of plan 005 `tasks.md` §0 (read-only SQL); review of plan 005 I1–I21.
- Local `.env`: the Postgres password holds `@`, which `DEVHUB_DATABASE_URL` in `compose.yaml` does not encode, so
  the local Docker stack's server cannot reach its database (found 2026-12-19 in T6). Change the password or encode it.
- Change the web password if the one posted in the chat was used.
- The same no-prompt policy in `~/.claude` for other projects (only this repository is set).
- OAuth metadata lists `client_secret_post`/`basic`, not `none` (SDK default, D4.2): add `none`? (plan 003 I39)
- "account" in the join and connect pages and in `has_account` versus `docs/glossary.md`: allow it or rename.
- Review of the agent decisions I1–I22 and I34–I40 (plan 003 `tasks.md` §3), plan 004 I1–I8.
- Trim `~/.claude/CLAUDE.md` (`docs/harness.md` §6). (The `claude-cloud/` rename is plan 005 T15.)
- Akamai trial: teardown before about 2027-02-25 (runbook "Teardown"; auto memory reminds from 2027-02-15).

## Recent decisions
- Agent 2026-12-19 (plan 005 `tasks.md` §3): I1–I21, the newest from the G4 review (setting read under the lock,
  answers in path order, lookup in chunks, tests split, plugin 0.3.0 before T9).
- Owner 2026-12-19: plan 005 approved; §9 accepted; folder and file never share a name (D10.14); explicit creation
  makes parents (D10.15); deploy once after the whole plan. ADR 0013 (push creates folders), 0014 (cause and fix),
  0015 (builds and runs hold files only); mockup 005 round 2 approved.
- Owner 2026-12-18: deploy by clone + build on the VPS; no Akamai Backups; agent may operate the VPS over SSH.
- ADR 0012 one VPS, manual deploy, CI only checks; ADR 0011 users, devices and OAuth; ADR 0009 branches.
