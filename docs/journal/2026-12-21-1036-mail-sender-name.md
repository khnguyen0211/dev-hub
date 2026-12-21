---
packet: 0
kind: checkpoint
title: The mail sender still reads dev-hub because of DEVHUB_MAIL_FROM
project: dev-hub
thread: devhub-brand
author: agent @ dev-pc
created: 2026-12-21T10:36+07:00
date: 2026-12-21 10:36
refs:
  - docs/STATE.md
  - deploy/CLAUDE.md
---

## Summary
The owner saw invitations in Gmail with the sender `dev-hub`. The subject of the newer one says DevHub, so the new template runs; the sender
name comes from `DEVHUB_MAIL_FROM` in the server's `.env`, which `.claude/settings.json` denies to the agent. The owner changes it.

## Done
- Test sample senders say `DevHub <invite@example.com>` (4 files in `server/tests/`); the owner's command is in `docs/STATE.md` "Next".

## Evidence
- Verified: unit tests and the two mail integration files, 314 passed; `python scripts/check.py` GREEN. Committed on `develop` only (tests and
  docs; `--full` and e2e not run again, so `main` is unchanged).
- Not verified: which server sent the two mails (the project `plan-005-check` is the production test project); the sender after the change.

## Next
1. Owner: change `DEVHUB_MAIL_FROM`, restart, invite again (plan 008 T12, AC-9).
