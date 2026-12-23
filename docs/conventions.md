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
- Unit tests have no I/O; integration tests run against a real Postgres (in Docker), never a mock database.
- Every test is independent and leaves no state behind.
- A bug fix starts with a failing test, and a row in `docs/escapes.md` when the bug was in a closed step.
- **The bar** for new behaviour, each where it applies: the happy path; the refusals; one more than a page, and the answer says that
  there is more; exactly the stated limit and just over it; the same command again after a lost answer, from the client's side; a
  second user and a second device; what happens to old records and other holders of them. Input comes from the program that
  really writes it (its encoding, line ends and words), rebuilt without customer data.
- A test that fixes a surprising behaviour in place is a question for the owner, not a proof that it is right.

## Commits

- Conventional Commits in English: `feat(server): add artifact upload`. Scopes: `server`, `web`, `plugin`,
  `deploy`, `harness`, `docs`, `plans`.
- Changes in `.claude/` use `feat(harness)` or `fix(harness)`, never `chore` or `docs`.
- One step per commit; the body lists what changed when it is more than one thing.
