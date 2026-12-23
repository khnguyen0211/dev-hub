# Plan 011: The landing page of dev-hub.cloud — Tech design

Read with `requirements.md`. The look, the words and the behaviour are the mockup's: `mockups/011-landing-page/round-6/g-8.html`.

## D1. Overview

```
GET /  ──► Caddy (proxy container)
            ├─ DEVHUB_LANDING=on and no cookie devhub_session ──► /srv/landing.html   (static, own scripts and styles)
            └─ else ──────────────────────────────────────────► /srv/index.html     (the app, as today)
every other path: unchanged
```

One more HTML entry in the existing Vite build; one more rule in the existing Caddyfile. No server code, no database, no new container.

## D2. Architecture and modules

| File | Holds |
|---|---|
| `web/landing.html` | The markup of `g-8.html`, with title, description, canonical and Open Graph tags |
| `web/public/landing-live.js` | `live.js` of the mockup: a classic script that blocks, so that text which will arrive is never painted first. The CSP allows no inline script |
| `web/src/landing/main.ts` | Entry: imports the styles, starts the scenes |
| `web/src/landing/motion.ts`, `play.ts`, `night.ts`, `points.ts`, `sky.ts`, `clock.ts`, `day.ts` | The mockup's scripts as typed modules. `g-rest.js` is split into the sky shader, the clock and the day section |
| `web/src/landing/landing.css`, `sections.css`, `night.css` | `base.css`, `g-rest.css`, `g-8.css`, without rules that G-8 does not use |
| `web/src/landing/fonts/` | Chivo and Chivo Mono (latin, variable) as files with their licence `OFL.txt`; Syne comes from the installed `@fontsource/syne` |
| `web/public/og.png`, `web/public/robots.txt` | The picture of a shared link (1200x630), the rules for search engines |

- Nothing in `web/src/landing/` imports from the rest of `web/src/`, and the reverse. Enforced by: ESLint `no-restricted-imports` in `web/eslint.config.js` (T2).
- Files stay under 300 lines. Enforced by: `python scripts/check.py`.

## D3. Data model

Not applicable.

## D4. Contracts

No API, MCP tool or CLI changes. The answer of `/` to a signed-out browser changes on purpose. `scripts/smoke_prod.py` asks `/` only for status 200 and `text/html`, which stays true.

## D5. Flows

1. S1: no cookie → `landing.html` → `landing-live.js` marks the page → the night plays once and rests.
2. S2: cookie → the app → `RequireSession` → `Home`, as today (`web/src/routes.tsx` is not changed).
3. S3: a cookie the server no longer knows → the app → `/login`; `GET /api/v1/auth/session` deletes the cookie, so the next visit of `/` shows the landing page.
4. Sign-out goes to `/login`, as today. An unknown address of a signed-out user still ends on `/login`: the app redirects inside the browser.

## D6. Security impact

- The rule looks only whether the cookie is there. It decides which public file is sent, never who may see data: the server still checks the session. A made-up cookie gets the app's sign-in page.
- CSP, HSTS and frame rules stay. The page has no form, no request to the API and no third party.
- `robots.txt` allows `/`, `/assets/` and the public files, and disallows the rest, so an invitation link is not indexed.
- The address of Contact is public and will get spam (`requirements.md` §9.1).

## D7. Failure behaviour

| What fails | What happens |
|---|---|
| WebGL missing | The canvas is removed; text and Contact stay |
| JavaScript off, reduced motion | The plain, still page |
| An older image without `landing.html` (a rollback) with the new Caddyfile | The rule asks whether the file exists, else the app answers |
| The page has a defect on production | Set `DEVHUB_LANDING=off`, run `sh scripts/prod/start.sh`: `/` is the app again, without a release |

## D8. Configuration and deploy

| Setting | Type | Default | Where |
|---|---|---|---|
| `DEVHUB_LANDING` | `on`, anything else is off | `off` | `compose.yaml` (`proxy.environment`: `${DEVHUB_LANDING:-off}`), `.env.example`, `.env` on the VPS |

The rule for `deploy/Caddyfile`, before the handler of the web app:

