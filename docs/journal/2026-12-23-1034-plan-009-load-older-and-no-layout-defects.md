---
packet: 0
kind: checkpoint
title: Plan 009 G6: every row can be reached, no known layout defect
project: dev-hub
thread: plan-009-issues-and-debt
author: agent @ dev-pc
created: 2026-12-23T10:34+07:00
date: 2026-12-23 10:34
refs:
  - plans/009-fix-issues-and-technical-debt/tasks.md
  - web/src/styles/long-names.css
  - web/e2e/s22-paging.spec.ts
---

## Summary
Runs, builds and activity have a "Load older" button, the tree and the revisions load completely up to a stated limit, and the list of known layout defects is empty.

## Decisions
- Agent: long names end in "…" with the whole name on hover, or wrap; buttons always stay in reach (`long-names.css`).
- Agent: a narrow pane leaves out the SHA-256 column of a build's files.

## Done
- T29 to T33, S22.

## Evidence
- `check.py --full` and `e2e.py` (S1–S24, browser walks, UI layout 111 tests) GREEN.
- 52 of 108 pictures changed on purpose and were looked at; the rest is the same to the pixel.
- One storage test failed once in a full run: two clocks in the test, fixed (`tasks.md` §3).

## Next
1. Agent: T34, then release 3.
