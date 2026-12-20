# Mockups: how the product name is presented in the web UI

Status: **Approved and built in the web (2026-12-21, ADR 0024): the Baton mark with the T2 lettering** (owner, 2026-12-21: "T2 vẫn là ổn áp nhất. Tôi chốt lại và sẽ approve icon T2"). Rounds 1 to 5 below are the history; the reference to build from is `round-5/` (T2 is its default) and the instructions are in `HANDOFF.md`. Earlier status: Waiting for review (round 1, 2026-12-20). No plan yet: the owner asked to see it first. The number 010 is
used because 009 is kept for the password-reset plan (`mockups/008-invitation-email/README.md`); a plan that takes
this work over may renumber the folder.

## Request

Owner, 2026-12-20: "tôi thấy cái tên dev-hub nó xuất hiện khá nhiều, ngay trên icon, ngay trên tab của web khi mở …
tôi nghĩ vẫn giữ lại là dev hub, nhưng trình bày khác đi, đừng ghi 'dev-hub' như vậy … tôi chỉ muốn thay đổi trên WEB,
trên UI, hoàn toàn ko đụng những nơi có logic" and, after two screenshots (the browser tab with the glyph, the rail
brand): "các nơi show lên UI thế này mới là những nơi tôi muốn update (tìm thêm các chỗ khác xem). Dựa vào các mockup
trước đó, duplicate ra 1 bản mới, rồi thử thay thế xem sẽ như thế nào".

## Scope

- Changes: the **display name** on the web, written **DevHub** (one word, capital D and H; owner, round 2), and the **wordmark** beside the
  glyph (rail, sign-in, join, connect). The tab is `DevHub - <page>` (no project name).
- Does not change: the MCP server name `dev-hub`, `claude mcp add … dev-hub`, `/mcp → dev-hub`, `/dev-hub:…` commands,
  `.dev-hub.json`, the `devhub` CLI, `X-DevHub-Request`, the domain, `contracts/`. Users type or pick these; they are
  identifiers, not presentation.

## Where the name shows to a user (found in `web/src`, 2026-12-20)

| Place | Today | Mockup |
|---|---|---|
| Browser tab title (`web/index.html`) | `dev-hub` on every page | `DevHub - <page>` |
| Favicon (`web/public/favicon.svg`) | three bars, hub bar `#16171A` | Bars (as now) or Tile (on an ink tile) |
| Rail brand (`Rail.tsx`) | glyph + `dev-hub` mono | wordmark A–D |
| Sign-in, join, connect brand and footer (`sign-in-frame.tsx`) | `dev-hub`, `dev-hub 0.3.0` | wordmark; `DevHub 0.3.0` |
| Sign-in label "About …" (`login-page.tsx`) | `About dev-hub` | `About DevHub` |
| Hub node and description of the illustrations (`relay-illustration.tsx`, `connect-stage.tsx`) | `dev-hub` | `DevHub` |
| Sign-out dialog (`SignOutDialog.tsx`) | `Sign out of dev-hub?` | `Sign out of DevHub?` |
| Archive and binary panel (`FileKindPanel.tsx`) | `dev-hub does not open archives` … | `DevHub …` |
| Delete a run (`runs-page.tsx`) | `removed from dev-hub` | `removed from DevHub` |
| My devices, empty state (`devices-page.tsx`) | `a dev-hub page` | `a DevHub page` |
| Roadmap, phase 3 (`roadmap-page.tsx`) | `other apps read dev-hub` | `other apps read DevHub` |
| Invitation e-mail, plan 008 (server side, not web) | `dev-hub` in From, subject, header, footer, text part | same rule; shown in `specimens.html` only |

Not found: a Storybook brand, a manifest, an Open Graph tag. Not looked at: the OpenAPI title and e-mail templates of
the server (not the web).

## Round 1

Entry: `round-1/index.html` (open over http: `python -m http.server` in `mockups/`, then
`/010-brand-presentation/round-1/index.html`).

| Screen | What it shows |
|---|---|
| `specimens.html` | Every place of the table above, now against proposed; options Now, A–D at real size, light and dark, with tab strips for both favicons |
| `app/*.html` | Copy of plan 005 round 2 (Overview, Files, Builds, Runs, Activity, Projects, Roadmap) with the name replaced |
| `auth/*.html` | Copy of plan 003 round 1 (sign-in, join, connect, devices, invitations, members) with the name replaced |

Every copied page has a switcher (bottom right): **Name** Now, A, B, C, D and **Icon** Bars, Tile. The choice is kept in
`localStorage` (`?brand=a&fav=tile` also works). The switcher and `assets/brand.js` exist only in the mockup.

### Design direction

This round restyles nothing: the look is the accepted one (plan 001 round 4 and 5, plan 003, plan 005), so
`ui-ux-pro-max` and `design-taste-frontend` were not run again. The only question is how the name is written next to the
glyph.

