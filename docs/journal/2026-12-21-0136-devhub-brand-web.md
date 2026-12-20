---
packet: 0
kind: checkpoint
title: The web shows DevHub: Baton mark, T2 wordmark, a tab title per page, the favicon
project: dev-hub
thread: devhub-brand
author: agent @ dev-pc
created: 2026-12-21T01:36+07:00
date: 2026-12-21 01:36
refs:
  - docs/decisions/0024-the-product-is-shown-as-devhub-with-the-baton-mark.md
  - mockups/010-brand-presentation/README.md
  - mockups/010-brand-presentation/HANDOFF.md
  - commit:5770806
  - commit:df72803
---

## Summary
After five mockup rounds the owner approved the **Baton** mark with the **T2** lettering and the name **DevHub**; no plan, a handoff instead. The web is
done (`df72803`): mark, wordmark, tab title per page, favicon, the name in the sentences. The invitation e-mail, server prose and the plugin's display name
are not changed yet; the handoff says how.

## Decisions
- Owner: DevHub one word; tab `DevHub - <page>` without the project; T2; "chỉ trên UI web"; a handoff, no plan; commit, then e2e, then this checkpoint.
- Owner by use: the dependency `@fontsource/syne` 5.3.1 (T2 needs it; the owner ordered the implementation). Recorded in ADR 0024.
- Agent (rule 4): the name from one constant; the wordmark rules in `styles/app.css` (layer), not a new file; a `PageTitle` in every route; **the rail's
  version line moved under the name** (found in the browser: on one line `0.3.0 · <commit>` was cut to `0.3.0 · 5…`, which plan 005 FR-16 must not lose).
  Agent-facing text is left alone (ADR 0024).

## Done
- Web: `BrandMark.tsx` (Baton), `Wordmark.tsx`, `lib/product-name.ts`, `lib/page-title.tsx`, `routes.tsx`, `Rail.tsx`, `sign-in-frame.tsx`, `main.tsx`,
  `.storybook/preview.tsx`, `index.html`, `public/favicon.svg`, `styles/app.css`, the sentences in 8 files, tests (`page-title.test.tsx`, `rail.test.tsx`, e2e S11).
- Docs: ADR 0024, `web/CLAUDE.md`, `docs/design-system.md` (Brand), `docs/glossary.md` (The name), the mockup README.
- Mockup 010 and its `HANDOFF.md` committed earlier (`5770806`).

## Evidence
- Verified: `python scripts/check.py --full` GREEN (integration tests on Postgres, web and Storybook builds); `python scripts/e2e.py` (`DEVHUB_HTTP_PORT=8090`):
  S1–S19 and 6 browser tests PASS, light and dark; 100 web unit tests; ESLint and `tsc` clean.
- Verified in a real browser (Vite on a spare port, API mocked): 12 routes × EN/VI give the right tab title; the wordmark is Syne 800 on one line at
  1280, 1440, 1536 and 1920 px, teal and orange in light and dark; the collapsed rail shows the mark only; the sign-in page has no horizontal scroll at
  390 px; the favicon shows a light baton in a dark browser and an ink baton in a light one. The e2e screenshots (`test-output/s11/`) show the real rail with
  `0.3.0 · 6da93ad` in full and `DevHub does not open archives`.
- Measured: Syne 800 latin woff2 is 13.7 kB.
- Not verified: Safari's handling of the media query in an SVG favicon; the layout in a real Vietnamese session of the owner; the e-mail (not changed).

## Next
1. Agent, before the owner's plan 008 T12: the e-mail step, handoff scope B (`mail_content.py`, its unit test, `scripts/e2e_support/mail_stub.py:17`, the runbook).
2. Owner: answers O2 to O6 of the handoff (defaults are written there); push `develop` and `main`; plan 008 T12.

## Open questions
- O2 to O6 of `mockups/010-brand-presentation/HANDOFF.md`.
