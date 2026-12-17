# State

Overwritten by `/checkpoint`. At most 60 lines. Last update: 2026-12-18 01:00 (plan 003 Done and merged; next: deploy).

## Phase
Phase 1, MVP (ADR 0004, 0005, 0006 superseded by 0011). Plan 001 `plans/001-mvp-context-exchange/`: In progress, T1–T17
done, waiting for AC-7 and the first VPS deploy. Plan 002 `plans/002-object-storage/`: In progress, T1–T11 done, waiting
for AC-9 on staging. Plan 003 `plans/003-users-and-agent-sign-in/`: **Done** (2026-12-18), merged into `develop`.

## Now
Everything is on `develop` (plan 003 and `fix/plan-003-local-test`); no remote (owner: not needed); the owner pushes.
Branch flow ADR 0009: the next work starts on a new branch from `develop`.
- Users hold roles per project, invitations and join links, devices signed in through OAuth 2.1 (`/connect`,
  `claude mcp login dev-hub`, `devhub login`), plugin 0.2.0, `GET /api/v1/auth/session`, outage = 503 + `Retry-After`.
- Owner's local test on dev (2026-12-18): Claude Code signed in, pushed a file and a second session read it back.
- Last full verification: `python scripts/check.py --full` GREEN and `DEVHUB_HTTP_PORT=8090 python scripts/e2e.py
  --down` GREEN (S1–S16, Playwright S11 and S13), on the plan 003 branch before the I39/I40 and dev-script commits;
  fast checks GREEN after them. Port 8080 is taken on this PC by another program: e2e uses 8090.
- Dev: `scripts/dev/start.cmd` → http://localhost:5173 (API 8765, reload limited to 3 s); staging `devhub-stg` on
  :8088 still holds pre-plan-003 data (migration 0004 there is a stop point: back up first).

## Next
1. Owner's next plan: **deploy and use dev-hub for real** (owner, 2026-12-18: "plan tiếp theo sẽ là deploy và sử dụng,
   trải nghiệm"). Settle its scope with the owner (questions below), then `/plan` → plan 004 → owner approves. It
   absorbs plan 001 AC-7 (first VPS deploy) and plan 002 AC-9 (remote storage on staging) unless the owner splits them.
2. Before the VPS: staging run of the release (back up `devhub-stg`, `scripts/stg/reset` + `start`, owner's go).
3. Later: `evals/run.py` (scenario runner), plan 003 `tasks.md` §4 items.

## Waiting for the owner
- Plan 004 scope: which VPS (provider, size, OS, disk for the 10 GB cache), domain and DNS, HTTPS (Caddy automatic),
  remote storage (R2 bucket) on or off at first, backups (where, how often), who uses it first (users, devices).
- OAuth metadata lists `client_secret_post`/`basic`, not `none` (SDK default, D4.2): add `none`? (plan 003 I39)
- "account" in the join and connect pages and in `has_account` versus `docs/glossary.md`: allow it or rename
  (a contract change).
- Review of the agent decisions I1–I22 and I34–I40 (plan 003 `tasks.md` §3).
- Sign-in page on the 16" laptop; rate-limit wait as fixed text or in `details`; npm `overrides` vs TS 5.9; in-house
  Markdown renderer vs `react-markdown`.
- Rename `claude-cloud/` to `dev-hub/` in the docs; trim `~/.claude/CLAUDE.md` (`docs/harness.md` §6).

## Recent decisions
- Owner 2026-12-18: plan 003 merged and accepted after the local test; next plan is deploy and real use.
- ADR 0011 users, devices and OAuth; ADR 0010 delete project; ADR 0009 branches; ADR 0008 storage (owner).
- Plan 003 I23–I33 owner; I34–I40 agent (`tasks.md` §3).
