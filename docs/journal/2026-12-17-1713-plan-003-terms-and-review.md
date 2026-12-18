# 2026-12-17 17:13 — Plan 003 rewritten: one set of terms, review findings answered

## Goal
Owner: "review thêm một lần nữa, đặt biệt là tech-design, architecture cần đủ solid … make sure ko mắc phải các lỗi
cơ bản về architecture"; then "member là owner là role của user đối với project … dùng lại user … ko đẻ ra thêm khái
niệm account"; "update lại mọi nơi đang bị sai sót … vision, target … nếu thay đổi lớn quá, cân nhắc clear và tạo plan
mới".

## Done
- `docs/glossary.md` (new): user, role (owner/member of a project), users of a project, admin, invitation, device,
  agent, workspace; "the owner" in the harness vs the project role. Linked from `CLAUDE.md` "Read first".
- ADR 0011 written; ADR 0006 superseded, ADR 0005 partly; index updated.
- `docs/vision.md`: vision, users table (roles per project, devices, agents), phase 1 and phase 2 scope; README and
  `CLAUDE.md` intros; roadmap phase 2 aligned.
- Plan 003 kept as plan 003 (nothing implemented, same scope; a new number would leave two plans for one feature)
  and its three files rewritten: modules `users` (renamed `identity`), `devices`, `oauth`, `invitations`,
  `projects/project_users.py`; `GET /me` without counts (no cycle); `insert_or_conflict`; web-session-only routes
  incl. connect approval; public clients only; scope and resource defaults; refresh reuse and code replay under row
  locks; log redaction; rules A1–A12 each with its check; task groups G1–G4 with the expected red window; every file
  that names machines assigned to a task. Reviewer findings 1–28 mapped in tech design D12.
- Mockup README: terms note (pages kept as approved).

## Verified
- `python scripts/check.py`: GREEN (docs only).
- SDK facts used by the design read in `server/.venv` (`mcp==2.3.0`): register mints UUID and default secret,
  issuer must be https or loopback, revoke needs matching `client_id`, `validate_scope(None)` returns None.
- Today's code has the `identity` ↔ `projects` import cycle and `runs` reaching `self.projects.identity` (T2 fixes).

## Not verified
- Claude Code's real registration body (AC-4, owner). Nothing implemented.

## Open
- Owner: approve plan 003; requirements §9.8 refresh grace window (recommend 60 s, one rotation back).
