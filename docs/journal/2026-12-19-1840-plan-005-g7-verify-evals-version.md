---
packet: 0
kind: checkpoint
title: Plan 005 G7 done on develop (e2e S17/S18, evals, docs, version and commit, review)
project: dev-hub
thread: plan-005-project-trees-and-sub-folders
author: agent @ dev-pc
created: 2026-12-19T18:40+07:00
refs:
  - plans/005-project-trees-and-sub-folders/tasks.md
  - evals/scenarios/
  - scripts/e2e_support/scenarios_records.py
  - scripts/checks/version_checks.py
  - commit:b0d5ad3
---

## Summary
G7 of plan 005 is done on `develop`: T13 e2e, T14 scenario evals, T15 docs, T18 "which code runs" (0.3.0, commit in
meta, plugin 0.3.1) and T16 verify and review. Only T17 remains: the owner's release and production steps, listed
in `tasks.md` §2. Production still runs `c650089`.

## Decisions
- Agent: I29 `list_files` / `GET …/tree` take a folder in any letter case (eval found `logs` answered nothing).
- Agent: I30 tool texts (`push_files` case clash and dry-run key, `list_builds` no build content); backlog: a
  `version` filter on `list_builds`.
- Agent: I31 version check in `code_checks.py`, `RecordFilesRefused --json` has `fix`; I32 review fixes and two
  accepted findings; I27 corrected (a pre-0005 `README` stays binary: re-publish it).

## Done
- e2e: `scripts/e2e_support/scenarios_records.py` (S17, S18), S10 cause and fix, S1 commit, S11 web walk.
- Server: `MetaOut.commit`, `Settings.commit`, 0.3.0; folder filter on `path_key`; descriptions.
- Deploy: Dockerfile ARG/ENV/LABEL, compose build arg and tags, `start.sh` commit check, `update.sh`,
  `smoke_prod.py --commit`.
- Web: rail and sign-in show version and commit; Structure switch waits for the server; `kindLabel` moved.
- Plugin 0.3.1: `devhub status` shows the commit; CLI refusals carry `fix` in `--json`.
- Docs: glossary, architecture, security, README, roadmap, folder CLAUDE.md files, harness §6 owner action.

## Evidence
- Verified: `python scripts/check.py --full` GREEN 25/25; `DEVHUB_HTTP_PORT=8090 python scripts/e2e.py` GREEN
  S1–S18 and S11 light and dark (one run before failed on a Docker Hub DNS lookup, rerun green).
- Verified: evals (Sonnet, only the dev-hub MCP): both scenarios pass; transcripts in `test-output/evals/`.
- Verified: reviewer on `c650089..` working tree: 0 blockers; findings fixed or accepted (I32).
- Verified: shellcheck on `start.sh`, `update.sh`; browser Builds at 1440 px dark against round 2.
- Not verified: production (T17, owner); the commit shown on a real deploy.

## Next
- Owner: T17 steps in `tasks.md` §2; confirm FR-6 (runs hold 0 to 100 files, I24); push `develop`.
