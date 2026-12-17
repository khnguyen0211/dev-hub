# Plan 002: Remote object storage (R2 first, S3-compatible), local-first — Tasks

## 0. Conventions and stop points
Branch `plan/002-object-storage` (from `plan/001-mvp-context-exchange`; the owner merges 001 first). Commit per
task group with `/checkpoint`. Check per task: the command in the row, then `python scripts/check.py`; before
closing the plan `python scripts/check.py --full` and `python scripts/e2e.py --down`.

Stop points (ask the owner):
- Before T2 if the owner has not decided D10.2 (runtime dependency) and D10.5 (test dependency).
- Before T7 if the contract in D4 is not approved.
- Any wish to delete remote objects, or to make eviction the default.
- Anything on the VPS (AC-9 is the owner's).

## 1. Tasks

| # | Task | Files | Design | Check | Status | Evidence |
|---|---|---|---|---|---|---|
| T1 | Architecture rules first: only `infra/object_store_s3.py` imports boto3/botocore; no `ctx.blobs` outside `modules/storage/`; tests for both rules (pass and fail cases) | `scripts/checks/architecture_checks.py`, `scripts/checks/tests/test_architecture_checks.py` | D2 | `python -m unittest discover -s scripts/checks/tests -t scripts` | [ ] | |
| T2 | Dependencies: `boto3==1.45.2` (runtime), `moto[server]` (dev, version looked up at the time), lock updated | `server/pyproject.toml`, `server/uv.lock` | D10.2, D10.5 | `uv sync`, `uv run python -c "import boto3"` | [ ] | |
| T3 | Settings and `.env.example` keys (D8), validation that never stops the server, `SecretStr` for keys | `server/app/config.py`, `.env.example`, `compose.yaml`, `server/tests/unit/test_storage_settings.py` | D8, D6 | unit tests: empty = disabled, R2 sample, http endpoint refused as config error, secret not in `repr` | [ ] | |
| T4 | Port `ObjectStore` + `ObjectStoreError`; `BlobStorage` loses `path()`, gains `has`, `put_from_file`, `remove_verified`; S3 adapter (put with sha256 metadata, multipart, head, get to file, probe, error codes mapped to retryable or not) | `server/app/shared/ports.py`, `server/app/infra/blob_storage.py`, `server/app/infra/object_store_s3.py`, `server/tests/integration/test_object_store_s3.py` | D2, D10.2, D10.6 | adapter tests against moto: put/head/get, 100 MB multipart, wrong key → non-retryable, server stopped → retryable | [ ] | |
| T5 | Storage module: models, migration with backfill, repository, domain (backoff, key, eviction rule), `StorageService.store/local_path/read_head/status` | `server/app/modules/storage/models.py`, `repository.py`, `domain.py`, `service.py`, `schemas.py`, `server/migrations/versions/` (new revision), `server/app/infra/models_registry.py`, `server/tests/unit/test_storage_domain.py`, `server/tests/unit/test_storage_service.py` | D2, D3, D5 | unit tests; `alembic upgrade head` and `downgrade -1` on the test database; backfill test with plan 001 data | [ ] | |
| T6 | Callers move to `ctx.storage`: files push, build publish, run push (`store` inside `write()`), every read (`await local_path`), `storage_unavailable` error mapped in REST and MCP | `server/app/modules/files/service.py`, `server/app/modules/files/reads.py`, `server/app/modules/builds/service.py`, `server/app/modules/runs/service.py`, `server/app/shared/errors.py`, `server/app/api/errors.py`, `server/app/services.py`, `server/app/main.py` | D2, D4, D5 | plan 001 integration suites unchanged and green; architecture check green | [ ] | |
| T7 | Replicator: claim with SKIP LOCKED and lease, upload, verify, backoff, down state and probe, enqueue for the current remote at start, source from previous remote, eviction pass, supervisor in the lifespan, startup sweep of `.restore-*` | `server/app/modules/storage/replicator.py`, `server/app/main.py`, `server/tests/integration/test_storage_replication.py` | D5, D7 | AC-1, AC-2, AC-3, AC-4, AC-5, AC-6 tests | [ ] | |
| T8 | Status endpoint `GET /api/v1/storage` (owner), contract snapshot, `/api/ready` independent of the remote, log/answer scan for the fake secret | `server/app/api/routes/system.py`, `contracts/openapi.json`, `web/src/api/api-types.ts`, `server/tests/integration/test_storage_status.py` | D4, D6, D2 | AC-7, AC-8; `/api/ready` < 1 s with a hanging remote | [ ] | |
| T9 | Docs: architecture (storage module, tiers), security (bucket rules), deploy runbook (R2 setup for the owner, backups with a remote, switching provider), server CLAUDE.md map, ADR 0008 for local-first storage | `docs/architecture.md`, `docs/security.md`, `deploy/CLAUDE.md`, `server/CLAUDE.md`, `docs/decisions/0008-local-first-object-storage.md`, `docs/decisions/README.md` | D1, D6, D8 | `python scripts/check.py` (decisions index, sizes) | [ ] | |
| T10 | Verification: `check.py --full`; e2e with no remote; e2e with an unreachable remote; reviewer subagent (uploads, migrations, secrets) | `scripts/e2e.py` | D9 | `python scripts/e2e.py --down` twice (second with `DEVHUB_STORAGE_REMOTE=s3` and a closed port) | [ ] | |

## 2. Verification
- Automated: AC-1 to AC-8 by the tests in T4–T8; AC-2 also by e2e with an unreachable remote (T10).
- Owner, manual (AC-9): create the R2 bucket and token as in `deploy/CLAUDE.md`, fill the keys in `.env` on the
  VPS, restart with `scripts/prod/start.sh`, open `GET /api/v1/storage`: `remote.state = "ok"`, `pending`
  drops to 0; spot-check one object in the R2 dashboard.

## 3. Decided during implementation
Nothing yet.

## 4. For a later plan
- Storage status in the web (Overview or Projects), with a mockup round.
- Presigned download URLs straight from the bucket for large builds.
- Blob garbage collection and retention (backlog item of phase 1), including remote deletes.
- Alert when the disk fills or copies stay pending for more than a day.
