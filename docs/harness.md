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
| The owner's personal preferences | `~/.claude/CLAUDE.md`, auto memory | This repository |

## 3. An agent made a new mistake: fix the harness

Ask in order and stop at the first yes:
1. Can a machine block or detect it? → guard hook, deny rule, check, test.
2. Is it true only in one area? → path rule.
3. Is it a step people forget? → a skill, or a step in an existing one.
4. Is it design knowledge? → the right doc.
5. Only if none fits → one short line in `CLAUDE.md`.

Lesson (2026-12-17, ADR 0007): a rule written only in words drifted for a whole plan (no repository layer
in 5 modules, files named in ticked tasks that never existed, a CSP that blocked fonts on every page). The
fix was question 1: the architecture check, the plan conformance check and S11 failing on console errors.
When a design states a structural rule, ask at once how a machine will notice when it breaks.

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

## 6. Owner actions (outside this repository)

| Action | Why |
|---|---|
| Trim `~/.claude/CLAUDE.md` to personal preferences only (language, tone, report style) | Claude Code concatenates user and project instructions without precedence; the global ticket workflow, 200-line split, `./docs` layout and "delegate everything" role contradict this repository and others |
| Review user-level skills that are not used here | Every skill description costs context in every session |
| Delete the folder that sits next to `dev-hub/` under the repository's old name (left by the rename; it holds only `deploy/Caddyfile/`, an empty folder from a bind mount) and the Claude Code project folder of that old name under `~/.claude/projects/`, once nothing is wanted from its transcripts | The repository was renamed to `dev-hub/` (plan 005 FR-15); the old folders are not read any more |
