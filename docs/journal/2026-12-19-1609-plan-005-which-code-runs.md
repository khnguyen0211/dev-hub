---
packet: 0
kind: checkpoint
title: Plan 005 gains T18, the server says which commit it runs
project: dev-hub
thread: plan 005 project trees and sub-folders
created: 2026-12-19T16:09+07:00
refs:
  - plans/005-project-trees-and-sub-folders/tasks.md
  - plans/005-project-trees-and-sub-folders/tech-design.md
---

## Summary
After the early deploy the web still said 0.2.0 and nothing told which deploy ran. Options A (hand-set version),
B (version plus commit) and C (a counting version) were put to the owner.

## Decisions
- Owner: option B, added to plan 005 ("tôi chọn B, bổ sung thêm vào plan 005 đi"): requirements §9.8, FR-16, AC-13.
- Agent: commit baked into the image (D10.22); one version number held by a check (D10.23); plugin 0.3.1 after the
  early deploy (D10.24); the `SERVER_VERSION` bump moves from T15 to T18.

## Done
- Plan amendment `b4c0b5c`: T18 row, D4.2 `MetaOut`, D4.4 `devhub status`, D4.5 `formatServerVersion`, D8 build and
  deploy steps, D10.21–D10.24, I22; STATE Next names T18.

## Evidence
- Verified: `python scripts/check.py` GREEN. Not verified: nothing implemented yet.

## Next
T9 records (G5), then G6, then G7 with T18 before T16.
