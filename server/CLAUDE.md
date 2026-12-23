# server/

The dev-hub server: one FastAPI process serving REST (`/api/v1`), MCP (`/mcp`) and health (`/api/health`,
`/api/ready`). Architecture and data model: `docs/architecture.md`. Security: `docs/security.md`.

## Map

| Path | What |
|---|---|
| `app/main.py`, `services.py`, `config.py` | App factory (`uvicorn app.main:create_app --factory`), service wiring, `DEVHUB_*` settings |
| `app/api/` | REST: `routes/` (system, projects, files, builds_runs), `deps.py` (actor, CSRF, client address), `uploads.py` (streaming limits), `downloads.py`, `errors.py` (one JSON error shape `{code, message, cause, fix, details}`, ADR 0014; an unreachable database, `infra/database_down.py`, is 503 with `Retry-After`) |
| `app/mcp/` | MCP server (`server.py`), `errors.py` (tool error text: code, cause, `Fix:`, problem lines), tools (`tools_files.py`; `tools_runs.py`: `list_runs` in full, `detail="brief"` or one `run`; `list_builds` newest, `before` a version or one `version`), `presenters.py` (stored text inside origin blocks) |
| `app/modules/<name>/` | users, devices, oauth, invitations, projects, files, builds, runs, activity: `models.py` (tables), `repository.py` (every statement, ADR 0007), `service.py` (use cases, authorization, transaction), `schemas.py` (contract), `domain.py` (rules, no I/O); overview is a read model (`schemas.py`, `service.py`) |
| `app/infra/db.py` | Engine, base, `ping`, `write_or_conflict` / `commit_or_conflict`: the expected violation (by SQLSTATE) becomes a conflict the service answers; any other integrity error is raised. Used by push, run, build and folder delete; `insert_or_conflict` for the other check-then-insert paths (A5). `app/infra/database_down.py`: `is_database_down` tells a lost or unreachable database (503 + `Retry-After`) from an error the database answered (500), for REST, the MCP app and `/authorize` |
| `app/modules/projects/` | `service.py` (projects, the setting, `require`), `project_users.py`, `folders_service.py` (folder use cases, `add_folders` in a push's transaction), `structure.py` (`FolderIndex`, `FOLDER_RULES`: may a folder be created, the same for a push and an explicit creation; live files through the injected `LiveFileLookup`) |
| `app/modules/files/` | `service.py` (push, delete, revisions), `push_rules.py` (`PUSH_RULES`, `PUSH_BATCH_RULES`), `domain.py` (`plan_push`), `push_content.py` (staged parts → stored content with kind and text), `search_lines.py` (the terms of a query and the best lines of a file), `moving.py` (move files to other paths in one revision, ADR 0020), `reads.py` |
| `app/modules/records/` | The files of builds and runs (plan 005 D5.3): `domain.py` (`RecordPolicy` per record, `RECORD_RULES`, `refusal`, `not_readable`), `problems.py`, `intake.py` (`RecordIntake`: store, kind, lines, errors), `reading.py` (`RecordReader`: text slices; archives and binaries refused with the pull command), `schemas.py`; builds and runs use it and never each other's rules. `runs/presenting.py` builds a run's answer |
| `app/modules/storage/` | Remote-first storage with local fallback (ADR 0008): `service.py` (store, local path, status, check, verify), `remote_guard.py` (the only caller of the remote: deadline, up/down, never raises), `background.py` (sync, cache, supervisor), `remote_config.py` (settings → config or problem), `domain.py`, `models.py` (`blobs`), `repository.py` |
| `app/modules/mail/` | The mail service (plan 008, ADR 0023): `service.py` `MailService`, process-wide as `ctx.mail`: `await ctx.mail.send(MailMessage)` -> `sent`, `failed`, `off`; never raises, waits at most 5 s, keeps no state, logs provider, status and error name only. A module builds its `MailMessage` in its own pure file (`invitations/mail_content.py`; the DevHub head of an HTML mail is `invitations/mail_brand.py`) and imports only `app.shared.ports`; it never imports this module or an adapter (`scripts/checks/mail_checks.py`). The provider is `DEVHUB_MAIL_PROVIDER`: `infra/mail_senders.py` `PROVIDERS` table -> `infra/mail_resend.py` (the only file that knows Resend, `urllib` in a thread). Another provider is an adapter file and a line in `PROVIDERS`; a fallback chain is a sender that wraps others |
| `app/shared/`, `app/infra/` | Actor and permissions, names (`names.py`: `name_key`, the one comparison of names), content kind (`content_kind.py`: text and its encoding, archive, binary), lines (`text.py`: `split_lines`, the one rule for a line), error lines (`error_lines.py`), errors (`AppError(cause, *, fix, problems)`) and problem catalogs (`shared/problems.py`, `modules/<m>/problems.py`), paging, content wrapping, ports (`ObjectStore`) / database, blob store on disk, S3 adapter (`object_store_s3.py`, the only `boto3` user), clock, logging |
| `app/contracts.py` | Writes `contracts/openapi.json` and `contracts/mcp-tools.json` (the MCP server instructions and tools) |
| `app/cli.py` | `python -m app.cli create-owner --email … [--name …]` (an admin user; password from `DEVHUB_OWNER_PASSWORD` or a prompt), `storage check` (list, write, read back on the remote), `storage verify [--deep]` (bucket against the `blobs` records), `names check [--project]` (names that clash by letter case or folder/file; read only, run by `update.sh` before a deploy) |
| `migrations/` | Alembic; run at container start |
| `tests/unit`, `tests/integration` | Pure tests / tests against Postgres from `deploy/compose.test.yaml` (`DEVHUB_TEST_DATABASE_URL` overrides) |

## Commands (in `server/`)

| Command | Does |
|---|---|
| `uv sync` | Install the locked environment |
| `uv run uvicorn app.main:create_app --factory --port 8765` | Run locally (needs `DEVHUB_DATABASE_URL`) |
| `uv run ruff check app tests migrations`, `uv run mypy app` | Lint, types |
| `uv run pytest tests/unit` / `tests/integration` | Tests (integration: `docker compose -f ../deploy/compose.test.yaml up -d --wait` first) |
| `uv run python -m app.contracts write` | Regenerate the contract snapshots after an intended contract change (owner decides); then `npm run gen:api` in `web/` |
| `uv run alembic revision --autogenerate -m "…"` | New migration; a migration that drops data needs the owner |

## Rules of this folder

- REST and MCP call the same application service; a rule or permission is written once, in the service.
- Statements live in the module's `repository.py` only; the service never imports SQLAlchemy (but session
  types) and never builds a row. `python scripts/check.py` fails otherwise (ADR 0007).
