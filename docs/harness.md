# Harness

Agent = model + harness. The harness is everything this repository gives Claude Code so it works the way
the owner wants: instructions, path rules, skills, subagents, hooks, checks and state. Built for Claude Code
only (ADR 0001); other agents (Codex, Cursor) are a later extension.

## 1. Components

| Part | Where | Loaded or run | Kind |
|---|---|---|---|
| Rules for every task | `CLAUDE.md` (< 200 lines) | Every session at launch | Instruction |
| Rules for one area | `.claude/rules/<area>.md` with `paths:` | When Read, Write or Edit touches a matching file (Grep and Glob do not) | Instruction |
| Rules for one code folder | `<folder>/CLAUDE.md` (server, web, clients, deploy only) | When a file in the folder is read or edited | Instruction |
| Procedures | `.claude/skills/<name>/SKILL.md` | `/<name>`, or Claude picks it (unless `disable-model-invocation`) | Instruction |
| Independent workers | `.claude/agents/<name>.md` | When spawned | Worker |
| Knowledge | `docs/`, `plans/`, `mockups/` | When read | Context |
| Hard limits | `permissions.deny` + `.claude/hooks/guard.py` (fails closed) | Before every tool call | Guard |
| Sensors | `scripts/check.py` (incl. architecture and plan conformance checks, `scripts/checks/`), tests, `check_on_stop.py` | On demand and at every stop with changed code | Check |
| UI and upgrade sensors | `web/e2e/ui/` (layout rules on every page, pictures on request), `scripts/upgrade_rehearsal.py` (the upgrade and the way back on real data), `server/tests/integration/golden/` (answers that must not move) | `e2e.py`, before a release, `check.py --full` | Check |
| Attack | Skill `/attack` (seven lenses), used by the `reviewer` agent and on every plan (ADR 0028) | A plan before approval, a risky change before `main`, the whole product now and then | Worker |
| Way to `main` | `scripts/to_main.py`, with `docs/reviews.md`, `docs/open-points.md` and the risky paths of `.claude/harness.json` | Each release | Guard |
| State | `docs/STATE.md`, `docs/journal/`, git | SessionStart hook, `/resume` | State |
| Git flow | ADR 0016 (all work on `develop`; `main` by `--ff-only`, run by the agent once `develop` is tested, ADR 0021; `.githooks/pre-push` refuses any agent push), `docs/workflow.md` §6, `CLAUDE.md` rule 12 | SessionStart warns when the branch is not `develop` | Instruction + sensor |

How the slower checks work (plan 009):

- `check.py` runs three lanes side by side (server, web, the rest; `scripts/checks/lanes.py`) and prints in the usual order; `--jobs 1` runs one
  step after another, for a small machine or to rule out that two steps disturb each other.
- The UI check (`npm run e2e:ui`, part of `e2e.py`) must find nothing. The pictures (`DEVHUB_UI_BASELINE=1`) are on one PC only and not in git:
  look at each difference before accepting it. When they are lost, build the web of the last accepted commit in a temporary folder and write them again.
- `upgrade_rehearsal.py --from <commit production runs>` before every release: `/api/v1/meta` names the commit.

## 2. Where new content goes

| Content | Goes to | Not to |
|---|---|---|
| A rule for every task, rarely changing | `CLAUDE.md` | A skill, a doc |
| A rule for one area of code | `.claude/rules/<area>.md` with folder `paths:` | `CLAUDE.md` (costs context every session) |
| A rule a machine can check | A check in `scripts/check.py`, a test, the guard hook, a deny rule | Only words in a doc |
| A repeated sequence of steps | A skill | Spread over docs |
| Design and knowledge | `docs/` | The journal |
| Where things stand now | `docs/STATE.md` (overwritten) | `CLAUDE.md`, `README.md` |
| What happened | `docs/journal/` (append only), git | `docs/STATE.md` |
| Why something is so | `docs/decisions/` | Commit messages only |
| A known defect that stays, something not verified | `docs/open-points.md` with a due date | A journal, a task note, `docs/STATE.md` |
| Which gate a defect got past | `docs/escapes.md` | The commit message only |
| What is special to this project in a reusable check | `.claude/harness.json` | Constants in `scripts/checks/` |
| The owner's personal preferences | `~/.claude/CLAUDE.md`, auto memory | This repository |

## 3. An agent made a new mistake, or a defect got through: fix the harness

