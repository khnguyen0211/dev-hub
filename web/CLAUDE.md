# web/

The dev-hub web app: React 19 + Vite + TypeScript, TanStack Query on the generated OpenAPI client, styles
ported from the approved mockup (`mockups/001-mvp-context-exchange/round-4/`). Rules: `.claude/rules/web.md`.
Look and components: `docs/design-system.md`.

## Map

| Path | What |
|---|---|
| `src/main.tsx`, `src/app.tsx`, `src/routes.tsx` | Entry (self-hosted fonts, stored theme painted before the first render; defaults EN + system), providers, routes (`/login`, `/join/:token` and `/connect` (public), `/p/:project/*`, `/projects`, `/invitations`, `/devices`, `/roadmap`) |
| `landing.html`, `src/landing/`, `public/landing-live.js` | The landing page of dev-hub.cloud (plan 011), a second Vite entry without React: all words in the HTML, motion and WebGL scenes in `src/landing/`. English only, always dark. In dev: `/landing.html`; behind Caddy: `/` when `DEVHUB_LANDING=on` and there is no session cookie |
| `src/api/api-types.ts` | Generated from `contracts/openapi.json` (`npm run gen:api`); never edit by hand |
| `src/api/use-*.ts`, `keys.ts`, `types.ts` | The only way to reach the server: one TanStack Query hook per call |
| `src/lib/` | `api.ts` (client, CSRF, `ApiError` with cause, fix and problems, download URLs), `i18n.tsx` (EN/VI), `theme.tsx`, `format.ts`, `markdown.tsx` (safe renderer), `tree-model.ts` (the trees of Files, Builds and Runs as `TreeNode`s that `components/ui/Tree.tsx` renders; the only `role="tree"` is in `Tree.tsx`), `product-name.ts` (`PRODUCT_NAME`, "DevHub"), `page-title.tsx` (`PageTitle`: the tab reads "DevHub - <page>", ADR 0024) |
| `src/styles/` | `base.css` (with the scroll bars), `components-*.css` (mockup, verbatim), `fonts.css`, `tokens.css` and `wordmark.css` (shared with the landing page), `app.css` (app-only additions), `shell.css` (rail width and collapse, details pane, file tabs, context menu, narrow screens), `long-names.css` (what a long name or a narrow pane does to each shared piece), `motion.css` (every animation), `login.css` (sign-in, round 5), `main.css` |
| `src/components/ui/` | Shared components, one story each (`*.stories.tsx`) |
| `src/components/layout/` | `AppShell`, `Rail`, `TopBar`, `StatusBar`, `ProjectPicker`, `BrandMark` (the Baton), `Wordmark` (the name, two words offset in height), `PreferenceControls` (theme + language, rail and sign-in), `SignOutDialog`, `TopProgress` (loading bar), `shell-nav-context` (drawer state on narrow screens) |
| `src/features/<page>/` | One folder per page: overview, files, builds, runs, activity, projects (with the Users panel), invitations, devices, join, connect, roadmap, auth (sign-in form and frame shared by login, join, connect) |
| `.storybook/` | Storybook config; toolbar switches theme and language |

## Commands

| Command | Does |
|---|---|
| `npm run dev` | Vite on :5173, proxies the backend paths of `deploy/Caddyfile` (`/api`, `/mcp`, `/.well-known`, `/register`, `/authorize`, `/token`, `/revoke`) to `DEVHUB_DEV_API` (default `http://127.0.0.1:8765`) |
| `npm run typecheck`, `npm run lint`, `npm test` | `tsc --noEmit`, ESLint, Vitest (run by `python scripts/check.py`) |
| `npm run build` | Typecheck and production build to `dist/` |
| `npm run gen:api` | Regenerate `src/api/api-types.ts` after the OpenAPI snapshot changed |
| `npm run storybook`, `npm run build-storybook` | Component workshop on :6006 / static build |
| `npm run e2e` | Playwright S11, S13 and S22 (`e2e/`, one worker: S11 reads what S13 changes); run through `python scripts/e2e.py`, which provides the data and the admin. `e2e/login-fit.spec.ts` (sign-in fits the viewport) needs only a running stack: `DEVHUB_E2E_URL=http://localhost:5173 npx playwright test e2e/login-fit.spec.ts` |
| `npm run e2e:ui` | UI checks on fixed data, no server data needed (`playwright.ui.config.ts`): `e2e/ui/ui-layout.spec.ts` opens every page and state at four widths and applies the rules of `e2e/support/layout-checks.ts`. With `DEVHUB_UI_BASELINE=1` also pixel pictures against `test-output/ui-baseline/` (this PC only); look at each difference, then `-- --update-snapshots`. `e2e/ui/landing.spec.ts` checks the landing page at `/` (`DEVHUB_LANDING_PATH=/landing.html` on a server without the rule of Caddy). Quick server: `npm run build && npx vite preview --port 4173`, `DEVHUB_E2E_URL=http://localhost:4173` |

## Rules of this folder

- The landing page takes only styles from the app, never its scripts, and `landing.html` repeats the mark and the wordmark of `components/layout/` (a test compares them).
  Nothing in its text may go stale with a release; every text must be readable when `src/landing/` does not run.
  Its lines are balanced by CSS (`text-wrap: balance`): `e2e/ui/landing-text.spec.ts` finds a lone last word, a lopsided heading or a cut word at 20 sizes; shorten the text, never add a `<br>`.
- A new page or state gets a row in `e2e/support/ui-pages.ts` and its data in `ui-fixtures.ts`, and its name in `PAGES` of `scripts/checks/web_browser.py` (`check.py` asks for it); `known-defects.ts` is empty: fix a new defect.
- The long lists (runs, builds, activity) are infinite queries: `data` is every loaded row, `more` goes to `LoadMore`, `failed` is the
  first page's error. The tree and the revisions load all pages up to a limit and say `truncated` (`api/use-files.ts`).
- The name people read is `PRODUCT_NAME` (`DevHub`, ADR 0024): no visible string spells `dev-hub` by hand. Commands and ids keep their spelling
  (`claude mcp add … dev-hub`, `/mcp` → `dev-hub`, `devhub …`). Every route renders a `PageTitle` (EN and VI, no project name in the tab).

- Who is signed in comes from `useMe` (`api/use-session.ts`), which asks `GET /api/v1/auth/session`
  (200 with `user` or null): a signed-out page never logs a 401, and the browser walks allow no console error.
- The server decides: render the state and `permissions` the API returns; never re-derive a rule or a role
  (`ProjectOut.permissions`, `ProjectUserOut.is_you`, refusals from `details.reason`).
- Stored text (files, logs, notes, summaries) is rendered as React text only; Markdown goes through
  `lib/markdown.tsx`, which never produces HTML from the source and renders links as text.
- Every list has loading, empty and error states; every visible string has EN and VI (`t(en, vi)`).
- Tailwind is loaded for the theme mapping; its utility `.outline` clashes with a mockup class and is reset,
  unlayered, at the end of `main.css` (utilities outrank the mockup's component layer). Check new mockup class
  names against Tailwind utilities.
- A side effect that can fail without failing the action (the invitation e-mail) is one toast (`components/ui/Toast.tsx`, `useToast`), never a blocking message; the action's own result stays on screen as before.
