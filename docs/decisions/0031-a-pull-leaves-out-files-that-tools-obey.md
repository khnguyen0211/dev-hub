# 0031. A pull leaves out files that a tool obeys by itself

- Status: Accepted
- Date: 2026-12-23
- Decided by: owner ordered the fix of OP-10 (2026-12-23); the design by the agent under rule 4

## Context
Any member can push `.claude/settings.json` with a hook, a `CLAUDE.md`, `.vscode/tasks.json` or `.envrc` into a project. `devhub pull` wrote them
like every other file. In a repository folder that lets another user's text run commands or instruct the agent on the PC of
whoever pulls (OP-10), against the threat "prompt injection through stored content" of `docs/security.md`.

## Decision
`devhub pull`, `pull-build` and `pull-run` do not write such a file. They name it (`left_out` with `--json`) and go on with the rest.

- **Obeyed files** (agent and editor folders and files, hooks of git tools, the folder that `core.hooksPath` names, `.envrc`; the list is `devhub_cli/tool_files.py`), at any depth, are
  written only when the user names the file or its folder: `--allow-tool-file CLAUDE.md`. "Everything" (`.`) is refused; `--force` does not
  count. Letter case, trailing dots, invisible characters and Windows short names do not get around it.
- **Never**, also when named: `.git`, this CLI's own `.dev-hub/` and `.dev-hub.json`, and a file called `HEAD`: git takes any folder with `HEAD`,
  `config`, `objects/` and `refs/` for a repository, and its config can name a command that `git status` runs (found by the review). Where a `HEAD` is on the disk already, git's other names next to
  it (`config`, `hooks/`, `refs/` …) are refused too.
- A file here that already equals the server's is `unchanged`. A different one here is left as it is.
- `devhub push` leaves out, and names, such a file when it is unchanged here and newer on the server; otherwise the pull that skipped it would
  make every later push of the folder stale.
- The skill tells agents never to add the option on their own.

The filter is in the client: the server still stores the files, since a team may want to share them.

## Consequences
- Whoever shared a `CLAUDE.md` through a project names it from now on. Plugin 0.5.0; older plugins write the files as before, so users must update.
- The list is one of names we know. A new tool with a new file name is not on it until somebody adds it.
- Scripts and Makefiles are not on the list: they run only when somebody runs them.

## Alternatives considered
- Refuse the push on the server: takes away a wanted use, and files stored before stay.
- Only a warning: an agent reads past it, and a hook runs before anybody reads.
- Write it under another name (`CLAUDE.md.devhub`): the next push would send a second file.
