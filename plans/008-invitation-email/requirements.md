**Status:** Waiting for owner check — 2026-12-21 — T1–T11 done and verified (check --full, e2e, reviewer); T12 is the owner's: production setup (runbook "E-mail (Resend)") and AC-9

# Plan 008: The mail service and the invitation e-mail — Requirements

Phase 2 item "e-mail delivery of invitations" (`docs/vision.md`, `docs/roadmap.md`), pulled forward by the owner. Phase 1
plans 004–007 only wait for the owner's checks. Password reset, account verification and notifications come later and
reuse this service (§6).

## 1. Request
Owner, 2026-12-20: "next step, tôi muốn tích hợp feature send email. tôi định sử dụng resend service."

Scope settled with the owner: "1. đúng chính xác" (the mail foundation and the invitation e-mail only); "2. chấp nhận"
(the invitation link travels in an e-mail that the mail provider stores; the link works once, for one address, 7 days);
"tôi thấy bản free tương đối phù hợp rồi" (Resend Free).

Direction from the owner's review of the first plan, the same day (quoted because it decides this plan):
- "mail service là external, tuyệt đối ko làm ảnh hưởng đến workflows chính … nếu có issues … expect của tôi là thấy 1 toast
  send mail failed … đó là tối đa. Tuyệt đối ko để 1 external bên ngoài failed, làm blocking workflows chính."
- "tôi ko đặt quá nặng vai trò của mail service này. nó đơn thuần để gửi mail. chấm hết … đừng quá đi quá sâu, handle quá
  nhiều edgecase không cần thiết."
- "hiện tại chỉ có 1 usecase, invite người dùng khác. sau này … verify account, forgot, reset password, notification … phần
  service này phải được thiết kế để các module khác có thể dễ dàng gọi và sử dụng."
- "hiện tại dùng resend, sau này tôi muốn đổi sang service khác, ví dụ gmail … đồng thời sau này có thể làm cơ chế fallback …
  ko implement ngay … cái mà giai đoạn này cần là một kiến trúc đủ tốt, đủ linh hoạt. chứ không phải sau này muốn thêm gì,
  thì phải sửa break cả code."

## 2. Goals
- dev-hub has **one small mail service** that any module calls with one line to send a message. It only sends. It never
  raises, never blocks the caller for long, and keeps no state.
- The provider (Resend today) sits behind a one-method port: changing the provider, or adding a fallback chain later,
  adds files and touches no caller and no `MailService`.
- Use case 1: an owner invites an address and the invitee gets the invitation by e-mail. If the mail fails, the owner sees
  one toast and everything else works as today.
- A server without mail settings behaves exactly as today.

## 3. Users and scenarios
- S1. An owner invites `chi@example.com`; the server has a mail service: the invitation is saved, the result block and the
  link show as today, the mail is sent, a toast says "Invitation e-mailed to chi@example.com."
- S2. The same, but the mail cannot be sent (service down, wrong key, no answer in 5 s): the invitation is saved, the result
  block and link show as today, one toast says "Could not send the e-mail. Send the link yourself."
- S3. The server has no mail settings: as today, no toast.
- S4. The owner presses "New link": the new link is made as today and e-mailed; the toast is as S1 or S2.
- S5. Chi presses the button in the e-mail: the join page opens (plan 003, unchanged).

## 4. Functional requirements
- FR-1 (S1–S4). The only thing the invitation flow does with the mail service is `status = await ctx.mail.send(message)`
  after the invitation is committed. `status` is `sent`, `failed` or `off`; `send` never raises.
- FR-2. `ctx.mail` is available to every module and to the CLI; a caller builds a provider-neutral `MailMessage` (to, subject,
  text, html, reply-to) in its own module and imports nothing about a provider.
- FR-3. The provider is chosen by one setting (`DEVHUB_MAIL_PROVIDER`); `resend` is the only value now. Adding a provider is
  a new adapter file and one line in the factory (D10.2); a fallback chain is a later composite adapter (D1).
