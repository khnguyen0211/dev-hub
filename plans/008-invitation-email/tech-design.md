# Plan 008: The mail service and the invitation e-mail — Tech design

Read with requirements.md and ADR 0023. Every D-section is covered by tasks in tasks.md.
Resend facts looked up on 2026-12-20 (docs through Context7 `/websites/resend`, `resend.com/pricing.md`, `errors.md`).

## D1. Overview
```
 use cases (today: invitations; later: users → verify account, reset password; notifications)
   each builds a MailMessage in its own pure module, then:   status = await ctx.mail.send(message)
                                   │
                         MailService  (modules/mail/service.py)   never raises · waits ≤ 5 s · logs · no state
                                   │  one port, one method:  MailSender.send_message(message, timeout) -> provider id
        ┌──────────────────────────┼───────────────────────────────┬──────────────────────────────┐
   ResendSender (now)         SmtpSender (later: Gmail)       FallbackMailSender(a, b) (later)    any fake in tests
   infra/mail_resend.py       infra/mail_smtp.py              infra/mail_fallback.py
                                   ▲
              infra/mail_senders.py  build_mail_sender(settings): PROVIDERS = {"resend": …}  ← the only place that knows the names
```
Invitation flow: `create` / `new_link` commit the invitation, then `mail_status = await self._mail(...)`; the answer carries it;
the web shows one toast. Nothing is stored about the mail.

**How the next needs plug in** (nothing below is built now; this is the design the code must allow):
| Need | What is added | What is not touched |
|---|---|---|
| A new use case (verify account, forgot or reset password, a notification) | `modules/<x>/mail_content.py` (a pure builder of `MailMessage`) and one `await self.ctx.mail.send(...)` | `MailService`, adapters, other modules |
| Another provider (Gmail through SMTP, SES) | `infra/mail_smtp.py` implementing `send_message` (stdlib `smtplib` in the same thread model), its settings, one line in `PROVIDERS` | callers, `MailService`, the other adapters |
| Fallback A then B | `infra/mail_fallback.py`: `FallbackMailSender(senders)` implements the same port, tries each in order, raises the last error; the factory builds it when `DEVHUB_MAIL_PROVIDER` is a list (`resend,smtp`) | callers, `MailService` (it sees one sender) |
| A field only one provider uses (tags, idempotency key) | an optional field on `MailMessage` when a second case needs it; adapters ignore what they do not know | existing callers |
| Keeping a record, limits, retries, an outbox | a wrapper around `MailService` or a table in `mail`, planned then | callers (the `send` signature stays) |
| Per-user language, a shared layout | the builders take a `lang`; the second builder moves the common frame to `modules/mail/layout.py` | |

## D2. Architecture and modules
| Part | Path | Holds |
|---|---|---|
| Port | `server/app/shared/ports.py` (+`MailMessage`, `MailStatus`, `MailSender`, `MailSendError`) | The neutral shape of a mail, of a status and of a failure |
| Service | `server/app/modules/mail/service.py` (`MailService`), `modules/mail/__init__.py` | The guard: off when no sender; thread plus 5 s limit; any failure is `failed` and one log line. No table, no repository (like `records`) |
| Factory | `server/app/infra/mail_senders.py` | `build_mail_sender(settings) -> MailSender \| None`: reads `DEVHUB_MAIL_PROVIDER`, builds the adapter, a wrong value is logged and gives None |
| Adapter | `server/app/infra/mail_resend.py` (`ResendSender`) | The one HTTP call to Resend (`urllib.request`, blocking); its settings and URL rule |
| Shared | `server/app/shared/service_url.py` | `service_url_ok(url)`: HTTPS, or HTTP only on a loopback host; used by the Resend adapter and moved out of `storage/remote_config.py` (second use) |
| Message | `server/app/modules/invitations/mail_content.py` | `build_invitation_mail(...) -> MailMessage` (pure) |
| Wiring | `server/app/main.py` (`build_context(..., mail: MailService \| None = None)`), `server/app/services.py` (`AppContext.mail`) | One process-wide service, like `ctx.storage` |
| Web | `web/src/components/ui/Toast.tsx` (+ story, test), `web/src/styles/toast.css`, `web/src/features/projects/mail-toast.ts`, `invite-form.tsx`, `pending-invitations.tsx`, `web/src/app.tsx` | A small toast (no new dependency) and its use |

