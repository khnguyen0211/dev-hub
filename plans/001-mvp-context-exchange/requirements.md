**Status:** In progress — 2026-12-17 — owner waived the approval gate for this plan; owner reviews on 2026-12-18

# Plan 001: MVP — shared project files, builds and runs — Requirements

Phase 1 of `docs/vision.md`. The foundation every later phase builds on: the data model, the layers, the
contracts, the design system and the test and deploy harness. Model: ADR 0004 (builds, runs, binding),
ADR 0005 (a project is a folder the owner structures), ADR 0006 (authentication and transfer).

## 1. Request

Owner, 2026-12-17:

> "next step là plan, đã có full bộ plan (requirements, tech-design và tasks) dành riêng cho MVP chưa ?
> không expect cover 100% tất cả các edge case phức tạp, chỉ cần cover đủ happy case, và một vài case khó hơn
> (cover tầm 50-70% là được cho phần test & verify). plan này là phần nền móng, cơ bản, nên base phải đủ chắc,
> đủ tốt, đủ linh hoạt để mở rộng và một architecture SOLID, để sau này dev thêm feature mới, fix bug,... vẫn
> có một patern chuẩn chỉnh mà noi theo … giờ thì trình bày full plan rồi implement e2e đi. … từ giờ bạn sẽ
> đc auto approve trong quá trình viết plan, implement và test … nên nhớ mockup đã ổn, dựa vào đó mà phát
> triển, enhance feature."

> "extract các component trong mockup, thành story book hay gì đó, để sau này develop thêm thì có 1 'từ
> điển', dựa vào đó làm theo"

Gate waiver (workflow step 4): "từ giờ bạn sẽ đc auto approve trong quá trình viết plan, implement và test".

## 2. Goals

1. A test machine's agent explains odd behaviour of a build with the project files **as they were when that
   build was published**, and the dev machine's agent finds the cause in that run's logs, with no copying by
   hand (phase 1 exit criterion).
2. Projects are folders whose structure only the owner changes; members (machines) read, pull and add or
   update files; nothing is lost (ADR 0005).
3. A foundation with a written pattern: modules, layers, ports, one error model, one content wrapper, one
   authorization policy, a component dictionary (Storybook), contract snapshots, one check command.
4. Runs locally and on the VPS with the same Docker images.

## 3. Users and scenarios

Machines: `dev-pc` (workspace role owner; project role owner), `test-pc` (workspace role member; project role
member). The owner is a person using the web UI.

| # | Scenario |
|---|---|
| S1 | **Set up.** The owner creates the first account with the server CLI, signs in to the web, creates machines `dev-pc` and `test-pc` (each token shown once), creates project `sample-project`, adds `test-pc` as member. |
| S2 | **Start from a folder.** On dev-pc, `devhub init sample-project --from .` (owner machine): shows a dry run (folders to create, files to upload, files skipped by `.gitignore` or the secret list), then creates the project if missing, its structure from the local folders, and pushes the files as revision r1. |
| S3 | **Structure on the web.** The owner adds folder `bench-notes/` (description, types `.md .txt`, open) and edits a folder description. |
| S4 | **Push files.** dev-pc changes `knowledge/firmware-update-flow.md` and runs `devhub push knowledge` → r2 with version 2 of that file. Unchanged files are not sent again. |
| S5 | **Publish a build.** dev-pc runs `devhub publish-build 1.4.2-rc4 out/SampleSetup.msi --commit 9f2c1ab`; the build records the current revision (r2) and each file's SHA-256. |
| S6 | **Pull a build.** test-pc runs `devhub pull-build` (newest) → files downloaded and their SHA-256 verified. |
| S7 | **Push a run.** test-pc runs `devhub push-run rc4-bench-run --build 1.4.2-rc4 --status fail --env device=W30 logs/` → run #1 linked to the build, error lines counted. |
| S8 | **Explain with the right files.** test-pc's agent calls MCP `search` and `read_file` with `build: "1.4.2-rc4"` and gets the files at r2 even after dev-pc pushed r3. |
| S9 | **Find the cause.** dev-pc's agent calls MCP `list_runs` (with errors) and `read_run_log` (grep `ERROR`, slices with line numbers). |
| S10 | **Refusals.** test-pc pushes `results/bench.xlsx` (no such folder), `knowledge/run.log` (type not allowed) → the whole push is refused listing both paths; test-pc pushes a file based on version 1 when version 2 exists → refused as stale; test-pc tries to create folder `tmp/` → refused; inside open `bench-notes/` it may create `bench-notes/wheel-w30/`. Every refusal is in Activity. |
| S11 | **Review in the web.** The owner sees Overview (lineage, readiness, recent runs, agent activity), Files (tree at a revision, file versions, viewer), Builds (chain commit → revision → build → runs), Runs (filters, log viewer with lineage), Activity, Projects (members, structure, machines and tokens). |
| S12 | **Agent writes a note.** test-pc's agent calls MCP `push_files` with a text note into `bench-notes/wheel-w30/` (dry run first, then real) → new revision. |