A defect found after its step was closed: first a row in `docs/escapes.md` (which gate should have seen it?), and look for its
siblings, the same kind elsewhere. Then ask in order and stop at the first yes:
1. Can a machine block or detect it? → guard hook, deny rule, check, test.
2. Is it true only in one area? → path rule.
3. Is it a step people forget? → a skill, or a step in an existing one.
4. Is it design knowledge? → the right doc.
5. Only if none fits → one short line in `CLAUDE.md`.

Lesson (2026-12-17, ADR 0007): a rule written only in words drifted for a whole plan (no repository layer
in 5 modules, files named in ticked tasks that never existed, a CSP that blocked fonts on every page). The
fix was question 1: the architecture check, the plan conformance check and S11 failing on console errors.
When a design states a structural rule, ask at once how a machine will notice when it breaks.

Lesson (2026-12-23, ADR 0028): checks of form do not find wrong ideas. The 20 defects of plan 009 were built as designed, tested and
reviewed. What finds them is somebody who did not write it and is asked to break it, and a promise that must show its proof. A gate that
finds nothing for a long time is dropped, a class that comes back twice in `docs/escapes.md` gets a stronger one.

## 4. Context budget

| Item | Limit |
|---|---|
| `CLAUDE.md` | < 200 lines, no state, no history |
| A path rule | about 40 lines; points to the full doc |
| A skill | < 500 lines; details in files next to `SKILL.md` |
| `docs/STATE.md` | ≤ 60 lines |
| SessionStart output | STATE + git summary + newest journal title; nothing else |

## 5. Changing the harness

- A hook changes → its tests in `.claude/hooks/tests/` first; `python scripts/check.py` runs them.
- A rule is added → it has `paths:` with folder globs (the check fails otherwise).
- A skill is added or renamed → update the harness table in `CLAUDE.md` and section 1 here.
- Commit as `feat(harness): …` or `fix(harness): …`.
- A new gate is tried on an old commit that it should have stopped, before it counts as a gate (`docs/escapes.md` shows how).

## 6. Owner actions (outside this repository)

| Action | Why |
|---|---|
| Trim `~/.claude/CLAUDE.md` to personal preferences only (language, tone, report style) | Claude Code concatenates user and project instructions without precedence; the global ticket workflow, 200-line split, `./docs` layout and "delegate everything" role contradict this repository and others |
| Review user-level skills that are not used here | Every skill description costs context in every session |
| Delete the folder that sits next to `dev-hub/` under the repository's old name (left by the rename; it holds only `deploy/Caddyfile/`, an empty folder from a bind mount) and the Claude Code project folder of that old name under `~/.claude/projects/`, once nothing is wanted from its transcripts | The repository was renamed to `dev-hub/` (plan 005 FR-15); the old folders are not read any more |

## 7. Taking the harness to another project

Copy the first group as it is, edit the second, write the third anew. Rehearsed on 2026-12-23 in an empty repository (`check.py` green, the
gate refused a risky commit and merged after its review); not yet used in a real project.

| Group | What |
|---|---|
| As it is | Skills `attack`, `adr`, `checkpoint`, `plan` with its templates, `resume`, `recover`; hooks; `scripts/check.py`, `scripts/to_main.py`, `scripts/checks/` `ledger_checks.py`, `plan_checks.py`, `harness_checks.py`, `lanes.py`, `console.py` with `test_ledger_checks.py`, `test_plan_checks.py`, `test_lanes.py`, `test_console.py`, `test_pre_push_hook.py`; `.githooks/`; `docs/workflow.md`, `docs/harness.md`, `docs/conventions.md` section Tests; `docs/open-points.md`, `docs/reviews.md`, `docs/escapes.md` with the rows removed (keep the table of classes) |
| Edit | `.claude/harness.json` (the risky paths first: what can lose data, open access or break a client), `CLAUDE.md` (keep the rules, change purpose and commands), `reviewer` part two, `code_checks.py` (it imports this project's checks: start with `code_steps()` and `full_steps()` that return `[]`), the names in the skills, `CODE_PREFIXES` in `check_on_stop.py`; `contract_checks.py` when there is an OpenAPI file or MCP tools |
| Write anew | Path rules, folder `CLAUDE.md` files, architecture, glossary, security, `e2e.py`, architecture checks |

Then: `git update-index --chmod=+x .githooks/pre-push` (a copy on Windows loses the bit), `git config core.hooksPath .githooks`,
`__pycache__/` in `.gitignore`, a first `whole` row in `docs/reviews.md`.

In an existing project start small: `/attack whole` on what is there, its findings into `docs/open-points.md`, the risky paths, `to_main.py`.
Plans and ADRs follow when the work needs them.
