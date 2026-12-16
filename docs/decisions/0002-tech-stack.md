# 0002. Stack: FastAPI + PostgreSQL + React/Vite, Docker on a VPS

- Status: Accepted
- Date: 2026-12-16
- Decided by: owner (frontend choice on the agent's recommendation)

## Context

dev-hub needs an API for agents (MCP) and apps (REST), a web UI for people behind a login, full-text search
over logs, realtime notice of new entries, and later semantic search over knowledge. It is deployed on a
rented VPS. The owner already runs FastAPI + SQLAlchemy async + Alembic + Pydantic + Postgres
(hiptech-website-be) and a React + Vite + TanStack Query + shadcn admin (hiptech-admin-website).

## Decision

- **Database: PostgreSQL.** JSONB for flexible metadata, full-text search for log lines, `LISTEN/NOTIFY` for
  realtime notices, `pgvector` later for semantic search. One store until a measured need says otherwise.
- **Server: Python with FastAPI, SQLAlchemy 2 async, Alembic, Pydantic.** One process serves REST and MCP
  over the same application services.
- **Web: React + Vite single-page app** in TypeScript with TanStack Query, shadcn/ui and Tailwind, served as
  static files; API client generated from the OpenAPI document.
- **Deploy: Docker Compose on a VPS** behind a reverse proxy with automatic TLS.
- Exact versions are looked up and pinned in plan 001.

## Consequences

- All business logic lives in one Python service; the web app only renders what the API allows.
- Two languages (Python, TypeScript) and two toolchains in one repository.
- No server-side rendering; a public, indexed site would need a separate decision.

## Alternatives considered

- **Next.js** (owner's first idea): adds a Node server and splits auth and logic between Next and FastAPI;
  its strengths (SSR, SEO) do not matter for a logged-in internal tool.
- **SQLite**: simpler, but no concurrent writers from many machines, no `LISTEN/NOTIFY`, weaker search.
- **Separate search engine (Elasticsearch, Meilisearch) or Redis**: not needed at MVP scale; Postgres covers
  search and notices.
