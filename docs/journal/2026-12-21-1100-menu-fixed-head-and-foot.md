---
packet: 0
kind: checkpoint
title: The menu keeps its head and foot in place; only the pages scroll
project: dev-hub
thread: devhub-brand
author: agent @ dev-pc
created: 2026-12-21T11:00+07:00
date: 2026-12-21 11:00
refs:
  - web/src/components/layout/Rail.tsx
  - web/src/styles/shell.css
  - web/e2e/s11-review.spec.ts
---

## Summary
The owner saw the user row and sign-out cut at the bottom of the menu. The whole rail scrolled as one; the taller brand head made it show at a
window about 700 px high.

## Decisions
- Owner: the logo and project stay at the top, the user and theme at the bottom, the scroll bar is for the menu only; not tuned to one laptop,
  other common screens such as 27" too.
- Agent: the menu is its own scroll area with a floor of 96 px (under about 370 px of height the whole rail scrolls again); the rail is `100dvh`
  so a phone's toolbars do not cover the foot.

## Done
- `Rail.tsx` (`rail-scroll`), `shell.css`, a second S11 test (low window), `docs/design-system.md`.

## Evidence
- Verified with the API mocked in Chromium: before, the sign-out button cut at 1240x700; after, 26 size and collapsed combinations from 360x640 to
  3840x2160 pass (foot at the bottom, no sideways scroll, the menu scrolls only when it must); screenshots looked at.
- Verified: the body of the new S11 test passes on the new rail and fails on the old one. `python scripts/check.py` GREEN.
- Not run (small layout fix, owner's rule): `check.py --full`, `e2e.py`; CI runs both on the push. Not tested: a real phone or tablet, Safari.

## Next
1. Owner: push `develop` and `main`.
