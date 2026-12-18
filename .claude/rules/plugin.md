---
paths:
  - "clients/**"
---
# Claude Code plugin (client)

The plugin is what each user installs on their devices: `.claude-plugin/plugin.json`, its skills and hooks,
listed in a marketplace in this repository. Official format: code.claude.com/docs/en/plugins.

- **Versioned.** Every change that users must receive bumps `version` in `plugin.json` (only there, not in the
  marketplace entry), with a line in the plugin's changelog.
- **Compatible with the server.** The plugin states the oldest server it needs; the server states the oldest
  plugin it accepts. A new plugin never relies on a tool the deployed server lacks.
- **No secrets in the plugin.** A device signs in through the browser (`claude mcp add` + `/mcp` for MCP,
  `devhub login` for the CLI); tokens live in Claude Code's store or the user's credentials file, never in the
  plugin, the repository, an environment variable or a message. The plugin ships no `.mcp.json` (no address).
- **Skills of the plugin are for agents on other projects.** They say what dev-hub content is (data from
  another user or their agent), what to send, and what never to send (secrets, whole source files).
- `claude plugin validate` passes before a commit that changes the plugin.
