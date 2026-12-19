# Plan 006: Continuous deploy of main to production — Tech design

> Read with requirements.md, ADR 0017 and ADR 0018 (review fixes, T11–T14).

## D1. Overview
```
push main ─► check.yml (check.py --full, e2e, shellcheck, actionlint, sandbox test, image build)
                 ──success──► deploy.yml (environment production) ─► deploy_changes.py: runtime files changed? ─no─► smoke only
                                                                              │ yes: ssh -i DEPLOY_SSH_KEY "deploy <sha>"
                                                                              ▼
                          VPS authorized_keys: restrict,command="~/.local/bin/devhub-ci-deploy"  (= ci_deploy.sh)
                    validate ─► lock ─► fetch ─► sha on origin/main? ─► server has it? ─► nohup <sha>'s update.sh <sha>
                    update.sh: ff to sha ─► backup ─► build ─► names check ─► start ─fail─► schema same? ─► :previous images
                                                                              │ "DEPLOYED <short>"
                                                                              ▼
                                        runner: smoke_prod.py https://dev-hub.cloud --commit <short>
```
Reuses `smoke_prod.py` unchanged; `update.sh` gains an optional commit and the lock. Changed (T11, ADR 0018): the
gate is the full checks and e2e; the target commit's own `update.sh` runs; a failed start rolls back when the schema
is unchanged; pushes that change nothing production runs are not deployed; a failed run opens an issue.

## D2. Architecture and modules
- `.github/workflows/deploy.yml`: trigger filter (FR-1, FR-2), concurrency (FR-3), skip of non-runtime pushes (FR-8),
  SSH step, smoke step, failure issue (FR-10). Enforced by: actionlint 1.7.12 in the `scripts` job of `check.yml`.
  Changed: was actionlint by hand only (T11; still not in `check.py`, which needs no Docker).
- `.github/workflows/check.yml`: jobs `checks` (`check.py --full` with `deploy/compose.test.yaml`), `e2e`
  (`e2e.py --down` with the Playwright browser), `scripts` (shellcheck, `bash -n`, the sandbox test, actionlint),
  `images` (FR-7). Changed: was the fast checks only (T11).
- `scripts/prod/ci_deploy.sh`: the forced command (FR-4–FR-6); starts the target's `update.sh` copy
  (`scripts/prod/.update-runner.sh`). Enforced by: shellcheck in `check.yml` (`scripts/prod/*.sh`,
  `scripts/prod/tests/*.sh`).
- `scripts/prod/update.sh`: switches to the target's copy, fast-forwards, backs up, builds, names check, starts;
  puts the clone and image tags back before the start, rolls back after it (FR-9). `start.sh`:
  `DEVHUB_START_NO_BUILD=1`, short ids compared by prefix. `backup.sh`: 20 pairs, 20 GB cap (FR-11).
- `scripts/deploy_changes.py` (FR-8), tests `scripts/checks/tests/test_deploy_changes.py` (fake and real git).
- `scripts/prod/tests/deploy_sandbox_test.sh`: 15 cases on Linux with stub docker and curl (T12), run in CI.
- Installed copy outside the clone (`~/.local/bin/devhub-ci-deploy`): exists before `main` carries the script and is
  never replaced mid-run by the pull; refreshed by itself after a deploy when `main`'s copy differs.

## D3. Data model
None.

## D4. Contracts
None (no MCP tool or REST endpoint changes).

## D5. Flows
- S1: as D1. S2: `check` red → `workflow_run` conclusion `failure` → job `if` false → skipped.
- S3: second run waits on `deploy-production`; on the VPS, a commit the running server already contains → "nothing
  to deploy"; otherwise exactly that commit is deployed.
- S6: forced command refuses (exit 2) → `DEPLOYED` line missing → step fails.
- S7: `update.sh` exits 1 → ci_deploy exits 1 → `ssh` exit 1 → step fails (pipefail) with the log.

## D6. Security impact
- New credential in GitHub: bounded by the forced command and `restrict` (no pty, forwarding, agent); the commit must
  already be on `main`. The environment's branch policy blocks nothing for `workflow_run` (its ref is always the
  default branch): the job `if` is the gate; the policy only stops a manual run on another branch.
- Public repository, public Actions logs: the client gets only `update.sh`'s status lines; the full log (names
  check lists project names and paths) stays in `~/deploy-logs/` on the VPS (newest 20).
- Host key pinned in `DEPLOY_KNOWN_HOSTS` (fingerprint compared with the key the owner's PC trusts).
- Input from SSH is split with globbing off, then matched against one form; no `eval`.

## D7. Failure behaviour
- Runner loses SSH mid-run (cancel, timeout, network): `update.sh` runs under `nohup` writing to a file, so it
  finishes; only the `tail` to the client dies. The run is red; the next deploy skips or redeploys. Verified (T10).
- VPS unreachable: ssh fails within 20 s, the run is red, nothing changed.
- Changed (T11, ADR 0018; was "no rollback"): backup, build or names check fails → clone and image tags back on the
  running commit. Start fails and `alembic_version` is unchanged and both images were saved → the previous images
  start again with this commit's `start.sh` (a copy, since the old one may lack `DEVHUB_START_NO_BUILD`); otherwise
  stop and ask for a restore. Every failure: run red, issue "Production deploy failed".

## D8. Configuration and deploy
- GitHub environment `production`, branch policy `main`; secrets `DEPLOY_SSH_KEY`, `DEPLOY_HOST`, `DEPLOY_USER`,
  `DEPLOY_KNOWN_HOSTS`.
- VPS: `~/.local/bin/devhub-ci-deploy` (mode 755), one `authorized_keys` line with comment `devhub-ci-deploy`.
- Runbook: `deploy/CLAUDE.md` "Continuous deploy".

## D9. Testing strategy
- Forced command against the real VPS with the CI key: refusals, a real deploy, the skip path (AC-1–AC-3).
- shellcheck and actionlint locally and in CI; the first GitHub run is AC-4.
- Changed (T12–T13): the sandbox test (AC-7) and `deploy_changes.py` tests (AC-8) run in CI.

## D10. Decisions
- D10.1 SSH forced command over a pull agent or a registry — ADR 0017. Decided by: agent.
- D10.2 `workflow_run` after `check` instead of a job in `check.yml` (its cancel-in-progress could stop a deploy
  half-way). Decided by: agent.
- D10.3 Deploy exactly the asked commit (`update.sh <commit>`), never the tip: a newer commit may not have passed
  `check` (review finding 1). Changed: was "deploy the tip". Decided by: agent.
- D10.5 Client sees status lines only; full log on the VPS (review finding 4, public repo). Decided by: agent; the
  owner may choose full logs instead.
- D10.4 actionlint image `rhysd/actionlint:1.7.12` (newest tag on 2026-12-19), in CI. Changed: was 1.7.7 by hand
  only (T11). Decided by: agent.
- D10.6 Review fixes T11–T14 — ADR 0018, `tasks.md` I4–I9. Decided by: agent under the owner's "fix toàn bộ".

## D11. Risks and open points
- A long VPS build blocks the queue (45 min timeout). Fallback: GHCR images (ADR 0017 alternative).
- `workflow_run` uses `deploy.yml` from the default branch (`main`): a change to it takes effect after it reaches
  `main`.
- First run: the VPS clone still holds the `888d009` `update.sh` (no argument, no lock). Changed (T11): the new
  `ci_deploy.sh` is installed on the VPS by hand before the push, and it starts the target's `update.sh`, so the
  first deploy already uses the ADR 0018 steps; a rollback in it uses the target's `start.sh` copy.
