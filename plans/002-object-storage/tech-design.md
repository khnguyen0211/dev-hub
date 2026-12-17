# Plan 002: Remote object storage (R2 first, S3-compatible), local-first — Tech design

Read with requirements.md. Every section D<n> is covered by tasks in tasks.md.

## D1. Overview

The VPS disk stays the **landing zone**: every upload is written there first, exactly as today, and the
request ends when the database commit ends. A remote bucket is a **second tier**, filled afterwards by a
replicator that runs in the server process. Because the normal path never touches the remote, "the remote is
down" is not a fallback branch that rarely runs: it is the same path as always, with copies waiting longer.

```
 push / publish / run ──▶ StorageService.store()                      (request, unchanged speed)
                            ├─ LocalBlobStorage.put()   disk: /data/blobs/<ws>/<sha[:2]>/<sha>
                            └─ repo: blobs row + blob_copies row (pending)   ── same commit as the version
                                                         │
                         Replicator (asyncio task)  ◀────┘ poll pending, SKIP LOCKED
                            ├─ ObjectStore.put_file()   R2 / S3 / any S3-compatible (one adapter)
                            ├─ ObjectStore.head()       verify size + sha256 metadata → copy "stored"
                            └─ eviction (opt-in)        delete local file only if copy verified now
 read (download, log slice, scan) ──▶ StorageService.local_path()
                            ├─ on disk → path (as today, + last_read_at once a day)
                            └─ not on disk → fetch from current remote, else previous remote,
                                             sha256 check, move into place → path;  none → 503
```

What it reuses: `LocalBlobStorage` (unchanged write path), the `BlobStorage` port idea in
`app/shared/ports.py`, `write_or_conflict` transactions, the error mapping in `app/api/errors.py`.

## D2. Architecture and modules

| Part | Path | Owns |
|---|---|---|
| Storage module | `server/app/modules/storage/` | `models.py` (`blobs`, `blob_copies`), `repository.py` (every statement), `service.py` (`StorageService`: `store`, `local_path`, `read_head`, `status`), `replicator.py` (the background loop: copy, verify, evict, enqueue), `schemas.py` (status answer), `domain.py` (backoff, eviction rule, object key; no I/O) |
| Object store port | `server/app/shared/ports.py` | `ObjectStore` protocol: `put_file(key, path, sha256, size)`, `head(key) -> ObjectInfo \| None`, `get_to_file(key, path)`, `probe()`; plus `ObjectStoreError(code, retryable)` |
| S3 adapter | `server/app/infra/object_store_s3.py` | The only file that imports `boto3`; any S3-compatible endpoint (R2, AWS S3, MinIO, Backblaze B2); runs SDK calls in a worker thread |
| Local store | `server/app/infra/blob_storage.py` | Unchanged write path; adds `has`, `remove_verified` (eviction), `put_from_file` (restore: temp file, sha256, atomic rename) |
| Wiring | `server/app/main.py`, `services.py`, `config.py` | Builds the remote(s) from settings, starts and stops the replicator in the lifespan |
| Callers | `modules/files`, `builds`, `runs` services | Call `self.ctx.storage.store(...)` and `await self.ctx.storage.local_path(...)` instead of `ctx.blobs.put` and `ctx.blobs.path` |
| Route | `server/app/api/routes/system.py` | `GET /api/v1/storage` (owner) → `StorageService.status()` |

Rules (each with its check):
- Only `app/infra/object_store_s3.py` imports `boto3`/`botocore`. **Enforced by:** a new rule in
  `scripts/checks/architecture_checks.py` (task T1, before the adapter exists).
- Modules other than `storage` never touch `ctx.blobs`; they go through `ctx.storage`, so no upload can skip
  the tracking row. **Enforced by:** a new rule in `architecture_checks.py` (T1) that flags `ctx.blobs` /
  `self.ctx.blobs` outside `modules/storage/`.
- The port has no synchronous `path()`: a read that may need the remote is `async`. **Enforced by:** mypy (the
  method is removed from the protocol) and `tests/unit/test_storage_service.py`.
- ADR 0007 layers for the new module (repository, service, no SQL in the replicator). **Enforced by:** the
  existing architecture check (the replicator is a module file, so it may not call the session).
- `/api/ready` never calls the remote. **Enforced by:** an integration test that answers `/api/ready` with the
  remote stubbed to hang (T8).

## D3. Data model

Migration `server/migrations/versions/<rev>_blobs_and_copies.py` (additive: two new tables, a backfill, no
change to existing tables).

`blobs`
| Column | Type | Notes |
|---|---|---|
| `workspace_id` | uuid, FK workspaces, PK part | |
| `sha256` | char(64), PK part | |
| `size` | bigint, not null | |
| `on_disk` | bool, not null, default true | false after eviction; true again after a restore |
| `created_at` | timestamptz, not null | |
| `last_read_at` | timestamptz, null | updated at most once a day per blob (eviction age) |

