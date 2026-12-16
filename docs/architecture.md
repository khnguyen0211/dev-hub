# Architecture

The living description of how dev-hub is built. It describes the code as it is; designs that are not built
yet live in their plan. Plan 001 writes the first full version of this file.

## Stack (ADR 0002)

| Layer | Choice |
|---|---|
| Database | PostgreSQL |
| Server | Python, FastAPI, SQLAlchemy 2 (async), Alembic, Pydantic; one service exposes REST and MCP |
| Web | React + Vite single-page app, TypeScript, TanStack Query, shadcn/ui, Tailwind; API client generated from OpenAPI |
| Client | Claude Code plugin (skills, hooks, MCP configuration) distributed from a git marketplace |
| Deploy | Docker Compose on a VPS behind a TLS reverse proxy |

Exact versions are pinned by plan 001 after a lookup.

## Principles

These hold for every phase. Changing one needs an ADR.

1. **Modular monolith.** One server process, split into modules by business capability. A module owns its
   tables and exposes application services; modules talk through those services, never through each
   other's tables.
2. **Layers inside a module.** Interface adapters (REST routes, MCP tools) → application services (use
   cases, transactions, authorization) → domain (entities, rules, no I/O) ← infrastructure (database,
   storage, search). Adapters are thin: REST and MCP call the same application services, so a rule is
   written once.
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

Written by plan 001.

## Data model

Written by plan 001.
