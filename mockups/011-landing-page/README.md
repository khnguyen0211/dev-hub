# Mockups: the landing page of dev-hub.cloud

Status: **Waiting for review** (round 2, 2026-12-23; round 1 reviewed). No plan yet; the number 011 follows mockup 010.

## Request

Owner, 2026-12-23: "tạo cho tôi các landings pages giới thiệu về dự án … landing pages sẽ là độc lập, ko liên quan gì đến các page
login hiện tại … tạo cho tôi 3 mockup khác nhau, để marketing cho project … nó sẽ đc deploy ở dev-hub.cloud trang chủ luôn".

## Round 1

Entry: `round-1/index.html` (opens from disk; the copy buttons need http: `python -m http.server` in `mockups/`).

| | A. Handoff | B. Field log | C. Lineage |
|---|---|---|---|
| File | `a-handoff.html` | `b-field-log.html` | `c-lineage.html` |
| Sells with | The idea and the brand | One story with evidence | The product, working on the page |
| Speaks to | A team that hears of DevHub for the first time | A developer or tester who knows this pain | A developer who judges tools by MCP, trust and hosting |
| Signature | The Baton at full height: each leg is a machine, the build is the baton | The page is read by the clock and a yellow highlighter marks only what leads to the cause | The lineage map; choosing a run lights its build and its revision |
| Look | Near-white, teal and orange fields, round ends | White paper, black type, one yellow | Near-black, hairlines, square corners, one light band |
| Type | Syne 800, IBM Plex | Schibsted Grotesk, IBM Plex Mono | Chivo, Chivo Mono |
| Interactive | Notes "for 1.4.2-rc4" or "today" | The trail in the header follows the reading | Five runs, three setup steps |
| Strongest at | Being remembered | Explaining why DevHub exists | Convincing a technical reader |
| Weakest at | Technical detail | Shows little of the product's reach | Cold for a reader who is not a developer |

Searches (`ui-ux-pro-max`): `--design-system` for a developer collaboration tool (bold and asymmetric → A), for editorial technical
documentation (Swiss, editorial grid → B) and for a dark developer tool (→ C), and the pattern "Product Demo + Features" (→ C). Its indigo,
pink and green palettes were not used: the colours come from the brand (A, C) or from the story (B). Rules of `design-taste-frontend` kept: no
violet, no invented customers, quotes or figures, no captions, no fade-in on scroll. Its build kit and finish gate were not used.

### The same facts on all three

One sample case: project `door-controller`, files r9 → build 1.4.2-rc4 → run #13 (`smoke-update`, fail). The notes at r9 say the updater waits
2 s, today's notes say 5 s, the controller needed 3.1 s. It shows the one thing only DevHub does: reading the notes **as they were for a build**.
CLI output, MCP tool names and the `<devhub-content>` block follow the code of 2026-12-23. Planned phases appear only in C, marked "Planned".

### Decisions in the design (agent)

- Main action "Set up a server", second "Sign in": there is no public sign-up, and the footer says dev-hub.cloud is by invitation.
- "Source on GitHub", never "open source": the repository is public but has no licence file.
- One theme for each page (A and B light, C dark). The chosen one gets its second theme in round 2 if the owner wants it.
- English only, like the default of the web app; the web app also has Vietnamese.
- No inline script and no outside file: the pages were checked under the CSP of `deploy/Caddyfile`.
- "Sign in" points at the approved sign-in mockup; in production it is `/login`.

### Checked (Chromium, 2026-12-23)

Seven widths from 360 to 1920 px: no sideways scroll, text contrast AA, targets 44 px high, no console error. Links, copy buttons, switches with
the keyboard, reduced motion and reading without JavaScript. Long commands scroll inside their box on a phone. Not checked: Safari, Firefox, a real phone.

### Open for the owner (closed by the feedback below)

1. Which one, or which parts of which?
2. A licence: without one nobody may legally run the code, and "Set up a server" is the main action of all three.
3. Is "Set up a server" right, or should the page ask for an invitation (needs a form or an address)?
4. Vietnamese too?

