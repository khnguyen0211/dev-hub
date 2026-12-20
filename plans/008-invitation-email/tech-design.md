# Plan 008: Invitations sent by e-mail through Resend — Tech design

Read with requirements.md and ADR 0022. Every D-section is covered by tasks in tasks.md.
Sources looked up on 2026-12-20: Resend docs through Context7 (`/websites/resend`), `resend.com/pricing.md`,
`resend.com/docs/api-reference/errors.md`.

## D1. Overview
```
 web (owner)            server                                              e-mail service
 ───────────            ──────                                              ──────────────
 POST /invitations ───► InvitationsService.create ── commit invitation ─┐
  {email, role,                                                        │ (the main action is done)
   send_email}          ├─ EmailService.send ◄────────────────────────┘
                        │    off?  limit?  ──► record "limited", answer
                        │    to_thread(ResendSender.send_message) ──────► POST https://api.resend.com/emails
                        │    ≤ 8 s  ◄───────────────────────────────────  {id}  or  an error status
                        │    record "sent" | "failed(reason)" (no body, no link), commit
                        └─ activity entry, commit
 ◄── 201 {invitation, link, email: {state, code, cause, fix}}
```
Reused: the `ObjectStore`/`RemoteGuard` pattern (a port, one adapter, a guard that never raises), `ProblemSpec`
catalogs (ADR 0014), `secret_tokens`, `activity`, `write` helpers of `infra/db.py`, the e2e World.

New: module `email` (log of attempts, guard, limit), port `EmailSender`, adapter `infra/email_resend.py`,
`invitations/email_content.py` (the message), settings, migration 0006, `email check`, web option and status.

