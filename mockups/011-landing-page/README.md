# Mockups: the landing page of dev-hub.cloud

Status: **Approved** (2026-12-23): round 6, version **G-8**, `round-6/g-8.html`. Owner: "tôi chốt lại sẽ dùng version này. nó khá hay và phù hợp, sẽ chốt phần này để cho landing
page của project". Plan: `plans/011-landing-page/`; built with the app's typefaces and a thank-you behind Contact (its `requirements.md` §9). The other versions stay for comparison.

The pictures taken while checking (`screenshots/`) are not kept in git (owner, 2026-12-23); where a round below names them, they were local.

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

### Open for the owner (scores answered below)

1. A score for D, E and F, and which parts to combine?
2. Which address does Contact open? A form instead would need a server endpoint, so a plan.
3. Vietnamese too?

## Round 2 feedback (owner, 2026-12-23)

- "tôi cực kì ấn tượng với version d và e … nhưng lại bị lạm dụng hiệu ứng, user khi scroll, explore project họ sẽ bị ngợp, đồng thời ko focus chính vào nội dung".
- "đặt biệt khi hover chuột, làm quá nhiều thứ thay đổi làm mất tập trung … animation chỉ nên chiếm 30-40% còn lại nên focus vào bố cục và nội dung".
- F: "khá hay, nó đã simplify hơn rồi, nhưng background nó hơi gây mất tập trung, animation cũng ko ấn tượng, nội dung & text hơi ít".
- "Tạo thêm 1 mockup, cũng sáng tạo và tốt như vậy đi".

## Round 3

Entry: `round-3/index.html`; it opens from disk. One version, **G. Daybook** (`g-daybook.html`): the light points of D and the clock and sky of E, in a page to read.

| Section | Moves? |
|---|---|
| Opening: the points gather into the mark | Once, 2.4 s, then still |
| "Every machine knows only half" | No |
| One day: the clock and sky fill the left half, the text scrolls on the right | The clock turns once for each entry, 1.3 s |
| "Read the notes as they were": the note then and now | No |
| "You do the work. Your agent keeps the record." | No |
| "It lives on your own server": the ring of points | Once, 2.2 s, then still |
| Contact, at dawn | No |

### Decisions in the design (agent)

- The mouse changes nothing but the colour of the Contact button.
- No pinned scene: the page scrolls like any page, and the clock follows the entry being read.
- An effect has its own frame; text to read stands on the plain ground. Only the headline and one sentence of the contact section stand on the sky.
- More text than round 2: the reason for each step of the day, notes then and now, who does what, four rules of the server.
- No pause button, because nothing moves by itself for more than a few seconds.

### Checked

Chromium, 2026-12-23, opened from disk, nine window sizes from 360 x 640 to 1920 x 1080: nothing clipped, contrast AA on the drawn pixels, no console
error, also under the production CSP. Moving the mouse changes no pixel. 35 seconds of constant scrolling: 144 frames a second, no memory growth.
Also: keyboard skip link, reduced motion, no JavaScript. Safari, Firefox and a real phone come with the build.

### Open for the owner (G accepted as the direction)

1. Is G the one to build, or what should change?
2. Which address does Contact open? (`contact@example.com` is a placeholder.)
3. Vietnamese too?

## Round 3 feedback (owner, 2026-12-23)

- "Version G khá đúng với expect của tôi đó, các hiệu ứng độc lập với text, ko ảnh hưởng, background ko gây mất tập trung. cách bạn kết hợp cũng khá hay".
- "Dựa vào đó, phát triên thêm 3 version nữa, khác biệt hơn, nhưng vẫn giữ các rule như nãy giờ".
- "Tôi muốn có thêm 1 vài hiệu ứng nhẹ khi text xuất hiện … nhẹ nhàng, tinh tế, đừng có lố".

## The rules so far

