# 0018. Continuous deploy: full CI gate, the target's own deploy steps, rollback when the schema is unchanged, alerting

- Status: Accepted
- Date: 2026-12-19
- Decided by: owner, the goal ("fix toàn bộ các nợ kĩ thuật, các issues vừa tìm thấy", after the review of plan 006
  on 2026-12-19: items 1–10). The design below by the agent under rule 4 (plan 006 T11–T14).
- Amends: ADR 0017 (its decision stands; this changes what the gate checks, which `update.sh` runs, what a failed
  start does, which pushes deploy). ADR 0012's "images built on the VPS" stands (item 7 kept for a later plan).

## Context
The review after plan 006 found: CI ran only the fast checks before a deploy (no Postgres migration, no e2e); a
failed start left production down until a restore by hand, and nobody was told unless they watched Actions; the
three backups kept rotated out after three deploys; each deploy ran the `update.sh` of the *running* commit, so a fix
to the deploy steps took effect one deploy late; `main` accepted a force push; a docs-only push restarted production;
the skip compared short commit ids by string; old image tags piled up on the VPS.

## Decision
- **Gate.** `check.yml` runs `check.py --full` (fast checks, server integration tests and migrations against the test
  Postgres, web and Storybook builds), `e2e.py --down` (S1–S18 and the Playwright walks on a fresh stack),
  shellcheck, actionlint 1.7.12 and the sandbox test of the deploy scripts. `deploy.yml` runs only when all pass.
- **The target's deploy steps.** `ci_deploy.sh` and `update.sh` run the `update.sh` *of the commit being deployed*
  (a copy at `scripts/prod/.update-runner.sh`, ignored through the clone's `.git/info/exclude`). `update.sh`
  fast-forwards first, then backs up, builds, checks names, starts: every step is the target's.
- **Clone = what runs.** A failure before the start (backup, build, names check) puts the clone back on the running
  commit (`git reset --hard <old>`, an ancestor of `origin/main`: nothing is lost) and the image tags back on the
  running images (the build moved them).
- **Rollback, only when safe.** Before the deploy `update.sh` tags the running server and proxy images
  `devhub-*:previous` and reads `alembic_version`. If the new version does not start and the revision is unchanged
  (migrations run in one transaction on Postgres, so a failed migration leaves it unchanged), it puts the clone back
  and starts the previous images (a copy of the target's `start.sh` with `DEVHUB_START_NO_BUILD=1`, expecting the
commit in the previous image's label), then still fails the run. It needs both images saved and both revisions read. If the
  revision changed, it stops and asks for a restore: older code on a newer schema is never started.
- **Alerting.** A failed `deploy` run opens the issue "Production deploy failed" (or comments on the open one) with the
  commit and the run link only (the repository is public); the next green run closes it. GitHub's own failed-run
  e-mail still applies.
- **Which pushes deploy.** `scripts/deploy_changes.py` compares the commit the server answers with the target; when
  every changed file (renames counted as delete and add) is outside what production builds or reads (docs, plans, mockups, evals, plugin, contract
  snapshots, harness, CI files, scripts other than `scripts/prod/`, Markdown guides), the run skips the deploy and
  smoke-tests the running version. Anything unknown deploys; a manual run always deploys.
- **Skip compares full ids.** `ci_deploy.sh` resolves the short id the server answers to a full commit.
- **Backups.** `backup.sh` keeps the newest 20 pairs by default, then drops the oldest while `backups/` is over 20 GB
  (a pair holds the whole blob volume, which can reach the storage cache size; the newest pair always stays). Pairs
  were 56–112 KB on 2026-12-19; `update.sh` refuses below 15 GB free.
- **Images.** After a successful deploy `update.sh` removes tags of older versions of `devhub-server` and
  `devhub-proxy`, keeping the running ones and `:previous`.
- **GitHub settings** (owner's account, 2026-12-19): ruleset "main: no force push, no deletion" (no bypass; pushes stay
  fast-forward, no required status check, so `git push origin develop main` still works); Actions require actions
  pinned to a full commit SHA.

## Consequences
- A broken migration or a broken page stops in CI, not on the VPS. A push takes longer to reach production (the
  full checks and e2e, about 10–15 minutes) — accepted for a gate that matches the release rule of ADR 0016.
- A start failure without a schema change costs a short outage, not an outage until someone restores.
- A start failure after a migration still needs the owner (runbook "Restore"); the issue says so.
- Docs-only pushes leave the rail showing the older commit, which is the code that runs.
- The deploy contract between versions: an `update.sh` is started as `sh scripts/prod/.update-runner.sh <full
  commit>` with `DEVHUB_UPDATE_RUNNER=<full commit>` and `DEVHUB_DEPLOY_LOCK_HELD=1`, from the clone's root.
- Backups still live on the VPS disk only; an off-site copy (R2) is a later plan (data retention, the owner's call).

## Alternatives considered
- Automatic `alembic downgrade` on a failed start: downgrades can drop data (0004 refuses with data), never automatic.
- Required status checks on `main`: rejects the owner's single `git push origin develop main`, since the checks of
  that commit run only after the push.
- A path filter on the `push` trigger of `check.yml`: then `deploy.yml` would never see a docs-only push, but also
  never smoke-test, and a docs push after a failed deploy would not retry it; comparing with the running commit does.
- GHCR images built in CI (item 7): the VPS has 3 GB free memory and builds in about a minute; a registry adds a
  credential and a second image path. Kept for when VPS builds become the bottleneck.
