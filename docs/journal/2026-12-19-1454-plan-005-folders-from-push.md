---
packet: 0
kind: checkpoint
title: Plan 005 G4, a push creates its folders; plugin 0.3.0
project: dev-hub
thread: plan 005 project trees and sub-folders
created: 2026-12-19T14:54+07:00
refs:
  - plans/005-project-trees-and-sub-folders/tasks.md
  - server/app/modules/projects/structure.py
  - server/app/modules/projects/folders_service.py
  - server/app/modules/files/push_rules.py
  - clients/claude-code-plugin/devhub_cli/record_files.py
---

## Summary
T7: folder rules without I/O (`structure.py`: `FolderIndex`, `FOLDER_RULES` clash → kind clash → `creation_allowed`),
folder use cases in `FoldersService` (explicit creation makes missing parents; live files seen through an injected
lookup, no `projects → files` import), `PATCH /projects/{p}` for `push_creates_folders`. T8: `PUSH_RULES` and
`PUSH_BATCH_RULES`, a push creates its folders in its own transaction, `created_folders` and `kind` in answers, the
MCP `INSTRUCTIONS` in the snapshot. T10: plugin 0.3.0 checks the files of a build or run before any request, prints
created folders, drops `mkdir --open`.

## Decisions (agent, `tasks.md` §3)
- I11 `outside_structure` in the projects catalog; I12 `structure_exists`; I13 open flag no longer enforced.
- I14 push refusal cause of D4.3; I15 `push_files` names `created_folders` in the dry run (`/mcp-tool-design`);
  I16 `kind` is the `ContentKind` enum.
- From the reviewer subagent: I17 tests split by size; I18 the setting is read again under the project lock (a
  stale read let a push create folders after an owner turned the setting off; a racing `PATCH` answered a cached
  value); I19 answers in code-point path order on the first call and a retry (also fixes the old `files` order on a
  retry); I20 live lookup in chunks of 10 000 keys (2000 deep paths could exceed asyncpg's 32767 parameters), types
  checked before the lock; I21 plugin committed before T9.
- e2e S10 turns the setting off to prove the refusals, then on again; S7 passes a log file (folders are refused).

## Done
- Server: `projects/{structure,folders_service,service,schemas,problems,repository}.py`,
  `files/{push_rules,push_content,domain,service,repository,reads,schemas}.py`, `api/routes/projects.py`,
  `mcp/{server,tools_files}.py`, `contracts.py`, `services.py`; snapshots and `web/src/api/api-types.ts`.
- Plugin: `devhub_cli/record_files.py`, `commands_{files,builds_runs}.py`, `main.py`, skill, changelog, 0.3.0.
- Docs: glossary (setting, name key), architecture, `server/CLAUDE.md`, `clients/CLAUDE.md`, R7 in tech design.

## Evidence
- Verified: `python scripts/check.py --full`: every step PASS (server lint, mypy, unit 199, integration 224 on Postgres, contracts, web typecheck, unit, build and Storybook, plugin 64), then the fast checks GREEN after STATE was trimmed; `python scripts/e2e.py --down` (port 8090) GREEN, S1–S16 and Playwright 6/6 light and dark; `claude plugin validate` passed; reviewer subagent on the G4 diff: 1 blocker and 3 bugs, all fixed with tests (I17–I20)
- Not verified: browser (no screen changed except generated types), scenario evals (T14), production precheck §0.

## Next
T9 records (G5), then G6 web, G7 verify; see `docs/STATE.md`.

## Open questions
- Who runs the production precheck of `tasks.md` §0; review of I11–I21.
