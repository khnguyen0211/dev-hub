---
kind: checkpoint
thread: plan 003 users, invitations, agent sign-in
date: 2026-12-17 22:27
---

## Summary
G2 (T4–T9, server) closed in b1506b6. G3 is in progress: T10 (proxy), T11 (web) and T12 (plugin 0.2.0) are written but
not closed. The owner asked for a checkpoint because the session was running out.

## Decisions
- No git remote, go on without asking for one; `.vscode` removed (owner).
- I9–I22 in `plans/003-users-and-agent-sign-in/tasks.md` §3 (agent), not reviewed by the owner yet.
- T14 goes before the browser check of T11: its scenarios make the data of two users (agent).

## Done
- Server G2: see the commit and `tasks.md` §1.
- Web: pages and panels of mockup round 1, hooks, `users.css`, tests with a fake API (`web/src/test-support.tsx`).
- Plugin: `devhub_cli/auth.py`, `credentials.py`, `loopback.py`; `--url`, `--token`, `.mcp.json` removed.
- Proxy paths in `deploy/Caddyfile` and `web/vite.config.ts`; `DEVHUB_PUBLIC_URL` of dev.

## Evidence
- Verified: `python scripts/check.py` GREEN; web 43 tests; plugin 40 tests (1 skipped on Windows).
- Not verified: any page in a browser; the CLI against the real server; the proxy paths; `check.py --full`; e2e
  (broken until T14); scenario evals; a real Claude Code (AC-4).

## Next
`docs/STATE.md` section Next, from step 1 (plugin texts).

## Open questions
None that block.
