---
packet: 0
kind: checkpoint
title: Plan 005 G1-G4 and T10 deployed to production before the plan ends
project: dev-hub
thread: plan 005 project trees and sub-folders
created: 2026-12-19T15:58+07:00
refs:
  - docs/STATE.md
  - scripts/prod/update.sh
  - plans/005-project-trees-and-sub-folders/tasks.md
---

## Summary
The owner asked to deploy what is done ("lên vps run migration rồi test thử luôn đi. deploy luôn"; prod data is the
owner's test data: "nếu có gì sai thì chỉ clear thôi"). The agent merged `plan/005` → `develop` → `main`, the owner
pushed (CI green on both), and the agent ran `update.sh` on the VPS over SSH with that approval.

## Decisions
- Owner: deploy G1–G4 and T10 now instead of once at the end; the rest of plan 005 deploys when done.

## Done
- Merges `66781b1` (develop), `c650089` (main); `main` tree equal to the tested branch (diff 0 lines).
- `update.sh` (the VPS's previous copy, without the names check step): backup
  `devhub-2026-12-19-085623.dump` + blobs tgz, pull, build, start; "Update done: c650089".

## Evidence
- Verified: `smoke_prod.py https://dev-hub.cloud` GREEN 9/9; alembic `0005`; `python -m app.cli names check` in the
  new image: "no names clash", exit 0; read-only SQL: `path_key` and `kind` filled on every row, `path_key` =
  `lower(path)` for ASCII names, `fanatec-core` has `push_creates_folders = true`, counts unchanged (2 users,
  1 project, 3 folders, 10 file versions, 4 runs, 14 run files, 27 blobs), no project without owner or root, no
  file without blob; server log since start: 0 error lines; REST errors carry `cause` and `fix` from outside.
- Not verified: a signed-in push that creates folders on prod (this PC's CLI is not signed in to prod).

## Next
T9 records (G5); see `docs/STATE.md`.

## Open questions
- The owner signs this PC's CLI in to prod (`devhub login https://dev-hub.cloud`) for a functional check.