- **Signature element (inherited):** the three blocks, dev teal, hub ink, test orange. The wordmark options either leave
  it alone (A, C, D) or answer it (B: "Dev" in the dev colour).
- **Options:** A `Dev Hub` in the UI's sans, semibold. B `Dev Hub`, "Dev" teal and bold, "Hub" regular. C `DEV HUB` in
  tracked mono capitals, like the other labels of the chrome. D `DEV` over `HUB`, two small lines the height of the glyph.
- **Deliberately avoided:** a new logo, a new colour, a hyphen, a lowercase mono wordmark, an invented tagline.

### What the screenshots show (`round-1/screenshots/`, 1280, 1440, 1920 px, light and dark)

- A and B read best at the rail's size; B adds colour but the teal is the same as the "dev" side everywhere else, so it
  suggests "Dev" is a role, which is the glyph's own meaning.
- C is quiet but wide; at 224 px it still fits with the version chip. D is the smallest and the least legible at 12 px.
- **The shipped favicon loses its middle bar in a dark browser theme** (ink on `#35363A`): see the dark tab rows with
  "Bars". The Tile favicon keeps all three bars in both themes. This is independent of the name.
- Console: no error on any of the 41 captures.

### Open for the owner

1. Which wordmark: A, B, C or D (or "Now" with only the text changed).
2. Favicon: keep Bars, or switch to Tile.
3. Tab title order: `Overview · sample-project · Dev Hub` (as in the mockup) or `Dev Hub · …` first.
4. Does the rule "Dev Hub in sentences, `dev-hub` only where a user types it" also cover the invitation e-mail (plan 008)?

## Round 2 (2026-12-20): `round-2/index.html`

Owner, after round 1: "đơn giản DevHub - Overview … ở icon, ghi lại cho tôi DevHub (ko cần khoảng cách)"; then, of the
two-tone name: "phần này tôi thấy khá hay, thử thêm màu sắc vào"; "tại sao chữ dev và hub, chữ thì bold, chữ thì normal?
sao ko cho cả 2 bold luôn?"; of the gradient: "hơi trầm, cũng màu sắc đó, nhưng cho nó sắc sảo hơn một tí".

What changed from round 1 (a copy; round 1 is untouched):

- The name is **DevHub** everywhere it is plain text and in the wordmark. The tab is `DevHub - <page>`, nothing else
  (`DevHub - Overview`, `DevHub - Runs`, `DevHub - Sign in`). Round 1's C (capitals) and D (stacked) are dropped: both need
  a space or two lines.
- Every B variant is bold in both words: the colour already tells "Dev" from "Hub", a second difference in weight only added noise.
- Variants (all next to the unchanged glyph): **A** one colour; **B1** Dev teal · Hub ink; **B2** Dev teal · Hub lighter;
  **B3** Dev teal · Hub orange; **B4** teal to orange, brighter ends, short blend; **B5** "Dev" on a teal block;
  **B6** Dev ink · Hub teal; **B7** like B4 but blended in oklch.
- B4 is the sharper version of the gradient the owner called "trầm": the same two hues, brighter ends (`#009AA3`, `#EB5410`
  in light; `#2FE3DC`, `#FF7B3A` in dark), and a short blend, because teal and orange are opposites and a plain blend turns
  grey in the middle. B7 keeps the blend vivid but passes through green and yellow, so it leaves the palette of the glyph.
- Captures: `round-2/screenshots/` (1280, 1440, 1920, light and dark, 56 files; `wordmarks-zoom.png` is the close-up). No console error.

Open for the owner: which variant (the agent leans to B1 as the quiet default, B4 if colour is wanted); favicon Bars or
Tile (round 1 point 2, unanswered); the e-mail of plan 008 (round 1 point 4, unanswered).

To build later (not in a mockup): the tab title per page needs the web to set `document.title` on each route; today
`web/index.html` holds one fixed title, so `DevHub - Overview` is a small code change, not only a text change.

## Round 3 (2026-12-20): `round-3/index.html`, six new marks with their own lettering

Owner, after round 2: "tôi cảm giác chữ vẫn chưa ưng lắm. nhìn nó quá bình thường … cần một thứ gì đó nổi bật hơn, ko đi theo
rule và font như hiện tại vì khá nhàm chán … thiết kế cho tôi ít nhất 5 icon + chữ text thật là nghệ … lần này cho phép thiết kế
lại cả icon, xem nó thích nghi và adapt đến đâu … phải phù hợp với vibe và vision của dự án".

This round **redraws the icon and the lettering**; the palette (teal dev, ink hub, orange test) and the story stay: the dev side
hands to the hub, the hub hands to the test side. Round 3 is a copy of round 2's screens with a switcher (Mark: Now, B4, 1 to 6).

### Design direction

