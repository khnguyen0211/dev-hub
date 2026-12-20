---
packet: 0
kind: brief
title: DevHub brand (Baton mark, T2 wordmark, tab title) — everything to change, and how
project: dev-hub
thread: brand-devhub
author: agent for the owner @ dev-pc
created: 2026-12-21
refs:
  - mockups/010-brand-presentation/README.md
  - mockups/010-brand-presentation/round-5/index.html
  - mockups/010-brand-presentation/round-5/assets/brand.js
  - mockups/010-brand-presentation/round-4/assets/brand.css
  - plans/008-invitation-email/tasks.md
  - server/app/modules/invitations/mail_content.py
---

## Summary

The owner approved a new look for the name and icon of the product, as shown to people: the **Baton** mark with the **T2** lettering,
written **DevHub** (one word). This brief says what to change, where, how, in what order and what to leave alone, so that a session can do
it without the conversation behind it. **No code of this brief is written yet**: the web code was tried once and reverted on request (the
owner wanted the mockup first); the mockup is done and approved. The owner waived the plan: *"Tôi nghĩ ko cần plan, cần handoff và mô tả
rõ ràng, đầy đủ là được"* (2026-12-21); this packet replaces `plans/NNN/`.

dev-hub the **project, repository, folder, MCP server name, commands and domain stay `dev-hub` / `devhub`**. Only what people read changes.

## Decisions

Owner (quotes, 2026-12-20/21):
- Name shown as **DevHub**, one word, no space: "ở icon, ghi lại cho tôi DevHub (ko cần khoảng cách)".
- Tab title **`DevHub - <page>`**, no project name: "đơn giản DevHub - Overview … là được và đủ rồi".
- Pick: **T2** (Baton mark + the lettering where "Dev" sits a little high in teal and "Hub" a little low in orange): "T2 vẫn là ổn áp nhất. Tôi chốt lại và sẽ approve icon T2".
- Only presentation changes; nothing with logic: "hoàn toàn ko đụng những nơi có logic".
- Internal tool: no trademark or availability check needed.
- Scope to include the mail feature being finished (plan 008): "hiện tại đang có một plan triển khai feature mail service … có vẻ dev sắp xong rồi".
- No plan, a handoff instead (quote above).

Agent defaults (the owner may override; each is also under "Open decisions"):
- D1. The name lives in one constant, `PRODUCT_NAME`; no component spells it by hand.
- D2. The wordmark rules go into the existing layered `web/src/styles/app.css` ("app-only additions"), not a new unlayered file.
- D3. The tab title is set per route by a small `PageTitle` component (EN and VI).
- D4. Agent-facing text (MCP instructions and tool descriptions, the skill, `DATA_NOTICE`, OpenAPI descriptions) is not changed.

## The design, exactly

The owner's approved reference is `mockups/010-brand-presentation/round-5/` (T2 is its default; the dark bar at the bottom right switches
other options; screenshots in `round-5/screenshots/`, closeups in `round-4/screenshots/`).

**Mark (Baton)**, viewBox `0 0 32 32`, drawn with the page's own tokens so light and dark follow:

```svg
<rect x="4" y="3" width="8" height="21" rx="4" fill="var(--dev)"/>
<rect x="20" y="8" width="8" height="21" rx="4" fill="var(--test)"/>
<path d="M8.5 19.5L23.5 12.5" stroke="var(--ink)" stroke-width="5.4" stroke-linecap="round"/>
```
Size 22 px in the rail and on the sign-in pages.

**Wordmark (T2)**: the face is **Syne ExtraBold (weight 800)**, `letter-spacing: -.035em`, `line-height: 1`, one line, never wrapping.
Size **17 px** in the rail, **19 px** in the sign-in corner (`.login-brand`). "Dev" in `var(--dev)` raised by `translateY(-.12em)`,
"Hub" in `var(--test)` lowered by `translateY(.12em)`, the two words touching (no space). One word to a screen reader.
Contrast (computed): rail 4.76 and 4.69 to 1 on the light surface, 8.7 and 7.2 on dark; sign-in corner 4.36 and 4.30 on the light page
(19 px bold counts as large text, threshold 3 to 1), 9.3 and 7.7 on dark. No animation, so nothing for reduced motion.
In the collapsed rail only the mark shows (`shell.css` already hides `.brand b`).

