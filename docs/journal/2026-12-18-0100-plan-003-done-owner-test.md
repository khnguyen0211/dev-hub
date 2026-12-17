---
kind: checkpoint
thread: plan 003 users, invitations, agent sign-in
date: 2026-12-18 01:00
---

## Summary
The owner tested dev-hub on dev from another terminal:
- Claude Code signed in through the connect page.
- One session pushed a file and a second session read it back.
- Owner: "ok ổn rồi đó, kiểm tra rồi merge hết vào develop đi".

Plan 003 is `Done`. `fix/plan-003-local-test` is merged into `develop`. The next plan is deploying dev-hub and using it.

## Decisions
- Owner: plan 003 accepted after the local test. The next plan is "deploy và sử dụng, trải nghiệm".
- Agent:
  - Plan 003 status `Done`. AC-4 steps 1–3 were done by the owner; step 4 (revoke) is shown by e2e S15 only.
  - `scripts/dev/start.ps1` limits a reload's graceful shutdown to 3 s.

## Done
- `scripts/dev/start.ps1` (819e0fe): the Vite proxy keeps MCP connections open, so a reload waited forever. During
  the test this caused `/mcp` calls of 34 s and 140 s and a push that failed.
- Plan 003 `tasks.md` §2 records the AC-4 result. Status set in `requirements.md` and `docs/roadmap.md`.
- `docs/STATE.md` rewritten for the next plan.

## Evidence
- Verified:
  - The owner's run on dev.
  - The running dev server's command line has `--timeout-graceful-shutdown 3`, and `/api/health` answers 200 in 5 ms.
  - `python scripts/check.py` GREEN.
- Not verified:
  - The revoke step by the owner.
  - `--full` and the e2e after the I39/I40 and dev-script commits. Those commits changed one server rule, with its
    tests run, plus scripts and docs.
- Lesson (agent mistakes):
  - I edited files and switched branches under the owner's running dev server while the owner was testing.
  - Then I stopped the server without asking.
  - Both caused the failed push. While the owner tests, do not touch the running server or the files it watches;
    ask first.

## Next
`docs/STATE.md` section Next, step 1: settle the scope of plan 004 (deploy and use) with the owner.

## Open questions
- Plan 004 scope: VPS, domain, HTTPS, remote storage, backups, first users.
