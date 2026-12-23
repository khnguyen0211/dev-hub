# 0020. Move files and delete builds and runs (REST, owner only), for the explorers' context menu

- Status: Accepted; the reuse of a run's number superseded by 0025; deleting builds and runs narrowed to the web session by 0032
- Date: 2026-12-20
- Decided by: owner ("Thêm API xoá Run và Build", "Thêm API move + kéo-thả", 2026-12-20, after the agent listed the
  options). The design by the agent under rule 4.

## Context
The web explorers (Files, Builds, Runs) get a right-click menu with View details, Move to… and Delete. The server had
only `POST /files:delete`; a build or a run could not be removed and a file could not change path without deleting it
and pushing it again (losing its history).

## Decision
All three are REST only, additive (no existing route or field changes; MCP tools unchanged).
- `POST /api/v1/projects/{project}/files:move` `{moves: [{from_path, to_path}], client_key, message}` → `PushResult`.
  One revision: each destination is a new version holding the same content (no blob is read or written again), each
  source ends in a deletion version, so history stays at both paths. The destinations pass the push rules by calling
  the same planner a push uses (folder rules, folder creation by the project setting, types, name clashes, letter
  case, size, an existing live file is refused). A case-only rename is refused (the name key is the same; same as a
  push). Idempotent by `client_key`. Needs `delete_files` (owner): a move removes a path. Activity `move_files`.
- `DELETE /api/v1/projects/{project}/builds/{version}` → 204. New permission `delete_records` (owner). A pinned build
  is refused (409, fix: unpin). The build's files go with it; its runs stay, unlinked (`build_id` is `SET NULL`).
  Activity `delete_build`.
- `DELETE /api/v1/projects/{project}/runs/{number}` → 204, `delete_records`. Files and pulls go with it. Run numbers
  are the newest + 1, so deleting the newest run frees its number. Activity `delete_run`.

## Consequences
- A deleted build or run cannot be restored except from a backup (ADR 0019). The web asks to confirm every delete.
- Blobs are content-addressed and may be shared by other records: deleting a record never deletes a blob, so disk
  space is not reclaimed until a blob garbage collection exists (not built; storage `verify` lists orphans).
- `ProjectOut.permissions` can contain `delete_records`; clients ignore unknown values.
- Agents have no MCP tool for these three yet; add one only after the owner asks.

## Alternatives considered
- Move as delete plus push: loses the file's version history and needs the content sent again.
- Moving folders and renaming folders: a larger design (descendants, folder rules); not now.
- Soft delete of builds and runs (a `deleted_at`): reversible, but every list and count would have to filter it; the
  backup is the safety net for now.
