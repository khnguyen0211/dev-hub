# Security

dev-hub runs on a rented VPS reachable from the internet and stores customer evidence (logs, screenshots,
test results of client projects). Treat every part as exposed.

## Data classes

| Class | Examples | Rules |
|---|---|---|
| Secret | Device access and refresh tokens, authorization codes, invitation links, passwords, database password, TLS keys, session keys | Never in git, logs, fixtures, screenshots or answers. Tokens stored only as hashes. Shown once at creation |
| Confidential | Customer logs, evidence, briefs, code excerpts | Only to signed-in users with a role in the project; encrypted in transit. Kept until somebody deletes it: there is no automatic retention yet, and a deleted build, run or project leaves its bytes on the disk and in the bucket (ADR 0010, 0020; backlog "retention job and blob garbage collection") |
| Internal | Workspace names, user names and e-mails, device names, metadata | Authenticated users only |
| Public | `/api/health`, `/api/ready`, `/api/v1/meta` | Health answers carry no internals; `meta` names the server version and the commit, which are public with the repository |

## Threats and baseline controls

| Threat | Control |
|---|---|
| Stolen or leaked device token | Access token 1 h; refresh token rotates on every use and a reuse revokes its grant (one reuse within 60 s allowed); one-click revocation of a device under My devices; hashed at rest (SHA-256), shown once to the client; last use and expiry shown; token formats `dh[akrqi]_` redacted from logs |
| A leaked access token used to mint a long-lived grant | Approving a connect request, invitation decisions, role changes, device revocation and deleting a project, a build or a run need the web session; a device token gets `forbidden` (plan 003 D10.7) |
| Probing who is signed in | `GET /api/v1/auth/session` is public but reads only the caller's own session cookie (never a device token) and answers the same 200 with `user: null` for no cookie, an unknown one or an ended one |
| Malicious OAuth client, phishing through `/authorize` | Dynamic registration of public clients only, loopback redirect URIs only; the connect page names the client and where it returns; approval needs the signed-in user, a POST with the CSRF header and a single-use request id (10 min) |
| Code interception or replay | PKCE S256; code 2 min, single use, bound to its redirect URI; a replayed code revokes its grant |
| Invitation link misuse | 256-bit, hashed, one e-mail, one use, 7 days, withdrawable, replaced by a new link; whoever holds a link is trusted to own its e-mail (owner, plan 003 §9.5) |
| Brute force, registration spam | Rate limits per client address: login, join, register, authorize |
| Tokens on a user's computer | The CLI's credentials file is the user's only (`%APPDATA%`, or mode 0600), written atomically, never printed; `devhub logout` revokes at the server |
| Prompt injection through stored content (a log or note tells the reading agent to do something) | Content returned to agents is wrapped with its origin and marked as data; tools never execute stored text; the client plugin and the harness rule say so. A pull does not write files that an agent, an editor or the shell obeys by itself (`.claude/`, `CLAUDE.md`, `.vscode/`, `.envrc` …) unless the user names them, and never one of `.git` (ADR 0031). Build text files reach the web only as rendered text (Markdown without HTML); no MCP tool returns build file content |
| A misled agent erases evidence | Deleting a project, a build or a run needs the web session of an owner; a device token is refused (`WEB_ONLY`, ADR 0032). Deleted files stay in the history |
| One user's write answered with another user's record | A used `client_key` repeats only the same call of the same user; anything else is refused with `client_key_used` (ADR 0030) |
| Internet scanning of the VPS | Only the reverse proxy is exposed (443, 80 for redirect); database and app ports stay on the internal network; TLS everywhere |
| The landing page decides by a cookie what `/` shows (plan 011) | Only which public file is sent: the proxy looks whether the cookie is there, the server still checks the session. No form, no request to the API, no third party; `no-cache` and `Vary: Cookie` keep one answer from replacing the other |
| Oversized or malicious upload | Size limits per file (project file 100 MB, build file 2 GB, run file 500 MB) and per upload (4 GB), set in `config.py`; no limit per workspace yet. Content type checked, files stored outside the web root under generated names, never executed. Archives are never opened, listed or decompressed on the server (no zip bomb, no zip-slip, no parser of untrusted archive formats); the server reads the first 8 KB to classify a file. Build and run file names are plain (no separators), so a download never writes outside its folder; the CLI writes through `safe_target` (plan 005) |
| Overwrites on Windows clients | Names are compared by `name_key` (NFC + casefold) in folders, project files and the files of one build or run; a folder and a file never share a name; enforced in the domain and by a unique key on folders (plan 005) |
| A member reshaping a project | Turning "Pushes create folders" on or off needs `manage_structure` (owner); with it off, only owners add folders; tests run the role × setting × way matrix (plan 005). Only owners write folder descriptions, which agents follow (ADR 0026) |
| Data leak across workspaces | Every query scoped by workspace, and by the caller's role in the project, in the application service; `test_membership_access.py` calls every REST route and MCP tool as a user without a role and expects "not found" |
| A file with secrets sent by mistake | The CLI goes by the name (`.env`, keys, credentials, folders like `.ssh`): `push` leaves such a file out, `publish-build` and `push-run` refuse before sending; `--allow-secret-name NAME` sends one, only when the user said so. File contents are not scanned, by the CLI or the server (backlog) |
| Secrets in logs | Error causes and fixes carry paths and names only (ADR 0014). Log filters, no request bodies at info level, path segments after `/join/` and `/connect/` masked, tests that scan logs for token patterns |
| Supply chain | Pinned versions, lock files, new runtime dependency needs the owner |
| The mail provider's key, and an invitation link inside an e-mail (ADR 0023) | The key only in `.env` (`SecretStr`, mode 600 on the VPS), never in an answer or a log (`re_` is redacted; the mail service logs provider, status and error name only, a test scans logs for key, address and link); the runbook asks for a key with sending access for the one domain. The link is in an e-mail the provider stores (accepted by the owner, 2026-12-20): single use, one address, 7 days, tracking off at the provider so it is never rewritten. A project owner is a trusted user: the residual risk is mail sent in a loop, bounded by the provider's daily cap (100 on Resend Free) |
| Confidential files in a remote bucket (ADR 0008) | Private bucket, no public access or public dev URL; TLS to the endpoint (plain http refused except a test server on 127.0.0.1); object keys carry no file or project names; a token scoped to the one bucket ("Object Read & Write"); keys only in the environment, never logged or returned (a test scans logs and answers for them); nothing is deleted remotely; every restored file is checked against its SHA-256 before it is served |

