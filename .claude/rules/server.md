---
paths:
  - "server/**"
---
# Server code

Full principles: `docs/architecture.md`. Conventions: `docs/conventions.md`. Folder map: `server/CLAUDE.md`.

- **Layers.** Routes and MCP tools are adapters: parse input, call one application service, map the result.
  No business rule, query or transaction in an adapter. The domain has no I/O. Only infrastructure touches
  the database, the file system, the network or the clock.
- **Repository per module (ADR 0007).** A module with `models.py` has `repository.py`: every statement and
  every row built there. The service authorizes, applies rules, commits; no SQLAlchemy import but session
  types; races through `app.infra.db.write_or_conflict` / `commit_or_conflict` (expected SQLSTATE only). Never import another module's models or repository.
  Enforced by `scripts/checks/architecture_checks.py`.
- **One rule, one place.** REST and MCP call the same application service; never re-implement a check in
  the second adapter.
- **Workspace scope.** Every query on business data filters by workspace inside the application service or
  repository; a test proves another workspace cannot read it.
- **Auth on every route and tool,** except the health check. A new route or tool without an explicit
  permission fails the route inventory test.
- **Async end to end.** No blocking call in a request; CPU-heavy or slow work (indexing, previews) goes to the
  worker.
- **Side effects after commit.** Indexing and notices never fail or roll back the main write; their failure
  is logged and visible.
- **Idempotency.** Creates from agents accept a client key; the same key returns the same record.
- **Bounded answers.** Lists paginate with a cursor; content is returned in slices with a hard size limit.
- **Errors** are typed application errors mapped to a stable error code and a message that says what to do;
  no stack trace or internal path in an answer.
- **Migrations** are additive first (add, backfill, switch, then drop in a later release) and `downgrade()`
  works. A migration that drops or renames needs the owner.
- **Logs** are structured with a request id; never a token, a password or an uploaded file's content.
