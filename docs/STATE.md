# State

Overwritten by `/checkpoint`. At most 60 lines. Last update: 2026-12-18 01:15 (plan 004 drafted, waiting for approval).

## Phase
Phase 1, MVP (ADR 0004, 0005, 0006 superseded by 0011). Plan 001 `plans/001-mvp-context-exchange/`: In progress, T1–T17
done, waiting for AC-7 (first VPS deploy). Plan 002 `plans/002-object-storage/`: In progress, T1–T11 done, waiting for
AC-9. Plan 003: Done, merged into `develop`. Plan 004 `plans/004-deploy-akamai/`: **Waiting for approval**; it closes
plan 001 AC-7 and plan 002 AC-9 on the real server (no staging, owner 2026-12-18).

## Now
Branch `plan/004-deploy-akamai` from `develop`; no remote yet (the owner will push to a private GitHub repository).
- Plan 004 = one Akamai VPS (Linode 4 GB, `sg-sin-2`, Ubuntu 24.04), happy case: `scripts/prod/bootstrap.sh`,
  `scripts/prod/update.sh`, `scripts/smoke_prod.py`, `.github/workflows/check.yml` (fast checks, shellcheck, image
  build), ADR 0012, Akamai runbook in `deploy/CLAUDE.md`. No application code changes.
- The agent never touches the VPS or the owner's accounts: tasks T9–T12 are the owner's.
- Akamai is a trial (credit expires 2027-03-01): teardown before about 2027-02-25 (plan 004 D5.6; auto memory reminds
  from 2027-02-15).
- `python scripts/check.py` GREEN on this branch (2026-12-18 01:14).
- Dev: `scripts/dev/start.cmd` → http://localhost:5173. Port 8080 is taken on this PC: local stack and e2e use 8090.

## Next
1. Owner: review plan 004 and set `Approved` (first line of `requirements.md` and the roadmap row), answering its §9.
2. Agent: T1–T8 in order (`plans/004-deploy-akamai/tasks.md`), `/checkpoint` per group; stop before T9 for the merge
   `plan/004-deploy-akamai` → `develop` → `main` and the owner's push.
3. Owner: T9–T12 on GitHub, Akamai, Cloudflare and the VPS (runbook); DNS waits for the domain.
4. Later: `evals/run.py` (scenario runner), plan 003 `tasks.md` §4 items.

## Waiting for the owner
- Plan 004 approval and its §9: domain name (created later), Akamai Backups on, SSH source, GitHub repository name.
- OAuth metadata lists `client_secret_post`/`basic`, not `none` (SDK default, D4.2): add `none`? (plan 003 I39)
- "account" in the join and connect pages and in `has_account` versus `docs/glossary.md`: allow it or rename
  (a contract change).
- Review of the agent decisions I1–I22 and I34–I40 (plan 003 `tasks.md` §3).
- Sign-in page on the 16" laptop; rate-limit wait as fixed text or in `details`; npm `overrides` vs TS 5.9; in-house
  Markdown renderer vs `react-markdown`.
- Rename `claude-cloud/` to `dev-hub/` in the docs; trim `~/.claude/CLAUDE.md` (`docs/harness.md` §6).

## Recent decisions
- Owner 2026-12-18 (plan 004): Akamai trial VPS, code on personal GitHub, R2 on from the start, no staging, CI fast
  checks only, the owner alone acts on the server.
- Plan 004 D10.6–D10.9 (agent): read-only deploy key, swap and log rotation, actions pinned by SHA, shellcheck image.
- ADR 0011 users, devices and OAuth; ADR 0010 delete project; ADR 0009 branches; ADR 0008 storage (owner).
