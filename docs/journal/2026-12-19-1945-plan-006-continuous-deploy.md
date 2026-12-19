---
packet: 0
kind: checkpoint
title: Plan 006 continuous deploy of main (ADR 0017), VPS side verified, production on 888d009
project: dev-hub
thread: plan-006-continuous-deploy
author: agent @ dev-pc
created: 2026-12-19T19:45+07:00
date: 2026-12-19 19:45
refs:
  - plans/006-continuous-deploy/tasks.md
  - docs/decisions/0017-continuous-deploy-from-main-over-a-forced-ssh-command.md
  - .github/workflows/deploy.yml
  - scripts/prod/ci_deploy.sh
---

## Summary
The owner asked for CI/CD that redeploys on every push or merge to `main`, waived the approval gate (reviews
afterwards) and allowed SSH to the VPS. Built: `deploy.yml` after a green `check` on `main`, an SSH key in the GitHub
environment `production` that the VPS restricts to a forced command (`ci_deploy.sh` → `update.sh`), smoke test from
the runner. The forced command deployed `888d009` for real; GitHub has not run it yet (push is the owner's).

## Decisions
- Owner: deploy on push to `main`; agent does everything incl. the VPS; review later.
- Agent: ADR 0017 (supersedes the manual-deploy parts of 0012); plan 006 D10.1–D10.4, I1–I2.

## Done
- `scripts/prod/ci_deploy.sh`, `.github/workflows/deploy.yml`, `check.yml` comment.
- VPS: `~/.local/bin/devhub-ci-deploy`, `authorized_keys` line `devhub-ci-deploy` (backup `authorized_keys.bak-ci`).
- GitHub: environment `production` (branch `main`), secrets `DEPLOY_SSH_KEY`, `DEPLOY_HOST`, `DEPLOY_USER`,
  `DEPLOY_KNOWN_HOSTS`; local private key deleted.
- `update.sh <commit>` (exact commit) and the shared lock; `ci_deploy.sh` runs it detached, status lines only.
- Docs: ADR 0017 + index, ADR 0012 status, runbook "Continuous deploy", architecture, security, roadmap, STATE.

## Evidence
- Verified: shellcheck v0.11.0 and `bash -n` OK; actionlint 1.7.7 OK; `python scripts/check.py` GREEN.
- Verified with the CI key: 9 malformed or foreign commands → exit 2; `deploy 1c7dba66…` → `update.sh`
  `1c7dba6 → 888d009`, `DEPLOYED 888d009`; `deploy 93283c8` → skip; `smoke_prod.py --commit 888d009` GREEN 9/9.
- `reviewer`: 1 blocker (a newer unchecked commit could ride along), 4 should-fix (SIGPIPE half-way, no lock for
  `update.sh` by hand, public log may name projects, queue docs), 4 nits: all fixed (T9).
- Verified in a VPS sandbox (T10): exact commit c2 with tip c3; status-line filter; shared lock; client killed →
  `update.sh` finished; skip of an older commit; failure → exit 1. Prod skip `deploy 888d0096…` → exit 0.
- Not verified: a run by GitHub Actions (AC-4, AC-5); the first run uses the clone's old `update.sh` (pulls the tip).

## Next
- Owner: release and push `develop` + `main`; watch `check` → `deploy`.

## Open questions
- Repo is public and older STATE versions name the VPS IP: private again, or accept?
