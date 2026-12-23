**Status:** Waiting for owner check — 2026-12-24 — approved by the owner (§9: "… mà triển khai"); T1 to T9 done, live since 2026-12-24; left: AC-4 and AC-5 by the owner

# Plan 011: The landing page of dev-hub.cloud — Requirements

Marketing for the product that already runs in production. Number 010 is kept for the open points (`docs/STATE.md`); 011 is the number of the mockup.

## 1. Request

Owner, 2026-12-23:
- "tạo cho tôi các landings pages giới thiệu về dự án … landing pages sẽ là độc lập, ko liên quan gì đến các page login hiện tại … nó sẽ đc deploy ở dev-hub.cloud trang chủ luôn"
- "011-landing-page/round-6/g-8.html -> tôi chốt lại sẽ dùng version này. nó khá hay và phù hợp, sẽ chốt phần này để cho landing page của project"
- "kiểm tra xem có cần lập plan detail hay gì ko ? … phần này có cần config thêm nginx trên VPS KO ? … tạo plan hoặc handoff, section sau sẽ triển khai"
- "Viết plan, rồi reference đến mockup là được … note thêm các nhận xét của tôi trong quá trình làm mockup"

### Does it need a plan, and does the VPS need nginx?

| Question | Answer | Why |
|---|---|---|
| A plan? | Yes, this small one | The page itself could be copied, but `/` already belongs to the web app, and the rule for it changes `deploy/Caddyfile` and `compose.yaml` (risky paths) |
| nginx on the VPS? | No | Caddy in the `proxy` container already serves the domain and its TLS. DNS, certificate, ports and firewall stay as they are |
| Anything on the VPS? | One line in `.env`: `DEVHUB_LANDING=on`, then `sh scripts/prod/start.sh` | D8: off by default, because everybody who installs DevHub gets the same files |

## 2. Goals

- A visitor who is not signed in and opens `https://dev-hub.cloud/` sees the page of the mockup.
- A signed-in user who opens `/` still lands in their project, as today.
- An installation of somebody else does not show our marketing page.

## 3. Users and scenarios

| # | Who | Does |
|---|---|---|
| S1 | A visitor, no session | Opens `/`, reads, presses Contact; a short thank-you opens on the page |
| S2 | A signed-in user | Opens `/` and gets the first project's overview, or the invitations |
| S3 | A user whose session ended | Opens `/`: with the old cookie the app sends them to `/login`; without a cookie they see the landing page |
| S4 | An admin of another installation | Does not set the variable: `/` is the app, as today |
| S5 | A visitor with reduced motion, without JavaScript, or without WebGL | Reads the whole page, still |

## 4. Functional requirements

| # | Requirement | Scenario |
|---|---|---|
| FR-1 | The page has the layout, structure, words and motion of the mockup G-8, in the app's colours and typefaces (§9.3). One sentence differs: "Tell us how your team builds and tests …" promised a channel that §9.1 took away | S1 |
| FR-2 | With `DEVHUB_LANDING=on`, a GET or HEAD of `/` without the cookie `devhub_session` answers the landing page; with the cookie it answers the app | S1, S2, S3 |
| FR-3 | With the variable missing, empty or any other value, `/` answers the app | S4 |
| FR-4 | Every other address answers as today: `/login`, `/join/…`, `/connect`, `/p/…`, `/api`, `/mcp`, the OAuth paths | S2 |
| FR-5 | Contact, in the header, the opening and the end, opens a thank-you over the page and leads nowhere else; the thank-you has one link, "Login", to `/login` (§9.6). It does not say that a message was received, because none was sent | S1 |
| FR-6 | Without JavaScript, without WebGL and with reduced motion all text and Contact are there, and nothing moves | S5 |
| FR-7 | A shared link shows a title, a text and a picture (Open Graph); `robots.txt` lets search engines read `/` and nothing of the app | S1 |

## 5. Non-functional requirements

- **One look, two pages:** the page takes tokens, typefaces and the wordmark from `web/src/styles/`, so a change there reaches both; it loads none of the app's scripts (React).
- **Weight:** HTML, scripts and styles at most 40 KB gzipped together (18 KB), fonts at most 150 KB (139 KB, most of them the files the app uses too).
- **No third party:** no analytics, no font or script from another host. The CSP in `deploy/Caddyfile` is not changed.
- **Sizes:** no sideways scroll from 360x640 to 1920x1080; text contrast 4.5, large text 3; targets 44 px; no console message.
- **Dependencies:** no new package.

## 6. Out of scope

- A contact form, pricing, a blog, docs, analytics.
- Moving the app to `app.dev-hub.cloud`: `DEVHUB_PUBLIC_URL` is the OAuth issuer and every connected device would have to sign in again.
- The other mockup versions. They stay in the folder for comparison.

## 7. Mockup

**`mockups/011-landing-page/round-6/g-8.html`** (opens from disk by double click). Its parts:

