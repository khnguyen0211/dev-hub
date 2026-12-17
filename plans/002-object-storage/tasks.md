# Plan 002: Remote object storage (R2 first, S3-compatible) with local fallback — Tasks

## 0. Conventions and stop points
Branch `plan/002-object-storage` (from `plan/001-mvp-context-exchange`; the owner merges 001 first). Commit per
task group with `/checkpoint`. Check per task: the command in the row, then `python scripts/check.py`; before
closing the plan `python scripts/check.py --full` and `python scripts/e2e.py --down`.

Stop points (ask the owner):
- Before T2 if D10.2 (runtime dependency) and D10.5 (test dependency) are not decided.
- Before T8 if the contract in D4 is not approved.
- Any wish to delete remote objects.
- Anything on the VPS (AC-9 is the owner's).

## 1. Tasks

| # | Task | Files | Design | Check | Status | Evidence |
|---|---|---|---|---|---|---|
| T1 | Architecture rules first: boto3/botocore only in `infra/object_store_s3.py`; `ObjectStore` methods only called in `modules/storage/remote_guard.py`; the local blob store only through `modules/storage/` and `main.py`; tests with pass and fail cases | `scripts/checks/storage_checks.py`, `scripts/checks/tests/test_storage_checks.py`, `scripts/checks/code_checks.py` | D2 | `python -m unittest discover -s scripts/checks/tests -t scripts` | [x] | 28 tests OK (5 new); `python scripts/check.py` GREEN with step "server storage boundaries (plan 002)" |
| T2 | Dependencies: `boto3==1.45.2` (runtime), `moto[server]` (dev, version looked up then), lock | `server/pyproject.toml`, `server/uv.lock` | D10.2, D10.5 | `uv sync`; `uv run python -c "import boto3"` | [ ] | |
| T3 | Settings and `.env.example` keys (D8); an invalid remote config becomes `down`, never a start failure; `SecretStr` keys | `server/app/config.py`, `.env.example`, `compose.yaml`, `server/tests/unit/test_storage_settings.py` | D8, D6 | unit: empty = disabled, R2 sample, `http://` refused as config error, secret not in `repr` | [ ] | |
| T4 | Port `ObjectStore` + `ObjectStoreError`; `BlobStorage` loses `path()`, gains `has`, `remove`, `put_from_file`; S3 adapter (sha256 metadata, multipart, abort on failure, head, get to file, probe, every exception mapped) | `server/app/shared/ports.py`, `server/app/infra/blob_storage.py`, `server/app/infra/object_store_s3.py`, `server/tests/integration/test_object_store_s3.py` | D2, D10.2, D10.6 | against moto: put/head/get, 100 MB multipart, wrong key → not retryable, server stopped → retryable, no exception other than `ObjectStoreError` escapes | [ ] | |
| T5 | `RemoteGuard`: deadline, up/down, backoff, probe, single catch boundary, structured log | `server/app/modules/storage/remote_guard.py`, `server/app/modules/storage/domain.py`, `server/tests/unit/test_remote_guard.py`, `server/tests/unit/test_storage_domain.py` | D2, D5, D7 | unit: every D7 failure kind returns a result and never raises | [ ] | |
| T6 | Storage module: model, migration with backfill and guarded downgrade, repository, `StorageService.store/local_path/read_head/status` | `server/app/modules/storage/models.py`, `server/app/modules/storage/repository.py`, `server/app/modules/storage/service.py`, `server/app/modules/storage/schemas.py`, `server/migrations/versions/` (new revision), `server/app/infra/models_registry.py`, `server/tests/unit/test_storage_service.py` | D2, D3, D5 | unit tests; `alembic upgrade head` and `downgrade -1` on the test database | [ ] | |
| T7 | Callers move to `ctx.storage` (files push, build publish, run push, every read); `storage_unavailable` in REST and MCP errors; fault-injection integration tests | `server/app/modules/files/service.py`, `server/app/modules/files/reads.py`, `server/app/modules/builds/service.py`, `server/app/modules/runs/service.py`, `server/app/shared/errors.py`, `server/app/api/errors.py`, `server/app/services.py`, `server/app/main.py`, `server/tests/integration/test_storage_remote.py` | D2, D4, D5, D7 | AC-1, AC-2, AC-4, AC-5; plan 001 suites green with no remote and with an unreachable remote | [ ] | |
| T8 | Background jobs: sync, probe, cache, under a supervisor in the lifespan; status endpoint `GET /api/v1/storage`; contract snapshot; log/answer scan | `server/app/modules/storage/background.py`, `server/app/api/routes/system.py`, `contracts/openapi.json`, `web/src/api/api-types.ts`, `server/tests/integration/test_storage_background.py` | D4, D5, D6 | AC-3, AC-7, AC-8 | [ ] | |
| T11 | `python -m app.cli storage verify [--deep]` against the configured remote; read only; non-zero exit on any problem | `server/app/cli.py`, `server/app/modules/storage/service.py`, `server/tests/integration/test_storage_verify.py` | D5 (S6) | AC-6 | [ ] | |
| T9 | Docs: architecture (storage module), security (bucket rules), deploy runbook (R2 setup, backups, switching provider with rclone and `storage verify`), server CLAUDE.md, ADR 0008 remote-first storage with local fallback | `docs/architecture.md`, `docs/security.md`, `deploy/CLAUDE.md`, `server/CLAUDE.md`, `docs/decisions/0008-remote-first-object-storage-with-local-fallback.md`, `docs/decisions/README.md` | D1, D6, D8 | `python scripts/check.py` | [ ] | |
| T10 | Verification: `check.py --full`; e2e with no remote and with an unreachable remote; reviewer subagent (uploads, migration, secrets) | `scripts/e2e.py` | D9 | `python scripts/e2e.py --down` twice | [ ] | |

## 2. Verification
- Automated: AC-1 to AC-8 by the tests of T4–T8; AC-2 also by e2e with an unreachable remote (T10).
- Agent, manual (AC-6): follow the switch runbook once between two moto buckets, with `storage verify` at the end.
- Owner, manual (AC-9): create the R2 bucket and token as in `deploy/CLAUDE.md`, fill the keys
  in `.env`, restart, push a file, see the object in the R2 dashboard and `GET /api/v1/storage` with
  `remote.state = "up"` and `waiting = 0`.

## 3. Decided during implementation
Owner, 2026-12-17, delegated the five decisions of requirements §9 to the agent; recorded there.

| # | Decision | Reason | Decided by |
|---|---|---|---|
| I1 | One bucket and one token for every environment; object keys `<DEVHUB_S3_KEY_PREFIX>/<DEVHUB_ENVIRONMENT>/<workspace>/<sha[0:2]>/<sha>`; `DEVHUB_ENVIRONMENT` is `prod` by default, `stg` from `scripts/stg/start.ps1`, `dev` from `scripts/dev/start.ps1`; e2e and tests never use the real remote (e2e forces `DEVHUB_STORAGE_REMOTE` empty or a closed port) | Owner: one key for all environments; a prefix keeps them apart at no cost | owner + agent |
| I2 | `StorageService` is process-wide (`ctx.storage`) and records each blob in its own short transaction, committed before the caller's version commit, instead of the caller's transaction (D3, D10.4) | A request must not hold a database connection while the next file uploads to the remote (`uploads.py` releases it on purpose); every referenced blob still has a row, because the row commits first; an unreferenced row is harmless | agent |
| I3 | Read order kept by file modification time (touched on read), not a `last_read_at` column | No database write on every read; the cache only needs an order | agent |
| I4 | The S3 adapter uploads parts one after another (64 MiB) and checks the deadline between parts, instead of the SDK transfer manager with 2 threads | A worker thread cannot be cancelled; checking the deadline between parts is what lets an upload stop; one stream is fast enough at the 2 MB/s floor | agent |
| I5 | `storage verify` checks the configured remote; for a switch it runs with the new keys in the environment (`docker compose run -e …`), not `--remote-env FILE` | No dotenv parser in the app; the same settings code reads the keys | agent |
| I6 | Settings keep the remote fields as plain strings and validate them in `modules/storage/remote_config.py`, so a wrong remote is a `down` state with `last_error = "config: <field>"`, never a start failure | pydantic would stop the server on an invalid field | agent |
| I8 | Storage rules in their own `scripts/checks/storage_checks.py` instead of `architecture_checks.py`; port methods named `put_object_file`, `head_object_info`, `get_object_file`, `probe_bucket` so a call is recognised by name | `architecture_checks.py` is near the size limit and covers layers; unique names make the check exact | agent |
| I7 | `cspell.json` at the repository root lists the project words (`devhub`, …) | Owner: IDE spell check flags `DEVHUB`; renaming 147 uses across contracts was not worth it for a working name | owner |

## 4. For a later plan
- Storage status in the web (with a mockup round).
- Presigned download URLs straight from the bucket for large builds.
- Blob garbage collection and retention, including unreferenced remote objects.
- Alert when the disk fills or files wait for the remote longer than a day.
