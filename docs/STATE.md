# State

Overwritten by `/checkpoint`. At most 60 lines. Last update: 2026-12-16.

## Phase
Phase 1, MVP context exchange. Harness built; plan 001 not started.

## Now
- Harness in place (`CLAUDE.md`, `docs/`, `.claude/`, `scripts/check.py`), committed on `main`.

## Next
1. Plan 001 (`plans/001-mvp-context-exchange/`): mockup round 1 with `/mockup`, then `/plan`.
2. Stop for the owner's review of the mockup and the plan before any implementation.

## Waiting for the owner
- Rename the folder `claude-cloud/` to `dev-hub/` when convenient (no file depends on the folder name).
- Trim `~/.claude/CLAUDE.md` (`docs/harness.md` section 6).

## Recent decisions
- ADR 0001 harness for Claude Code only; ADR 0002 stack FastAPI + PostgreSQL + React/Vite, Docker on a VPS.
