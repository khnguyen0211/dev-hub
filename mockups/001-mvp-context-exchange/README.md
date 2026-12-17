# Mockups — plan 001, MVP context exchange

Status: **Approved** (round 4d, the base for plan 001: "mockup đã ổn, dựa vào đó mà phát triển", 2026-12-17). Round 1: **Rejected**. Round 2: **Rejected** (off target). Round 3: **Rejected** (look and layout).

Open `round-3/index.html` over http (for example `python -m http.server` in this folder). Every page has
theme (light / dark / system) and language (EN / VI) switches at the bottom of the rail, tooltips on hover,
details on click, and a "Mockup state" bar where states exist. Sample data only.

## Round 4d: a project is a folder the owner structures (2026-12-17, ADR 0005)

| Page | Change |
|---|---|
| `files.html` | One tree of owner-defined folders (lock = owner folder, open lock = members may add sub-folders), a revision picker (r14), per-file versions, the owner's folder description, states "push refused" (every bad path listed) and "empty project" (two ways to start) |
| `builds.html`, `runs.html` | Their own menu items; a build records the project revision (r9) it was published at |
| `projects.html` | Members are machines with a role (owner, member) and a token; the structure table (folder, description, file types, open); new-project dialog with the two ways to start |
| `home.html`, `activity.html` | Revisions instead of context snapshots; `push_files`, `read_file`; a refused push and a member's push in an open folder |

`context.html` redirects to `files.html`.

## Round 4c: one page per kind, all pages drawn (2026-12-17)

Owner: machines and projects are fine; showing context, builds and runs in one Files tree "chưa ổn"; asked how
a mixed folder (md, html, xlsx) is classified; asked for a one-word name for "test run" → **Run**.

| Page | Layout |
|---|---|
| `context.html` | Explorer (snapshot picker) · document viewer · inspector |
| `builds.html` | Build list (version, context, runs, errors) · build chain and files · inspector |
| `runs.html` | Runs by date with filters (all, with errors, not pulled) · log viewer · inspector |
| `activity.html` | Every agent call, filters by machine and kind, refused calls in red |
| `roadmap.html` | Phases 1–5 and what later phases build on from the MVP |

The rail groups the kinds under "Records" so a new kind is a new item; its help popover shows how an agent
decides where a file goes (clear intent → tool; mixed folder → split with a dry-run plan; unclear → ask;
wrong kind → server refuses with the right tool). `files.html` redirects to `context.html`.

## Round 4b: the project model of ADR 0004 (2026-12-17)

The owner accepted the round 4 look ("round 4 tôi thấy khá ổn") and asked how files are classified and where a
build goes. After the debate the owner accepted the agent's model ("bạn nói rất hay và hoàn toàn hợp lý"):
context snapshots, builds and test runs, linked run → build → context, folders bound to projects (ADR 0004).

| Page | What changed |
|---|---|
| `files.html` | Explorer roots are the three kinds: Context (snapshot picker v4 · commit), Builds (with their context), Test runs (by date, each tagged with its build, or "no build"). Build view: chain commit → context → build → runs, files with SHA-256. Run view: lineage chips build 1.4.2-rc4 · ctx v3; opening the context from a run shows v3 with a banner "newest is v4, adds R4, not in rc4" |
| `home.html` | Lineage swimlanes (context / builds / runs over days), readiness checklist instead of required/optional shelves, recent runs, agent activity |
| `projects.html` | Master-detail: bound folders with a binding diagram, storage per kind, who pushes what, retention and limits (proposed) |
| Rail | Project picker only changes the view; agents popover shows each machine's bound folder; no Machines page |

Activity and roadmap are still placeholders.

## Round 4: round 2 look, round 3 content, dense layout (2026-12-17)

One page first (`round-4/files.html`) so the owner can settle layout and look before the other pages.

| Owner feedback on round 3 | Round 4 answer |
|---|---|
| Too much empty space, space not used | Full-height IDE layout: explorer (all 3 shelves as tree roots) · viewer (file tabs) · inspector always visible (details, versions, agent access, outline, MCP call); status bar; no page header block |
| Why a Machines page? Claude joins through the connector | No Machines page. Agents connect through the Claude connector (OAuth, `/mcp`), appear by themselves; a rail chip "Agents · 2 connected" opens the list with Disconnect. To verify in plan 001: Claude Code OAuth for remote MCP servers |
| Round 2 vibe looked solid and sharp; round 3 too soft, childish | Round 2 tokens back: IBM Plex Sans / Mono / Condensed labels, paper and graphite, 2 px radius, hairlines, ink buttons; tooltip, popover and drawer restyled square |

