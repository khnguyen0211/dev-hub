---
kind: checkpoint
thread: plan 003 users, invitations, agent sign-in
date: 2026-12-18 00:54
---

## Summary
The owner asked for the merge: "mọi thứ khá GOOD rồi đấy, merge vào develop đi, trong lúc đó tôi sẽ test dần xem có
issues gì ko". `plan/003-users-and-agent-sign-in` is merged into `develop` (`--no-ff`, 64fb279). The issues the owner
finds while testing go on the new branch `fix/plan-003-local-test`.

## Decisions
- Owner: merge now, and keep testing AC-4 locally.

## Done
- Merged into `develop`; `develop` has the same content as the plan branch.
- Branch `fix/plan-003-local-test` from `develop`; `docs/STATE.md` updated.

## Evidence
- Verified:
  - `git diff plan/003-users-and-agent-sign-in` is empty on `develop`.
  - `python scripts/check.py` is GREEN on `develop`.
  - The dev server answers `/api/health`, `/api/v1/auth/session` and the OAuth metadata with 200 after its reload.
- Not verified: `check.py --full` and the e2e on the merge commit. Its content is the plan branch, which passed both.
- Lesson:
  - The working copy of 13 files showed as modified while their content and blob hash equalled HEAD (OneDrive
    timestamps), and this blocked the checkout. Re-adding the identical files cleared it; nothing was staged.
  - `git merge -F -` does not read stdin: write the message to a file.

## Next
`docs/STATE.md` section Next, steps 1–2.

## Open questions
- Should the OAuth metadata add `none` (D4.2)?
- Should "account" be allowed by the glossary or renamed?
