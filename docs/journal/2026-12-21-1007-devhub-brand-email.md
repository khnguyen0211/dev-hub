---
packet: 0
kind: checkpoint
title: The invitation e-mail carries the DevHub brand, with the Baton drawn in table cells
project: dev-hub
thread: devhub-brand
author: agent @ dev-pc
created: 2026-12-21T10:07+07:00
date: 2026-12-21 10:07
refs:
  - plans/008-invitation-email/tasks.md
  - server/app/modules/invitations/mail_brand.py
  - docs/design-system.md
  - mockups/010-brand-presentation/HANDOFF.md
---

## Summary
The owner asked for a review of the DevHub change and for the mail template, which still had the old name and mark. The web was
reviewed (no visible `dev-hub` left outside commands and ids). The e-mail now says DevHub and shows the new mark.

## Decisions
- Owner: UI and web only for the name; MCP, CLI and logic untouched; the mail template must be updated.
- Agent (plan 008 I11): the Baton is a table of coloured cells, so plan 008's no-image rule holds; Outlook on Windows gets the name only.
  This replaces the handoff's default (words only), which assumed the mark needs an image.

## Done
- `server/app/modules/invitations/mail_brand.py` (new), `mail_content.py`, `tests/unit/test_invitation_mail_brand.py` (written first, red).
- `scripts/e2e_support/mail_stub.py`, `scenarios_mail.py`; `.env.example`, `deploy/CLAUDE.md`, plan 008 docs, design system, glossary.

## Evidence
- Verified: `python scripts/check.py --full` GREEN; `python scripts/e2e.py` (`DEVHUB_HTTP_PORT=8090`) S1-S19 and 6 browser tests PASS;
  fast check GREEN again after the last two edits (a decision number, a line wrap in the S19 script).
- Verified: the built HTML rendered in Chromium, light, dark and 390 px (11 kB).
- Web: looked at the e2e screenshots of the sign-in, overview, builds, projects, devices and roadmap pages; some were taken during the
  fade-in, so their body was not judged. Server error sentences with `dev-hub` are reachable from the web only on rare failures (read
  requests are sent for text files only; a lost blob on download shows one).
- Not verified: any real mail client (Gmail, Apple Mail, Outlook); spam filtering of the cell markup; the local `.env` From name.

## Next
1. Owner: push `develop` and `main`, then plan 008 T12.

## Open questions
- Optional: an image of the mark, the plugin display name, the CLI sign-in page title, server error prose, version 0.3.1.
