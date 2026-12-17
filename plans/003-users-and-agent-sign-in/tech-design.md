# Plan 003: Users, project invitations and agent sign-in — Tech design

Read with `requirements.md`. Every section D<n> is covered by tasks in `tasks.md`. Supersedes ADR 0006 and the
"members are machines" part of ADR 0005 through ADR 0011 (written in T1).

## D1. Overview

```
 browser (person)                          dev-hub server (one FastAPI process)                     Postgres
 ───────────────                           ──────────────────────────────────────                   ────────
 /login /invitations /join/<t>   ──REST──▶ api/routes: system (login, me), people (me/invitations,   users, sessions,
 /projects (members) /devices              me/devices, join), members (members, invitations),        devices,
 /connect?request=<id>                     connect (connect requests: show, allow, deny)             project_members(user),
                                                     │                                                invitations,
 Claude Code ──/mcp (Bearer dha_…)──┐                ▼                                                oauth_clients,
   discovery, /register, /authorize │      modules: identity (users, sessions, devices)               oauth_requests,
   /token, /revoke  ────────────────┼────▶          invitations (new)                                 oauth_codes,
 devhub CLI ──REST (Bearer dha_…)───┘               oauth (new: clients, requests, codes, grants,     oauth_grants,
   devhub login: same OAuth flow                           tokens)                                    oauth_tokens
                                                    projects (members are users)
                                           mcp/oauth_provider.py: the SDK's authorization-server
                                           protocol, a thin adapter over modules/oauth
```

- One identity: `UserActor` (user + the device the call came from, or none for a web session) replaces
  `OwnerUser` and `MachineActor` in every service.
- dev-hub becomes the OAuth authorization server of its own MCP endpoint with the MCP Python SDK already in use
  (`mcp==2.3.0`: `OAuthAuthorizationServerProvider`, `create_auth_routes`, metadata, registration, token and
  revocation handlers). No new runtime dependency.
- The `/authorize` step hands over to the web page `/connect`: the person signs in there with the normal session,
  names the device and allows; the page then sends the browser to the client's loopback redirect URI.
- The CLI uses the same flow (`devhub login`), so there is one way to obtain a device token.

## D2. Architecture and modules

| Module / file | Owns | Calls |
|---|---|---|
| `app/shared/actor.py` | `UserActor(user_id, workspace_id, name, email, is_admin, device_id: UUID \| None, device_name: str \| None)`; `label` = `"An Tran @ dev-pc"` or `"An Tran"`; `via_device` property | — |
| `app/modules/identity/` | users, web sessions, devices: login, logout, `actor_from_session`, `create_user` (from join and `create-owner`), devices of a user (`ensure_device`, `list_devices`, `revoke_device`, `touch_device`), `user_by_email` | activity |
| `app/modules/invitations/` (new) | invitations: create, list for a project, list mine, accept, decline, withdraw, new link, `preview_by_token`, `join` | projects (`require`, `add_member`), identity (`create_user`, `user_by_email`, `start_session`), activity |
| `app/modules/oauth/` (new) | OAuth clients, authorization requests, codes, device grants and tokens: `register_client`, `start_authorization`, `connect_view`, `allow`, `deny`, `exchange_code`, `exchange_refresh`, `revoke`, `actor_from_access_token` | identity (`ensure_device`, devices state, users), projects (`list_visible` for the connect page) |
| `app/modules/projects/` | membership by user: `require` by user, `create` adds the creator as owner, `members`, `set_role`, `remove_member` with the last-owner rule, `add_member` (used by invitations) | identity (users by ids), activity |
| `app/mcp/oauth_provider.py` (new) | `DevHubOAuthProvider`: implements the SDK protocol by calling `OAuthService`; maps app errors to `RegistrationError`, `AuthorizeError`, `TokenError` | services |
| `app/mcp/server.py` | `MCPServer(auth_server_provider=DevHubOAuthProvider(ctx), auth=AuthSettings(...))`; `current_user()` builds the `UserActor` from the verified token's claims | — |
| `app/api/deps.py` | `current_actor`: `Bearer dha_…` → `services.oauth.actor_from_access_token`; session cookie → `services.identity.actor_from_session`; anything else → `unauthenticated` | — |
| `app/api/routes/people.py` (new) | `/api/v1/me/invitations*`, `/api/v1/me/devices*`, `/api/v1/join/{token}*` | invitations, identity |
| `app/api/routes/members.py` (new) | `/api/v1/projects/{project}/members*`, `/api/v1/projects/{project}/invitations*` (moved out of `projects.py`, which keeps projects and folders) | projects, invitations |
| `app/api/routes/connect.py` (new) | `/api/v1/connect/{request_id}*` | oauth |
| `app/api/routes/system.py` | health, ready, meta, login, logout, me, storage; machines routes removed | identity |

