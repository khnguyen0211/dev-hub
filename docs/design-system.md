# Design system

The look accepted by the owner in mockup round 4 (`mockups/001-mvp-context-exchange/round-4/`; sign-in: round 5), as built in
`web/`. Storybook (`cd web && npm run storybook`) shows every component in light and dark, EN and VI.

## Principles

- An engineering tool, not a marketing page: dense, square corners, hairline borders, mono for identifiers.
- Two place colours: **teal** = the dev side (a device of a project owner), **orange** = the test side (a
  device of a member). Status colours: pass green, fail red, wait amber. Nothing else is coloured.
- The lineage revision → build → run is the signature: it appears as the Overview chart, the Builds chain and
  the run's lineage chip, always in that order.
- Every value an agent or the server produced is shown as text; times in the viewer's zone with the absolute
  value on hover; sizes human-readable.

## Tokens (`web/src/styles/tokens.css`)

| Group | Tokens |
|---|---|
| Surfaces | `--bg`, `--surface`, `--surface-2`, `--sunken`, `--line`, `--line-strong` |
| Ink | `--ink`, `--ink-2`, `--muted`, `--faint`, `--on-ink` |
| Places | `--dev`, `--dev-soft`, `--test`, `--test-soft` |
| Status | `--pass`, `--fail`, `--wait` and their `-soft` backgrounds |
| Type | `--sans` IBM Plex Sans, `--mono` IBM Plex Mono, `--cond` IBM Plex Sans Condensed (labels), self-hosted; Syne ExtraBold only for the wordmark (see Brand) |
| Shape | `--r` (radius 2px), `--shadow` |

Dark theme: the same names under `[data-theme="dark"]`; the theme follows the system unless the user picks one
(`dh-theme` in localStorage). Tailwind's theme maps to these tokens (`main.css`, `@theme inline`).

## Components (`web/src/components/ui/`)

| Component | Use |
|---|---|
| `Button`, `IconButton` | Actions; `ink` = the one primary action of a view; icon-only buttons always have a label |
| `Input`, `Seg` | Fields (label, hint, icon) and one-of-few choices (filters, theme, language) |
| `Chip`, `StatusChip` | Short facts; `sq` for counts and refusals; status uses pass/fail/wait |
| `WhoTag`, `DeviceTag` | Who did it: the user's initials and name, then `@ device` with its square (teal for an owner's device, orange for a member's, dashed when revoked); splits the server's label `"An Tran @ dev-pc"` |
| `CopyField` | A command or link to copy (invitation links, `claude mcp add`); stays selectable when the clipboard is unavailable; `iconOnly` for a command in an empty state (Builds and Runs with no record: in the middle section, never in the tree column) |
| `Panel`, `KeyValue`, `DataTable` | Sections, label/value lists, tables with keyboard row selection; a `flush` panel stretched by its row gives the spare height to its body, so a wide table scrolls at the panel's bottom edge |
| `Tree` | Files and runs explorers: folders first, keyboard reachable, filter by name |
| `LineageChip` | files rN → build → run links in a viewer bar |
| `CodeView` | Numbered text lines; marks ERROR/WARN, gap markers, highlight of a filter term; text only |
| `LoadMore` | The button under a list that has more rows than are loaded (Runs, Builds, Activity); its count shows `100+` until all are here; an error stands above the button and the rows stay |
| `Note`, `EmptyState`, `ErrorState`, `Skeleton` | Messages and the loading, empty and error states every list has |
| `Tooltip`, `HelpPopover`, `Dialog` | Radix primitives with the mockup look |
| `InspectorPane`, `useInspector` | Details pane of Files, Builds and Runs; its X closes it for the selected item, another item or "View details" opens it again |
| `Toast`, `ToastProvider`, `useToast` | One short message (bottom right, above the status bar) after an action whose side effect needs a word (plan 008: the invitation e-mail went or not); text only; success closes after 6 s, a failure stays 10 s with a close button; three at most; a live region, so an open dialog does not hide it |
| `ContextMenu`, `ConfirmDialog` | Right-click menu at the pointer (Radix, keyboard: Shift+F10 / menu key); confirm before delete and sign out |
| `Icon`, `Kbd` | 47 line icons from the mockup sprite; keyboard keys |

