# Security

dev-hub runs on a rented VPS reachable from the internet and stores customer evidence (logs, screenshots,
test results of client projects). Treat every part as exposed.

## Data classes

| Class | Examples | Rules |
|---|---|---|
| Secret | Agent tokens, database password, TLS keys, session keys | Never in git, logs, fixtures, screenshots or answers. Tokens stored only as hashes. Shown once at creation |
| Confidential | Customer logs, evidence, briefs, code excerpts | Only to authenticated members of the workspace; encrypted in transit; retention per workspace |
| Internal | Workspace names, machine names, metadata | Authenticated users only |
| Public | Health endpoint answer | No details about versions or internals |

## Threats and baseline controls

| Threat | Control |
|---|---|
| Stolen or leaked agent token | Per-machine tokens with scopes and expiry, revocable in the web UI, hashed at rest, last-used shown |
| Prompt injection through stored content (a log or note tells the reading agent to do something) | Content returned to agents is wrapped with its origin and marked as data; tools never execute stored text; the client plugin and the harness rule say so |
| Internet scanning of the VPS | Only the reverse proxy is exposed (443, 80 for redirect); database and app ports stay on the internal network; TLS everywhere |
| Oversized or malicious upload | Size limits per artifact and per workspace, content type checked, files stored outside the web root under generated names, never executed |
| Data leak across workspaces | Every query scoped by workspace in the application service; tests prove a member of A cannot read B |
| Secrets in logs | Log filters, no request bodies at info level, tests that scan logs for token patterns |
| Supply chain | Pinned versions, lock files, new runtime dependency needs the owner |
| Confidential files in a remote bucket (ADR 0008) | Private bucket, no public access or public dev URL; TLS to the endpoint (plain http refused except a test server on 127.0.0.1); object keys carry no file or project names; a token scoped to the one bucket ("Object Read & Write"); keys only in the environment, never logged or returned (a test scans logs and answers for them); nothing is deleted remotely; every restored file is checked against its SHA-256 before it is served |

## Rules for agents working on this repository

- `.env` files and anything under `secrets/` are never read or printed (deny rules + guard hook).
  Configuration examples live in `.env.example` with placeholder values.
- Production is reached only by the owner, or with the owner's approval in the prompt (the guard asks for
  `ssh`, `scp`, `rsync` to a remote, `docker -H`, `docker context`, production compose files).
- Local data commands (`docker compose down -v`, `docker volume rm`, `DROP`, `TRUNCATE`, deleting `data/`)
  are not asked: local dev and test data is disposable (owner, 2026-12-17). Production data is protected by
  the production rule above and by the backup step in `.claude/rules/deploy.md`.
- Sample data only in tests, fixtures, mockups and docs: `@example.com` emails, `sample-project`, fake tokens
  that cannot be mistaken for real ones.
- Security-relevant changes (auth, tokens, uploads, access checks, migrations) always get the `reviewer`
  subagent before the step closes.
