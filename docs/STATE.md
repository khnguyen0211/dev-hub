# State

Overwritten by `/checkpoint`. At most 60 lines. Last update: 2026-12-17 18:10.

## Phase
Phase 1, MVP (ADR 0004, 0005, 0006). Plan 001 `plans/001-mvp-context-exchange/`: In progress — T1–T17 done;
waiting for the owner's review, AC-7 and the first VPS deploy. Plan 002 `plans/002-object-storage/`:
In progress — T1–T9 and T11 done, T10 (verification) running.

## Now
Branch `plan/002-object-storage` (from plan 001; not pushed; the owner pushes and merges).
- Server `server/`: FastAPI REST `/api/v1` + MCP `/mcp` (10 tools), Postgres. Map: `server/CLAUDE.md`.
  Contracts: `contracts/openapi.json`, `contracts/mcp-tools.json`.
- Storage (plan 002, ADR 0008): S3-compatible remote first (Cloudflare R2), local fallback; `modules/storage/`
  (RemoteGuard, sync/probe/cache jobs), `infra/object_store_s3.py`, migration `0003_blobs`, `GET /api/v1/storage`
  (additive), `storage check` / `storage verify [--deep]` CLI. Commits 42cd9c7, b812b02; evidence per task in
  `plans/002-object-storage/tasks.md` §1. Runbook (R2 setup, switching provider): `deploy/CLAUDE.md`.
- Plugin `clients/claude-code-plugin/`: `.mcp.json`, skill, `devhub` CLI (stdlib). `clients/CLAUDE.md`.
- Web `web/`: React 19 + Vite, all pages of mockup round 4, sign-in from round 5, Storybook, Playwright S11.
  `web/CLAUDE.md`, `docs/design-system.md`.
- Sign-in fits the viewport (commit b530baa): stage sized by `vh` as well as `vw`, decorative parts drop on
  short screens, form never cut; no scroll bar from ~500 px high (two columns) / ~600 px (stacked).
  `web/e2e/login-fit.spec.ts` (11 viewports, EN/VI, light/dark) fails on the old CSS, passes on the new.
  Journal 2026-12-17-1810.
- Deploy: `compose.yaml` (db, server, proxy = Caddy + web), `deploy/compose.prod.yaml`, `.env.example`.
  Scripts: `scripts/dev/` (hot reload, :5173), `scripts/stg/` (production images, :8088, seeded),
  `scripts/prod/` (`start.sh`, `stop.sh`, `backup.sh`, run on the VPS).
- Repository layer (ADR 0007) and storage boundaries (plan 002 T1) enforced by `scripts/checks/`.
- Verified 2026-12-17: `python scripts/check.py` GREEN (after b530baa and after b812b02).
  Plan 001 e2e S1–S12 GREEN before plan 002; plan 002 e2e is T10.
- Local note: port 8080 on the owner's machine is taken; use `DEVHUB_HTTP_PORT=8088/8089`.

## Next
1. Plan 002 T10: `python scripts/check.py --full`; `python scripts/e2e.py --down` with no remote and with an
   unreachable remote (now also runs `login-fit.spec.ts`); `reviewer` subagent (uploads, migration, secrets);
   tick T10 in `tasks.md`, then `/checkpoint`. Stop point: plan status Done needs the owner.
2. Owner: first VPS deploy with `deploy/CLAUDE.md` "Deploy to the VPS" (DNS, ports 80/443, `.env`, R2 keys,
   `scripts/prod/start.sh`, create-owner, backup schedule). Agent only with approval.
3. Owner: AC-7 against the deployed server (install plugin, `DEVHUB_URL`, `DEVHUB_TOKEN`, list projects);
   then plan 001 status Done (requirements.md first line + roadmap row).
4. Not verified yet: scenario evals with a real Claude Code session (`/scenario-eval`), other pages at widths
   under 1280 (lineage and run tables scroll sideways at 1024), disk-full handling, production TLS.
Stop points: any contract change, anything on the VPS, a new runtime dependency.

## Waiting for the owner
- Review the sign-in page on the 16" laptop (`/login`): no scroll bar expected; agree with dropping decorative
  parts on short screens rather than shrinking everything.
- First VPS deploy and AC-7 (above).
- The rate-limit wait ("five minutes") is fixed text on server and web; send it in `details` (contract)?
- Should create project / machine / member races answer 409 instead of 500 (response-code change)?
- Open questions: npm `overrides` for openapi-typescript on TS 6 vs pin TS 5.9; in-house Markdown renderer
  vs `react-markdown`; contract fields for mockup parts with no data (pulled by, storage, retention, lineage
  range, not-pulled count, per-line error level, `/me` allowed actions).
- Rename the folder `claude-cloud/` to `dev-hub/`; trim `~/.claude/CLAUDE.md` (`docs/harness.md` §6).

## Recent decisions
- ADR 0008 remote-first object storage with local fallback (owner); plan 002 delegated decisions:
  `plans/002-object-storage/requirements.md` §9 and `tasks.md` §3 (agent).
- ADR 0007 repository layer (owner). ADR 0004–0006 project model, folders, auth (owner).
- Sign-in fit: height tiers and fluid sizing in `web/src/styles/login.css` (agent, journal 2026-12-17-1810).