Kept from round 3: light / dark / system, EN / VI, tooltip on hover, details on click, diagrams.
Browser check: 1280 / 1440 / 1920 × light / dark × EN / VI, no page overflow (the page never scrolls; panes
scroll), no console error; agents and not-pulled popovers, empty-project state looked at.

## Round 3: the MVP as the owner defined it (2026-12-17)

Owner: "server chỉ là nơi chuyển tiếp các file thôi, nó ko phân luồng đến từng ticket … hiện tại chỉ có 2
thành phần tham gia, tôi (máy dev), và máy test".

| Step | Who | What happens |
|---|---|---|
| 1 | Owner | Deploys the server, creates the project, connects 2 machines |
| 2 | Dev machine agent | Extracts knowledge and the harness into files and **pushes** them to the project |
| 3 | Test machine agent | After testing, **pushes** the logs to the project |
| 4 | Test machine agent | Sees odd behaviour: **reads** knowledge and harness files from the project and explains it |
| 5 | Dev machine agent | **Pulls** the logs and finds the cause |
| — | Both | Work on the same **active project**; the model holds many projects, the MVP uses one |

Removed from round 2: threads per ticket, entries, checklist matrix, next move, relay strip. The server
stores and serves files by project; it does not route work.

### Design direction (round 3)

| Part | Choice | Why |
|---|---|---|
| Metaphor | **One shared shelf per project**: dev puts knowledge and harness on it, test puts logs; each agent takes what it needs | The whole MVP in one picture |
| Signature | **Flow diagram** on Home: dev-pc → shelf ← test-pc, animated push and pull; every part has a tooltip and opens details on click | Owner: diagrams and animation instead of text |
| Story | **How it works** page: the 5 steps as an animated storyboard with the prompts to say to Claude | The owner understands the MVP without reading a spec |
| Layout | Bento grid of cards with varied sizes (ui-ux-pro-max: "Bento Box Grid") | Scannable, few words per card |
| Colour | Colour = source machine: dev teal (knowledge, harness), test orange (logs); green / red for state only | One meaning per colour |
| Type | IBM Plex Sans (UI), JetBrains Mono (paths, machines, commands) | ui-ux-pro-max "Developer Mono" pairing |
| Help | Short tooltip on hover or focus; full detail on click (popover or drawer); hover never the only way | ui-ux-pro-max UX: "Hover vs Tap", "Consistent help" |
| Motion | 1–2 animated elements per view (flow, storyboard); off with reduced motion | ui-ux-pro-max UX: "Excessive motion", "Reduced motion" |
| Themes, language | Light / dark / system; EN / VI, remembered per browser | Owner requirement |

## Screens (round 3)

| # | Screen | File | Shows | States |
|---|---|---|---|---|
| 0 | Round index | `round-3/index.html` | Links, concept | — |
| 1 | Sign in | `login.html` | Owner sign-in | normal, wrong password |
| 2 | Home | `home.html` | Flow diagram, the 3 shelves, the 2 machines, recent pushes and pulls | normal, just deployed |
| 3 | Files | `files.html` | Knowledge / Harness / Logs, file tree, preview (markdown, log with find), push history | knowledge, harness, logs, empty |
| 4 | Machines | `machines.html` | dev-pc and test-pc, status, token, 3-step connect diagram | normal, token created |
| 5 | Projects | `projects.html` | Projects, the active one, switch for both machines | normal, switch confirm |
| 6 | How it works | `how.html` | Animated storyboard of the 5 steps, prompts for Claude | — |
| 7 | Roadmap | `roadmap.html` | Later phases on one line, details on click | — |

## Browser check (round 3)

Playwright, 8 pages × 1280 / 1440 / 1920 px × light / dark × EN / VI = 96 renders: no horizontal overflow, no
console error; plus extra states (logs, harness, history, file drawer, just deployed, token created, project
switch, storyboard steps 4 and 5, roadmap popover). Looked at and fixed: drawer diagram clipped, roadmap
stops misaligned and of uneven width. Kept: the 1440 px renders in `round-3/screenshots/`.

