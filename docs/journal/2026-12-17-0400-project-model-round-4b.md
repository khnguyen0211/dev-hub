---
packet: 0
kind: checkpoint
title: Project model settled (ADR 0004); mockup round 4b
project: dev-hub
thread: plan-001
author: dev-pc / claude-code
created: 2026-12-17T04:00
refs: [docs/decisions/0004-project-model-context-builds-runs.md, mockups/001-mvp-context-exchange/README.md]
---

## Summary
Owner accepted the round 4 look, questioned shelf classification and raised builds (.msi/.exe), then asked the
agent for its own view to debate. The agent proposed context snapshots, builds and test runs linked
run → build → context, folder binding instead of a global active project, and a readiness checklist instead
of required/optional shelves. Owner accepted. Round 4b redraws overview, files and projects on that model.

## Decisions
- ADR 0004 (owner, on the agent's proposal); ADR 0003 superseded.

## Evidence
- Playwright: home, files (context, context v3, build, run), projects at 1280 / 1440 / 1920, light / dark,
  EN / VI; no page overflow, no console error; screenshots looked at; all rail links resolve.

## Next
- Owner reviews round 4b; then plan 001.

## Open questions
- Limits are proposals: build 2 GB per file, 10 newest + pinned; runs 90 days, 500 MB per file; context kept.
- Verify Claude Code OAuth for remote MCP and project-scoped MCP config (binding mechanism).