1. Dark ground, teal and orange, Chivo: the look of the product.
2. An effect has its own frame, away from the text. It plays once and rests. Motion is about a third of the page; layout and content are the rest.
3. The mouse changes nothing but the Contact button. The ground behind text is plain. The page scrolls like any page.
4. Enough text to understand the product, and nothing in it that a release makes stale.
5. The only action is Contact.
6. Text arrives softly, in about a second. From round 5: an effect plays again when the reader scrolls back to it.
7. The mockup opens from disk by double click.
8. The opening does two things at once: it is a built scene that impresses, and the scene itself tells what the visitor gets (owner on G-3: "ko có ý nghĩa
   hay value gì cả"; on G-4 to G-6: "quá basic, đơn giản, ko có gì ấn tượng").
9. From 2026-12-23 all work stays in `round-6/`. To change or remove something, add a new file there and leave the versions that exist as they are (owner:
   "từ bây giờ work trên folder này. khi cần sửa - xóa gì đó thì tạo thêm file trong đây").

## Round 4

Entry: `round-4/index.html`.

| | H. Board | I. Object | J. The missing second |
|---|---|---|---|
| File | `h-board.html` | `i-object.html` | `j-missing-second.html` |
| Idea | A flip-dot board announces what each chapter is about | The mark is a solid thing: apart, then joined by the missing piece | One failure is measured, 2.0 s against 3.1 s, and explained |
| Framed effect | The discs flip once for each chapter | Each plate turns its object into place once (ray-marched WebGL) | The pen draws once; three bars grow once, to scale |
| Layout | Board across the top, text in two columns below | Museum catalogue: large plates, text beside them | Newspaper: columns, huge figures, a table |
| Headings arrive | Word by word, a small rise | From soft to sharp | From left to right, as if written |
| Speaks to | People who want to see what it does, step by step | People who meet the brand for the first time | People who know this pain |
| Weakest at | The board takes a third of the window while reading | The least product detail | Tells one case, the wider use comes later |

Body text fades up by 12 px, and the line that matters in a note or log is marked as if with a highlighter. Both are the same in all three.

### Checked

Chromium, 2026-12-23, opened from disk, eight window sizes: no clipping, no console error, also under the production CSP; the mouse changes no pixel.
One contrast warning is left in J at 1024 x 768 and was not followed up, because the round is closed.

### Open for the owner (answered below)

1. Scores for H, I and J against G. Which one is built, and with which kind of text effect?
2. Which address does Contact open? (`contact@example.com` is a placeholder.)
3. Vietnamese too?

## Round 4 feedback (owner, 2026-12-23)

"Tôi thấy 3 version mới ko đẹp bằng G, tiếp tục enhance version G thay vì cố thêm một thứ mới." H, I and J are closed. On G:

| Owner | Cause | In G-1 |
|---|---|---|
| Opening: "text hơi bị lệch dưới" | The text was pinned to the bottom, the mark was centred | One middle line for both (140 px apart before, 1.5 px now) |
| Opening: "icon … lệch và ko đều" | Random depth pushed points outward, more on the right: legs 235 and 273 px wide, baton 67 and 48 px from the edges. Random places clump | The points rest in one plane, spread by an even sequence, with an even rim: 179 and 179 px, 43 and 43 px. The right edge is the page's edge |
| "Every machine knows only half": "nên có hiệu ứng xuất hiện" | It was still by design | Words rise, the two rules are drawn toward each other, text fades up |
| Ring: "chỉ chạy 1 lần duy nhất" | It was locked after the first time | Ring and mark gather again when they come back into view; text plays again when scrolled down to |
| Table: "hơi đơn giản, tìm cách khác" | Two columns of text | What you say as a quote, a wire through the mark, and the record your agent keeps |

## Round 5

Entry: `round-5/index.html`, version **G-1** (`g-1.html`). Everything else is G.

### Checked

Chromium, 2026-12-23, opened from disk, eight window sizes from 360 x 640 to 1920 x 1080, the owner's 1522 x 698 among them: nothing clipped, contrast AA on the
drawn pixels, no console error, also under the production CSP. The mouse changes no pixel. Mark, rules, quotes and ring play again after scrolling away
and back. 130 frames of slow scrolling, down and up, show no black area (the ring's frame was black for a moment before this was fixed). Also: keyboard
skip link, reduced motion, no JavaScript. Safari, Firefox, Brave and a real phone come with the build.

## Round 6

Entry: `round-6/index.html`, newest version first. Every version is G-1 with another opening and another Contact button; the rest of the page is the same.

### G-2, and the feedback that asked for it

On G-1 (owner, 2026-12-23): the large mark in the opening "ko hợp lắm"; the noise of log lines in D is "khá ấn tượng"; "thiết kế lại phần đầu tiên";
the Contact button is "khá basic". G-2 (`g-2.html`): a wall of log lines writes itself, one line splits and opens a clean band for the text; Contact is
teal, white and orange pixels.

### G-3, and the feedback that asked for it

On G-2 (owner, 2026-12-23): "Button contact ko ổn, ko phù hợp"; "hiện tại animate đang theo chiều ngang, tôi thấy ko ổn lắm, tìm cách trình bày khác".

| Part | In G-3 (`g-3.html`) |
|---|---|
| Opening | Log lines run into the depth and meet in one bright place on the horizon: teal from the dev side, orange from the test side. The horizon lights up, then the floor unfolds downward and rests. The text stands above it on plain ground |
| Contact | A dark capsule, the shape of the mark, lit from below like the horizon. Pointed at or focused, light rises and fills it. CSS only |

### Checked

Chromium, 2026-12-23, G-2 and G-3, opened from disk, eight window sizes from 360 x 640 to 1920 x 1080, the owner's 1522 x 698 among them: nothing clipped,
no console error, also under the production CSP. The mouse changes nothing but Contact. The opening, the rules, the quotes and the ring play again after
scrolling away and back. No black area in 130 frames of slow scrolling. Also: keyboard skip link, reduced motion, no JavaScript. The contrast check names one
label at 390 x 844 ("For the build that failed"): it was measured before its card had appeared. Safari, Firefox, Brave and a real phone come with the build.

### G-4, G-5, G-6, and the feedback that asked for them

On G-3 (owner, 2026-12-23): "nhìn nó ko có ý nghĩa hay value gì cả, đừng bias vào những gì tôi nói nữa, thử phát triển thêm 3 version khác đi (fix mỗi page đầu
tiên này thôi)". Each says one thing the visitor gets, with the content of the product:

| Version | Opening |
|---|---|
| G-4 | "Why did last night's test fail?" A note plus a log is the reason, on daylight ground |
| G-5 | "Stop pasting logs to your agent." The same question without and with DevHub, side by side |
| G-6 | "What one machine knows, every machine knows." Each machine lacks two of four things; they come over from the other |

### G-7, G-8, G-9, and the feedback that asked for them

On G-4 to G-6 (owner, 2026-12-23): "cả 3 version mới đều ko ổn, quá basic, đơn giản, ko có gì ấn tượng, thêm 3 version nữa đi".

| Version | Opening |
|---|---|
| G-7 | "One line explains the failure. Your agent finds it." The reader stands in a drum of log lines; it spins past, stops, and the log line and the note that explain the failure open in the middle |
| G-8 | "It failed at night. By morning your agent knows why." One night over the water: the lab at 21:40, the log crossing on the wire at 21:48, sunrise and the reason at 08:20 |
| G-9 | "Everything your team knows, in one place." Pages adrift file themselves into one ring; the note and the log that matter come out |

Each scene plays once in 5 to 7 seconds and rests. Contact is in the opening; the one in the header arrives when the opening is left.

### Checked, G-4 to G-9

- Eight sizes from 360x640 to 1920x1080 for G-7 to G-9: no overflow, no console message, tap targets of 44 px, contrast measured on pixels. Left:
  "For the build that failed" at 390x844 is measured before its card has arrived; Contact in G-9 at 1024x768 is 4.4 of 4.5 for a moment of the scene.
- Without JavaScript, reduced motion, skip link, mouse, replay: clean, but the opening of G-5 was still moving when it was measured.
- No black area while scrolling (G-7 to G-9), clean under the production CSP, 139 to 144 frames a second at 1920x950.

### G-10, G-11, G-12, and the feedback that asked for them

On G-7 to G-9 (owner, 2026-12-23): "Quá đẹp mắt, cả 3 version ko có gì để chê. Tôi muốn thấy nhiều hơn về năng lực của bạn cũng như các skills
ui ux bạn có thể sử dụng, thiết kế thêm 3 version khác nữa đi, lần này thiết kế full pages chứ ko chỉ phần đầu tiên."

Each is a whole page with its own idea, layout, words and scene; none uses the shared lower page of G-4 to G-9.

| | G-10 | G-11 | G-12 |
|---|---|---|---|
| Opening line | "Build here. Test there. Lose nothing in between." | "Two machines. One answer." | "Never lose the thread" |
| Idea | A model world: the dev desk, the archive (DevHub), the test lab, a railway between them | Two perforated sheets; each alone is noise, laid on each other the answer lights up | One thread twisted from a teal and an orange strand; it frays where the test fails |
| What moves | The camera and the train follow the chapter; the last chapter is night | Four scenes that play once and rest; the build that failed brings its own sheet back | The thread grows with the reader and ends as a loop around Contact |
| Sections | Seven chapters, one model behind all of them | Apart, the product as live HTML, what you say, old build, own server on solid teal | Two strands, a day of four stops, a ring around "2 s", own server |
| Ground | Light paper, night at the end | Near-black, one teal chapter | Near-black |
| Made with | A small 3D renderer with sun, soft shadows and lamps, by hand | Real visual cryptography in a shader: neither sheet holds the message by itself | 420 fibres that follow points placed in the layout |

Decisions (agent): G-10 leaves the dark ground on purpose, to show a second mood next to two dark ones. In G-10 and G-12 the scene follows the scroll and
moves a little at rest; the page itself scrolls like any page. All three keep the rest of the rules above.

### Checked, G-10 to G-12

- Full run over eight sizes from 360x640 to 1920x1080, plus no JavaScript, reduced motion, skip link, mouse and replay: no overflow, no console
  message, 138 to 143 frames a second at 1920x950. Found: in G-10 the closing text is weak while day turns to night; in G-11 the heading breaks into four lines at 1440, one
  sheet crosses the text while the builds change, and the wrong build is marked under reduced motion; in G-12 the thread touches a heading at 1024.
- These were changed in the files, but not measured again: the owner chose G-8 first. The production CSP was not run on G-10 to G-12.

### Open for the owner

1. Which page: **G-8** (answered).
2. Which address does Contact open? (`contact@example.com` is a placeholder.) Carried to the plan.
3. Vietnamese too? Carried to the plan.

## When one is chosen

`/` is today the web app: a signed-out visitor is sent to `/login` (`web/src/routes.tsx`). The landing page takes `/` for signed-out
visitors and a signed-in user still lands in the first project. How it is served is for the plan; `deploy/Caddyfile` and `web/Dockerfile` are risky paths.
The three added fonts (Schibsted Grotesk, Chivo, Chivo Mono) are SIL OFL 1.1, from Fontsource.
