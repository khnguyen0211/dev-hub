# State

Overwritten by `/checkpoint`. At most 60 lines. Last update: 2026-12-17 17:00.

## Phase
Phase 1, MVP (ADR 0004, 0005, 0006). Plan 001 `plans/001-mvp-context-exchange/`: In progress — T1–T17 done,
pre-deploy review fixes done; waiting for the owner's review (2026-12-18), AC-7 and the first VPS deploy.

## Now
Branch `plan/001-mvp-context-exchange` (not pushed; the owner pushes and merges).
- Server `server/`: FastAPI REST `/api/v1` + MCP `/mcp` (10 tools), Postgres, content-addressed blobs.
  Map and commands: `server/CLAUDE.md`. Contracts: `contracts/openapi.json`, `contracts/mcp-tools.json`.
- Plugin `clients/claude-code-plugin/`: `.mcp.json`, skill, `devhub` CLI (stdlib). `clients/CLAUDE.md`.
- Web `web/`: React 19 + Vite, all pages of mockup round 4, Storybook, Playwright S11. `web/CLAUDE.md`,
  `docs/design-system.md`.
- Deploy: `compose.yaml` (db, server, proxy = Caddy + web), `deploy/compose.prod.yaml`, runbook
  `deploy/CLAUDE.md`, `.env.example`. Per-environment scripts: `scripts/dev/` (hot reload, :5173),
  `scripts/stg/` (production images locally, :8088, seeded), `scripts/prod/` (`start.sh`, `stop.sh`,
  `backup.sh`, executable, run on the VPS).
- Pre-deploy review fixes (tasks.md §3, 2026-12-17): fonts no longer inlined (CSP blocked them), S11 fails on
  console errors, readiness text in Vietnamese, English plurals, HSTS only on https, timestamped backups.
- Verified 2026-12-17: `python scripts/check.py --full` GREEN (before fixes), `python scripts/check.py` GREEN
  (after); `DEVHUB_HTTP_PORT=8089 python scripts/e2e.py --down` GREEN (S1–S12, S11 light and dark); staging
  rebuilt: 0 console errors, HSTS absent on http and present on https (site `localhost`).
- Repository layer in every server module (ADR 0007, owner) and harness checks that enforce it
  (`scripts/checks/architecture_checks.py`, `plan_checks.py`); reviewed, fixes in journal 2026-12-17-1300.
  Verified: `check.py --full` GREEN, e2e GREEN S1–S12.
- Sign-in page rebuilt from approved mockup round 5 (`web/src/features/auth/`, `styles/login.css`); defaults
  English + system theme, painted before the first render. Dev/staging scripts judge native commands by exit
  code (`Invoke-Native`). Reviewed; verified `check.py --full` GREEN, e2e GREEN S1–S12 (S11 shoots the login),
  staging :8088 checked in a browser. Journal 2026-12-17-1420.
- Local note: port 8080 on the owner's machine is taken; use `DEVHUB_HTTP_PORT=8088/8089`.

## Next
1. Owner: first VPS deploy with `deploy/CLAUDE.md` "Deploy to the VPS" (DNS → VPS, ports 80/443, `.env`,
   `scripts/prod/start.sh`, create-owner, `scripts/prod/backup.sh` schedule). Agent only with approval.
2. Owner: AC-7 against the deployed server (install plugin, `DEVHUB_URL`, `DEVHUB_TOKEN`, list projects).
3. After AC-7 and the review: plan 001 status Done (requirements.md first line + roadmap row).
4. Not verified yet: scenario evals with a real Claude Code session (`/scenario-eval`), widths under 1280
   (lineage and run tables scroll sideways at 1024), disk-full handling, production TLS (owner only).
Stop points: any contract change, anything on the VPS, a new runtime dependency.

## Waiting for the owner
- Plan 002 `plans/002-object-storage/` (R2 / S3-compatible remote first, local fallback; checked against R2 docs, provider switch by rclone + `storage verify`): Waiting for
  approval, on branch `plan/002-object-storage` (from plan 001). Decisions: requirements.md §9.
- First VPS deploy and AC-7 (above).
- Review the new sign-in page (staging: `scripts/stg/start.cmd`, http://localhost:8088/login).
- The rate-limit wait ("five minutes") is fixed text on server and web; send it in `details` (contract)?
- Should create project / machine / member races answer 409 instead of 500 (response-code change)?
- Open questions: npm `overrides` for openapi-typescript on TS 6 vs pin TS 5.9; in-house Markdown renderer
  vs `react-markdown`; contract fields for mockup parts with no data (pulled by, storage, retention, lineage
  range, not-pulled count, per-line error level, `/me` allowed actions).
- Rename the folder `claude-cloud/` to `dev-hub/`; trim `~/.claude/CLAUDE.md` (`docs/harness.md` §6).

## Recent decisions
- ADR 0004 project model, ADR 0005 project = folder with owner-set structure, ADR 0006 auth (owner).
- Plan 001 implementation and pre-deploy decisions: `plans/001-mvp-context-exchange/tasks.md` §3 (agent).
- Guard: no prompts for local data commands (owner, 2026-12-17); heredoc bodies stripped only for cat/tee
  file writes (fail closed).
