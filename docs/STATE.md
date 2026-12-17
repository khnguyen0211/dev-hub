# State

Overwritten by `/checkpoint`. At most 60 lines. Last update: 2026-12-18 00:54 (plan 003 merged into develop; owner testing locally).

## Phase
Phase 1, MVP (ADR 0004, 0005, 0006 superseded by 0011). Plan 001 `plans/001-mvp-context-exchange/`: In progress, T1–T17
done, waiting for AC-7 and the first VPS deploy. Plan 002 `plans/002-object-storage/`: In progress, T1–T11 done, waiting
for AC-9 on staging. Plan 003 `plans/003-users-and-agent-sign-in/`: **Waiting for owner check**, T1–T21 done.

## Now
Plan 003 merged into `develop` (64fb279, owner asked 2026-12-18). Branch `fix/plan-003-local-test` from `develop`
for issues the owner finds while testing; no remote (owner: not needed). Branch flow ADR 0009.
- Users hold roles per project, invitations and join links, devices signed in through OAuth 2.1 (`/connect`), CLI
  `devhub login`, plugin 0.2.0 without `.mcp.json`. No machine left (naming check enforced, `scripts/checks/naming_checks.py`).
- `python scripts/check.py --full` GREEN (integration tests, web and Storybook builds).
- `DEVHUB_HTTP_PORT=8090 python scripts/e2e.py --down` GREEN: S1–S16 as An @ dev-pc and Binh @ test-rig-1, signed in
  through `devhub login` and the connect flow (no token in any environment), Playwright S11 and S13 light and dark.
  Port 8080 is taken on this PC by another program: use 8090.
- Browser evidence: `plans/003-users-and-agent-sign-in/evidence/` (42 screenshots, 6 pages × 3 widths × 2 themes).
- Scenario evals by hand (2 headless Claude Code sessions with a device token) passed; `evals/run.py` does not exist.
- G5 (owner's review of I23–I33): `GET /api/v1/auth/session` (web console clean), outage = 503 + `Retry-After` on
  REST, OAuth routes and `/mcp` (S16 stops the real database), CLI checks `--device`, harness clock and UTF-8 output.
  Reviewer findings of G5 fixed: `tasks.md` §3 I34–I38. Owner's local test: setup texts use `claude mcp login`
  (I39, Claude Code never opens the sign-in itself); the connect page no longer suggests `dev-hub` as the device (I40).
- `scripts/dev` and `scripts/stg` seed users An (admin, `an@example.com`) and Binh through the e2e; not run end to end
  here (`devhub-stg` holds old data: migration 0004 there is a stop point).

## Next
1. Owner: AC-4 (plan 003 `tasks.md` §2): `scripts/dev/start-empty.cmd` (or `reset` + `start`), then
   `claude mcp add --transport http --scope user dev-hub http://localhost:5173/mcp`, `claude mcp login dev-hub` → Allow,
   "list my dev-hub projects", `/devices` → Revoke. Then plan 003 status `Done`.
2. Owner tests locally and reports issues: fix each on `fix/plan-003-local-test` (bug → failing test first), merge
   into `develop` when the owner asks. Owner decides the open questions below.
3. Staging: back up `devhub-stg`, then `scripts/stg/reset` + `start` (migration 0004 drops machines; owner's go first).
   Then plan 002 AC-9 on staging.
4. First VPS deploy (owner) → plan 001 AC-7. `deploy/CLAUDE.md` "Deploy to the VPS" has the connect steps.
5. Later plan: `evals/run.py` (scenario runner with device sign-in), the §4 items of plan 003 `tasks.md`.

## Waiting for the owner
- OAuth metadata lists `client_secret_post`/`basic`, not `none` (SDK default, D4.2): add `none`? (I39)
- AC-4 (real Claude Code signs in); AC-9, first VPS deploy, AC-7; VPS disk size (10 GB cache).
- Review of the agent decisions I1–I22 and I34–I40, plan 003 `tasks.md` §3 (notably I11 a second admin, I13
  registration limits, I34 which database errors mean "try again"); I23–I33 reviewed by the owner 2026-12-17.
- The word "account" stays in the join and connect pages and in the reason `has_account` (contract, mockup round 1),
  while `docs/glossary.md` says "account" is not used: rename (contract change) or allow it in the glossary.
- Sign-in page on the 16" laptop; rate-limit wait as fixed text or in `details`; npm `overrides` vs TS 5.9; in-house
  Markdown renderer vs `react-markdown`.
- Rename `claude-cloud/` to `dev-hub/` in the docs; trim `~/.claude/CLAUDE.md` (`docs/harness.md` §6).

## Recent decisions
- ADR 0011 users, devices and OAuth; ADR 0010 delete project; ADR 0009 branches; ADR 0008 storage (owner).
- Plan 003 I23–I33 accepted by the owner (2026-12-17), built in G5; I34–I40 agent (G5 review, owner's local test).
