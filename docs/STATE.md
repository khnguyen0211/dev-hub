# State

Overwritten by `/checkpoint`. At most 60 lines. Last update: 2026-12-16.

## Phase
Phase 1, MVP context exchange. Plan 001: mockup round 2 waiting for the owner's review; plan files not written yet.

## Now
- Harness in place, committed on `main`.
- Branch `plan/001-mvp-context-exchange`: mockup round 1 rejected by the owner (too generic); round 2
  (`mockups/001-mvp-context-exchange/round-2/index.html`, concept "the relay") built and browser-checked.

## Next
1. Owner reviews mockup round 2 (feedback goes to the mockup README feedback log; round 3 if needed).
2. `/plan` for plan 001 (`plans/001-mvp-context-exchange/`), status `Waiting for approval`.
3. Stop for the owner's approval before any implementation.

## Waiting for the owner
- Rename the folder `claude-cloud/` to `dev-hub/` when convenient (no file depends on the folder name).
- Trim `~/.claude/CLAUDE.md` (`docs/harness.md` section 6).

## Recent decisions
- ADR 0001 harness for Claude Code only; ADR 0002 stack FastAPI + PostgreSQL + React/Vite, Docker on a VPS.
