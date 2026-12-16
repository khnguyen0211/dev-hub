# State

Overwritten by `/checkpoint`. At most 60 lines. Last update: 2026-12-17.

## Phase
Phase 1, MVP: shared project context, builds and test runs (ADR 0004). Plan 001: mockup round 4c (all pages) waiting
for the owner's review; plan files not written yet.

## Now
- Harness in place, committed on `main`.
- Branch `plan/001-mvp-context-exchange`: mockup rounds 1–3 rejected; round 4 look accepted by the owner.
- ADR 0004 (owner accepted the agent's model): one server = one team; project = context boundary; context
  snapshots (per git commit), builds (.msi/.exe, SHA-256), test runs linked run → build → context; folders
  bound to projects (no global active project); agents join through the Claude connector.
- Round 4c (`mockups/001-mvp-context-exchange/round-4/`): overview, context, builds, runs, activity, projects,
  roadmap; "test run" renamed **run** (owner). Classification by intent: agent proposes, dry run, server checks.

## Next
1. Owner reviews round 4c (feedback to the mockup README feedback log).
2. `/plan` for plan 001: verify Claude Code OAuth for remote MCP and project-scoped MCP config first; draft
   MCP tool names (push_context, publish_build, push_run, read_context, search, pull_build, pull_run).
3. Stop for the owner's approval before any implementation.

## Waiting for the owner
- Rename the folder `claude-cloud/` to `dev-hub/` when convenient (no file depends on the folder name).
- Trim `~/.claude/CLAUDE.md` (`docs/harness.md` section 6).

## Recent decisions
- ADR 0001 harness for Claude Code only; ADR 0002 stack FastAPI + PostgreSQL + React/Vite, Docker on a VPS.
- ADR 0003 MVP = shared project files (owner), superseded by ADR 0004 project model (owner, 2026-12-17).