Layout (`components/layout/`): `AppShell` (rail + main; IDE pages fill the viewport and show the `StatusBar`),
`Rail` (project picker, pages with counts, roadmap, theme and language, the signed-in owner; one width on every
page; the brand and picker at the top and the foot are fixed and only the menu scrolls; collapsible to icons (`dh-rail-collapsed`); signing out asks first, `SignOutDialog`), `TopBar` (breadcrumbs
and page actions; the menu button on narrow screens).

Long names (`styles/long-names.css`): a name gives way, a control never does. A name in a bar, a tree or a tag ends in "…" with the whole
name on hover; a name in a heading, a table of files or the details pane wraps. The bar over a viewer takes a second line when it must.

Responsive (`styles/shell.css`): under 760 px the rail is a drawer (button in the top bar, scrim, Escape and a page
change close it); under 900 px the three IDE panes stack and the dashboard is one column. Scroll bars are thin
hairline bars (`base.css`; Chromium and Firefox take different routes, see the comment there). The tabs of a run
(`features/runs/run-file-tabs.tsx`) scroll sideways and close with the X, a middle click or Delete; the files stay
listed in the details pane to open again. Right click on a tab: Pin, Close, Close others, Close to the right, Close all
(pinned tabs stay). Right click on a row of the Files, Builds and Runs trees: View details, Move to… (files), Delete
(owner; files, builds, runs), each with a confirm dialog; a file can be dragged onto a folder to move it (ADR 0020).
The Tab key opens and closes the left menu while the mouse was the last input (`lib/use-tab-toggles-menu.ts`); a keyboard
user keeps Tab for moving focus. Motion is in `styles/motion.css` (content rises in from the top, a loading bar after
250 ms); it stops under reduced motion.

## Brand (ADR 0024, mockup `mockups/010-brand-presentation/`)

- **Name:** `DevHub`, one word, from `lib/product-name.ts`. Commands and ids keep `dev-hub` / `devhub`.
- **Mark** (`BrandMark`, 22 px): the Baton, an H whose legs run offset, the dev leg `--dev`, the test leg `--test`, an `--ink` baton between them
  (viewBox 32, round caps). It draws with the theme tokens, so light and dark follow.
- **Wordmark** (`Wordmark`, rules in `styles/wordmark.css`, shared with the landing page): Syne ExtraBold, `-.035em`, 17 px in the rail and 19 px on the sign-in pages, one line. "Dev" in
  `--dev` sits `.12em` high, "Hub" in `--test` `.12em` low; no space between them. Contrast: 4.7 to 1 in the rail and 4.3 on the sign-in page in light
  (19 px bold is large text), 7.2 to 9.3 in dark. The accessible name is the one word.
- **Rail head:** the mark, then the name with the version line under it (`0.3.0 · <commit>` is never cut); the collapsed rail shows the mark only.
- **Favicon** (`public/favicon.svg`): the same Baton with its own colours; a media query inside the SVG follows the browser's light or dark theme.
- **Tab:** `DevHub - <page>` (`PageTitle`, EN and VI); never the project name.
- **E-mail** (`server/app/modules/invitations/mail_brand.py`): no image and no web font are allowed there (plan 008), so the Baton is a
  24 × 26 table of coloured cells, one per pixel run, and the name is "Dev" and "Hub" in the two colours, in a heavy system font, on one
  baseline. A dark client gets the dark colours. Outlook on Windows gets the name only (it draws 1 px rows badly). Its edges are
  slightly stepped; change the web mark and this bitmap together.

## Pages

Sign-in (`features/auth/`, mockup round 5): the relay stage (an illustration with sample names, no server data)
and the owner form; styles in `styles/login.css`, every class prefixed `login-`. Defaults for everyone: English
and the system theme until the user picks (`dh-lang`, `dh-theme`). The page fits the viewport without a scroll
bar from about 500 px high (two columns) and 600 px (stacked, under 1100 px wide): the stage sizes its type,
gaps and diagram by `vh` as well as `vw`, and on short screens drops its decorative parts in order (facts under
760 px, the sub-claim under 600 px, the side footer under 540 px, the diagram under 480 px); the form is never
cut. `web/e2e/login-fit.spec.ts` checks it on eleven viewports in both languages and themes.

IDE pages (Overview, Files, Builds, Runs, Projects) use the three-pane `.ide` grid: explorer | viewer |
inspector. Activity and Roadmap are document pages (`.page`). Each page lives in `web/src/features/<page>/`.
