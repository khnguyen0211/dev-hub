# Architecture

The living description of how dev-hub is built. It describes the code as it is; designs that are not built
yet live in their plan. First full version: plan 001.

## Stack (ADR 0002)

| Layer | Choice |
|---|---|
| Database | PostgreSQL |
| Server | Python, FastAPI, SQLAlchemy 2 (async), Alembic, Pydantic; one service exposes REST and MCP |
| Web | React + Vite single-page app, TypeScript, TanStack Query, Radix primitives with the mockup's own CSS, Tailwind for tokens; API client generated from OpenAPI |
| Mail | One stateless service (`ctx.mail`) behind the port `MailSender`; Resend through `urllib` today, no SDK; another provider or a fallback chain is an adapter file (ADR 0023) |
| Client | Claude Code plugin (skill, MCP configuration, `devhub` CLI in Python, standard library only) distributed from this repository as a marketplace |
| Deploy | Docker Compose: postgres, server, Caddy (serves the web app, proxies `/api` and `/mcp`, TLS in production; with `DEVHUB_LANDING=on` it answers `/` with the static landing page when there is no session cookie, plan 011); production is one Akamai Linode; GitHub Actions checks every push (full checks, e2e) and, when `check` passes on `main` and the push changes what production runs, deploys it over a forced SSH command that runs the commit's own `scripts/prod/update.sh`, which starts the previous images again when a start fails without a schema change (ADR 0012, 0017, 0018, runbook `deploy/CLAUDE.md`); a daily cron job backs up and copies the backup, encrypted by restic, to R2, checked every day by a workflow (ADR 0019) |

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
| Modules | `server/app/modules/<name>/` (`models`, `repository`, `service`, `schemas`, `domain`) | `users` (users, web sessions, sign-in, admin), `devices` (a user's named devices, OAuth grants and tokens, revocation), `oauth` (client registration, authorization requests and codes, the connect page's use cases), `invitations` (invite, accept, decline, join from a link), `projects` (projects and their setting, roles of users, folders: `structure.py` decides whether a folder may be created, for a push and an explicit creation alike; `folders_service.py`; a live file is seen through an injected lookup, never an import of `files`), `files` (revisions, versions, reads, search; `push_rules.py`: the ordered rules a pushed file passes; a push creates its missing folders in its own transaction), `records` (no tables: the files of builds and runs, `RecordPolicy` per record, `RECORD_RULES`, `RecordIntake` stores and measures them, `RecordReader` slices text and refuses archives and binaries with the pull command), `builds`, `runs` (error counts, pulls; both use `records`, never each other), `activity`, `overview` (read model of one project), `storage` (where each blob is kept, remote-first with local fallback, background sync and cache: ADR 0008), `mail` (no tables: the mail service `ctx.mail`, ADR 0023) |
| Shared | `server/app/shared/` | Actor and permissions, errors (`AppError(cause, *, fix, problems)`) and the common problem catalog, names (`name_key`: NFC + casefold, the one comparison of names), content kind (`sniff`: text with its encoding, archive by signature, binary; from the first 8 KB, never the name), lines (`text.py`: the one rule that cuts and counts them), error lines (`error_lines.py`, the same rule as `web/src/lib/error-line.ts`, ADR 0027), paging, content wrapping, ports |
| Infrastructure | `server/app/infra/` | Database session, content-addressed blob store on the disk (`<data>/blobs/<workspace>/<sha[:2]>/<sha>`: staging, fallback, cache), S3-compatible object store (`object_store_s3.py`, the only user of `boto3`), clock, logging, text file reading, the mail adapters (`mail_resend.py`, the one provider call) and the provider table (`mail_senders.py`) |
| Composition | `server/app/main.py`, `services.py`, `config.py`, `cli.py` | App factory, service wiring and storage jobs in the lifespan, settings from `DEVHUB_*`, commands `create-owner` (creates an admin user), `storage check`, `storage verify` |
| Web | `web/src/` | Pages per feature, TanStack Query hooks on the generated client (`web/CLAUDE.md`) |
| Landing page | `web/landing.html`, `web/src/landing/` | A second entry of the same build: static, no React, no request to the API; colours, typefaces and brand from `web/src/styles/` (plan 011) |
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
| projects | `projects`, `project_members`, `folders` | One role per user and project (`owner`, `member`), at least one owner; `projects.push_creates_folders` (on by default) lets a push create folders; folders carry description (only an owner writes it, ADR 0026), allowed extensions, `path_key` (unique per project: names ignore letter case), `created_revision` (the push that made it), the deprecated open flag; deleting a project (a project owner on the web, name typed again, ADR 0010) cascades to every row of the project and keeps the blobs |
| files | `revisions`, `file_versions` | Every accepted push is one revision; a version points at a blob by SHA-256, with `path_key` and `kind` (text, archive, binary); text content and a search vector for text files (`file_search_vector`: a text with too many words is indexed by its first part); a delete is a tombstone version |
| builds | `builds`, `build_files` | Version unique per project; records the revision at publish time, commit, notes, pin; 1 to 20 files with plain names, each with `kind` and, for text, `line_count` (readable by lines) |
| runs | `runs`, `run_files`, `run_pulls` | Per-project number, never given twice (`projects.last_run_number`, ADR 0025), optional build, status, summary, environment, up to 100 files with `kind`, error line counts in text files only (`errors_counted`); which other devices pulled it |
| activity | `activity` | Every action and refusal with user, device, kind, summary, outcome |
| storage | `blobs` | One row per workspace and SHA-256: size, where the durable copy is (`local`, `remote`), whether a local copy exists, sync attempts, next try, last error |