Rules and their enforcement:
- Each new module has `models.py`, `repository.py`, `service.py`, `schemas.py`, `domain.py`; no module imports
  another's `models` or `repository`; adapters import no models. **Enforced by:** the existing
  `scripts/checks/architecture_checks.py` (it scans every module folder; no change needed).
- Web-only actions refuse a device: one function `require_web_session(actor)` in `app/shared/actor.py`, called
  first by every such service method. **Enforced by:** `server/tests/integration/test_web_only_actions.py`, which
  calls each web-only REST route with a device token and expects `forbidden` (the list of routes is in the test
  and a route inventory assertion fails when a route under `members`, `people` (devices) or `DELETE /projects/*`
  is added without being in the list).
- No machine is left (AC-7). **Enforced by:** a new check `scripts/checks/naming_checks.py`
  (`check_no_machine_identity`): the words `machine_id`, `MachineActor`, `OwnerUser`, `machine_tokens`,
  `DEVHUB_TOKEN`, `create-machine` fail in `server/app/`, `web/src/` (except the generated `api-types.ts`, which
  follows the contract), `clients/claude-code-plugin/` and `contracts/`; migrations, docs, plans and mockups are
  not scanned. Test: `scripts/checks/tests/test_naming_checks.py`. Added in T2, before the code it governs.
- Files under 300 lines (rule 11): `projects/service.py` (249 today) loses the machine code and gains the
  member rules; if it passes 280 lines the member use cases move to `projects/members.py` (same module, a second
  service class `MembersService`). **Enforced by:** the existing file-size check of `scripts/check.py`.

## D3. Data model

Migration `server/migrations/versions/0004_users_devices_invitations.py` (one migration, upgrade and downgrade;
downgrade restores the tables empty of machines and refuses when any device grant exists: data dropped by the
upgrade cannot come back).

New and changed tables:

| Table | Columns (type, constraint) | Indexes |
|---|---|---|
| `users` (changed) | + `is_admin boolean not null default false` | unique `email` (exists) |
| `devices` (new) | `id uuid pk`, `user_id uuid not null fk users on delete cascade`, `name text not null` (rule `MACHINE_NAME`, renamed `DEVICE_NAME`), `created_at`, `last_used_at timestamptz null`, `revoked_at timestamptz null` | unique (`user_id`, `name`) where `revoked_at is null` |
| `project_members` (changed) | key (`project_id`, `user_id uuid fk users on delete cascade`), `role` check owner/member, `added_at`; `machine_id` dropped | index `user_id` |
| `invitations` (new) | `id uuid pk`, `project_id fk projects on delete cascade`, `email text not null` (lowercase), `role text check owner/member`, `invited_by uuid fk users on delete set null`, `invited_by_name text not null`, `token_hash char(64) not null unique`, `state text check pending/accepted/declined/withdrawn`, `created_at`, `link_created_at`, `expires_at`, `decided_at null` | unique (`project_id`, `email`) where `state = 'pending'`; index `email` where `state = 'pending'` |
| `oauth_clients` (new) | `client_id text pk` (`dhc_` + 22 url-safe chars), `client_name text not null` (≤ 200), `redirect_uris text[] not null`, `metadata jsonb not null` (the registration as given, validated), `created_at`, `last_used_at null` | — |
| `oauth_requests` (new) | `id_hash char(64) pk` (the `/connect?request=` id is 32 url-safe random bytes, stored hashed), `client_id fk oauth_clients on delete cascade`, `redirect_uri text`, `redirect_uri_explicit boolean`, `code_challenge text`, `state text null`, `scopes text[]`, `resource text null`, `created_at`, `expires_at` (+10 min), `decided_at null` | index `expires_at` |
| `oauth_grants` (new) | `id uuid pk`, `device_id fk devices on delete cascade`, `client_id fk oauth_clients on delete cascade`, `user_id fk users on delete cascade`, `created_at`, `last_used_at null`, `revoked_at null` | unique (`device_id`, `client_id`) where `revoked_at is null` |
| `oauth_codes` (new) | `code_hash char(64) pk`, `grant_id fk oauth_grants on delete cascade`, `redirect_uri text`, `redirect_uri_explicit boolean`, `code_challenge text`, `scopes text[]`, `resource text null`, `expires_at` (+2 min), `used_at null` | — |
| `oauth_tokens` (new) | `token_hash char(64) pk`, `prefix char(8)`, `grant_id fk oauth_grants on delete cascade`, `kind text check access/refresh`, `scopes text[]`, `resource text null`, `created_at`, `expires_at`, `used_at null` (refresh: set when rotated), `revoked_at null` | index `grant_id` |
| `files`, `builds`, `runs`, `activity` (changed) | `machine_id` → `device_id uuid null fk devices on delete set null`; + `user_id uuid null fk users on delete set null` where missing (`activity` has it) | — |
| `run_pulls` (changed) | key (`run_id`, `device_id fk devices on delete cascade`) | — |
| `machines`, `machine_tokens` | dropped | — |
| `activity.kind` check | `machine` → `device`; + `members` | — |

