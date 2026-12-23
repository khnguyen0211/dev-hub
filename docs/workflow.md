# Workflow

How a request becomes shipped code. The rules in `CLAUDE.md` point here.

## 1. Steps and gates

| # | Step | Output | Gate (who approves) |
|---|---|---|---|
| 1 | Understand | Restated request; questions only for what blocks you | — |
| 2 | Brainstorm (design work only) | Options, one recommendation, behaviour changes flagged, in chat | Owner picks; settled ideas become ADRs or plan decisions |
| 3 | Mockup (visible change only) | `mockups/NNN-<slug>/` (skill `/mockup`) | Owner approves the round |
| 4 | Plan | `plans/NNN-<slug>/` with 3 files (skill `/plan`), attacked by somebody who did not write it (`/attack design`; not needed for a small plan without a risky path) | **Owner sets status `Approved`** |
| 5 | Implement | Code, tests, docs, task by task from `tasks.md` | — |
| 6 | Verify | The levels of section 4 that the change needs, screenshots | Evidence in `tasks.md` |
| 7 | Review | `reviewer` subagent on the diff: first tries to break it, then compares it with the plan | Findings fixed, or in `docs/open-points.md`; a row in `docs/reviews.md` |
| 8 | Checkpoint | `/checkpoint`: STATE, journal entry, commit | — |
| 9 | Owner check | Owner tries it | Plan status `Done` |

**How much of this a change needs** follows from what it can damage, not from its size:

| Change | Needs |
|---|---|
| Text, style, a one-line fix without a risky path | Fast checks |
| A feature or fix without a risky path | Tests at the bar of section 4; a plan when it takes more than one step |
| A risky path (`.claude/harness.json` `risky`: what can lose data, open access, break a client or a deploy, and the gate itself), with or without a plan | A review by the lenses of `/attack` before it reaches `main`: one for the whole range at the end of a task group, not one for each commit (`scripts/to_main.py` asks) |
| A new operation on existing records (delete, move, rename, import, restore) | A plan, or an ADR that was attacked before the code was written; it names the older rules it touches |
| The first production deploy, and later about every fifth plan | `/attack whole` |

A change nobody sees skips 3. A gate is skipped only when the owner waived it in words (quote them), or for a review by a `waived` row
in `docs/reviews.md` with its reason.

## 2. Plans

`plans/NNN-<slug>/` (three digits, next free number, never reused; slug in English kebab-case):

| File | Holds |
|---|---|
| `requirements.md` | Status line, the owner's request quoted, goals, users and scenarios, functional and non-functional requirements, out of scope, acceptance criteria, link to the mockup round |
| `tech-design.md` | Architecture, components, data model, contracts, security impact, failure behaviour, decisions `D1…Dn` with who decided, risks |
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

A contract is what somebody outside this repository calls, reads or parses: an API, a tool, a command line, a file format, a protocol.
`CLAUDE.md` names the ones of this project.

- Changes are **additive**: new optional fields, new operations. Removing or renaming, changing a
  type or a meaning is **breaking**: ADR, version bump, owner approval, and a migration note for clients.
- Where a snapshot of a contract is kept (`contracts/`), the check fails when the code and the snapshot differ; regenerate in the same
  commit and review the diff as API.

## 4. Verification levels

What each level runs in this project: `docs/conventions.md` section Tests. A project has the levels that its risks need.

| Level | What | When |
|---|---|---|
| Fast | Harness guardrails, lint, types, unit tests | Every change: `python scripts/check.py --changed` (the Stop hook runs it) |
| Full | Fast + tests against the real parts next to the code (database, broker, device, browser) | Before closing a plan step and before the release branch: `--changed --full` |
| End to end | The product as it is delivered, used the way its users use it | Every push, on the machine that stands before a release; here first when the table below says so |
| Upgrade | What is in use today with its real data, moved to the new version and back | Before a release that changes what holds or reads that data, once there are users |
| Agent | When agents are users: one of them does a job with only what the product gives it | When what an agent reads or calls changed |

**What runs where.** `--changed` runs what the change can break: everything that is not released yet is compared with `tests_by_path` in
`.claude/harness.json`, and what was left out is printed. In doubt nothing is left out. The complete run belongs to the machine that
tests every push (CI). What reaches users without waiting for it is in `complete_before_release`.

| The change | On this computer, before the release branch |
|---|---|
| Any | `python scripts/check.py --changed --full`, and every test you wrote or changed, whatever level it is |
| Touches `complete_before_release` (stored data, access, contracts, deploy, what CI does not stop or does not run) | Also the commands that it names. `check.py --changed` prints them, and `to_main.py` refuses until it is told `--tested`: say it only after you saw them green on these commits |
| A project without such a machine | The complete levels, before every release |

