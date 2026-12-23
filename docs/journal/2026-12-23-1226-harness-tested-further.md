---
packet: 0
kind: checkpoint
title: The new harness tested further, what is proven and what is left
project: dev-hub
thread: harness-escapes
author: agent @ dev-pc
created: 2026-12-23T12:26+07:00
date: 2026-12-23 12:26
refs:
  - docs/harness.md
  - docs/escapes.md
  - docs/open-points.md
---

## Summary
The owner asked to make sure that the harness change (`88bcea9`) is right, follows best practice and is generic enough for other kinds of
projects. The tests are done but for the second review, which was cut off when the PC was turned off. The improvements they ask for are
not made yet.

## Decisions
None.

## Done
- `docs/open-points.md`: OP-14 to OP-16, found by the replay on the deploy scripts. No harness file changed.

## Evidence
- `python scripts/check.py --full` GREEN on `88bcea9`.
- Held-out replay: the seven lenses on `be19676` (the first deploy scripts: shell and CI, no part of I1 to I20). Of the 8 defects that ADR 0018
  lists as found later: 6 found, one of them in part (`main` unprotected), with all the serious ones; missed: commit ids compared by
  their short form, old images piling up. One run.
- What that reviewer said about the lenses: "Growth" and "Life of a record" are written for an app with a database and had to be reread; no
  lens asks "at each step, which version of each part is running, and what remains if it stops here?" nor "what did the person who did
  this by hand notice that nobody notices now?".
- Compared with the primary documents (code.claude.com `best-practices`, `skills`, `memory`; Anthropic "harness design for long-running apps").
  In line: maker and judge apart, a reviewer in a fresh context, few hard gates, `CLAUDE.md` under 200 lines, skills under 500. Missing in `/attack`:
  a reviewer asked for problems always finds some, and fixing all of them grows needless layers, so it needs a rule for what to leave and
  when to stop; and a judge tends to talk itself out of real findings.
- Not verified: none.

## Next
1. Run the second `reviewer` again on `1974d58..88bcea9` (its result was lost): are the 17 findings of the first review really fixed, and which
   parts of the files that `docs/harness.md` section 7 calls "As it is" are tied to this product, stack, owner or git flow?
2. Make `/attack` generic: lenses 4 and 6 for any lasting thing (record, file, device, deployment, message) and any growth; a new lens for
   stopping halfway and for what runs at that moment; what to skip (style, cases that cannot happen here), when to stop, and no
   talking down of a real finding. Keep it short.
3. Portable files: the branch names, the owner's language and the product's words go to `.claude/harness.json` or to the "Edit" group. Counted:
   `docs/workflow.md` 23 lines and `guard_rules.py` 28 lines with such words, not yet judged one by one.
4. Replay the changed lenses once on `be19676` and once on `cfd7a7f`: nothing found before may be lost. Write both into `docs/escapes.md`.
5. Rows in `docs/reviews.md`, `check.py --full`, `DEVHUB_HTTP_PORT=8090 python -X utf8 scripts/e2e.py --down` (not run yet on this work), `python scripts/to_main.py`.

## Open questions
- Plan 010 for OP-9, OP-10, OP-11 before the next push, or make the repository private? A push publishes the list.
