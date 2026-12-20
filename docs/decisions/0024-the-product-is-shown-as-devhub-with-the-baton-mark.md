# 0024. The product is shown as DevHub, with the Baton mark and a two-word wordmark; identifiers keep `dev-hub`

- Status: Accepted (built on `develop` the day it was decided)
- Date: 2026-12-21
- Decided by: owner for the look and the name ("tôi thấy cái tên dev-hub nó xuất hiện khá nhiều … nên dùng từ khác"; "vẫn giữ lại là dev hub, nhưng
  trình bày khác đi, đừng ghi 'dev-hub' như vậy"; "đơn giản DevHub - Overview"; "ở icon, ghi lại cho tôi DevHub (ko cần khoảng cách)"; "T2 vẫn là ổn áp
  nhất. Tôi chốt lại và sẽ approve icon T2"; "chỉ trên UI web, hoàn toàn ko đụng những nơi có logic"); agent for the details (rule 4 of `CLAUDE.md`)

## Context

The web showed the product as `dev-hub` in a mono typeface, next to a three-bar glyph, on a tab that read only `dev-hub`
(`web/index.html`, `Rail.tsx`, `sign-in-frame.tsx`, `public/favicon.svg`). The owner wanted the name kept but written and drawn differently on
what people see, and nothing that has logic touched. Five rounds of mockups (`mockups/010-brand-presentation/`, owner's pick in its `README.md`)
tried names, marks, eight typefaces and eight treatments; the owner chose the **Baton** mark with the **T2** lettering. Facts that shaped the
details (measured on 2026-12-21):

- The old favicon has an ink middle bar (`#16171A`) that disappears in a dark browser.
- The rail's version line shows `0.3.0 · <commit>` (plan 005 FR-16, to see which code runs after a deploy). The new name is 108 px wide at 17 px,
  against about 64 px for the old mono one, and the rail's content is 216 px: on one line the version was cut to `0.3.0 · 5…`.
- Contrast: teal `#0A7C83` and orange `#C24A17` are 4.76 and 4.69 to 1 on the rail's surface, 4.36 and 4.30 on the sign-in page (19 px bold is large text),
  7.2 to 9.3 on dark.
- Syne ExtraBold, latin subset, is 13.7 kB as woff2 (`npm run build`); the CSP allows fonts from `'self'` only (`deploy/Caddyfile`).

## Decision

- **The name people read is `DevHub`**, one word, in every sentence, title and label of the web. It comes from one constant,
  `web/src/lib/product-name.ts` (`PRODUCT_NAME`); no component spells it by hand.
- **Identifiers keep their spelling**, because users type or pick them and they are contracts: the MCP server name `dev-hub`,
  `claude mcp add … dev-hub`, `/mcp → dev-hub`, `/dev-hub:bind`, `.dev-hub.json`, `devhub`, `X-DevHub-Request`, `DEVHUB_*`, the domain, the
  repository and folder names, the plugin name. Text for agents (MCP instructions and tool descriptions, the skill, OpenAPI) is not changed.
- **The mark is the Baton** (`components/layout/BrandMark.tsx`): an H whose legs run offset, the dev leg teal, the test leg orange, an ink baton
  passed between them, drawn with the theme tokens so light and dark follow. The favicon draws the same with its own colours and follows the browser's
  theme (`prefers-color-scheme` inside the SVG).
- **The wordmark is T2** (`components/layout/Wordmark.tsx`, rules in `styles/app.css`): Syne ExtraBold, `-.035em`, 17 px in the rail and 19 px on the
  sign-in pages; "Dev" in the dev colour sits `.12em` high and "Hub" in the test colour `.12em` low. One word to a screen reader.
- **The tab reads `DevHub - <page>`**, in the language of the viewer and with no project name (`lib/page-title.tsx`, a `PageTitle` in every route of
  `routes.tsx`); `web/index.html` holds `DevHub` for the moment before the app starts.
- **In the rail the version line sits under the name**, so `0.3.0 · <commit>` is never cut; the collapsed rail shows the mark only.
- **Syne is self-hosted** with `@fontsource/syne` 5.3.1 (SIL OFL), imported for the weight 800 only in `main.tsx` and `.storybook/preview.tsx`. This is a new
  dependency; the owner chose T2, which needs it, and ordered the implementation (2026-12-21).
- **Not in this decision:** the invitation e-mail of plan 008 (no image and no web font are allowed there: it would carry the name as two coloured
  bold words, without the Baton), server messages, the plugin's display name. The way to do them is in `mockups/010-brand-presentation/HANDOFF.md`.

## Consequences

- One place to change the name; a sentence that spells `dev-hub` by hand is now a review finding (`web/CLAUDE.md`).
- The tab shows which page is open, and the favicon no longer loses a bar in a dark browser.
- The rail head is about 8 px taller than before (two lines: the name, the version).
- One more font file is served (about 14 kB, fetched only where the name shows); one more dependency to keep up to date.
- The e-mail says `dev-hub` until its handoff step is done; the product then shows two spellings for a while.
- Undo: revert the commit and remove `@fontsource/syne`; nothing stored or sent depends on it.

## Alternatives considered

- **Another mark or lettering** (Loop, Strata, Cursor, Seal, Port; the faces F1 to F8; treatments T1, T3 to T8): the owner looked at all of them in
  `round-5` and chose T2. A serif in one ink (F8) was tried applied and put aside.
- **A system font and no dependency**: T2 depends on Syne's wide, heavy letters; a system font would be a different logo.
- **The wordmark drawn as SVG outlines, no font**: no dependency, but the name would be an image, harder to keep consistent and to read aloud.
- **The version line kept beside the name and cut**: loses the commit that plan 005 FR-16 asks the rail to show.
- **Changing the agent-facing text too**: a prompt that mixes "DevHub" with the server name `dev-hub` would confuse the agent that has to pick one.