`blob_copies`
| Column | Type | Notes |
|---|---|---|
| `workspace_id`, `sha256` | PK part, FK → `blobs` | |
| `store` | varchar(40), PK part | the remote's name, `DEVHUB_STORAGE_REMOTE_NAME` (for example `r2-main`) |
| `state` | varchar(10), check in (`pending`, `stored`, `failed`) | `failed` = verify mismatch; it is re-queued as `pending` when a local source exists |
| `attempts` | int, not null, default 0 | failures in a row |
| `next_attempt_at` | timestamptz, not null | backoff |
| `last_error` | varchar(200), null | provider error code and short text; never a credential or URL with a signature |
| `stored_at`, `verified_at` | timestamptz, null | |

Indexes: `blob_copies (store, state, next_attempt_at)`; `blobs (workspace_id, on_disk, last_read_at)`.

Backfill (in the migration, SQL only; the workspace comes from `projects.workspace_id`): `insert into blobs
(workspace_id, sha256, size, on_disk, created_at) select distinct p.workspace_id, x.sha256, x.size, true, now()`
from `file_versions x join projects p on p.id = x.project_id where x.sha256 is not null`, from `build_files x
join builds b on b.id = x.build_id join projects p on p.id = b.project_id`, and from `run_files x join runs r on
r.id = x.run_id join projects p on p.id = r.project_id`, each `on conflict do nothing`. A row whose file is
missing on disk stays `on_disk = true`; the replicator's upload then fails with "source missing", marks the copy
`failed` and logs an error (a pre-existing loss is reported, never hidden). Copy
rows are created by the replicator at start (FR-8), not by the migration, so a hub with no remote stays as
today. `downgrade()` drops both tables (the files on disk are untouched).

## D4. Contracts

Additive only; MCP tools unchanged; snapshot `contracts/openapi.json` gains the endpoint and the schema.

`GET /api/v1/storage` — the owner (web session, or a token of an owner machine); a member machine → 403 `forbidden`.
```json
{
  "local": { "files": 1234, "bytes": 5368709120, "free_bytes": 32212254720, "keep_days": null },
  "remote": {
    "name": "r2-main", "kind": "s3", "state": "ok",          // ok | degraded | down | disabled
    "pending": 0, "failed": 0, "stored": 1234,
    "last_success_at": "2026-12-17T10:00:00Z", "last_error": null
  },
  "previous_remote": null                                    // same shape without counts, or null
}
```
`state`: `disabled` (no remote configured), `ok` (last call succeeded), `degraded` (some copies failing, last
probe succeeded), `down` (5 failures in a row; probing). Counts are for the current remote.

New error on every read of stored content (REST downloads, file/run line reads, MCP read tools): HTTP 503,
code `storage_unavailable`, message "This file is kept in remote storage, which cannot be reached now; nothing
is lost. Try again in a few minutes." Raised only when the file is not on the disk and no remote can serve it.
Added to the error table in `app/api/errors.py` and to the MCP error mapping.

## D5. Flows

S1 store: route authorizes → streams to `LocalBlobStorage.put` (as today) → service calls
`storage.store()` inside the existing `write()` closure: `insert blobs … on conflict do nothing`, `insert
blob_copies (pending) … on conflict do nothing` when a remote is configured → commit with the version.
Replicator: `select … where store = :current and state = 'pending' and next_attempt_at <= now() order by
next_attempt_at limit 10 for update skip locked` → commit the claim by setting `next_attempt_at = now() +
lease (15 min)` → upload outside any transaction → `head` → `update state = 'stored', verified_at`.

S2 remote down: upload raises `ObjectStoreError(retryable=True)` → `attempts += 1`, `next_attempt_at = now()
+ backoff(attempts)` (30 s × 2ⁿ, cap 1 h, ±20 % jitter), `last_error` set. 5 in a row → in-memory state
`down`; the loop then probes once per backoff step and resumes copying on the first success.

S3 restore: `local_path()` → `blobs.on_disk` false → for each remote (current, previous): `get_to_file` into
`/data/tmp/.restore-*` while hashing → hash and size match → atomic rename into the blob path → `on_disk =
true` → path. A concurrent second read waits on a per-blob `asyncio.Lock` instead of downloading twice.

S4: no remote serves → `StorageUnavailable` (503). While the remote is `down` the restore fails fast (no
network wait) and says so.

S5 switch: start with `DEVHUB_STORAGE_REMOTE_NAME=s3-main` and the previous keys → enqueue: `insert into
blob_copies select … from blobs where not exists (copy for s3-main)` in batches of 1000 → replicator source:
disk if `on_disk`, else download from the previous remote to a temp file first (verified), upload, delete the
temp file. Copies for `r2-main` stay as history; the previous remote stays readable until removed from env.

