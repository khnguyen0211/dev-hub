---
packet: 0
kind: checkpoint
title: The harness is finished, generic, and a script takes it to other projects
project: dev-hub
thread: harness-escapes
author: agent @ dev-pc
created: 2026-12-23T14:25+07:00
date: 2026-12-23 14:25
refs:
  - docs/decisions/0029-the-harness-is-shared-files-plus-one-configuration-and-is-exported-by-a-script.md
  - docs/harness.md
  - docs/escapes.md
---

## Summary
The owner asked to check plan 009 and the harness work, and to finish what comes next. Plan 009 is done and in production, only the owner's
working day (AC-10) is open. The ten findings of the second harness review are fixed, the harness is split into shared files and one
configuration, and `scripts/harness_export.py` takes it to another repository. Nothing is merged into `main` yet.

## Decisions
- Agent: ADR 0029. The risky paths are not narrowed: over 80 commits 32 are risky, the "14 of 17" was plan 009.
- Agent: no third review. The fixes of the last one are none of a blocker, each has a test; row `waived` in `docs/reviews.md`.
- Agent: no merge into `main` while another session works in the same folder: `to_main.py` wants a clean tree and switches the branch.

## Done
- `a3e007e`: configuration, export with templates and rehearsal, nine lenses, the gate and its tests, the git rule in one place.
- `5be8193`: the 16 findings of the review, both replays in `docs/escapes.md`, OP-17 and OP-18, the teardown list in `deploy/CLAUDE.md`.

## Evidence
- Verified: production answers `c0409a7`, server 0.4.0; `check` and `deploy` of it are green on GitHub.
- Verified: `check.py --full` GREEN on `a3e007e` and on `5be8193`; `e2e.py --down` GREEN on `a3e007e` (after it no product code changed).
- Verified: 87 deliberate errors in the gate, hooks and export: every one is seen by a test, but for two that change nothing.
- Verified: blind replays, one run each. `cfd7a7f`: I2 and I3 are the first two findings, both blockers. `be19676`: 6 of 8 later defects.
- Verified: the exported harness is GREEN in an empty repository, also on Python 3.10.
- Not verified: the harness in a real other project, its hooks in a live session there, macOS and Linux (OP-18).

## Next
1. When the landing page session has committed: `python scripts/to_main.py` on `develop`. The owner pushes, after the answer on OP-9 to OP-11.
2. Plan 010 for OP-9 (lost runs), OP-10 (a pulled hook) and OP-11 (deletes by a device token), once the owner has answered.
3. The first real project: `python scripts/harness_export.py <folder> --name <project>`; what it finds goes into OP-18.

## Open questions
- OP-9 to OP-11: plan 010 with the proposals of the register before the next push, or make the repository private first?
- Which project gets the harness first?
