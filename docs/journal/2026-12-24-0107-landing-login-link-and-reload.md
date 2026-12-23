---
packet: 0
kind: checkpoint
title: The landing page has a Login link and starts at the opening after a reload
project: dev-hub
thread: landing-page
author: agent @ dev-pc
created: 2026-12-24T01:07+07:00
date: 2026-12-24 01:07
refs:
  - plans/011-landing-page/tasks.md
---

## Summary
The owner looked at the live page and asked for two things: no written address in the thank-you, only "Login" that opens the sign-in; and a reload that starts at the beginning.

## Decisions
- Owner: the link (it replaces "ko cần thêm sign in vào đâu" of 2026-12-23) and the reload.
- Agent: "the beginning" is the opening of the page, not of the section being read; Back from the sign-in still returns to the place; Tab goes around Login and Close.

## Done
- `web/landing.html`, `web/src/landing/` (`main.ts`, `landing.css`), `web/public/landing-live.js`; tests in `landing.test.tsx` and `e2e/ui/landing.spec.ts`.
- Root cause of the reload: the browser restores the scroll position by itself, and follows the `scrollRestoration` said before the reload. Said during it, the first reload still went back (measured), so the page says it ahead.

## Evidence
- Verified: the reload test was red on the old page (5719 px) and is green; `python scripts/check.py --full` GREEN; `python scripts/e2e.py --down` GREEN with S25 and 133 UI checks; Chrome 159 and Edge 159: reload to 0 px, Login opens `/login`; pictures at 1522x698 and 360x640 looked at.
- Not verified: a real phone, Safari, Firefox (OP-20).

## Next
1. Owner: push `develop` and `main`; `check` and `deploy` follow by themselves.

## Open questions
- `landing-live.js` is served without `Cache-Control`, so a returning visitor's browser may keep the old one for a while. Give it `no-cache` in `deploy/Caddyfile`?
