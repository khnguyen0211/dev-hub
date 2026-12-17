# State

Overwritten by `/checkpoint`. At most 60 lines. Last update: 2026-12-17 11:17.

## Phase
Phase 1, MVP (ADR 0004, 0005, 0006). Plan 001 `plans/001-mvp-context-exchange/`: In progress — T1–T17 done,
waiting for the owner's review (2026-12-18) and AC-7 (manual plugin install).

## Now
Branch `plan/001-mvp-context-exchange` (not pushed; the owner pushes and merges).
- Server `server/`: FastAPI REST `/api/v1` + MCP `/mcp` (10 tools), Postgres, content-addressed blobs.
  Map and commands: `server/CLAUDE.md`. Contracts: `contracts/openapi.json`, `contracts/mcp-tools.json`.
- Plugin `clients/claude-code-plugin/`: `.mcp.json`, skill, `devhub` CLI (stdlib). `clients/CLAUDE.md`.
- Web `web/`: React 19 + Vite, all pages of mockup round 4, Storybook, Playwright S11. `web/CLAUDE.md`,
  `docs/design-system.md`.
- Deploy: `compose.yaml` (db, server, proxy = Caddy + web), `deploy/compose.prod.yaml`, runbook
  `deploy/CLAUDE.md`, `.env.example`.
- Docs: `docs/architecture.md` (components, data model), `docs/conventions.md` (tools, commands).
- Verified 2026-12-17: `python scripts/check.py --full` GREEN; `DEVHUB_HTTP_PORT=8089 python scripts/e2e.py
  --down` GREEN (S1–S12, S11 in light and dark, screenshots looked at). Reviewer findings fixed or listed in
  `tasks.md` T17.
- Local note: port 8080 on the owner's machine is taken by another service; use `DEVHUB_HTTP_PORT=8088/8089`.

## Next
1. Owner reviews plan 001 (decision log `tasks.md` §3, open questions below) and does AC-7: install the
   plugin, set `DEVHUB_URL`, `DEVHUB_TOKEN`, ask the agent to list projects.
2. After AC-7 and the review: set plan 001 status to Done (requirements.md first line + roadmap row).
3. Not verified yet: scenario evals with a real Claude Code session (`/scenario-eval`), narrow widths,
   disk-full handling, production TLS on the VPS (owner only).
Stop points: any contract change, anything on the VPS, a new runtime dependency.

## Waiting for the owner
- AC-7 manual plugin install; first VPS deploy (runbook `deploy/CLAUDE.md`).
- Open questions (also in the journal entry): npm `overrides` for openapi-typescript on TS 6 vs pin TS 5.9;
  in-house Markdown renderer vs `react-markdown`; readiness labels sent in English (translate = contract
  change); contract fields for mockup parts with no data (pulled by, storage, retention, lineage range,
  not-pulled count, per-line error level, `/me` allowed actions).
- Rename the folder `claude-cloud/` to `dev-hub/`; trim `~/.claude/CLAUDE.md` (`docs/harness.md` §6).

## Recent decisions
- ADR 0004 project model, ADR 0005 project = folder with owner-set structure, ADR 0006 auth (owner).
- Plan 001 implementation decisions: `plans/001-mvp-context-exchange/tasks.md` §3 (agent, to review).
- Guard: no prompts for local data commands (owner, 2026-12-17); heredoc bodies stripped only for cat/tee
  file writes (fail closed).