Upgrade steps, in order: add `users.is_admin` and set it true for every existing user; create `devices`,
`invitations`, `oauth_*`; add `device_id` columns; insert one `project_members` row (`owner`) per existing user and
project, then drop `project_members.machine_id` and make (`project_id`, `user_id`) the key; drop `machine_id`
columns (existing rows keep their text labels such as `pushed_by`); empty `run_pulls` (its key was a machine; the
"pulled by" history of the dev and staging data is lost, D10.8); drop `machine_tokens`, `machines`; change the
`activity.kind` check.

Token and id formats (`app/modules/oauth/domain.py`, `app/modules/invitations/domain.py`):

| Kind | Format | Lifetime |
|---|---|---|
| access token | `dha_<8 hex>_<43 url-safe>` | 1 h |
| refresh token | `dhr_<8 hex>_<43 url-safe>` | 30 days after its issue; each use issues a new one (rolling) |
| authorization code | `dhk_<43 url-safe>` | 2 min, single use |
| connect request id | `<43 url-safe>` | 10 min, single decision |
| invitation link token | `dhi_<43 url-safe>` | 7 days after the newest link |
| client id | `dhc_<22 url-safe>` | until 30 days without use and no live grant (cleanup job) |

Every secret is stored as SHA-256 hex and compared through the hash lookup; formats are checked before any
lookup (garbage costs no query).

## D4. Contracts

All changes below are **breaking** unless marked additive. Versions: `SERVER_VERSION = "0.2.0"`,
`MIN_PLUGIN_VERSION = "0.2.0"` (`server/app/config.py`), plugin `0.2.0`. Snapshots `contracts/openapi.json` and
`contracts/mcp-tools.json` regenerated; `web/src/api/api-types.ts` regenerated.

### D4.1 REST (prefix `/api/v1`)

