# 0029. The harness is shared files plus one configuration, and a script takes it to other projects

- Status: Accepted (extends ADR 0028)
- Date: 2026-12-23
- Decided by: owner asked for it ("đặc biệt chuẩn hóa harness để có thể apply cho những project khác nữa"); the design by the agent under
  rule 4

## Context
ADR 0028 left a list in `docs/harness.md` section 7 of what to copy by hand. The second review of that change found it incomplete (five
files missing) and the "copy as it is" files tied to this project: branch names, code folders, lanes, ADR numbers, product words. It also
found that the gate named only a part of itself as risky, that a diverged `main` was called ready, that a promise was proven by any file,
and that 28 of 45 deliberate errors in the gate were seen by no test. The lenses were written for a service with a database: a replay on
the first deploy scripts had to reread two of them, and none asked what remains when a step stops halfway.

## Decision
1. **Two kinds of files.** *Shared* files are the same in every project and hold no word of one. *Starter* files are written once and then
   belong to the project. What is special to a project and read by a shared file stands in `.claude/harness.json` (branches, code, lanes,
   commands to ask about, risky paths), read by `scripts/checks/harness_config.py` and `hooklib.config`.
2. **`scripts/harness_export.py`** writes them (`--set small` or `full`), remembers what it brought in `.claude/harness-files.json`, updates
   on a second run only what nobody changed there, and never replaces a file of the project.
3. **A machine keeps it so.** `test_harness_export.py` looks for words of this project in what is exported and for named files that do not
   come along; `check.py --full` exports into an empty repository, runs the checks there and lets the gate refuse and merge.
4. **Lenses for any product.** Nine instead of seven: "Halfway" and "Surroundings" are new, "Life", "Growth" and "Real input" are worded
   for anything that lasts, grows or measures. The attacker names the three that weigh most. Rules say what to leave, when to stop, and
   that a shown finding is never talked down.
5. **The attacker reads the plan last**, and the project's own review points stand in `docs/conventions.md`, not in the agent.
6. **The git rule stands in one place**, `docs/workflow.md` section 6. A team with pull requests uses their approval instead of the two
   registers that need one writer and stable hashes.

## Consequences
- An improvement made here reaches another project by running the export again. An improvement made there must be brought back by hand.
- A shared file must stay free of this project's words; the test says so at once.
- `check.py --full` takes about a minute longer in its harness lane, next to the slower server lane.
- The review of this change tried the export on projects that had files of their own; what it found is built in (own `settings.json` or hooks
  folder without the guard is red, files that were too large before may only shrink, other encodings are left alone).
- The machine proof is in an empty repository only. The first real project will find more.
- Undo: delete the script, its template folder, its test and the step; the configuration stays useful by itself.

## Alternatives considered
- A Claude Code plugin with the skills and hooks: updates by itself, but the checks, documents and git hook have to live in the repository,
  so there would be two ways to install one harness. Possible later for the skills alone.
- A template repository: good for a new project, no use for an existing one, and no way to bring an update.
- Narrow the risky paths, as the review proposed (14 of the last 17 commits were risky): measured over 80 commits it is 32, and those 14 were
  plan 009, which was risky work. One review covers a range, so the price is one run for each release, not for each commit.
- A shared folder or submodule used by all projects: one change could break the checks of every project at once.
