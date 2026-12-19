# Plan 006: Continuous deploy of main to production — Tasks

## 0. Conventions and stop points
> Work on `develop` (ADR 0016). Stop point: pushing is the owner's (rule 12; `git push` denied by the harness).

## 1. Tasks

| # | Task | Files | Design | Check | Status | Evidence |
|---|---|---|---|---|---|---|
| T1 | Forced command script | `scripts/prod/ci_deploy.sh` | D2, D5 | shellcheck v0.11.0, `bash -n` | [x] | `SHELLCHECK-OK`, `BASHN-OK` (2026-12-19) |
| T2 | Deploy workflow | `.github/workflows/deploy.yml` | D2, D5 | actionlint 1.7.7 | [x] | `ACTIONLINT-OK` (after fixing one SC2015 note) |
| T3 | VPS: install the copy, add the restricted key | `scripts/prod/ci_deploy.sh` | D8 | sha256 of installed = repo | [x] | both `9e59f392…f555`; `authorized_keys` 2 lines, backup `authorized_keys.bak-ci` |
| T4 | GitHub environment `production` + 4 secrets | `.github/workflows/deploy.yml` | D8 | `gh secret list --env production` | [x] | 4 secrets; branch policy `main`; host key fingerprint `SHA256:HZqAKaSm…3zVIpc` matches the PC's known_hosts; local private key deleted |
| T5 | AC-1 refusals with the CI key | `scripts/prod/ci_deploy.sh` | D6 | 9 commands | [x] | empty, `ls -la`, `deploy`, `deploy xyz1234`, `deploy 12ab`, `deploy *`, `deploy 1c7dba6; rm -rf ~`, all-zero sha, wrong sha → exit 2 |
| T6 | AC-2 real deploy, AC-3 skip | `scripts/prod/ci_deploy.sh` | D5 | `deploy 1c7dba66…` then `deploy 93283c8` | [x] | first: backup `devhub-2026-12-19-123209`, `1c7dba6 → 888d009`, names check clean, `DEPLOYED 888d009`, exit 0; second: "already runs 888d009", exit 0; `smoke_prod.py --commit 888d009` GREEN 9/9 |
| T7 | Docs: ADR 0017, runbook, architecture, security, roadmap | `docs/decisions/0017-continuous-deploy-from-main-over-a-forced-ssh-command.md`, `deploy/CLAUDE.md`, `docs/architecture.md`, `docs/security.md`, `docs/roadmap.md` | D8 | `python scripts/check.py` | [x] | see journal 2026-12-19-1945 |
| T9 | Reviewer findings 1–9: exact commit, detached run, shared lock, status lines only, docs | `scripts/prod/ci_deploy.sh`, `scripts/prod/update.sh`, `.github/workflows/deploy.yml`, `deploy/CLAUDE.md` | D6, D7, D10.3 | shellcheck, actionlint | [x] | `SHELLCHECK-OK`, `ACTIONLINT-OK`; installed copy sha256 `179a647f…97fd` = repo |
| T10 | Sandbox on the VPS (`/tmp`, stub docker, bare origin), then prod skip | `scripts/prod/ci_deploy.sh` | D5, D7 | 6 cases | [x] | asked c2 with tip c3 → deployed c2; secret-like line filtered; lock refuses `update.sh` by hand (exit 1); bad target exit 1; client killed after 5 s → `update.sh` finished, no process left; older c1 → skip; start fails → exit 1 with log path. Prod: `deploy 888d0096…` → "already runs 888d009", exit 0. Sandbox and logs removed |
| T8 | AC-4 first GitHub run, AC-5 manual run | `.github/workflows/deploy.yml` | D9 | Actions → deploy green | [ ] | needs the owner's push of `develop` and `main` |

## 2. Verification
- Owner: `git checkout main && git merge --ff-only develop && git checkout develop && git push origin develop main`;
  Actions shows `check` then `deploy` green; https://dev-hub.cloud rail shows the new commit.

## 3. Decided during implementation
- I1. The refresh of the installed copy runs only when `main` holds the script (the first deploy pulled a `main`
  without it and printed a false warning). Decided by: agent.
- I2. Repository is public now (`gh repo view`, 2026-12-19), not private as STATE said; `workflow_run` filters on
  head repository so fork runs never deploy. Decided by: agent.

- I3. The CI private key was deleted from the PC after T4, so T9's script was tested with the owner's key setting
  `SSH_ORIGINAL_COMMAND` (same script, same user); the forced-command path itself was shown in T5–T6. Decided by: agent.

## 4. For a later plan
- actionlint in `check.py` (needs the owner: a new tool dependency).
- GHCR images when VPS builds get slow.
