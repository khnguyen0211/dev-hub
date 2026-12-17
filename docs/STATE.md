# State

Overwritten by `/checkpoint`. At most 60 lines. Last update: 2026-12-17 22:27 (plan 003 G2 done, G3 in progress).

## Phase
Phase 1, MVP (ADR 0004, 0005, 0006). Plan 001 `plans/001-mvp-context-exchange/`: In progress, T1–T17 done, waiting for
AC-7 and the first VPS deploy. Plan 002 `plans/002-object-storage/`: In progress, T1–T11 done, waiting for AC-9 on
staging. Plan 003 `plans/003-users-and-agent-sign-in/`: In progress, **T1–T9 done, T10–T12 written but not closed**.

## Now
Branch `plan/003-users-and-agent-sign-in`, from `develop`; no remote (owner: not needed). Branch flow ADR 0009.
- Server: users, roles per project, invitations, devices, OAuth 2.1 sign-in, migration 0004 (b1506b6). 237 tests passed
  before the last unit tests and the migration shortening; only part of the suite re-run since.
- Web (T11): all code written: `/invitations`, `/devices`, `/join/:token`, `/connect`, Users panel, `WhoTag`, rail "You"
  group. 43 unit tests pass. **Never opened in a browser.**
- Plugin 0.2.0 (T12): `devhub login/logout/whoami`, `credentials.py`, `loopback.py`, `auth.py`; `.mcp.json` removed.
  40 unit tests pass (1 skipped on Windows) against a stand-in. **Never run against the real server.**
- Proxy (T10): Caddyfile, Vite proxy and `DEVHUB_PUBLIC_URL` of dev changed. **Not started or curled.**
- `python scripts/check.py` GREEN (fast checks). `--full`, e2e and scenario evals not run since G2.
- `scripts/e2e.py` and the seeding of `scripts/dev`, `scripts/stg` are **broken until T14**: they still call
  `/api/v1/machines` and set `DEVHUB_TOKEN`. `start-empty` should work (not tried).

## Next
1. T12 texts: `clients/claude-code-plugin/skills/dev-hub/SKILL.md` (setup still says `DEVHUB_URL`/`DEVHUB_TOKEN`: connect
   with `claude mcp add --transport http --scope user dev-hub <url>/mcp`, then `/mcp`; CLI with `devhub login <url>`;
   never print tokens), `CHANGELOG.md` 0.2.0, `clients/CLAUDE.md`. Then `claude plugin validate`.
2. T13: 8 lines left, listed by `naming_checks.check_naming`: SKILL.md ×2, `.claude/rules/mcp-tools.md`,
   `.claude/rules/trust-boundary.md`, skills `mcp-tool-design`, `plan` (template), `scenario-eval` ×2; also the token text
   of `.claude/rules/plugin.md`. Then `ENFORCE = True` in `scripts/checks/naming_checks.py`. Commit as `fix(harness)`.
   Same commit: `session_context.py` picks the newest journal by file name and shows an old one
   (`2026-12-17-2340-…`); order by git add time, with a hook test.
3. T14 before the browser check (it makes the data): `scripts/e2e_support/oauth_client.py` (D9.1: run `devhub login
   <url> --no-browser --device X`, read the `Open:` line on stderr, allow through the API), `clients.py`, `scenarios.py` as
   users An and Binh, `scenarios_users.py` S13–S15, `web/e2e/s11-review.spec.ts`, `web/e2e/s13-users.spec.ts`; then
   `review-common.ps1` and the seed URL in `scripts/dev/start.ps1` (I21). `python scripts/e2e.py --down`.
4. Close T10 (curl `/.well-known/*`, `POST /register` through Caddy and Vite) and T11 (each page against the mockup at
   1280/1440/1920, light and dark, screenshots in `plans/003-users-and-agent-sign-in/evidence/`).
5. `python scripts/check.py --full` → tick T10–T14 with evidence. T15: docs, `reviewer` subagent, scenario evals
   (`evals/` does not exist yet), AC-4 steps for the owner.
Stop points: migration 0004 on staging (`devhub-stg` holds old data), any change to D4.2 or D6, a new runtime
dependency, anything on the VPS.

## Waiting for the owner
- AC-4 (real Claude Code signs in) after T15; AC-9, first VPS deploy, AC-7; VPS disk size (10 GB cache).
- Review of the agent decisions I1–I22, plan 003 `tasks.md` §3 (notably I11 a second admin, I13 registration limits).
- Sign-in page on the 16" laptop; rate-limit wait as fixed text or in `details`; npm `overrides` vs TS 5.9; in-house
  Markdown renderer vs `react-markdown`.
- Rename `claude-cloud/` to `dev-hub/` in the docs; trim `~/.claude/CLAUDE.md` (`docs/harness.md` §6).

## Recent decisions
- ADR 0011 users, devices and OAuth; ADR 0010 delete project; ADR 0009 branches; ADR 0008 storage (owner).
