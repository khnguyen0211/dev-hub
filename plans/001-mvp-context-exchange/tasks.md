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
| T1 | Project scaffold, settings, logging, db, ports, errors, actor, paging, text, content wrapper | `server/pyproject.toml`, `server/app/{config,main}.py`, `server/app/shared/*`, `server/app/infra/*` | D2.1, D4.3, D8 | `uv run ruff check`, `uv run mypy app`, unit tests for text and wrapper | [x] | ruff, mypy (68 files) clean; 16 unit tests pass (`check.py`, 2026-12-17) |
| T2 | Models and migration 0001 for all tables | `server/app/modules/*/models.py`, `server/migrations/**`, `server/alembic.ini` | D3 | `alembic upgrade head` then `downgrade base` on the test db | [x] | migrations 0001 + 0002; conftest runs downgrade base then upgrade head; reviewer ran `alembic check`: no drift |
| T3 | Test harness: compose.test, conftest (create schema once, truncate between tests), app client, fake clock | `deploy/compose.test.yaml`, `server/tests/conftest.py`, `server/tests/integration/conftest.py` | D9 | an empty integration test passes | [x] | `deploy/compose.test.yaml` (postgres 18.7 on 55432, tmpfs); integration suite runs against it |
| **G2** | **Identity and projects** | | | | | |
| T4 | Identity: password hashing, tokens, sessions, machines, login limiter, CLI create-owner and create-machine | `server/app/modules/identity/*`, `server/app/cli.py` | D2.1, D5.1, D6 | unit: token and password; integration: login ok, bad password, rate limit 429, revoked token 401, CSRF header required | [x] | `test_identity_and_access.py`, `test_security.py` pass (login, bad password, 429, revoked 401, CSRF) |
| T5 | Projects, members, folders, policy; REST routes auth, me, machines, projects, members, folders | `server/app/modules/projects/*`, `server/app/api/{deps,errors}.py`, `server/app/api/routes/{auth,machines,projects}.py` | D2.2, D4.1 | unit: policy table, path rules; integration: owner creates project; member cannot create folder (403); member creates sub-folder under open folder; non-member gets 404 | [x] | `test_identity_and_access.py` pass (owner creates project, member folder 403, open sub-folder, non-member 404) |
| **G3** | **Files, builds, runs, activity, overview** | | | | | |
| T6 | Blob storage, push (plan, dry run, idempotent), revisions, tree, versions, lines, raw, search, delete | `server/app/infra/blob_storage.py`, `server/app/modules/files/*`, `server/app/api/routes/files.py` | D3, D5.2, D5.4 | unit: plan_push cases; integration: S4 push → r2; unchanged → no revision; outside structure + bad type refused together; stale 409; retry same key same result; tree at r1 after r2; delete is a tombstone; search hit | [x] | `test_files.py` pass (r2, no-op push, refusal lists all, stale 409, retry, tree at r1, tombstone, search); parallel retries `test_retries_limits_and_errors.py` |
| T7 | Builds and runs (streamed upload, sha, error lines, pulls, slices with grep), activity, overview | `server/app/modules/{builds,runs,activity,overview}/*`, `server/app/api/routes/{builds,runs,activity,overview}.py` | D5.3, D5.5, FR-11, FR-12 | integration: publish records revision; duplicate version 409; run with errors counted; grep slice; not_pulled filter; overview shape; activity has refusals | [x] | `test_builds_runs.py` pass; parallel run and build retries return the first result |
| **G4** | **MCP and contracts** | | | | | |
| T8 | MCP server with token verifier and the 10 tools, mounted at `/mcp` | `server/app/mcp/*`, `server/app/main.py` | D4.2, D10.7 | integration (MCP client over ASGI): list_projects, read_file at build returns old version wrapped, push_files dry run then real, read_run_log grep, unauthenticated refused | [x] | `test_mcp.py` pass (list_projects, read_file at build wrapped, push_files dry run then real, grep, unauthenticated, search and run details wrapped) |
| T9 | Contract snapshots and check steps | `server/app/contracts.py`, `contracts/*.json`, `scripts/check.py`, `scripts/checks/code_checks.py` | D4 | `python scripts/check.py` fails on a changed tool description, passes after regenerating | [x] | `python scripts/check.py` fails on drift (seen after the review fixes), passes after `app.contracts write` |
| **G5** | **Plugin** | | | | | |
| T10 | CLI `devhub` (bind, status, init, push, pull, mkdir, publish-build, pull-build, push-run, pull-run), plugin manifest, `.mcp.json`, skill, marketplace | `clients/claude-code-plugin/**`, `.claude-plugin/marketplace.json` | D5.6, ADR 0006 | unit tests (secret filter, listing, manifest, sha check); `claude plugin validate` | [x] | 15 plugin unit tests pass; `claude plugin validate` passes for the plugin and the marketplace |
| **G6** | **Web and component dictionary** | | | | | |
| T11 | Web scaffold, tokens and component CSS from the mockup, fonts, theme, i18n, API client generation, query hooks | `web/**` (config, `src/styles`, `src/lib`, `src/api`) | D2.3, D10.3, D10.8, D10.9 | `npm run typecheck`, `npm run lint` | [x] | typecheck and lint clean; `check.py` step "web client matches the OpenAPI snapshot" PASS (shown failing on a changed file) |
| T12 | UI components + stories (Button, IconButton, Input, Chip, MachineTag, Seg, Panel, DataTable, KeyValue, Tree, LineageChip, Note, HelpPopover, Tooltip, Dialog, EmptyState, ErrorState, Skeleton, CodeView, Kbd, Icon) and layout (AppShell, Rail, TopBar, StatusBar, ProjectPicker); `docs/design-system.md` | `web/src/components/**`, `web/.storybook/*`, `docs/design-system.md` | FR-16 | `npm run build-storybook`; vitest for Tree, Seg, format | [x] | Storybook build OK (21 component stories, theme/lang toolbar); vitest 10 passed (Tree, Seg, CodeView, format, Markdown) |
| T13 | Pages: Login, Overview, Files, Builds, Runs, Activity, Projects (members, structure, machines, new project), Roadmap | `web/src/features/**`, `web/src/routes.tsx` | FR-15 | typecheck, lint, Playwright e2e (T15) | [x] | All pages built; checked in a real browser (1440, light EN and dark VI) against round-4 screenshots on e2e data: `test-output/web-check/*.png`. Playwright S11 PASS (T15) |
| **G7** | **Deploy and e2e** | | | | | |
| T14 | Dockerfiles, compose, Caddyfile, prod override, `.env.example`, deploy runbook | `server/Dockerfile`, `web/Dockerfile`, `compose.yaml`, `deploy/*` | D8 | `docker compose up -d --build --wait`; `/api/ready` 200 | [x] | Stack healthy (db, server, proxy); through Caddy: /api/health, /api/ready, /api/v1/meta 200, unknown /api 404 JSON, SPA routes 200, CSP and X-Frame-Options set; proxy runs as uid 1000; 15 logins with spoofed X-Forwarded-For → 401×5 then 429 |
| T15 | E2E: `scripts/e2e.py` (S1–S10 with two CLI identities and MCP over HTTP), Playwright S11 with screenshots | `scripts/e2e.py`, `web/e2e/*`, `web/playwright.config.ts` | AC-2, AC-3 | both green; screenshots looked at | [x] | `DEVHUB_HTTP_PORT=8089 python scripts/e2e.py --down` against the Docker stack: S1–S10, S12 PASS, then S11 Playwright (light and dark projects, 7 pages each, no page errors or failed API calls) PASS; screenshots `test-output/s11/*.png` looked at (fixed the Outline border found there) |
| **G8** | **Docs, review, checkpoint** | | | | | |
| T16 | Docs: architecture (components, data model), conventions (tool versions, commands), code-folder `CLAUDE.md` files, `CLAUDE.md` commands, roadmap | `docs/*.md`, `server/CLAUDE.md`, `web/CLAUDE.md`, `clients/CLAUDE.md`, `deploy/CLAUDE.md`, `CLAUDE.md` | all | `python scripts/check.py` | [x] | architecture (components, data model), conventions (tools, commands), `server/`, `web/`, `clients/`, `deploy/` CLAUDE.md, root commands, roadmap backlog; check.py GREEN |
| T17 | Reviewer subagent on the diff (auth, uploads, migrations, contracts); fix findings | — | D6 | findings fixed or listed | [x] | Server review (G1–G4) fixed earlier; review of plugin/web/deploy: 13 findings. Fixed with a failing test first: guard heredoc bypass (3bf6129), `devhub pull`/`pull-build`/`pull-run` path containment + run SHA-256 (`safe_paths.py`), plain-http token refused off the local network. Fixed: proxy health check on internal `:8081` (checked healthy with site address `localhost` and `:80`), HSTS, revoke confirm + token dropped from cache, Playwright trace off, CLI `OSError` and socket release, generated files listed by path. Listed, not fixed: CodeView copies the server error-line rule and `isOwnerUser` on `/me` (both need contract fields, owner). check.py GREEN, e2e.py S1–S12 GREEN |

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
| CLI allows plain `http://` only to localhost, private and link-local addresses | Token in clear text over the internet (security.md: TLS everywhere); local stacks stay easy | agent |
| Proxy health check on an unpublished `:8081` site | With a domain, `:80` only redirects, so the old check never reached the app | agent |
| Two migrations (0001 identity and projects, 0002 files, builds, runs, activity) instead of one `0001_initial` | Written per task group; same end schema (`alembic check` clean) | agent |
| Upload limits enforced while the multipart body streams (per file part and `DEVHUB_MAX_REQUEST_BYTES`, default 4 GiB) and the caller authorized before the body is read | Review finding: Starlette spooled file parts without a limit | agent |
| Idempotency key re-checked after the project lock (push, delete, run) and on unique-key races (build) | Review finding: parallel retries got 409 or 500 | agent |
| Run files stored and scanned before the project lock is taken | D5.3 says lock-free; a 500 MB log blocked other writes | agent |
| MCP `search`, `list_runs`, `list_builds` return machine-written text (hit lines, summary and environment, notes) only inside `wrap_content` blocks (`app/mcp/presenters.py`); REST keeps the plain models | Review finding: stored text reached agents unmarked | agent |
| `RunFileOut.sha256` added (additive) | The CLI verifies run downloads like build downloads | agent |
| Login: scrypt off the event loop, dummy hash for an unknown email; limiter keys on the last X-Forwarded-For hop and forgets empty entries | Review findings (blocking, timing, spoofing, memory) | agent |
| Unknown `/api/*` paths and Starlette HTTP errors answer the D4.3 JSON shape; unexpected MCP tool errors become `internal` tool errors | Review finding: plain-text 404 and `{"detail"}` bodies | agent |
| CLI sync state in `.dev-hub/state.json` (machine-local) next to the binding `.dev-hub.json` (shareable) | Base versions for pushes and "changed here" detection on pull without mixing state into the binding | agent |
| `scripts/checks/code_checks.py` registers plugin and web steps only when their folder exists | A missing part was reported as PASS | agent |
| npm `overrides` lets openapi-typescript 7.x run on TypeScript 6 (no release lists TS 6 as a peer); generated output checked against the snapshot by `check.py` | Keep the D10.2 TypeScript pin; exit: drop the override when openapi-typescript supports TS 6 | agent |
| esbuild's install script allowed through `allowScripts` (only that package) | Vite needs the native binary; npm blocks install scripts by default | agent |
| In-house Markdown renderer (`web/src/lib/markdown.tsx`): headings, lists, code, tables, emphasis; never HTML, links shown as text | No new runtime dependency (react-markdown not in D10.2) and stored text cannot become HTML or a live link | agent |
| `tsc --noEmit` instead of `tsc -b` in `build` and `typecheck` | One tsconfig, no project references; Vite does the emit | agent |
| `@fontsource/*` 5.3.x, `@vitejs/plugin-react` 6.3.1, `@testing-library/react` 16.3.3 | Versions current at install, compatible with the D10.2 pins | agent |
| Machine colours in the web come from the members endpoint (`components/project-machine-tag.tsx`); unknown machines stay neutral | The UI never guesses a role | agent |
| Web shows the real agent calls (`read_run_log`, CLI `devhub pull-build` / `pull-run`) where the mockup showed `pull_build()` / `pull_run()` | Those MCP tools do not exist in the contract | agent |
| Mockup parts without server data are not built: bound folders, storage sizes and retention (Projects), build "pulled by", lineage range switch, "N not pulled" counter | Each needs a contract addition (owner decides) | agent |
| Server image built with uv 0.11.7 (`ghcr.io/astral-sh/uv`, build stage only, same as local); not in the runtime image | Installs exactly `uv.lock` | agent |
| `@types/node` 24.19.5 (dev only) so `vite.config.ts` typechecks in a clean install | The Docker build failed; local passed through a parent folder's `@types` | agent |
| Local host port configurable: `DEVHUB_HTTP_PORT` (default 8080); `DEVHUB_PUBLIC_URL` follows it; `scripts/e2e.py` uses it | 8080 was taken on the owner's machine | agent |
| Upload parts spool to `/data/tmp` (blob volume) via `TMPDIR`; server and proxy run with read-only root file systems; proxy as uid 1000; db keeps the image default | A 2 GB build must not fill the container layer; postgres needs writable runtime dirs | agent |
| Guard no longer asks before local data commands (`DROP DATABASE`, `docker compose down -v` on non-production) | Owner: "tôi ko có thời gian approve từng lệnh" | owner |
| Pre-deploy review (2026-12-17): Vite never inlines fonts (`build.assetsInlineLimit`), CSP stays `font-src 'self'`; S11 fails on any console error | 4 font subsets were inlined as `data:` and blocked by the CSP on every page; S11 only listened to `pageerror` | agent |
| Readiness text in Vietnamese composed in the web from the check's `key` and `state` (`features/overview/readiness-text.ts`); unknown keys keep the server's English | No contract change; the server text stays the English source. Exit if the owner prefers: an additive params field | agent |
| HSTS sent only on https answers (`@tls protocol https` in the Caddyfile) | Header was also sent over plain http locally; checked present on https (site `localhost`) and absent on http | agent |
| Repository layer in every module with tables (ADR 0007, owner); racing inserts go through `infra.db.write_or_conflict`, a delete blocked by a foreign key through `commit_or_conflict`; only the expected SQLSTATE is a conflict, others are logged and raised | Tech design D2.1 named it; the code had drifted in 5 modules. Reviewer: a broad catch would turn bugs into "push again" 409s. A unique race on push or run whose stored twin is gone answers 409 instead of 500 | owner |
| `PlannedFile.version` typed `int` (was `int \| None`, never None) | Found by mypy once the repository took typed rows | agent |
| Harness: architecture check, plan conformance check, check tests, reviewer step 0 (conformance) and 5 (runtime), plan skill enforcement and runtime self-review | Pre-deploy review: rules that lived only in words drifted; see `docs/harness.md` lesson and ADR 0007 | agent |
| `scripts/dev`, `scripts/stg`, `scripts/prod` (start/stop/reset/backup per environment); backups named with date and time and never overwritten | One command per environment for the owner; a second backup the same day overwrote the first | agent |
| Sign-in page redesigned from mockup round 5 (approved: "mockup khá đẹp và đúng expect rồi đó … tôi approve mockup"): relay stage + form, server messages (Vietnamese for the codes `unauthenticated` and `rate_limited`), password reveal, Caps Lock hint, `/api/ready` chip; `BrandMark` and `PreferenceControls` shared with the rail | Owner: the old page looked "basic và thô sơ"; one style for every page | owner |
| Differences from mockup round 5: a rate limit is a `status` note (alert icon) and does not mark the password invalid (the password was not the problem); the brand is not a link (signed out, there is nowhere to go); the reveal button keeps one label and toggles `aria-pressed` | Reviewer, 2026-12-17; WAI-ARIA toggle pattern | agent |
| `scripts/shared/review-common.ps1`: `Invoke-Native` / `Get-NativeOutput` judge docker, uv, npm and python by exit code; stop and reset run under `Invoke-Guarded` (popup on failure) | Windows PowerShell 5.1 under `Stop` turned docker's stderr progress into "Start failed" when a caller redirected the streams | agent |
| Defaults English and the system theme ("default của các ngôn ngữ là EN, và default theme là SYSTEM"); the stored theme is painted before the first render (`applyStoredTheme` in `main.tsx`) and `<html lang>` follows the language | A dark system saw a light flash from `data-theme="light"` in `index.html` | owner |

## 4. For a later plan

- Retention job (builds 10 newest + pinned, runs 90 days), blob garbage collection.
- OAuth connector (ADR 0006).
- Resumable uploads; folder and file rename; realtime web updates.
- Scenario evals with a real Claude Code session per scenario.
