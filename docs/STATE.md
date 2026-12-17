# State

Overwritten by `/checkpoint`. At most 60 lines. Last update: 2026-12-17 (plan 003 G2 in progress, WIP commit).

## Phase
Phase 1, MVP (ADR 0004, 0005, 0006). Plan 001 `plans/001-mvp-context-exchange/`: In progress — T1–T17 done;
reviewed by the owner ("2 plan đã clear"); waiting for AC-7 and the first VPS deploy. Plan 002 `plans/002-object-storage/`:
In progress — T1–T11 done and verified; reviewed by the owner; waiting for AC-9 on staging, then status Done.

## Now
Plans 001 and 002 merged into `main` (84f5f2d, `--no-ff`); `develop` from `main`; not pushed. Branch flow
ADR 0009: work branches from `develop`, merge into `develop`, `develop` into `main`; no commits on either.
- Server `server/`: FastAPI REST `/api/v1` + MCP `/mcp` (10 tools), Postgres. Map: `server/CLAUDE.md`.
  Contracts: `contracts/openapi.json`, `contracts/mcp-tools.json`.
- Storage (plan 002, ADR 0008): S3-compatible remote first (Cloudflare R2), local fallback; `modules/storage/`
  (RemoteGuard, sync/probe/cache jobs), `infra/object_store_s3.py`, migration `0003_blobs`, `GET /api/v1/storage`
  (additive), `storage check` / `storage verify [--deep]` CLI; review fixes `tasks.md` §3 I15–I22 (e8e6970).
  Evidence `plans/002-object-storage/tasks.md` §1. Runbook (R2 setup, switching provider): `deploy/CLAUDE.md`.
- Plugin `clients/claude-code-plugin/`: `.mcp.json`, skill, `devhub` CLI (stdlib). `clients/CLAUDE.md`.
- Web `web/`: React 19 + Vite, all pages of mockup round 4, sign-in from round 5, Storybook, Playwright S11.
  `web/CLAUDE.md`, `docs/design-system.md`.
- Owner feedback (journal 2026-12-17-2200): empty states, folder Browse… (names only), delete project (ADR 0010).
- Deploy: `compose.yaml` (db, server, proxy = Caddy + web), `deploy/compose.prod.yaml`, `.env.example`.
  Scripts: `scripts/dev/` (hot reload, :5173), `scripts/stg/` (production images, :8088, seeded),
  `scripts/prod/` (`start.sh`, `stop.sh`, `backup.sh`, run on the VPS).
- Repository layer (ADR 0007) and storage boundaries (plan 002 T1) enforced by `scripts/checks/`.
- Verified 2026-12-17, plan 002 T10: `check.py --full` GREEN; e2e S1–S12 GREEN with no remote and with `--unreachable-remote`;
  server tests 117 passed. Real R2: `storage check` PASS (list, write + verify, read back) under `devhub/stg/`.
- Local: port 8080 taken, use `DEVHUB_HTTP_PORT=8088/8089`. Dev reset to empty (owner only) on the owner's
  request with `scripts/dev/start-empty.cmd` (b266ff9); stop dev before switching branches (Vite).

## Next
1. Plan 003 `plans/003-users-and-agent-sign-in/` **Approved** (owner 2026-12-17; §9.8 grace 60 s). G1 (T1–T3) done,
   c98c849. **G2 in progress, WIP commit, red window** (app does not import yet; `check.py` red, expected until T9).
   Done in G2: `identity` → `users` (git mv); models + migration 0004 (compare_metadata = 0 diffs, up/down/up OK);
   `infra/db.insert_or_conflict`; `infra/rate_limit.py` (`RateLimits`), `infra/request_context.py`; users domain,
   repository, schemas, service; activity (device_id, `who`, `member_activity`, `last_project_of_devices`);
   `Actor = UserActor`; tests written, not run: `test_migration_0004.py`, `test_insert_or_conflict.py`.
   **Resume at T6** (devices module: repository, `service.py`, `tokens.py`, schemas, background). Decisions to apply:
   I6 `oauth_grants.client_name` column (devices cannot read oauth tables; add to model + migration 0004);
   I7 `DevicesService` gets a `project_names` lookup injected in `services.py` (pattern of `files` ← `builds`), no
   devices → projects edge. SDK facts: refresh/code `client_id` must equal the OAuth client id; provider raises
   `TokenError`/`AuthorizeError`/`RegistrationError`. Then T7 projects + project_users, T8 invitations + oauth +
   jobs + provider, T9 adapters, services.py/main.py/cli.py wiring, all integration tests → G2 green, checkpoint.
2. After plan 003: AC-9 on staging with R2, first VPS deploy (`deploy/CLAUDE.md`), AC-7 (connect from a machine);
   then plans 001 and 002 Done. Not verified yet: real R2 multipart and wrong credentials, push latency with the
   remote down, scenario evals, pages under 1280 px, disk full, production TLS.
Stop points: any contract change, anything on the VPS, a new runtime dependency.

## Waiting for the owner
- AC-9, first VPS deploy, AC-7 (above); VPS disk size (10 GB cache); probe object `devhub/stg/_probe/check`.
- Review the sign-in page on the 16" laptop (`/login`): no scroll bar expected; agree with dropping decorative
  parts on short screens rather than shrinking everything.
- The rate-limit wait ("five minutes") is fixed text on server and web; send it in `details` (contract)?
- Should create project / machine / member races answer 409 instead of 500 (response-code change)?
- Open questions: npm `overrides` for openapi-typescript on TS 6 vs pin TS 5.9; in-house Markdown renderer
  vs `react-markdown`; contract fields for mockup parts with no data (pulled by, storage, retention, lineage
  range, not-pulled count, per-line error level, `/me` allowed actions).
- Rename the folder `claude-cloud/` to `dev-hub/`; trim `~/.claude/CLAUDE.md` (`docs/harness.md` §6).

## Recent decisions
- Plan 003 scope (owner, above); ADR 0010 delete project (owner, name typed, rows go, blobs stay).
- ADR 0009 branches: work branches from `develop` → `develop` → `main` (owner).
- ADR 0008 remote-first storage (owner); plan 002 delegated decisions: requirements §9, tasks §3 (agent).
- ADR 0007 repository layer (owner). ADR 0004–0006 project model, folders, auth (owner).
- Sign-in fit: height tiers and fluid sizing in `web/src/styles/login.css` (agent, journal 2026-12-17-1810).
