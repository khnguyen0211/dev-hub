# 0007. Every server module with tables has a repository; layer rules are enforced by checks

- Status: Accepted
- Date: 2026-12-17
- Decided by: owner ("tôi thấy nhận xét và đề suất sửa đổi hoàn toàn hợp lý, chuẩn hóa lại tầng repository
  và đừng quên test lại"), on the agent's proposal.

## Context

Plan 001's tech design (D2.1) gave every module the same files: `domain.py`, `models.py`, `repository.py`,
`service.py`, `schemas.py`. Only `files` got a repository. In `identity`, `projects`, `builds`, `runs` and
`activity` the services ran statements themselves (about 100 calls), and `api/routes/system.py` ran SQL in an
adapter. Nothing caught it: the rule was written in the design, `docs/architecture.md` and
`.claude/rules/server.md`, but no check enforced it, ticked tasks were not compared with the files they
named, and the reviewer looked at each diff, not at the code against the design. Two services were close to
the 300-line limit.

## Decision

- A module with tables (`models.py`) has `repository.py` and `service.py`. The repository runs every
  statement and builds every row; it takes a project id already checked by `ProjectsService.require` (or a
  workspace id) and never authorizes.
- The service owns the use case: authorization, domain rules, calls to repositories, ports and other
  modules' services, and the transaction (`session.commit()`, `session.rollback()`). It imports nothing from
  SQLAlchemy except session types. Inserts that may race go through `app.infra.db.write_or_conflict` (the
  writes and the commit), a commit that may hit a constraint through `commit_or_conflict`; both take the
  expected SQLSTATEs (default: unique violation), log the violation and raise any other one. The service
  calls them instead of catching `IntegrityError`.
- A module never imports another module's `models` or `repository`. Adapters (`api/`, `mcp/`) import no
  model, no repository and no SQLAlchemy, except the database error mapping in `api/errors.py`; the
  readiness probe goes through `Services.ping()` (`app.infra.db.ping`).
- These rules are machine-checked by `scripts/checks/architecture_checks.py` (run by `python scripts/check.py`,
  tested in `scripts/checks/tests/`). A done plan task whose files do not exist fails
  `scripts/checks/plan_checks.py` unless the change is recorded.

## Consequences

- One place per query, so a service is readable as a use case and testable with a fake repository; new
  modules copy one pattern and the check tells them when they do not.
- More files per module, and a little indirection for one-line queries. Accepted for consistency.
- A rule that only lives in words is now a smell: a structural rule in a tech design names the check that
  enforces it (plan template D2).