A red run there is evidence like any other (below): find out why this computer was green. When the map missed a path, correct the map.

**The bar** for new behaviour, each where it applies: the happy path; the refusals; one more than a page, and the answer says that
there is more; exactly the stated limit and just over it; the same command again after a lost answer, from the client's side; a
second user and a second device; what happens to old records and other holders of them; stopped halfway and started again. Input comes
from the program that really writes it (its encoding, line ends, units and words), rebuilt without customer data.

- Every test is independent and leaves no state behind.
- A test that fixes a surprising behaviour in place is a question for the owner, not a proof that it is right.

Only long load runs are their own plan, and then a row in `docs/open-points.md` with a due date. A flaky test is fixed or quarantined with a plan item, never retried
until green.

### An issue: from evidence to proof

For every bug, finding, open point or complaint, whoever names it. No step is skipped, and the report shows each one.

1. **Evidence.** Reproduce it: the command or steps, what came out, and what should have come out by which document, contract or owner's
   word. Without that it is a suspicion: call it one, look further or write it down as not shown, and change no code for it. A suspicion
   that the evidence refutes is dropped and said so.
2. **Root cause.** Why it happens, shown in the code or by a run, not guessed; why no test or review saw it; and where else the same cause
   works. A fix that starts before this is a patch on a symptom.
3. **Fix the cause**, in every place it reaches. First a test that fails for this reason. No special case for the example that was reported.
4. **Verify the fix.** The steps of 1 again, now with the right result; the new test green, and red without the fix.
5. **Verify the surroundings.** List who uses what was changed (callers, clients, stored data, documents, other projects), and run the
   checks that cover them. Then the levels of the table above. A new problem found here starts again at 1.

The report: evidence, cause, what changed, proof, what was checked around it, what was not. A bug of a closed step also gets its row in
`docs/escapes.md`.

## 5. Self-review before "done"

- Every task of the step is done with evidence, or moved with the reason.
- The diff contains only this step's change: no debug leftovers, no secrets, no unrelated formatting.
- Layers respected (`docs/architecture.md`), no duplicated logic, no dead code left behind.
- The code matches the plan: the files of each ticked task exist, and any part built differently from
  `tech-design.md` has a `Changed:` note in the same commit (the plan conformance check fails otherwise).
- A visible change was looked at where its users see it, with the console or log read.
- Failure paths: what happens when a part next to this one fails mid-way.
- Docs and snapshots updated in the same commit.

## 6. Branches

This is the one place of the git rule; everything else points here. The names are `git` in `.claude/harness.json`; below they are
`develop` (work) and `main` (release). Why: `docs/decisions/`.

| Branch | Holds | Changes by |
|---|---|---|
| `develop` | All work: plans, features, fixes, harness, docs | Commits, each with `python scripts/check.py --changed` green |
| `main` | What is released or ready to release | `python scripts/to_main.py` only (a `git merge --ff-only develop` behind a gate) |

- No other branch is created. Start any work with `git checkout develop` (the SessionStart hook prints the branch).
- Release: at a checkpoint with what section 4 asks for before the release branch green and no task group half done, the agent runs
  `python scripts/to_main.py`. It refuses while a risky commit has no review, an open point is due, the complete tests that section 4
  asks for are not said to be green (`--tested`), or `main` has a commit of its own;
  else it merges and stays on `main`. The agent reports, and runs `git checkout develop` before the next work.
- **Only the owner pushes.** An agent never pushes, amends, rebases, resets, forces or uses `--no-verify`
  (deny rules, `guard.py`, `.githooks/pre-push`). What a push starts (checks, a deploy): the project's `CLAUDE.md`.
- A release that changes stored data in a way the old version cannot read is pushed alone.
- `git log --oneline main..develop` lists what is not released yet.
- An urgent fix goes on `develop` like any change. When `develop` holds a half-done group, ask the owner: finish
  the group, or `git revert` its commits before the release and restore them after.

**A team with pull requests** does not use `docs/reviews.md` and `to_main.py`: a squash or a merge commit changes the hashes that a row
names, and one register with many writers conflicts. There the approval of the pull request is the review (the reviewer runs `/attack
change`), the paths of `risky` go into the platform's required reviewers, and open points may live in the team's tracker.

## 7. Checkpoints and context

A session can end at any time (usage limit, compaction, a closed terminal). So:

- `/checkpoint` closes every step: `docs/STATE.md` overwritten with the new state and the exact next step,
  a journal entry in `docs/journal/`, a commit.
- The Stop hook reminds you when commits are newer than `docs/STATE.md`.
- A new session gets `docs/STATE.md` from the SessionStart hook; `/resume` reads deeper; `/recover` rebuilds
  the state from an earlier transcript when a checkpoint was missed.
