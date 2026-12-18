**Status:** In progress — 2026-12-17 — approved by the owner; remote-first storage (Cloudflare R2 first, S3-compatible) with local fallback

# Plan 002: Remote object storage (R2 first, S3-compatible) with local fallback — Requirements

Phase 1 (MVP, `docs/vision.md`). Today every stored file (project files, builds up to 2 GB, run logs) lives only
on the VPS disk (Docker volume `blobs`, `/data/blobs/<workspace>/<sha[0:2]>/<sha>`). This plan makes a remote
S3-compatible bucket the place where files are kept, with the VPS disk as the fallback when the remote fails.
The hub is not in production yet, so the design does not carry existing production data.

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

After the first draft (local-first), 2026-12-17:
> "hiện tại app đã đi vào hoạt động đâu ? workflows chính chưa từng được sử dụng cơ mà ? tôi nghĩ bạn đang làm
> ngược rồi đó ? phải lưu vào external trước, nếu bị lỗi thì mới fallback lưu vào ổ đĩa chứ ?
> ko ảnh hưởng workflows ở đây, ý tôi là ko làm crash workflows lưu file
> ví dụ, upload file nếu external service bị down, thì fallback lưu vào local, api vẫn success. thay vì service
> bị lỗi, api làm crash server. ý tôi là handle error, exception thực sự tốt"

Answer to the question, verified in `server/app/infra/blob_storage.py`: yes, all files are on the VPS disk only.

## 2. Goals
- G1. With a remote configured, every accepted file is stored in the remote bucket (Cloudflare R2 first),
  verified by size and SHA-256, during the upload request.
- G2. When the remote fails in any way (down, slow, wrong credentials, full, rate-limited, an unexpected
  exception), the upload still succeeds: the file is kept on the VPS disk and the API answers as usual. No
  remote error ever reaches the client as a 500 or stops the server.
- G3. No file is lost: a file kept locally by the fallback is pushed to the remote automatically once it works
  again, and a local copy is removed only after the remote copy is verified.
- G4. Switching provider (R2 → AWS S3 → another S3-compatible service) needs no code change: copy the bucket
  with rclone, check it with `storage verify`, change the environment, restart (runbook in `deploy/CLAUDE.md`).
- G5. The owner sees the state of storage (remote reachable, files waiting for the remote, last error).

## 3. Users and scenarios
- S1. Healthy: a dev machine pushes files and publishes a 2 GB build. Each file goes to R2 in the request,
  is verified, and the API answers success. The VPS keeps a local cache copy within the cache budget.
- S2. Remote down: R2 is unreachable. The next push stores its files on the VPS disk and answers success at
  normal speed (after the first failure the remote is marked down and skipped at once). When R2 is back, the
  sync job pushes the waiting files to R2 and verifies them.
- S3. Remote slow: an upload to R2 runs slower than the allowed rate. It is aborted, the file is kept locally,
  the API answers success; the sync job retries later.
- S4. Read a remote file: a test machine pulls a build that is no longer in the local cache. The server fetches
  it from R2, checks its SHA-256, caches it and serves it.
- S5. Read while the remote is down: a file in the local cache (or kept locally by the fallback) is served as
  usual; a file only in the remote answers 503 `storage_unavailable` "try again later"; nothing is lost.
- S6. Switch provider: the owner copies the R2 bucket to the new S3 bucket with `rclone copy -M` (metadata
  kept), runs `python -m app.cli storage verify` against the new bucket's keys (every recorded file present,
  size and SHA-256 metadata equal; `--deep` downloads and hashes), puts the new keys in `.env`, restarts, and
  runs one last `rclone copy` for files written meanwhile. The hub keeps serving the whole time.
- S7. Wrong credentials or bucket: the server starts; uploads fall back to local and succeed; status shows the
  remote down with the provider's error code (never a secret).
- S8. No remote configured: the hub behaves exactly as today (VPS disk only).
- S9. The owner opens `GET /api/v1/storage` and sees local usage, remote state, files waiting, last error.

## 4. Functional requirements
- FR-1 (S1) An accepted file is hashed into a staging file on the VPS (needed for its SHA-256 key and the size
  limits), then uploaded to the current remote with its SHA-256 in object metadata, then verified (size and
  metadata). On success the file's location is the remote; the staging file becomes a local cache copy.
- FR-2 (S2, S3, S7) Any failure of the remote step — an exception of any type, a timeout, a verify mismatch —
  is caught at the storage boundary; the staging file is kept as the durable local copy, the file is marked
  "waiting for remote", and the upload continues to the same success answer as without a remote.
- FR-3 (S3) The remote step has a deadline: 30 s plus the file size at `DEVHUB_STORAGE_MIN_UPLOAD_MBPS`
  (default 2 MB/s). Past it the upload is aborted (multipart parts aborted too) and FR-2 applies.
- FR-4 (S2) After 3 remote failures in a row the remote is "down": uploads skip it at once (no wait) and go to
  local; a background probe checks it with backoff from 30 s to 10 min; the first success makes it "up".
- FR-5 (S2, G3) A sync job pushes every file waiting for the remote, oldest first, with retries and backoff,
  forever; after a verified copy the file's location becomes the remote and the local copy becomes cache.
- FR-6 (S1, S4) Local cache is bounded by `DEVHUB_STORAGE_CACHE_MAX_GB` (default 20). Only copies of files whose
  location is the remote are evicted, least recently read first. Files waiting for the remote are never
  evicted.
