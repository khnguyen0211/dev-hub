# Mockups for plan 008: the mail service and the invitation e-mail (Resend)

Status: **Round 2 Approved** (owner, 2026-12-20: "mockup khá ok rồi"); was Waiting for review (it replaces round 1, which the owner approved on 2026-12-20: "mockup hoàn toàn ổn, ko có gì để chê").
Plan: `plans/008-invitation-email/`.

## Round 2 (2026-12-20): one toast, nothing else

Owner, after reading the plan built on round 1: "mail service là external, tuyệt đối ko làm ảnh hưởng đến workflows chính.
Trường hợp có issues gì đó, mail services down … thì expect của tôi là thấy 1 toast send mail failed … đó là tối đa";
"tôi ko đặt quá nặng vai trò của mail service này. nó đơn thuần để gửi mail. chấm hết … đừng quá đi quá sâu, handle quá nhiều
edgecase không cần thiết".

Round 1 had an option to send, an "E-mail sent" column, a "limit" state, and blocks with cause and fix. All of that is
removed. The Users panel and the pending invitations are **exactly the shipped screens** (plan 003); the only addition is
one toast after Invite or New link.

| Screen | Shows | States (bar at the bottom) |
|---|---|---|
| `round-2/project-users.html` | The shipped Users panel, invite form, result block and pending table, plus the toast | `sent` (green toast "Invitation e-mailed to chi@example.com.") · `sending` (button "Inviting…" disabled) · `failed` (red toast "Could not send the e-mail. Send the link yourself.", closable; the invitation and its link are there as always) · `off` (no mail service on this server: nothing added) · `new link` (the shipped dialog + green toast) · `new link failed` (the dialog + red toast) |
| `round-2/invitation-email.html` | The e-mail itself, unchanged from round 1 | HTML light · HTML dark · plain text |

Decisions this round makes (agent, from the owner's direction): no option to untick (a mail goes whenever the server has a
mail service); "New link" e-mails the new link too (the old link in the invitee's inbox is dead, so the new one must reach
them); the failure message has no cause (the cause is in the server log for the admin) and says the next step in one sentence;
`off` shows no toast because nothing failed. Open for the owner: none.

Checked in a real browser at 1280, 1440 and 1920 px (key states), light and dark; console clean (`round-2/screenshots/`).

# Round 1 (kept as it was approved)

## Request

Owner, 2026-12-20: "next step, tôi muốn tích hợp feature send email. tôi định sử dụng resend service."

Settled with the owner the same day (agent's proposal, owner's answers):
- Scope: plan 008 = the e-mail foundation + **only the invitation e-mail**; password reset is a later plan 009 ("1. đúng chính xác").
- Risk accepted: the invitation link travels in an e-mail that the e-mail service stores (up to 30 days on its Free plan);
  the link works once, for one e-mail, 7 days ("2. chấp nhận"). Tracking off, fixed template, rate limit, a key that can
  only send from one domain.
- Resend Free plan is enough ("tôi thấy bản free tương đối phù hợp rồi").

### Round 1 (2026-12-20)

Entry: `round-1/index.html` (open over http: `python -m http.server` in `mockups/`, then
`/008-invitation-email/round-1/index.html`).

### Design direction

This round **adds to a design the owner accepted** (plan 001 rounds 4 and 5, plan 003 round 1): the Users panel and
the pending invitations table of the shipped web. It does not restyle anything, so the concept is inherited and
`ui-ux-pro-max` / `design-taste-frontend` were not run again (no new look to find). What is new is small:

- **Metaphor:** the invitation travels from one user to another; the e-mail is the envelope, the web shows only whether
  the envelope left.
- **Signature element (inherited, extended to the e-mail):** the three-block mark of dev-hub (teal dev, ink hub, orange
  test), rebuilt in the e-mail from three coloured blocks (no image, no external font), so the e-mail carries the same
  signature as the product. In the web the signature stays `who @ where` (the inviter's tag in the table).
- **Palette and meaning:** unchanged. Green = the e-mail was handed over, red = it was refused, amber = held back by a limit,
  grey outline = no e-mail on this server. Nothing else is coloured.
- **Type, density, radius:** IBM Plex Sans / Mono, 2 px radius, hairlines. The e-mail itself uses Arial and Consolas
  with literal colours, as a real e-mail must.
- **Avoided:** open or click tracking, images, a "delivered" claim we cannot back (the chip says "sent" and its
  tooltip says arrival is not tracked), free text from the inviter, marketing styling.

### Screens and states

| Screen | Purpose, scenario | States |
|---|---|---|
| `project-users.html` | An (project owner) invites `chi@example.com`; the form has a "Send the invitation by e-mail" option; the result says what happened to the e-mail; the pending table has an "E-mail sent" column; "New link" makes a new link and e-mails it again | `sent` · `sending` (form locked, hairline bar, at most 8 s) · `failed` (cause and fix, link to copy) · `limit` (cause and fix, link to copy) · `off` (no e-mail on this server: today's flow, said plainly) · `new link` (dialog) · `new link failed` (dialog) |
| `invitation-email.html` | Chi receives the e-mail | HTML light · HTML dark · plain text; English then Vietnamese in one e-mail; the template rules; the values filled in |
| join page | The button in the e-mail opens it | **Unchanged**: plan 003 `round-1/join.html` (linked from the index) |

Every state is checked at 1280, 1440 and 1920 px in light and dark (`round-1/screenshots/`, 38 images); the console is
clean. EN and VI both exist for every visible string of the web screens.

### Decisions this round makes

Decided by the agent (CLAUDE.md rule 4), to be recorded in plan 008 and ADR 0022 unless the owner objects:

1. **The invitation always exists first.** The e-mail is a side effect after the commit; if it fails or is held back, the
   invitation stays and the link is still shown once to copy. The result and its cause and fix are shown (ADR 0014).
2. **"New link" doubles as "send again".** A link is kept only as a hash, so a second e-mail needs a new link; no extra
   button or endpoint.
3. **Honest status.** "sent" = handed to the e-mail service. Bounce and delivery tracking (webhooks) is out of v1.
4. **Option "Send the invitation by e-mail"**, on by default when the server has e-mail; with no e-mail on the server
   the option is replaced by a plain note. The web knows through one additive field (`email_enabled`) on `GET /api/v1/meta`.
5. **Limit:** 20 invitation e-mails per project per day (a proposed number; the Free plan itself stops at 100 a day).
6. **One e-mail, two languages** (English first), because the recipient has no user and so no preferred language.
7. **Reply-To is the inviter**; From is one fixed address of the verified domain.
8. **Timeout:** the server waits at most 8 seconds for the e-mail service, then reports `email_not_sent`.

Open for the owner: none blocking. Say if the limit of 20, the two-language e-mail or Reply-To = inviter should change.

### Not shown on purpose

- The admin's `python -m app.cli email check` (a command, no screen).
- Password reset (plan 009).
- Delivered or bounced states (a later round, with webhooks or polling).
