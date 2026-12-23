---
packet: 0
kind: checkpoint
title: The landing page has a professional text, even lines, and no longer fails on GitHub's machine
project: dev-hub
thread: landing-page
author: agent @ dev-pc
created: 2026-12-24T00:05+07:00
date: 2026-12-24 00:05
refs:
  - plans/011-landing-page/tasks.md
---

## Summary
The owner pushed 0.5.0; `check` was red in the UI checks, so nothing was deployed. While it ran the owner asked for a more professional text, then for lines that break well on
every screen and a text fit for search engines. Both are done, with the cause of the red check and of OP-19.

## Decisions
- Owner: the text must be professional, fit for a landing page and search engines; no lone words, nothing that sticks out, balanced on every screen. The text may change for it.
- Agent: the text itself; the h1 names the product instead of the story "It failed at night. By morning your agent knows why.", which the scene and the three hours still tell.

## Done
- The scene has a ceiling of brightness behind text; the header is a hair under opaque (OP-19 closed); all lines balanced by CSS; a layout for 861 to 1100 px;
  `web/e2e/ui/landing-text.spec.ts`; a new picture for shared links.

## Evidence
- Verified: `python scripts/check.py --full` GREEN and `python scripts/e2e.py` GREEN (S1 to S26, 130 UI checks); contrast at 32 sizes with every window lit, before and after; line breaks at 26
  sizes, 40 findings before, 2 after (only at 320 and 344 px); Lighthouse on a phone, on `/` of the e2e stack: accessibility 100, best practices 100, SEO 100.
- Not verified: a real phone, Safari, Firefox (OP-20).
- A green UI check on this PC did not prove the page on another graphics card: the picture under the text depends on it. The worst case was forced instead.

## Next
1. Owner: push `main` and `develop` again.
2. Agent: the steps on the VPS in `docs/STATE.md`, Next 0.

## Open questions
- The headline and the text of the landing page.