## Round 1 feedback (owner, 2026-12-23)

- A: "gần như lệch hướng, lệch vibe hoàn toàn … font-chữ, màu sắc cũng ko phù hợp. loại ngay từ đầu. nhưng page đầu tiên … khá ấn tượng, có thể để lại dấu ấn".
- B: "vừa vào ko có gì ấn tượng … có phần hiệu ứng thời gian khá hay. nhưng còn lại từ content, bố cục, màu sắc cũng ko hợp".
- C: "version matching với VIBE của dự án nhất, tuy nhiên … ko có gì ấn tượng, cũng không có animation gì cả, nhìn nó rất nhàm chán".
- "đừng nói rõ Ten tools for the agent … sau này update thêm tools thì sửa landing page à ??"
- "landing page chỉ là giới thiệu mà thôi, ko có button Sign In hay Set up server gì cả. Nên chỉ có nút contact thôi là đc".
- "Tôi luôn prefer tổ chức strucutre, layout sao cho ấn tượng, kết hợp với các hiệu ứng, animation … Enhance luôn cả phần background".

## Round 2

Entry: `round-2/index.html`; it opens from disk.

| | D. Signal | E. Night shift | F. Layers |
|---|---|---|---|
| File | `d-signal.html` | `e-night-shift.html` | `f-layers.html` |
| Idea | One field of light points is the whole page | The page is one day of a project | A project is three layers with a thread through them |
| Signature | Points gather into the Baton and become each thing the text speaks of | A giant clock turned by the scroll | A stack of plates that comes apart and turns to the reader |
| Background | The points themselves; they move away from the cursor | Dithered sun, sky and water that follow the hour | Contour lines that flow and rise under the cursor |
| Kept from round 1 | The strong opening of A | The time effect of B | The product screens and links of C |
| Strongest at | First impression, brand | Story: why DevHub exists | Showing what the product is |
| Weakest at | Shows no product screen | The longest scroll | The most detail at once |

All three keep C's ground, colours and type (Chivo, Chivo Mono). Search results used from `ui-ux-pro-max`: "Scroll-Triggered Storytelling",
"Parallax Storytelling", at most one pinned section a page, motion tied softly to the scroll.

### Decisions in the design (agent)

- The only action is **Contact**; `mailto:contact@example.com` is a placeholder. No sign-in link: existing users open `/login` directly.
- No tool counts, limits, commands, versions of DevHub or roadmap in the text, so a release does not make the page wrong.
- Effects are hand-written WebGL and CSS, no library and no outside file, and run under the CSP of `deploy/Caddyfile`.
- "Pause background motion" in the footer. Reduced motion or no JavaScript gives the same text on a plain, still page.
- The canvas lowers its own resolution when frames get slow, and phones get fewer points.

### Checked

Chromium, 2026-12-23. Every scene at nine window sizes from 360 x 640 to 1920 x 1080: nothing clipped or overlapping, contrast AA measured on the
drawn pixels, targets 44 px high, no console error under the production CSP. Also: opened from disk, keyboard skip link, pause, reduced motion,
no JavaScript. About 120 to 148 frames a second on an Intel Iris Xe. Safari, Firefox and a real phone come with the build.

The first hand-over was broken: the scripts were modules, which browsers refuse from disk, so the owner saw text and no effects. They are plain
scripts now, and the check opens the pages from disk through the chooser.

### Open for the owner

1. A score for D, E and F, and which parts to combine?
2. Which address does Contact open? A form instead would need a server endpoint, so a plan.
3. Vietnamese too?

## When one is chosen

`/` is today the web app: a signed-out visitor is sent to `/login` (`web/src/routes.tsx`). The landing page takes `/` for signed-out
visitors and a signed-in user still lands in the first project. How it is served is for the plan; `deploy/Caddyfile` and `web/Dockerfile` are risky paths.
The three added fonts (Schibsted Grotesk, Chivo, Chivo Mono) are SIL OFL 1.1, from Fontsource.
