---
packet: 0
kind: checkpoint
title: Plan 004 agent tasks T1–T8 done, deploy ready for the owner
project: dev-hub
thread: plan 004 deploy akamai
created: 2026-12-18T16:14+07:00
refs:
  - plans/004-deploy-akamai/tasks.md
  - plans/004-deploy-akamai/tech-design.md
  - deploy/CLAUDE.md
  - docs/decisions/0012-one-vps-manual-deploy-ci-checks.md
  - docs/STATE.md
---

## Summary
The owner approved plan 004 with the eight fixes of the agent's review before implementation (D12 F1–F8) and gave
the domain `dev-hub.cloud`. The agent built and checked everything for the first deploy: bootstrap, update, start,
backup, smoke test, CI workflow, runbook and ADR 0012. The owner's tasks T9–T12 (GitHub, Akamai, DNS, VPS) remain.

## Decisions
- Owner: plan 004 approved with F1–F8; domain `dev-hub.cloud` on the apex.
- Owner: no prompts for local work; only writes, edits and deletes in external systems ask (I4, I6). The guard was
  changed twice (`58dfada`, then this commit) with tests first.
- Agent: I1–I3 (CI `--env-file .env.example`, `--insecure` for https://localhost only, failure names), I5 (Caddy
  read-only `/tmp` risk on ACME), I7–I8 (reviewer fixes).

## Done
- `scripts/prod/{bootstrap,update}.sh` new; `start.sh`, `backup.sh` changed; `scripts/smoke_prod.py` and its tests.
- `.github/workflows/check.yml`; `deploy/CLAUDE.md` Akamai runbook, update, restore commands, teardown; README.
- `.claude/hooks/guard_rules.py` (remote docker via env, prefixes, `--config`, context changes; MCP writes ask),
  `.claude/settings.json` matcher `mcp__.*`, `docs/security.md`, `.claude/rules/deploy.md`.
- `docs/architecture.md`, plans 001 and 002 point their deploy criteria to plan 004.

## Evidence
- Verified: `check.py --full` GREEN; shellcheck v0.11.0 and `bash -n` clean; actionlint 1.7.12 clean; CI `checks`
  job replayed in `ubuntu:24.04` GREEN 21/21; action SHAs equal their tags (`git ls-remote`); smoke GREEN against
  `http://localhost:8090` and a prod-like `https://localhost` stack (Caddy certificate on a read-only container,
  HSTS, redirect); backup pruning and signal cleanup with a stub `docker`; restore runbook replayed on a local stack.
- Reviewer subagent: 1 blocker (guard: `DOCKER_CONTEXT` reached a remote without a prompt), 4 should-fix, 10 nits;
  all fixed.
- Not verified: `bootstrap.sh` on a real Linode; Let's Encrypt on the VPS; the first GitHub Actions run; uploads of
  300 MB over the internet. These are the owner's AC-1 to AC-8.

## Next
Owner T9: merge to `main`, push to a private GitHub repository; then T10–T12 by the runbook (`docs/STATE.md` Next).

## Open questions
- Plan 004 §9.2–9.4 (Backups, SSH source, repository name); the same prompt policy for other projects in `~/.claude`.
