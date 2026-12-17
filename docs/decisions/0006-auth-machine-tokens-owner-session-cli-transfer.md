# 0006. Machines authenticate with tokens, the owner with a web session; files move through a CLI

- Status: Superseded by 0011
- Date: 2026-12-17
- Decided by: agent, under the owner's waiver of approvals for plan 001 ("từ giờ bạn sẽ đc auto approve
  trong quá trình viết plan, implement và test … sáng mai tôi sẽ back lại review"). The owner reviews it.

## Context

ADR 0005 makes members machines with a role per project. Agents reach dev-hub over MCP; people over the web.
ADR 0004 mentioned "the Claude connector" (OAuth). Claude Code also connects to a remote MCP server over
streamable HTTP with a static `Authorization` header taken from an environment variable. Builds reach 2 GB,
logs 500 MB: such bytes cannot travel inside MCP tool arguments, and a remote MCP server cannot read the
calling machine's disk.

## Decision

- **Machines** authenticate with a per-machine bearer token `dh_<8 hex prefix>_<43 url-safe chars>`
  (256 bits), shown once, stored as SHA-256, revocable and rotatable by the owner, `last_used_at` kept.
  The same token works for REST and MCP. A machine has a workspace role: `owner` (the owner's machines,
  may create projects) or `member`.
- **The owner** signs in to the web with email and password (scrypt hash), getting a server-side session
  in an `HttpOnly`, `SameSite=Lax` cookie; unsafe cookie requests must carry `X-DevHub-Request: 1`
  (CSRF guard). Login attempts are rate limited per client address. The first owner is created with a
  server CLI command. People other than the owner come in phase 2.
- **MCP** is served by the same process at `/mcp` (streamable HTTP, stateless, JSON responses) through
  the official SDK's `TokenVerifier`; tools are for reading, searching and small text writes.
- **Files on disk** (project files, builds, run logs) move through the plugin's CLI `devhub` (Python
  standard library only) over REST with streamed multipart uploads. The agent runs it; both paths call the
  same application services.
- OAuth (the Claude connector) is a later plan; it adds a second way to obtain the same machine identity.

## Consequences

- Each machine sets `DEVHUB_URL` and `DEVHUB_TOKEN` once; the plugin's MCP config reads them.
- Large transfers never pass through the model's context.
- Token theft is limited by revocation, hashing at rest and last-used display.

## Alternatives considered

- OAuth connector first: more moving parts (authorization server, dynamic client registration) before the
  first exchange works; deferred, not dropped.
- Binary content in MCP tool arguments (base64): blows the model's context and the request size.
- A local stdio MCP server in the plugin reading the disk: a second MCP server per machine to install and
  version; the CLI is simpler and testable with the standard library.
