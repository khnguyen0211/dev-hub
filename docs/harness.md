# Harness

Agent = model + harness. The harness is everything this repository gives Claude Code so it works the way
the owner wants: instructions, path rules, skills, subagents, hooks, checks and state. Built for Claude Code
only; other agents (Codex, Cursor) are a later extension.

## 1. Components

| Part | Where | Loaded or run | Kind |
|---|---|---|---|
| Rules for every task | `CLAUDE.md` (< 200 lines) | Every session at launch | Instruction |
| Rules for one area | `.claude/rules/<area>.md` with `paths:` | When Read, Write or Edit touches a matching file (Grep and Glob do not) | Instruction |
| Rules for one code folder | `<folder>/CLAUDE.md` | When a file in the folder is read or edited | Instruction |
| Procedures | `.claude/skills/<name>/SKILL.md` | `/<name>`, or Claude picks it (unless `disable-model-invocation`) | Instruction |
| Independent workers | `.claude/agents/<name>.md` | When spawned | Worker |
| Knowledge | `docs/`, `plans/`, `mockups/` | When read | Context |
| Hard limits | `permissions.deny` + `.claude/hooks/guard.py` (fails closed), `.githooks/pre-push` | Before every tool call, every push | Guard |
| Sensors | `scripts/check.py` (harness checks, then the project's own in `scripts/checks/code_checks.py`), tests, `check_on_stop.py` | On demand and at every stop with changed code | Check |
| Slower sensors | The levels of `docs/workflow.md` §4; what they are here: `docs/conventions.md` section Tests | Before a step closes, before a release | Check |
| Attack | Skill `/attack` (a set of lenses), used by the `reviewer` agent and on every plan | A plan before approval, a risky change before the release, the whole product now and then | Worker |
| Way to the release branch | `scripts/to_main.py`, with `docs/reviews.md`, `docs/open-points.md` and the risky paths | Each release | Guard |
| What is special to this project | `.claude/harness.json` (branches, code folders, commands to ask about, lanes, risky paths) | Read by the checks and hooks | Configuration |
| State | `docs/STATE.md`, `docs/journal/`, git | SessionStart hook, `/resume` | State |
| Git flow | `docs/workflow.md` §6, the one place of the rule | SessionStart warns when the branch is not the work branch | Instruction + sensor |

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
| What is special to this project in a reusable check | `.claude/harness.json` | Constants in `scripts/checks/` or a hook |
| The owner's personal preferences | `~/.claude/CLAUDE.md`, auto memory | This repository |

## 3. An agent made a new mistake, or a defect got through: fix the harness

A defect found after its step was closed: first a row in `docs/escapes.md` (which gate should have seen it?), and look for its
siblings, the same kind elsewhere. Then ask in order and stop at the first yes:
1. Can a machine block or detect it? → guard hook, deny rule, check, test.
2. Is it true only in one area? → path rule.
3. Is it a step people forget? → a skill, or a step in an existing one.
4. Is it design knowledge? → the right doc.
5. Only if none fits → one short line in `CLAUDE.md`.

What earlier defects taught:

- **A rule written only in words drifts.** A structure that a design fixed was missing in five modules after one plan, and ticked tasks named
  files that never existed. When a design states a structural rule, ask at once how a machine will notice when it breaks.
- **Checks of form do not find wrong ideas.** Twenty defects had been built as designed, tested and reviewed. What finds them is somebody who
  did not write it and is asked to break it, and a promise that must show its proof.
- **A gate has a price.** One that finds nothing for a long time is dropped; a class that comes back twice in `docs/escapes.md` gets a
  stronger one.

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
- A skill is added or renamed → update the harness table in `CLAUDE.md`.
- Commit as `feat(harness): …` or `fix(harness): …`.
- A new slow step of `check.py`, or a new file that one reads → `tests_by_path` in `.claude/harness.json`. A slow step without an entry always runs.
- A new gate is tried on an old commit that it should have stopped, before it counts as a gate (`docs/escapes.md` shows how).

## 6. Owner actions (outside this repository)

| Action | Why |
|---|---|
| Keep `~/.claude/CLAUDE.md` to personal preferences (language, tone, report style) | Claude Code joins user and project instructions without precedence; a workflow, a file-size rule or a `docs/` layout there contradicts the one of a project |
| Review user-level skills that are not used here | Every skill description costs context in every session |

## 7. Taking the harness to another project

`python scripts/harness_export.py <folder of the other repository> --name <project>` (in the repository the harness comes from; standard
library only). Python 3.10 or newer there. It changes nothing in git and never replaces
a file that the project wrote or changed.

| Set | For | What |
|---|---|---|
| `--set small` | A small or existing project, a first try | Five documents, nothing to run: skill `/attack`, agent `reviewer`, `docs/open-points.md`, `docs/escapes.md`, and `docs/conventions.md` with the review points |
| `--set full` (default) | A project that agents work on for months | Also `CLAUDE.md`, the workflow, plans, decisions, state and journal with their skills, the hooks, `check.py` and the gate `to_main.py` |

Each file is of one of two kinds:

- **Shared**: the same in every project, so nothing of one project stands in it (a test looks for such words). Do not edit it there; improve
  it here and run the export again: files nobody changed there are updated (`.claude/harness-files.json` knows them), the ones
  changed or removed there are named and left alone.
- **Starter**: `CLAUDE.md`, `.claude/harness.json`, `.claude/settings.json`, `scripts/checks/code_checks.py`, the registers and the project's documents.
  Written once, then they belong to the project; a file that is already there is kept and named.

Two rules come with it and are not a setting: only the owner pushes, and secrets are never read by an agent. A project that wants another rule
keeps its own `guard_rules.py` and `.githooks/`, and they are no longer updated.

After it, in this order: what it prints (git hook, execute bit, files to join by hand); `.claude/harness.json`, the **risky paths first**: what can lose data,
open access or break a client; the project's own checks in `code_checks.py`; `CLAUDE.md`; then `/attack whole` with its findings in
`docs/open-points.md` and the first `whole` row in `docs/reviews.md`. Path rules, folder `CLAUDE.md` files and plans follow when the work needs them.

A project that has been there for a while keeps what it has: the rules hold for what is written from now on. At the first run
`scripts/harness_fit.py` writes into `harness.json` what stands there in another form (`older_files`: plans, decisions, journal entries, rules,
skills, agents; no longer checked), the files above the size limit (`known_large`, may not grow past that size) and the ones a tool writes
(`generated`); a starter document about something the project already describes becomes a pointer to that document. The run prints each of
them: look whether it is right. To look again, after a merge of older work for example, delete `harness.json`, run the export and fill in your own
entries. A new plan goes directly into `plans/`; a folder of older plans is not looked into. What belongs to the project
is what git lists, so ignored files never count. The harness is for a whole repository: for one folder of a larger one there is `--set small`.

`scripts/checks/harness_rehearsal.py` proves it on every `check.py --full`: it exports into an empty repository and into one with a past, runs
`check.py` there, and lets the gate refuse a risky commit and merge after its review.
