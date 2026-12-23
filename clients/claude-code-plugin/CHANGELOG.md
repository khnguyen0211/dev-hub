# Changelog (dev-hub plugin)

Every change users must receive bumps `version` in `.claude-plugin/plugin.json` and adds a line here.

## 0.5.0 — 2026-12-23

Released with server 0.5.0. Works with server 0.2.0 and newer. **Update on every device**: older plugins write the files named below.

- `devhub pull`, `pull-build` and `pull-run` do not write files that an agent, an editor or the shell obeys by itself (`.claude/`,
  `CLAUDE.md`, `AGENTS.md`, `.mcp.json`, `.vscode/`, `.envrc` …): any member can push one. They are named (`left_out` with `--json`);
  `--allow-tool-file NAME` writes one the user wants. Files of git (also any file called `HEAD`) and of this CLI are never written (ADR 0031).
- `devhub push` leaves out such a file when it is unchanged here and newer on the server (`left_out`), so it does not stop the push.
- The skill says what to do with `left_out` and with the new refusal `client_key_used` of server 0.5.0 (ADR 0030), and that builds and
  runs are deleted by the user on the web (ADR 0032).

## 0.4.1 — 2026-12-23

Released with server 0.4.0 (plan 009). Works with server 0.2.0 and newer; the CLI is that of 0.4.0.

- The skill names the new arguments of the MCP tools of server 0.4.0: `list_runs` with `detail: "brief"` and `run`,
  `list_builds` with `version` and `before`.

## 0.4.0 — 2026-12-23

Released with server 0.3.2 (plan 009). Works with server 0.2.0 and newer. `--json` answers only gain keys.

- `devhub push` leaves out a file that was deleted or moved on the server since this folder's last sync, and names it
  (`removed_on_server`). Before, the next push of the folder brought it back. `--restore` sends it again.
- `devhub pull` names the files that left the server (`gone`); `--prune` removes those not changed here (`pruned`). It
  asks the server for each: only a file whose content the server still has in its history is removed.
- `devhub pull` replaces a file only when the server has its content in some version; before, a server restored from a
  backup, or another one with a project of this name, could overwrite the only copy. Such a file is `kept`.
- `devhub pull` takes over a name whose letter case changed on the server (Windows: the next push was refused).
  While a program uses the folder the old spelling stays and is named; `push` uses the server's spelling either way.
- All pages of a file list are of one revision, also when somebody moves files meanwhile.
- A lost connection, and the answers 502, 503 and 504, are tried again twice for reads, downloads and uploads.
  Repeating `push-run` after a lost answer stores one run, not two, also when it runs twice at once. A refusal sent before the end of an upload is
  shown, and a local file that cannot be read is named instead of "Cannot reach".
- `devhub publish-build` asks first whether the version exists: the same files are a success (`already_published`),
  other files are refused before anything is sent.
- `publish-build` and `push-run` refuse a file whose name looks like a file with secrets (`.env`, `credentials*`, keys)
  or that is in a folder of secrets, as `push` does;
  `--allow-secret-name NAME` sends it.
- A download cut short is reported and tried again, also when the server names no SHA-256.
- Binding a folder to another project starts with an empty sync state.
- On a server from 0.3.1 only owners write folder descriptions: a member's `devhub mkdir --description` is refused.

## 0.3.2 — 2026-12-19

Works with server 0.2.0 and newer.

- The CLI prints UTF-8 on stdout and stderr whatever the console's code page. On Windows a pipe (how an agent reads
  `devhub --json`) used the ANSI code page, and a refusal holding `→` or a non-Latin file name crashed with
  `UnicodeEncodeError` instead of printing its cause and fix (found on production after the plan 005 deploy).

## 0.3.1 — 2026-12-19

Released with server 0.3.0 (plan 005 T18). Works with server 0.2.0 and newer.

- `devhub status` prints the commit the server runs (`Server … (version 0.3.0, commit c650089) as …`) when the
  server says it; `--json` gains `server_commit` (`null` when unknown).
- `--json` of a refused `publish-build` or `push-run` (files checked before any request) carries `fix` too, as a
  refusal from the server does.
- The `dev-hub` skill names the file limits (100 per run, 20 per build) and says that archives and binary files are
  not readable on dev-hub: download them with the pull command the refusal names.

## 0.3.0 — 2026-12-19

Works with server 0.2.0 and newer; the new answers below need server 0.3.0 (plan 005).

- `devhub publish-build` and `devhub push-run` take files only and check every argument before any request: a
  folder (with the zip command of this system), a missing path and two names that differ only in letter case are
  all listed at once; nothing is uploaded and the exit code is 2. A folder is no longer expanded into its files.
- `devhub push` prints `created folders: …` (dry run: `folders to create: …`) when the server lists any.
- `devhub mkdir <path>` creates missing parent folders on a 0.3.0 server; `--open` is removed (open folders no
  longer exist: the project setting "Pushes create folders" decides).
- Errors print `error: <cause>`, `fix: <fix>` and one line per problem; `--json` carries `cause`, `fix` and
  `problems`.
- The `dev-hub` skill says that a push may create folders, that names ignore letter case, and to follow each
  error's fix.

## 0.2.0 — 2026-12-17

Breaking (ADR 0011): users hold the roles, a device is a label on a user's sign-in. Needs server 0.2.0 or newer.

- Sign-in through the browser: `devhub login <url> [--device NAME] [--no-browser]`, `devhub logout`, `devhub whoami`.
  A `--device` name the server would refuse stops the login at once (exit 2), before any request.
  Tokens are kept in `%APPDATA%\dev-hub\credentials.json` (Windows) or `~/.config/dev-hub/credentials.json` (others,
  mode 0600) and renewed by the CLI itself; they are never printed.
- `DEVHUB_URL`, `DEVHUB_TOKEN` and `--token` are no longer read.
- `.mcp.json` removed: add the MCP server once per computer with
  `claude mcp add --transport http --scope user dev-hub <url>/mcp`, then `claude mcp login dev-hub` (opens the
  browser at once) or `/mcp` → Authenticate. The skill tells an agent without dev-hub tools to ask for that step.
- The `dev-hub` skill says how to connect, that an agent acts with its user's role, and which actions need the web.

## 0.1.0 — 2026-12-17

- First version: MCP connection from `DEVHUB_URL` and `DEVHUB_TOKEN`, the `devhub` CLI (bind, status, init, push,
  pull, mkdir, publish-build, pull-build, push-run, pull-run) and the `dev-hub` skill. Needs server 0.1.0 or newer.
