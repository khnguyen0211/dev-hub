---
packet: 0
kind: checkpoint
title: Plan 005 G3, names that ignore letter case, content kind, migration 0005 and names check
project: dev-hub
thread: plan 005 project trees and sub-folders
created: 2026-12-19T13:33+07:00
refs:
  - plans/005-project-trees-and-sub-folders/tasks.md
  - server/app/shared/names.py
  - server/app/shared/content_kind.py
  - server/migrations/versions/0005_folders_from_push_and_file_kinds.py
  - server/app/cli.py
  - scripts/prod/update.sh
---

## Summary
T5: `name_key` (NFC + casefold) and `find_name_clashes` in `shared/names.py`; `content_kind.py` with the six
detectors of D5.4 (UTF-16 with BOM is text, UTF-32 binary, archives by signature). T6: migration 0005 (setting,
`path_key`, `created_revision`, `kind`, build `line_count`) that stops on clashes; `names check`; `update.sh` runs it in
the new image before starting.

## Done
- Text reading moved onto `content_kind` (`decode_text`, `_looks_text` removed); run logs in UTF-16 are counted and
  sliced; pushed project files and run files store their `kind`.
- Repositories write `path_key` from `name_key`; models carry the new columns and constraints.
- `infra/names_report.py` (plain SQL, works before and after 0005); runbook "Update" with the two stop cases.

## Decisions (agent, tasks.md §3)
I7 convention names for the new constraint and index; I8 clash lines use "vs" (a Windows console could not print
"≠"); I9 kind backfill order; I10 names report in infra, migration test helpers shared.

## Evidence
- Verified: `check.py` GREEN; unit 154 passed; integration 197 passed (migration 0005 tests 6, 0004 tests 5);
  shellcheck `update.sh` OK; `names check` inside the built server image against the test database: exit 0.
- Not verified: `check.py --full` web and Storybook builds (no web change since G2's green `--full`); the production
  precheck of `tasks.md` §0 (owner).

## Next
G4: T7 folder structure rules and explicit creation with parents; T8 push creates folders.

## Open questions
- Who runs the read-only production precheck (stop point before T17 at the latest).
- Local `.env` Postgres password contains `@`, unencoded in `compose.yaml`'s URL: the local stack cannot connect.