| Method and path | Auth | Input | Output | Errors |
|---|---|---|---|---|
| `POST /auth/login` (changed) | public, limiter | `LoginIn` | `MeOut` | `unauthenticated`, `rate_limited` |
| `GET /me` (changed) | session or device | — | `MeOut {user_id, name, email, is_admin, device: DeviceRef \| null, pending_invitations: int}` | — |
| `GET /me/invitations` (new) | session or device | — | `list[MyInvitationOut {id, project, project_people: int, invited_by: str, role, expires_at}]` (pending, not expired, for my e-mail) | — |
| `POST /me/invitations/{id}/accept` (new) | session | — | `ProjectOut` | `not_found` (not mine, not pending, expired), `forbidden` (device) |
| `POST /me/invitations/{id}/decline` (new) | session | — | 204 | as accept |
| `GET /me/devices` (new) | session or device | — | `list[DeviceOut {id, name, clients: list[str], created_at, last_used_at, expires_at, is_current}]` | — |
| `POST /me/devices/{id}/revoke` (new) | session | — | `DeviceOut` | `not_found`, `forbidden` (device) |
| `GET /join/{token}` (new) | public | — | `JoinPreviewOut {project, invited_by, email, role, expires_at, state: "open" \| "expired" \| "closed", has_account: bool}` | `not_found` (unknown or malformed token) |
| `POST /join/{token}` (new) | public, limiter | `JoinIn {display_name: 1–80, password: 12–1024}` | `MeOut` + session cookie | `not_found`, `conflict` code `has_account`, `invalid_input`, `rate_limited` |
| `POST /join/{token}/decline` (new) | public | — | 204 | `not_found` |
| `GET /projects/{p}/members` (changed) | member | — | `list[MemberOut {user_id, name, email, role, devices: list[str] (≤ 5, most recent first), last_active_at, is_you}]` | `not_found` |
| `PUT /projects/{p}/members/{user_id}` (changed) | owner, session | `MemberIn {role}` | `list[MemberOut]` | `not_found`, `forbidden`, `conflict` code `last_owner` |
| `DELETE /projects/{p}/members/{user_id}` (changed) | owner, or the user themselves (leave); session | — | `list[MemberOut]` (204 when leaving) | as above |
| `GET /projects/{p}/invitations` (new) | member | — | `list[InvitationOut {id, email, role, invited_by, created_at, expires_at}]` (pending only) | `not_found` |
| `POST /projects/{p}/invitations` (new) | owner, session | `InvitationIn {email ≤ 320, role}` | 201 `InvitationWithLink {invitation, link}` | `invalid_input` (e-mail), `conflict` codes `already_member`, `invitation_pending`, `forbidden` |
| `POST /projects/{p}/invitations/{id}/link` (new) | owner, session | — | `InvitationWithLink` (the old link stops working, expiry reset to 7 days) | `not_found`, `forbidden` |
| `DELETE /projects/{p}/invitations/{id}` (new) | owner, session | — | 204 | `not_found`, `forbidden` |
| `GET /connect/{request_id}` (new) | session | — | `ConnectViewOut {client_name, redirect_host, devices: list[str], suggested_device: str, projects: list[{name, role}], expires_at}` | `not_found` code `connect_request_invalid` (unknown, expired, decided) |
| `POST /connect/{request_id}/allow` (new) | session (CSRF header) | `ConnectAllowIn {device_name: DEVICE_NAME}` | `{redirect_to}` (loopback URI with `code`, `state`) | `connect_request_invalid`, `invalid_input` |
| `POST /connect/{request_id}/deny` (new) | session (CSRF header) | — | `{redirect_to}` (with `error=access_denied`, `state`) | `connect_request_invalid` |
| `DELETE /projects/{p}` (changed) | owner, session | as ADR 0010 | 204 | + `forbidden` for a device |
| `GET /storage` (changed) | admin | — | unchanged | `forbidden` for a non-admin |
| `/machines`, `/machines/{id}/revoke`, `/machines/{id}/rotate-token` | removed | | | |
| `ProjectOut.permissions` (changed meaning) | | | computed for the caller: a device never gets `manage_members`, `delete_project` | |

`created_by`, `pushed_by`, `published_by`, `pulled_by` stay strings and now carry `"Display Name @ device"` or
`"Display Name"`. `ActivityOut.is_machine` becomes `via_device: bool`. Errors keep the envelope of `api/errors.py`.

### D4.2 OAuth endpoints (from the SDK, served by the MCP app at the root)

`GET /.well-known/oauth-protected-resource/mcp` (resource metadata), `GET /.well-known/oauth-authorization-server`
(issuer `DEVHUB_PUBLIC_URL`, no trailing slash), `POST /register` (RFC 7591), `GET|POST /authorize`, `POST /token`
(`authorization_code`, `refresh_token`), `POST /revoke`. `AuthSettings(issuer_url=base, resource_server_url=
base + "/mcp", validate_token_resource=True, client_registration_options=ClientRegistrationOptions(enabled=True,
valid_scopes=["devhub"], default_scopes=["devhub"]), revocation_options=RevocationOptions(enabled=True),
required_scopes=["devhub"])`. Client ID Metadata Documents are not advertised.

