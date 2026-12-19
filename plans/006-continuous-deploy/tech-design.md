# Plan 006: Continuous deploy of main to production — Tech design

> Read with requirements.md and ADR 0017.

## D1. Overview
```
push main ─► check.yml (fast checks, shellcheck, image build) ──success──► deploy.yml (environment production)
                                                                              │ ssh -i DEPLOY_SSH_KEY "deploy <sha>"
                                                                              ▼
                          VPS authorized_keys: restrict,command="~/.local/bin/devhub-ci-deploy"  (= ci_deploy.sh)
                    validate ─► lock ─► fetch ─► sha on origin/main? ─► server has it? ─► nohup update.sh <sha>
                                                                              │ "DEPLOYED <short>"
                                                                              ▼
                                        runner: smoke_prod.py https://dev-hub.cloud --commit <short>
```
Reuses `start.sh` (commit check) and `smoke_prod.py` unchanged; `update.sh` gains an optional commit and the lock.

## D2. Architecture and modules
- `.github/workflows/deploy.yml`: trigger filter (FR-1, FR-2), concurrency (FR-3), SSH step, smoke step.
  Enforced by: `actionlint` run by hand (not in `check.py`: no new dependency); CI runs it on GitHub.
- `scripts/prod/ci_deploy.sh`: the forced command (FR-4–FR-6). Enforced by: shellcheck in `check.yml` (all
  `scripts/prod/*.sh`).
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

## D8. Configuration and deploy
- GitHub environment `production`, branch policy `main`; secrets `DEPLOY_SSH_KEY`, `DEPLOY_HOST`, `DEPLOY_USER`,
  `DEPLOY_KNOWN_HOSTS`.
- VPS: `~/.local/bin/devhub-ci-deploy` (mode 755), one `authorized_keys` line with comment `devhub-ci-deploy`.
- Runbook: `deploy/CLAUDE.md` "Continuous deploy".

## D9. Testing strategy
- Forced command against the real VPS with the CI key: refusals, a real deploy, the skip path (AC-1–AC-3).
- shellcheck and actionlint locally; the first GitHub run is AC-4.

## D10. Decisions
- D10.1 SSH forced command over a pull agent or a registry — ADR 0017. Decided by: agent.
- D10.2 `workflow_run` after `check` instead of a job in `check.yml` (its cancel-in-progress could stop a deploy
  half-way). Decided by: agent.
- D10.3 Deploy exactly the asked commit (`update.sh <commit>`), never the tip: a newer commit may not have passed
  `check` (review finding 1). Changed: was "deploy the tip". Decided by: agent.
- D10.5 Client sees status lines only; full log on the VPS (review finding 4, public repo). Decided by: agent; the
  owner may choose full logs instead.
- D10.4 actionlint 1.7.7 image (`rhysd/actionlint:1.7.7`) only by hand, looked up 2026-12-19. Decided by: agent.

## D11. Risks and open points
- A long VPS build blocks the queue (45 min timeout). Fallback: GHCR images (ADR 0017 alternative).
- `workflow_run` uses `deploy.yml` from the default branch (`main`): a change to it takes effect after it reaches
  `main`.
- First run only: the VPS clone still holds the old `update.sh` (no argument, no lock), so the first deploy pulls
  the tip of `main`; from then on the exact-commit path applies.
