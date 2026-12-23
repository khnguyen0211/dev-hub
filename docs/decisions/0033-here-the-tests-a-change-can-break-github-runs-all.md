# 0033. Here run the tests that a change can break; GitHub runs all of them

- Status: Accepted (changes the test condition of ADR 0021)
- Date: 2026-12-24
- Decided by: owner for the idea ("khi chạm vào những đâu -> run những test nào … còn khi cicd thì mới cần run full") and the table of
  paths; the mechanism and its limits by the agent (rule 4)

## Context
A link and one line of script on the landing page were followed by the complete suites: 66 s of fast checks several times, `check.py --full`
(110 s) and `e2e.py` (221 s). Of the 66 s, 60 were the plugin's tests and the tests of the checks themselves, which such a change cannot
break. GitHub runs both suites again on every push, and `deploy.yml` deploys `main` only when they are green: `af1245e` was red on
2026-12-23 and nothing was deployed.

## Decision
1. **`check.py --changed`** compares everything that is not released (commits since `main`, staged, changed and new files) with `tests_by_path`
   in `.claude/harness.json` and leaves out the slow steps that read none of it. It prints what it left out. `--full` adds the slow steps.
2. **Only slow steps are in the map.** The others take under two seconds each and always run, so there is less to keep right.
3. **In doubt everything runs:** a path or a step that the map does not know, no `main` to compare with, no map. An entry that names nothing
   is an error.
4. **The web pages a change reaches** are opened in a browser (`scripts/checks/web_browser.py`), found through the imports between the page
   folders, on a build of their own without Docker. Shared code opens every page.
5. **`complete_before_release`** names what is hard to take back or opens access: stored data, sign-in, contracts, what the VPS runs. There
   `check.py --full` and `e2e.py` still come before `main` on this computer; `check.py --changed` and `to_main.py` say so.
6. `check.py`, `check.py --full`, `e2e.py` and the workflows on GitHub stay as they are.

## Consequences
- The map was made from the files that each step opened in a recorded run, not from the folder names. That showed that a unit test of the web
  reads a file of the server.
- A fault that only `e2e.py` sees is now found on GitHub, some four minutes after the push: production keeps its version, and the fix is
  another push. Pushing `develop` first and `main` after its check is green keeps such a commit off `main`.
- Trying the map with deliberate faults showed one that no test of the server saw, only the walk S22: a lost cursor repeats the first page.
  It has an integration test now.
- `upgrade_rehearsal.py` does not run on GitHub, so it stays a duty of this computer, for a release that changes what it tries.
- Undo: remove `tests_by_path`; `--changed` then runs everything.

## Alternatives considered
- Only the integration tests of the module that changed: they share the database, the errors and the access rules, so a map would be a guess.
  All of them run, once before `main`.
- Follow the imports for every language (as `vitest --changed` does): blind for files read at run time, which is what the recording found.
- Leave out tests on GitHub as well: it is the only place that sees everything together.
