# State

Overwritten by `/checkpoint`. At most 60 lines. Last update: 2026-12-19 16:30 (session close: git flow ADR 0016 in force, all work on develop; plan 005 T9 next).

## Phase
Phase 1, MVP (ADR 0004, 0005, 0006 superseded by 0011). **dev-hub runs in production at https://dev-hub.cloud**
(plan 004, ADR 0012). Plan 004 `plans/004-deploy-akamai/`: In progress, T1–T10 done, T11–T12 open on AC-5, AC-6,
AC-8. Plans 001 (AC-7) and 002 (AC-9) close with it. Plan 003: Done.
**Plan 005** `plans/005-project-trees-and-sub-folders/`: In progress (approved 2026-12-19; on `develop`). G1 (T1), G2 (T2–T4 errors), G3 (T5–T6 names, kinds, migration 0005), G4 (T7–T8 folders from a push,
`PATCH /projects/{p}`, `created_folders`, `kind`) and T10 (plugin 0.3.0) done, merged and **deployed** (owner
2026-12-19: "deploy luôn", before the plan ends). T9 next; the rest deploys when done.

## Now
- Production: Akamai Linode 4 GB (`sg-sin-2`, Ubuntu 24.04.5, user `devhub`, SSH key only, no root login, no Akamai
  Backups), `devhub-fw` + ufw, DNS at PA Việt Nam, Let's Encrypt via Caddy, R2 `devhub/prod/`. Deployed `c650089` 2026-12-19 ~15:57 (migration 0005, `names check` clean,
  smoke GREEN 9/9; data: owner + 1 member, `fanatec-core`, devices `dev-pc`, `test-pc`; pre-deploy backup `backups/devhub-2026-12-19-085623.dump` + blobs tgz). Web still shows the
  open-folder control, no setting switch (T12); meta says 0.2.0 (T18). Signed-in check on prod not done (this PC's
  CLI is not signed in to prod; test project `plan-005-check` proposed, not created).
- Repository: private `khnguyen0211/dev-hub`. **Git flow ADR 0016**: commit all work on `develop`, never create a
  branch, never commit on `main`; release = `git checkout main && git merge --ff-only develop && git checkout
  develop` only when the owner asks, with `check.py --full` + `e2e.py` green and no task group half done (rule 12,
  `docs/workflow.md` §6). `main` = `c650089` (deployed, pushed); `develop` = `6146746`+, not pushed.
- This PC: MCP `dev-hub` → production, `dev-hub-local` → http://localhost:5173/mcp; all hooks off here
  (`.claude/settings.local.json`, owner 2026-12-18); the committed guard still applies elsewhere.
- Agent access to the VPS: SSH approved by the owner 2026-12-18; prod data is test data, may be cleared (owner
  2026-12-19); secrets and passwords stay the owner's to type (R2 keys, admin password, sudo).
- Dev: `scripts/dev/start.cmd` → http://localhost:5173. Port 8080 is taken on this PC: local stack and e2e use 8090.

## Next
1. Plan 005 T9 (G5): module `server/app/modules/records/` (`RecordPolicy`, `RECORD_RULES`, `RecordIntake`,
   `RecordReader`), builds and runs use it, run limit 100, `GET …/builds/{v}/files/{name}/lines`, `not_readable`,
   MCP `list_builds`/`list_runs`/`read_run_log`/`push_run` (tech design D5.3, `tasks.md` row T9); `runs/service.py`
   (272 lines) split. Then the skill names the run limit (I21). Close G5 with `/checkpoint`.
2. G6: T11 web `Tree` + `lib/tree-model.ts`, T12 structure panel (setting switch, `is_open` controls removed:
   `web/src/features/projects/structure-panel.tsx`, `files/file-inspector.tsx`, `files-page.tsx` still use it).
3. G7: T13 e2e S17/S18, T14 scenario evals (`push_files`, `get_project` texts changed), T15 docs + `claude-cloud/`
   rename, T18 (new) version + commit in meta, web, `devhub status`, deploy check, plugin 0.3.1, T16 verify. T17 owner.
4. Owner: plan 004 AC-5, AC-6, AC-8; then plans 004, 001 and 002 `Done`. Deploy: `main` takes `develop` by `--ff-only` (agent, when asked), `git push origin develop main`
   (owner), CI green, `update.sh` on the VPS, then `python scripts/smoke_prod.py https://dev-hub.cloud`.

## Waiting for the owner
- Push `develop`; delete the 12 old local branches (all merged into `develop`; `git branch -d`)? Review I1–I22.
- Continuous deploy: option B of ADR 0012 (GHCR + Actions over SSH with approval) after plan 005; backlog or ADR?
- Local `.env`: the Postgres password holds `@`, which `DEVHUB_DATABASE_URL` in `compose.yaml` does not encode, so
  the local Docker stack's server cannot reach its database (found 2026-12-19 in T6). Change the password or encode it.
- OAuth metadata: add `none` (plan 003 I39)? "account" in join/connect pages vs `docs/glossary.md`: allow or rename?
- Review of the agent decisions I1–I22 and I34–I40 (plan 003 `tasks.md` §3), plan 004 I1–I8.
- Trim `~/.claude/CLAUDE.md` (`docs/harness.md` §6); no-prompt policy for other projects; change the web password
  if the one posted in the chat was used.
- Akamai trial: teardown before about 2027-02-25 (runbook "Teardown"; auto memory reminds from 2027-02-15).

## Recent decisions
- Owner 2026-12-19: ADR 0016 (supersedes 0009): all work on `develop`, no other branch; `main` by `--ff-only`.
- Agent 2026-12-19 (plan 005 `tasks.md` §3): I1–I22 (G4 review: setting under the lock, path order, chunks).
- Owner 2026-12-19: plan 005 approved; §9 accepted; folder and file never share a name (D10.14); explicit creation
  makes parents (D10.15); then "deploy luôn" (G1–G4, T10 live early) and option B, version + commit (T18,
  D10.21). ADR 0013 (push creates folders), 0014 (cause and fix),
  0015 (builds and runs hold files only); mockup 005 round 2 approved.
- Owner 2026-12-18: clone + build on the VPS, no Akamai Backups, agent may operate the VPS over SSH; ADR 0012 one
  VPS, manual deploy, CI only checks; ADR 0011 users, devices and OAuth.
