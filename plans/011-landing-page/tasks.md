# Plan 011: The landing page of dev-hub.cloud — Tasks

## 0. Conventions and stop points

Branch `develop`, one commit for each group with `/checkpoint`. Order: T1, then the page (T2 to T5), the rule (T6, T7), the release (T8, T9).

The owner approved the plan and answered its questions on 2026-12-23 (`requirements.md` §9): build first, test after it. T9 changes production: the owner does it, or
approves each command.

## 1. Tasks

| # | Task | Files | Design | Check | Status | Evidence |
|---|---|---|---|---|---|---|
| T1 | A second reader attacks this plan, findings are fixed, a row goes to the reviews | `plans/011-landing-page/tech-design.md`, `docs/reviews.md` | D1, D8 | No open blocker | [x] | A new session that had not written it, with a trial build behind Caddy: 6 findings, §3 |
| T2 | Second Vite entry, the markup of G-8 with canonical and Open Graph tags and the thank-you | `web/landing.html`, `web/vite.config.ts`, `web/public/landing-live.js` | D2 | `npm run build` gives `dist/landing.html`; the app's pages do not change | [x] | 108 pictures of the app's pages equal to the accepted ones, 0 pixels differ |
| T3 | Styles of G-8 on the app's tokens, typefaces and wordmark | `web/src/landing/{landing.css,sections.css,night.css}`, `web/src/styles/{fonts.css,wordmark.css}` | D2 | Pictures beside the mockup | [x] | Looked at 1522x698 and 390x844, eight places of the page each |
| T4 | Scripts of G-8 as typed modules | `web/src/landing/{main.ts,motion.ts,stage.ts,night.ts,night-shader.ts,points.ts,sky.ts,clock.ts,day.ts}` | D2, D7 | `npm run typecheck`, `npm run lint` | [x] | Both clean; the scenes play, rest and play again (`landing.spec.ts`) |
| T5 | Unit and UI tests, picture for shared links, robots | `web/src/landing/landing.test.tsx`, `web/e2e/ui/landing.spec.ts`, `landing-text.spec.ts`, `web/public/og.png`, `web/public/robots.txt` | D9, D6 | `python scripts/check.py`; `npm run e2e:ui` | [x] | 9 unit tests, 18 UI tests |
| T6 | The rule for `/` and its variable | `deploy/Caddyfile`, `compose.yaml`, `.env.example` | D8 | `caddy validate` in the proxy image | [x] | "Valid configuration" |
| T7 | Scenario S25, the stack of e2e runs with `on`, one run over HTTP/2 with TLS | `scripts/e2e_support/scenarios_landing.py`, `scripts/e2e.py` | D9 | `python scripts/e2e.py` green, S25 in the list | [x] | GREEN, S1 to S25 and the UI check; HTTP/2 with TLS by hand: none → landing, one cookie, cookies in pieces → app, look-alike → landing |
| T8 | Documents and the review of the change | `web/CLAUDE.md`, `deploy/CLAUDE.md`, `docs/architecture.md`, `docs/security.md`, `CLAUDE.md`, `docs/reviews.md` | D6, D8 | `check.py --full` and `e2e.py` green, `reviewer` without a blocker | [x] | `reviewer`: no blocker, 9 findings settled (§3); `check.py --full` and `e2e.py` GREEN on `c9ac9e4` |
| T9 | Production: push (owner), `DEVHUB_LANDING=on` in `.env`, `sh scripts/prod/start.sh`, smoke test | `plans/011-landing-page/tasks.md` | D8 | `python scripts/smoke_prod.py https://dev-hub.cloud`, AC-4, AC-5 | [x] | 2026-12-24 00:35: `7ebbf82` deployed by CI, landing on, smoke test GREEN; `/` is the page without a session cookie and the app with one, a missing asset is 404, real Chrome at 1522x698 and 390x844 without a console error. Left for the owner: AC-4 signed in, AC-5 one push |

## 2. Verification

- AC-1: T7. AC-2: T5. AC-3: T4, then the owner on their own screen. AC-4 and AC-5: T9, by the owner, also on a phone.
- Before the push: OP-9 to OP-11 are fixed in the same release (ADR 0030 to 0032).

## 3. Decided during implementation

Findings of T1 (2026-12-23), 1, 3 and 5 shown in a trial build, the others read, and what became of them:

