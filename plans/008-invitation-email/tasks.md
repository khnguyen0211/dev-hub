# Plan 008: Invitations sent by e-mail through Resend — Tasks

## 0. Conventions and stop points
Work on `develop` (ADR 0016); `git checkout develop` first. One `/checkpoint` per task group (G1 T1–T2, G2 T3–T5, G3
T6–T8, G4 T9–T10, G5 T11–T12, G6 T13). Run `python scripts/check.py` after every task; `--full` and `python scripts/e2e.py`
(`DEVHUB_HTTP_PORT=8090`) before a group closes. A bug found gets a failing test first. Never weaken a test.

Stop points (stop and ask the owner):
- Before T14: production is switched on by the owner (Resend account, DNS, API key, `.env`); the agent never sees the key.
- If the e-mail service answers in a way D5.4 or D10.10 did not expect (during `email check` or AC-9): stop, report the
  status and error `name` only, never the key or a body with a link.
- Any need to change an existing field, status code or tool of a contract (rule 6), to add a dependency (D10.2), or to
  change what a log line may hold.
- The migration is the owner's to approve if it needs more than creating `email_messages` and its indexes.

## 1. Tasks

| # | Task | Files | Design | Check | Status | Evidence |
|---|---|---|---|---|---|---|
| T1 | Checks first: e-mail boundary check (R1, R2), module edges (R4), pure files (R3), each with a seeded-violation test; register in `check.py` | `scripts/checks/email_checks.py`, `scripts/checks/tests/test_email_checks.py`, `scripts/checks/dependency_checks.py`, `scripts/checks/single_place_checks.py`, `scripts/checks/code_checks.py` | D2 | `python scripts/check.py` (the new checks pass on today's code, fail on the seeded cases) | [ ] | |
| T2 | Redaction of the key: `re_` pattern in the log filter, with its unit test | `server/app/infra/logging.py`, `server/tests/unit/test_logging_redaction.py` | D6 R5 | `uv run pytest tests/unit/test_logging_redaction.py` | [ ] | |
| T3 | Port, settings and config reading: `OutgoingEmail`, `SentEmail`, `EmailSendError`, `EmailSender` in `ports.py`; five settings; `email_config.py` (wrong value → field, off); `.env.example` section; `compose.yaml` passes the five variables | `server/app/shared/ports.py`, `server/app/config.py`, `server/app/modules/email/__init__.py`, `server/app/modules/email/email_config.py`, `.env.example`, `compose.yaml`, `server/tests/unit/test_email_settings.py` | D2, D8 | unit tests; `docker compose config` shows the variables | [ ] | |
| T4 | Domain and catalog: `reason_of`, `day_start`, `limit_reached`, reason texts; `email_not_sent`, `email_limit_reached` | `server/app/modules/email/domain.py`, `server/app/modules/email/problems.py`, `server/tests/unit/test_email_domain.py`, `server/tests/unit/test_problem_catalogs.py` | D5.4 | unit tests incl. the table of statuses | [ ] | |
| T5 | Adapter `ResendSender` and its in-process stub; tests of every answer, the headers (`User-Agent`, `Idempotency-Key`, `Authorization`), timeout, closed port, malformed JSON | `server/app/infra/email_resend.py`, `server/tests/integration/email_support.py`, `server/tests/integration/test_email_resend_adapter.py` | D2, D5.2, D10.2, D10.10 | `uv run pytest tests/integration/test_email_resend_adapter.py` | [ ] | |
| T6 | Table and module: migration 0006, model, repository (`attempts_today`, `add`, `latest`), schemas, registry; `EmailService` (enabled, send, latest, check) with the 8 s timeout; wiring in `build_context` and `Services.email` | `server/migrations/versions/0006_email_messages.py`, `server/app/modules/email/models.py`, `server/app/modules/email/repository.py`, `server/app/modules/email/schemas.py`, `server/app/modules/email/service.py`, `server/app/infra/models_registry.py`, `server/app/main.py`, `server/app/services.py`, `server/tests/integration/test_migration_0006.py` | D2, D3, D5.2 | migration up and down test; `uv run mypy app`; service tests with the stub (sent, each failure, limited, off, database failure on record) | [ ] | |
| T7 | The message: `build_invitation_email` (text, HTML, subject) with its tests | `server/app/modules/invitations/email_content.py`, `server/tests/unit/test_invitation_email_content.py` | D5.3 | unit tests (escaping, lengths, both languages, link twice, dates) | [ ] | |
| T8 | Invitations use it: `send_email` input, `email` outcome in answers, `NewLinkIn`, list status of the current link only, activity entries, `email_enabled` in meta; snapshots regenerated; log-scan test | `server/app/modules/invitations/service.py`, `server/app/modules/invitations/schemas.py`, `server/app/api/routes/invitations.py`, `server/app/api/routes/system.py`, `server/tests/integration/test_invitation_email.py`, `contracts/openapi.json`, `contracts/mcp-tools.json` | D4, D5.1, D5.5, D5.6, D5.8 | `uv run pytest tests/integration` ; `python scripts/check.py` (snapshots; `mcp-tools.json` unchanged) | [ ] | |
| T9 | `email check` command | `server/app/cli.py`, `server/tests/integration/test_email_cli.py` | D5.7 | test with the stub: PASS exit 0; wrong key FAIL exit 1; key never printed | [ ] | |
| T10 | Web: option and note, result blocks, "E-mail sent" column and chip, dialog outcome, EN and VI, styles from the mockup, generated client | `web/src/api/api-types.ts`, `web/src/api/types.ts`, `web/src/api/use-invitations.ts`, `web/src/features/projects/invite-form.tsx`, `web/src/features/projects/pending-invitations.tsx`, `web/src/features/projects/email-outcome.tsx`, `web/src/features/projects/email-status-chip.tsx`, `web/src/styles/invite-email.css`, `web/src/styles/main.css`, `web/src/features/projects/invite-form.test.tsx`, `web/src/features/projects/pending-invitations.test.tsx` | D5.8 | `npm run gen:api`, `npm run typecheck`, `npm run lint`, `npm test` | [ ] | |
| T11 | e2e: the stub in the server container, S19, the S13 browser walk; screenshots of the seven states against the mockup | `scripts/e2e_support/resend_stub.py`, `scripts/e2e_support/scenarios_email.py`, `scripts/e2e.py`, `web/e2e/s13-users.spec.ts` | D9 | `python scripts/e2e.py` green; screenshots looked at, console clean | [ ] | |
| T12 | Docs: ADR 0022 status, architecture (module, table, port, data leaves the server), security (two rows), glossary (outcome), roadmap (Phase 2 line), `server/CLAUDE.md` and `web/CLAUDE.md` maps, runbook "E-mail (Resend)" in `deploy/CLAUDE.md` | `docs/decisions/0022-send-invitation-e-mails-through-resend-after-the-commit.md`, `docs/architecture.md`, `docs/security.md`, `docs/glossary.md`, `docs/roadmap.md`, `server/CLAUDE.md`, `web/CLAUDE.md`, `deploy/CLAUDE.md` | D2, D6, D8 | `python scripts/check.py` | [ ] | |
| T13 | Verify and review: `check.py --full`, `e2e.py`, `reviewer` subagent on the diff (migration, contract, security); fix or list findings; `/checkpoint`, `git merge --ff-only develop` into `main` (ADR 0021), report | `plans/008-invitation-email/tasks.md` | D9 | all green; findings dealt with | [ ] | |
| T14 | Production (owner): runbook steps, `email check --to delivered@resend.dev`, own mailbox in two clients, one invitation to a real person; set the plan `Done` | `deploy/CLAUDE.md` | D8, D11 | AC-9 | [ ] | |

## 2. Verification
- Agent: AC-1 to AC-8 (commands in T13). Show the commands and results in each task's Evidence cell.
- Owner (T14, AC-9): follow the runbook; the agent guides each step and reads only what the owner pastes (no key).
- Mockup parity (AC-5): open the web screens in the seven states next to `mockups/008-invitation-email/round-1/` in light
  and dark, EN and VI, and compare.

## 3. Decided during implementation
> Choices the plan did not settle: what, why, `Decided by: agent`. Listed in the report for the owner.

## 4. For a later plan
- Plan 009: password reset (needs a token table, two pages and the same port, guard and outcome).
- Delivered and bounced states: Resend webhooks (a public endpoint with signature check) or polling `GET /emails/{id}`
  for `last_event`.
- An outbox with retries for mail nobody waits for (run failures, notifications).
- Purging `email_messages` by age if the owner asks (requirements §9.2).
