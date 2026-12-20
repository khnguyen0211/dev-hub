**Status:** Waiting for approval — 2026-12-20 — mockup round 1 approved by the owner; plan written, agent decisions in tech-design D10, owner items in §9

# Plan 008: Invitations sent by e-mail through Resend — Requirements

Phase 2 item "e-mail delivery of invitations" (`docs/vision.md`, `docs/roadmap.md`), pulled forward by the owner's
request; Phase 1 plans 004–007 only wait for the owner's checks. Password reset stays in Phase 2 as plan 009.

## 1. Request
Owner, 2026-12-20: "next step, tôi muốn tích hợp feature send email. tôi định sử dụng resend service."

Settled with the owner the same day:
- Scope: "1. đúng chính xác" → this plan is the e-mail foundation plus the invitation e-mail only; password reset is
  plan 009.
- Risk: "2. chấp nhận" → the invitation link travels in an e-mail that the e-mail service stores (up to 30 days on its
  Free plan, inferred from its pricing page); the link works once, for one e-mail address, for 7 days.
- Plan: "tôi thấy bản free tương đối phù hợp rồi" (Resend Free: 3,000 e-mails a month, 100 a day, 3 domains).
- Mockup: "mockup hoàn toàn ổn, ko có gì để chê" (round 1).

## 2. Goals
- A project owner who invites an e-mail address makes dev-hub send that address the invitation, with no copy and paste.
- The invitation never depends on the e-mail: when the e-mail cannot be sent, the invitation exists, the link can be
  copied as today, and the owner is told the cause and the fix.
- A server without e-mail settings behaves exactly as today.
- Nothing secret reaches a log, an answer or the repository: not the Resend key, not a link.
- The same parts (port, adapter, guard, outcome) carry plan 009 (password reset) without a redesign.

## 3. Users and scenarios
Users: a project **owner** (web session) who invites; the **invited** person, who has no user yet (or has one); the
server **admin**, who sets the e-mail up with `.env` and the `email check` command.
- S1. An owner invites `chi@example.com` as member with "Send the invitation by e-mail" ticked: the invitation is
  created, the e-mail is sent, the answer shows "e-mail sent" and the link once; the pending list shows "sent".
- S2. The e-mail service refuses or does not answer: the invitation is created, the answer shows "not sent" with cause
  and fix and the link; the pending list shows "not sent".
- S3. The project already sent 20 invitation e-mails today: the invitation is created, no e-mail is sent, the answer
  and the list show "not sent · limit" with cause and fix.
- S4. The server has no e-mail settings: the form shows a note instead of the option, the invitation works as today,
  the list shows "link only".
- S5. The owner unticks the option: the invitation is created without an e-mail ("link only"); no cause or fix is shown
  because nothing went wrong.
- S6. The owner presses "New link" on a pending invitation: a new link is made (the old one stops), the e-mail is sent
  again with the new link, and the dialog shows the outcome like S1 or S2.
- S7. Chi opens the e-mail and presses the button: the existing join page opens with the new link (plan 003, unchanged).
- S8. The admin runs `python -m app.cli email check --to <address>` after setting `.env`: a test e-mail is sent and the
  command prints PASS or FAIL with the reason.
- S9. A project owner who is not signed in on the web (a device token) tries to invite: refused as today (plan 003 FR-10).

## 4. Functional requirements
- FR-1 (S1, S2, S3, S5). `POST /api/v1/projects/{project}/invitations` takes an optional `send_email` (default true).
  After the invitation is committed, if e-mail is enabled and `send_email` is true, the server sends the invitation
  e-mail, and the answer carries `email`: the outcome (`sent`, `failed`, `limited`, `skipped`, `off`) with `code`,
  `cause` and `fix` when it is not `sent`, `skipped` or `off`.
- FR-2 (S6). `POST …/invitations/{id}/link` takes an optional body `{"send_email": bool}` (default true) and does the
  same with the new link.
- FR-3 (S1–S6). `GET …/invitations` shows, for each pending invitation, the outcome of the e-mail of its current link
  (`email`: state, time, cause and fix; null = "link only").
- FR-4 (S1). The e-mail is one fixed template (docs: tech-design D5.3): English then Vietnamese, HTML and plain text, a
  button and the link as text, the project name, the inviter's display name, the role, the expiry; sent from one fixed
  address, Reply-To the inviter; no tracking, no image, no attachment, no text written by the inviter.
- FR-5 (S3). At most 20 invitation e-mails per project per UTC day (`DEVHUB_EMAIL_DAILY_LIMIT`); attempts that
  reached the e-mail service count, held-back ones do not.
