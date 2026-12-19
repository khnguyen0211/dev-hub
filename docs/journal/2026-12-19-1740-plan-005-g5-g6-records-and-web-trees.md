---
packet: 0
kind: checkpoint
title: Plan 005 G5 and G6, records module and web trees
project: dev-hub
thread: plan-005
created: 2026-12-19T17:40+07:00
refs:
  - plans/005-project-trees-and-sub-folders/tasks.md
  - plans/005-project-trees-and-sub-folders/tech-design.md
  - server/app/modules/records/
  - web/src/lib/tree-model.ts
---

## Summary
Plan 005 T9 (G5) and T11–T12 (G6) are done on `develop` and not deployed. Builds and runs now share the module
`records` (rules, intake, reader). Builds have a lines endpoint, runs take 100 files, and archives and binaries are
refused with the pull command. The web shows Files, Builds and Runs as project trees through one `Tree`, and the
Structure panel has the "Pushes create folders" switch. The open-folder control is gone. The work goes into one
commit, so every commit stays green.

## Decisions
- Agent: I24 a run may hold no file (contract since 0.1.0); FR-6 "1 to 100" waits for the owner.
- Agent: I25 one code `listed_twice` (in `COMMON`) for a name given twice in a push, a build or a run.
- Agent: I26 the code takes a different shape from D5.3 (policy carries `min_files` and `pull_command`, `refusal` and
  `not_readable` in domain, `runs/presenting.py`, `LogLine` in records, uploads keep folder names so the rules refuse
  them).
- Agent: I27 a build file recorded before 0005 is measured from its content on first read, and the result is kept.
- Agent: I28 reads use the exact stored name; reading build lines records no activity.

## Done
- Server: `modules/records/` (domain, problems, intake, reading, schemas); builds and runs use it; `GET
  …/builds/{v}/files/{name}/lines` (query `from`); `kind` on build and run files; run `errors_counted`; MCP
  descriptions; snapshots regenerated (additive).
- Web: `lib/tree-model.ts`, `Tree.tsx` renders nodes only, `ProjectTreeHeader`, `FileKindPanel`; Files, Builds
  (`?version=&file=`, Kind column, text lines, archive panel) and Runs (grouped by build, `–` when not counted, the
  agent hint offers only `devhub pull-run` for a non-text file); Structure switch, `Created by` column, dialog
  refusal under the path, new-project option.
- Reviewer on T9: 2 blockers, 6 should-fix and 4 nits, each fixed or recorded.

## Evidence
- Verified: `python scripts/check.py --full` GREEN 24/24 (server unit 220, integration, web unit, web and Storybook
  builds). The T9 integration subset was 25 passed. In a browser at 1440 px on the dev stack, light and dark
  (`test-output/005-check/*.png`): builds overview, Markdown file, archive panel, runs log, run archive, Structure,
  folder dialog with a case clash.
- Not verified: `e2e.py` (S17, S18 are T13); a full comparison against mockup round 2 (T16); scenario evals (T14);
  production.

## Next
G7: T13 e2e S17/S18 and the S10 cause/fix assertions, T14 scenario evals, T15 docs and the `claude-cloud/` rename,
T18 version and commit in meta, then T16 verify (reviewer on `main..develop`, browser against round 2).

## Open questions
- FR-6: a run takes 0 to 100 files (I24)?
- Push `develop`.
