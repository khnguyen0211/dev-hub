# Plan 002: Remote object storage (R2 first, S3-compatible) with local fallback — Tech design

Read with requirements.md. Every section D<n> is covered by tasks in tasks.md.

## D1. Overview

The remote bucket is where files are kept. The VPS disk has two jobs: a short staging step (the file must be
hashed before its SHA-256 key is known) and the fallback when the remote fails. The request succeeds whether the
remote step succeeds or not; only "remote and disk both failed" is an error.

```
 upload ─▶ StorageService.store()
            1. stage: stream to /data/blobs/<ws>/<sha[:2]>/<sha> while hashing (LocalBlobStorage, as today)
            2. remote: RemoteGuard ─ down? ─────────────────────────────▶ skip  ─┐
                         └ put_file (deadline) → head (size + sha256) ─ ok ─┐     │ any failure
            3. record (same commit as the version):                         ▼     ▼
                 blobs.store = "r2-main", cached = true          blobs.store = "local", waiting
            4. answer success (same answer in both branches)
 background (asyncio tasks in the server process):
   sync   : store = "local" & remote up → put → verify → store = remote (local copy becomes cache)
   probe  : remote down → probe with backoff → up
   cache  : bytes over budget → drop least recently read copies of files stored remotely
 read ─▶ StorageService.local_path(): on disk → path · else fetch from blobs.store's bucket → sha256 check →
         cache → path · bucket unreachable → 503 storage_unavailable
```

## D2. Architecture and modules

| Part | Path | Owns |
|---|---|---|
| Storage module | `server/app/modules/storage/` | `models.py` (`blobs`), `repository.py` (every statement), `service.py` (`StorageService`: `store`, `local_path`, `read_head`, `status`), `background.py` (sync, move, probe, cache loops and their supervisor; Changed: no move job (D10.8), the probe runs inside the sync loop), `remote_guard.py` (deadline, up/down state, backoff, the single `try/except` boundary), `schemas.py` (status answer), `domain.py` (backoff, deadline, object key, cache choice; no I/O) |
| Object store port | `server/app/shared/ports.py` | `ObjectStore` protocol: `put_file(key, path, sha256, size)`, `head(key) -> ObjectInfo \| None`, `get_to_file(key, path)`, `probe()`; `ObjectStoreError(code, retryable)` |
| S3 adapter | `server/app/infra/object_store_s3.py` | The only file that imports `boto3`/`botocore`; any S3-compatible endpoint (R2, AWS S3, MinIO, B2); SDK calls in a worker thread; maps every exception to `ObjectStoreError`; aborts an unfinished multipart upload |
| Local store | `server/app/infra/blob_storage.py` | Unchanged staging write; adds `has`, `remove`, `put_from_file` (restore: temp file, sha256, atomic rename) |
| Wiring | `server/app/main.py`, `services.py`, `config.py` | Builds the remotes from settings; starts and stops the background loops in the lifespan |
| Callers | `modules/files`, `builds`, `runs` services | `await self.ctx.storage.store(...)` and `await self.ctx.storage.local_path(...)` instead of `ctx.blobs.put` / `ctx.blobs.path` |
| Route | `server/app/api/routes/system.py` | `GET /api/v1/storage` (owner) → `StorageService.status()` |

Error handling, the rule that answers the owner's point "handle error, exception thực sự tốt":
1. The adapter catches everything the SDK raises (`botocore` client and connection errors, timeouts, `OSError`,
   and any other `Exception`) and raises only `ObjectStoreError(code, retryable)`; the code is the provider's
   error code or the exception class name, never a URL, header or credential.
2. `RemoteGuard.run(op)` is the one place that calls the adapter: it applies the deadline, catches
   `ObjectStoreError` and any other `Exception` (a bug in the adapter must not fail an upload either), logs one
   structured line, updates up/down state, and returns a result instead of raising.
3. `StorageService.store()` only branches on that result; the remote branch cannot raise into the request.
4. Only local disk failures raise (`StorageFailed`, as today) — the one case where nothing could be stored.
5. Background loops run under a supervisor: an exception in a loop is logged and the loop restarts after 30 s;
   the server never stops because of storage.

Rules (each with its check):
- Only `app/infra/object_store_s3.py` imports `boto3`/`botocore`. **Enforced by:** new rule in
  `scripts/checks/architecture_checks.py` (T1, before the adapter exists).
