---
packet: 0
kind: checkpoint
title: Here run the tests that a change can break, GitHub runs all of them
project: dev-hub
thread: harness
author: agent @ dev-pc
created: 2026-12-24T02:01+07:00
date: 2026-12-24 02:01
refs:
  - docs/decisions/0033-here-the-tests-a-change-can-break-github-runs-all.md
---

## Summary
The owner stopped a run: too many tests for a small change of the landing page. `check.py --changed` now leaves out the slow steps that read nothing of the change. The two fixes of the landing page
were pushed as `947f357` and deployed.

## Decisions
- Owner: which paths need which tests, and that the complete run belongs to GitHub.
- Agent: only slow steps are chosen, in doubt everything runs, all integration tests of the server instead of "related" ones, `--tested` at the gate, the upgrade rehearsal only for a release that changes the server.

## Done
- `scripts/checks/changed_paths.py`, `scripts/checks/web_browser.py`, `tests_by_path` in `.claude/harness.json`, `scripts/check.py`, `scripts/to_main.py`, the Stop hook, the export, their tests and the documents.
- `server/tests/integration/test_paging.py` follows the cursor of files, runs and activity: a deliberate fault had shown that only S22 saw a lost one.

## Evidence
- Verified: a landing change takes 14 s (was 66 s) and 52 s before `main` (was `--full` 110 s and `e2e.py` 221 s). Deliberate faults in the landing page, a page, the plugin and a shared fixture are red under `--changed --full`; harmless
  changes are green. The files that the check, hook, plugin, web and server unit steps open were recorded and are in the map. `python scripts/check.py --full` and `python scripts/e2e.py --down` GREEN before the merge.
  On https://dev-hub.cloud a reload from two sections ends at 0 px and Login opens `/login`, no console error.
- Not verified: none

## Next
1. Owner: push `develop` and `main`.

## Open questions
- `landing-live.js` is served without `Cache-Control`: give it `no-cache` in `deploy/Caddyfile`?
