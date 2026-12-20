# 0023. Send mail through one small, stateless mail service behind a provider port

- Status: Accepted (built by plan 008)
- Date: 2026-12-20
- Decided by: owner for the direction ("mail service là external, tuyệt đối ko làm ảnh hưởng đến workflows chính … thấy 1 toast
  send mail failed … đó là tối đa"; "nó đơn thuần để gửi mail. chấm hết … đừng … handle quá nhiều edgecase không cần thiết"; "service
  này phải được thiết kế để các module khác có thể dễ dàng gọi"; "sau này … đổi sang service khác, ví dụ gmail … cơ chế fallback");
  agent for the design (rule 4 of CLAUDE.md)
- Supersedes: 0022 (the same day, before any code: it added a log table, a daily limit, reason texts and an admin command)

## Context
The owner decided on Resend (Free plan) for the invitation e-mail, accepted that the provider stores the message with its link, and
limited the scope to the mail foundation and the invitation e-mail. Reviewing the first plan, the owner asked for much less: mail is an
external side effect that must never disturb the main workflow, a failure is one toast, the service only sends, and the design must let
other modules (verify account, reset password, notifications) call it easily and let the provider change later, with a fallback chain
possible, without a rewrite. Facts (2026-12-20): Resend `POST /emails`, Free plan 100 a day and 3,000 a month, tracking off by default,
a direct call needs a `User-Agent`; dev-hub keeps an invitation link only as a hash.

## Decision
- **`ctx.mail`, a `MailService`** (`modules/mail`): `await ctx.mail.send(MailMessage) -> "sent" | "failed" | "off"`. It never raises, waits
  at most 5 seconds, logs one line (provider, status, error name, provider id) and keeps **no state**: no table, no limit, no retry.
- **A port with one method**, `MailSender.send_message(message, timeout) -> provider id` (raises `MailSendError`), in `shared/ports.py`
  with a neutral `MailMessage` (to, subject, text, html, reply-to). A caller imports only `shared.ports` and builds its message in its
  own module; it never imports `modules/mail` or an adapter (checked).
- **The provider is one setting** (`DEVHUB_MAIL_PROVIDER`) read by a factory table in `infra/mail_senders.py`. Today `resend`
  (`infra/mail_resend.py`, `urllib` in a thread, no dependency). A new provider is a file and a line; a fallback chain is a
  `FallbackMailSender` adapter that implements the same port, built when the setting is a list; neither touches a caller or `MailService`.
- **The invitation flow** commits, then sends, and answers `mail_status`; the web shows one toast (success or "Could not send the e-mail.
  Send the link yourself."); nothing else on screen changes. No mail setting means `off` and today's behaviour.
- Contracts: one additive response field; no MCP change; no version bump.

## Consequences
- Adding a use case is a pure message builder and one call. Adding Gmail (SMTP) or a fallback adds files only.
- Nothing records what was sent: no history in the UI, no limit against a loop of "New link" (bounded by the provider's daily cap and the
  trust in project owners), no delivery tracking. A later plan can wrap `MailService` or add a table without changing `send`.
- The request can wait up to 5 s for a dead provider; the invitation is already saved. A timeout can hide a success (a rare, harmless
  duplicate-looking toast).
- The link is stored by the provider (accepted by the owner).
- Undo: leave `DEVHUB_MAIL_PROVIDER` empty (off at once). No data to remove.

## Alternatives considered
- **ADR 0022's design** (a log table, a daily limit, reason keys with cause and fix texts, a status column, an admin test command):
  more than the owner wants from a sender and more edge cases than the value justifies. Lost.
- **Send in the background after the answer:** an instant screen, but the web can never learn a failure, so no toast. Lost; the 5 s wait
  stays a decision for the owner (plan 008 requirements §9.2).
- **An outbox with a worker:** it must store the body, and so the link, which is kept only as a hash today, and an invitation has a person
  waiting. Right for notifications nobody waits for; a later plan.
- **The `resend` SDK or `httpx` in the image; `@radix-ui/react-toast` on the web:** new dependencies (the owner's decision) for a POST and a box
  of text. Lost.
- **A provider-specific `MailMessage` (tags, idempotency key):** leaks one provider into every caller. Lost; an optional field is added only
  when a second case needs it.