**Changed vs the mockup** (round 1, approved): (1) the cause of a refusal names the two possible reasons ("the
sending domain may not be verified, or the account may only send test mail") because the e-mail service uses one answer
for both; (2) the note shown when the server has no e-mail says "the server admin sets it up" instead of naming one
variable, since a wrong setting also turns e-mail off; (3) the chip of a pending invitation shows the outcome of the
e-mail of its **current** link only, so "New link" without an e-mail reads "link only" (not a stale "sent");
(4) `skipped` (option unticked) shows no cause or fix. Everything else follows the mockup.

## D2. Architecture and modules
| Part | Path | Owns |
|---|---|---|
| Port | `server/app/shared/ports.py` (+`OutgoingEmail`, `SentEmail`, `EmailSendError`, `EmailSender`) | The only shape of an e-mail and of a send failure |
| Adapter | `server/app/infra/email_resend.py` (`ResendSender`) | The HTTP call to the e-mail service (`urllib.request`, blocking, run in a thread); the only file that knows its URL, headers and error answers |
| Module | `server/app/modules/email/` | `models.py` (`EmailMessage`), `repository.py`, `domain.py` (reasons, limit and day rules, pure), `problems.py` (catalog), `schemas.py`, `email_config.py` (settings → `EmailConfig` / `ConfigProblem` / None), `service.py` (`EmailService`: enabled, send, latest, check) |
| Message | `server/app/modules/invitations/email_content.py` | The invitation message: text, HTML, subject (pure) |
| Wiring | `server/app/main.py` (`build_context` reads the config, builds the sender), `server/app/services.py` (`Services.email`; `AppContext.email_config`, `AppContext.email_sender`) | |
| CLI | `server/app/cli.py` (`email check`) | |
| Web | `web/src/features/projects/{invite-form,pending-invitations,email-outcome,email-status-chip}.tsx`, `web/src/styles/invite-email.css`, `web/src/api/use-invitations.ts`, `types.ts` | |

Layers: the route calls `InvitationsService`; it calls `EmailService` (module edge `invitations → email`); `EmailService`
alone calls the port. `email` imports no other module (`ALLOWED_EDGES["email"] = set()`): it receives `workspace_id`,
`project_id`, `subject_id` as values.

Enforced by (each is a task that adds its check **before** the code it governs, T1):
- R1 only `server/app/infra/email_resend.py` imports `urllib.request` or contains the e-mail service's host: `scripts/checks/email_checks.py`.
- R2 only `server/app/modules/email/service.py` calls `send_message`: same file.
- R3 `modules/email/domain.py` and `modules/invitations/email_content.py` are pure (no infra, service, repository, SQLAlchemy): added to `PURE_FILES` of `scripts/checks/single_place_checks.py`.
- R4 the module edge `invitations → email` and `email → ∅`: `ALLOWED_EDGES` in `scripts/checks/dependency_checks.py`, tested by `scripts/checks/tests/`.
- R5 no key and no link in a log line: the `re_` pattern in `app/infra/logging.py` (unit test) and the log-scan test of `test_invitation_email.py`.
- R6 the message body is never stored: `test_email_messages_has_no_body_column` compares the table's columns to the list in D3.

## D3. Data model
Migration `server/migrations/versions/0006_email_messages.py` (revision `0006`, down `0005`), additive:

`email_messages` (module `email`)
| Column | Type | Notes |
|---|---|---|
| `id` | uuid pk | `uuid_pk()` |
| `workspace_id` | uuid not null | FK `workspaces.id` on delete cascade; every query filters by it |
| `project_id` | uuid null | FK `projects.id` on delete cascade (rows go with the project); null for later mail without a project |
| `kind` | text not null | check `kind in ('invitation')`; a later plan widens the check |
| `subject_id` | uuid null | the record the e-mail is about (the invitation id); no FK, so `email` imports nothing |
| `recipient` | text not null | lower case |
| `state` | text not null | check `state in ('sent','failed','limited')` |
| `reason` | text null | one of `unauthorized, refused, invalid, provider_limit, unavailable, timeout, internal` (check); null when sent or limited |
| `provider_id` | text null | the e-mail service's message id (not a secret) |
| `created_at` | timestamptz not null | default now |

Indexes: `ix_email_messages_project_id_kind_created_at (project_id, kind, created_at)` for the daily count;
`ix_email_messages_kind_subject_id_created_at (kind, subject_id, created_at desc)` for the latest outcome.
No column holds a body, a subject or a link. `invitations` is unchanged. Existing invitations have no row: "link only".
Downgrade drops the table (it holds outcomes only; the test database drops it with `downgrade base`).
Register the model in `app/infra/models_registry.py`. Retention: rows live and die with their project (requirements §9.2).

## D4. Contracts
All additive; `contracts/openapi.json` changes, `contracts/mcp-tools.json` does not (invitations are web-session
only). No new endpoint.

| Where | Change |
|---|---|
| `POST /api/v1/projects/{project}/invitations` (201) | request `InvitationIn.send_email: bool = true`; response `InvitationWithLink.email: EmailOutcomeOut` |
| `POST /api/v1/projects/{project}/invitations/{id}/link` (200) | optional body `NewLinkIn {send_email: bool = true}` (no body = true); response as above |
| `GET /api/v1/projects/{project}/invitations` | `InvitationOut.email: InvitationEmailOut \| null` |
| `GET /api/v1/meta` | `MetaOut.email_enabled: bool` |

```
EmailOutcomeOut      { state: "sent"|"failed"|"limited"|"skipped"|"off", code: str|null, cause: str|null, fix: str|null }
InvitationEmailOut   { state: "sent"|"failed"|"limited", at: datetime, code: str|null, cause: str|null, fix: str|null }
```
`code` is `email_not_sent` (state `failed`) or `email_limit_reached` (state `limited`); `cause` and `fix` come from the
catalog (D5.4) and say the next step (ADR 0014). The `invitation` object inside `InvitationWithLink` carries `email: null`; the outcome is its sibling `email`.
Errors: unchanged (`forbidden` without a web session, `not_found` for a
non-pending invitation). Limits: none new on request size. Idempotency: the invitation create is as today; the e-mail is
idempotent by key (D5.2). Auth: unchanged (web session, `manage_users`).

## D5. Flows
### D5.1 Create an invitation (S1–S5, FR-1, FR-8)
1. `InvitationsService.create` authorizes, creates the row, records `invite` activity, commits (unchanged).
2. `email_state = await self._send_mail(row, ref, actor, link_plain, data.send_email)`:
   - `send_email` false → outcome `skipped` (nothing recorded).
   - `EmailService.enabled` false → `off`.
   - else `EmailService.send(...)` (D5.2).
3. The service records activity `email_invitation` ("e-mailed the invitation to <email>" / "could not e-mail the
   invitation to <email> (<reason>)" / "held back the invitation e-mail to <email> (daily limit)") and commits.
   Any exception from steps 2–3 is logged and becomes outcome `failed` with reason `internal`; the response is still 201.
4. Answer: `InvitationWithLink(invitation=…, link=…, email=outcome)`.

### D5.2 `EmailService.send(workspace_id, project_id, kind, subject_id, message)`
1. `enabled` false → `off`, nothing recorded.
2. `count = repo.attempts_today(workspace_id, project_id, kind, day_start(now))` (states `sent`, `failed`); when
   `count >= limit` → insert row `limited`, commit, return `limited`.
3. `await asyncio.wait_for(asyncio.to_thread(sender.send_message, message, TIMEOUT), TIMEOUT)` with `TIMEOUT = 8.0`
   seconds (also the socket timeout inside the adapter).
4. `EmailSendError(status, name, timed_out)` → `reason_of(...)` (D5.4) → insert `failed`; `TimeoutError` → `timeout`;
   any other exception → log with `log.exception`, `internal`.
5. Success → insert `sent` with `provider_id`. The insert and its commit are in `try/except`: a database failure is logged
   (`email outcome could not be recorded`) and the outcome is still returned.
6. One log line: `email attempt`, fields `kind`, `state`, `reason`, `provider_id` (no address, no link, no key).
The limit is a soft limit: two simultaneous invitations may exceed it by one; the e-mail service's own 100 a day is the
hard stop (D11).

Message: `Idempotency-Key = f"invitation-{invitation_id}-{int(link_created_at.timestamp())}"` (≤ 256 characters; the same
link never sends twice within 24 hours); `tags = (("category", "invitation"),)`; `reply_to = inviter's e-mail`;
`to = (invited e-mail,)`.

### D5.3 The message (`email_content.py`, FR-4)
`build_invitation_email(*, to, inviter_name, inviter_email, project, role, link, expires_at, idempotency_key) ->
OutgoingEmail`:
- Subject: `f"{inviter} invited you to {project} on dev-hub · {inviter} mời bạn vào {project}"`; `inviter` is the display name
  (≤ 80 by user validation), `project` cut to 60 characters with `…`; control characters and line breaks removed.
- Text part: the plain-text layout of the mockup (EN, a rule line, VI, signature). HTML part: the layout of
  `mockups/008-invitation-email/round-1/invitation-email.html` as inline-styled tables, a `<style>` block with
  `@media (prefers-color-scheme: dark)` and `<meta name="color-scheme" content="light dark">`, no image, no external font.
- Every inserted value goes through `html.escape(value, quote=True)` in the HTML part; the link is in `href` and visible.
- Expiry: `Dec 27, 2026` (EN) and `27/12/2026` (VI), the UTC date of `expires_at`.
- The link is the `https://…/join/<token>` of `InvitationsService._link`, nothing else.

### D5.4 Reasons, cause and fix (`email/domain.py`, `email/problems.py`)
`reason_of(status, name, timed_out) -> str` (pure, table-tested): timed out → `timeout`; no status (network) →
`unavailable`; `name` in `{missing_api_key, restricted_api_key, suspended_api_key, invalid_api_key}` or status 401 →
`unauthorized`; 403 → `refused`; 429 → `provider_limit`; 409 or ≥ 500 → `unavailable`; other 4xx → `invalid`.
The provider's own message text is never shown, stored or logged (it is data, `trust-boundary.md`).

| reason | `{why}` in "The e-mail was not sent: {why}." | `fix` |
|---|---|---|
| `unauthorized` | the e-mail service did not accept the server's key | Send the link yourself, then ask the server admin to run `python -m app.cli email check --to <address>`. |
| `refused` | the e-mail service refused the sender or the address; the sending domain may not be verified, or the account may only send test mail | Send the link yourself, then ask the server admin to check the sending domain. |
| `invalid` | the e-mail service rejected the message | Send the link yourself; if it repeats, tell the server admin. |
| `provider_limit` | the e-mail service's own quota or rate limit is reached | Send the link yourself, or press New link later. |
| `unavailable` | the e-mail service could not be reached or answered with an error | Press New link to try again, or send the link yourself. |
| `timeout` | the e-mail service did not answer within 8 seconds; the e-mail may still arrive | Wait a few minutes, then press New link if it did not arrive, or send the link yourself. |
| `internal` | the server failed while sending | Send the link yourself and tell the server admin; the request id is in the response header `X-Request-Id`. |

Catalog `email`: `email_not_sent` (cause `"The e-mail was not sent: {why}."`, fix `"{remedy}"`) and `email_limit_reached`
(cause `"This project already sent {limit} invitation e-mails today (it resets at 00:00 UTC)."`, fix `"Send the link
yourself, or press New link tomorrow."`). `test_problem_catalogs.py` checks both.

### D5.5 New link (S6, FR-2)
`InvitationsService.new_link` replaces the link as today, commits, then runs D5.1 steps 2–4 with the new link and its
new `link_created_at`; the dialog shows the outcome.

### D5.6 List (FR-3)
`list_pending` reads the rows, then `EmailService.latest("invitation", ids)` (one `DISTINCT ON (subject_id)` query);
a row's `email` is that message only when `created_at >= invitation.link_created_at`, else null. `InvitationEmailOut`
carries cause and fix built from the stored `reason`.

### D5.7 `email check` (S8, FR-7)
`python -m app.cli email check --to ADDRESS`: prints `provider`, `from`, `limit` (never the key); `PASS`/`FAIL settings`
(first wrong setting, else "not set: DEVHUB_EMAIL_PROVIDER is empty"); `PASS`/`FAIL send` with the reason key and the
provider id; exit 1 on any FAIL. Not recorded in `email_messages`. Recommended first targets: `delivered@resend.dev`,
then the admin's own mailbox.

### D5.8 Meta and web (S4, FR-6)
`MetaOut.email_enabled = ctx.email_config is an EmailConfig`. The web reads it with `useMeta()`:
true → checkbox "Send the invitation by e-mail" (ticked), false → the note of the mockup `off` state.
`InviteForm` shows, per `email.state`: `sent` (check, "e-mail sent", link, tooltip "handed to the e-mail service"),
`failed`/`limited` (Note tone fail/wait with Cause and Fix, link), `skipped`/`off` (today's text, link). While the request
runs the button reads "Sending e-mail…", the inputs are disabled and a hairline bar runs. The pending table has the
"E-mail sent" column (`EmailStatusChip`: sent green, not sent red, not sent · limit amber, link only outlined, tooltip with
the cause) and the "New link" dialog shows the outcome above the link.

## D6. Security impact (docs/security.md)
| Threat | Control here |
|---|---|
| Invitation link misuse | Unchanged rules (256-bit, hashed, one e-mail, one use, 7 days). **New exposure, accepted by the owner (2026-12-20):** the link is in an e-mail the e-mail service stores. Tracking is off (default; the runbook checks it) so the link is never rewritten; the link is shown to the owner once as before |
| Secrets in logs | The `re_` key pattern joins the redaction filter; the adapter never logs a header, a body or the provider's message; the attempt log line holds no address and no link; a test scans captured logs for both |
| **New: abuse as a mail relay or phishing source** (an owner invites many addresses; names inserted into mail from the product's domain) | Fixed template; only project name, inviter's display name, role and expiry are inserted, escaped and length-limited; no free text; per-project daily limit (20) recorded in `email_messages`; one pending invitation per project and e-mail already exists; the e-mail service's 100 a day is the hard stop; inviting needs a web session and `manage_users` |
| **New: the e-mail service key** | `DEVHUB_RESEND_API_KEY` only in `.env` (mode 600 on the VPS), a `SecretStr`, never in an answer (`email_enabled` is a boolean), never printed by `email check`; the runbook asks for a key with only "sending access" for the one domain |
| Probing who is a user | Unchanged: the outcome does not depend on whether the address has a user (`create` still answers `already_in_project` as today) |
| Supply chain | No new dependency (standard library `urllib`); the URL setting is HTTPS only, plain HTTP only for `127.0.0.1`/`localhost`/`::1` (the rule of `remote_config.py`) |
| Prompt injection through stored content | Stored text (a project name) goes only into an outgoing message, escaped, never executed or fetched |
| Data class | `email_messages.recipient` is Internal (like `invitations.email` and `activity`); no body or link is stored |
Add two rows to `docs/security.md` (relay abuse; the key and the link at the e-mail service) and the e-mail service to
"Data leaves the server" in `docs/architecture.md`.

## D7. Failure behaviour
| Failure | Result |
|---|---|
| E-mail not configured or wrongly configured | feature off at start (a warning names the setting); `email_enabled` false; outcome `off` |
| E-mail service down, slow, refusing, over its quota | invitation exists; outcome `failed` with reason; link shown |
| Database down while recording the attempt | logged; the outcome is still answered |
| Database down before the invitation commit | as today (503) |
| The thread is still running after the 8 s timeout | the answer is `timeout`; the thread ends at the socket timeout (each wait ≤ 8 s); the e-mail may still arrive, the cause says so |
| The server stops during a send | the invitation is committed; no record of the attempt; the list shows "link only"; the owner presses New link |
| Two sends for one link | the idempotency key makes the e-mail service answer the first result |

## D8. Configuration and deploy
New settings (`server/app/config.py`, all strings or `SecretStr` with a default, validated by `email_config.py`, never a
pydantic validation error that stops the start):

| Setting | Default | Meaning |
|---|---|---|
| `DEVHUB_EMAIL_PROVIDER` | `` | empty = off; `resend` |
| `DEVHUB_EMAIL_FROM` | `` | `dev-hub <invite@dev-hub.cloud>` form or a bare address; required when the provider is set |
| `DEVHUB_RESEND_API_KEY` | `` | `re_…`, at least 16 characters after the prefix; required when the provider is set |
| `DEVHUB_RESEND_API_URL` | `https://api.resend.com` | HTTPS; plain HTTP only for a loopback host (tests, e2e) |
| `DEVHUB_EMAIL_DAILY_LIMIT` | `20` | integer 1–1000 invitation e-mails per project per UTC day |

- `compose.yaml` lists every variable explicitly: the five lines are added to the `server` service (`${VAR:-}`), or the
  container never sees `.env`. `.env.example` gets a section "E-mail (plan 008)" with comments.
- Deploy order: the code deploys by CI with the feature off (no setting yet); then the owner follows the runbook
  (`deploy/CLAUDE.md` section "E-mail (Resend)"): account, domain and its DNS records (MX and TXT on `send.<domain>`, DKIM
  TXT `resend._domainkey`, DMARC TXT `_dmarc`), tracking off, an API key "sending access" for the domain, the three values
  in the VPS `.env`, `sh scripts/prod/start.sh`, `email check --to delivered@resend.dev`, then the owner's mailbox.
- Migration 0006 runs at server start; additive, so `update.sh` can start the previous image if the new one fails
  without a schema change (ADR 0018); a failed 0006 leaves production on the old version.

## D9. Testing strategy
| Level | What | Where |
|---|---|---|
| Unit | `reason_of` table; day start and limit rule; settings reading (each wrong value → its field; `http` only on loopback; key shape); invitation message (EN and VI present, link once as text and once in `href`, escaping of `<script>`, long names cut, no line break in the subject, expiry date); problem catalogs; `re_` redaction | `server/tests/unit/test_email_domain.py`, `test_email_settings.py`, `test_invitation_email_content.py`, `test_problem_catalogs.py` (existing), `test_logging_redaction.py` |
| Adapter | an in-process stub server (the way `moto` serves S3) checks method, path, `Authorization`, `User-Agent` (required by the service: a call without one can get `403 code 1010`), `Idempotency-Key`, JSON body; answers 200, 401, 403, 422, 429, 500, a slow answer, a closed port, malformed JSON | `server/tests/integration/email_support.py`, `test_email_resend_adapter.py` |
| Integration (Postgres) | create with send (sent), failed, limited (limit 2), off, skipped; new link with and without send; list shows the current-link outcome only; activity entries; the response link equals the e-mail's link; logs hold neither key nor link; `email_messages` columns; cross-workspace read; device token refused | `test_invitation_email.py`, `test_migration_0006.py`, `test_security.py` (route inventory unchanged) |
| Contract | `python -m app.contracts write` then `npm run gen:api`; `check.py` fails on a difference; `mcp-tools.json` unchanged | `contracts/` |
| Checks | the new checks fail on a seeded violation (a file importing `urllib.request`, a module edge) | `scripts/checks/tests/test_email_checks.py` |
| Web | `InviteForm` states (7), `PendingInvitations` chip and dialog, `useMeta` false → note, VI strings; Storybook not needed (no `components/ui` change) | `web/src/features/projects/*.test.tsx` |
| e2e | stack with the stub **inside the server container** (`127.0.0.1:8025`: the rule "plain HTTP only on loopback" stays strict); S19 (below); Playwright S13 walk ticks the option and reads "e-mail sent", light and dark, both languages | `scripts/e2e_support/resend_stub.py`, `scenarios_email.py`, `scripts/e2e.py`, `web/e2e/s13-users.spec.ts` |
| Scenario evals | not needed: no MCP tool or description changes | — |

S19 (`scenarios_email.py`, stack setting `DEVHUB_EMAIL_DAILY_LIMIT=5`): (1) invite in a new project: the stub holds one
message with the right `to`, `reply_to`, subject, `Authorization`, `User-Agent`, `Idempotency-Key`, `tags`; its text and
HTML hold the link of the answer; (2) join with the token taken from the stub's message; (3) stub mode 500: invite →
`failed`/`unavailable`, invitation and link exist, the list says `failed`; stub mode 401 → `unauthorized`; (4) stub ok:
New link on the failed one → `sent`, the list says `sent`; (5) five invitations then the sixth → `limited`;
(6) unticked → `skipped`, the stub got nothing. `--url` runs (an existing server) skip S19.

## D10. Decisions
- D10.1 **Send after the commit with a visible result; no outbox.** An invitation has a person waiting for the answer, so
  the result is shown at once and the link is copyable on failure. An outbox would have to store the message body, and so the
  link, which dev-hub keeps only as a hash. Alternative (outbox + worker) fits mail nobody waits for; it is the design
  for the first plan that adds mail nobody waits for. Decided by: agent (ADR 0022).
- D10.2 **No new dependency: `urllib.request` in `asyncio.to_thread`.** One JSON POST. Alternatives: the `resend` SDK
  (synchronous by default, another dependency tree), `httpx` as a runtime dependency (moves a dev tool into the image).
  A new runtime dependency is the owner's decision (rule 4), so none is needed. The adapter sends `User-Agent:
  devhub-server/<SERVER_VERSION>` because the e-mail service can answer `403 code 1010` to a call without one. Decided by: agent.
- D10.3 **A guard that never raises** (`EmailService`), like `RemoteGuard`: the invitation never fails because of the
  e-mail (architecture principle 5). Decided by: agent.
- D10.4 **A log table, not columns on `invitations`.** The daily limit needs every attempt (a column holds only the latest
  one, so a loop of "New link" could send without end), and plan 009 needs the same log. One source for the latest outcome.
  Decided by: agent.
- D10.5 **Limit 20 per project per UTC day**, counted from `email_messages`; held-back attempts are recorded and not
  counted. Decided by: agent (owner may change it with `DEVHUB_EMAIL_DAILY_LIMIT`).
- D10.6 **One e-mail, English then Vietnamese; Reply-To is the inviter; From is one fixed address.** Decided by: agent
  (mockup README, approved by the owner with the mockup).
- D10.7 **The reason is a short key; the cause and fix texts come from the catalog; the provider's text is dropped.**
  Decided by: agent.
- D10.8 **No version bump.** All changes are additive (rule 6 asks a bump only for a breaking change); `commit` in
  `/api/v1/meta` tells the code that runs. Decided by: agent.
- D10.9 **The sender is a port with one method** (`send_message`), so a second provider or an SMTP adapter is a new file and
  a setting value. Decided by: agent.
- D10.10 **Resend facts used** (2026-12-20): `POST /emails` takes `from`, `to[]`, `subject`, `html`, `text`, `reply_to[]`,
  `tags[{name,value}]` (ASCII letters, digits, `_`, `-`); header `Idempotency-Key` (≤ 256 characters, kept 24 hours, same key
  and different body → 409); answers `{id}`; default limit 10 requests a second; Free plan 100 e-mails a day and 3,000
  a month, then 429 `daily_quota_exceeded` / `monthly_quota_exceeded`; open and click tracking off by default. No SDK
  version is pinned because no SDK is used.

## D11. Risks and open points
- **The error answer's JSON shape is not verified** (the docs list codes, not the body). The adapter reads `name` when it
  is a string and otherwise relies on the status code; `reason_of` therefore works from the status alone. Noticed by:
  AC-9 and `email check` with a wrong key. Fallback: map by status only.
- **Free plan sending to any address after the domain is verified** is not stated for Free on the pages read. Noticed by
  AC-9. Fallback: stay on test addresses until the plan is changed (the owner's choice).
- **The DNS panel of the domain's provider** must accept MX and TXT on `send.<domain>`, a TXT at `resend._domainkey` and
  `_dmarc`. Noticed at setup; fallback: move DNS or choose another verified domain (owner).
- **Delivery is not tracked** (no webhook): a wrong address reads "sent". Later plan.
- **A timeout may hide a successful send**; the cause says so, and "New link" would then send a second e-mail with a new
  link (the first link stops working at once, so only one link is ever valid).
- **Soft limit** can be exceeded by one under concurrency; the e-mail service's daily cap is the hard stop.
- **HTML rendering differs per client** (Gmail, Outlook, Apple Mail, dark mode): the agent tests the HTML only in the
  mockup's browser; the owner checks two real clients at AC-9. The plain-text part is always sent.