Registration rules (`oauth/domain.py`, `validate_registration`): `token_endpoint_auth_method` must be `none`
(public client, PKCE); `grant_types` ⊆ {`authorization_code`, `refresh_token`}; every redirect URI is `http`,
host `127.0.0.1`, `localhost` or `[::1]`, any port, any path, no fragment; at most 5 redirect URIs; `client_name`
≤ 200 characters (default "MCP client"). Anything else → `RegistrationError("invalid_redirect_uri" |
"invalid_client_metadata")`. Registrations are rate limited to 20 per address per hour (`invalid_client_metadata`
with "too many registrations").

### D4.3 MCP

Tool names, inputs and outputs unchanged. Changed texts (snapshot diff reviewed as API): the server
instructions and the descriptions of `list_projects`, `list_runs`, `read_file`, `read_run_log`, `search`, `push_run`
say "person" or "device" instead of "machine"; `list_projects` describes "the projects you (the signed-in person)
belong to". Missing or bad token → 401 with `WWW-Authenticate: Bearer resource_metadata=…` (SDK), so Claude Code
starts the sign-in.

### D4.4 Plugin CLI

`devhub login <url> [--device NAME] [--no-browser]`, `devhub logout`, `devhub whoami`; `--token` and `--url`
flags and `DEVHUB_TOKEN`/`DEVHUB_URL` removed; the other commands read the server from the credentials file
(one server per user profile; `devhub login` to another URL replaces it). `.mcp.json` leaves the plugin (the MCP
server is added with `claude mcp add`, because a self-hosted URL cannot be written into a shared plugin).

## D5. Flows

### D5.1 S2 invite a person with an account
1. `POST /projects/sample-project/invitations {email: binh@…, role: member}` (An's session): `require` MANAGE_MEMBERS,
   `require_web_session`; refuse `already_member` (a member with that e-mail) and `invitation_pending`; insert with a
   new `dhi_` token, `expires_at = now + 7 d`; activity `invite` (kind `members`) "invited binh@example.com as
   member"; answer the link once.
2. Binh signs in: `POST /auth/login` → `MeOut.pending_invitations = 1` → the web routes to `/invitations`.
3. `POST /me/invitations/{id}/accept`: lock the invitation row (`FOR UPDATE`), check pending, not expired, e-mail
   equals Binh's; `projects.add_member(project, binh, member)` (refuses nothing when already a member: the
   invitation closes); state `accepted`; activity `join`. Decline: state `declined`, activity `decline`.

### D5.2 S3 join from the link
`GET /join/<token>` → preview (no session needed). `POST /join/<token>`: limiter; lock the invitation; state
`open` required; no user with that e-mail (else `has_account`); `identity.create_user(email, name, password,
is_admin=False)`; accept as in D5.1; `identity.start_session` → cookie; one transaction. A visitor with a session
of another e-mail sees the preview with `signed_in_as` from `/me` and the web shows "sign out first" (D4.1 needs no
extra field: the web compares `/me.email` with the preview's e-mail).

### D5.3 S4 Claude Code connects
1. Claude Code calls `/mcp` without a token → 401 + `WWW-Authenticate` → reads both metadata documents → `POST
   /register` with `redirect_uris: ["http://localhost:<port>/callback"]` → `client_id`.
2. Browser → `GET /authorize?client_id&redirect_uri&code_challenge&state&scope&resource` → the SDK validates the
   client and the redirect URI → `provider.authorize` → `oauth.start_authorization` stores the request → redirect to
   `<public_url>/connect?request=<id>`.
3. The web page `/connect`: no session → the sign-in form in place (same API as `/login`), then continues;
   `GET /api/v1/connect/<id>` → the view; the person types or picks a device name and presses Allow.
4. `POST /api/v1/connect/<id>/allow {device_name}`: lock the request; not expired, not decided;
   `identity.ensure_device(user, name)` (an existing live device of that user with that name is reused, else
   created); the grant for (device, client) is reused or created; a `dhk_` code stored; request decided;
   activity `connect_device` (kind `device`, no project). Answer `redirect_to` = the registered redirect URI with
   `code` and `state`; the page sets `window.location` to it.
5. Claude Code → `POST /token grant_type=authorization_code` (PKCE checked by the SDK) → `exchange_code`: code
   unused and not expired, mark used, issue access (1 h) and refresh (30 d) tokens.
6. MCP calls carry `Bearer dha_…` → `load_access_token` → `AccessToken(subject=user_id, claims={workspace_id, name,
   email, is_admin, device_id, device_name})`; `touch_device` at most once a minute.
7. After an hour `POST /token grant_type=refresh_token`: refresh token live and unused → mark used, issue a new
   pair. A refresh token already used → revoke the grant and every token of it (`TokenError invalid_grant`).

Failure paths: Deny → `redirect_to` with `error=access_denied`; an expired or decided request → the page shows
"This link cannot connect anything" (mockup state "unknown request"), no redirect; a revoked device's refresh →
`invalid_grant`, Claude Code shows the server as needing sign-in again.

### D5.4 Device name on the connect page
A browser cannot read the computer's name, so: the field is prefilled with `suggested_device` = the name in the
client's registration when it ends with ` (<name>)` and `<name>` matches `DEVICE_NAME` (the CLI registers as
`devhub CLI (dev-pc)` with the host name lowercased and cleaned), else the user's most recently used live device,
else empty with the hint "Name this computer, e.g. dev-pc". The field offers the user's devices as choices
(`<datalist>`); typing an existing name reuses that device.

