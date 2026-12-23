# Workflow

How a request becomes shipped code in dev-hub. The rules in `CLAUDE.md` point here.

## 1. Steps and gates

| # | Step | Output | Gate (who approves) |
|---|---|---|---|
| 1 | Understand | Restated request; questions only for what blocks you | — |
| 2 | Brainstorm (design work only) | Options, one recommendation, behaviour changes flagged, in chat | Owner picks; settled ideas become ADRs or plan decisions |
| 3 | Mockup (visible change only) | `mockups/NNN-<slug>/` (skill `/mockup`) | Owner approves the round |
| 4 | Plan | `plans/NNN-<slug>/` with 3 files (skill `/plan`), attacked by somebody who did not write it (`/attack design`; not needed for a small plan without a risky path) | **Owner sets status `Approved`** |
| 5 | Implement | Code, tests, docs, task by task from `tasks.md` | — |
| 6 | Verify | `python scripts/check.py --full`, e2e, scenario evals, screenshots | Evidence in `tasks.md` |
| 7 | Review | `reviewer` subagent on the diff: first tries to break it, then compares it with the plan | Findings fixed, or in `docs/open-points.md`; a row in `docs/reviews.md` |
| 8 | Checkpoint | `/checkpoint`: STATE, journal entry, commit | — |
| 9 | Owner check | Owner tries it | Plan status `Done` |

**How much of this a change needs** follows from what it can damage, not from its size:

