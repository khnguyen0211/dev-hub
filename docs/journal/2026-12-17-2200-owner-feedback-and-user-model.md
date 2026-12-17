---
kind: checkpoint
thread: owner feedback on the running app; plan 003 scope
date: 2026-12-17 22:00
---

## Summary
The owner used the app from an empty dev and gave feedback, fixed on `fix/web-empty-states`. Then the owner
redefined the identity model: users, not machines, hold roles and tokens; this becomes plan 003, before the
first deploy.

## Decisions
- ADR 0010 (owner): delete a project, owner person only, name typed again; rows cascade, blobs stay.
- Plan 003 scope (owner, 2026-12-17): "không dùng machine để phân quyền & role nữa mà dùng user ... machine chỉ
  là thông tin bổ sung"; invite by email, approve/reject at login; sign-up only through an invitation; copyable
  invite link (no SMTP); roles owner/member; break the contracts before the first deploy; the connect page signs
  in and names the device (MCP OAuth). Supersedes ADR 0006 when the plan is approved.
- Folder Browse… reads names only, no upload; File System Access picker with a folder-input fallback (agent).

## Done
- `fix(web)` empty rows in the machines, members and structure tables; empty-state icon centred (Tailwind
  preflight makes svg a block); disabled buttons faded.
- `feat(web)` Browse… in the folder dialog: `web/src/lib/folder-scan.ts` (+ tests), `folder-dialog.tsx`;
  sub-folders created parent first.
- `feat` delete project: `DELETE /api/v1/projects/{project}?confirm=`, `delete-project-panel.tsx`, tests.

## Evidence
- Verified: `python scripts/check.py` GREEN; server tests 121 passed; vitest folder-scan 4 passed; real browser
  (1917×908, dark and light): empty states, Browse… with a stubbed picker (3 POSTs parent first), delete of a
  throwaway project (wrong name keeps the button disabled, console clean).
- Not verified: the real Windows folder picker by hand (the owner used it and created a tree), the folder-input
  fallback on Firefox/Safari.
- Found: uvicorn `--reload` on Windows hung after a change ("Reloading..." without a restart); dev restarted.

## Next
`/mockup` round 6 for plan 003 (invitations inbox, members by email, sign-up from an invite, connect page,
my devices and tokens), then `/plan` 003.

## Open questions
404 vs 405 for a wrong method; dev `--reload` hang on Windows; `.vscode/`.
