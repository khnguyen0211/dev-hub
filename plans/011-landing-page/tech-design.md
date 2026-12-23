# Plan 011: The landing page of dev-hub.cloud — Tech design

Read with `requirements.md`. The look, the words and the behaviour are the mockup's: `mockups/011-landing-page/round-6/g-8.html`.

## D1. Overview

```
GET /  ──► Caddy (proxy container)
            ├─ DEVHUB_LANDING=on and no cookie devhub_session ──► /srv/landing.html   (static, own scripts, the app's tokens and fonts)
            └─ else ──────────────────────────────────────────► /srv/index.html     (the app, as today)
every other path: unchanged
```

One more HTML entry in the existing Vite build; one more rule in the existing Caddyfile. No server code, no database, no new container.

## D2. Architecture and modules

| File | Holds |
|---|---|
| `web/landing.html` | The markup of `g-8.html` with `data-theme="dark"`, title, description, canonical and Open Graph tags, the mark once as an SVG symbol, and the thank-you (`popover`) |
| `web/public/landing-live.js` | `live.js` of the mockup: a classic script that blocks, so that text which will arrive is never painted first (the CSP allows no inline script). After 3 s without scenes it makes the page plain |
| `web/src/landing/main.ts` | Entry: imports the styles, starts the scenes; an error makes the page plain |
| `web/src/landing/motion.ts`, `stage.ts` | Loop, arriving text, playing a scene / a WebGL canvas that goes away when anything about WebGL fails |
| `web/src/landing/night.ts`, `night-shader.ts`, `points.ts`, `sky.ts`, `clock.ts`, `day.ts` | The scenes of the mockup as typed modules |
| `web/src/landing/landing.css`, `sections.css`, `night.css` | `base.css`, `g-rest.css`, `g-8.css`, without rules that G-8 does not use |
| `web/src/styles/tokens.css`, `fonts.css`, `wordmark.css` | **Shared with the app.** `fonts.css` was the list of imports in `main.tsx` and Storybook, `wordmark.css` a part of `app.css` |
| `web/public/og.png`, `web/public/robots.txt` | The opening at rest, without the button (1200x630, a screenshot of the page), the rules for search engines |

- The page takes only `.css` files from the rest of `web/src/`. Enforced by: `web/src/landing/landing.test.tsx::takes only styles from the app, never its scripts`.
- Files stay under 300 lines. Enforced by: `python scripts/check.py`.

Changed: (2026-12-23, owner §9.3) shared colours, typefaces and wordmark instead of a page with its own; no Chivo files, no ESLint rule. `play.ts` is a part of
`motion.ts`; `stage.ts` and `night-shader.ts` are new, one responsibility each.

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
- `robots.txt` allows `/`, `/assets/` and the public files, and disallows the rest, so search engines do not read an invitation link.
- Contact opens a text on the page: no address, no form, nothing is sent.

## D7. Failure behaviour

| What fails | What happens |
|---|---|
| WebGL missing, a shader the driver refuses, the graphics card taken back | The canvas is removed; text and Contact stay |
| The page's script does not load or throws | After 3 s, or at once, `live` is taken away: the plain page. In the mockup the first text and Contact stayed hidden (found by T1) |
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
- `/landing.html` itself answers the app, so the page has one address and is nowhere when it is off.
- Development: Vite has no such rule; the page is at `http://localhost:5173/landing.html`.
- Order on production: the release first (page there, switched off), then the `.env` line and `start.sh`. Compose makes the proxy container again when the image or a variable changes, so the new
  Caddyfile is read. A change of the Caddyfile alone is not (OP-14).

## D9. Testing strategy

