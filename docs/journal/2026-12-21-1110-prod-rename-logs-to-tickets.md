---
packet: 0
kind: note
title: Production data fix, fanatec-core folder Logs renamed to Tickets
project: dev-hub
thread: prod-operations
author: agent @ dev-pc
created: 2026-12-21T11:10+07:00
date: 2026-12-21 11:10
refs:
  - deploy/CLAUDE.md
  - server/app/modules/projects/models.py
  - server/app/modules/files/models.py
---

## Summary
The owner asked to rename the folder `fanatec-core/Logs` to `fanatec-core/Tickets` on production, with approval in the
prompt to reach the production database. dev-hub has no folder rename, so it was done in SQL on the VPS after a backup.

## Decisions
- Owner: a direct SQL rename, chosen over `files:move` (it leaves `Logs/` empty and impossible to delete, since old file
  versions point at it) and over building a rename feature (a plan and a contract change).

## Done
- Backup on the VPS: `~/dev-hub/backups/devhub-2026-12-21-040816-before-logs-rename.dump` (`pg_dump -Fc`). Blobs are
  keyed by sha256 (`infra/blob_storage.py`), so the rename does not touch them.
- One transaction that aborts unless exactly 2 folders and 10 file versions change: in `folders` and `file_versions` of
  project `fanatec-core`, `path` `Logs…` → `Tickets…` and `path_key` `logs…` → `tickets…`. Ids, versions, revisions
  and content are unchanged.

## Evidence
- Verified, psql after the commit: folders `Tickets` and `Tickets/FITS-782`, 10 versions under `Tickets/`.
- Verified, MCP against production: `get_project` shows both folders with their old ids; `list_files revision=3` lists
  `Tickets/…`; `read_file Tickets/README.md` works.
- Effects: history now reads `Tickets/…` in r1–r7 as well; activity summaries written earlier still say `Logs/`; no
  activity row was written for the fix; `Tickets/README.md` still describes `Logs/<TICKET>/` (a user's file).
- Not verified: the web UI (expected to match, since it reads the same tables).

## Next
1. Undo, if needed: `pg_restore` the dump above (runbook `deploy/CLAUDE.md` "Back up and restore"), or run the reverse UPDATE.

## Open questions
- Should a folder rename become a feature (owner action on the web, history kept)?
