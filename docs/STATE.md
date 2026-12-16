# State

Overwritten by `/checkpoint`. At most 60 lines. Last update: 2026-12-17.

## Phase
Phase 1, MVP: shared project files (ADR 0003). Plan 001: mockup round 4 (Files page only) waiting for the owner's review; plan files not written yet.

## Now
- Harness in place, committed on `main`.
- Branch `plan/001-mvp-context-exchange`: mockup rounds 1 (too generic) and 2 (threads per ticket, off
  target) rejected. Owner re-scoped the MVP: projects with knowledge, harness and logs shelves; agents push,
  read, search, pull (ADR 0003, `docs/vision.md`). Round 3 (`mockups/001-mvp-context-exchange/round-3/`)
  rejected (soft look, empty space, needless Machines page). Round 4 (`round-4/files.html`): round 2 look,
  dense IDE layout, agents join through the Claude connector; other pages follow once the owner approves it.

## Next
1. Owner reviews round 4 Files page; then the remaining round 4 pages (overview, activity, projects, roadmap, login).
2. `/plan` for plan 001 (`plans/001-mvp-context-exchange/`), status `Waiting for approval`.
3. Stop for the owner's approval before any implementation.

## Waiting for the owner
- Rename the folder `claude-cloud/` to `dev-hub/` when convenient (no file depends on the folder name).
- Trim `~/.claude/CLAUDE.md` (`docs/harness.md` section 6).

## Recent decisions
- ADR 0001 harness for Claude Code only; ADR 0002 stack FastAPI + PostgreSQL + React/Vite, Docker on a VPS.
- ADR 0003 MVP = shared project files between two machines (owner, 2026-12-17).
