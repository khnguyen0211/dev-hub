---
packet: 0
kind: checkpoint
title: Plan 005 deployed to production (1c7dba6), production checks, CLI UTF-8 fix (plugin 0.3.2)
project: dev-hub
thread: plan-005-project-trees-and-sub-folders
author: agent @ dev-pc
created: 2026-12-19T19:24+07:00
date: 2026-12-19 19:24
refs:
  - plans/005-project-trees-and-sub-folders/tasks.md
  - clients/claude-code-plugin/devhub_cli/main.py
  - clients/claude-code-plugin/tests/test_output_encoding.py
  - scripts/e2e_support/clients.py
---

## Summary
T17 steps 1–2 had been done already (`main` = `develop` = `origin/*` = `1c7dba6`, CI green; STATE said otherwise).
The agent deployed `1c7dba6` over SSH and checked plan 005 on production through the real CLI and REST. One bug
found: `devhub --json` crashed on Windows pipes; fixed as plugin 0.3.2 (I33). Plan 005 waits for the owner's steps 6–7.

## Decisions
- Owner: the agent deploys over SSH and runs scripts; a test user for signed-in checks (then not usable: the agent
  never types a password into a production sign-in page; the owner signed in and allowed the device).
- Agent: I33 CLI prints UTF-8 on stdout and stderr; e2e never sets `PYTHONIOENCODING`; plugin 0.3.2, since 0.3.1 is on `main`.

## Done
- Production: `update.sh` (backup `devhub-2026-12-19-115913`, `names check` clean, `c650089 → 1c7dba6`).
- Plugin: `main._utf8_streams`, `tests/test_output_encoding.py`, 0.3.2, `CHANGELOG.md`, `clients/CLAUDE.md` rule.
- e2e: `scripts/e2e_support/clients.py` drops `PYTHONIOENCODING`/`PYTHONUTF8`.
- Plan: T17 evidence, I33, status line, owner step 6 names 0.3.2.

## Evidence
- Verified: `python scripts/check.py --full` GREEN 25/25 before the deploy; `smoke_prod.py --commit 1c7dba6` GREEN 9/9.
- Verified on prod (`plan-005-check`): S1 created folders, S2 setting off/on, S3 case and kind clashes, S4 kinds, lines,
  `pull-build` SHA-256, S5 zip-only run and UTF-16 log, S6 folder refusals (after the fix); web Runs tree, console clean.
- Verified after the fix: plugin tests 68 OK (new test failed first); `check.py` GREEN; `e2e.py` GREEN S1–S18 with no
  forced encoding.
- Not verified: plugin 0.3.2 on the owner's devices; a push from Claude Code over MCP on prod (AC-10).

## Next
- Owner: release I33 (`--ff-only`, push); T17 steps 6–7; then plan 005 `Done`.

## Open questions
- FR-6 0 to 100 files per run (I24); delete prod test leftovers (`plan-005-check`, `agent-test-pc`, `agent-test@dev-hub.local`)?
