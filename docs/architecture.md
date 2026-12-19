# Architecture

The living description of how dev-hub is built. It describes the code as it is; designs that are not built
yet live in their plan. First full version: plan 001.

## Stack (ADR 0002)

| Layer | Choice |
|---|---|
| Database | PostgreSQL |
| Server | Python, FastAPI, SQLAlchemy 2 (async), Alembic, Pydantic; one service exposes REST and MCP |
| Web | React + Vite single-page app, TypeScript, TanStack Query, Radix primitives with the mockup's own CSS, Tailwind for tokens; API client generated from OpenAPI |
| Client | Claude Code plugin (skill, MCP configuration, `devhub` CLI in Python, standard library only) distributed from this repository as a marketplace |
| Deploy | Docker Compose: postgres, server, Caddy (serves the web app, proxies `/api` and `/mcp`, TLS in production); production is one Akamai Linode deployed by hand with `scripts/prod/update.sh`, CI (GitHub Actions) only checks (ADR 0012, runbook `deploy/CLAUDE.md`) |

Exact versions: plan 001 tech design D10.2, pinned in `server/pyproject.toml` + `uv.lock` and `web/package.json` + lock.

## Principles

These hold for every phase. Changing one needs an ADR.

1. **Modular monolith.** One server process, split into modules by business capability. A module owns its
   tables and exposes application services; modules talk through those services, never through each
   other's tables.
2. **Layers inside a module.** Interface adapters (REST routes, MCP tools) → application services (use
   cases, transactions, authorization) → domain (entities, rules, no I/O) ← infrastructure (database,
   storage, search). Adapters are thin: REST and MCP call the same application services, so a rule is
   written once. Every module with tables has a repository that runs all its statements (ADR 0007);
   `scripts/checks/architecture_checks.py` enforces the layers.
3. **Ports for the outside world.** Database, file storage, clock, id generation and notifications are
   reached through interfaces, so tests use fakes and a later phase can swap the implementation (for example
   local disk to S3-compatible storage) without touching business code.
4. **Tenancy from day one.** Every business row belongs to a workspace; every query is scoped by it. Phase 2
   adds users and roles on top without migrating data.
5. **The main action never fails because of a side effect.** Indexing, notifications and previews run after
   the commit or in a worker; if they fail, the main record is still saved and the failure is visible.
6. **Idempotent writes from agents.** Agents retry; every create accepts a client key so a retry does not
   duplicate.
7. **Bounded answers.** Lists are paginated, large content is returned in slices, every response has a size
   limit. Agents never receive a whole log file.
8. **Content is data.** Everything stored is treated as untrusted when read back, and marked with its origin
   (workspace, author as `user @ device`, time).
9. **Observable.** Structured logs with a request id, health endpoints, no secret in any log line.
10. **Twelve-factor configuration.** Settings come from the environment, validated at start; a wrong value of
    a side feature disables that feature and logs why, it never stops the server.

## Components

```
 dev machine / test machine                       VPS (compose.yaml)
 ┌──────────────────────────┐                     ┌───────────────────────────────────────────────┐
 │ Claude Code + plugin     │  MCP (HTTP, Bearer) │ proxy (Caddy)  ── /api, /mcp ──▶ server :8000 │
 │  - MCP tools (10)        │────────────────────▶│  - web app (static)            FastAPI app    │
 │  - devhub CLI            │  REST (Bearer)      │  - TLS, headers                  │            │
 │    push / pull / builds  │────────────────────▶│                                  ▼            │
 └──────────────────────────┘                     │                     db (Postgres)  blobs (/data)│
 browser (user) ── REST (session cookie + CSRF header) ──▶ proxy                     │             │
                                                  └───────────────────────────────────┼─────────────┘
                                                        S3 API (TLS), when configured ▼
                                                        bucket (Cloudflare R2 / any S3-compatible)
```

