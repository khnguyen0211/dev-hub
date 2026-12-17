# web/

The dev-hub web app: React 19 + Vite + TypeScript, TanStack Query on the generated OpenAPI client, styles
ported from the approved mockup (`mockups/001-mvp-context-exchange/round-4/`). Rules: `.claude/rules/web.md`.
Look and components: `docs/design-system.md`.

## Map

| Path | What |
|---|---|
| `src/main.tsx`, `src/app.tsx`, `src/routes.tsx` | Entry (self-hosted fonts, stored theme painted before the first render; defaults EN + system), providers, routes (`/login`, `/p/:project/*`, `/projects`, `/roadmap`) |
| `src/api/api-types.ts` | Generated from `contracts/openapi.json` (`npm run gen:api`); never edit by hand |
| `src/api/use-*.ts`, `keys.ts`, `types.ts` | The only way to reach the server: one TanStack Query hook per call |
| `src/lib/` | `api.ts` (client, CSRF, errors, download URLs), `i18n.tsx` (EN/VI), `theme.tsx`, `format.ts`, `markdown.tsx` (safe renderer) |
| `src/styles/` | `tokens.css`, `base.css`, `components-*.css` (mockup, verbatim), `app.css` (app-only additions), `login.css` (sign-in, round 5), `main.css` |
| `src/components/ui/` | Shared components, one story each (`*.stories.tsx`) |
| `src/components/layout/` | `AppShell`, `Rail`, `TopBar`, `StatusBar`, `ProjectPicker`, `BrandMark`, `PreferenceControls` (theme + language, rail and sign-in) |
| `src/features/<page>/` | One folder per page: overview, files, builds, runs, activity, projects, roadmap, auth |
| `.storybook/` | Storybook config; toolbar switches theme and language |

## Commands

| Command | Does |
|---|---|
| `npm run dev` | Vite on :5173, proxies `/api` and `/mcp` to `DEVHUB_DEV_API` (default `http://127.0.0.1:8765`) |
| `npm run typecheck`, `npm run lint`, `npm test` | `tsc --noEmit`, ESLint, Vitest (run by `python scripts/check.py`) |
| `npm run build` | Typecheck and production build to `dist/` |
| `npm run gen:api` | Regenerate `src/api/api-types.ts` after the OpenAPI snapshot changed |
| `npm run storybook`, `npm run build-storybook` | Component workshop on :6006 / static build |
| `npm run e2e` | Playwright S11 (`e2e/`); run through `python scripts/e2e.py`, which provides the data and the owner. `e2e/login-fit.spec.ts` (sign-in fits the viewport) needs only a running stack: `DEVHUB_E2E_URL=http://localhost:5173 npx playwright test e2e/login-fit.spec.ts` |

## Rules of this folder

- The server decides: render the state and `permissions` the API returns; never re-derive a rule or a role
  (machine colours come from the members endpoint, `components/project-machine-tag.tsx`).
- Stored text (files, logs, notes, summaries) is rendered as React text only; Markdown goes through
  `lib/markdown.tsx`, which never produces HTML from the source and renders links as text.
- Every list has loading, empty and error states; every visible string has EN and VI (`t(en, vi)`).
- Tailwind is loaded for the theme mapping; its utility `.outline` clashes with a mockup class and is reset,
  unlayered, at the end of `main.css` (utilities outrank the mockup's component layer). Check new mockup class
  names against Tailwind utilities.