```
	# "/" answers by cookie: no cache may keep one answer for the other.
	@root path /
	header @root Cache-Control "no-cache"
	header @root +Vary Cookie

	@landing {
		path /
		method GET HEAD
		expression `"{$DEVHUB_LANDING:off}" == "on"`
		not header_regexp Cookie (^|;\s*)devhub_session=
		file {
			root /srv
			try_files /landing.html
		}
	}
	handle @landing {
		root * /srv
		rewrite * /landing.html
		file_server
	}
```

- Vite: `build.rollupOptions.input = { app: "index.html", landing: "landing.html" }`. Assets get hashed names under `/assets/`, which Caddy already caches for a year.
- Development: Vite has no such rule; the page is at `http://localhost:5173/landing.html`.
- Order on production: the release first (page there, switched off), then the `.env` line and `start.sh`. Compose makes the proxy container again when the image or a variable changes, so the new
  Caddyfile is read. A change of the Caddyfile alone is not (OP-14).

## D9. Testing strategy

| Level | What | Where |
|---|---|---|
| Unit | The Contact address is the same in all places and not `example.com`; no number of tools in the text | `web/src/landing/landing.test.ts` |
| UI | Sizes, overflow, contrast at rest, targets, console, no JavaScript, reduced motion, scenes start again, mouse changes nothing | `web/e2e/ui/landing.spec.ts`, on `/landing.html` |
| End to end | S25: the table of answers below on the running proxy with `on`, and a throwaway container of the same image without the variable | `scripts/e2e_support/scenarios_landing.py` |

| Request to `/` | `on` | off or empty |
|---|---|---|
| no cookie; `?utm=1`; a cookie named `my_devhub_session` | landing | app |
| `devhub_session=x`, also after another cookie | app | app |
| the landing page's ETag, now with the cookie | 200, app | 200, app |

## D10. Decisions

- D10.1 A static page beside the app, not a React route. A route would load the whole app before the first word, mix two sets of styles and show nothing without JavaScript. Decided by: agent.
- D10.2 Caddy chooses by the cookie, not the app by its session. Decided by: agent, the owner approves (deploy).
- D10.3 Off by default. Decided by: owner (`requirements.md` §9.3).
- D10.4 Font files in the repository instead of two new packages: 60 KB, no change to `web/package.json`. Decided by: agent.
- D10.5 English only, an exception to "every visible string has EN and VI" (`web/CLAUDE.md`). Decided by: owner (§9.4).

## D11. Risks and open points

- **Shown on 2026-12-23 in a trial outside the repository** (Vite 8.4.4 of `web/`, `caddy:2.11.9-alpine`): the two entries build apart; the rule above is valid; with `on`, no cookie, `?utm=1` and the
  look-alike cookie got the landing page and `a=1; devhub_session=x` got the app; off and empty got the app (HTTP/1.1, no cookie). The trial build was not opened in a browser; the mockup itself was clean under the production CSP.
- Not tried: an image without `landing.html`; HTTP/2 and HTTP/3, where a browser may send cookies in pieces. T7 tries HTTP/2 over TLS.
- The scenes were measured on one PC (139 frames a second for G-8) and never on a phone. AC-4 includes the owner's phone.

## D12. Promises and their proof

| Promise | What could make it false | Proof (`path::name of the test`; a measurement: `path::the words of its row`) |
|---|---|---|
| A signed-in user never gets the landing page at `/` | Cookie order, a cached answer, an ETag | `scripts/e2e_support/scenarios_landing.py::S25 landing page` |
| Without the variable `/` is the app | An empty value, a wrong default | `scripts/e2e_support/scenarios_landing.py::S25 landing page` |
| An image without the page falls back to the app | The rule does not look for the file | `scripts/e2e_support/scenarios_landing.py::S25 landing page` |
| All text is there without JavaScript and with reduced motion | A text hidden until a script shows it | `web/e2e/ui/landing.spec.ts::reads without motion` |
| The page and the app share no code | An import across | `web/src/landing/landing.test.ts::shares nothing with the app` |
| At most 40 KB gzipped without fonts | New code | `web/src/landing/landing.test.ts::stays light` |
| The placeholder address never reaches production | Forgotten before the release | `web/src/landing/landing.test.ts::contact address is real` |
