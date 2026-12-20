# 0022. Send invitation e-mails through Resend after the commit, with a visible result and no new dependency

- Status: Accepted (built by plan 008); the retention of `email_messages` (plan 008 requirements §9.2) waits for the owner
- Date: 2026-12-20
- Decided by: owner for the provider, the scope and the risk ("tôi định sử dụng resend service"; "1. đúng chính xác"; "2. chấp
  nhận"; "tôi thấy bản free tương đối phù hợp rồi"); agent for the design (rule 4 of CLAUDE.md)

## Context
An invitation is a link that an owner copies and sends by hand (ADR 0011, plan 003). The owner wants dev-hub to send it.
Facts (looked up 2026-12-20): Resend takes `POST https://api.resend.com/emails` with `Idempotency-Key`; Free plan is 3,000
e-mails a month and 100 a day with 3 domains; tracking is off by default; a direct HTTP call needs a `User-Agent`. dev-hub
keeps a link only as a hash, so a stored message body would be the first place a link rests in the database. The vision
says nothing goes to a third party without the owner's decision; the owner decided, and accepted that the e-mail service
stores the message.

## Decision
- The server sends the invitation e-mail **after the invitation is committed**, in the request, waiting at most 8 s, and
  answers with the outcome (`sent`, `failed`, `limited`, `skipped`, `off`) with cause and fix (ADR 0014). The invitation and its
  link exist in every case.
- A **port** `EmailSender` with one method, an **adapter** `infra/email_resend.py` on `urllib.request` in a thread (no new
  dependency), a **guard** `EmailService` that never raises, and a **log table** `email_messages` (recipient, kind, state,
  reason, provider id; never a body or link) that carries the daily limit (20 per project per UTC day) and the latest outcome.
- A fixed bilingual template; no text from the inviter; tracking stays off at the e-mail service.
- Settings are `DEVHUB_EMAIL_PROVIDER`, `DEVHUB_EMAIL_FROM`, `DEVHUB_RESEND_API_KEY`, `DEVHUB_RESEND_API_URL`,
  `DEVHUB_EMAIL_DAILY_LIMIT`; a wrong value turns the feature off with a log line and never stops the server.
- All contract changes are additive; no MCP tool changes; no version bump.

## Consequences
- Owners no longer copy a link; a server without settings behaves as before.
- A message may arrive although the answer says `timeout`; delivery and bounces are not tracked yet.
- The link is stored by the e-mail service (up to 30 days on Free). Accepted by the owner; single use, one address, 7 days.
- Mail with nobody waiting (notifications) needs an outbox and a worker later; the port, guard and log table stay.
- Undo: leave `DEVHUB_EMAIL_PROVIDER` empty (feature off at once); drop `email_messages` with the migration's downgrade.

## Alternatives considered
- **Outbox table plus a worker with retries:** right for mail nobody waits for, but it must store the body (the link) or
  rebuild it, and an invitation already has a person waiting. Lost for this plan.
- **The `resend` SDK or `httpx` in the image:** a new runtime dependency (the owner's decision) for one JSON POST. Lost.
- **A link-free e-mail ("you have an invitation, sign in"):** safer, but an invited person without a user cannot sign in.
  Rejected by the owner's choice 2.
- **Columns on `invitations` instead of a log table:** cannot count attempts, so "New link" in a loop would send without
  limit. Lost.
- **SMTP:** needs a server or a relay account and its own credentials; Resend's API is simpler and the port keeps SMTP possible.
