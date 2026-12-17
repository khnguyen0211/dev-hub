# Changelog (dev-hub plugin)

Every change users must receive bumps `version` in `.claude-plugin/plugin.json` and adds a line here.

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
