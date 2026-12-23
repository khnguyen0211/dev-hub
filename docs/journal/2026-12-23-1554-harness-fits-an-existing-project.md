---
packet: 0
kind: checkpoint
title: The exported harness fits a project with a past; an issue goes from evidence to proof
project: dev-hub
thread: harness-escapes
author: agent @ dev-pc
created: 2026-12-23T15:54:00+07:00
date: 2026-12-23 15:54
refs:
  - docs/workflow.md
  - docs/harness.md
  - docs/escapes.md
---

## Summary
The owner asked whether this harness is ready before it goes into `video-optimization`. It was not: a trial in a copy of that project was red
for what the project already had. That is fixed at its two causes, reviewed in three passes, and tried again in fresh copies with live
Claude Code sessions. The owner's rule for issues (evidence, root cause, complete fix, proof, surroundings) is now section 4 of the workflow.

## Decisions
- Owner: the rule for issues. Agent: its wording, and that a suspicion the evidence refutes is dropped and said so.
- Agent: the checks of form hold for what is written since the harness came (`older_files`); git says which files belong to the project.
- Agent: one package of a monorepo gets the small set only.

## Done
- `8e4020a`: `scripts/harness_fit.py`, the checks, the rehearsal in a repository with a past, 17 tests with the samples of the review.

## Evidence
- Verified: `check.py --full` GREEN on the content of `8e4020a`; e2e was GREEN on `a3e007e`, no product code changed since.
- Verified: a fresh copy of `video-optimization` is GREEN right after the export; an earlier build of the same day also in a clone of the copy.
- Verified: live sessions there: STATE is loaded, `git push` and `.env` are refused, `down -v` asks, a red check stops the end of the turn.
- Verified: deliberate errors in the new code, 55 in all; the tests see every one, after three pieces of dead code went and five tests came.
- Not verified: daily work in a real project, macOS and Linux (OP-18).

## Next
1. The owner: hooks on in this repository? `.claude/settings.local.json` turns them all off, so guard and stop check do not run here.
2. The export into the real `video-optimization`, when its open changes are committed.
3. Plan 010 for OP-9 to OP-11 (with OP-1, OP-2, OP-5 when the owner agrees). OP-10 and OP-11 are only read so far: show them first.

## Open questions
- The proposals for OP-1, 2, 5, 6, 8, 9 to 12: agreed?