| Level | What | Where |
|---|---|---|
| Unit | The mark and the name are the app's; every Contact opens the thank-you and no link leaves the page; no number of tools in the text; clock and sky | `web/src/landing/landing.test.tsx` |
| UI | Sizes, overflow, contrast at rest, targets, console, Contact by mouse and keyboard, no JavaScript, reduced motion, script or WebGL missing, scenes start again, mouse changes nothing, weight | `web/e2e/ui/landing.spec.ts`, on `/` of the running proxy |
| End to end | S25: the table of answers below on the running proxy with `on`, and throwaway containers of the same image: without the variable, with it empty or `off`, and without the page | `scripts/e2e_support/scenarios_landing.py` |

| Request to `/` | `on` | off or empty |
|---|---|---|
| no cookie; `?utm=1`; a cookie named `my_devhub_session` | landing | app |
| `devhub_session=x`, also after another cookie | app | app |
| the landing page's ETag, now with the cookie | 200, app | 200, app |

## D10. Decisions

- D10.1 A static page beside the app, not a React route. A route would load the whole app before the first word, mix two sets of styles and show nothing without JavaScript. Decided by: agent.
- D10.2 Caddy chooses by the cookie, not the app by its session. Decided by: agent, the owner approves (deploy).
- D10.3 Off by default. Decided by: owner (`requirements.md` §9.5).
- D10.4 The app's typefaces, no new font file and no new package. Decided by: owner (§9.3).
- D10.5 English only, an exception to "every visible string has EN and VI" (`web/CLAUDE.md`). Decided by: owner (§9.5).
- D10.6 The thank-you is the browser's own Popover: no script, so it works without JavaScript too, closes with Escape and gives the focus back. Decided by: agent.
- D10.7 The thank-you says that DevHub is open by invitation and whom to ask; it does not promise an answer, because nothing was sent. Decided by: agent.

## D11. Risks and open points

- **Shown on 2026-12-23 in a trial outside the repository** (Vite 8.4.4 of `web/`, `caddy:2.11.9-alpine`): the two entries build apart; the rule above is valid; with `on`, no cookie, `?utm=1` and the
  look-alike cookie got the landing page and `a=1; devhub_session=x` got the app; off and empty got the app (HTTP/1.1, no cookie). The trial build was not opened in a browser; the mockup itself was clean under the production CSP.
- Tried later the same day (T1, T7): an image without `landing.html` answers the app; over HTTP/2 with TLS a cookie sent in pieces is still seen. HTTP/3 was not tried.
- The scenes were measured on one PC (139 frames a second for G-8) and never on a phone. AC-4 includes the owner's phone.

## D12. Promises and their proof

| Promise | What could make it false | Proof (`path::name of the test`; a measurement: `path::the words of its row`) |
|---|---|---|
| A signed-in user never gets the landing page at `/` | Cookie order, a cached answer, an ETag | `scripts/e2e_support/scenarios_landing.py::s25_landing_page` |
| Without the variable `/` is the app | An empty value, a wrong default | `scripts/e2e_support/scenarios_landing.py::s25_landing_page` |
| An image without the page falls back to the app | The rule does not look for the file | `scripts/e2e_support/scenarios_landing.py::s25_landing_page` |
| All text is there without JavaScript and with reduced motion | A text hidden until a script shows it | `web/e2e/ui/landing.spec.ts::reads without motion` |
| The page runs none of the app's code | An import across | `web/src/landing/landing.test.tsx::takes only styles from the app, never its scripts` |
| At most 40 KB gzipped without fonts | New code | `web/e2e/ui/landing.spec.ts::stays light` |
| The page can be read when its script does not load or WebGL fails | Text hidden until a script shows it | `web/e2e/ui/landing.spec.ts::reads when its scripts do not load` |
| Contact leads nowhere but the thank-you, whose one link is the sign-in | Another link or an address comes back | `web/src/landing/landing.test.tsx::opens the thank-you from every Contact, and links only to the page itself and the sign-in` |
| A reload starts at the opening; Back from the sign-in returns to the place | The browser follows what the page said before the reload, not during it | `web/e2e/ui/landing.spec.ts::a reload starts again at the opening, Back returns to the place` |
