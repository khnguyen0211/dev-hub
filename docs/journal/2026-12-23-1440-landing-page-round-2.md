---
packet: 0
kind: checkpoint
title: Landing page round 2, three animated versions
project: dev-hub
thread: landing-page
author: agent @ dev-pc
created: 2026-12-23T14:40+07:00
date: 2026-12-23 14:40
refs:
  - mockups/011-landing-page/README.md
---

## Summary
The owner reviewed round 1: A and B rejected (A's opening and B's time effect liked), C has the right vibe but is boring. Round 2 has three new
versions in C's look, each with its own animated background and a scroll-driven story: D "Signal", E "Night shift", F "Layers".

## Decisions
- Owner: introduction only, the one button is Contact; nothing in the text that a release makes stale; strong layout, motion and background.
- Agent: hand-written WebGL and CSS without a library, one pinned section a page; `mailto:contact@example.com` is a placeholder.

## Done
- `mockups/011-landing-page/round-2/`: three pages, a chooser, shared engine `assets/motion.js`, screenshots. `README.md` has the feedback and round 2.

## Evidence
- Verified in Chromium: see "Checked" of round 2 in the `README.md`. Other browsers come with the build.
- The first hand-over showed the owner no effects: module scripts do not load from disk. Reproduced, fixed, and now part of the check.

## Next
1. Owner: score D, E and F.
2. Agent: a round 3 of the chosen one, then the plan (`/` for signed-out visitors; risky paths `deploy/Caddyfile`, `web/Dockerfile`).

## Open questions
- Which version or mix; the address behind Contact; Vietnamese too?
