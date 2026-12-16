# 0004. Model a project as context snapshots, builds and test runs, bound to folders

- Status: Accepted, partly superseded by 0005 (context kind)
- Date: 2026-12-17
- Decided by: owner, on the agent's proposal ("bạn nói rất hay và hoàn toàn hợp lý")
- Supersedes: 0003 (its scope stays; its three fixed shelves and its global active project are replaced)

## Context

ADR 0003 scoped the MVP as shared project files on three shelves (knowledge, harness, logs) with one project
active for all machines. Reviewing mockup round 4 the owner asked how a file is classified and where a build
(.msi, .exe) goes. Review found five faults:

1. The agent named the shelf on push; the server could not check it.
2. Three shelves were fixed from one scenario; builds had no place.
3. Agents read only the newest knowledge, so an agent explaining build rc4 could read knowledge written for a
   later build and explain wrongly.
4. A global active project lets an agent in another repository push into the wrong project, and a switch
   on the web moves agents in the middle of a task.
5. Workspace and project were used as one word.

## Decision

- **One server is one team's workspace.** No workspace table in the MVP. The **project** is the context
  boundary: every record belongs to exactly one project.
- A project holds three kinds of record, defined in code by how the data behaves:
  - **Context snapshot**: knowledge and harness pushed together by the dev machine, replaced as a whole,
    numbered (v1, v2…), and recorded with the git commit it was taken from.
  - **Build**: immutable binary files (.msi, .exe, .zip) with a version, SHA-256 per file, the git commit and
    the context snapshot current when it was published.
  - **Test run**: files pushed by the test machine for one run (logs, environment, screenshots), append-only,
    linked to the build it tested; a run without a build is allowed (device-only checks).
- The **tool decides the kind**, not a shelf string: separate tools push context, publish a build and push a
  run. File patterns only warn or refuse obvious mistakes (an .exe pushed as context).
- An agent reads context **as of the build** a run tested, so explanations match the build under test.
- **A folder is bound to a project** by a file committed in it (the repository on the dev machine, the bench
  folder on the test machine). There is no global active project; the web shows projects, it does not switch
  agents. Mechanism (project-scoped MCP configuration in Claude Code) to verify in plan 001.
- Agents join through the Claude connector and are listed per machine with the folder and project they are
  bound to; no machine is added by hand. OAuth support to verify in plan 001.
- Readiness ("no context yet, so the test machine cannot explain") is a checklist on the overview, not a
  required/optional schema per project.
- Limits proposed by the agent, accepted with the model, revisited in plan 001: build file up to 2 GB with
  resumable chunked upload; keep the 10 newest builds per project plus pinned ones; runs 90 days; context
  snapshots kept. The server never executes a build; the plugin verifies the SHA-256 after a pull.
- The plugin ships a skill that extracts context into a fixed structure, each file stating its source commit.

## Consequences

- Classification is never guessed; tools and records carry the meaning, and links (run → build → context)
  answer "which knowledge applies to this log" without a person.
- Large binary uploads, storage and retention become part of the MVP (disk on the VPS, chunked upload).
- New kinds of record need code and an ADR; projects cannot invent kinds. Accepted for safety.
- MCP tools are shaped by intent (push context, publish build, push run, read, search, pull); names are
  drafted in plan 001 as contracts.

## Alternatives considered

- Shelves defined per project with file patterns and required/optional flags: patterns overlap (a .json can be
  a log or knowledge) and "required" has no moment when it holds; rejected for fixed kinds plus a checklist.
- Global active project switched on the web: mixes context when another repository is open; rejected for
  folder binding.
- Builds kept outside dev-hub with only a link: leaves the main dev-to-test loop half outside; rejected.
