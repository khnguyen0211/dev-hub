---
name: checkpoint
description: Close a step of work so any later session (or another computer) can continue without explanation. Verifies the step, runs the checks, reviews the diff, overwrites docs/STATE.md, writes a journal entry in context-packet format, and commits by explicit path. Use at the end of every step (a task group of a plan, a mockup round, a plan draft, a harness change), when the owner says "checkpoint", "commit", "đóng bước", or before a session ends with work in progress.
argument-hint: "[optional: what the step was, e.g. 'plan NNN tasks T1-T4']"
---

# Checkpoint

One procedure for rules 2, 10 and 12 of `CLAUDE.md`. Step: `$ARGUMENTS` (else infer it from this session).

## Live state
- Branch: !`git branch --show-current`
- Changed files: !`git status --short`
- Last commit: !`git log --oneline -1`
- Local time, for the journal entry's name and `date:`: !`python -c "import datetime; print(datetime.datetime.now().strftime('%Y-%m-%d %H:%M'))"`

## 1. Is the step really done?
- Plan work: every task of the step is ticked in `tasks.md` with its evidence (command + result), or marked
  moved with the reason. A design change is also in `tech-design.md` ("Changed: …").
- Docs of the change are updated (Definition of Done 5 in `CLAUDE.md`).
- Not done → either finish it, or checkpoint it honestly as "in progress" with the exact point reached.

## 2. Check
Run `python scripts/check.py --changed` (add `--full` when the step closes a group of plan tasks) and keep the
result for the journal. Red → fix it within the step; if you cannot, say so in STATE and the journal.

## 3. Review the diff
`git diff` and `git diff --staged`: only this step's changes, no secret, no real personal or customer data,
no debug leftovers. A risky path (`python scripts/to_main.py --look` names the commits) needs the `reviewer` agent before `main`: at the
end of a task group, not of every commit. Its row goes to `docs/reviews.md`, what is not fixed to `docs/open-points.md`. Changes you did not make in this session are not yours: leave them out and mention them.

## 4. Write the state (overwrite)
`docs/STATE.md`, at most 60 lines, sections: Phase · Now (what exists and works, with paths) · Next (numbered,
exact: file, task id, command, stop point) · Waiting for the owner · Recent decisions (pointers only).
Update the date in its first lines. Also update the plan's status line and the roadmap row when the status
changed (same word in both).

## 5. Write the journal entry (append)
`docs/journal/YYYY-MM-DD-HHMM-<slug>.md` with the local time of "Live state" above (or the same command run
now), never a time you guessed: a guessed time once made an older entry look newest. Same time in `date:` and
in STATE's "Last update". Format of `docs/context-packet.md`
(`kind: checkpoint`, `thread:` the plan or topic). Short: summary, decisions (who decided), done (paths),
evidence (verified / not verified: items split by `;`, each with its OP-n of `docs/open-points.md`, or "none"), next, open questions. Point to files; do not copy them.

## 6. Commit
`git add` the explicit paths of this step (never `-A` or `.`), then one commit: Conventional Commits in
English (`feat(server): …`; `.claude/` changes use `feat(harness)` / `fix(harness)`), a body listing what
changed when it is more than one thing, then the attribution trailer the session asks for. Never push.

## 7. Report (in the owner's language)
The commit hash, what the step did, the check result, what was not verified, the next step from STATE, and
open questions last.
