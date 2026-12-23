---
packet: 0
kind: checkpoint
title: Release 0.5.0 is in production and the landing page is on
project: dev-hub
thread: landing-page
author: agent @ dev-pc
created: 2026-12-24T00:45+07:00
date: 2026-12-24 00:45
refs:
  - plans/011-landing-page/tasks.md
---

## Summary
The owner pushed `7ebbf82`; `check` and `deploy` were green. With the owner's order the agent switched the landing page on over SSH.

## Done
- On the VPS: one line `DEVHUB_LANDING=on` added to `.env` (the file was not printed), `sh scripts/prod/start.sh`; only the proxy container was made again.

## Evidence
- Verified: the MCP server answers `list_projects`; `python scripts/smoke_prod.py https://dev-hub.cloud --commit 7ebbf82` GREEN; `/` without a session cookie is the page, with one the app; `/login` is the app; a missing asset is
  404 with `no-store`, so the proxy runs the new rules; real Chrome at 1522x698 and 390x844, no console error, Contact opens the thank-you.
- Not verified: a real phone, Safari, Firefox (OP-20). `/` in the owner's signed-in browser and a push from a device are the owner's checks of the plan (AC-4, AC-5).

## Next
1. Owner: AC-4, AC-5, the plugin 0.5.0 on every device.
