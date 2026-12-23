# Plan 011: The landing page of dev-hub.cloud — Tasks

## 0. Conventions and stop points

Branch `develop`, one commit for each group with `/checkpoint`. Order: T1, then the page (T2 to T5), the rule (T6, T7), the release (T8, T9).

Stop and ask the owner:
1. Before T2: status `Approved`, and answers to `requirements.md` §9.2 to §9.4 (without them the recommendation counts only for §9.4; §9.2 is left out).
2. Before T8 ends: the address of §9.1. The test "contact address is real" stays red without it.
3. T9 changes production: the owner does it, or approves each command.
4. Something in G-8 that cannot be ported as it looks.

## 1. Tasks

| # | Task | Files | Design | Check | Status | Evidence |
|---|---|---|---|---|---|---|
| T1 | A second reader attacks this plan (`/attack design plans/011-landing-page`), findings are fixed, a row goes to the reviews | `plans/011-landing-page/tech-design.md`, `docs/reviews.md` | D1, D8 | No open blocker | [ ] | |
| T2 | Second Vite entry, the import rule, the markup of G-8 with canonical and Open Graph tags | `web/landing.html`, `web/vite.config.ts`, `web/eslint.config.js`, `web/public/landing-live.js` | D2 | `npm run build` gives `dist/landing.html`; `dist/index.html` loads the same files as before | [ ] | |
| T3 | Styles and fonts of G-8 | `web/src/landing/{landing.css,sections.css,night.css}`, `web/src/landing/fonts/OFL.txt` | D2 | The still page (reduced motion) beside the mockup | [ ] | |
| T4 | Scripts of G-8 as typed modules | `web/src/landing/{main.ts,motion.ts,play.ts,night.ts,points.ts,sky.ts,clock.ts,day.ts}` | D2, D7 | `npm run typecheck`, `npm run lint`; pictures at 1522x698, 1440x900, 390x844 beside the mockup | [ ] | |
| T5 | Unit and UI tests, picture for shared links, robots | `web/src/landing/landing.test.ts`, `web/e2e/ui/landing.spec.ts`, `web/public/og.png`, `web/public/robots.txt` | D9, D6 | `python scripts/check.py`; `npm run e2e:ui` | [ ] | |
| T6 | The rule for `/` and its variable | `deploy/Caddyfile`, `compose.yaml`, `.env.example` | D8 | `caddy validate` in the proxy image | [ ] | |
| T7 | Scenario S25, the stack of e2e runs with `on`, one run over HTTP/2 with TLS | `scripts/e2e_support/scenarios_landing.py`, `scripts/e2e.py` | D9 | `python scripts/e2e.py` green, S25 in the list | [ ] | |
| T8 | Documents and the review of the change | `web/CLAUDE.md`, `deploy/CLAUDE.md`, `docs/architecture.md`, `docs/security.md`, `CLAUDE.md`, `docs/reviews.md` | D6, D8 | `check.py --full` and `e2e.py` green, `reviewer` without a blocker, then `python scripts/to_main.py` | [ ] | |
| T9 | Production: push (owner), `DEVHUB_LANDING=on` in `.env`, `sh scripts/prod/start.sh`, smoke test | `plans/011-landing-page/tasks.md` | D8 | `python scripts/smoke_prod.py https://dev-hub.cloud`, AC-4, AC-5 | [ ] | |

## 2. Verification

- AC-1: T7. AC-2: T5. AC-3: T4, then the owner on their own screen. AC-4 and AC-5: T9, by the owner, also on a phone.
- Before the push: `develop` holds the open points OP-9 to OP-11, which name defects, and the repository is public (`docs/STATE.md`, Next 0). The landing page goes out after that is settled.

## 3. Decided during implementation

Nothing yet.

## 4. For a later plan

- Vietnamese (`/vi`), if the owner wants it.
- A contact form, once mail programs turn out to be a hurdle.