- **Skills run:** `ui-ux-pro-max` (`--design-system`, typography), `design` logo search (brief, styles), `design-taste-frontend` rules.
  What they returned that was used: logo styles *Hexagonal*, *Abstract Mark*, *Letterform* (marks 6, 2 and 3, 1). What was rejected: the
  generic design system (an FAQ landing pattern, Brutalism), and the logo brief's indigo `#6366F1` (no violet: `design-taste-frontend` rule,
  and the repository's own look). AI image generation was not used (no key); the marks are hand-drawn SVG, which also adapts better.
- **Signature element:** every mark carries the three roles in the product's colours, so the mark is recognisable in one ink or on a
  tile: teal = dev, ink = hub, orange = test.
- **Avoided:** violet, gradients inside a mark, a drawn look-alike of a known logo, a mark that needs more than three shapes.

| # | Mark | Idea | Lettering |
|---|---|---|---|
| 1 | Baton | An H with offset legs, like two runners at a relay handoff; the ink baton is passed between them | Syne ExtraBold, wide, `DevHub` |
| 2 | Loop | Dev to test and back to dev, a figure eight; the hub is where it crosses | Unbounded SemiBold, `devhub`, "dev" teal, "hub" orange |
| 3 | Strata | Revision, build, run: three steps going down, square | Big Shoulders Display ExtraBold, `DEVHUB` |
| 4 | Cursor | Brackets around an agent's cursor (it may blink on a live page, never under reduced motion) | Space Mono Bold, `devhub` |
| 5 | Seal | The stamp of a logbook: a disc split dev / test around one ink point | Instrument Serif, `Dev` + italic orange `Hub` |
| 6 | Port | A bolt head on a test rig and a network node; a port each side, the hub as core | Chakra Petch Bold, `DEVHUB` |

The plain-text name stays **DevHub** in sentences and **DevHub - <page>** in the tab; only the lockup (mark and lettering) differs.

### How each mark adapts (`round-3/logos.html`, 46 captures in `round-3/screenshots/`)