S6 bad credentials: the first call returns a non-retryable code (`InvalidAccessKeyId`, `AccessDenied`,
`NoSuchBucket`) → state `down`, `last_error` = the code; backoff continues so a fixed `.env` plus restart, or a
fixed bucket policy, recovers without action.

Eviction (S3, opt-in): once an hour, batches of 100 from `blobs where on_disk and greatest(created_at,
last_read_at) < now() - keep_days` with a `stored` copy on the current remote → `head` again (size + sha256
metadata) → only on a match: `on_disk = false` committed first, then the file removed. A crash between the two
leaves a file on disk marked off disk: the next read finds it and sets `on_disk = true` again (no loss).

## D6. Security impact

| Threat (`docs/security.md`) | Control here |
|---|---|
| Secrets in logs | Credentials only from env (`SecretStr` in settings); botocore logger at WARNING; `last_error` keeps the provider code and a 200-char message with URLs removed; a test scans logs and answers for the fake key |
| Data leak across workspaces | Object keys include the workspace id; every `StorageService` read goes through callers that already scoped the workspace; the status endpoint shows counts only |
| Confidential data off the VPS | Bucket private (no public access, no public dev URL on R2); TLS endpoint only (`https://` required by settings validation); object keys carry no file names; R2 and S3 encrypt at rest; recommended R2 token: "Object Read & Write" on this one bucket only (D8) |
| Oversized or malicious upload | Unchanged: limits and checks run before `store()`; the remote gets only accepted files |
| Supply chain | One new runtime dependency (D10.2), pinned with its lock; dev dependency for tests (D10.5) |
| Stolen bucket credentials | Scoped token, rotation by changing env and restarting; nothing is cached on disk |

Data retention: nothing is deleted remotely in this plan. Backups: with a remote, the off-site copy of files is
the bucket; `scripts/prod/backup.sh` still takes the database and the disk (documented in `deploy/CLAUDE.md`).

## D7. Failure behaviour