## Rules for agents working on this repository

- `.env` files and anything under `secrets/` are never read or printed (deny rules + guard hook).
  Configuration examples live in `.env.example` with placeholder values.
- Continuous deploy (ADR 0017): the GitHub environment `production` (branch `main` only) holds an SSH key that is a
  forced command on the VPS (`restrict,command=`, `scripts/prod/ci_deploy.sh`): it can only deploy a commit already on
  `main`. Revoke it by deleting the `devhub-ci-deploy` line in `~devhub/.ssh/authorized_keys`. Actions logs are public
  (public repository): the deploy sends only status lines; the full log stays on the VPS.
- Backups (ADR 0019): daily, encrypted by restic on the VPS before they go to R2 (`<prefix>-backups/prod`); the
  password is `~/.config/devhub/backup-password` (mode 600) and a copy the owner keeps off the VPS, never in the
  repository. The forced command also answers `backup-status` (read only). A VPS takeover can delete the copy.
- GitHub repository settings (ADR 0018): the ruleset "main: no force push, no deletion" (no bypass) and Actions
  that must be pinned to a full commit SHA. The deploy failure issue carries only the commit and the run link.
- Production is reached only by the owner, or with the owner's approval in the prompt (the guard asks for
  `ssh`, `scp`, `rsync`, also after `sudo`/`env`; `docker -H`, `--context`, `--config`, `docker context use|create`;
  `DOCKER_HOST`, `DOCKER_CONTEXT`, `DOCKER_CONFIG` in the command). The production compose file run on the owner's PC
  is a local stack and is not asked. The PC keeps no remote docker context as the current one, since a plain
  `docker` command would then reach the VPS without a prompt.
- Everything local runs without a prompt; only writes, edits and deletes in an external system ask: the remote
  commands above and MCP tools whose name is a write (create, update, delete, push, merge, comment, publish …), for
  example Jira, GitLab or dev-hub itself; reads (`get`, `list`, `search`, `read` …) pass (owner, 2026-12-18:
  "chỉ block và cần approve đối với các tác vụ GHI/SỬA/XÓA các external … còn local, approve tất").
- Local data commands (`docker compose down -v`, `docker volume rm`, `DROP`, `TRUNCATE`, deleting `data/`)
  are not asked: local dev and test data is disposable (owner, 2026-12-17). Production data is protected by
  the production rule above and by the backup step in `.claude/rules/deploy.md`.
- Sample data only in tests, fixtures, mockups and docs: `@example.com` emails, `sample-project`, fake tokens
  that cannot be mistaken for real ones.
- Security-relevant changes (auth, tokens, uploads, access checks, migrations) always get the `reviewer`
  subagent before the step closes.
