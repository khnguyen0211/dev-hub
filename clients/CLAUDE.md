# clients/

What runs on the users' computers (their devices). Today one client: the Claude Code plugin.

## `claude-code-plugin/`

Installed with `/plugin marketplace add <this repository>` then `/plugin install dev-hub@dev-hub`; the
marketplace file is `.claude-plugin/marketplace.json` at the repository root.

| Path | What |
|---|---|
| `.claude-plugin/plugin.json` | Name, version (bump with `CHANGELOG.md` on every release) |
| (no `.mcp.json`) | A self-hosted address cannot ship in a shared plugin: each user runs `claude mcp add --transport http --scope user dev-hub <url>/mcp` once and signs in with `/mcp` (plan 003 D10.11) |
| `skills/dev-hub/SKILL.md` | When and how an agent uses the tools and the CLI |
| `bin/devhub`, `bin/devhub.cmd` | CLI launchers (POSIX, Windows) for `python -m devhub_cli` |
| `devhub_cli/` | The CLI, standard library only: `auth.py` (`login`, `logout`, `whoami`, OAuth with PKCE, token renewal; `--device` checked against the server's name rule before any request), `credentials.py` (the credentials file, atomic writes, renewal lock), `loopback.py` (the `127.0.0.1` callback listener), `config.py` (`.dev-hub.json` binding, sync state, address check), `http.py` (client, `ApiError` with cause, fix and problems, refresh-and-retry on 401, two more tries after a lost connection or 502, 503, 504 for requests that may be repeated), `listing.py` (local tree, ignores, secret-looking names), `push_plan.py` (what a push does with each file, files that left the server), `names.py` (`name_key`), `remote_tree.py` (all pages of one revision), `command_pull.py` (pull and `--prune`), `multipart.py` (the streamed body of an upload), `pending_keys.py` (the key of an upload whose answer was lost, one file each in `pending/` next to the credentials), `build_exists.py` (is this version published already), `commands_files.py` (bind, status, init, push, mkdir), `commands_builds_runs.py` (publish-build, pull-build, push-run, pull-run), `record_files.py` (the files of a build or run checked before any request: files only, present, no secret-looking name, no letter-case clash), `output.py` (`--json`) |
| `tests/` | Unit tests: `python -m unittest discover -s tests` (run by `python scripts/check.py`) |

## Rules of this folder

- Tokens come from `devhub login` only and live in the user's credentials file (`%APPDATA%\dev-hub\credentials.json`,
  `$XDG_CONFIG_HOME/dev-hub/credentials.json`, mode 0600; owner, plan 003 §9.2). They are never printed, logged, put in
  an error or written anywhere else; `Credentials` hides them from `repr`. Environment variables are not read.
- A path that comes from the server is data: pulled files are written only inside the target folder, and every
  download is checked against its SHA-256 before it replaces anything.
- A file that an agent, an editor or the shell obeys by itself is written only when the user names it, one of git never
  (`tool_files.py`, ADR 0031). Every command that writes files from the server goes through `ToolFiles`.
- Binding (`.dev-hub.json`, shareable) and sync state (`.dev-hub/state.json`, local to this copy) stay separate.
- The CLI talks to the REST API only; agents use MCP for reading and the CLI for bulk file transfer.
- The server announces `min_plugin_version` (0.2.0) and, from 0.3.0, the `commit` it runs in `/api/v1/meta`;
  `devhub status` prints both, the CLI does not check the minimum yet. The plugin keeps its own version
  (`plugin.json`, `devhub_cli/__init__.py`, 0.5.0 with server 0.5.0): every change users must receive bumps it and
  adds a `CHANGELOG.md` line.
- `publish-build` and `push-run` check every argument before any request (`record_files.py`: a folder, a missing
  path, a secret-looking name, a case clash): exit 2, nothing uploaded, `--json` carries `cause`, `fix` and `problems`.
- Only a request that may be carried out twice is tried again: reads, and uploads with a `client_key`. `Client.post` is
  sent once.
- A file on the user's disk is deleted only by `pull --prune`, only when the server's history of that path ends in
  a deletion and holds exactly this content (`push_plan.left_server`). The sync state alone is no proof: it may tell of
  another server, a project made again or a server restored from a backup. On Windows two spellings are one file.
  For the same reason `pull` replaces a file only when that history holds its content (`server_had`).
- Python 3.10 is the oldest version promised; CI runs the plugin tests on it (`check.yml`).
- The CLI prints UTF-8 on stdout and stderr whatever the code page (`main._utf8_streams`, plugin 0.3.2): an agent on
  Windows reads it through a pipe, whose default is the ANSI code page. e2e never sets `PYTHONIOENCODING`.
- `claude plugin validate clients/claude-code-plugin` passes before a commit that changes the plugin.
