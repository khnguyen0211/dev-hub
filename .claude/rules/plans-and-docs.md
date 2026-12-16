---
paths:
  - "plans/**"
  - "docs/**"
  - "mockups/**"
---
# Plans, docs and mockups

Full rules: `docs/workflow.md` (plans, gates, clarity bar) and `docs/harness.md` (where content goes).

- English on disk. Quote the owner's own words (in Vietnamese is fine) when they settle something.
- A plan is a folder `plans/NNN-<slug>/` with exactly `requirements.md`, `tech-design.md`, `tasks.md`. The
  status is the first line of `requirements.md` and the same word is in the plan table of `docs/roadmap.md`.
- `docs/STATE.md` is overwritten, never appended, and stays at 60 lines or fewer. History goes to
  `docs/journal/YYYY-MM-DD-HHMM-<slug>.md` in the context packet format (`docs/context-packet.md`).
- An ADR is never rewritten to change its meaning; a new ADR supersedes it.
- Docs describe what is; designs not yet built stay in their plan.
- Mockups use sample data only (`sample-project`, `dev-pc`, `@example.com`), never real customer content.