Callers reach the service only through `ctx.mail` and import only `app.shared.ports`; they never import `app.modules.mail` or an
adapter. Enforced by (T1 adds these checks before any code):
- R1 only `server/app/infra/mail_resend.py` imports `urllib.request` or holds the host `api.resend.com`: `scripts/checks/mail_checks.py`.
- R2 only `server/app/modules/mail/service.py` calls `.send_message(`: same file.
- R3 no module other than `mail` imports `app.modules.mail` or `app.infra.mail_*`; only `main.py`, `services.py` and `cli.py` may: same file.
- R4 `ALLOWED_EDGES["mail"] = set()` and no new edge for `invitations`: `scripts/checks/dependency_checks.py` and its test.
- R5 `modules/invitations/mail_content.py` is pure: added to `PURE_FILES` of `scripts/checks/single_place_checks.py`.
- R6 no key in a log: the `re_` pattern in `app/infra/logging.py`, unit-tested.

## D3. Data model
None: no table, no migration. The mail service keeps no state (owner: it only sends). A later plan that needs a record adds
its own table (D1, last rows).

## D4. Contracts
Additive only. `contracts/openapi.json` changes; `contracts/mcp-tools.json` does not (inviting is web-session only).
| Where | Change |
|---|---|
| `POST /api/v1/projects/{project}/invitations` (201) and `POST …/invitations/{id}/link` (200) | `InvitationWithLink.mail_status: "sent" \| "failed" \| "off"` (required in the answer) |
Nothing else changes: no new input, endpoint, error or field in `InvitationOut` or `MetaOut`. `mail_status` is a side-effect
report in a successful answer, not an error, so ADR 0014 does not apply; the web's one sentence carries the next step.

## D5. Flows
### D5.1 Invite and New link (S1–S4, FR-1, FR-4)
1. `InvitationsService.create` / `new_link` do everything as today up to `session.commit()`.
2. `status = await self._mail(row_values, project_name, actor, plain_link)` where `_mail` builds the message with
   `build_invitation_mail` and calls `self.ctx.mail.send(message)`; the whole body is in `try/except Exception` that logs
   (`invitation mail could not be built`) and returns `"failed"`.
3. The answer is `InvitationWithLink(invitation=…, link=…, mail_status=status)`.
No activity entry, no second commit, no change to any other method.

### D5.2 `MailService.send(message) -> MailStatus` (FR-1, FR-5)
```
sender is None                       → "off"
await wait_for(to_thread(sender.send_message, message, TIMEOUT), TIMEOUT)      TIMEOUT = 5.0 s
  ok                                 → log info "mail sent"   {provider, provider_id}        → "sent"
  MailSendError(status, name)        → log warning "mail not sent" {provider, status, error} → "failed"
  TimeoutError                       → log warning "mail not sent" {provider, error: "timeout"} → "failed"
  any other Exception                → log.exception "mail failed unexpectedly"              → "failed"
```
`asyncio.CancelledError` is not caught. The thread behind a timeout ends at the socket timeout (the adapter passes `TIMEOUT` to
`urlopen`), so it is bounded. Log fields never hold an address, a subject, a link or a key (R6).

### D5.3 The Resend adapter (`mail_resend.py`)
`ResendSender(api_key, api_url, from_address, user_agent)`, `kind = "resend"`.
`send_message(message, timeout)`: `POST {api_url}/emails`, headers `Authorization: Bearer <key>`, `Content-Type: application/json`,
`User-Agent: devhub-server/<SERVER_VERSION>` (Resend can answer `403 code 1010` to a direct call without one), body
`{"from", "to": [to], "subject", "text", "html"?, "reply_to": [reply_to]?}`; 2xx → the `id` of the JSON answer (`""` when the
body is not JSON: still sent). `HTTPError` → `MailSendError(status, name)` where `name` is the answer's `name` when it is a
short lower-case string, else `"http_error"`; `URLError`, `OSError`, timeout → `MailSendError(None, "network")` (`"timeout"` for a
timeout). No retry, no idempotency key, no tags (D10.3).
`from_settings(settings)` (used by the factory) requires `DEVHUB_RESEND_API_KEY` starting `re_`, `DEVHUB_MAIL_FROM` holding one
`@` address (`Name <addr>` or bare), and `service_url_ok(DEVHUB_RESEND_API_URL)`; else it raises `ValueError(<setting name>)`.

