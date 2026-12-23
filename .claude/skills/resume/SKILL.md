---
name: resume
description: Continue earlier work in a new conversation. Reads docs/STATE.md, the newest journal entry and the files they point to, checks them against git, then carries on with STATE's "Next" steps. The owner types /resume, optionally with a note that narrows the scope.
disable-model-invocation: true
argument-hint: "[optional note: scope, limit, what to skip]"
---

# Resume

The SessionStart hook already printed `docs/STATE.md` and the git summary. This skill goes one level deeper
and starts the work. Owner's note: `$ARGUMENTS` (it narrows or overrides STATE's "Next").

## Live state
- Branch: !`git branch --show-current`
- Uncommitted: !`git status --short`
- Last commits: !`git log --oneline -8`
- Newest journal entry (added last; a name's time can be wrong): !`git log --diff-filter=A --format= --name-only -1 -- docs/journal`

## 1. Read, by need
1. `docs/STATE.md` whole, then the newest journal entry whole.
2. What STATE's "Now" and "Next" name: the active plan's three files (the sections named), the ADRs named,
   the `CLAUDE.md` of each code folder you will touch, the docs of the area (table "Read first" in
   `CLAUDE.md`).
3. Not by default: older journal entries, every ADR, whole docs. Open them only when a step needs them.

## 2. Check against reality
- Compare STATE and the journal with `git log` and `git status`. Commits newer than STATE, or files STATE
  says exist but do not: trust git and the files, and say what differs.
- Uncommitted changes from an earlier session: read the diff; finish and commit them as their own step when
  they belong to the plan, never discard them without the owner.
- A claim in the journal marked "not verified" stays unverified until you check it.

## 3. First reply (in the owner's language, three lines)
What you understood the task to be, what you read, what you do now (or what blocks you). Then start: do
not wait for an answer unless something blocks you or the next step needs the owner (a plan not yet
`Approved`, a decision listed under "Waiting for the owner").

## 4. Work
Follow STATE's "Next" in order under every rule of `CLAUDE.md`. Close each step with `/checkpoint`.
