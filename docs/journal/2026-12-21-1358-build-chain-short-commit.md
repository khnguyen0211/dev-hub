---
packet: 0
kind: checkpoint
title: The build chain shows a short commit; no cell spills into the next
project: dev-hub
thread: web-fixes
author: agent @ dev-pc
created: 2026-12-21T13:58+07:00
date: 2026-12-21 13:58
refs:
  - web/src/lib/format.ts
  - web/src/features/builds/build-detail.tsx
  - web/src/features/builds/builds-page.tsx
  - web/src/styles/app.css
---

## Summary
On the Builds page the Commit cell of the chain showed the full 40-digit SHA, which ran over the Files cell and hid its value.
The mockup assumed a 7-digit commit; the server keeps what the publisher sends (4 to 64 hex digits), and the CLI sends the full SHA.

## Decisions
- Owner: show a few digits like GitHub and GitLab, not the full id.
- Agent: 7 digits (`git log --oneline`, GitHub; GitLab shows 8), the full id in the title; the same in the details pane. Each chain cell
  cuts long text (build version, run name) with an ellipsis, so no value can spill into the next cell again.

## Done
- `shortCommit` in `web/src/lib/format.ts` with a unit test; used in `build-detail.tsx` (chain) and `builds-page.tsx` (details pane).
- `app.css`: `.chain > div > b` and its `.link` buttons cut with an ellipsis; titles on the build version and run names.

## Evidence
- Verified: a static page with the real style files in Chromium, light and dark: the old markup reproduces the overlap of the owner's
  screenshot, the new one shows `32189b6` and `–` side by side; a long version and run name end in an ellipsis. Screenshots looked at.
- `python scripts/check.py` GREEN.
- Not run (small display fix, owner's rule): `check.py --full`, `e2e.py`; CI runs both on the push. Not seen in the running app (no local stack up).

## Next
1. Owner: push `develop` and `main`.
