---
packet: 0
kind: checkpoint
title: Release 0.5.0, the landing page and the fixes of OP-9 to OP-11, waits for the push
project: dev-hub
thread: landing-page
author: agent @ dev-pc
created: 2026-12-23T23:29+07:00
date: 2026-12-23 23:29
refs:
  - plans/011-landing-page/tasks.md
  - docs/decisions/0030-a-client-key-repeats-only-the-same-call.md
  - docs/decisions/0031-a-pull-leaves-out-files-that-tools-obey.md
  - docs/decisions/0032-builds-and-runs-are-deleted-on-the-web-only.md
---

## Summary
The landing page was built in an earlier session and its review was never recorded. This session settled the review, finished the half-done fixes of OP-9 to OP-11, had
both attacked twice, and tested the whole as release 0.5.0.

## Decisions
- Owner: fix the three points first, then the landing page; the owner pushes, then the agent finishes on the VPS.
- Agent: the designs of ADR 0030 to 0032; version 0.5.0 because two refusals are new for old callers; the two texts of the landing page.

## Done
- `01e82a7` OP-9 to OP-11, scenario S26. `3b27999` the findings of the landing page. `faabcaf`, `c9ac9e4` the findings of the two passes: one blocker, a pulled folder
  that git takes for a repository (`HEAD`, `config`, `objects/`, `refs/`) and whose config runs a command.

## Evidence
- Verified: on `c9ac9e4` `python scripts/check.py --full` GREEN and `python scripts/e2e.py` GREEN (S1 to S26, 129 UI checks); `python scripts/upgrade_rehearsal.py --from c0409a7` GREEN.
  The page looked at on an emulated phone and as a PDF.
- Not verified: the landing page on a real phone, one white band seen once in 77 pictures (OP-19)
- One run of the full checks was red with 21 tests: the laptop slept on an empty battery (Windows event 524 at 23:19:03), sign-in codes ran out and a migration was cut. Green when repeated.

## Next
1. Owner: push `main` and `develop`.
2. Agent: the steps on the VPS in `docs/STATE.md`, Next 0.

## Open questions
- The two texts of the landing page.
