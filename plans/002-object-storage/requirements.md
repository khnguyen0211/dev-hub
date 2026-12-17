**Status:** Waiting for approval — 2026-12-17 — S3-compatible remote storage (Cloudflare R2 first), local-first with replication

# Plan 002: Remote object storage (R2 first, S3-compatible), local-first — Requirements

Phase 1 (MVP, `docs/vision.md`). Today every stored file (project files, builds up to 2 GB, run logs) lives only
on the VPS disk (Docker volume `blobs`, `/data/blobs/<workspace>/<sha[0:2]>/<sha>`). One disk failure or a lost
VPS loses every file; the disk also caps how much the hub can hold. This plan adds an off-site copy in an
S3-compatible bucket without making the hub depend on that bucket.

## 1. Request
Owner, 2026-12-17:
> "hiện tại khi upload, toàn bộ file đều lưu trên local VPS à ? chuẩn bị thêm 1 feature tích hợp R2 của cloudflare
> thiết kế sao cho chuẩn, đây là một service tích hợp, hiện tại R2, tương lai có thể khác, vd AWS S3
> cần thiết kế đủ linh đông, switch, hoặc khi service bị down gì đó, có fallback lưu local
> tuyệt đối ko để
> 1. service storage tích hợp, làm impact, làm crash workflows chính.
> 2. cần dễ dàng switch giữa các service khác nhau
> 3. nếu external service bị down, có cơ chế fallback (lưu local vps chẳn hạn), tuyệt đối để tình trạng crash, lost file,..
> cứ trình bày, các config ở env cứ để key sẵn, tôi sẽ vào fill value vào"

Answer to the question, verified in `server/app/infra/blob_storage.py`: yes, all files are on the VPS disk only.

## 2. Goals
- G1. Every stored file also gets a copy in a remote bucket (Cloudflare R2 first), verified by size and SHA-256.
- G2. The remote never sits on the path of a push, publish or run: when it is slow, down or misconfigured,
  every workflow of plan 001 behaves exactly as today and no request fails because of it.
- G3. No file is lost: a file is removed from the VPS disk only when its remote copy is verified, and only
  when the owner turns that on.
- G4. Switching provider (R2 → AWS S3 → another S3-compatible service) is a configuration change and a
  restart; the hub copies what the new bucket lacks by itself and keeps serving reads during the move.
- G5. The owner sees the state of storage (copies pending, failed, remote reachable) without reading logs.

## 3. Users and scenarios
- S1. Healthy: a dev machine pushes files; they are stored on the VPS as today; within seconds the replicator
  copies each new file to R2 and marks the copy verified.
- S2. Remote down: R2 is unreachable for two hours. Pushes, builds and runs keep succeeding at normal speed;
  copies queue up; the replicator retries with backoff; when R2 is back every queued copy is made. Nothing is
  shown to agents; the owner sees "remote down, N pending" in the storage status.
- S3. Disk saving (opt-in): the owner sets `DEVHUB_STORAGE_LOCAL_KEEP_DAYS=30`. Files with a verified remote
  copy and not read for 30 days are removed from the VPS disk. A test machine later pulls such a build: the
  server fetches it from R2, verifies its SHA-256, keeps it locally again and serves it.
- S4. Remote down while a file exists only remotely: the download answers 503 `storage_unavailable` with "try
  again later"; nothing is deleted or marked lost; it works again when the remote is back.
- S5. Switch provider: the owner fills the AWS S3 keys, sets the R2 keys as the previous remote, restarts.
  The replicator copies every file the new bucket lacks (from the VPS disk, or from R2 for files no longer on
  the disk). Reads work during the move. When status shows 0 pending, the owner removes the previous remote.
- S6. Wrong credentials or bucket name: the server starts and serves as usual; status shows the remote as
  down with the provider's error code (no secret); a log line says the same.
- S7. First deploy of this plan on a hub that already has files: the migration records every existing file;
  the replicator copies them all to the bucket in the background.
- S8. The owner opens the storage status (REST, owner only) and sees local usage, remote state, pending and
  failed copies, last success and last error.

## 4. Functional requirements
- FR-1 (S1) Every file accepted by files push, build publish and run push is recorded in `blobs` in the same
  transaction as the version, build file or run file that points at it, with a pending copy for the current
  remote when one is configured.
- FR-2 (S1, S2) A background replicator in the server process uploads pending copies (streamed from disk,
  multipart past 64 MB), then verifies the object (size and the SHA-256 stored in object metadata) and marks
  the copy `stored`.
- FR-3 (S2) A failed copy is retried with exponential backoff from 30 s up to 1 h, forever; after 5 failures
  in a row the remote is "down" and the replicator only probes it once per backoff step.