| Change | Needs |
|---|---|
| Text, style, a one-line fix without a risky path | Fast checks |
| A feature or fix without a risky path | Tests at the bar of `docs/conventions.md`; a plan when it takes more than one step |
| A risky path (`.claude/harness.json` `risky`: server, contracts, the CLI on the user's files, deploy, the gate itself), with or without a plan | A review by the seven lenses before it reaches `main` (`scripts/to_main.py` asks) |
| A new operation on existing records (delete, move, rename, import, restore) | A plan, or an ADR that was attacked before the code was written; it names the older rules it touches |
| The first production deploy, and later about every fifth plan | `/attack whole` |

A change nobody sees skips 3. A gate is skipped only when the owner waived it in words (quote them), or for a review by a `waived` row
in `docs/reviews.md` with its reason.

## 2. Plans

`plans/NNN-<slug>/` (three digits, next free number, never reused; slug in English kebab-case):

| File | Holds |
|---|---|
| `requirements.md` | Status line, the owner's request quoted, goals, users and scenarios, functional and non-functional requirements, out of scope, acceptance criteria, link to the mockup round |
| `tech-design.md` | Architecture, components, data model, contracts (MCP tools, REST, packet), security impact, failure behaviour, decisions `D1…Dn` with who decided, risks |
| `tasks.md` | §0 conventions and stop points, then ordered tasks, each naming the files it touches (a file it removes as `` `path` (deleted) ``; `scripts/checks/plan_checks.py` checks both once the task is ticked), the design section it covers (`D<n>` or a heading), its check, and its evidence once done |

**Status** is the first line of `requirements.md`: `**Status:** <word> — <date> — <note>`, one of
`Draft` → `Waiting for approval` → `Approved` → `In progress` → `Waiting for owner check` → `Done` (or `Dropped`).
The plan table in `docs/roadmap.md` repeats the same word (`scripts/check.py` compares them).

**Clarity bar.** Planning runs at high effort; implementation may run at lower effort. So a plan leaves no
decision to the implementer: exact paths, names, signatures, schemas, versions (looked up, with the date),
commands, config values, pass and fail criteria, fallbacks and stop points. Words such as "or", "if needed",
"e.g.", "maybe" need the rule that settles them in the same sentence. Every design section is covered by at
least one task.

**While implementing,** something the plan did not settle: take your recommended option, implement it, record
it in `tasks.md` under "Decided during implementation" (`Decided by: agent`), list it in your report. A
design change: update `tech-design.md` in the same commit and write "Changed: …". Never redesign a decided
part silently.

## 3. Contracts

MCP tools, REST endpoints and the context packet (`docs/context-packet.md`) are contracts.

- Changes are **additive**: new optional fields, new tools, new endpoints. Removing or renaming, changing a
  type or a meaning is **breaking**: ADR, version bump, owner approval, and a migration note for clients.
- `contracts/` holds generated snapshots (MCP tool list with schemas and descriptions, OpenAPI). The check
  fails when the code and the snapshot differ; regenerate in the same commit and review the diff as API.
- Designing or changing an MCP tool follows the skill `mcp-tool-design`.

## 4. Verification levels

| Level | What | When |
|---|---|---|
| Fast | Harness guardrails, hook tests, lint, types, unit tests | Every change (`python scripts/check.py`; the Stop hook runs it) |
| Full | Fast + integration tests against Postgres, contract snapshots, API and MCP tests | Before closing a plan step (`--full`) |
| E2E | The stack in Docker; browser tests of the web UI; two simulated machines exchanging through MCP | Before `Waiting for owner check` |
| UI | Every page and state at four widths in both languages against layout rules (in `e2e.py`); on the PC also pictures compared pixel by pixel | A web change, every release |
| Upgrade rehearsal | The production commit's data on the new code, the CLI of today, the way back (`scripts/upgrade_rehearsal.py`) | Before a release |
| Scenario evals | A real Claude Code session with only the dev-hub MCP completes a scenario (`/scenario-eval`) | When an MCP tool or its description changed |

Every feature is tested at the bar of `docs/conventions.md` section Tests: also past the first page, at the stated limit, with a lost
answer and with real input. Only long load runs are their own plan, and then a row in `docs/open-points.md` with a due date. A flaky test is fixed or quarantined with a plan item, never retried
until green.

## 5. Self-review before "done"

- Every task of the step is done with evidence, or moved with the reason.
- The diff contains only this step's change: no debug leftovers, no secrets, no unrelated formatting.
- Layers respected (`docs/architecture.md`, ADR 0007: `python scripts/check.py` runs the architecture
  check), no duplicated logic, no dead code left behind.
- The code matches the plan: the files of each ticked task exist, and any part built differently from
  `tech-design.md` has a `Changed:` note in the same commit (the plan conformance check fails otherwise).
- A web change was opened in a browser with the console read; e2e (S11) fails on any console error.
- Failure paths: what happens when the database, the storage or the network fails mid-way.
- Docs and snapshots updated in the same commit.

## 6. Branches

ADR 0016 (owner, 2026-12-19; supersedes ADR 0009):

| Branch | Holds | Changes by |
|---|---|---|
| `develop` | All work: plans, features, fixes, harness, docs | Commits, each with `python scripts/check.py` green |
| `main` | What is deployed or ready to deploy | `python scripts/to_main.py` only (a `git merge --ff-only develop` behind the gate of ADR 0028) |

- No other branch is created. Start any work with `git checkout develop` (the SessionStart hook prints the branch).
- Release: at a checkpoint with `python scripts/check.py --full` and `python scripts/e2e.py` green and no task
  group half done, the agent runs `python scripts/to_main.py` (ADR 0021, 0028): it refuses while a risky commit has no review or an
  open point is due, else it runs `git merge --ff-only develop` and stays on `main`
  and reports for the owner's review; before the next work it runs `git checkout develop`. The owner pushes (`git push origin develop main`); CI checks every push,
  and a push to `main` that passes deploys itself (ADR 0017, 0018). A release that changes the database schema is pushed alone:
  `update.sh` cannot undo it by itself.
- `git log --oneline main..develop` lists what is not deployed yet.
- `--ff-only` refuses when `main` has a commit of its own: stop and ask the owner, never force.
- An urgent fix goes on `develop` like any change. When `develop` holds a half-done group, ask the owner: finish
  the group, or `git revert` its commits before the release and restore them after.

## 7. Checkpoints and context

A session can end at any time (usage limit, compaction, a closed terminal). So:

- `/checkpoint` closes every step: `docs/STATE.md` overwritten with the new state and the exact next step,
  a journal entry in `docs/journal/`, a commit.
- The Stop hook reminds you when commits are newer than `docs/STATE.md`.
- A new session gets `docs/STATE.md` from the SessionStart hook; `/resume` reads deeper; `/recover` rebuilds
  the state from an earlier transcript when a checkpoint was missed.