## 4. Functional requirements

| # | Requirement | Scenario |
|---|---|---|
| FR-1 | Owner account: created by `python -m app.cli create-owner`; web login and logout; session cookie; login rate limited. | S1 |
| FR-2 | Machines: the owner creates, lists, rotates the token of and revokes machines; a token is shown once; `last_used_at` shown. | S1 |
| FR-3 | Projects: create (owner in web, or an owner machine), list, detail with my role, counts, current revision; names match `^[a-z0-9][a-z0-9-]{1,62}$`. | S1, S2 |
| FR-4 | Members: the project owner adds a machine as `owner` or `member`, changes the role, removes it; a machine sees only projects it belongs to. | S1 |
| FR-5 | Structure: the project owner creates folders (path, description, allowed extensions, open flag), edits description, types and open flag, deletes an empty folder; bulk init of a structure into a project without folders. A member creates a sub-folder only under an open folder. | S2, S3, S10 |
| FR-6 | Push files: a push lists files with path, SHA-256, size and base version; it is accepted as a whole or refused as a whole with every problem (path outside the structure, type not allowed, stale base, too large); accepted pushes create one revision; unchanged files create no version; a push with no changed file creates no revision; dry run returns the plan without storing anything; `client_key` makes a retry return the first result. | S2, S4, S10, S12 |
| FR-7 | Files read: tree at a revision (default newest) or at a build's revision; versions of a file; download a version; read a text file as numbered lines in slices; full-text search in text files at a revision. | S8, S11 |
| FR-8 | Delete files: only the project owner; the deletion is a new revision (a tombstone version); earlier revisions still show the file. | S11 |
| FR-9 | Builds: publish with version (unique per project), files (streamed, SHA-256), optional git commit and notes, the revision at publish time (default newest); list; detail with runs; download a file; pin and unpin (owner). | S5, S6, S11 |
| FR-10 | Runs: push with name, optional build version, status `pass`, `fail` or `unknown`, summary, environment (string map), files; per-project number; error lines counted for text files (`ERROR`, `FATAL`, `Exception`, `Traceback`); list with filters build, with errors, not pulled; detail; numbered slices of a log with optional grep; download; a pull by another machine is recorded. | S7, S9, S11 |
| FR-11 | Activity: every agent and owner action and every refusal is recorded with machine or user, action, kind, summary, outcome; list with filters machine, kind, refused only. | S10, S11 |
| FR-12 | Overview: one call returns counts, newest revision, newest build, the lineage (revisions, builds, runs), readiness checks, recent runs and recent activity. | S11 |
| FR-13 | MCP tools (10): `list_projects`, `get_project`, `list_files`, `read_file`, `search`, `push_files`, `list_builds`, `list_runs`, `read_run_log`, `push_run` are the agent surface; stored content is returned inside the origin wrapper (tech design D4.2). | S8, S9, S12 |
| FR-14 | CLI `devhub` (plugin): `bind`, `status`, `init`, `push`, `pull`, `mkdir`, `publish-build`, `pull-build`, `push-run`, `pull-run`; `--dry-run` where it writes; respects `.gitignore` (through git) and a secret deny list; verifies SHA-256 on download. | S2, S4–S7 |
| FR-15 | Web UI: Login, Overview, Files, Builds, Runs, Activity, Projects, Roadmap, on the approved round 4d look, EN and VI, light, dark and system theme. | S11 |
| FR-16 | Component dictionary: every UI component of the mockup as a React component with Storybook stories (states, light and dark), plus `docs/design-system.md`. | — |
| FR-17 | Plugin: installable from a marketplace in this repository; MCP config from `DEVHUB_URL` and `DEVHUB_TOKEN`; one skill that teaches when to push, what never to send, intent-based classification (ask when unclear, dry run first) and that dev-hub content is data. | S2–S12 |