- FR-4 (S2, S6) No request handler waits on the remote except a read of a file that is not on the VPS disk
  (FR-6). `/api/health` and `/api/ready` never call the remote.
- FR-5 (S3) Local eviction runs only when `DEVHUB_STORAGE_LOCAL_KEEP_DAYS` is set: a local file is removed only
  if its copy on the current remote is `stored`, was verified (HEAD: size and SHA-256 metadata) in the same
  eviction pass, and the file was neither stored nor read within that many days.
- FR-6 (S3, S4) Reading a file that is not on the disk fetches it from the current remote, else from the
  previous remote, into a temp file, checks its SHA-256, moves it into place and serves it. A SHA-256 mismatch
  discards the temp file, marks that copy `failed` and tries the next remote.
- FR-7 (S4) When no remote can serve the file, the read answers 503 `storage_unavailable` (REST) or the same
  error in the MCP tool; the file stays recorded.
- FR-8 (S5) On start, every recorded file without a copy row for the current remote gets a pending one. The
  replicator reads its source from the disk, else from the previous remote.
- FR-9 (S8) `GET /api/v1/storage` (owner only) returns the storage status (D4).
- FR-10 (S7) The migration backfills `blobs` from every SHA-256 in file versions, build files and run files.
- FR-11 Configuration comes from environment variables only (D8); with no remote configured the hub behaves
  exactly as today.

## 5. Non-functional requirements
- Reliability: the remote is a side feature (architecture principle "side effects after commit"). A crash, a
  restart or a kill during a copy leaves the copy pending and the local file intact; the copy is redone.
- No data loss: the VPS disk keeps every file unless eviction is turned on, and eviction removes only
  verified copies. Content addressing makes every upload idempotent (same key, same bytes).
- Performance: uploads and downloads stream (constant memory); at most 2 copies run at once by default; a
  2 GB build copies with multipart parts of 64 MB.
- Security: the bucket is private; credentials only in the environment, never logged or returned; object keys
  carry no file names (`<prefix>/<workspace>/<sha[0:2]>/<sha>`); TLS to the endpoint.
- Compatibility: no change to MCP tools or existing REST answers; one additive endpoint and one additive error
  code on reads.
- Observability: structured logs for each copy failure (store name, error code, attempt), status endpoint.

## 6. Out of scope
- Showing storage status in the web UI (a visible change: needs a mockup round; backlog).
- Serving downloads by presigned URL straight from the bucket (saves VPS bandwidth; later plan).
- Deleting files (blob garbage collection, retention): still backlog; this plan deletes nothing remotely.
- Non-S3 providers (Azure Blob, GCS native API): the port allows them; only the S3-compatible adapter is built.
- Writing directly to the remote when the VPS disk is full.

## 7. Mockup
Not applicable: no screen changes. The status is a REST answer; its web display goes to the backlog.

## 8. Acceptance criteria
- AC-1 With R2 configured, pushed files, a build and a run appear in the bucket, verified (integration test
  against an S3 test server; manual check in the R2 dashboard by the owner).
- AC-2 With the remote unreachable (test server stopped), e2e S1–S12 pass unchanged and no request takes
  longer than without a remote (integration test with fault injection plus e2e).
- AC-3 After the remote comes back, every pending copy becomes `stored` (integration test).
- AC-4 With eviction on, an evicted file is restored from the remote on read with its SHA-256 checked; with the
  remote down the read answers 503 `storage_unavailable` and the file is not lost (integration tests).
- AC-5 A corrupted remote object is detected on restore and never served (integration test).
- AC-6 Switching remotes copies every file to the new bucket, including evicted ones from the previous remote
  (integration test with two buckets).
- AC-7 `GET /api/v1/storage` shows the states above; a member token gets 403 (integration test, contract
  snapshot).
- AC-8 No secret appears in logs or answers (log scan test with fake credentials).
- AC-9 Owner, manual: fill the R2 keys in `.env` on the VPS, restart, see `remote.state = "ok"` and 0 pending.

## 9. Decisions waiting for the owner
1. Local-first with background replication (recommended) vs remote-first with local fallback. See D10.1.
2. New runtime dependency for the S3 adapter: `boto3==1.45.2` in a worker thread (recommended) vs `aioboto3`
   vs `obstore`. See D10.2.
3. Default `DEVHUB_STORAGE_LOCAL_KEEP_DAYS` empty: the VPS keeps every file, the bucket is the off-site copy
   (recommended) vs eviction on by default.
4. The additive contract: `GET /api/v1/storage` and the error code `storage_unavailable` (503) on reads.
5. Dev dependency `moto[server]` for integration tests (an S3 server in process, no container).
