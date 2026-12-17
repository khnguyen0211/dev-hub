---
packet: 0
kind: checkpoint
title: Sign-in page fits laptop viewports without a scroll bar
project: dev-hub
thread: web-sign-in
author: claude-code@dev-pc
created: 2026-12-17T18:10+07:00
refs:
  - commit:b530baa
  - web/src/styles/login.css
  - web/e2e/login-fit.spec.ts
  - docs/design-system.md
---

## Summary
Owner: the sign-in page showed a vertical scroll bar on a 16" laptop (125% scaling, ~700 px viewport) and
none on a 27" screen. Cause: the stage was sized by width only (fixed type, gaps, diagram scaled by width), so
it needed ~740–810 px; every viewport under that scrolled. Fixed in CSS only, in parallel with plan 002 work.

## Decisions
- Fluid sizing by `vh` as well as `vw` (claim, gaps, padding, diagram height); the diagram frame narrows with
  its height so it never letterboxes. Decided by: agent.
- Height tiers in the two-column layout drop decorative parts, most decorative first: facts < 760 px, sub-claim
  < 600 px, side footer < 540 px (also stacked layout < 680 px), diagram < 480 px. The form is never cut; below
  ~500 px (two columns) / ~600 px (stacked) the page scrolls on purpose. Decided by: agent; owner to confirm.

## Done
- `web/src/styles/login.css`, `web/e2e/login-fit.spec.ts`, `docs/design-system.md` (Sign-in), `web/CLAUDE.md`.

## Evidence
- Verified: before the fix 7 of 7 viewports under 810 px high overflowed (1280x600 … 1600x800). After: sweep of
  5 640 two-column viewports (width 1101–2600, height 480–1400, EN/VI, light/dark) overflows only at height
  ≤ 500 (form itself 503 px); stacked layout overflows only under ~600 px high.
- Verified: `login-fit.spec.ts` passes on the new CSS (light and dark) and fails on the HEAD CSS (EN 1280x600,
  1366x657, 1440x700 …), run against the dev server on :5173.
- Verified: screenshots 1280x600, 1536x700, 1920x960, 2560x1300, VI light 1366x657 looked at.
- Verified: `python scripts/check.py` GREEN.
- Not verified: `scripts/e2e.py` (plan 002 T10 runs it, now including the new spec); the owner's Brave on the
  laptop itself.

## Next
- Plan 002 T10 (`docs/STATE.md` Next 1).

## Open questions
- Owner: drop decorative parts on short screens (chosen) or shrink everything instead?