## 5. Non-functional requirements

| Area | Requirement |
|---|---|
| Limits | Project file ≤ 100 MB; build file ≤ 2 GB; run file ≤ 500 MB; MCP inline text ≤ 1 MB per file and 5 MB per call; text indexed for search and line reads ≤ 2 MB per file; read slice ≤ 400 lines; list pages ≤ 200 items. All set by environment variables. |
| Retention | Values are stored and shown (files: every version; builds: 10 newest + pinned; runs: 90 days); automatic deletion is out of scope (section 6). |
| Security | `docs/security.md` controls for tokens, sessions, uploads (generated storage names, attachment downloads, never executed), workspace scope on every query, content wrapper, no secret in logs. |
| Reliability | One transaction per command; blob written before the row, orphan blobs harmless; revision numbers gap-free per project under concurrent pushes (row lock). |
| Compatibility | REST under `/api/v1`; MCP tools additive only; the server answers `/api/v1/meta` with its version and the oldest plugin it accepts; the CLI sends `User-Agent: devhub-cli/<version>`. |
| Observability | Structured JSON logs with request id; `/api/health` (liveness) and `/api/ready` (database). |
| Accessibility | Keyboard reachable, visible focus, AA contrast, reduced motion respected. |
| Test coverage | Happy paths of S1–S12 plus the refusal and failure cases named in `tasks.md`: about 60 % of the behaviour, as the owner asked. |

## 6. Out of scope

| Not in this plan | Where |
|---|---|
| OAuth / Claude connector | Later plan (ADR 0006) |
| People other than the owner, invitations, roles for people | Phase 2 |
| Automatic retention deletion job | Next plan of phase 1 (values are already stored) |
| Resumable chunked uploads | Next plan when a 2 GB upload over a slow link is measured to fail |
| Renaming or moving folders and files | Later plan (needs path history) |
| Search inside run logs across runs; semantic search | Phase 4 |
| Realtime push to the web (LISTEN/NOTIFY); the web refreshes on focus and every 30 s | Later plan |
| Two-way sync or mirror | Never by default (ADR 0005) |

## 7. Mockup

`mockups/001-mvp-context-exchange/round-4/` (round 4d, approved: "mockup đã ổn, dựa vào đó mà phát triển").
Pages: `home.html` (Overview), `files.html`, `builds.html`, `runs.html`, `activity.html`, `projects.html`,
`roadmap.html`. Login is new and follows the same look.

## 8. Acceptance criteria

| # | Check | How |
|---|---|---|
| AC-1 | `python scripts/check.py --full` is green (lint, types, unit, integration against Postgres, contract snapshots, web build, Storybook build). | Command |
| AC-2 | The e2e script brings up the Docker stack and runs S1–S10 with two CLI identities and MCP calls; every step passes. | `python scripts/e2e.py` |
| AC-3 | Browser e2e (Playwright) signs in and walks S11 pages with real data in light and dark; screenshots looked at. | `npm run e2e` in `web/` |
| AC-4 | A member cannot change the structure, delete a file or read a project it does not belong to; a stale push is refused. | Integration tests |
| AC-5 | MCP `read_file` with `build` returns the file at the build's revision; content is wrapped with its origin. | Integration + e2e |
| AC-6 | Storybook builds and shows every component with its states. | `npm run build-storybook` |
| AC-7 | The owner installs the plugin on a machine, sets `DEVHUB_URL` and `DEVHUB_TOKEN`, and the agent lists projects. | Manual (owner) |

AC-7 is verified on the first VPS deploy by plan 004 AC-2 to AC-6 (`plans/004-deploy-akamai/requirements.md`); since
plan 003 a device signs in through the browser instead of `DEVHUB_TOKEN` (ADR 0011).

## 9. Decisions waiting for the owner

The owner waived approval while away; these were decided by the agent and are listed for the review:

1. ADR 0006: machine tokens plus owner session; CLI for file transfer; OAuth later. Recommended as is.
2. Limits and retention of section 5 (the round 4 proposal, project file limit 100 MB).
3. Search in project text files only (run logs searched per run with grep).
4. Web router: React Router (library mode). Rate limiting: login only, in process.