### D5.5 S5 the CLI signs in
`devhub login https://hub.example.com`: GET `/.well-known/oauth-authorization-server`; reuse the stored
`client_id` for that server or `POST /register` (`client_name "devhub CLI (<host>)"`, redirect
`http://127.0.0.1:<port>/callback`); open a one-shot HTTP listener on `127.0.0.1:<free port>` for 5 minutes; open
the browser (`webbrowser.open`; `--no-browser` prints the URL); the callback checks `state`; exchange the code
with the PKCE verifier; write the credentials file (D6); print `Signed in as An Tran @ dev-pc`. Every command
sends the access token and, on 401 or within 60 s of expiry, refreshes once, writes the new pair and retries; a
failed refresh says "Run `devhub login <url>` again."

### D5.6 S6 revoke a device
`POST /me/devices/{id}/revoke` (session): the device's `revoked_at` set; every grant revoked; every token of those
grants revoked; activity `revoke_device`. The next request with any of its tokens finds a revoked grant → 401.

### D5.7 S7 roles and the last owner
`set_role` and `remove_member` take the project row lock (`ProjectsService.lock`), count owners, refuse
`last_owner` when the change leaves none. Leaving is `remove_member` by the user on themselves (no
MANAGE_MEMBERS needed, still a web session).

## D6. Security impact

| Threat (`docs/security.md`) | Control in this plan |
|---|---|
| Stolen or leaked token | Access 1 h; refresh rotates, reuse revokes the grant; device revocable in one click; tokens hashed (SHA-256), shown once (to the client only); `last_used_at` and expiry shown; token formats never logged (the log scan of `server/tests/integration/test_security.py` extends to `dha_`, `dhr_`, `dhk_`, `dhi_`) |
| Malicious client / phishing through `/authorize` | Redirect URIs only on loopback (an attacker cannot receive a code on another machine); the connect page shows the client name **and** "will send you back to localhost:<port>", asks only a signed-in person, and needs a POST with the CSRF header; the request id is single use, 10 min |
| CSRF on Allow | Session cookie `SameSite=Lax` + `X-DevHub-Request: 1` on the POST (existing guard) |
| Clickjacking of the connect page | `frame-ancestors 'none'` and `X-Frame-Options DENY` (existing Caddy headers) |
| Code interception | PKCE S256 required (SDK), code 2 min single use, bound to the redirect URI |
| Brute force | Login limiter reused for `POST /join/{token}` (same key space: per address) and registration (20 per hour); tokens 256-bit |
| Data leak across projects | Every project query goes through `require` by membership; AC-1 tests a non-member on every route and tool |
| Invitation link misuse | 256-bit, hashed, bound to one e-mail, one use, 7 days, withdrawable; a new link kills the old; the account's e-mail is the invitation's (no free sign-up). Residual risk: whoever holds the link becomes that e-mail (requirements §9.5) |
| Prompt injection through stored content | Unchanged (origin blocks); device and display names that appear in tool answers are validated (`DEVICE_NAME`, display name 1–80 printable characters) |
| Secrets on the client | CLI credentials file created with mode 0600 on POSIX (`os.open` with `O_CREAT`, 0o600) and in `%APPDATA%` on Windows (user-only by default ACL); never printed; `devhub logout` revokes the refresh token at `/revoke` and deletes the file |
| Secrets in logs | Request ids, codes and tokens never logged; the SDK's handlers log no bodies at INFO (checked by the log scan test) |