- FR-7 (S4) Reading a file not on the disk downloads it from the bucket that holds it into a temp file, checks
  its SHA-256, moves it into the cache and serves it. A mismatch is never served: it is logged as an error and
  the read answers 503 `storage_unavailable`.
- FR-8 (S5) A file only in an unreachable remote answers 503 `storage_unavailable` on REST and MCP reads; while
  the remote is down this answer is immediate.
- FR-9 (S6) `python -m app.cli storage verify [--deep] [--remote-env FILE]` checks every file recorded as stored
  remotely against a bucket: present, size equal, SHA-256 metadata equal (`--deep`: downloaded and hashed). It
  prints a summary and the missing or wrong files, exits non-zero on any problem, and changes nothing.
- FR-10 (S9) `GET /api/v1/storage` (owner only) returns the storage status (D4).
- FR-11 (S8) Configuration comes from environment variables only (D8). With no remote, files are stored locally
  as today and nothing waits for a remote.
- FR-12 If both the remote and the local disk fail, the upload fails with the existing `storage_failed` error
  and a clear message; the server keeps running.

## 5. Non-functional requirements
- Reliability: every call into the remote adapter is wrapped; the adapter turns every exception into one
  `ObjectStoreError`; the storage service turns that into the local fallback. A crash during any step leaves
  either a verified remote object or a local file recorded as waiting (D7).
- No data loss: a local copy is deleted only when the remote copy is verified; files waiting for the remote are
  pinned; the remote is never written over (content-addressed keys) and nothing is deleted remotely.
- Performance: streaming uploads and downloads (constant memory), multipart with 64 MB parts; with the remote
  down, uploads cost nothing extra after the remote is marked down.
- Security: private bucket; credentials only in the environment, never logged or returned; object keys carry no
  file names; TLS to the endpoint.
- Compatibility: no MCP tool changes; one additive endpoint; one additive error code on reads.
- Observability: one structured log line per remote failure (store, operation, error code, attempt), status
  endpoint.

## 6. Out of scope
- Storage status in the web UI (a visible change: needs a mockup round; backlog).
- Presigned download URLs straight from the bucket (later plan).
- Deleting files (garbage collection, retention): backlog; nothing is deleted remotely.
- Non-S3 providers (Azure Blob, GCS native API): the port allows them; only the S3-compatible adapter is built.
- An in-app job that moves files between two remotes (switching uses rclone plus `storage verify`, D10.8).
- Streaming uploads straight to the remote without a staging file (the SHA-256 key must be known first).

## 7. Mockup
Not applicable: no screen changes. The status is a REST answer; its web display goes to the backlog.

## 8. Acceptance criteria
- AC-1 With a remote configured, pushed files, a build and a run are in the bucket, verified, and the API
  answers success (integration test against an S3 test server).
- AC-2 With the remote stopped, hanging, returning errors, or raising an unexpected exception (fault injection),
  every upload answers success, the file is readable, and e2e S1–S12 pass (integration tests plus e2e with an
  unreachable remote).
- AC-3 Files kept locally by the fallback reach the remote after it comes back, verified, and their local copy
  becomes cache (integration test).
- AC-4 A file evicted from the cache is restored from the remote on read with its SHA-256 checked; with the
  remote down it answers 503 `storage_unavailable` and stays recorded (integration test).
- AC-5 A corrupted remote object is never served (integration test).
- AC-6 `storage verify` reports a missing object, a wrong size and a wrong SHA-256 in a second bucket, and
  passes on a correct copy (integration test, two buckets); the switch runbook is followed once against two
  test buckets (manual, agent).
- AC-7 `GET /api/v1/storage` shows the states; a member machine gets 403 (integration test, contract snapshot).
- AC-8 No secret appears in logs or answers (log scan with fake credentials).
- AC-9 Owner, manual: fill the R2 keys in `.env`, restart, push a file, see it in the R2 dashboard and
  `remote.state = "up"` with 0 waiting. Verified on the first VPS deploy by plan 004 AC-6
  (`plans/004-deploy-akamai/requirements.md`).

## 9. Decisions
Owner, 2026-12-17: "plan 002 tôi approved rồi, giờ thì triển khai đi … 5 decision, bạn cứ chọn ra best option,
dựa trên hiểu biết của bạn về vision, target, mục đích của project này" and "đây là dự án cá nhân, thử nghiệm,
nên dùng 1 key duy nhất cho các môi trường". The agent's choices, recorded in tasks.md §3, are marked below.

1. Remote-first with local fallback — decided by the owner (quoted above).
2. Runtime dependency: `boto3==1.45.2` — chosen (agent, delegated).
3. Local cache budget default: 10 GB — chosen (agent, delegated; VPS disk size unknown).
4. Additive contract `GET /api/v1/storage` and `storage_unavailable` (503) — accepted (agent, delegated).
5. Dev dependency `moto[server]==5.2.7` — chosen (agent, delegated).
6. Switching provider with rclone + `storage verify` — chosen (agent, delegated).
7. One bucket (`dev-hub-server-bucket`) and one token for every environment — owner. Environments are kept
   apart by the object key prefix `<DEVHUB_S3_KEY_PREFIX>/<DEVHUB_ENVIRONMENT>/…` (agent).
8. Environment variable prefix stays `DEVHUB_`; a spell-check dictionary (`cspell.json`) stops IDE warnings —
   owner, after the agent's recommendation.
9. Still open: the VPS disk size (cache budget, how long an outage the fallback absorbs).