Each card shows: large on light and dark; the favicon at its real 16 px in a light and a dark browser (the favicon file follows the
browser theme with `prefers-color-scheme`, which also fixes the lost middle bar of today's favicon); the rail (224 px); the sign-in
corner; one ink (the teal and orange parts become tints of it); an app tile and a round avatar; a ladder from 16 to 64 px.

- 1, 3 and 6 stay legible at 16 px; 2 reads as an eight at 16 px; 4 is clear at 24 px; **5 needs a simpler drawing (no outer ring) as a
  favicon, which the file does** (`FAV_SHAPES`), because the ring turns to mud under 24 px.
- All six keep their meaning in one ink; the two-colour lettering of 2 and 5 falls back to ink.
- Console: no error; every home page title is `DevHub - Overview`.

### Needs doing if one is chosen (not in a mockup)

- Replace `BrandMark.tsx`, `web/public/favicon.svg`, the wordmark in `Rail.tsx` and `sign-in-frame.tsx`, and set `document.title` per page.
- Self-host the lettering face (the CSP allows fonts from `'self'` only); all six faces are SIL Open Font License.
- Check the width of the rail at 1536 px (the open web nit about a wrapping name); mark 1's lettering is the widest.

### Open for the owner

1. Which mark (or two to refine). The agent's order: **1 Baton**, then **3 Strata**; **5 Seal** if the owner wants the most unusual
   (it is also the furthest from the sharp, dense look of the screens).
2. Keep the lettering as drawn here, or one face for the whole product's wordmark and a different one only for the favicon text.
3. Lowercase and capitals in the lettering (`devhub`, `DEVHUB`) are a design choice of the lockup; confirm they may differ from `DevHub` in sentences.

## Round 4 (2026-12-21): `round-4/index.html`, the lettering of DevHub around the Baton

Owner, after round 3: "Baton khá đẹp, nhưng text DevHub vẫn chưa thực sự ấn tượng. focus vào cái này, rồi tiếp tục phát triển cho
phần text Dev Hub". The mark is fixed (Baton, round 3 mark 1); only the name is explored.

- **A, eight typefaces** in the same plain lockup (`lettering.html`): F1 Syne ExtraBold (round 3), F2 Anybody Black extended, F3 Unbounded
  Black, F4 Archivo Black expanded, F5 Dela Gothic One, F6 Krona One, F7 Bricolage Grotesque condensed, F8 Fraunces Black soft. All are OFL.
  The `ui-ux-pro-max` google-fonts search returned only novelty faces (Iceberg, Slackey), so the list is the agent's own.
- **B, six treatments** (Syne unless said): T1 the H of the word is the Baton (no separate icon); T2 the words sit offset in height, like the
  two legs, teal and orange; T3 T4 in the Anybody face; T4 two lines, the second pushed right; T5 a baton-shaped slash between the
  words; T6 T1 in the Anybody face.
- **Found while drawing:** an outline for "Dev" (tried as T3) is unreadable because the outlines overlap at tight spacing, so it was dropped. The
  Baton drawn as a letter inside the word reads as an "N" when its legs are offset and its baton is steep, so the in-word H has less offset and
  a flatter baton than the icon (`BATON_H`), and still gives up some legibility at 15 px (the legs are thinner than the letters' stems).
- **Reading at rail size (15 px of lettering, 224 px rail):** T2 and F2 hold; T3 and T4 need the lines enlarged to match the icon's height
  (done); T1 and T6 lose their H at small sizes and suit a large lockup (sign-in hero, app tile, a share image) better than the rail.
- Captures: `round-4/screenshots/` (43 files). No console error; every home title is `DevHub - Overview`.

### Open for the owner

1. Which treatment: the agent leans to **T2** (one word, offset like the legs, readable in the rail) for the product, and **T3** (stacked,
   extended) as the lockup for square places such as an app tile or the sign-in hero; **T6** is the most conceptual but needs a large size.
2. Which face for it: Anybody (F2, sporty and wide) or Syne (F1, odder), or the soft serif F8 for a quieter mark.
3. Colour of the name: ink only, or teal and orange as in T2 and T5.

## Round 5 (2026-12-21): `round-5/index.html`, the pick applied to the mockups

Owner: "T12 khá ấn tượng đấy, thử apply vào web xem thế nào", then, after a first attempt in the web code was reverted:
"tôi kêu apply logo này lên mockup mà ??". So this is **mockup only**: nothing in `web/` was changed (the code attempt was reverted by path;
`git status` outside `mockups/010-brand-presentation/` was clean afterwards). "T12" was read as **T2** (no T12 exists).

- **The pick, final:** the Baton mark (round 3, mark 1) with the **T2** lettering (round 4). After a stop at F8 the owner chose T2 again (2026-12-21). T2 is the default of `round-5/`; every other lettering can be switched on (below).
  Owner, after seeing T2 applied: "T12 nhìn lẻ thì đẹp, khi apply vào cảm giác ko hợp. thử apply F8 đi. vào đúng file hiện tại" (round 5 edited in place, no round 6).
  F8 (serif, one ink) was tried; after switching through all of them the owner chose T2: "T2 vẫn là ổn áp nhất".
- **Applied to copies of the newest screens:** the app (plan 005 round 2: Overview, Files, Builds, Runs, Activity, Projects, Roadmap), sign-in, connect,
  join, devices, invitations and members (plan 003 round 1), and plan 008's invitation e-mail and users panel (copies, the originals are untouched).
  The tab is `DevHub - <page>` (no project name). The favicon is the Baton and follows the browser's light or dark theme.
- **The invitation e-mail is the exception:** plan 008's template has no images and no mail client loads a web font, so the name is two bold
  system-font words in the two colours of the mark (T2 without its offset and its font); the Baton itself would be an image. Open for the owner.
- **Kept as typed:** `claude mcp add … dev-hub`, `/dev-hub:bind`, `.dev-hub.json`, `devhub …` (identifiers, not presentation).
- Captures: `round-5/screenshots/` (30 files, 1280, 1440, 1920, light and dark); no console error; every title as expected; no visible
  `dev-hub` left outside the commands.

### The switch (owner, 2026-12-21: "tôi muốn tự switch và xem toàn bộ các icon … thêm F1, T1 … F8, T8 vào đây")

The dark **mock bar** at the bottom right of every screen of round 5 (the one that carries "Mockup state") has two more rows: **Face**
(Now, F1 to F8) and **Treatment** (T1 to T8). A click redraws the lockup in the rail and the sign-in corner, the tab title and the
favicon in place (no reload, so the page keeps its state and its theme); the choice is remembered (`dh-brand-5`). A page without states
(Activity, Roadmap) gets a bar of its own. `title` of each button gives its name.

- F1 to F8 are the eight typefaces of round 4 in the plain lockup; T1 to T6 are the six treatments of round 4.
- **T7 and T8 did not exist** (round 4 had six treatments). They are new, in the soft serif of F8: T7 two stacked lines, T8 the Baton as the H.
- The e-mail page keeps its fixed serif (an e-mail cannot switch faces); the users page of plan 008 follows the switch in its rail.

### If the owner wants it in the web code (not done)

`web/` needs: the Baton in `BrandMark.tsx` and `public/favicon.svg`; a wordmark style (unlayered, to win over `.brand b`);
Fraunces self-hosted (`@fontsource-variable/fraunces`, OFL: a new dependency, so the owner's decision; to be checked that the soft and wonky axes are in the package); the display name `DevHub` in the sentences
listed in round 1; and a page title per route (`document.title`), because `web/index.html` holds one fixed title today.
