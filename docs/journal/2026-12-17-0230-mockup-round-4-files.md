---
packet: 0
kind: checkpoint
title: Mockup round 3 rejected; round 4 Files page
project: dev-hub
thread: plan-001
author: dev-pc / claude-code
created: 2026-12-17T02:30
refs: [mockups/001-mvp-context-exchange/README.md]
---

## Summary
Owner rejected round 3: too much empty space, a Machines page that makes no sense when agents join through
the Claude connector, and a soft, childish look; prefers round 2's sharp look. Round 4 starts with one page,
Files, to settle layout and look first.

## Decisions
- Agent (for review): no Machines page; agents appear when they connect through the connector (OAuth).
- Agent (for review): IDE layout (explorer, viewer, inspector, status bar) on round 2 tokens.

## Evidence
- Playwright: files.html at 1280 / 1440 / 1920, light / dark, EN / VI; no overflow, no console error; screenshots looked at.

## Next
- Owner reviews round 4 Files; then the other round 4 pages.

## Open questions
- Verify Claude Code OAuth support for remote MCP servers during plan 001 (changes the auth design).
