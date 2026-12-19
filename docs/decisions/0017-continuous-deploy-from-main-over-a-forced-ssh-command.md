# 0017. Deploy every push to main that passes CI, over a forced SSH command

- Status: Accepted
- Date: 2026-12-19
- Decided by: owner, the goal ("khi code được merge / push vào nhánh main, cicd sẽ chạy, và tự deploy lại ứng dụng
  … các case cơ bản nhất"; the agent may SSH to the server and do everything; the owner reviews the plan and the
  implementation afterwards). The design below by the agent under rule 4 (plan 006).
- Supersedes: the "no automatic deploy" and "CI holds no secret and never reaches the VPS" parts of ADR 0012. The
  rest of ADR 0012 (one VPS, images built on the VPS, `update.sh`, no staging) stands.

## Context
ADR 0012 kept production manual: the owner ran `scripts/prod/update.sh` on the VPS after each release. ADR 0016
already made `main` the branch that takes tested `develop` and said CI/CD would trigger on it. Every release since
plan 004 was the same steps (push, SSH, `update.sh`, smoke test), done by hand or by the agent over SSH.

## Decision
- `.github/workflows/deploy.yml` runs when the `check` workflow completes **successfully** for a **push** to `main`
  of this repository (`workflow_run`; never a pull request, never a fork), and by hand (`workflow_dispatch` on
  `main`). One deploy at a time (`concurrency: deploy-production`, never cancelled half-way).
- The job uses the GitHub environment `production` (deployment branches: `main` only), which holds the secrets:
  `DEPLOY_SSH_KEY`, `DEPLOY_HOST`, `DEPLOY_USER`, `DEPLOY_KNOWN_HOSTS` (the VPS host key, pinned; no `ssh-keyscan`
  in CI).
- On the VPS that key is a **forced command** in `~devhub/.ssh/authorized_keys`
  (`restrict,command="/home/devhub/.local/bin/devhub-ci-deploy"`), a copy of `scripts/prod/ci_deploy.sh` kept
  outside the clone. It accepts only `deploy <commit>`, refuses a commit not on `origin/main`, takes the lock that
  `update.sh` also takes, skips when the running server already contains the commit, else runs
  `update.sh <commit>` (backup, fast-forward to **exactly that commit**, names check, build, start, commit check)
  detached under `nohup`, so a dropped SSH session cannot stop it half-way. The client receives status lines only
  (the repository is public, so are its Actions logs); the full log stays in `~/deploy-logs/` on the VPS. It
  refreshes its installed copy from `main` after each deploy.
- A manual run deploys the tip of `main` only when `check` passed on a push of that commit.
- After the deploy the runner runs `scripts/smoke_prod.py https://dev-hub.cloud --commit <deployed>`.
- Images are still built on the VPS (no registry): the real build path of ADR 0012, unchanged.

## Consequences
- Exactly the checked commit is deployed: a newer push whose checks fail or still run never rides along.
- Easier: a release is `git push origin develop main`; production follows within minutes, with the backup and
  checks `update.sh` always made. A redeploy is one click (Actions → deploy → Run workflow).
- Harder: a credential to production lives in GitHub. Its reach is bounded: it can only ask the VPS to deploy a
  commit already on `main`, which anyone who can push to `main` could do anyway. Revoke: delete its line in
  `authorized_keys` (marked `devhub-ci-deploy`) and the environment secrets.
- A failed deploy leaves what `update.sh` leaves (old containers when the build or names check fails; restore from
  the backup otherwise); the run is red and shows the log. Going back is still a restore, never automatic.
- A push that only changes docs or the plugin rebuilds the same images (cached, about a minute, short restart of
  the server container).

## Alternatives considered
- CI builds images to GHCR, the VPS pulls them: faster deploys and no build load on the VPS, but a registry, its
  credential on the VPS, and a second way to make images; worth it when the VPS build becomes the bottleneck.
- A pull agent on the VPS (cron `git fetch` or a webhook receiver): no credential in GitHub, but no CI gate in the
  same place, polling delay, and a listener or timer to keep alive.
- Deploy job inside `check.yml` (`needs:`): that workflow cancels in-progress runs per branch, which could stop
  `update.sh` half-way.
- An unrestricted SSH key in GitHub: one secret leak would give a shell on production.
