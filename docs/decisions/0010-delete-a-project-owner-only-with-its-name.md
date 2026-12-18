# 0010. Delete a project: the owner person only, with its name typed again; rows go, blobs stay

- Status: Accepted
- Date: 2026-12-17
- Decided by: owner ("trong project, cho tôi thêm 1 feature gọi là delete project, trước khi delete cho nhập
  project name"; chose "Xoá hẳn, giữ blob" over an archive with 30 days to restore)

## Context
Projects could not be deleted. The owner tried the app from scratch and wants to remove projects. The
project's rows (members, folders, revisions, file versions, builds, runs, run files, pulls, activity) all
reference `projects.id` with `ON DELETE CASCADE`. Stored files are blobs keyed by workspace and SHA-256
(ADR 0008): one blob can serve files of several projects, so a project does not own its blobs.

## Decision
- `DELETE /api/v1/projects/{project}?confirm=<name>` (additive contract): 204; `confirm` must equal the name
  exactly, else 422 `invalid_input`; the project must be visible (404) and the caller the owner person: a
  machine, even the project's owner machine, gets 403. No MCP tool: an agent never deletes a project.
- One `DELETE` statement; the database cascades. One activity entry `delete_project` at workspace level
  (no project id) records who deleted what.
- Blobs stay on the disk and in the remote bucket; a later clean-up plan removes unreferenced blobs
  (backlog "blob garbage collection", plan 002 §4).
- Web: a "Delete project" panel on the Projects page (owner person only) opens a dialog; "Delete forever"
  is enabled only when the typed name matches.

## Consequences
- Not undoable: only a backup (`scripts/prod/backup.sh`) brings a project back.
- Disk and bucket space is not freed until the clean-up plan exists.
- The project name is free again at once.

## Alternatives considered
- Archive, restorable for 30 days: safer, but needs an archived state on every query and a timed delete
  job; the owner chose the hard delete.
- Delete the blobs too: unsafe without a reference check across projects; belongs to the clean-up plan.
