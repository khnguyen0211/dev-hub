# Conventions

Rules for code and tests. Tool versions are in `server/pyproject.toml` and `web/package.json`.

## All code

- English names, comments and messages. A comment says why, not what.
- Files under 300 lines; one responsibility per file. A file header comment says what the file is for.
- No dead code: what your change makes unused is removed in the same commit.
- No duplicated logic: the second use moves the code to the shared place.
- No secrets, real emails, real names or real customer data in code, tests, fixtures or screenshots.
- Fail loudly and safely: a corrupt input is an error, never treated as empty.
- Validate every input at the boundary (HTTP, MCP, files, environment).

## Python (server, scripts, hooks)

- Python 3.13, full type hints, `from __future__ import annotations` not needed.
- Module and file names `snake_case`; classes `PascalCase`; constants `UPPER_SNAKE`.
- Hooks and harness scripts use the standard library only, so they run before any environment exists.
- Server: async I/O end to end; no blocking call on the event loop (CPU work such as scrypt goes to a thread).
- Tools (versions in `server/pyproject.toml`): uv, ruff (lint and import order, line length 120), mypy
  (strict), ruff format, pytest with pytest-asyncio. Commands: `uv run ruff check app tests migrations`, `uv run ruff format --check …`, `uv run mypy app`,
  `uv run pytest tests/unit`, integration tests need `deploy/compose.test.yaml`.
- The plugin CLI (`clients/claude-code-plugin/devhub_cli/`) uses the standard library only.

## TypeScript (web)

- Strict mode, no `any` without a comment saying why.
- Files `kebab-case.ts(x)`; the shared components in `components/ui/` and `components/layout/` are one `PascalCase.tsx` file
  each, named as the component.
- Server state only through TanStack Query with the generated API client; no hand-written fetch to the API.
- Tools (versions in `web/package.json`): TypeScript 6 (`tsc --noEmit`), ESLint 10 with typescript-eslint and
  react-hooks, Vitest + Testing Library (jsdom), Storybook, Playwright. Commands: `web/CLAUDE.md`.
- Every visible string has English and Vietnamese (`t(en, vi)`); stored text is rendered as text only.

## Tests

- A test name says the behaviour: `test_upload_rejects_file_over_limit`.
- **The bar** for new behaviour, and the way of an issue from evidence to proof: `docs/workflow.md` section 4.
- Unit tests have no I/O; integration tests run against a real Postgres (in Docker), never a mock database.
- What the levels of `docs/workflow.md` section 4 are here:

| Level | Here |
|---|---|
| Fast | `python scripts/check.py`, or `--changed` for what the change can break: harness guardrails, hook tests, lint, types, unit tests of server, plugin and web, contract snapshots |
| Full | `--full`: also integration tests against Postgres (`deploy/compose.test.yaml`), API and MCP tests, web and Storybook builds. `--changed --full` also opens the web pages that the change reaches, on fixed data |
| End to end | `python scripts/e2e.py`: the stack in Docker, browser walks, two simulated machines exchanging through MCP, and the UI check: every page and state at four widths in both languages against layout rules; on the PC also pictures compared pixel by pixel |
| Upgrade | `python scripts/upgrade_rehearsal.py --from <commit>`: the production commit's data on the new code, the CLI of today, the way back |
| Agent | `/scenario-eval`: a real Claude Code session with only the dev-hub MCP completes a scenario; when an MCP tool or its description changed |

How the slower ones work:

- `check.py` runs lanes side by side (`lanes` in `.claude/harness.json`) and prints in the usual order; `--jobs 1` runs one step after
  another, for a small machine or to rule out that two steps disturb each other.
- What `--changed` leaves out: `tests_by_path` in `.claude/harness.json`; which pages it opens: `scripts/checks/web_browser.py`. GitHub runs
  `check.py --full` and `e2e.py` on every push of `develop` and `main`, and deploys `main` only when they are green (ADR 0033).
- The UI check (`web/e2e/ui/`, `npm run e2e:ui`, part of `e2e.py`) must find nothing. The pictures (`DEVHUB_UI_BASELINE=1`) are on one PC
  only and not in git: look at each difference before accepting it. When they are lost, build the web of the last accepted commit in a
  temporary folder and write them again.
- `server/tests/integration/golden/` holds answers that must not move.
- `upgrade_rehearsal.py --from <commit production runs>` before every release that changes the server's code, its tables or
  its start (the paths are in `complete_before_release`; it does not run on GitHub, `to_main.py` asks for it): `/api/v1/meta` names the commit.

## Review points

What the `reviewer` agent checks here besides its general list:

- **Access.** Auth on every new route and tool; workspace scoping in every query; size limits; the origin wrapper on stored content,
  nothing in it executed or fetched.
- **Failure paths.** Database down, storage full, retry, concurrent writes.
- **Contracts.** Snapshots in `contracts/` regenerated; tool descriptions accurate; plugin version bumped when its skills changed.
- **Architecture.** Layers (ADR 0007: statements only in `repository.py`, no query or rule in an adapter, no I/O in the domain); no
  duplicated logic; no dead code.
- **Runtime.** A web change was opened in a real browser with the console read (CSP, failed requests, React warnings); for deploy the
  headers, health checks and TLS were checked on the built images.

## Commits

- Conventional Commits in English: `feat(server): add artifact upload`. Scopes: `server`, `web`, `plugin`,
  `deploy`, `harness`, `docs`, `plans`.
- Changes in `.claude/` use `feat(harness)` or `fix(harness)`, never `chore` or `docs`.
- One step per commit; the body lists what changed when it is more than one thing.
