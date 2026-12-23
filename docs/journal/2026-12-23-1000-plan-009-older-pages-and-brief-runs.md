---
packet: 0
kind: checkpoint
title: Plan 009 G5: older pages, one record by name, brief runs
project: dev-hub
thread: plan-009-issues-and-debt
author: agent @ dev-pc
created: 2026-12-23T10:00+07:00
date: 2026-12-23 10:00
refs:
  - plans/009-fix-issues-and-technical-debt/tasks.md
  - contracts/openapi.json
  - contracts/mcp-tools.json
  - evals/scenarios/find-the-failed-run-among-many.md
---

## Summary
Builds and revisions can be read past the first page (`before`); over MCP an agent asks for one run or build by its number, or for a brief list, instead of reading everything.

## Decisions
- Agent: a failed run is found by `status`, not by `has_errors` (a run with only a zip has no counted errors); the plugin's skill says so.
- Agent: `before` and `run` end at 2,147,483,647 (the column's limit); the same limit on older arguments is for a later plan (`tasks.md` §4).

## Done
- T26 to T28, plugin 0.4.1.

## Evidence
- `check.py --full` and `e2e.py --no-browser` (S1–S24 but the browser ones) GREEN; review fixes after that: the 20 affected integration tests and `check.py` GREEN.
- Three evals passed on the first run.
- `reviewer` on G4 and G5: no broken path, no missing access check; findings fixed or in `tasks.md` §3 and §4.

## Next
1. Agent: T29 onwards on `develop`.
