---
packet: 0
kind: checkpoint
title: The landing page is G-8, plan 011 waits for approval, mockup pictures left git
project: dev-hub
thread: landing-page
author: agent @ dev-pc
created: 2026-12-23T16:36+07:00
date: 2026-12-23 16:36
refs:
  - plans/011-landing-page/requirements.md
  - mockups/011-landing-page/README.md
---

## Summary
Round 6 went on from G-4 to G-12. G-4 to G-6 were too plain; G-7 to G-9 (built scenes that tell the story) were liked; G-10 to G-12 are whole pages with one
idea each. The owner chose G-8, one night over the water. Plan 011 brings it to `/` of dev-hub.cloud.

## Decisions
- Owner: G-8 is the landing page. Pictures of mockup checks are not kept: removed from git, ignored from now on.
- Agent, for the owner's approval: a static page beside the app; Caddy chooses by the session cookie; off by default (`DEVHUB_LANDING`). No nginx.

## Done
- `753d363` 765 pictures removed, `mockups/**/screenshots/` ignored, the chooser pages of 011 load none. `8e0ed39` G-4 to G-12.
- `plans/011-landing-page/`, with the owner's remarks as rules for the code (`requirements.md` §7).

## Evidence
- Verified: `python scripts/check.py` green. The Caddy rule and the second Vite entry in a trial outside the repository (`tech-design.md` D11).
- Not verified: none
- Left as it is: the last changes in G-10 to G-12 were not measured again (not chosen; said in the mockup's `README.md`). The plan has had no second
  reader yet: its task T1, before any code.

## Next
1. Owner: approve plan 011 and answer `requirements.md` §9.
2. Agent, new session: T1, then the tasks in order.

## Open questions
- Address behind Contact; a sign-in link in the footer; off by default; Vietnamese.