### D5.4 The factory (`mail_senders.py`, FR-3, FR-7)
`PROVIDERS = {"resend": ResendSender.from_settings}`. `build_mail_sender`: empty provider → None (quiet); unknown provider or a
`ValueError` from the builder → one warning `mail is off: wrong setting` with the setting name → None. The server always starts.

### D5.5 The message (`mail_content.py`, FR-6)
`build_invitation_mail(*, to, inviter_name, inviter_email, project, role, link, expires_at) -> MailMessage`:
- Subject: `f"{inviter} invited you to {project} on dev-hub · {inviter} mời bạn vào {project}"`; `project` cut to 60 characters with
  `…`; control characters and line breaks removed from both names.
- Changed: (2026-12-21, owner: the mail still carried the old brand; ADR 0024) the product is written **DevHub** in the subject, both
  parts and the footer, and the head of the HTML part is the DevHub name with the Baton mark (`mail_brand.py`) instead of the three
  blocks and `dev-hub`. Still no image and no web font (tasks.md I11).
- Text: the plain layout of the mockup (EN, a rule line, VI, signature). HTML: the layout of
  `mockups/008-invitation-email/round-2/invitation-email.html` as inline-styled tables with a `prefers-color-scheme: dark`
  `<style>` and `<meta name="color-scheme" content="light dark">`; no image, no external font.
- Every inserted value goes through `html.escape(value, quote=True)` in the HTML part; the link is in `href` and visible.
- Expiry: `Dec 27, 2026` (EN), `27/12/2026` (VI), the UTC date of `expires_at`. `reply_to` = the inviter's e-mail.

