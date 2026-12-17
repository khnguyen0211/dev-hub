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
| Deploy | Docker Compose: postgres, server, Caddy (serves the web app, proxies `/api` and `/mcp`, TLS in production) |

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
   (workspace, machine, agent, time).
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
 browser (owner) ── REST (session cookie + CSRF header) ──▶ proxy                     │             │
                                                  └───────────────────────────────────┼─────────────┘
                                                        S3 API (TLS), when configured ▼
                                                        bucket (Cloudflare R2 / any S3-compatible)
```

| Part | Where | Responsibility |
|---|---|---|
| Interface adapters | `server/app/api/` (REST routes, uploads, downloads, errors), `server/app/mcp/` (tools, presenters) | Parse, authenticate, call one application service, shape the answer; MCP wraps stored text in origin blocks |
| Modules | `server/app/modules/<name>/` (`models`, `repository`, `service`, `schemas`, `domain`) | `identity` (owner, sessions, machines, tokens, login limiter), `projects` (projects, members, folders and structure rules), `files` (revisions, versions, reads, search), `builds`, `runs` (logs, error counts, pulls), `activity`, `overview` (read model of one project), `storage` (where each blob is kept, remote-first with local fallback, background sync and cache: ADR 0008) |
| Shared | `server/app/shared/` | Actor and permissions, errors, paging, content wrapping, text detection, ports |
| Infrastructure | `server/app/infra/` | Database session, content-addressed blob store on the disk (`<data>/blobs/<workspace>/<sha[:2]>/<sha>`: staging, fallback, cache), S3-compatible object store (`object_store_s3.py`, the only user of `boto3`), clock, logging, text file reading |
| Composition | `server/app/main.py`, `services.py`, `config.py`, `cli.py` | App factory, service wiring and storage jobs in the lifespan, settings from `DEVHUB_*`, commands `create-owner`, `create-machine`, `storage check`, `storage verify` |
| Web | `web/src/` | Pages per feature, TanStack Query hooks on the generated client (`web/CLAUDE.md`) |
| Plugin | `clients/claude-code-plugin/` | `.mcp.json` (server URL and token from the machine's environment), skill, `devhub` CLI (`devhub_cli/`) |
| Contracts | `contracts/openapi.json`, `contracts/mcp-tools.json` | Snapshots of the public surface; `scripts/check.py` fails when code and snapshot differ |

Who may do what is decided once, in the application services (`shared/actor.py` and the modules); REST, MCP
and the web only show the outcome (`permissions` in project answers).

## Data model

Every business row carries `workspace_id` (one workspace per server in phase 1). Tables by module:

| Module | Tables | Notes |
|---|---|---|
| identity | `workspaces`, `users`, `sessions`, `machines`, `machine_tokens` | Tokens and session ids stored as hashes; a machine has a workspace role (owner, member) |
| projects | `projects`, `project_members`, `folders` | Member role per project; folders carry description, allowed extensions, open flag; deleting a project (owner person, name typed again, ADR 0010) cascades to every row of the project and keeps the blobs |
| files | `revisions`, `file_versions` | Every accepted push is one revision; a version points at a blob by SHA-256; text content and a search vector for text files; a delete is a tombstone version |
| builds | `builds`, `build_files` | Version unique per project; records the revision at publish time, commit, notes, pin |
| runs | `runs`, `run_files`, `run_pulls` | Per-project number, optional build, status, summary, environment, error line counts; who pulled it |
| activity | `activity` | Every action and refusal with actor, kind, summary, outcome |
| storage | `blobs` | One row per workspace and SHA-256: size, where the durable copy is (`local`, `remote`), whether a local copy exists, sync attempts, next try, last error |

Idempotency: writes from agents take a `client_key`, unique per project and kind, re-checked under the project
lock. Migrations: `server/migrations/` (Alembic, run at server start).