| Failure | Effect on requests | Effect on data | Recovery |
|---|---|---|---|
| Remote down, slow or rate-limited | None (no request waits on it) | Copies pending | Automatic, backoff |
| Wrong credentials / bucket | None | Copies pending | Fix env, restart |
| Server killed during an upload to the remote | None | Copy stays pending (lease expires in 15 min) | Redone |
| Server killed during a restore | That read fails | Temp file left in `/data/tmp` | Removed by the startup sweep of `.restore-*` older than 1 h |
| Corrupted remote object | Restore tries the next remote, else 503 | Copy marked `failed`, re-queued if a local source exists | Automatic; logged as an error |
| Database down | As today (requests fail) | Replicator pauses (its query fails, logged, retried in 30 s) | Automatic |
| VPS disk full | As today (upload fails `storage_failed`) | — | Eviction (if on) frees space; out of scope otherwise |
| Replicator task crashes (bug) | None | Copies wait | The lifespan supervisor logs and restarts the loop after 30 s |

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
# Optional, only while switching provider: the old remote, read-only.
DEVHUB_STORAGE_PREVIOUS_NAME=
DEVHUB_STORAGE_PREVIOUS_S3_ENDPOINT_URL=
DEVHUB_STORAGE_PREVIOUS_S3_REGION=
DEVHUB_STORAGE_PREVIOUS_S3_BUCKET=
DEVHUB_STORAGE_PREVIOUS_S3_ACCESS_KEY_ID=
DEVHUB_STORAGE_PREVIOUS_S3_SECRET_ACCESS_KEY=
DEVHUB_STORAGE_PREVIOUS_S3_KEY_PREFIX=
# Disk saving: remove a file from the VPS when its remote copy is verified and it was not used for N days.
DEVHUB_STORAGE_LOCAL_KEEP_DAYS=        # empty = keep every file on the VPS too (recommended)
DEVHUB_STORAGE_COPY_CONCURRENCY=2
```

| Setting | Type | Default | Required |
|---|---|---|---|
| `STORAGE_REMOTE` | `"" \| "s3"` | `""` | no |
| `STORAGE_REMOTE_NAME` | str, `[a-z0-9-]{1,40}` | `r2-main` | when remote set |
| `S3_ENDPOINT_URL` | https URL or empty | empty (AWS) | R2: yes |
| `S3_REGION` | str | `auto` | yes when remote set |
| `S3_BUCKET`, `S3_ACCESS_KEY_ID`, `S3_SECRET_ACCESS_KEY` | str / SecretStr | — | when remote set |
| `S3_KEY_PREFIX` | str | `devhub` | no |
| `STORAGE_PREVIOUS_*` | as above | empty | no |
| `STORAGE_LOCAL_KEEP_DAYS` | int ≥ 1 or empty | empty | no |
| `STORAGE_COPY_CONCURRENCY` | int 1–8 | 2 | no |

An invalid remote configuration never stops the server: settings validation reports it as `remote.state =
"down"` with `last_error = "config: …"` (G2). `compose.yaml` passes the variables to `server`; no new container
or volume. Migration runs at start as today. R2 setup steps for the owner go in `deploy/CLAUDE.md`: create the
bucket, an API token "Object Read & Write" limited to it, copy the endpoint, key id and secret into `.env`.

## D9. Testing strategy

- Unit (`server/tests/unit/test_storage_domain.py`): backoff, jitter bounds, object key, eviction rule.
- Unit (`server/tests/unit/test_storage_service.py`): `local_path` on disk / restore / mismatch / no remote,
  with a fake `ObjectStore`.
- Integration (`server/tests/integration/test_storage_replication.py`), Postgres + moto S3 server in process:
  copy and verify (AC-1), remote stopped then started (AC-2, AC-3), eviction and restore (AC-4), corrupted
  object (AC-5), switch with two buckets (AC-6), status and 403 (AC-7), log scan for the fake secret (AC-8),
  `/api/ready` with a hanging remote (D2), push latency with a hanging remote (AC-2).
- Integration: the plan 001 suites run unchanged with a remote configured and stopped (fixture flag).
- Contract: snapshot test (existing) for the new endpoint and schema.
- E2E: `scripts/e2e.py` S1–S12 unchanged (no remote) — must stay green; one run with `DEVHUB_STORAGE_REMOTE`
  pointing at an unreachable endpoint (AC-2).
- Scenario evals: not applicable (no MCP tool changes; only an extra error code on reads, covered by tests).

## D10. Decisions

- D10.1 **Local-first with background replication.** Alternatives: remote-first with local fallback on error
  (uploads wait on the remote and a 2 GB build doubles its time; the fallback branch runs rarely and so breaks
  unnoticed; a half-written remote object needs cleanup); dual synchronous write (the slowest store sets the
  speed). Reason: the owner's rules 1 and 3 hold by construction, not by a rarely used branch. Cost: the VPS
  disk must hold new files until copied (and every file while eviction is off). `Decided by: owner` (pending).
- D10.2 **S3 adapter on `boto3==1.45.2`** (PyPI, looked up 2026-12-17), calls in `asyncio.to_thread`,
  multipart via its transfer manager (64 MB parts, 4 threads), botocore retries `standard` with 3 attempts,
  connect timeout 5 s, read timeout 60 s. Alternatives: `aioboto3==15.5.0` (async, but trails botocore
  releases), `obstore==0.12.1` (fast Rust core, younger, fewer R2 reports). Reason: the most used client, shown
  in Cloudflare's R2 docs; one adapter covers R2, S3, MinIO, B2. Check at implementation (Context7): R2 and the
  newer default request checksums of botocore; set `request_checksum_calculation="when_required"` if R2
  rejects them. `Decided by: owner` (pending, new runtime dependency).
- D10.3 **One port, many providers**: `ObjectStore` protocol; the S3 adapter covers every S3-compatible
  service; a non-S3 provider is one new adapter file plus one `STORAGE_REMOTE` value. `Decided by: agent`.
- D10.4 **Copy state in Postgres** (`blob_copies`), not a separate queue: one transaction with the version
  makes "accepted ⇒ will be copied" exact; `SKIP LOCKED` lets a second server process share the work.
  `Decided by: agent`.
- D10.5 **Tests use `moto[server]`** as a dev dependency (S3 server in process, stop/start for outages).
  Alternative: a MinIO container (heavier; image licensing changed in 2025). `Decided by: owner` (pending).
- D10.6 **Integrity by SHA-256 we compute**, stored as object metadata `sha256` and checked on every restore;
  the provider's own checksum is not trusted alone. `Decided by: agent`.
- D10.7 **Eviction off by default**; the bucket is the off-site copy. `Decided by: owner` (pending).

## D11. Risks and open points

- R2 S3-compatibility gaps (checksums, multipart limits): found by the integration test against a real R2
  bucket the owner provides (AC-9); fallback: the D10.2 checksum setting, smaller parts.
- The disk fills before copies catch up (long outage plus big builds): `local.free_bytes` in status; a later
  plan may add an alert. Today's behaviour (upload refused) is unchanged.
- A very large backlog after the first deploy (S7) takes hours: copies are ordered oldest first, two at a time;
  `STORAGE_COPY_CONCURRENCY` raises it.
- Two server processes: claims use `SKIP LOCKED` plus a lease; restores use a per-process lock, so two
  processes may restore the same file once each (harmless: same bytes, atomic rename).