- FR-4 (S1, S2, S4). `POST …/invitations` and `POST …/invitations/{id}/link` answer with `mail_status` (`sent`, `failed`,
  `off`); the web shows a toast for `sent` and `failed`, nothing for `off`.
- FR-5. The send waits at most 5 seconds. A failure of any kind is `failed`; its reason (HTTP status and the provider's error
  name) goes to the server log, never to the user.
- FR-6 (S1). The invitation e-mail is the template of the approved mockup: English then Vietnamese, HTML and plain text, a
  button and the link as text, the project name, the inviter's display name, the role, the expiry; Reply-To is the inviter;
  no tracking, no image, no text written by the inviter.
- FR-7. A wrong or incomplete mail setting turns the feature off, logs which setting, and never stops the server
  (architecture principle 10).

## 5. Non-functional requirements
- The main action is committed before the mail is attempted; nothing about the mail can roll it back or fail it.
- No database change, no new runtime dependency (server or web), no file over 300 lines.
- Contracts: one new response field, additive; no MCP change; the plugin and the server version stay.
- Secrets: the provider key only in the environment; no key, address or link in a log line.

## 6. Out of scope
- Other mails (account verification, forgot and reset password, notifications): later plans, each a message builder and one call.
- Another provider (Gmail through SMTP, SES…) and the fallback chain: later, by the extension points of tech-design D1.
- Anything beyond sending: no log table, no daily limit, no retry or outbox, no delivery or bounce tracking, no preferences,
  no admin test command. (A project owner is a trusted user and Resend Free stops at 100 a day; see D11.)

## 7. Mockup
Round 2: `mockups/008-invitation-email/round-2/` (the shipped Users screen plus one toast; the e-mail). Round 1 (approved the
same day) is superseded: its option, column, limit state and cause blocks are removed.

## 8. Acceptance criteria
- AC-1 (S1, S4). With the in-process stub of Resend, create and new link each send one mail whose link equals the link in the
  answer — integration test and e2e S19.
- AC-2 (S2). With the stub answering 401, 500, a closed port, a malformed answer and a slow answer, the invitation exists, the
  answer says `failed`, and the request returns within about 6 seconds — integration tests and e2e S19.
- AC-3 (S3). Without settings the answer says `off` — test.
- AC-4. No log line holds the key, an address or a link — test scanning captured logs; redaction unit test.
- AC-5. A second, fake provider runs through `MailService` and the invitation flow with no change outside its own file and
  the factory — unit test (`FakeSender`), which is the proof of the swap.
- AC-6. The web matches mockup round 2 in its six states, light and dark, EN and VI, console clean — Playwright walk and
  screenshots looked at.
- AC-7. Contract snapshots match the code; `mcp-tools.json` unchanged — `python scripts/check.py`.
- AC-8. `python scripts/check.py --full` and `python scripts/e2e.py` green; the `reviewer` subagent saw the diff.
- AC-9 (owner, production). After setup (runbook "E-mail"), an invitation to the owner's own mailbox arrives with SPF, DKIM and
  DMARC passing and is not in spam; one to `delivered@resend.dev` works — manual.

## 9. Decisions waiting for the owner
Nothing blocks the code. Two things before production is switched on (AC-9); the recommendation applies if the owner says nothing.
1. **Sender identity.** (a) verify `dev-hub.cloud` in Resend and send as `dev-hub <invite@dev-hub.cloud>`; (b) verify a
   sub-domain such as `mail.dev-hub.cloud`. Recommendation: (a) (nothing else sends mail from this domain today); choose (b)
   if you later want a normal mailbox on `dev-hub.cloud`.
2. **How long the request may wait for the provider: 5 seconds** (D10.4). The invitation is saved before the mail, so a slow or
   dead provider never loses it, but the screen waits up to 5 s for the toast. The alternative, sending after the answer in
   the background, makes the screen instant but then no toast is possible (the web cannot learn the result). Recommendation: 5 s.