- A route or tool authorizes before it reads a request body or touches storage.
- Files are stored and read only through `ctx.storage` (`StorageService`); only `RemoteGuard` calls the
  remote and only the S3 adapter imports `boto3` (`scripts/checks/storage_checks.py`). A remote failure never
  fails an upload: it is a result, and the file stays on the disk.
- Integration tests of storage use an S3 server in the process (moto, `tests/integration/storage_support.py`),
  never a real bucket.
- Stored text returned over MCP goes through `mcp/presenters.py` (origin wrapping); REST stays plain.
- Every route depends on `ActorDep` or `WebSessionDep` (web-session-only actions, plan 003 D10.7) or is listed as
  public in `tests/integration/test_security.py`; the OAuth endpoints are the MCP SDK's handlers, adapted by
  `mcp/oauth_provider.py`, which holds no rule.
- Every error states its cause and its fix (ADR 0014): `fix` is a required keyword of `AppError`; a reason used more
  than once is a `ProblemSpec` in the module's `problems.py` (codes unique, checked by `test_problem_catalogs.py`).
- Writes from agents take a `client_key`; re-check it after taking the project lock, and pass every repeat through
  `check_repeat` (`shared/repeated_key.py`, ADR 0030): only the same user with the same content gets the first result.
- A change to a schema in `schemas.py` or a tool signature is a contract change: update the snapshot in the
  same commit, additive only (CLAUDE.md rule 6).