`docs/security.md` changes in T11: data classes ("Agent tokens" → "Device tokens, refresh tokens, invitation
links"), the stolen-token row (per-device, rotating, revocable) and a new row "OAuth client registration".

## D7. Failure behaviour

- Database down during `/token` or `/connect` allow: 503 from the existing handler; no half state (one
  transaction per step; a code is marked used in the same transaction that issues tokens).
- Two Allow clicks: the second finds the request decided → `connect_request_invalid`; the first redirect works.
- Two refreshes racing with the same refresh token (two Claude Code windows): the row is locked (`FOR UPDATE`);
  the second sees `used_at` and revokes the grant (reuse rule). Claude Code then asks to sign in again. Accepted:
  a 30 s grace window would weaken reuse detection; recorded in D11.
- The browser never comes back to the loopback port (closed terminal): the request expires; nothing is granted.
- The CLI's listener port is taken: it picks another free port before registering the redirect URI (the
  registration lists the exact URI; a new port means a new registration, cheap).
- Cleanup job (in the existing background supervisor, every hour): delete expired `oauth_requests`, `oauth_codes`,
  expired or revoked `oauth_tokens` older than 7 days, clients unused for 30 days without a live grant.
  Invitations are not touched: a pending invitation past `expires_at` reads as expired (computed, never stored).

## D8. Configuration and deploy

- No new environment variable. `DEVHUB_PUBLIC_URL` must be the exact public origin (issuer). Lifetimes are
  constants in `oauth/domain.py` and `invitations/domain.py` (owner decision §9.1), not settings.
- `deploy/Caddyfile`: `@backend` adds `/.well-known/oauth-protected-resource*`,
  `/.well-known/oauth-authorization-server`, `/authorize`, `/token`, `/register`, `/revoke`. `web/vite.config.ts`
  proxies the same paths in dev.
- Migration `0004` runs at container start (existing). Dev and staging: machines must connect again.
- `scripts/shared/review-common.ps1` and the staging seed: seed users (An, Binh) and project members instead of
  machines; `start-empty` creates only the admin user (as today).
- Plugin: `clients/claude-code-plugin/.mcp.json` removed, version 0.2.0, `CHANGELOG.md`; `deploy/CLAUDE.md` and
  the plugin skill explain `claude mcp add --transport http --scope user dev-hub <url>/mcp`.

## D9. Testing strategy

| Level | What | Where |
|---|---|---|
| Unit | token formats, redirect URI rules, registration validation, device-name hint, label, lifetimes, last-owner rule, invitation state machine | `server/tests/unit/test_oauth_domain.py`, `test_invitations_domain.py`, `test_actor.py` |
| Integration (Postgres) | membership access on every route (AC-1); invitations and join (AC-2); OAuth conformance with an in-process client: metadata, register, authorize, connect allow, token, MCP call, refresh, reuse, revoke, device revoke (AC-3, AC-6); web-only actions (D2); migration 0004 up from a 0003 database with machines, then down on an empty one | `server/tests/integration/test_membership_access.py`, `test_invitations.py`, `test_join.py`, `test_oauth_flow.py`, `test_devices.py`, `test_web_only_actions.py`, `test_migration_0004.py`; the existing tests move from machine tokens to the helper `tests/integration/support_auth.py` (`device_token(user, device)` runs the real flow) |
| Plugin unit | credentials file (mode, round trip, corrupt file), PKCE, loopback listener, refresh-and-retry, no token printed | `clients/claude-code-plugin/tests/test_auth.py`, `test_credentials.py` |
| Web unit | invitation and join texts, device-name hint, connect state mapping | `web/src/features/*/…test.ts(x)` |
| E2E | stack in Docker; `scripts/e2e_support/oauth_client.py` signs devices in through the HTTP API (register, authorize, session allow, token) and drives `devhub login --no-browser`; scenarios S1–S12 of plan 001 as two users with two devices; new e2e scenarios S13 invite and accept (requirements S2), S14 join from the link (S3), S15 revoke a device (S6) | `scripts/e2e.py`, `scripts/e2e_support/` |
| Browser | Playwright S11 extended: login → invitations → accept; members invite and new link; join page; connect page allow (request created through the API); devices revoke; light and dark; console clean | `web/e2e/` |
| Scenario evals | `/scenario-eval` with a device token from the helper: the plan 001 scenarios still pass with the new texts | `.claude/skills/scenario-eval` |
| Manual | AC-4 with a real Claude Code | owner |

