---
packet: 0
kind: checkpoint
title: Two environments, and a test run no longer fills the disk
project: dev-hub
thread: deploy
author: agent @ dev-pc
created: 2026-12-25T00:21+07:00
date: 2026-12-25 00:21
refs:
  - docs/decisions/0034-two-environments-and-image-layers-by-how-often-they-change.md
  - deploy/CLAUDE.md
---

## Summary
Docker had filled the disk of the owner's PC: 16.1 GB of build cache in seven days, made by the images that `e2e.py` and the upgrade rehearsal build. The cause was the order
of the layers in both Dockerfiles. The staging stack on the PC, unused since the day it was made, is removed.

## Decisions
- Owner: two environments only, development on the PC and production; what is not used goes; fix the cause.
- Agent: the layers, the version number out of the manifests, `PYTHONPATH` instead of installing the project, old images removed by the test runs, the cache limited by Docker.

## Done
- `server/Dockerfile`, `web/Dockerfile`, `scripts/e2e_support/old_images.py` with its test, `scripts/e2e.py`, `scripts/upgrade_rehearsal.py`; `scripts/stg` deleted; ADR 0034, `deploy/CLAUDE.md`, `docs/architecture.md`.
- On the PC: the stacks `devhub-stg` (sample data only) and `devhub` (an empty database) with their volumes, the build cache and unused images removed; Docker's cache limit 20 GB to 5 GB.

## Evidence
- Verified: measured on copies, one changed line of server code stores 1 MB (was 228 MB), a new version number 10 MB (was 915 MB). `python scripts/upgrade_rehearsal.py --from 947f357` GREEN, `python scripts/e2e.py --down` GREEN,
  `python scripts/check.py --full`: every step passed but one, the plan that still named `scripts/stg` (noted as I41 of plan 003), then `check.py --changed` green.
- Not verified: none

## Next
1. Agent: a review of this commit by somebody else, then `to_main.py --tested`; owner: the push.

## Open questions
- `docs/developer-guide/` still describes `scripts/stg`; it is not the agent's.