- FR-6 (S4). `GET /api/v1/meta` answers `email_enabled`; the web shows the option or the note by it.
- FR-7 (S8). `python -m app.cli email check --to <address>` reads the settings, sends one test e-mail, prints PASS or FAIL
  per step and exits 1 on a failure. It never prints the key.
- FR-8. Every attempt (`sent`, `failed`, `limited`) is recorded without the e-mail body or link (table
  `email_messages`), and the invitation's activity entry says what happened.
- FR-9 (S2). A wrong or incomplete e-mail setting turns the feature off, logs which setting, and never stops the
  server (architecture principle 10); `email_enabled` is then false.

## 5. Non-functional requirements
- Security: the Resend key only in the environment (`SecretStr`), never in an answer or a log; a link only in the
  e-mail and the one answer that shows it; tracking off at the e-mail service (checked at setup, runbook);
  fixed template with escaped, length-limited inserted values; a daily limit per project (docs/security.md, new row).
- Reliability: the send waits at most 8 seconds; a failure of the e-mail service, the network or the database while
  recording never turns the invitation into an error.
- Compatibility: additive only (new optional input and new response fields); no MCP tool changes; the plugin and
  `MIN_PLUGIN_VERSION` stay; the server version stays 0.3.0 (D10.8).
- No new runtime dependency (D10.2). No file over 300 lines.
- Observability: one log line per attempt with kind, outcome, reason and the provider's message id; no address, no
  link, no key.
- Cost: Resend Free is enough (the project limit of 20 a day sits below the plan's 100 a day).

## 6. Out of scope
- Password reset, a "forgot password" page, any other e-mail (plan 009 and later).
- Delivered, bounced and spam-complaint tracking (Resend webhooks or polling `GET /emails/{id}`): a later plan; the web
  says "sent" for "handed to the e-mail service" and its tooltip says arrival is not tracked.
- A user's e-mail preferences, unsubscribe links, bulk or marketing e-mail.
- An outbox with retries for e-mail with nobody waiting (needed by notifications, not by an invitation: D10.1).
- Sending from several domains or providers (the port allows it later).

## 7. Mockup
Approved round 1: `mockups/008-invitation-email/round-1/` (`project-users.html` seven states, `invitation-email.html`
light, dark, plain text). Differences made by this plan are listed in tech-design D1 ("Changed vs the mockup").

## 8. Acceptance criteria
- AC-1 (S1, S6). With the in-process stub of the e-mail service, an invitation and a new link each send exactly one
  e-mail whose link is the link in the answer — integration test and e2e S19.
- AC-2 (S2, S3, S4, S5). Failed, limited, off and skipped each leave the invitation and the link, with the right
  outcome, cause and fix — integration tests per state and e2e S19 (failed, limited).
- AC-3 (S7). The link from the captured e-mail opens the join page and a user joins with it — e2e S19.
- AC-4. No log line and no answer holds the key or a link other than the one shown once — integration test that scans
  captured logs; unit test of the redaction pattern.
- AC-5. The web screens match the approved mockup in the seven states, light and dark, EN and VI, console clean —
  Playwright walk (S13 extended) and screenshots looked at.
- AC-6 (S8). `email check` against the stub prints PASS and exits 0; with a wrong key prints FAIL and exits 1 — test.
- AC-7. Contract snapshots match the code; `mcp-tools.json` is unchanged — `python scripts/check.py`.
- AC-8. `python scripts/check.py --full` and `python scripts/e2e.py` are green; the `reviewer` subagent reviewed the
  migration, contract and security parts.
- AC-9 (owner, production). After the owner's setup (runbook "E-mail"), `email check --to delivered@resend.dev` passes
  on the VPS, an invitation to the owner's own mailbox arrives with SPF, DKIM and DMARC passing, and it is not in
  spam — manual.

## 9. Decisions waiting for the owner
Nothing blocks the code: everything is built and tested against a stub. These two are needed before production is
switched on (AC-9); the recommendations apply if the owner says nothing.
1. **Sender identity.** Options: (a) verify the domain `dev-hub.cloud` in Resend and send as
   `dev-hub <invite@dev-hub.cloud>`; (b) verify a sub-domain such as `mail.dev-hub.cloud`. Resend puts its SPF/MX
   records on a `send.` sub-domain either way, and the DKIM and DMARC records are on the verified name. Recommendation:
   (a), because nothing else sends mail from this domain today and the address looks like the product; choose (b)
   if you later want a normal mailbox on `dev-hub.cloud`.
2. **Retention of `email_messages`** (recipient address, outcome, no body, no link). Recommendation: keep each row until
   its project is deleted (rows cascade), with no purge job; it holds an address already kept in `invitations` and
   `activity`. Alternative: purge rows older than 90 days (a new job, a new rule).
