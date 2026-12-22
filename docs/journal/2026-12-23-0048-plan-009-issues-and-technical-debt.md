---
packet: 0
kind: checkpoint
title: Plan 009 written, 20 known issues and a safety net
project: dev-hub
thread: plan-009-issues-and-debt
author: agent @ dev-pc
created: 2026-12-23T00:48+07:00
date: 2026-12-23 00:48
refs:
  - plans/009-fix-issues-and-technical-debt/requirements.md
  - plans/009-fix-issues-and-technical-debt/tech-design.md
  - plans/009-fix-issues-and-technical-debt/tasks.md
  - docs/roadmap.md
---

## Summary
The owner asked for a full read of dev-hub, then for one complete plan that fixes the issues and the debt before any new feature,
with logic tests, UI tests and the git flow up to the deploy. Plan 009 holds 20 issues, 36 tasks and 3 releases. No code changed.

## Decisions
- Owner: issues and debt first; the feature ideas (test request, ticket context, inbox, recording of a failure) are parked.
- Owner: approved the plan and its implementation without questions in between, after a comparison with the harness (`tasks.md` §3, P1 to P11).
- Agent, proposed and accepted: requirements §9 (run numbers never reused, descriptions by owners only, ANSI
  text, contract additions, no mockup for one button, three releases with the owner's push, secret names, a look at production).

## Done
- Three plan files; the roadmap row, one backlog line for the parked ideas; "password reset (plan 009)" is now "a later plan".

## Evidence
- Issues marked "Shown" were reproduced on a throwaway database or in code on 2026-12-22/23; those marked "Read" were not run.
- Tried for the design: the search function (stores the text that fails today, keeps its index, survives dump and restore; 8.2 s for
  22 MB), the counter backfill, the error rule (28 examples right, faster than today's), the encoding rule (1 of 5,794 binaries misread),
  the SQL of deferred columns.
- Not run: `e2e.py`, web and Storybook builds, scenario evals. Nothing in the plan is implemented.

## Next
1. Agent: T1 to T35. The pushes are the owner's (`tasks.md` §2).