## Round 2 concept (rejected): "the relay"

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
| 2 | "tôi thấy hơi phức tạp quá rồi, nó ko cần detail sâu hơn từng ticket như vậy … server chỉ là nơi chuyển tiếp các file thôi … có vẻ như mockup v2 đã hoàn toàn lệch hướng? tạo một mockup v3 … bắt buộc có: dark-light-system themes, support EN/VI, luôn dùng skills … tool-tip, khi click vào show detail … diagram, mô hình, animation" | Round 3: MVP re-scoped to project file sharing (push / read / pull), no threads; diagram-first, tooltips and click details, 3 themes, EN/VI |
| 3 | "bạn thực sự nghĩ ui-ux như vậy là ổn à? tôi thì đang nhìn thấy cực kì nhiều khoảng trống, chưa tận dụng và tối ưu được … tại sao lại có machines ở đây? … claude connect đến hub thông qua connector, thì việc add machines thủ công vậy có nghĩa gì? … vibe, theme, font tôi thích của round-2 hơn, nhìn nó cứng cáp, và sắc sảo, tin cậy cao hơn. round 3 … soft quá, nhìn hơi trẻ con" | Round 4: dense IDE layout, Machines page removed (connector), round 2 look |
| 4 | "round 4 tôi thấy khá ổn, trừ phần này … dựa vào đâu bạn phân biệt đc cái nào là knowledge, cái nào là harness, và cái nào là logs? … build 1 bảng (.msi, .exe) … đây cũng là một use case" then "hãy đưa ra quan điểm của bạn để cùng tranh luận" then "bạn nói rất hay và hoàn toàn hợp lý … update lại round 4" | Round 4b on ADR 0004 |
| 4b | "ở machine và project tôi thấy tương đối ổn rồi … mở files, show luôn cả builds và test-run thì thấy chưa ổn … folder test gồm markdown, html, excel … làm sao phân loại?" and "thay vì dùng từ test run, dùng từ nào 1 từ thôi" | Round 4c: one page per kind, Run, classification by intent with dry run |
| 4c | "hub này là nơi lưu trữ file … project chỉ là một folder … chỉ có owner mới có quyền structure project, member chỉ read, pull và contribute … tạo folder structure A → sync B lên, thì block & báo lỗi" then "đồng ý với các suggestion của bạn, cho phép thêm file mới, không xóa file" | ADR 0005, round 4d |
| 4d | "mockup đã ổn, dựa vào đó mà phát triển, enhance feature" | Approved; plan 001 |


## Round 5: sign-in page (Approved)

Owner (2026-12-17): "thiết kế lại page login cho đẹp và bắt mắt hơn tí, hiện tịa nhìn basic và thô sơ quá, nhớ
follow vibe & theme project, đừng để xảy tình trạng mỗi page 1 style". Entry: `round-5/login.html`.

Only round 4 tokens and components (`assets/app.css`, unchanged copy); `assets/login.css` adds the layout.

| # | Decision | Why |
|---|---|---|
| L1 | Split page: a **stage** (left) explains what the hub carries, the form sits on the right | The old card on an empty page said nothing about the product |
| L2 | Signature element: the **relay** dev-pc → dev-hub → test-rig-1 with packets `files r14`, `build 0.4.2`, `run #12 pass` moving on the wires, and the same `.lineage` chip the app uses | The lineage revision → build → run is the product's signature (design system) |
| L3 | The stage is an **illustration** with sample names, labelled as such; nothing from the server is shown before sign-in | No data leaks to an anonymous visitor |
| L4 | Errors show the server's own message (`The email or the password is wrong.`, rate limit "wait five minutes"); no tries counter | The UI renders what the API returns (rule web.md) |
| L5 | Password reveal button, Caps Lock hint, 40 px fields, Enter hint, busy state | ui-ux-pro-max: password visibility, submit feedback, labels |
| L6 | "server ready" chip from `/api/ready`; footer: machines use `DEVHUB_TOKEN`, not this form | Tells a visitor at once whether the hub is up and where agents connect |
| L7 | Motion: packets and wire dashes only; with reduced motion they rest at their middle positions | Excessive-motion and reduced-motion rules |
| L8 | Under 1100 px the stage shrinks to a brand strip; at 1600 px and wider it is centred and a step larger | Checked at 390, 1280, 1440, 1920 |

States: normal, wrong password, rate limited, signing in, caps lock. Screenshots: `round-5/screenshots/`.
Owner (2026-12-17): "OK good, mockup khá đẹp và đúng expect rồi đó … default của các ngôn ngữ là EN, và default
theme là SYSTEM … tôi approve mockup, update code REACT trực tiếp đi". Built in `web/src/features/auth/`.
