---
kind: checkpoint
thread: plan 003 users, invitations, agent sign-in
date: 2026-12-17 23:41
---

## Summary
The owner read the agent decisions I23–I33 with their options and accepted every recommendation. They are recorded in
plan 003 `tasks.md` §3 ("Owner review") and planned as group G5, T16–T21; plan status back to `In progress`.

## Decisions
- Owner, 2026-12-17: "ok good, tôi đã đọc qua các suggestion của bạn, hoàn toàn hợp lý". I27 b (a public session probe
  `GET /api/v1/auth/session`, additive contract change) and I33 b (503 + `Retry-After` on the OAuth routes when the
  database is down) are approved contract changes; tech design D4.1 and D7 updated.

## Done
- `plans/003-users-and-agent-sign-in/tasks.md`: G5 row, T16–T21, owner review line; `tech-design.md` D4.1, D7;
  `requirements.md` status; `docs/roadmap.md`; `docs/STATE.md`.

## Evidence
- Verified: `python scripts/check.py` GREEN after the plan edits.
- Not verified: nothing of G5 is built yet.

## Next
`docs/STATE.md` section Next, step 0 (T16).

## Open questions
- "account" in the join and connect pages and in `has_account` versus `docs/glossary.md` (not part of I23–I33).
