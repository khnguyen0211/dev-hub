# 0016. Work on develop only; main takes develop when it is tested

- Status: Accepted (which tests come before `main`: ADR 0033)
- Date: 2026-12-19
- Decided by: owner ("develop -> là nơi develop mọi feature, mọi plan … không tạo branch mới / sau khi dev, test
  xong, sẽ merge từ develop vào main. sau này có cicd cũng sẽ trigger khi main đc merge/push code … project này chỉ
  có một mình tôi develop"); the details below (fast-forward merge, when `main` may take `develop`, urgent fixes)
  by the agent under rule 4.

## Context
ADR 0009 had every piece of work on its own branch (`plan/NNN-<slug>`, `feat/<slug>`, `fix/<slug>`), merged with
`--no-ff` into `develop`, then `develop` into `main`. Plan 005 showed the cost for one developer: the deploy of
2026-12-19 needed two merges, and the docs commits made after it sat on a branch that was never pushed. CI
(`.github/workflows/check.yml`) runs on every push of any branch, so a work branch added no check that `develop`
lacks. Deploy stays by hand from `main` (`scripts/prod/update.sh` refuses any other branch, ADR 0012); a later CD
is meant to start on a push to `main`.

## Decision
- `develop` is the only working branch: every plan, feature, fix, harness and docs change is committed on it. No
  other branch is created (no `plan/…`, `feat/…`, `fix/…`).
- Every commit on `develop` leaves `python scripts/check.py` green (the checkpoint skill already runs it).
- `main` is what is deployed or ready to deploy. It changes only by `git merge --ff-only develop`, so it is always
  a commit that existed on `develop`, and it never holds a commit of its own.
- `main` takes `develop` at a checkpoint where `python scripts/check.py --full` and `python scripts/e2e.py` are
  green and no task group is half done (each group commit of a plan is complete and tested, as G1–G4 of plan 005
  were when they were deployed early).
- An urgent production fix is committed on `develop` like any change and reaches `main` with everything before it.
  When `develop` holds a half-done group at that moment, the agent stops and asks the owner: finish the group first,
  or take its commits out with `git revert` (a new commit, no history rewritten) and put them back after the release.
- The agent merges into `main` only when the owner asks (deploy is the owner's decision); it never pushes,
  amends, rebases, resets or forces (rule 12). The owner pushes `develop` and `main`.
- A future CD (ADR 0012 option B) triggers on a push to `main`; CI keeps checking every push.

## Consequences
- One branch to commit on, one fast-forward to release; `git log main..develop` shows what is not deployed yet.
- Work in progress is on `develop`, which is pushed; `main` alone says what runs in production.
- A half-done plan blocks a release until its group is finished: task groups stay small and complete.
- `--ff-only` fails if `main` ever got a commit of its own: stop and ask the owner, never force.
- Earlier merge commits (`plan/…` into `develop`, `develop` into `main`) stay in history; nothing is rewritten.
- Undo: a later ADR; going back to work branches needs no change to existing history.

## Alternatives considered
- Keep ADR 0009 (work branches, `--no-ff` into `develop`, then into `main`): isolation that one developer does not
  need, at the price of two merges per change and unpushed branches.
- Trunk only (everything on `main`): one branch less, but then `main` would hold untested work and a push to it
  could not start a CD.
- `--no-ff` merges of `develop` into `main` (a merge commit per release): marks releases, but `main` then holds
  commits `develop` lacks and the next merge is no longer a fast-forward; the journal and STATE record releases.
