---
paths:
  - "web/**"
  - "mockups/**"
---
# Web app and mockups

Folder map: `web/CLAUDE.md` (from plan 001). Approved look: the newest approved round in `mockups/`.

- The server decides: the UI renders what the API returns (state, allowed actions) and never re-derives a
  permission or a business rule.
- Server data only through TanStack Query hooks on the generated client; no hand-written fetch to the API.
- Every list has loading, empty and error states; a failed side query (counts, previews) never blocks the
  page.
- Times shown in the viewer's time zone with an absolute value on hover; sizes human-readable.
- Log and evidence viewers render stored text as text, never as HTML.
- Keyboard reachable, visible focus, contrast AA, reduced motion respected; light and dark checked together.
- A screen change is checked in a real browser against its mockup, and the screenshots are looked at.
