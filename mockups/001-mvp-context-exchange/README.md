# Mockups — plan 001, MVP context exchange

Status: **Waiting for review** (round 2). Round 1: **Rejected**.

Open `round-2/index.html` in a browser (served over http, for example `python -m http.server` in `round-2/`).
Every page has a theme switch (light / dark) and, where it applies, a "Mockup state" bar for loading, empty
and error states. Sample data only.

## Round 2 concept: "the relay"

dev-hub exists because two machines that cannot see each other have to hand a ticket back and forth. The
design shows that hand-off everywhere, instead of a generic admin dashboard.

| Part | Choice | Why |
|---|---|---|
| Metaphor | A **relay between machines**: every entry is a packet one machine hands to another; a thread is the record of the hand-offs | It is the product's real job (dev → test → dev), so the UI explains the product by itself |
| Signature element 1 | **Lanes**: a thread is drawn as a sequence diagram, dev machine on the left, test machine on the right, the owner in the middle, each hand-off an arrow across the spine | Who said what to whom, and whose move it is, read at a glance; no other tool looks like this |
| Signature element 2 | **Relay strip**: a 2-line glyph in every thread row that shows the history of hand-offs (dots on the dev line and the test line) | The inbox shows the rhythm of a ticket without opening it |
| Signature element 3 | **Agent view**: any thread can flip to exactly what an agent receives from `get_thread` (the context packet, with its token count) | Agents are first-class users (vision principle); the owner sees what the agent sees |
| Signature element 4 | **Next move**: every thread says whose turn it is (dev machine, test machine, you, nobody); the overview groups work by it | Replaces "status" with the question the owner actually asks |
| Colour has meaning | Dev role = teal, test role = signal orange, owner = ink; pass = green, fail = red, waiting = amber hatch. No decorative colour; the main button is ink, not a brand colour | A colour always says who or what state; violet/indigo SaaS defaults avoided on purpose |
| Type | IBM Plex Sans (UI), IBM Plex Mono (keys, machines, logs, ids), IBM Plex Sans Condensed (labels) | One engineering family; mono is used for things an agent can type back (keys, refs, machine names) |
| Surface | Warm paper and graphite, 1px hairlines, 2px radius, dot grid behind lanes and the machine map | Reads like a bench notebook or a schematic, not a template |
| Density | Dense: 13–14px UI text, 30px controls, tables with 36px rows | A developer tool used all day next to an IDE |
| Vision visible | The left rail lists every phase of `docs/vision.md`: phase 1 live, phases 2–5 as numbered roadmap entries that open a blueprint preview; a Vision page shows the whole line and what the MVP already lays down for each phase | Owner: "thấy được cả vision … ít nhất là menu" |
| Avoided | Stat strips, gradient hero, glow, emoji, invented metrics, pill-everything, purple accent, shadcn default grey card look | Owner, round 1: "nhìn cực kì AI" |

Tools used: `ui-ux-pro-max` design system (product "developer tool, observability console"; it proposed dark
OLED, JetBrains Mono + IBM Plex Sans and a green accent; kept the mono + Plex pairing and the density, rejected
dark-only and the single green accent because colour here must carry role and state) and the
`design-taste-frontend` anti-slop rules (copy and visual tells).

## Screens (round 2)

| # | Screen | File | Purpose | Scenario | States shown |
|---|---|---|---|---|---|
| 0 | Round index | `index.html` | Concept, palette, type, links to every screen | — | — |
| 1 | Sign in | `login.html` | Owner signs in to the web UI | S1 | normal, wrong password |
| 2 | Overview | `overview.html` | Machine map with live hand-offs, work grouped by next move, today's events | S5 | normal, quiet day, a machine offline |
| 3 | Threads | `threads.html` | Inbox of tickets and topics with relay strip, next move, checklist result | S5 | normal, empty, loading, error |
| 4 | Thread | `thread.html` | DEMO-142 end to end: checklist matrix across runs, lanes, agent view, artifacts, owner composer | S2–S5 | relay, agent view, artifacts |
| 5 | Artifact | `artifact.html` | Log viewer: line numbers, find, error minimap, lines pinned by entries | S4, S5 | normal, indexing, index failed |
| 6 | Log search | `search.html` | Search all indexed logs, facets by thread, machine, level | S4 | normal, no results |
| 7 | Machines | `machines.html` | Machines as cards with role, capabilities, live MCP session, tokens; connect steps | S1 | normal, token just created |
| 8 | Vision | `vision.html` | The five phases as one line, MVP marked, foundations the MVP lays for each later phase | — | — |
| 9 | Roadmap previews | `preview.html#team` … `#harness` | Blueprint sketch of each later-phase area: what it will do, what the MVP already has | — | one per phase 2–5 |

## Browser check (round 2)

Playwright, 13 pages (9 screens + 4 previews) × 1280 / 1440 / 1920 px × light / dark = 78 renders: no
horizontal overflow, no console error. Looked at and fixed: machine-map labels running out of their boxes,
rail search label wrapping, a login animation square parked at the origin. Kept in `round-2/screenshots/`: the
1440 px renders and the extra states (agent view, token created, first run, empty, index failed).

## Design decisions in this round (for review)

| # | Decision | Why |
|---|---|---|
| M1 | Rail: workspace switcher; "Phase 1 · MVP" group (Overview, Threads, Log search, Machines); "Roadmap" group with phases 2–5 | Multi-workspace from day one; the vision is always in view |
| M2 | A thread is a **lanes** view of typed entries (brief, test run, question, answer, note), not a chat | Agents exchange structured packets across machines |
| M3 | Brief and test run share checklist ids (C1, C2…); the thread header shows a **matrix** of checklist × runs | Regressions and fixes across builds visible in one block |
| M4 | Every entry shows origin: machine, agent, time, via MCP or via web | Trust boundary |
| M5 | Entries are immutable; a new brief "supersedes" an older one | Evidence integrity |
| M6 | Log lines are referenced as `service.log#L48213`; the log viewer pins the entries that cite a line | Precise cross-machine debugging |
| M7 | A token is shown once, with the plugin install steps next to it | No token in files; setup in one screen |
| M8 | **Next move** per thread, computed by the server from the last entry kind and audience | The owner's first question; the UI does not derive it (rule web.md) |
| M9 | **Agent view** tab shows the server-rendered packet an agent gets, with its size | Debug what the agent knows; keep answers bounded |
| M10 | Overview has a live machine map (events feed); motion off when reduced motion is set | The relay is visible; it is the product's status page |

## Feedback log

| Round | Owner feedback (quoted) | Change |
|---|---|---|
| 1 | "tôi reject bản mockup hiện tại của bạn, nó quá chung chung, ko có gì đặt biệt, nhìn cực kì AI … dùng ui-ux-pro-max hoặc taste skills … mockup của bạn, tôi expect có thể nhìn thấy toàn bộ MVP và thấy được cả vision … ít nhất là menu, hoặc mention đến trong mockup MVP này" | Round 2: new concept (relay, lanes, relay strip, agent view, next move), new design system, overview and vision screens added, roadmap in the rail with blueprint previews for phases 2–5. The `mockup` skill now requires a design direction and a signature element before any page. |
| 2 | — | — |
