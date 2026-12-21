# Plan 008: The mail service and the invitation e-mail — Tasks

## 0. Conventions and stop points
Work on `develop` (ADR 0016); `git checkout develop` first. One `/checkpoint` per task group (G1 T1–T3, G2 T4–T6, G3 T7–T8,
G4 T9–T10, G5 T11). Run `python scripts/check.py` after every task; `--full` and `python scripts/e2e.py`
(`DEVHUB_HTTP_PORT=8090`) before a group closes. A bug found gets a failing test first. Never weaken a test.

Stop points (stop and ask the owner):
- Before T12: production is switched on by the owner (Resend account, DNS, API key, `.env`); the agent never sees the key.
- If Resend answers in a way D5.3 or D10.9 did not expect: report the status and error `name` only, never the key.
- Any change to an existing field, status code or tool of a contract (rule 6), a new dependency (D10.5), or anything that would make
  the mail service keep state (D10.3).

## 1. Tasks

| # | Task | Files | Design | Check | Status | Evidence |
|---|---|---|---|---|---|---|
| T1 | Checks first: R1–R3 (`mail_checks.py`), R4 (`ALLOWED_EDGES["mail"]`), R5 (`PURE_FILES`), registered in `code_checks.py`, each with a seeded-violation test | `scripts/checks/mail_checks.py`, `scripts/checks/tests/test_mail_checks.py`, `scripts/checks/dependency_checks.py`, `scripts/checks/single_place_checks.py`, `scripts/checks/code_checks.py` | D2 | `python scripts/check.py` (passes on today's code, the tests fail on the seeded cases) | [x] | `check.py` GREEN with the new check; `scripts/checks/tests/test_mail_checks.py` fails on each seeded violation (R1, R2, R3, edges, pure file) |
| T2 | Redact the key: `re_` pattern in the log filter | `server/app/infra/logging.py`, `server/tests/unit/test_logging_redaction.py` | D6 | `uv run pytest tests/unit/test_logging_redaction.py` | [x] | `uv run pytest tests/unit/test_logging_redaction.py`: 3 passed |
| T3 | Port, settings, shared URL rule: `MailMessage`, `MailStatus`, `MailSender`, `MailSendError` in `ports.py`; four settings; `service_url_ok` moved out of `remote_config.py`; `.env.example` section; `compose.yaml` passes the four variables | `server/app/shared/ports.py`, `server/app/config.py`, `server/app/shared/service_url.py`, `server/app/modules/storage/remote_config.py`, `.env.example`, `compose.yaml`, `scripts/dev/start.ps1`, `server/tests/unit/test_service_url.py` | D2, D8 | unit tests; existing storage settings tests still pass; `docker compose config` shows the four variables; the dev server logs no `mail is off` warning once the owner's values are in `.env` | [x] | `test_service_url.py` + storage settings tests: 21 passed; ruff and mypy clean; `docker compose config` lists the 4 variables; default URL moved into the adapter (§3 I1) |
| T4 | The Resend adapter and its in-process stub; tests of each answer, the headers, a slow answer, a closed port | `server/app/infra/mail_resend.py`, `server/tests/integration/mail_support.py`, `server/tests/integration/test_mail_resend_adapter.py` | D5.3, D10.9 | `uv run pytest tests/integration/test_mail_resend_adapter.py` | [x] | `uv run pytest tests/integration/test_mail_resend_adapter.py`: 19 passed |
| T5 | The factory and `MailService`, wired as `ctx.mail` (`build_context(..., mail=None)`, `AppContext.mail`); tests with a `FakeSender` (the swap proof, AC-5) | `server/app/infra/mail_senders.py`, `server/app/modules/mail/__init__.py`, `server/app/modules/mail/service.py`, `server/app/main.py`, `server/app/services.py`, `server/tests/unit/test_mail_service.py`, `server/tests/unit/test_mail_senders.py` | D2, D5.2, D5.4 | `uv run pytest tests/unit`, `uv run mypy app` | [x] | `tests/unit`: 266 passed (`test_mail_service.py`, `test_mail_senders.py` incl. the swap proof); mypy clean |
| T6 | The invitation message with its tests | `server/app/modules/invitations/mail_content.py`, `server/tests/unit/test_invitation_mail_content.py` | D5.5 | unit tests (escaping, lengths, both languages, link twice, dates) | [x] | `test_invitation_mail_content.py`: 7 passed |
| T7 | Invitations send after the commit; `mail_status` in `InvitationWithLink`; snapshots regenerated | `server/app/modules/invitations/service.py`, `server/app/modules/invitations/schemas.py`, `server/tests/integration/test_invitation_mail.py`, `contracts/openapi.json`, `contracts/mcp-tools.json` | D4, D5.1 | `uv run pytest tests/integration`; `python scripts/check.py` (snapshots; `mcp-tools.json` unchanged) | [x] | `test_invitation_mail.py`: 11 passed; whole server suite `uv run pytest tests`: 542 passed (5m30s); `contracts/mcp-tools.json` unchanged, `openapi.json` +12 -1; `npm run gen:api` +6 |
| T8 | Server docs of the folder | `server/CLAUDE.md` | D2 | read | [x] | `server/CLAUDE.md` map row; `check.py` GREEN |
| T9 | Web: `Toast` (+ story, test, CSS), `mailToast`, `InviteForm` and the New link dialog use it, provider in `app.tsx`, generated client | `web/src/components/ui/Toast.tsx`, `web/src/components/ui/Toast.stories.tsx`, `web/src/components/ui/Toast.test.tsx`, `web/src/styles/toast.css`, `web/src/styles/main.css`, `web/src/app.tsx`, `web/src/api/api-types.ts`, `web/src/features/projects/mail-toast.ts`, `web/src/features/projects/mail-toast.test.ts`, `web/src/features/projects/invite-form.tsx`, `web/src/features/projects/pending-invitations.tsx`, `web/src/features/projects/invite-form.test.tsx` | D5.6 | `npm run gen:api`, `npm run typecheck`, `npm run lint`, `npm test`, `npm run build-storybook` | [x] | `npm run typecheck` and `lint` clean; `npm test`: 95 passed (21 files; new: `Toast`, `mailToast`, `InviteForm` x4, New link x3); `npm run build-storybook` ok; toast moved bottom right after the S13 screenshot showed it over the header's Open button (`Changed:` in tech-design D5.6) |
| T10 | e2e: the stub in the server container, S19, the S13 walk reads the toast; screenshots of the six states against mockup round 2 | `scripts/e2e_support/resend_stub.py`, `scripts/e2e_support/scenarios_mail.py`, `scripts/e2e.py`, `web/e2e/s13-users.spec.ts` | D9 | `python scripts/e2e.py` green; screenshots looked at, console clean | [x] | `python scripts/e2e.py` from a clean worktree of commit 6950565 (the shared tree held another session's unfinished rebrand): S1-S19 GREEN incl. `S19 invitation e-mail (4.2s)`, then `S11 review and S13 users in the web, light and dark` PASS; S13 screenshots `test-output/s13/{light,dark}-{invite,new-link}.png` looked at |
| T11 | Docs, verify, review: ADR 0023 accepted (0022 already superseded), `docs/architecture.md`, `docs/security.md`, `docs/glossary.md` (mail), `docs/design-system.md` (`Toast`), `docs/roadmap.md`, `web/CLAUDE.md`, runbook "E-mail (Resend)" in `deploy/CLAUDE.md`; `check.py --full`, `e2e.py`, the `reviewer` subagent on the diff (contract, security); fix or list findings; `/checkpoint`; `git merge --ff-only develop` into `main` (ADR 0021) and report | `docs/architecture.md`, `docs/security.md`, `docs/glossary.md`, `docs/design-system.md`, `docs/roadmap.md`, `web/CLAUDE.md`, `deploy/CLAUDE.md` | D2, D6, D8 | `python scripts/check.py --full`; `python scripts/e2e.py`; reviewer findings dealt with | [x] | ADR 0023 Accepted (0022 Superseded); docs: architecture (Mail section, stack row), security (row), glossary (Mail), design-system (`Toast`), `web/CLAUDE.md`, runbook "E-mail (Resend)", roadmap row; `reviewer` subagent: 14 findings, each checked, fixed or accepted (§3 I5-I10); `python scripts/check.py --full` GREEN on 84d83ff (incl. 26 steps, server integration tests, web and Storybook builds); `python scripts/e2e.py` GREEN on 84d83ff from a clean worktree (S1-S19, S11, S13 with the failure toast over the dialog) |
| T12 | Production (owner): the runbook, an invitation to the owner's own address read in two mail clients, one to `delivered@resend.dev`; plan `Done` | `deploy/CLAUDE.md` | D8, D11 | AC-9 | [ ] | |

## 2. Verification
- Agent: AC-1 to AC-8 (commands in T11), with the commands and results in each task's Evidence cell.
- Mockup parity (AC-6): the toast and the unchanged screens next to `mockups/008-invitation-email/round-2/`, light and dark, EN and VI.
- Owner (T12, AC-9): follow the runbook; the agent guides each step and reads only what the owner pastes (never the key).

## 3. Decided during implementation
- I1. The default Resend address lives in the adapter (`DEFAULT_API_URL` in `server/app/infra/mail_resend.py`); `DEVHUB_RESEND_API_URL`
  defaults to empty in `Settings` and in `compose.yaml`, because R1 (the provider's host only in the adapter) forbids it in `config.py`.
  Decided by: agent.
- I2. `KEY_FORMAT` accepts `re_` plus at least 16 characters, the shape the log redaction hides, so every accepted key is redactable.
  Decided by: agent.
- I3. `MailService` takes its timeout as an argument (default 5.0 s) so tests use a short one. Decided by: agent.
- I4. The e2e check of the web toast is skipped against a server the script did not start (`DEVHUB_E2E_MAIL=stub` only for its own stack): another server may have mail off or real. Decided by: agent.

- I5. After the `reviewer` subagent (2026-12-21): `MailService` runs the provider call in its own 4-thread pool, not the default executor
  that sign-in hashing and file reads share; its `enabled` property and the early `off` return in `_mail` are removed, so `send` alone
  decides `off`. Decided by: agent.
- I6. `create_app` configures logging before `build_context`, so the warning of a wrong mail (or storage) setting reaches the JSON log with
  the setting name (`test_mail_setting_warning.py`). Decided by: agent.
- I7. The first start of `scripts/dev/start.ps1` and `scripts/stg/start.ps1` keeps mail off: their sample data runs `e2e.py --url`, which
  invites made-up `@example.com` addresses and would spend the real quota and the new domain's reputation. dev skips loading `.env`; stg
  sets `DEVHUB_MAIL_PROVIDER` to one space (an empty value would remove the variable and `.env` would win). Decided by: agent.
- I8. The invite form disables its inputs and reads "Inviting…" while the request runs (the mockup's `sending` state); the toast is raised
  from a promise (`mutateAsync().then`), not from `mutate`'s callbacks, so it survives leaving the page within the 5 s. Decided by: agent.
- I9. A press on a toast is not "outside" a dialog (`Dialog.tsx`), and the toast's close button stops its click: removing the toast detaches
  it before Radix's outside-press handler runs, which closed the New link dialog and lost the only copy of the link (found by a test). The
  S13 walk closes a failure toast over that dialog in a real browser. Decided by: agent.
- I10. `service_url_ok` refuses an unreadable port; `mail_checks.py` resolves relative imports and refuses other HTTP and SMTP clients outside
  `infra/mail_*.py`. Accepted as is: the toast region has both `aria-live` and item roles (a double announcement is possible; the live region
  is what keeps an open dialog from hiding it) and no pause on hover. Decided by: agent.
- I11. The DevHub brand in the e-mail, before T12 (owner, 2026-12-21: the template still had the old format, icon and branding; ADR 0024,
  `mockups/010-brand-presentation/HANDOFF.md` scope B). The handoff and mockup round 5 showed the name without the mark, saying the Baton
  would need an image; it is drawn with table cells instead, so no image is loaded, and Outlook on Windows gets the name alone
  (conditional comment). Files: `server/app/modules/invitations/mail_brand.py`, `server/app/modules/invitations/mail_content.py`,
  `server/tests/unit/test_invitation_mail_brand.py`, `scripts/e2e_support/mail_stub.py`, `scripts/e2e_support/scenarios_mail.py`,
  `.env.example`, `deploy/CLAUDE.md`. Not seen in a real mail client yet: T12 does it. Decided by: agent.

## 4. For a later plan
- Plan 009: password reset and account verification (a token table, pages) — each is a message builder plus `ctx.mail.send`.
- A second provider (Gmail through SMTP) and the fallback chain (D1 table).
- Delivery and bounce tracking (Resend webhooks, or polling `GET /emails/{id}` for `last_event`).
- A record of sent mail, a limit or an outbox, only when a use case needs one.
