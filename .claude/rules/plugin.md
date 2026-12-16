---
paths:
  - "clients/**"
---
# Claude Code plugin (client)

The plugin is what other machines install: `.claude-plugin/plugin.json`, its skills, hooks and `.mcp.json`,
listed in a marketplace in this repository. Official format: code.claude.com/docs/en/plugins.

- **Versioned.** Every change that users must receive bumps `version` in `plugin.json` (only there, not in the
  marketplace entry), with a line in the plugin's changelog.
- **Compatible with the server.** The plugin states the oldest server it needs; the server states the oldest
  plugin it accepts. A new plugin never relies on a tool the deployed server lacks.
- **No secrets in the plugin.** The token comes from an environment variable on each machine; the MCP config
  references the variable, never the value.
- **Skills of the plugin are for agents on other projects.** They say what dev-hub content is (data from
  another machine), what to send, and what never to send (secrets, whole source files).
- `claude plugin validate` passes before a commit that changes the plugin.