| # | Finding | Done |
|---|---|---|
| 1 | The page's script does not load, or a driver refuses a shader: the first text, Contact and about 30 more texts stay hidden (in the mockup too) | `landing-live.js` gives up after 3 s, `stage.ts` treats every WebGL failure as "no WebGL"; two UI tests |
| 2 | The test for a real Contact address would have been red from T5 on, while every commit must be green | Gone with the address |
| 3 | Syne from the package makes both pages load common files, against "separate from the app" | The owner wants them shared (`requirements.md` §9.3) |
| 4 | The weight cannot be measured in a unit test: no build exists then | Measured in the UI test on the served files |
| 5 | `/landing.html` showed the page also where it is off | The proxy answers the app there |
| 6 | Contents of `og.png` and `robots.txt` were not said | D2, D6 |

- The text at the end of the page had 4.2 to 1 on the sun: the picture there is at 80 %. Decided by: agent.
- The words of the thank-you, and the sentence that replaces "Tell us how your team builds and tests …". Decided by: agent; the owner looks.
- Weight 600 where the mockup had 500 (mono) and 700: two font files less. Decided by: agent.

Findings of the review of `175569d` (2026-12-23, no blocker) and what became of them. Decided by: agent; the owner looks at the two texts.

| # | Finding | Done |
|---|---|---|
| 1 | "Files, builds and logs are kept on the server you run" is not true for dev-hub.cloud, which stores in R2 (ADR 0008) | "… stay on the server you run, or in a storage bucket you choose" |
| 2 | "Notes are never orders" was not true for `devhub pull` | OP-10 is fixed (ADR 0031) |
| 3 | A member whose session ended sees this page and the advice to ask for an invitation | The thank-you says "Already a member? Open dev-hub.cloud/login in your browser", as text, no link |
| 4 | A missing file under `/assets/` got the app's page, kept for a year | 404 with `no-store`; S25 |
| 5 | `e2e.py --url` ran the landing checks on a server that has it off | Left out there |
| 6 | Tab went from Close to a button behind the backdrop | Tab stays on Close; Escape and a click beside it close as before |
| 7 | On paper most texts were missing | A print style; a PDF looked at, 9 sheets |
| 8 | The smoke test no longer saw the app at `/` | It asks `/login` as well |

After the first push of 0.5.0 (2026-12-23): `check` on GitHub was red, so nothing was deployed, and the owner asked for a more professional text whose lines
break well on every screen, fit for search engines. Decided by: agent; the owner looks at the text.

| # | Finding | Done |
|---|---|---|
| 1 | CI: "21:40 …" on a phone had 3.7 to 1 on a lit window behind it. Where the lit windows are depends on the graphics card, so this PC was green | No point of the scene behind a text is brighter than .15, on any card. With every window lit, 32 sizes: lowest 8.0 (texts), 5.6 (hours) |
| 2 | OP-19, the unpainted band, reproduced: the headless shell of the tests leaves a strip of a canvas unpainted when an opaque layer covers its head; Chrome and Brave 159 paint it. The contrast was measured on that black strip | The header's ground is a hair under opaque; the contrast check fails on an unpainted point |
| 3 | The text told a story but did not say what DevHub is ("It failed at night …"), with colloquial lines | Rewritten: the h1 names the product ("Shared project memory for your team and its agents"), plain headings, the product's own words |
| 4 | 40 bad line breaks at 26 sizes: lone last words, the h1 on four lines at 1920, cut words in the records from 861 to 1024 px | `text-wrap: balance`, widths, a layout for 861 to 1100 px, shorter texts; `landing-text.spec.ts` keeps it |

After the owner looked at the live page (2026-12-24, `requirements.md` §9.6 and §9.7):

| # | Finding | Done |
|---|---|---|
| 1 | The thank-you spelled the address of the sign-in, as text | One link, "Login"; Tab goes around Login and Close |
| 2 | A reload stayed where the reader was (5719 px in the test) | `landing-live.js`: `history.scrollRestoration` is "manual" before the reload. Said during it, the first reload still went back. Only Back gets "auto", so a return from the sign-in keeps the place. Decided by: agent. Chrome 159 and Edge 159: 0 px |

## 4. For a later plan

- Vietnamese (`/vi`), if the owner wants it.
- A way to really write to us (a form or an address), if the owner wants one.
