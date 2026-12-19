# dev-hub developer guide

One self-contained HTML page for developers and their agents who join dev-hub: the harness, the workflow, setup,
architecture, domain, MCP, auth, plugin and CLI, backend, frontend, quality, CI/CD and deployment. Each topic goes
from the general idea (Concept) to the mechanism (How it works) to how this repository applies it (In dev-hub).
Light, dark and system themes; English and Vietnamese; works offline (the IBM Plex fonts are embedded).

**It is a summary, not a source of truth.** The files it points to (`CLAUDE.md`, `docs/`, the code, `deploy/CLAUDE.md`)
win when they disagree. The page footer and the rail show the commit it was built from.

## Build

```sh
python docs/developer-guide/tools/build.py
```

Writes `docs/developer-guide/dev-hub-developer-guide.html`. Needs Python 3.13 only; it embeds fonts from
`web/node_modules/@fontsource/` when present (run `npm ci` in `web/` first), else the page falls back to system fonts.
Commit the sources and the built page together.

## Layout

| Path | What |
|---|---|
| `src/shell.html` | Page frame: top bar, rail, `{{NAV}}`, `{{CONTENT}}`, zoom dialog, `{{COMMIT}}`, `{{BUILT}}` |
| `src/style.css` | Tokens copied from `web/src/styles/tokens.css` (keep them in step), components, diagram classes |
| `src/app.js` | Theme and language switches, scroll tracking, search, copy buttons, diagram zoom, mobile menu |
| `src/sections/NN-*.html` | One or more `<section id data-title data-group>` per file, in file-name order; `<h3 id>` become rail sub-items |
| `tools/build.py` | Joins everything, renders diagrams and language pairs, embeds fonts |
| `tools/dgm_flow.py`, `dgm_seq.py`, `dgm_common.py` | The diagram languages below, rendered to themed SVG |

## Writing a section

- Every visible text is a pair: `«English‖Tiếng Việt»`; the build fails on an unmatched pair. Keep common software
  terms as they are in both languages (deploy, commit, build, token, hook…). Write a literal `«` or `‖` as `&laquo;`
  or `&#8214;`.
- Order inside a topic: `<span class="tier concept">`, then `tier mech`, then `tier here`.
- Components: `.cards` / `.card(.dev|.test|.ink)`, `.tbl-wrap > table`, `.code > .cap + pre`, `.callout(.info|.warn|.rule|.agent)`,
  `.steps`, `.two`, `.kv`, `.chip`, `.src` (sources at the end of a section).
- Never write the VPS address, a key, a password or a `.env` value: the guide is meant to be publishable.

## Diagram languages

A diagram is `<dgm kind="flow|seq" title="«…‖…»"> … </dgm>`, one statement per line. Labels are double-quoted, may
hold a language pair and `\n`, and use raw `<` and `&` (the renderer escapes them).

`kind="flow"`:

```
size 980 300
zone id x y w h [style] "label"
box  id x y w h style "title" "sub line" …        styles: plain dev test hub ink soft pass fail wait ghost
pill id x y "text" style
note x y "text" [start|middle|end]
edge a[.side[pct]] -> b[.side[pct]] : label {color}   arrows: -> --> <-> ==>   sides: t r b l   colors: ink muted dev test pass fail wait hub
```

`kind="seq"`:

```
gap 200
actor id "label" style
a -> b : label {color}      (a -> a is a self message; --> is a reply)
note a b "text"
phase "label"
```

After a change, check every diagram in a browser in light, dark, EN and VI: a label must not sit on a box or leave the
picture. Serve the folder (`python -m http.server 8777 --bind 127.0.0.1` in `docs/developer-guide/`) rather than
opening the file, and check 375 px wide for horizontal scrolling.

## Keeping it current

When a plan changes what a section describes, update the section in the same commit and rebuild. Where things stand
(what production runs, what is next) is never written here: it is in `docs/STATE.md`.