## D10. Decisions

- **D10.1** Users hold roles; devices are labels; tokens belong to a (user, device, client) grant. Decided by:
  owner (2026-12-17).
- **D10.2** Sign-up only through an invitation link; no e-mail sending. Decided by: owner.
- **D10.3** dev-hub is its own OAuth authorization server using the MCP SDK's server-side OAuth (`mcp==2.3.0`,
  installed, checked 2026-12-17 in `server/.venv`): no external identity provider, no new dependency.
  Alternatives: an external IdP (Keycloak, Ory) — a second service to run on a small VPS; static tokens — what the
  owner rejected. Decided by: agent.
- **D10.4** Dynamic client registration for loopback redirect URIs; no Client ID Metadata Documents yet. The MCP
  draft spec deprecates DCR as of 2026-07-28 but keeps it for at least twelve months, and clients fall back to it
  when CIMD is not advertised (modelcontextprotocol.io client-registration, read 2026-12-17). CIMD needs the server
  to fetch client URLs (SSRF surface). Decided by: agent; owner confirms (§9.4).
- **D10.5** One device per (user, name); a device can hold several client grants (Claude Code and the CLI on the
  same computer show as one device with two clients). Matches the owner's "Đăng nhập + chọn máy". Decided by:
  agent.
- **D10.6** "Copy link" of the mockup becomes "New link": only the hash of a link is stored, so the link cannot be
  shown twice; a new link replaces the old one. Decided by: agent.
- **D10.7** Web-only actions (invite, roles, remove, delete project, revoke device) refuse device tokens. The
  owner's mockup approval covered the connect page that says so. Decided by: agent.
- **D10.8** Migration keeps data: every existing user owns every existing project and is admin; machine tokens
  and the `run_pulls` history are dropped. Decided by: agent; owner confirms the drop (§9.3).
- **D10.9** Server admin is a flag on the user (`is_admin`), set by `create-owner`; it gates only the storage
  status. Decided by: agent.
- **D10.10** CLI credentials in a user file (§9.2), one server per user profile. Decided by: agent; owner
  confirms.
- **D10.11** The plugin stops shipping `.mcp.json`; the MCP server is added once with `claude mcp add` (one
  command, no environment variable). Decided by: agent.
- **D10.12** Lifetimes of D3 (§9.1). Decided by: agent; owner confirms.

## D11. Risks and open points

- **Claude Code's OAuth behaviour changes** (CIMD preferred, DCR dropped, callback path). Notice: AC-4 and the
  owner's daily use; Claude Code shows "Incompatible auth server". Fallback: add CIMD (a later plan, prepared by
  keeping client validation in `oauth/domain.py`).
- **Refresh races between two windows** revoke the grant (D7). Notice: people asked to sign in again often.
  Fallback: a grace window for the previous refresh token (one rotation back, 30 s), recorded as an ADR.
- **The SDK's OAuth handlers change** in a minor release. The version is pinned; the conformance test (AC-3)
  fails on a behaviour change at upgrade time.
- **Headless test machines** (§9.7). Fallback: phase 3 personal API keys.
- **File size**: `projects/service.py` near the limit; split rule in D2.
