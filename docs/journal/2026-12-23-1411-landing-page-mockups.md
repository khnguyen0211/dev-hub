---
packet: 0
kind: checkpoint
title: Three mockups of the landing page, waiting for the owner
project: dev-hub
thread: landing-page
author: agent @ dev-pc
created: 2026-12-23T14:11+07:00
date: 2026-12-23 14:11
refs:
  - mockups/011-landing-page/README.md
  - docs/vision.md
---

## Summary
The owner asked for three different landing pages for the home page of dev-hub.cloud, independent of the sign-in pages. Round 1 is ready:
A "Handoff" (the brand), B "Field log" (one failed test, told by the clock), C "Lineage" (the working product map). Nothing in `web/` changed.

## Decisions
- Agent: "Set up a server" is the main action, because there is no public sign-up; the pages say "source on GitHub", never "open source",
  because the repository has no licence. The rest is in the mockup's `README.md`.

## Done
- `mockups/011-landing-page/`: three pages, a page to choose from, screenshots, `README.md`.

## Evidence
- Verified in Chromium under the CSP of `deploy/Caddyfile`: seven widths (360 to 1920) for each page with no sideways scroll, contrast AA, no
  console error; links, copy buttons, switches by keyboard, reduced motion and no JavaScript all pass. Other browsers come with the build.
- Every command, tool name and limit on the pages was compared with the code, `contracts/mcp-tools.json` and `deploy/CLAUDE.md`.

## Next
1. Owner: choose one page or parts of several, and answer the four questions of the `README.md`.
2. Agent: round 2 of the chosen one, then the plan (`/` for signed-out visitors; `deploy/Caddyfile` and `web/Dockerfile` are risky paths).

## Open questions
- Which page; which licence; "Set up a server" or "ask for an invitation"; Vietnamese too?