| Part | Files in `round-6/assets/` |
|---|---|
| Opening: one night over the water | `g-night.js`, `g-play.js`, `g-8.css` |
| The rest of the page: halves, the day with its clock, notes as they were, what you say, own server, end | `g-rest.js`, `g-rest.css`, `g-points.js` |
| Shared: the loop, WebGL, how text arrives, the look | `motion.js`, `live.js`, `base.css`, `fonts/`, `favicon.svg` |

### What the owner said while the mockups were made, and what it means for the code

The full text of every round is in `mockups/011-landing-page/README.md` ("The rules so far"). The implementer keeps these:

| The owner's words | Rule |
|---|---|
| "landing page chỉ là giới thiệu mà thôi, ko có button Sign In hay Set up server gì cả. Nên chỉ có nút contact thôi là đc" | Introduction only. The one action is Contact; no sign-in button, no install commands |
| "đừng nói rõ Ten tools for the agent … sau này update thêm tools thì sửa landing page à ??" | Nothing a release makes stale: no number of tools, no limits, no version of the product |
| On C: "version matching với VIBE của dự án nhất"; and "Enhance luôn cả phần background" | Dark ground, teal and orange; Chivo in the mockup, the app's IBM Plex on the page (§9.3) |
| "animation chỉ nên chiếm 30-40% còn lại nên focus vào bố cục và nội dung" | An effect stays in its own frame, plays, and rests |
| Effects "khi hover chuột, làm quá nhiều thứ thay đổi làm mất tập trung" (D, E) | The mouse changes nothing but Contact |
| "background nó hơi gây mất tập trung, animation cũng ko ấn tượng, nội dung & text hơi ít" (F) | Plain ground behind text; do not shorten the copy |
| "Tôi muốn có thêm 1 vài hiệu ứng nhẹ khi text xuất hiện … nhẹ nhàng, tinh tế" | Text arrives softly, in about a second |
| Effects must play again (round 4) | A scene that left the window starts again when the reader comes back |
| Mockups that showed nothing in Brave when opened (round 1) | Look at it in the owner's browser (Brave, 1522x698) too, not only in the test browser |
| The large mark in the opening of G-1 did not fit | No large logo in the opening |
| "hiện tại animate đang theo chiều ngang, tôi thấy ko ổn lắm" | Text and panels do not slide in from the side |
| "Button contact ko ổn, ko phù hợp" (the pixel button) | Contact is the plain capsule of G-8 |
| "nhìn nó ko có ý nghĩa hay value gì cả" (G-3); "quá basic, đơn giản, ko có gì ấn tượng" (G-4 to G-6) | The opening must impress and tell the story at once: do not simplify the night scene while porting it |
| "Quá đẹp mắt, cả 3 version ko có gì để chê" (G-7 to G-9) | G-8 is right as it is: port it, do not redesign it |

## 8. Acceptance criteria

| # | Check | How |
|---|---|---|
| AC-1 | FR-2, FR-3 and FR-4 hold on the real proxy image | e2e S25 |
| AC-2 | The page passes the sizes, contrast, console and no-motion checks of §5 and FR-6 | `web/e2e/ui/landing.spec.ts` |
| AC-3 | Beside the mockup the page has the same layout, structure and motion (typeface and sizes may differ, §9.3) | The agent compares pictures at 1522x698 and 390x844, then the owner looks |
| AC-4 | On production: signed out → the page; signed in → the project; Contact shows the thank-you | Owner |
| AC-5 | `claude mcp` and the `devhub` CLI still work on production after the release | `scripts/smoke_prod.py`, one push by the owner |

## 9. Decisions of the owner (2026-12-23, after the second reading of the plan)

| # | Question | Answer |
|---|---|---|
| 1 | Which address does Contact open? | None: "Contact tôi ko muốn linked đến đâu cả, show 1 pop up thanks you for reaching us" |
| 2 | A sign-in link for users who are signed out? | "ko cần thêm sign in vào đâu". They open `/login` by hand |
| 3 | What do the app and the page share? | "dùng chung của app & landing pages đi cho mọi thứ đồng bộ. layout, structure, animation,.. giống như mockup là đc. đừng so sánh quá tiểu tiết đến từng font size, font chữ" |
| 4 | Order of work | "sau khi dev xong rồi test sau" |
| 5 | Everything else (off by default, English only) | "cứ theo best practice, những gì theo bạn là tốt nhất, mà triển khai": the recommendations stand |
| 6 | The address `dev-hub.cloud/login` in the thank-you (2026-12-24; replaces row 2 there) | "đừng để enpoint rõ ràng như vậy. để một chữ Login thôi, khi click vào rồi nhảy qua page login" |
| 7 | Where a reload lands (2026-12-24) | "expect phải quay lại từ đầu": the opening, not the place the reader had scrolled to |
