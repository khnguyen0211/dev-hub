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
| T11 | Review items 1–10 (owner 2026-12-19: "fix toàn bộ"): CI gate `--full` + e2e + actionlint + sandbox test; target's `update.sh`; clone put back on failure; rollback when the schema is unchanged; failure issue; skip of non-runtime pushes; full-id skip; 20 backups; old image tags removed | `.github/workflows/check.yml`, `.github/workflows/deploy.yml`, `scripts/prod/update.sh`, `scripts/prod/start.sh`, `scripts/prod/backup.sh`, `scripts/prod/ci_deploy.sh`, `scripts/deploy_changes.py` | ADR 0018 | shellcheck v0.11.0, `bash -n`, actionlint 1.7.12 | [x] | `shellcheck exit 0`, `actionlint 0` (2026-12-19); `check.py --full` GREEN; `e2e.py` S1–S18 + S11 browser GREEN (port 8090) |
| T12 | Sandbox test of the deploy scripts, in the repo and in CI | `scripts/prod/tests/deploy_sandbox_test.sh` | ADR 0018 | cases on Linux (VPS `/tmp`, stub docker and curl, HOME in the sandbox) | [x] | first 12 cases: new `pass 12, fail 0`, old scripts (`888d009` + `be19676` ci_deploy) `pass 3, fail 9` (the test can fail); after the reviewer fixes, 15 cases `pass 15, fail 0`; sandboxes removed |
| T13 | `deploy_changes.py` and its tests | `scripts/deploy_changes.py`, `scripts/checks/tests/test_deploy_changes.py` | ADR 0018 | `python scripts/check.py` | [x] | 12 tests OK (incl. real git); without `--no-renames` the rename test fails |
| T14 | GitHub settings: ruleset on `main`, SHA-pinned actions | — | ADR 0018 | `gh api …/rules/branches/main` | [x] | ruleset 29989915 `["non_fast_forward","deletion"]` on `main`, none on `develop`; `sha_pinning_required: true`; every `uses:` pinned |
| T15 | Reviewer findings 1–9 on T11–T14: design docs, first deploy (new `ci_deploy.sh` installed by hand), `--no-renames`, image tags put back, rollback commit from the image label and the target's `start.sh`, size cap on backups, messages, `GH_REPO` | `scripts/prod/*.sh`, `scripts/deploy_changes.py`, `.github/workflows/deploy.yml`, plan files | ADR 0018 | shellcheck, actionlint, sandbox, unit tests | [x] | see T12, T13; VPS install in T16 |
| T16 | VPS: install the new forced command before the push (review finding 2) | `scripts/prod/ci_deploy.sh` | ADR 0018 | sha256 installed = repo; skip on prod | [x] | both `ac8e2741…3d80`; backup `devhub-ci-deploy.bak-be19676`; `deploy <888d009 full>` → "already runs 888d009", exit 0; `deploy xyz` → exit 2; clone clean, prod `888d009` |
| T8 | AC-4 first GitHub run, AC-5 manual run | `.github/workflows/deploy.yml` | D9 | Actions → deploy green | [x] | owner pushed `main` = `a69489e` (2026-12-19 23:42): `check` run 50512580597 success (4 jobs, 3m41s: full checks, e2e S1–S18 + browser, scripts, images); `deploy` run 50512954349 (`workflow_run`) success: "5 runtime file(s) changed since 888d009", backup, `888d009 → a69489e`, `DEPLOYED a69489e`, smoke GREEN 9/9; manual run 50513497234 (`workflow_dispatch`) success: VPS "already runs a69489e … nothing to deploy", smoke GREEN; VPS clone `a69489e` clean, old `0.1.0` images removed |
| T17 | Found in the first CI deploy: the proxy's `:previous` tag failed ("No such image": containerd store drops the record of an image a running, not-recreated container uses), so rollback would always refuse; save by name then | `scripts/prod/update.sh`, `scripts/prod/tests/deploy_sandbox_test.sh` | D7 | sandbox case 5b | [x] | new `pass 16, fail 0`; `update.sh` of `a69489e`: `FAIL 5b`; compose recreate check in a throwaway project on the VPS: same content → "Running", changed → "Recreate"; running proxy `/srv` md5 = new image; deployed by CI (owner push `503f624`, `check` + `deploy` run 50514401211 success, smoke GREEN): deploy log has 0 "No such image", VPS now holds `devhub-proxy:previous` and `devhub-server:previous` |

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

- I4. Rollback is automatic only when `alembic_version` is unchanged; a migrated database is never run with older
  code (ADR 0018). Decided by: agent.
- I5. The failure alert is one GitHub issue (opened, commented, closed by the workflow), no new service or secret.
  Decided by: agent.
- I6. The ruleset has no required status check: it would refuse `git push origin develop main` (checks run after the
  push). Decided by: agent.
- I7. Default backups 3 → 20 (about 100 KB each today); off-site copies wait for the owner (data retention).
  Decided by: agent, under the owner's "fix toàn bộ".
- I8. Review item 7 (GHCR) not done: no evidence the VPS build is a bottleneck (3 GB free memory, about a minute);
  it adds a registry credential (ADR 0018 "Alternatives"). Decided by: agent; the owner may overrule.
- I9. Review item 9 fixed in `ci_deploy.sh` (resolve the answered id), not by a full id in `/api/v1/meta`: that would
  change a REST contract and the web rail. Decided by: agent.

- I10. A manual run skips the file check only; `ci_deploy.sh` still skips a commit the server already runs (seen in
  AC-5). Kept (idempotent; a down server is redeployed); docs said "always deploys" and were corrected. Decided by: agent.
- I11. `DEPLOY_USER` is a secret, so GitHub masks every "devhub" in the logs (`backups/***-….dump`): cosmetic;
  making it an environment variable would unmask it. Not changed. Decided by: agent.

## 4. For a later plan
- Off-site backups (R2 `backups/` prefix with a lifecycle rule): data retention, the owner's call.
- GHCR images when VPS builds get slow.
