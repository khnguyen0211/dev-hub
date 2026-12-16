# Plan 001: MVP — shared project files, builds and runs — Tasks

## 0. Conventions and stop points

- Branch `plan/001-mvp-context-exchange`. Commit per task group (G1…G8) with `/checkpoint`.
- Check command: `python scripts/check.py` after every task; `--full` before a group closes.
- Server commands run in `server/` with `uv run …`; web commands in `web/` with `npm run …`.
- Stop points (ask the owner): a new runtime dependency not listed in D10.2; any change to a contract
  after the snapshot is first committed; anything that touches the VPS. The owner waived the plan gate and
  per-step approvals for this plan (requirements §1); the agent decides the rest and lists it in §3.

## 1. Tasks

| # | Task | Files | Design | Check | Status | Evidence |
|---|---|---|---|---|---|---|
| **G1** | **Server foundation** | | | | | |
| T1 | Project scaffold, settings, logging, db, ports, errors, actor, paging, text, content wrapper | `server/pyproject.toml`, `server/app/{config,main}.py`, `server/app/shared/*`, `server/app/infra/*` | D2.1, D4.3, D8 | `uv run ruff check`, `uv run mypy app`, unit tests for text and wrapper | [ ] | |
| T2 | Models and migration 0001 for all tables | `server/app/modules/*/models.py`, `server/migrations/**`, `server/alembic.ini` | D3 | `alembic upgrade head` then `downgrade base` on the test db | [ ] | |
| T3 | Test harness: compose.test, conftest (create schema once, truncate between tests), app client, fake clock | `deploy/compose.test.yaml`, `server/tests/conftest.py`, `server/tests/integration/conftest.py` | D9 | an empty integration test passes | [ ] | |
| **G2** | **Identity and projects** | | | | | |
| T4 | Identity: password hashing, tokens, sessions, machines, login limiter, CLI create-owner and create-machine | `server/app/modules/identity/*`, `server/app/cli.py` | D2.1, D5.1, D6 | unit: token and password; integration: login ok, bad password, rate limit 429, revoked token 401, CSRF header required | [ ] | |
| T5 | Projects, members, folders, policy; REST routes auth, me, machines, projects, members, folders | `server/app/modules/projects/*`, `server/app/api/{deps,errors}.py`, `server/app/api/routes/{auth,machines,projects}.py` | D2.2, D4.1 | unit: policy table, path rules; integration: owner creates project; member cannot create folder (403); member creates sub-folder under open folder; non-member gets 404 | [ ] | |
| **G3** | **Files, builds, runs, activity, overview** | | | | | |
| T6 | Blob storage, push (plan, dry run, idempotent), revisions, tree, versions, lines, raw, search, delete | `server/app/infra/blob_storage.py`, `server/app/modules/files/*`, `server/app/api/routes/files.py` | D3, D5.2, D5.4 | unit: plan_push cases; integration: S4 push → r2; unchanged → no revision; outside structure + bad type refused together; stale 409; retry same key same result; tree at r1 after r2; delete is a tombstone; search hit | [ ] | |
| T7 | Builds and runs (streamed upload, sha, error lines, pulls, slices with grep), activity, overview | `server/app/modules/{builds,runs,activity,overview}/*`, `server/app/api/routes/{builds,runs,activity,overview}.py` | D5.3, D5.5, FR-11, FR-12 | integration: publish records revision; duplicate version 409; run with errors counted; grep slice; not_pulled filter; overview shape; activity has refusals | [ ] | |
| **G4** | **MCP and contracts** | | | | | |
| T8 | MCP server with token verifier and the 10 tools, mounted at `/mcp` | `server/app/mcp/*`, `server/app/main.py` | D4.2, D10.7 | integration (MCP client over ASGI): list_projects, read_file at build returns old version wrapped, push_files dry run then real, read_run_log grep, unauthenticated refused | [ ] | |
| T9 | Contract snapshots and check steps | `server/app/contracts.py`, `contracts/*.json`, `scripts/check.py`, `scripts/checks/code_checks.py` | D4 | `python scripts/check.py` fails on a changed tool description, passes after regenerating | [ ] | |
| **G5** | **Plugin** | | | | | |
| T10 | CLI `devhub` (bind, status, init, push, pull, mkdir, publish-build, pull-build, push-run, pull-run), plugin manifest, `.mcp.json`, skill, marketplace | `clients/claude-code-plugin/**`, `.claude-plugin/marketplace.json` | D5.6, ADR 0006 | unit tests (secret filter, listing, manifest, sha check); `claude plugin validate` | [ ] | |
| **G6** | **Web and component dictionary** | | | | | |
| T11 | Web scaffold, tokens and component CSS from the mockup, fonts, theme, i18n, API client generation, query hooks | `web/**` (config, `src/styles`, `src/lib`, `src/api`) | D2.3, D10.3, D10.8, D10.9 | `npm run typecheck`, `npm run lint` | [ ] | |
| T12 | UI components + stories (Button, IconButton, Input, Chip, MachineTag, Seg, Panel, DataTable, KeyValue, Tree, LineageChip, Note, HelpPopover, Tooltip, Dialog, EmptyState, ErrorState, Skeleton, CodeView, Kbd, Icon) and layout (AppShell, Rail, TopBar, StatusBar, ProjectPicker); `docs/design-system.md` | `web/src/components/**`, `web/.storybook/*`, `docs/design-system.md` | FR-16 | `npm run build-storybook`; vitest for Tree, Seg, format | [ ] | |
| T13 | Pages: Login, Overview, Files, Builds, Runs, Activity, Projects (members, structure, machines, new project), Roadmap | `web/src/features/**`, `web/src/routes.tsx` | FR-15 | typecheck, lint, Playwright e2e (T15) | [ ] | |
| **G7** | **Deploy and e2e** | | | | | |
| T14 | Dockerfiles, compose, Caddyfile, prod override, `.env.example`, deploy runbook | `server/Dockerfile`, `web/Dockerfile`, `compose.yaml`, `deploy/*` | D8 | `docker compose up -d --build --wait`; `/api/ready` 200 | [ ] | |
| T15 | E2E: `scripts/e2e.py` (S1–S10 with two CLI identities and MCP over HTTP), Playwright S11 with screenshots | `scripts/e2e.py`, `web/e2e/*`, `web/playwright.config.ts` | AC-2, AC-3 | both green; screenshots looked at | [ ] | |
| **G8** | **Docs, review, checkpoint** | | | | | |
| T16 | Docs: architecture (components, data model), conventions (tool versions, commands), code-folder `CLAUDE.md` files, `CLAUDE.md` commands, roadmap | `docs/*.md`, `server/CLAUDE.md`, `web/CLAUDE.md`, `clients/CLAUDE.md`, `deploy/CLAUDE.md`, `CLAUDE.md` | all | `python scripts/check.py` | [ ] | |
| T17 | Reviewer subagent on the diff (auth, uploads, migrations, contracts); fix findings | — | D6 | findings fixed or listed | [ ] | |

## 2. Verification

| AC | Run |
|---|---|
| AC-1 | `python scripts/check.py --full` |
| AC-2 | `python scripts/e2e.py` |
| AC-3 | `cd web && npm run e2e` (needs the stack from AC-2 running) |
| AC-4, AC-5 | Integration tests named in T5, T6, T8 |
| AC-6 | `cd web && npm run build-storybook` |
| AC-7 | Owner: install the plugin (`/plugin marketplace add <repo>`, `/plugin install dev-hub@dev-hub`), set `DEVHUB_URL`, `DEVHUB_TOKEN`, ask the agent to list projects |

## 3. Decided during implementation

| What | Why | Decided by |
|---|---|---|

## 4. For a later plan

- Retention job (builds 10 newest + pinned, runs 90 days), blob garbage collection.
- OAuth connector (ADR 0006).
- Resumable uploads; folder and file rename; realtime web updates.
- Scenario evals with a real Claude Code session per scenario.