## Errors (ADR 0014)

Every error states its cause and its fix. REST answers one envelope `{error: {code, message, cause, fix, details}}`;
`details.problems[]` holds one `{path, code, message, fix}` per path, name or field when a call has several
problems (a push, the files of a build or run, a form). MCP tools answer the same as text: `code: cause`, a `Fix:`
line, then one line per problem. Reasons used more than once are `ProblemSpec`s in catalogs (`shared/problems.py`
`COMMON`, `modules/<m>/problems.py`), with unique codes; `test_problem_catalogs.py` checks them. The top-level codes
(`invalid_input`, `push_refused`, `conflict`, …) are a contract; problem codes are additive.

## Lists and pages (plan 009)

A list never reads a file's text (`file_versions.text_content` and `search` are deferred and raise when read unasked) and needs the same number
of statements for 3 rows as for 30 (`test_statement_counts.py`); counts are counted by the database. The one exception is the list of projects,
which runs a few statements per project: people have a handful of them.

| List | How the next page is asked for | In the web |
|---|---|---|
| Runs, activity, files (tree) | `cursor` from the answer's `next_cursor` | Runs and activity: "Load older"; the tree loads up to 20,000 files and says when there are more |
| Builds, revisions (plain lists, so no cursor field) | `before` = the last version or number of the page | Builds: "Load older"; revisions up to 1,000 |

Over MCP an agent asks for less: `list_runs` with `detail: "brief"` (no files or details, `file_count` instead) and `run` for one run;
`list_builds` with `version` for one build and `before` for older ones. The defaults answer as they did before.

## Mail (ADR 0023, plan 008)

Any module sends mail through the process-wide `ctx.mail` (`modules/mail/service.py`, `MailService`): `await ctx.mail.send(MailMessage)` answers
`sent`, `failed` or `off` (no provider set). It only sends: it keeps no state, never raises, waits at most 5 seconds and logs the provider,
the HTTP status and a short error name, never an address, a link or a key. A failing provider therefore never fails or holds up the action that
asked for the mail; the web shows one toast. The caller builds a provider-neutral `MailMessage` in its own pure file
(`invitations/mail_content.py`), imports only `app.shared.ports`, and never a provider or `modules/mail` (`scripts/checks/mail_checks.py`).

| To add | You add | You do not edit |
|---|---|---|
| A use case that sends mail (verify account, reset password, a notification) | a pure message builder in its module and one `await self.ctx.mail.send(...)` | `MailService`, adapters, other modules |
| Another provider (Gmail through SMTP, SES) | `infra/mail_<name>.py` implementing `MailSender.send_message`, its settings, one line in `PROVIDERS` of `infra/mail_senders.py` | callers, `MailService` |
| A fallback chain A then B | a `MailSender` that wraps several (`infra/mail_fallback.py`), built by the factory when `DEVHUB_MAIL_PROVIDER` is a list | callers, `MailService` |

Today: `resend` (`infra/mail_resend.py`, `urllib` in a thread, no dependency), settings `DEVHUB_MAIL_PROVIDER`, `DEVHUB_MAIL_FROM`,
`DEVHUB_RESEND_API_KEY`, `DEVHUB_RESEND_API_URL`; set-up: `deploy/CLAUDE.md` "E-mail (Resend)". Empty provider = off, as before plan 008.

## Where a new rule goes

Decisions are ordered tuples of pure functions, each with a test; adding a case is a function, not an edit of a
service (plan 005 D1.1).

| To add | You add | You do not edit |
|---|---|---|
| A rule for a pushed file | a function in `files/push_rules.py` `PUSH_RULES`, its spec in `files/problems.py` | `plan_push`, `FilesService`, adapters |
| A rule over the whole push | a function in `PUSH_BATCH_RULES` | the same |
| A rule for creating a folder | a function in `FOLDER_RULES` (`projects/structure.py`) | push rules, the web dialog |
| A rule for the files of builds and runs | a function in `RECORD_RULES` (`records/domain.py`) | `BuildsService`, `RunsService` |
| A new kind of record | a `RecordPolicy` and a module using `RecordIntake` / `RecordReader` | `records` |
| A new content kind | a `ContentKind` member and a detector in `shared/content_kind.py`, a panel in `FileKindPanel` | every caller of `sniff()` |
| A new error reason | a `ProblemSpec` in the module's catalog | adapters, clients |
| A new tree in the web | a model adapter in `web/src/lib/tree-model.ts` | `components/ui/Tree.tsx` |

`scripts/checks/single_place_checks.py` holds each decision to its one file (for example only `Tree.tsx` renders
`role="tree"`, only `content_kind.py` sniffs).

Environments: development on the PC (Postgres in Docker, server and web on the host) and production on the VPS, no staging. Images are built only for
production and by the test stacks; their layers are ordered by how often they change, libraries before code (ADR 0034, `deploy/CLAUDE.md`).

Which code runs: the server image carries the git commit it was built from (`DEVHUB_COMMIT`); `GET /api/v1/meta`
answers it next to `server_version`, the web rail shows `0.3.0 · <commit>`, `devhub status` prints it, and
`start.sh` stops when the started server answers another commit (plan 005 FR-16). The server, the web and the image
tags carry one version number (`scripts/checks/version_checks.py`).

Idempotency: writes from agents take a `client_key`, unique per project and kind, re-checked under the project
lock; it repeats only the same call of the same user, anything else is refused (ADR 0030). Migrations: `server/migrations/` (Alembic, run at server start).