### D5.6 Web (FR-4, S1–S4)
`Toast.tsx`: `ToastProvider` (in `app.tsx`) and `useToast()` → `toast(kind: "ok" | "fail", message)`; a fixed region top right
(`aria-live="polite"`), success closes after 6 s, failure after 10 s and has a close button; at most three at once; text only.
`mail-toast.ts`: `mailToast(status, email, t) -> {kind, message} | null` (`sent` → ok "Invitation e-mailed to {email}." / "Đã gửi
lời mời qua e-mail tới {email}."; `failed` → fail "Could not send the e-mail. Send the link yourself." / "Không gửi được
e-mail. Hãy tự gửi link cho người được mời."; `off` → null; for New link: "New link e-mailed to {email}." / "Đã gửi link mới qua
e-mail tới {email}."). `InviteForm` and `PendingInvitations` call it in `onSuccess`.
Changed: the toasts sit bottom right above the status bar (`toast.css`), not top right as in the mockup, because in the real page the top right
holds the header's buttons (seen in the S13 screenshot, 2026-12-21); nothing else of the mockup changes. The result block, the link and the dialog
are unchanged. The button's pending state is the existing disabled "Invite" (label "Inviting…" in the mockup).

## D6. Security impact (docs/security.md)
| Threat | Control here |
|---|---|
| Invitation link misuse | Unchanged (256-bit, hashed, one e-mail, one use, 7 days). **Accepted by the owner (2026-12-20):** the link is also in an e-mail the provider stores. Tracking is off at the provider (default; the runbook checks it) so the link is never rewritten |
| Secrets in logs | The `re_` key pattern joins the redaction filter; the adapter logs no header, body or provider text; the service logs only provider, status, error name and provider id; a test scans captured logs for key, address and link |
| The provider key | Only in `.env` (mode 600), read as `SecretStr`, never in an answer or a log; the runbook asks for a key with "sending access" for the one domain |
| Mail abuse (a project owner invites many addresses, or presses New link in a loop) | Residual risk accepted with the simplification: inviting needs a web session and `manage_users`, users exist only by invitation, a project has one pending invitation per address, the template is fixed (escaped, length-limited values, no inviter text) and Resend Free stops at 100 a day |
| Supply chain | No new dependency, server or web; the URL setting follows the HTTPS-or-loopback rule |
| Prompt injection through stored content | A project name goes only into an outgoing message, escaped; never executed or fetched |
Add one row to `docs/security.md` (the key and the link at the mail provider), and the mail module, the port and the provider to the
Components table and the stack line of `docs/architecture.md`.

## D7. Failure behaviour
| Failure | Result |
|---|---|
| No or wrong mail setting | mail off from the start (a warning names the setting); `mail_status` is `off`; as today |
| Provider down, slow, refusing, over quota, wrong key or unverified domain | invitation saved; `mail_status` `failed`; one toast; reason in the log |
| The 5 s limit passes | `failed`; the mail may still arrive later (rare; the toast says to send the link, which is harmless) |
| A bug in the builder or the service | caught in `_mail`; `failed`; logged |
| The server stops during a send | the invitation is saved, no mail; the owner presses New link |
The invitation is committed before any of this, so none of it can fail or roll it back.

## D8. Configuration and deploy
Four settings (`server/app/config.py`, plain strings or `SecretStr` with a default, so a wrong value never stops the start):
| Setting | Default | Meaning |
|---|---|---|
| `DEVHUB_MAIL_PROVIDER` | `` | empty = off; `resend` |
| `DEVHUB_MAIL_FROM` | `` | `dev-hub <invite@dev-hub.cloud>` or a bare address |
| `DEVHUB_RESEND_API_KEY` | `` | `re_…` |
| `DEVHUB_RESEND_API_URL` | `` (empty = Resend's own address, held by the adapter) | HTTPS; plain HTTP only on a loopback host (tests, e2e) |

Changed: the default address is not in `Settings` but in `server/app/infra/mail_resend.py` (`DEFAULT_API_URL`), so R1 holds (tasks.md §3 I1).
- `compose.yaml` lists every variable of the `server` service explicitly: the four lines are added (`${VAR:-}`), or the container never
  sees `.env`. `.env.example` gets a section "Mail (plan 008)".
- Local: the dev server runs on the host and `Settings` has no `env_file`, so `scripts/dev/start.ps1` copies only the four `DEVHUB_MAIL_*` / `DEVHUB_RESEND_*` names from the repository `.env`
  into the process environment (never printing a value); the staging and e2e stacks get them through `compose.yaml`. The owner's real values live only in `.env` (gitignored).
- Deploy: no migration, so the push deploys with the feature off. Then the owner follows the runbook (`deploy/CLAUDE.md`, section
  "E-mail (Resend)"): account, domain and the DNS records Resend lists, tracking off, an API key with sending access for the domain,
  the three values in the VPS `.env`, `sh scripts/prod/start.sh`, an invitation to the owner's own address. A failure shows as the red
  toast and as `mail not sent` with `status` and `error` in `docker compose logs server`. Off again: empty `DEVHUB_MAIL_PROVIDER`
  and `start.sh`.

## D9. Testing strategy
| Level | What | Where |
|---|---|---|
| Unit | `MailService` with a `FakeSender` (ok, `MailSendError`, other exception, slower than the limit → `failed` quickly, no sender → `off`); the factory (empty, unknown, wrong key, wrong URL → None); `service_url_ok`; the message (EN and VI, link in text and `href`, `<script>` escaped, long names cut, no line break in the subject, dates); `re_` redaction | `server/tests/unit/test_mail_service.py`, `test_mail_senders.py`, `test_service_url.py`, `test_invitation_mail_content.py`, `test_logging_redaction.py` |
| Adapter | an in-process stub (the way `moto` serves S3) checks method, path, `Authorization`, `User-Agent`, JSON body; answers 200, 401, 403, 429, 500, an HTML error page, a slow answer, a closed port | `server/tests/integration/mail_support.py`, `test_mail_resend_adapter.py` |
| Integration (Postgres) | create and new link with the stub: `sent`, `failed` (500, closed port), `off`; the invitation and link exist in every case; the link in the answer equals the link in the mail; logs hold no key, address or link; a device token cannot invite (as today) | `test_invitation_mail.py` |
| Checks | each new check fails on a seeded violation | `scripts/checks/tests/test_mail_checks.py` |
| Contract | `python -m app.contracts write`, `npm run gen:api`; `check.py` compares; `mcp-tools.json` unchanged | `contracts/` |
| Web | `Toast` (show, auto close, close button, three at most, `role`), `mailToast`, `InviteForm` and the New link dialog per status (`sent`, `failed`, `off`), VI strings; one Storybook story for `Toast` | `web/src/components/ui/Toast.test.tsx`, `Toast.stories.tsx`, `web/src/features/projects/mail-toast.test.ts`, `invite-form.test.tsx`, `pending-invitations.test.tsx` |
| e2e | the stub runs **inside the server container** at `127.0.0.1:8025` (the HTTP-on-loopback rule stays strict); S19 and the S13 browser walk | `scripts/e2e_support/resend_stub.py`, `scenarios_mail.py`, `scripts/e2e.py`, `web/e2e/s13-users.spec.ts` |
| Scenario evals | not needed: no MCP tool or description changes | — |
S19: (1) invite in a new project → `sent`; the stub holds one mail (`to`, `from`, `reply_to`, subject, `Authorization`, `User-Agent`;
text and HTML hold the answer's link); (2) join with the token taken from that mail; (3) stub mode 500 → invite → `failed`, the
invitation and link exist, the pending list has it; stub mode 401 → `failed`; (4) stub ok → New link → `sent`. `--url` runs skip S19.
The S13 walk invites through the page and reads the toast (EN), light and dark, with the console clean.

## D10. Decisions
- D10.1 **One generic, stateless mail service behind a one-method port; each use case owns its message.** Callers use `ctx.mail`
  and `shared.ports` only, so adding a use case touches no mail code. Decided by: agent, on the owner's direction.
- D10.2 **Provider by one setting and a factory table; fallback is a composite adapter later.** Changing or chaining providers adds an
  adapter and a line; callers and `MailService` do not change (D1 table, proved by AC-5). Gmail would be SMTP (`smtplib`).
  Decided by: agent, on the owner's direction.
- D10.3 **No log table, no daily limit, no retry, no idempotency key, no admin command, no per-reason texts.** Owner: "nó đơn thuần
  để gửi mail. chấm hết". The first plan had them; this one drops them (ADR 0023 supersedes 0022). Decided by: owner.
- D10.4 **Send in the request after the commit, wait at most 5 s, report `mail_status`.** The owner wants a failure toast, which needs
  the result; the invitation is already saved. Alternative: send in the background after the answer (instant screen, no toast).
  Decided by: agent; requirements §9.2 lets the owner change it.
- D10.5 **No new dependency:** `urllib.request` in a thread on the server; a hand-made toast on the web (no `@radix-ui/react-toast`).
  A new runtime dependency is the owner's decision (rule 4). Decided by: agent.
- D10.6 **No option to untick; New link e-mails too.** The old link in the invitee's inbox dies with a new link, so the new one must reach
  them. Decided by: agent.
- D10.7 **No version bump, no MCP change:** one additive response field (rule 6). Decided by: agent.
- D10.8 **The message is the approved bilingual one** (round 1 and 2): one e-mail, English then Vietnamese; Reply-To the inviter; one fixed
  From. Decided by: agent, approved with the mockup.
- D10.9 **Resend facts used (2026-12-20):** `POST /emails` takes `from`, `to[]`, `subject`, `html`, `text`, `reply_to[]`; Free plan 100
  e-mails a day and 3,000 a month then 429; default 10 requests a second; open and click tracking off by default; a direct call may need
  a `User-Agent`; the account sends only to its own address until the domain is verified.

## D11. Risks and open points
- **The JSON of Resend's error answers is not verified** (the docs list codes and names, not the body). The adapter reads `name` only
  when it is a short string and otherwise records `http_error`; the status alone decides nothing in the program (every error is
  `failed`), so a different body changes only a log field. Noticed at AC-9.
- **Free plan to any recipient** after the domain is verified is not stated for Free on the pages read; **the domain's DNS panel**
  must take the records Resend lists. Both noticed at setup (AC-9). Until the domain is verified every send fails: the red toast, the
  log says `403`.
- **Delivery is not tracked**; a wrong address reads "e-mailed".
- **A timeout can hide a success**: the toast may say failed while the mail arrives. Rare and harmless.
- **No limit**: a project owner pressing New link in a loop could send many mails to one address; bounded by Resend's 100 a day, and a
  project owner is a trusted user. A limit is a later wrapper (D1).
- **HTML differs per client** (Gmail, Outlook, Apple Mail, dark mode): the agent sees the HTML only in a browser; the owner checks two
  real clients at AC-9. The text part is always sent.