**Favicon**: the same Baton in one SVG with its own colours, which follow the browser's theme (Chrome and Firefox are expected to honour the media
query in an SVG favicon; Safari may not, in which case it shows the light palette: not tested here). Replaces `web/public/favicon.svg`:

```svg
<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 32 32"><style>:root{--dev:#0A7C83;--ink:#16171A;--test:#C24A17}@media (prefers-color-scheme:dark){:root{--dev:#45C7C3;--ink:#ECEAE3;--test:#FF8048}}</style><rect x="4" y="3" width="8" height="21" rx="4" fill="var(--dev)"/><rect x="20" y="8" width="8" height="21" rx="4" fill="var(--test)"/><path d="M8.5 19.5L23.5 12.5" stroke="var(--ink)" stroke-width="5.4" stroke-linecap="round"/></svg>
```
(Today's favicon has an ink middle bar that disappears in a dark browser: this fixes it.)

**Tab title**: `DevHub - <page>`; the static `web/index.html` title is `DevHub`.

| Route | EN | VI |
|---|---|---|
| `/login` | Sign in | Đăng nhập |
| `/join/:token` | Join | Tham gia |
| `/connect` | Connect | Kết nối |
| `/p/:project/overview` | Overview | Tổng quan |
| `/p/:project/files` | Files | Tệp |
| `/p/:project/builds` | Builds | Build |
| `/p/:project/runs` | Runs | Run |
| `/p/:project/activity` | Activity | Hoạt động |
| `/projects` | Projects | Dự án |
| `/invitations` | Invitations | Lời mời |
| `/devices` | My devices | Thiết bị của tôi |
| `/roadmap` | Roadmap | Lộ trình |

(`/` redirects, no title.) The page names are the ones the rail already uses.

## Scope A: web (`web/`)

### A1. New files

`src/lib/product-name.ts`
```ts
// The name people see: "DevHub", one word (owner, 2026-12-20). Technical identifiers keep their own spelling and are never built from
// this constant: the MCP server name `dev-hub`, `claude mcp add … dev-hub`, `/dev-hub:bind`, `.dev-hub.json`, the `devhub` command.
export const PRODUCT_NAME = "DevHub";
```
`src/lib/page-title.tsx`
```tsx
import { useEffect } from "react";
import { useT } from "./i18n";
import { PRODUCT_NAME } from "./product-name";
export function pageTitle(page: string): string { return `${PRODUCT_NAME} - ${page}`; }
export function PageTitle({ en, vi }: { en: string; vi: string }) {
  const page = useT()(en, vi);
  useEffect(() => { document.title = pageTitle(page); }, [page]);
  return null;
}
```
`src/components/layout/Wordmark.tsx`
```tsx
import { PRODUCT_NAME } from "../../lib/product-name";
export function Wordmark() {
  return (
    <b className="wordmark">
      <span className="wm-sr">{PRODUCT_NAME}</span>
      <span className="wm-dev" aria-hidden="true">Dev</span><span className="wm-hub" aria-hidden="true">Hub</span>
    </b>
  );
}
```
Tests: `src/lib/page-title.test.tsx` (EN gives `DevHub - Overview`, VI gives `DevHub - Tổng quan`, `pageTitle("Runs")` has no project name, `Wordmark`
renders the text `DevHub` once and two `aria-hidden` spans; use `I18nProvider lang="en"|"vi"`, no router needed).

### A2. Changes to existing files

| File | Line (today) | Change |
|---|---|---|
| `index.html` | 7 | `<title>DevHub</title>` |
| `public/favicon.svg` | all | the favicon above |
| `src/components/layout/BrandMark.tsx` | all | the Baton above (`size = 22` default, `viewBox="0 0 32 32"`, `strokeWidth`/`strokeLinecap` camel-cased); update the header comment |
| `src/components/layout/Rail.tsx` | 13, 61–62 | import `Wordmark`; `<BrandMark />` then `<Wordmark />` in place of `<b>dev-hub</b>`; keep the `.ver` span |
| `src/features/auth/sign-in-frame.tsx` | 17 | `<BrandMark size={22} /><Wordmark />` |
| `src/features/auth/sign-in-frame.tsx` | 26 | `{PRODUCT_NAME} {version?.text ?? ""}` |
| `src/main.tsx` | fonts block | `import "@fontsource/syne/800.css";` (after the IBM Plex imports) |
| `.storybook/preview.tsx` | fonts block | the same import, so stories render the wordmark |
| `src/styles/app.css` | end | the CSS below |
| `src/routes.tsx` | `shell`, routes | `shell(page, title, ide)` and `outside(page, title)` helpers rendering `<PageTitle {...title} />`; a title per route (table above) |
| `src/components/layout/SignOutDialog.tsx` | 13 | ``t(`Sign out of ${PRODUCT_NAME}?`, `Đăng xuất khỏi ${PRODUCT_NAME}?`)`` |
| `src/components/ui/FileKindPanel.tsx` | 29, 37, 38 | `dev-hub` → `${PRODUCT_NAME}` in the three strings (line 1 is a comment: leave) |
| `src/features/auth/login-page.tsx` | 27 | label `About ${PRODUCT_NAME}` / `Về ${PRODUCT_NAME}` |
| `src/features/auth/relay-illustration.tsx` | 20, 65–66 | the hub node text `{PRODUCT_NAME}`; the diagram description |
| `src/features/connect/connect-stage.tsx` | 21, 26 | the `aria-label` and the hub node text |
| `src/features/devices/devices-page.tsx` | 62 only | "opens a `${PRODUCT_NAME}` page" (**lines 30–31 stay `dev-hub`**: the command and the name the user picks in `/mcp`) |
| `src/features/roadmap/roadmap-page.tsx` | 12 | phase 3 title: `other apps read ${PRODUCT_NAME}` / VI |
| `src/features/runs/runs-page.tsx` | 111 | `removed from ${PRODUCT_NAME}` / VI |
| `src/components/layout/rail.test.tsx` | 31, 34 | `"Sign out of DevHub?"` |
| `e2e/s11-review.spec.ts` | 84 | `toContainText("DevHub does not open archives")` |
| `package.json`, `package-lock.json` | | `@fontsource/syne` **5.3.1**, exact pin (`npm install --save-exact @fontsource/syne`); OFL; **a new dependency: owner decision O1** |

Every file that gains `PRODUCT_NAME` imports it from `lib/product-name` (`../../lib/product-name` at these depths) next to its `lib/i18n` import.

CSS for `src/styles/app.css` (components layer; `.brand b.wordmark` has the higher specificity, so it beats `.brand b` of `components-core.css`
and `.login-brand b` of `login.css` in the same layer):
```css
/* DevHub lockup (mockup 010 round 5, T2): the Baton mark and a name whose two words sit offset in height. */
.brand b.wordmark, .login-brand b.wordmark {
  display: inline-flex; align-items: baseline; flex: none; white-space: nowrap;
  font-family: "Syne", var(--sans); font-weight: 800; font-size: 17px; line-height: 1; letter-spacing: -.035em; color: var(--ink);
}
.login-brand b.wordmark { font-size: 19px; }
.wordmark .wm-dev { color: var(--dev); transform: translateY(-.12em); }
.wordmark .wm-hub { color: var(--test); transform: translateY(.12em); }
.wordmark .wm-sr { position: absolute; width: 1px; height: 1px; overflow: hidden; clip-path: inset(50%); white-space: nowrap; }
```

### A3. Not changed in `web/`

`src/api/api-types.ts` (generated), `src/lib/api.ts` (`X-DevHub-Request`), `devices-page.tsx` lines 30–31, every `devhub …` command in the pages,
comments that name the repository, `package.json` `name`.

## Scope B: the invitation e-mail (plan 008) — before its T12

Plan 008 has **T1 to T11 done and committed** (`4b74c79`, status Waiting for owner check, 2026-12-21); **only T12 is left, the owner's production switch-on**,
which the owner may do at any moment. Nothing real has been sent yet, so
change the template **before T12**: the first message that leaves production already says DevHub, and the deliverability check is done once.
`server/app/modules/invitations/mail_content.py` (191 lines, a plan 008 file; its line numbers below were re-read after `4b74c79`, which changed only documents, and still match):

| Line | Today | Change |
|---|---|---|
| 53 | subject `… on dev-hub · … trên`… | `f"{who} invited you to {name} on DevHub · {who} mời bạn vào {name}"` |
| 66, 84 | text part `… on dev-hub.` / `… trên dev-hub.` | `DevHub` |
| 96, 189 | `Sent by dev-hub for …` | `Sent by DevHub for …` |
| 108–114 | `MARK`: three coloured cells and `dev-hub` in monospace | one line: `<span class="mdev" style="color:#0A7C83">Dev</span><span class="mhub" style="color:#C24A17">Hub</span>` inside a `<div style="margin:0 0 20px;font:900 21px/1 'Arial Black',Arial,Helvetica,sans-serif;letter-spacing:-.03em">` |
| 102–107 `DARK` | has `.acc` | add `.mdev{color:#45C7C3!important}.mhub{color:#FF8048!important}` |

What an e-mail cannot carry (hence the difference from the web): **no image** (plan 008 rule: no images, no tracking, no attachment), **no web
font** (Syne cannot load), **no vertical offset** (Outlook ignores it). So the e-mail shows the name as two bold system-font words in the two
colours of the mark; the **Baton is not in the e-mail** unless the owner allows an image (O2). The mockup of this is
`round-5/email/invitation-email.html`.

Also: `server/tests/unit/test_invitation_mail_content.py:27` (the subject), in `scripts/e2e_support/mail_stub.py:17` the stand-in sender `FROM = "dev-hub <invite@example.com>"` becomes `DevHub <…>` (and look in the S19 scenario for the
name), `plans/008-invitation-email/tech-design.md` D5.5 (the subject string: add a "Changed:" line), and `deploy/CLAUDE.md:138,148`
(`DEVHUB_MAIL_FROM=DevHub <invite@dev-hub.cloud>` and `DevHub <onboarding@resend.dev>`). The address part (`invite@dev-hub.cloud`) is the domain:
unchanged. On the VPS the owner sets `.env` with the display name `DevHub` at T12 (no code; the agent never sees the key).

## Scope C: documents and harness

- `web/CLAUDE.md`: Map rows (layout components add `Wordmark`; `src/lib/` add `product-name.ts`, `page-title.tsx`), and one rule: *no visible string spells
  `dev-hub`; use `PRODUCT_NAME`; commands and ids keep their spelling*.
- `docs/design-system.md` (no brand section today): a "Brand" section with the mark, the wordmark rules, colours and contrast, the favicon, the tab
  title and the e-mail exception.
- `docs/glossary.md`: an entry that the product is shown as **DevHub** while `dev-hub` is the repository, the MCP server name, the commands and the domain.
- `mockups/010-brand-presentation/README.md`: already marked Approved; add the commit that implements it when it exists.
- Optional ADR 0024 (short): display name DevHub, identifiers keep `dev-hub`, Syne self-hosted, e-mail without the Baton. Write it once O1 is answered.
- `docs/STATE.md` and a journal entry through `/checkpoint` (the skill); do not edit STATE by hand.

## Scope D: decided to leave as it is (so nobody "fixes" it)

Identifiers: MCP server name (`mcp/server.py:92`), `claude mcp add … dev-hub`, `/mcp → dev-hub`, `/dev-hub:bind`, `.dev-hub.json`, `devhub`, `X-DevHub-Request`,
`DEVHUB_*`, `DevHubOAuthProvider`, `dev-hub.cloud`, the repository and folder names, the plugin's `name` and the marketplace (`dev-hub@dev-hub`).
Agent-facing text: `mcp/server.py` `INSTRUCTIONS` and error `fix` lines, `shared/content.py` `DATA_NOTICE`, the skill, tool descriptions,
`contracts/` (so nothing to regenerate), OpenAPI `title` and field descriptions. `scripts/`, `.github/`, comments, `docs/journal/` and old ADRs.
`docs/developer-guide/` (not the agent's). Mixing "DevHub" prose with the `dev-hub` server name inside one agent prompt would only confuse the agent.

## Open decisions (owner), with the agent's default

| # | Question | Default if not answered |
|---|---|---|
| O1 | Approve the new dependency `@fontsource/syne` 5.3.1 (OFL)? **A stop point: do not install before the answer.** Without it T2 has no font | needed for T2: ask first |
| O2 | An image of the Baton in the e-mail (a hosted image is a request on open, an inline one is an attachment: both against plan 008's rule)? | No image; two coloured words |
| O3 | Change the prose of server errors that may show on the web (`records/problems.py:17,21`, `files/reads.py:97`, `api/downloads.py:15`, `storage/service.py:34`, `shared/actor.py:43`)? Whether each really reaches the web UI is not verified | Leave |
| O4 | Plugin `displayName` and description (`clients/claude-code-plugin/.claude-plugin/plugin.json`): this one is shown in Claude Code's plugin list; needs version 0.3.3 and a `CHANGELOG.md` line | Leave |
| O5 | Version bump of server and web (0.3.0 → 0.3.1; `scripts/checks/version_checks.py` keeps them equal) | No bump in this change |
| O6 | Do the e-mail changes inside plan 008 (its session) or as a separate commit? | A separate commit now (T11 is committed), before T12 |

## Order of work

1. **Plan 008's T11 is committed** (it edited `docs/glossary.md`, `docs/design-system.md`, `web/CLAUDE.md`, `deploy/CLAUDE.md`, the files scope C also edits): read their current text before editing. Start on `develop` (`git checkout develop`).
   **Do scope B (the e-mail) first**: it is small, and it must be in before the owner does T12.
2. E-mail (scope B) in one commit: `feat(server): the invitation e-mail says DevHub`; before T12.
3. Web (scope A) in one commit: `feat(web): DevHub brand: Baton mark, T2 wordmark, tab title per page, favicon`. Independent of the e-mail (needs O1).
4. Docs (scope C) in the same commits as the code they describe (the repo's definition of done), then `/checkpoint`.
5. Never push; `git add` by explicit path; `python scripts/check.py` green before each commit (rules 12 and 13 of `CLAUDE.md`).

## Evidence

Verified:
- Mockup: 30 captures of round 5 (1280, 1440, 1920 px; light and dark), no console error, tab titles as specified, no visible `dev-hub` left outside commands.
  T2 is the default of `round-5/` and shows the approved result.
- A first web attempt (since reverted, every file restored by path, `git status` clean outside the mockup folder) passed: `tsc --noEmit`, ESLint on the touched
  folders, and `vitest` for the 4 new tests and the 4 rail tests. Its code is the A1 and A2 snippets above, except the CSS: it was put in a separate
  unlayered `brand.css` because `main.css` was being edited by another session.
- The line numbers in A2 and B were re-read on 2026-12-21 and match the files.
- Contrast ratios computed from the token values.

Not verified (do these):
- The wordmark rules in the **layered** `app.css` (D2): that `.brand b.wordmark` wins over `.brand b` and `.login-brand b` was reasoned from specificity, not run.
- The real web in a browser: rail at 1280, 1440, **1536** (the open web nit: the name used to wrap into two lines there; `white-space: nowrap; flex: none`
  should end it), 1920; the collapsed rail; light and dark; EN and VI; the sign-in page at 390 px (the stage shrinks to a brand strip: `login.css` line 87+);
  the connect and join pages; the favicon in a light and a dark browser; the tab title on each route.
- `python scripts/check.py --full`, `python scripts/e2e.py` (S11 line 84 changes; `web/e2e/login-fit.spec.ts` must still pass with the taller brand line), the Docker image build
  (`npm ci` with the new lock), Storybook build.
- The e-mail in two real clients (this is plan 008's T12, with the owner).
- Bundle weight of the Syne file (`npm run build` output): not measured.

## Next

1. Owner: answer O1 (and, if wanted, O2 to O6). 2. Implementer: step 1 of "Order of work", then scope A, then B, then C, with the checks above.

## Open questions

- O1 to O6 above.
- Mockup folder number: it is `010-brand-presentation` only because plan 008's notes keep "plan 009" for password reset; no plan exists for this work, so the number is free to keep.
