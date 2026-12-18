---
packet: 0
kind: checkpoint
title: dev-hub live on dev-hub.cloud; sub-folder gap noted
project: dev-hub
thread: plan 004 deploy akamai
created: 2026-12-18T18:32+07:00
refs:
  - plans/004-deploy-akamai/tasks.md
  - docs/roadmap.md
  - docs/STATE.md
  - commit:0407c64
---

## Summary
The first production deploy is done: dev-hub runs at https://dev-hub.cloud on the Akamai Linode, with R2, TLS, CI
green and one green `update.sh`. The owner uses it from two PCs. A gap found in real use (agents cannot create
sub-folders) is noted in the backlog, not started.

## Decisions
- Owner: clone + build on the VPS stays (Docker Hub considered, not taken); no Akamai Backups; SSH from any address;
  the agent may operate the VPS over SSH; sub-folder fix later.
- Agent: CI runs the shellcheck v0.11.0 image like the local check (`fix/ci-shellcheck`); the unused
  `DEVHUB_S3_TOKEN_VALUE` line was removed from the VPS `.env` without being read.

## Done
- VPS bootstrap (root key added by the owner after the first run stopped as designed), SSH hardening, deploy key,
  clone, `.env`, R2 check, DNS at PA Việt Nam, start, admin and member by the owner, MCP from both PCs.
- `plans/004-deploy-akamai/tasks.md` T9–T12 evidence; roadmap backlog item "Sub-folders from agents".

## Evidence
- Verified: CI green; root and password SSH refused from outside; `storage check` 3 × PASS; Let's Encrypt
  certificate obtained; `smoke_prod.py https://dev-hub.cloud` GREEN 8/8; `update.sh` green in 11 s with data and
  devices kept; prod activity shows four refused pushes to `Logs/FITS-782/` (outside_structure) by the owner.
- Not verified yet: AC-5 (300 MB build both ways), AC-6 (storage status after uploads), AC-8 (backup copied to the PC).

## Next
Owner: AC-5, AC-6, AC-8; then plan 004 Done. Owner decides the sub-folder proposals.

## Open questions
- Sub-folder proposals 1–4 (roadmap); change of the password posted in the chat.
