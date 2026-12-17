# clients/

What runs on developers' and testers' machines. Today one client: the Claude Code plugin.

## `claude-code-plugin/`

Installed with `/plugin marketplace add <this repository>` then `/plugin install dev-hub@dev-hub`; the
marketplace file is `.claude-plugin/marketplace.json` at the repository root.

| Path | What |
|---|---|
| `.claude-plugin/plugin.json` | Name, version (bump with `CHANGELOG.md` on every release) |
| `.mcp.json` | MCP server `${DEVHUB_URL}/mcp` with `Authorization: Bearer ${DEVHUB_TOKEN}`: both come from the machine's environment, never from a file in the repository |
| `skills/dev-hub/SKILL.md` | When and how an agent uses the tools and the CLI |
| `bin/devhub`, `bin/devhub.cmd` | CLI launchers (POSIX, Windows) for `python -m devhub_cli` |
| `devhub_cli/` | The CLI, standard library only: `config.py` (env + `.dev-hub.json` binding), `http.py` (client, errors), `listing.py` (local tree, ignores), `commands_files.py` (bind, status, init, push, pull, mkdir), `commands_builds_runs.py` (publish-build, pull-build, push-run, pull-run), `output.py` (`--json`) |
| `tests/` | Unit tests: `python -m unittest discover -s tests` (run by `python scripts/check.py`) |

## Rules of this folder

- The token comes from `DEVHUB_TOKEN` (or `--token`, discouraged); it is never written to disk, printed or put
  in an error.
- A path that comes from the server is data: pulled files are written only inside the target folder, and every
  download is checked against its SHA-256 before it replaces anything.
- Binding (`.dev-hub.json`, shareable) and sync state (`.dev-hub/state.json`, machine-local) stay separate.
- The CLI talks to the REST API only; agents use MCP for reading and the CLI for bulk file transfer.
- The server announces `min_plugin_version` in `/api/v1/meta`; the CLI does not check it yet (plan 001 ships
  0.1.0 on both sides).
