---
packet: 0
kind: checkpoint
title: Panel scroll bar at the bottom edge; commands of empty Builds and Runs in the middle section
project: dev-hub
thread: web-polish
author: agent @ dev-pc
created: 2026-12-21T07:57+07:00
date: 2026-12-21 07:57
refs:
  - web/src/styles/app.css
  - web/src/features/builds/empty-command.test.tsx
  - mockups/010-brand-presentation/HANDOFF.md
---

## Summary
Two fixes the owner asked for from screenshots. The owner also asked whether the brand commit (`df72803`) reached the
e-mail: it did not.

## Decisions
- Owner: the horizontal scroll bar of "Recent runs" belongs at the bottom of the section; the Builds command moves to
  the middle section with a small copy icon.
- Agent: the same for Runs (same defect); a filtered Runs list with no match says so instead of showing the command.

## Done
- `web/src/styles/app.css`: a panel with a flush body is a column and the body takes the spare height.
- `CopyField` gains `iconOnly`; `builds-page.tsx`, `runs-page.tsx` show it in the empty middle section.
- `docs/design-system.md` rows for `CopyField` and `Panel`.

## Evidence
- Verified: `python scripts/check.py --full` GREEN (before a last colour-only CSS line), `python scripts/check.py` GREEN
  and `DEVHUB_HTTP_PORT=8090 python scripts/e2e.py` GREEN after it.
- Verified in Chromium against Vite with a mocked API (1440, 1280, 800 px; dark and light): scroll area ends 1 px (the
  border) above the panel's bottom, the command is not cut, the icon copies it, no console error.
- Verified by reading: `invitations/mail_content.py` still has `dev-hub` in subject, text, footer and the old
  three-bar header mark.
- Not verified: the fixes on production.

## Next
1. The e-mail step (STATE "Next" 1), before plan 008 T12.

## Open questions
- For the owner: O2 (an image of the Baton in the e-mail) and O4 (plugin `displayName`), see the handoff.
