---
packet: 0
kind: checkpoint
title: Plan 009 G4: lists without texts and without a query per row
project: dev-hub
thread: plan-009-issues-and-debt
author: agent @ dev-pc
created: 2026-12-23T09:51+07:00
date: 2026-12-23 09:51
refs:
  - plans/009-fix-issues-and-technical-debt/tasks.md
---

## Summary
A list of builds, runs, files or projects needs the same number of statements for 3 and for 30 rows and never reads a file's text; builds are counted by the
database, so 205 builds are no longer "200".

## Decisions
- Agent: text columns raise when read without being asked for (`deferred_raiseload`), so a new query cannot bring them back unseen.

## Done
- T23 to T25.

## Evidence
- Before: 11 statements for 3 builds, 65 for 30; `get_project` 15 with one project, 33 with four. After: equal. Golden answers unchanged.
- `check.py --full`: integration tests and builds passed, one layer check failed (an import in `runs/presenting.py`); fixed, then `check.py` GREEN and the 22 tests of
  the changed files passed again. The next `--full` run is that of G5.

## Next
1. Agent: T26 onwards on `develop`.
