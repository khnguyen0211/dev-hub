# 0008. Files are stored in a remote S3-compatible bucket first, with the server's disk as the fallback

- Status: Accepted
- Date: 2026-12-17
- Decided by: owner ("phải lưu vào external trước, nếu bị lỗi thì mới fallback lưu vào ổ đĩa … upload file
  nếu external service bị down, thì fallback lưu vào local, api vẫn success"; plan 002 approved, its five
  open decisions delegated to the agent). Details: `plans/002-object-storage/`.

## Context

Every stored file (project files, builds up to 2 GB, run logs) lived only on the VPS disk: losing the disk
lost everything. The owner wants Cloudflare R2 now and the freedom to move to AWS S3 or another service
later, and an outage of that service must never fail an upload, crash the server or lose a file. R2 had two
outages of about an hour in 2025 (6 February, 21 March: all writes failed, 35 % of reads). The first draft
of the plan kept the disk as the store and copied to the bucket in the background; the owner chose the
bucket as the store and the disk as the fallback. GitLab made the same move (direct upload replaced
background upload).

## Decision

- An upload is staged on the disk while it is hashed (the SHA-256 is the object key and the size limits apply
  there), then put to the bucket and verified by size and SHA-256 metadata in the same request. Success: the
  bucket holds the file and the disk copy is a cache. Any failure: the staged file is the durable copy and the
  answer is the same success; a sync job sends it later, verified.
- One catch boundary, `RemoteGuard`, is the only caller of the remote: it applies a deadline (30 s plus the
  size at 2 MB/s), turns every exception into a result, marks the remote down after three failures in a row
  and probes it with backoff. Only `server/app/infra/object_store_s3.py` imports the SDK (`boto3`). Both rules
  are checked by `scripts/checks/storage_checks.py`.
- One port (`ObjectStore`), one adapter for every S3-compatible service (R2, AWS S3, MinIO, Backblaze B2).
  Switching provider is configuration: copy the bucket with rclone, check it with
  `python -m app.cli storage verify`, change the keys, restart. No in-app move job.
- Where the durable copy is, is a row in `blobs` (`local` or `remote`), committed before the version that
  points at it. Nothing is deleted from the bucket. The local cache of remote files has a budget (10 GB by
  default); files waiting for the remote are never evicted.
- One bucket and one token for every environment (owner: personal, experimental project); object keys
  `<prefix>/<environment>/<workspace>/<sha[0:2]>/<sha>` keep the environments apart.
- A read of a file not on the disk restores it from the bucket and checks its SHA-256; when the bucket cannot
  serve it the answer is 503 `storage_unavailable` (nothing is lost). `/api/ready` never calls the bucket.

## Consequences

- An upload now includes the remote upload (a 2 GB build at 20 MB/s adds about 100 s); a slow or down remote
  falls back instead of making the upload wait.
- During an outage, files not in the local cache cannot be read; recent ones stay readable from the cache.
- A long outage fills the disk with waiting files; `GET /api/v1/storage` shows free space and the count.
- Objects of a failed commit stay in the bucket unreferenced until blob garbage collection exists (backlog).
- New runtime dependency `boto3`; new dev dependency `moto[server]` (an S3 server in the test process).
