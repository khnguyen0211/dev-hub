**Status:** Waiting for owner check — 2026-12-19 — owner waived the approval gate ("plan và cách bạn implement, tôi sẽ review sau"); built, VPS side verified with the CI key (real deploy `1c7dba6 → 888d009`); first GitHub Actions run needs the owner's push

# Plan 006: Continuous deploy of main to production — Requirements

> Phase 1. Production runs since plan 004 (ADR 0012, manual `update.sh`); ADR 0016 named CI/CD on `main` as the
> next step. Every release was the same manual steps.

## 1. Request
Owner, 2026-12-19: "next step, tôi đang muốn implement phân CICD cho project này … khi code được merge / push vào
nhánh main, cicd sẽ chạy, và tự deploy lại ứng dụng. Cần cover được tiêu chí trên, các case cơ bản nhất. Bạn có
quyền ssh vào server và làm mọi thứ vs project này … Còn về plan và cách bạn implement, tôi sẽ review sau."

## 2. Goals
- A push to `main` whose checks pass deploys that code to https://dev-hub.cloud without anyone at a terminal.
- A push whose checks fail deploys nothing. The deploy keeps every safety of `update.sh` (backup, names check,
  commit check) and is checked from outside afterwards.

## 3. Users and scenarios
- S1. Owner releases (`git push origin develop main`): `check` passes → `deploy` runs → production answers the new
  commit → smoke test GREEN.
- S2. A push to `main` fails `check` → `deploy` is skipped.
- S3. Two pushes to `main` close together → one deploy runs, one waits (GitHub keeps one pending run per group; a
  third replaces it, shown cancelled). Each deploys exactly its own commit; one whose commit the server already
  contains skips.
- S4. Owner redeploys by hand: Actions → deploy → Run workflow (branch `main`); refused unless `check` passed on a
  push of that commit.
- S5. A pull request, a fork, or a push to `develop` → no deploy.
- S6. The deploy key is used for anything but `deploy <commit on main>` → refused, nothing runs.
- S7. `update.sh` fails (build, names clash, start) → the run is red with the log; the old version keeps running
  where `update.sh` allows.

## 4. Functional requirements
- FR-1 (S1, S2, S5): `.github/workflows/deploy.yml` runs on `workflow_run` of `check` with conclusion `success`,
  event `push`, branch `main`, head repository = this repository.
- FR-2 (S4): `workflow_dispatch`, accepted only on `refs/heads/main` and only when a successful push run of `check`
  exists for its commit (GitHub API).
- FR-3 (S3): one deploy at a time, never cancelled in progress; on the VPS one lock (`~/.devhub-deploy.lock`) is
  shared by `ci_deploy.sh` and `update.sh` by hand.
- FR-4 (S6): the key is a forced command (`restrict,command=`) running `scripts/prod/ci_deploy.sh`, which accepts
  exactly `deploy <7–40 hex>` for a commit on `origin/main` (exit 2 otherwise).
- FR-5 (S1, S7): the forced command runs `scripts/prod/update.sh <commit>`, which deploys exactly that commit
  (`merge --ff-only`), never a newer unchecked one; `update.sh` without an argument keeps pulling the tip (by hand).
  It runs detached (`nohup`, log in `~/deploy-logs/`), so a dropped SSH session cannot stop it half-way; the client
  gets status lines only (public Actions log). Last line `DEPLOYED <short commit>`; then `smoke_prod.py --commit`.
- FR-6 (S3): when the clone contains the commit and the server answers the clone's commit, it skips the rebuild.

## 5. Non-functional requirements
- Secrets only in the GitHub environment `production` (deployment branch `main`); no IP, login or key in the repo
  (`.claude/rules/deploy.md`). The VPS host key is pinned, not scanned in CI.
- Job timeout 45 min (a cold VPS build of both images takes minutes).

## 6. Out of scope
- Image registry (GHCR) and pulling prebuilt images (ADR 0017 alternative); staging; automatic rollback (going
  back is a restore, ADR 0012); notifications beyond GitHub's own failed-run e-mail.

## 7. Mockup
None: nothing visible changes.

## 8. Acceptance criteria
- AC-1 (S6): every malformed command and a commit not on `main` refused with exit 2 — verified with the CI key.
- AC-2 (S1, S7 path): `deploy <commit>` with the CI key runs `update.sh` and ends `DEPLOYED <commit>`; smoke GREEN —
  verified (`1c7dba6 → 888d009`).
- AC-3 (S3): an older commit on `main` while the server runs a newer one → skip — verified (prod and sandbox).
- AC-6 (S3, S7, FR-3, FR-5): exact commit, lock, dropped client, failure exit — verified in a VPS sandbox (T10).
- AC-4 (S1, S2, S5): the first push to `main` with `deploy.yml` → a green `deploy` run in Actions — owner's push.
- AC-5 (S4): a manual run on `main` → green — owner or agent after AC-4.

## 9. Decisions waiting for the owner
- None blocking. The owner reviews ADR 0017 and this plan afterwards (own words above).
