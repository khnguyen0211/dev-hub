---
paths:
  - ".claude/**"
  - "scripts/**"
---
# Changing the harness

Full guide: `docs/harness.md`.

- A hook change starts with its test in `.claude/hooks/tests/`; `python scripts/check.py` must stay green.
- The guard fails closed (`onFailure: block` in `settings.json`): keep its code simple, standard library
  only, and never catch an error in a way that turns a deny into an allow.
- Hooks are run with `python` in exec form (`command` + `args`) so paths with spaces work on Windows.
- A new rule needs `paths:` with folder globs. A new or renamed skill updates the table in `CLAUDE.md`.
- Skills with side effects the owner must start (`/resume`, `/recover`) set `disable-model-invocation: true`.
- What only this project needs in a reusable check goes to `.claude/harness.json`, not into the code of the check.
- A file that `scripts/harness_export.py` calls shared (where the harness has it) names nothing of one project.
- Scripts and hooks stay under 300 lines; shared code goes to `.claude/hooks/hooklib.py` or
  `scripts/checks/`.
- Commit as `feat(harness): …` or `fix(harness): …`.