- Only `modules/storage/remote_guard.py` calls an `ObjectStore` method. **Enforced by:** new rule in
  `architecture_checks.py` (T1): flags `.put_file(`, `.get_to_file(`, `.head(`, `.probe(` on a remote outside it.
- Modules other than `storage` never touch `ctx.blobs`; they go through `ctx.storage`, so no upload skips the
  record. **Enforced by:** new rule in `architecture_checks.py` (T1).
- The port has no synchronous `path()`; a read that may need the remote is `async`. **Enforced by:** mypy (the
  method is removed from the protocol).
- ADR 0007 layers for the new module. **Enforced by:** the existing architecture check.
- No upload answer depends on the remote. **Enforced by:** fault-injection integration tests (T7) for each
  failure kind in D7.

## D3. Data model

Migration `server/migrations/versions/<rev>_blobs.py` (additive: one new table; existing tables unchanged).

`blobs`
| Column | Type | Notes |
|---|---|---|
| `workspace_id` | uuid, FK workspaces, PK part | |
| `sha256` | char(64), PK part | |
| `size` | bigint, not null | |
| `store` | varchar(10), not null, check in (`local`, `remote`) | where the durable copy is; which bucket "remote" means is configuration, so switching provider changes no row |
| `cached` | bool, not null | a local copy exists (always true when `store = 'local'`) |
| `sync_attempts` | int, not null, default 0 | failed tries to reach the current remote, in a row |
| `next_sync_at` | timestamptz, null | set while `store = 'local'` and a remote is configured; the sync job picks by it |
| `last_error` | varchar(200), null | provider error code and short text; never a credential or a URL |
| `created_at` | timestamptz, not null | |
| `last_read_at` | timestamptz, null | updated at most once an hour per blob (cache order) |

Indexes: `blobs (store, next_sync_at)` for the jobs; `blobs (cached, last_read_at)` for the cache.
Backfill: every SHA-256 in `file_versions`, `build_files`, `run_files` (workspace via `projects`), `store =
'local'`, `cached = true`, `next_sync_at = now()`, `on conflict do nothing`. The hub is not in production; this
only keeps dev and staging data readable, and the sync job then pushes it like any fallback file.
`downgrade()` drops the table; files on disk are untouched (files kept only remotely would then be unreadable:
the downgrade is refused while any `store = 'remote'` row exists).

## D4. Contracts

Additive only; MCP tools unchanged; `contracts/openapi.json` gains the endpoint and its schema.

`GET /api/v1/storage` — the owner (web session, or a token of an owner machine); a member machine → 403.
```json
{
  "local": { "files": 12, "bytes": 5368709120, "free_bytes": 32212254720,
             "cache_bytes": 4294967296, "cache_max_bytes": 21474836480 },
  "remote": { "name": "r2-main", "kind": "s3", "state": "up",
              "stored": 1200, "waiting": 0, "last_success_at": "2026-12-17T10:00:00Z", "last_error": null },
}
```
`remote.state`: `disabled` (no remote configured), `up`, `down` (3 failures in a row; probing). `waiting` =
files with `store = 'local'`; `stored` = files with `store = 'remote'`; `name` is the configured label.

New error on reads of stored content (REST downloads and line reads, MCP read tools): HTTP 503, code
`storage_unavailable`, message "This file is kept in remote storage, which cannot be reached now; nothing is
lost. Try again in a few minutes." Raised only when the file is not on the disk and its bucket is unreachable.

## D5. Flows

