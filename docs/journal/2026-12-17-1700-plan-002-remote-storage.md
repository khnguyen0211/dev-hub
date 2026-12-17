# 2026-12-17 17:00 · Plan 002 remote object storage, drafted, revised, checked

## Context
Owner: "chuẩn bị thêm 1 feature tích hợp R2 của cloudflare … tuyệt đối ko để … crash, lost file". First draft was
local-first; owner: "phải lưu vào external trước, nếu bị lỗi thì mới fallback lưu vào ổ đĩa … api vẫn success".
Then: "không bias 100% vào tất cả những gì tôi nói … nghi ngờ và verify chắc chắn".

## Done
- Plan 002 `plans/002-object-storage/`: remote-first with local fallback; one catch boundary (`RemoteGuard`,
  deadline, down state); sync job for fallback files; local cache; status endpoint; `storage verify` CLI.
- Checked against research: R2 outages 6 Feb and 21 Mar 2025 (writes failed; reads 35 %), GitLab dropped
  background upload for direct upload, boto3 ≥ 1.36 default checksums → `when_required`, R2 uniform parts and
  default 7-day abort of incomplete uploads, rclone compares only sizes for R2 multipart objects.
- Changed after the check: no in-app move job (rclone + `storage verify`), `blobs.store` is `local`/`remote`,
  no lifecycle rule for the owner, 2 parallel parts.
- Rule 9 of `CLAUDE.md`: doubt and verify the owner's ideas before changing a design; memory saved.

## Verified
`python scripts/check.py` GREEN. Not verified: R2 settings against a real bucket (AC-9, owner).

## Next
Owner approval and decisions in requirements.md §9; VPS disk size; R2 bucket and scoped token. Then T1.