| Part | Where | Responsibility |
|---|---|---|
| Interface adapters | `server/app/api/` (REST routes, uploads, downloads, errors), `server/app/mcp/` (tools, presenters) | Parse, authenticate, call one application service, shape the answer; MCP wraps stored text in origin blocks |
| Modules | `server/app/modules/<name>/` (`models`, `repository`, `service`, `schemas`, `domain`) | `users` (users, web sessions, sign-in, admin), `devices` (a user's named devices, OAuth grants and tokens, revocation), `oauth` (client registration, authorization requests and codes, the connect page's use cases), `invitations` (invite, accept, decline, join from a link), `projects` (projects and their setting, roles of users, folders: `structure.py` decides whether a folder may be created, for a push and an explicit creation alike; `folders_service.py`; a live file is seen through an injected lookup, never an import of `files`), `files` (revisions, versions, reads, search; `push_rules.py`: the ordered rules a pushed file passes; a push creates its missing folders in its own transaction), `builds`, `runs` (logs, error counts, pulls), `activity`, `overview` (read model of one project), `storage` (where each blob is kept, remote-first with local fallback, background sync and cache: ADR 0008) |
| Shared | `server/app/shared/` | Actor and permissions, errors, paging, content wrapping, text detection, ports |
| Infrastructure | `server/app/infra/` | Database session, content-addressed blob store on the disk (`<data>/blobs/<workspace>/<sha[:2]>/<sha>`: staging, fallback, cache), S3-compatible object store (`object_store_s3.py`, the only user of `boto3`), clock, logging, text file reading |
| Composition | `server/app/main.py`, `services.py`, `config.py`, `cli.py` | App factory, service wiring and storage jobs in the lifespan, settings from `DEVHUB_*`, commands `create-owner` (creates an admin user), `storage check`, `storage verify` |
| Web | `web/src/` | Pages per feature, TanStack Query hooks on the generated client (`web/CLAUDE.md`) |
| OAuth | `server/app/mcp/oauth_provider.py` + the MCP SDK's handlers at the root (`/.well-known/*`, `/register`, `/authorize`, `/token`, `/revoke`) | dev-hub is the OAuth 2.1 authorization server of its own MCP endpoint (ADR 0011): dynamic registration of loopback clients, PKCE S256, `/authorize` hands over to the web page `/connect`, rotating refresh tokens. One device token works on MCP and REST. With the database unreachable (connection lost or never made, `infra/database_down.is_database_down`) these routes and the bearer check of `/mcp` answer 503 `temporarily_unavailable` with `Retry-After` (a client keeps its grant and retries), REST 503 `unavailable` with `Retry-After`; an error the database answered stays a 500 |
| Plugin | `clients/claude-code-plugin/` | skill, `devhub` CLI (`devhub_cli/`: `devhub login` signs in through the browser, credentials in the user's configuration folder). No `.mcp.json`: each user runs `claude mcp add --transport http --scope user dev-hub <url>/mcp` once |
| Contracts | `contracts/openapi.json`, `contracts/mcp-tools.json` | Snapshots of the public surface; `scripts/check.py` fails when code and snapshot differ |

Who may do what is decided once, in the application services (`shared/actor.py` and the modules); REST, MCP
and the web only show the outcome (`permissions` in project answers).

## Data model

Every business row carries `workspace_id` (one workspace per server in phase 1). Tables by module:

| Module | Tables | Notes |
|---|---|---|
| users | `workspaces`, `users`, `sessions` | Session ids stored as hashes; `is_admin` for the server admin (storage status only). The web asks `GET /api/v1/auth/session` (200, `user` or null; the cookie only) to know who is signed in; `GET /me` answers 401 when signed out, for devices |
| devices | `devices`, `oauth_grants`, `oauth_tokens` | A device is a user's named computer, no rights of its own; a grant ties a device to one OAuth client; tokens hashed (SHA-256), access 1 h, refresh rotating (30 days, one reuse within 60 s) |
| oauth | `oauth_clients`, `oauth_requests`, `oauth_codes` | Registered public clients (loopback redirect URIs), pending connect requests (10 min), codes (2 min, single use) |
| invitations | `invitations` | One e-mail, one role, one project; link token hashed, 7 days, pending / accepted / declined / withdrawn |
| projects | `projects`, `project_members`, `folders` | One role per user and project (`owner`, `member`), at least one owner; `projects.push_creates_folders` (on by default) lets a push create folders; folders carry description, allowed extensions, `path_key` (unique per project: names ignore letter case), `created_revision` (the push that made it), the deprecated open flag; deleting a project (a project owner on the web, name typed again, ADR 0010) cascades to every row of the project and keeps the blobs |
| files | `revisions`, `file_versions` | Every accepted push is one revision; a version points at a blob by SHA-256, with `path_key` and `kind` (text, archive, binary); text content and a search vector for text files; a delete is a tombstone version |
| builds | `builds`, `build_files` | Version unique per project; records the revision at publish time, commit, notes, pin |
| runs | `runs`, `run_files`, `run_pulls` | Per-project number, optional build, status, summary, environment, error line counts; which devices of other users pulled it |
| activity | `activity` | Every action and refusal with user, device, kind, summary, outcome |
| storage | `blobs` | One row per workspace and SHA-256: size, where the durable copy is (`local`, `remote`), whether a local copy exists, sync attempts, next try, last error |

Idempotency: writes from agents take a `client_key`, unique per project and kind, re-checked under the project
lock. Migrations: `server/migrations/` (Alembic, run at server start).