S1 store (inside the service's existing `write()` closure, before commit):
1. `LocalBlobStorage.put()` streams to the staging path while hashing and enforcing the size limit (as today).
2. If a remote is configured: `RemoteGuard.run(put_file(key, path, sha, size))` with deadline `30 s + size /
   (MIN_UPLOAD_MBPS × 1 MiB/s)`, then `head(key)`: size equal and metadata `sha256` equal → `ok`.
3. `ok` → `insert blobs (store = remote, cached = true)`; anything else → `insert blobs (store = 'local',
   cached = true, next_sync_at = now() + backoff(1), last_error)`. `on conflict do nothing` (same content
   already recorded); a recorded `store = 'local'` row is upgraded when this upload reached the remote.
4. Commit with the version / build file / run file. If the commit fails after a remote upload, the object stays
   in the bucket unreferenced: harmless (same key, same bytes on a retry; GC is out of scope).

S2/S3 fallback: `RemoteGuard` returns `failed(code)` for an `ObjectStoreError`, a deadline, a verify mismatch, or
any other exception; it logs `storage.remote_failed` with store, operation, code, size; 3 in a row → `down`.
While `down`, step 2 returns `skipped` at once.

Sync job (every 10 s while up): `select … where store = 'local' and next_sync_at <= now() order by created_at
limit 10 for update skip locked`, set `next_sync_at = now() + 15 min` (lease), commit; upload each outside a
transaction via `RemoteGuard`; success → `store = remote, sync_attempts = 0, next_sync_at = null`; failure →
`sync_attempts += 1, next_sync_at = now() + backoff`. Backoff: 30 s × 2ⁿ, cap 1 h, ±20 % jitter.

Probe (while down): `probe()` (a HEAD on the bucket) at 30 s, 60 s … 10 min; success → `up`.

S4 read: `local_path()` → `cached` and file present → path (and `last_read_at` once an hour). Else fetch from
the remote into `/data/tmp/.restore-*` while hashing → match →
atomic rename into the blob path, `cached = true` → path. A per-blob `asyncio.Lock` makes a second reader wait
instead of downloading twice. Mismatch → temp file removed, error logged, 503.

S5: bucket unreachable (or `down`) and no local copy → `StorageUnavailable` (503) at once.

S6 switch (runbook, no app code path): `rclone copy -M old: new:` (metadata, including `sha256`, kept) →
`python -m app.cli storage verify --remote-env new.env` (for each `store = 'remote'` row: `head` on the new
bucket, size and `sha256` metadata equal; `--deep` downloads to a temp file and hashes) → new keys in `.env`,
restart → a last `rclone copy` for objects written between the first copy and the restart → `storage verify`
again. rclone's own check is not trusted alone: for multipart objects on R2 it compares sizes only.

Cache (every 10 min): when cache bytes exceed `CACHE_MAX_GB`, remove the least recently read local copies of
rows with `store` ≠ `local` until under 90 % of the budget; `cached = false` is committed before the file is
removed (a crash between leaves an extra file, found and kept on the next read).

## D6. Security impact

| Threat (`docs/security.md`) | Control here |
|---|---|
| Secrets in logs | Credentials only from env (`SecretStr`); botocore loggers at WARNING; `last_error` and log lines carry the provider code and a 200-char message with URLs removed; a test scans logs and answers for the fake key |
| Data leak across workspaces | Object keys include the workspace id; reads go through callers that already scoped the workspace; status shows counts only |
| Confidential data off the VPS | Private bucket (no public access, no public R2 dev URL); `https://` endpoints only (settings validation); keys carry no file names; R2 and S3 encrypt at rest; recommended R2 token: "Object Read & Write" on this one bucket only (D8) |
| Oversized or malicious upload | Unchanged: limits and checks run during staging; the remote gets only accepted files |
| Supply chain | One runtime dependency (D10.2) and one dev dependency (D10.5), pinned, in the lock |
| Stolen bucket credentials | Scoped token; rotation = change env and restart; credentials never written to disk by the hub |

Retention: nothing is deleted remotely. Backups: with a remote, the files' off-site copy is the bucket;
`scripts/prod/backup.sh` keeps taking the database and the disk (fallback files); documented in
`deploy/CLAUDE.md`.

## D7. Failure behaviour

| Failure | Upload answer | Data | Recovery |
|---|---|---|---|
| Remote unreachable / DNS / TLS error | Success (local) | Waiting for remote | Sync job when up |
| Remote slow (deadline) | Success (local), multipart aborted | Waiting | Sync job |
| Wrong credentials, no bucket, access denied | Success (local) | Waiting; status shows the code | Fix env, restart |
| Rate limited / 5xx from the provider | Success (local) | Waiting | Sync job, backoff |
| Verify mismatch after upload | Success (local) | Waiting; error logged | Sync job uploads again |
| Unexpected exception in adapter or guard | Success (local) | Waiting; error logged with stack | Sync job; bug fixed later |
| Server killed during the remote step | That request fails (as any killed request) | A file on disk with no `blobs` row and no version pointing at it | The client retries with the same `client_key`; the same content is found on disk and stored again |
| Server killed during sync | None | Row stays `local` (lease expires) | Redone |
| Local disk full | `storage_failed` (as today) | Nothing stored | Free space; cache eviction helps |
| Database down | Fails as today | — | — |
| Background loop crashes | None | Waits | Supervisor restarts it after 30 s |

## D8. Configuration and deploy

New settings (`server/app/config.py`, prefix `DEVHUB_`), added to `.env.example` with empty values:

```dotenv
# ---- Remote object storage (plan 002). Empty DEVHUB_STORAGE_REMOTE = files stay on the VPS only. ----
DEVHUB_STORAGE_REMOTE=                 # "s3" = any S3-compatible service (Cloudflare R2, AWS S3, MinIO, B2)
DEVHUB_STORAGE_REMOTE_NAME=r2-main     # a label; change it when you switch to another bucket or provider
DEVHUB_S3_ENDPOINT_URL=                # R2: https://<ACCOUNT_ID>.r2.cloudflarestorage.com · AWS: leave empty
DEVHUB_S3_REGION=auto                  # R2: auto · AWS: the bucket's region, for example ap-southeast-1
DEVHUB_S3_BUCKET=
DEVHUB_S3_ACCESS_KEY_ID=
DEVHUB_S3_SECRET_ACCESS_KEY=
DEVHUB_S3_KEY_PREFIX=devhub            # objects: <prefix>/<workspace>/<sha[0:2]>/<sha>
# Tuning (defaults are fine)
DEVHUB_STORAGE_CACHE_MAX_GB=20         # local copies of remote files; fallback files are never evicted
DEVHUB_STORAGE_MIN_UPLOAD_MBPS=2       # an upload slower than this falls back to local
```

| Setting | Type | Default | Required |
|---|---|---|---|
| `STORAGE_REMOTE` | `""` or `"s3"` | `""` | no |
| `STORAGE_REMOTE_NAME` | `[a-z0-9-]{1,40}`, not `local` | `r2-main` | when remote set |
| `S3_ENDPOINT_URL` | https URL, empty for AWS | empty | R2: yes |
| `S3_REGION` | str | `auto` | when remote set |
| `S3_BUCKET`, `S3_ACCESS_KEY_ID`, `S3_SECRET_ACCESS_KEY` | str / SecretStr | — | when remote set |
| `S3_KEY_PREFIX` | str | `devhub` | no |
| `STORAGE_CACHE_MAX_GB` | int ≥ 1 | 20 | no |
| `STORAGE_MIN_UPLOAD_MBPS` | number > 0 | 2 | no |

An invalid remote configuration never stops the server: it is reported as `remote.state = "down"` with
`last_error = "config: <field>"`, and uploads go to local. `compose.yaml` passes the variables to `server`; no
new container or volume. R2 setup for the owner in `deploy/CLAUDE.md`: create the bucket, an API token "Object
Read & Write" limited to it, then copy the endpoint, key id and secret into `.env`. No lifecycle rule is needed:
R2 buckets abort incomplete multipart uploads after 7 days by default, and the adapter aborts its own failed
uploads at once. The switch runbook (S6) also goes there.

## D9. Testing strategy

- Unit `server/tests/unit/test_storage_domain.py`: backoff and jitter bounds, deadline, object key, cache choice.
- Unit `server/tests/unit/test_remote_guard.py`: every failure kind of D7 (fake store raising
  `ObjectStoreError`, `TimeoutError`, `RuntimeError`, hanging past the deadline, wrong head) returns a result,
  never raises; 3 failures → down; skipped while down; probe success → up.
- Unit `server/tests/unit/test_storage_service.py`: store → remote / local branches with the same answer;
  `local_path` on disk, restore, mismatch, unreachable.
- Integration `server/tests/integration/test_storage_remote.py` (Postgres + moto S3 server in process):
  AC-1, AC-2 (stop the server, make it hang, return 500/503, wrong key), AC-3, AC-4, AC-5, AC-7, AC-8;
  `storage verify` against a second moto bucket with a missing, a resized and a re-hashed object (AC-6);
  push latency with the remote down stays within 10 % of no remote.
- Integration: plan 001 suites run unchanged with no remote, and once with an unreachable remote.
- Contract: the existing snapshot test covers the new endpoint.
- E2E: `scripts/e2e.py` S1–S12 with no remote and with `DEVHUB_STORAGE_REMOTE=s3` at a closed port (AC-2).
- Scenario evals: not applicable (no MCP tool changes; the read error is covered by tests).

## D10. Decisions

- D10.1 **Remote-first with local fallback.** The remote is where files are kept; the upload request writes to
  it after staging and falls back to the disk on any failure; a sync job pushes fallback files later.
  Alternative considered: local-first with background replication (first draft; no request waits on the
  remote, but the VPS keeps every file and the bucket is only a copy). Reason: the owner wants the bucket as the
  store and the disk as the fallback ("phải lưu vào external trước, nếu bị lỗi thì mới fallback lưu vào ổ
  đĩa"); the deadline and the down state keep a bad remote from slowing uploads. `Decided by: owner`.
- D10.2 **S3 adapter on `boto3==1.45.2`** (PyPI, looked up 2026-12-17), calls in `asyncio.to_thread`,
  multipart via its transfer manager with uniform 64 MiB parts (R2 requires equal part sizes, at least 5 MiB,
  at most 4.995 GiB) and 2 parts in parallel (a community report says R2 limits parallel parts per upload;
  conservative until measured), botocore retries `standard` with 2 attempts (our deadline and sync job do the
  rest), connect timeout 5 s. `request_checksum_calculation` and `response_checksum_validation` set to
  `when_required`: boto3 ≥ 1.36 sends integrity checksums by default and AWS documents `when_required` for
  S3-compatible services that do not support them (researched 2026-12-17). Our own SHA-256 (D10.6) does the
  integrity check. Alternatives: `aioboto3==15.5.0` (async, trails botocore), `obstore==0.12.1` (Rust core,
  younger). Reason: the most used client; one adapter for R2, S3, MinIO, B2. `Decided by: owner` (pending,
  new runtime dependency).
- D10.3 **One port, many providers**: `ObjectStore`; a non-S3 provider is one adapter file and one
  `STORAGE_REMOTE` value. `Decided by: agent`.
- D10.4 **Location in Postgres** (`blobs.store`) in the same commit as the version, so "accepted ⇒ stored
  somewhere known" is exact; `SKIP LOCKED` lets a second server process share the jobs. `Decided by: agent`.
- D10.5 **Tests on `moto[server]`** (dev dependency; S3 server in process; stop, hang and error injection).
  Alternative: a MinIO container (heavier; image licensing changed in 2025). `Decided by: owner` (pending).
- D10.6 **Integrity by our SHA-256**, stored as object metadata and checked after every upload and on every
  restore. `Decided by: agent`.
- D10.7 **Local cache** of remote files, 20 GB by default (Changed: 10 GB, requirements §9 — the VPS disk size is unknown), least recently read first, so log slicing and repeat
  pulls do not download each time, and recent files stay readable during an R2 outage (the 21 March 2025
  incident failed 35 % of R2 reads). `Decided by: owner` (pending, the default).
- D10.8 **Switching provider with rclone and `storage verify`**, not an in-app move job. Alternative: a job that
  reads a "previous remote" and moves files (first draft): a second code path that runs only during a switch,
  with its own keys and states. Reason: rclone is the standard bucket-to-bucket tool for R2 and S3; the app
  adds only the check rclone lacks (SHA-256 against what the app recorded). `Decided by: owner` (pending).

## D11. Risks and open points

- Upload time now includes the remote upload (a 2 GB build at 20 MB/s adds about 100 s). The deadline bounds
  it; an owner who prefers fast uploads can raise `STORAGE_MIN_UPLOAD_MBPS` to fall back sooner.
- R2 S3-compatibility gaps (checksums, multipart, parallel parts): the D10.2 settings follow what is
  documented and reported; AC-9 against the owner's bucket confirms them.
- R2 outages happen (6 February 2025, about 1 h of failed operations; 21 March 2025, 1 h 7 min of failed
  writes and 35 % failed reads): writes fall back to local by design; reads of files not in the cache answer
  503 for the duration.
- A long outage with big builds fills the disk with fallback files: `local.free_bytes` and `remote.waiting` in
  status; an alert is a later plan.
- Unreferenced objects after a failed commit cost bucket space until GC exists (backlog).
