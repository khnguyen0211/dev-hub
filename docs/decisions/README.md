# Decisions (ADRs)

One file per decision that shapes the architecture, a contract, security or the way of working:
`NNNN-<slug>.md` (four digits, next free number, never reused). Smaller decisions stay in the plan that made
them (`tech-design.md` D-sections, `tasks.md` "Decided during implementation").

A decision is never edited to say something else: a new ADR supersedes it, and the old one gets
`Status: Superseded by NNNN`. Create one with the skill `/adr`.

## Format

```markdown
# NNNN. Title in the imperative

- Status: Proposed | Accepted | Superseded by NNNN | Rejected
- Date: YYYY-MM-DD
- Decided by: owner | agent (reviewed by owner on YYYY-MM-DD)

## Context
What forces the decision; facts with sources.

## Decision
What we do, precisely.

## Consequences
What gets easier, what gets harder, what we must now do, how we would undo it.

## Alternatives considered
Each with the reason it lost.
```

## Index

| # | Title | Status |
|---|---|---|
| 0001 | [Build the harness for Claude Code only](0001-claude-code-only-harness.md) | Accepted |
| 0002 | [Stack: FastAPI + PostgreSQL + React/Vite, Docker on a VPS](0002-tech-stack.md) | Accepted |
| 0003 | [Scope the MVP as shared project files between two machines](0003-mvp-shared-project-files.md) | Superseded by 0004 |
| 0004 | [Model a project as context snapshots, builds and test runs, bound to folders](0004-project-model-context-builds-runs.md) | Accepted, partly superseded by 0005 |
| 0005 | [A project is a folder whose structure only its owner changes](0005-project-is-a-folder-owned-structure.md) | Accepted, partly superseded by 0011 and 0013 |
| 0006 | [Machines authenticate with tokens, the owner with a web session; files move through a CLI](0006-auth-machine-tokens-owner-session-cli-transfer.md) | Superseded by 0011 |
| 0007 | [Every server module with tables has a repository; layer rules are enforced by checks](0007-every-module-has-a-repository-layer-rules-are-checked.md) | Accepted |
| 0008 | [Files are stored in a remote S3-compatible bucket first, with the server's disk as the fallback](0008-remote-first-object-storage-with-local-fallback.md) | Accepted |
| 0009 | [Work on branches from develop; develop merges into main; nobody works on develop or main](0009-branches-main-develop-and-work-branches.md) | Superseded by 0016 |
| 0010 | [Delete a project: the owner person only, with its name typed again; rows go, blobs stay](0010-delete-a-project-owner-only-with-its-name.md) | Accepted |
| 0011 | [Users hold roles in projects; devices sign in through the browser](0011-users-hold-roles-devices-sign-in-through-the-browser.md) | Accepted |
| 0012 | [Run production on one VPS, deployed by hand; CI only checks](0012-one-vps-manual-deploy-ci-checks.md) | Accepted; deploy by hand superseded by 0017; backups amended by 0019; stg on the PC removed by 0034 |
| 0013 | [Let a push create the folders it needs when the project allows it; compare names without letter case](0013-a-push-creates-folders-when-the-project-allows-it.md) | Accepted |
| 0014 | [Every error states its cause and its fix](0014-every-error-states-its-cause-and-its-fix.md) | Accepted |
| 0015 | [Builds and runs hold the files of one call, never folders; dev-hub never opens an archive](0015-builds-and-runs-hold-files-dev-hub-never-opens-archives.md) | Accepted |
| 0016 | [Work on develop only; main takes develop when it is tested](0016-one-working-branch-develop-main-takes-tested-develop.md) | Accepted, changed by 0021 and 0028 |
| 0017 | [Deploy every push to main that passes CI, over a forced SSH command](0017-continuous-deploy-from-main-over-a-forced-ssh-command.md) | Accepted; amended by 0018, 0019 (`backup-status`) |
| 0018 | [Continuous deploy: full CI gate, the target's own deploy steps, rollback when the schema is unchanged, alerting](0018-continuous-deploy-gate-rollback-and-alerting.md) | Accepted |
| 0019 | [Back up production daily, with an encrypted off-site copy (restic to R2), checked every day](0019-daily-encrypted-off-site-backups-with-restic.md) | Accepted |
| 0020 | [Move files and delete builds and runs (REST, owner only)](0020-move-files-and-delete-builds-and-runs-from-the-web.md) | Accepted; the reuse of run numbers superseded by 0025 |
| 0021 | [The agent merges tested develop into main; only the owner pushes, enforced in git](0021-agent-merges-develop-into-main-only-the-owner-pushes.md) | Accepted; the merge goes through the gate of 0028 |
| 0022 | [Send invitation e-mails through Resend after the commit, with a visible result and no new dependency](0022-send-invitation-e-mails-through-resend-after-the-commit.md) | Superseded by 0023 |
| 0023 | [Send mail through one small, stateless mail service behind a provider port](0023-one-small-stateless-mail-service-behind-a-provider-port.md) | Accepted |
| 0024 | [The product is shown as DevHub, with the Baton mark and a two-word wordmark; identifiers keep `dev-hub`](0024-the-product-is-shown-as-devhub-with-the-baton-mark.md) | Accepted |
| 0025 | [Never give the number of a deleted run to another run](0025-run-numbers-are-never-reused.md) | Accepted |
| 0026 | [Let only owners write folder descriptions](0026-only-owners-write-folder-descriptions.md) | Accepted |
| 0027 | [Read ANSI and unmarked UTF-16 files as text, and count error lines by one rule](0027-ansi-text-and-one-rule-for-error-lines.md) | Accepted |
| 0028 | [Every risky change is attacked before main, and known gaps have one register](0028-every-risky-change-is-attacked-before-main-and-known-gaps-have-one-register.md) | Accepted, extended by 0029 |
| 0029 | [The harness is shared files plus one configuration, and a script takes it to other projects](0029-the-harness-is-shared-files-plus-one-configuration-and-is-exported-by-a-script.md) | Accepted |
| 0030 | [A client_key repeats only the same call of the same user](0030-a-client-key-repeats-only-the-same-call.md) | Accepted |
| 0031 | [A pull leaves out files that a tool obeys by itself](0031-a-pull-leaves-out-files-that-tools-obey.md) | Accepted |
| 0032 | [Builds and runs are deleted on the web only](0032-builds-and-runs-are-deleted-on-the-web-only.md) | Accepted |
| 0033 | [Here run the tests that a change can break; GitHub runs all of them](0033-here-the-tests-a-change-can-break-github-runs-all.md) | Accepted |
| 0034 | [Two environments, no staging on the PC; image layers by how often they change](0034-two-environments-and-image-layers-by-how-often-they-change.md) | Accepted |
