**Status:** In progress — approved 2026-12-17 — owner: "Duyệt plan, triển khai đi, đừng quên review, bám sát plan, rồi test & verify cẩn thận"; builds ADR 0011

# Plan 003: Users, project roles, invitations and device sign-in — Requirements

Phase 1 (MVP, `docs/vision.md`), before the first deploy. Terms follow `docs/glossary.md`: **user**, **role**
(`owner` / `member` of a project), **invitation**, **device**, **agent**. ADR 0011 records the decision; this plan
builds it. Plans 001 and 002 made machines the subject of roles and tokens (ADR 0006, superseded); this plan removes
machines from the server, the web, the plugin and the contracts.

## 1. Request
Owner, 2026-12-17:
> "tôi ko muốn setup gì trước bằng powershell cả. khi claude connect -> mở một page cho nhập token, nhập đúng ->
> authen thành công, rồi sử dụng app, ko có chuyện setup powershell env trước."

> "chuẩn hóa khái niệm, ko dùng machine để phân quyền & role nữa mà dùng user. 1 projects có nhiều users. token &
> api cũng đi theo user. còn machine thì có thể xem như một khái niệm phụ, detail information, machine mà user đó
> sử dụng. tương tự role owner, member trong project cũng phải apply cho user. NOT machine. khi tạo 1 project,
> người đang login, trực tiếp tạo project, chính là owner. và có thể MỜI người khác, thông qua cách nhập email của
> user khác … khi vừa login có thể thấy được lời mời, và có thể approve / reject … đây cũng là tiền đề cho phần
> TEAM, và cách quản lý api, role của user. nên làm cho chuẩn chỉnh"

> "1. member là owner là role của user đối với project. 2. sử dụng lại user cho phần này, ko đẻ ra thêm khái niệm
> account ko cần thiết … nên gộp lại và dùng 1 đối tượng user thôi"

Owner answers: connect page "Đăng nhập + chọn máy"; sign-up "Chỉ qua lời mời"; invitation delivery "Copy link mời";
roles "owner / member"; timing "Trước lần deploy đầu"; mockup "OK, mockup looks good"; §9 items 1–7 "ok đồng ý 7 yêu
cầu".

## 2. Goals
1. A **user** is the only subject of roles, tokens and access checks. A **device** is a named computer of one user,
   a label on that user's tokens and on activity, with no rights of its own.
2. A user holds one **role** per project, `owner` or `member`. Whoever creates a project is its owner; a project
   always keeps an owner.
3. A project owner invites an e-mail; the invited user accepts or declines after signing in; a new person creates
   the user from the invitation link. There is no other sign-up.
4. Claude Code connects with no environment variable: `claude mcp add` once, `/mcp` → the browser opens dev-hub's
   connect page → sign in, name the device, Allow. The `devhub` CLI signs in the same way (`devhub login`).
5. Each user sees and revokes their own devices.
6. No machine identity is left in the server, the web, the plugin, the contracts or the harness texts.

## 3. Users and scenarios
Sample users: An Tran (`an@example.com`, admin, created by `create-owner`), Binh Le (`binh@example.com`), Chi Pham
(`chi@example.com`, not a user yet). Devices: `dev-pc` (An), `test-rig-1` (Binh).

- **S1 Create and own.** An signs in, creates `sample-project` and is its owner. Binh, signed in, does not see it.
- **S2 Invite a user.** An opens the project's Users panel, types `binh@example.com`, role member, Invite; dev-hub
  answers with the invitation and its link. Binh signs in: the Invitations page opens; Binh accepts and the project
  opens. Declining leaves Binh without access, and the invitation leaves An's pending list.
- **S3 Join from the link.** An invites `chi@example.com` and sends Chi the copied link. Chi opens it, sets a display
  name and a password, and is signed in as a member of `sample-project`.
- **S4 Connect Claude Code.** On `dev-pc` An runs `claude mcp add --transport http --scope user dev-hub
  https://hub.example.com/mcp`, then `/mcp` → dev-hub → Authenticate. The browser opens `/connect`; An signs in if
  needed, names the device `dev-pc`, presses Allow and returns to Claude Code; the MCP tools work with An's projects
  and roles.
- **S5 Connect the CLI.** An's agent runs `devhub login https://hub.example.com`; the same page opens; An picks the
  existing device `dev-pc` and allows; `devhub push` works without any token in the environment.
- **S6 Revoke a device.** Binh revokes `test-rig-1` under My devices; its next MCP or CLI call is refused; its files
  and runs stay, credited to `Binh Le @ test-rig-1`.
- **S7 Roles.** An makes Binh an owner; Binh removes An; An loses access. The last owner cannot leave, be removed or
  become a member.
- **S8 Withdraw and expire.** An withdraws Chi's pending invitation; Chi's link then shows "no longer valid". A link
  older than 7 days shows the same.
- **S9 Agents act with their user's role.** Through MCP or the CLI an agent reads, pushes files, publishes builds and
  pushes runs with its user's role; it cannot invite, change roles, remove users, delete a project, revoke a device,
  accept an invitation or approve a connect request (web session only).

## 4. Functional requirements
- **FR-1 (S1)** Every signed-in user may create a project and becomes its owner. A user sees only projects in which
  they hold a role; every project read and write checks the role (no bypass for the admin).
- **FR-2 (S2, S3)** A project owner creates an invitation for one e-mail and one role; the answer carries
  `<public_url>/join/<token>`, shown once. Refused with a reason: the e-mail already has a role in the project
  (`already_in_project`); a pending invitation exists for that project and e-mail (`invitation_pending`, the owner
  takes a new link for it instead).
- **FR-3 (S2)** After sign-in, the web asks for the user's pending invitations and opens `/invitations` when there
  is one; the rail shows their count. Accept gives the role of the invitation; Decline closes it. Both only for the
  invitation's own e-mail.
- **FR-4 (S3)** `/join/<token>` shows the project, the inviter, the e-mail and the role. For an e-mail with no user,
  one form (display name, password ≥ 12 characters) creates the user, accepts and starts a web session. For an
  e-mail with a user it asks to sign in. An expired, withdrawn, used or unknown link shows "no longer valid". A
  visitor signed in as another e-mail is told to sign out first.
- **FR-5 (S8)** A project owner lists the pending invitations, withdraws one, or takes a new link (the old link stops
  working; expiry 7 days from the new link).
- **FR-6 (S7)** A project owner changes a user's role or removes a user; any user leaves a project. The last owner
  cannot be removed, demoted or leave (`last_owner`).
- **FR-7 (S4, S5)** dev-hub is the OAuth 2.1 authorization server of its MCP endpoint (MCP authorization spec):
  protected-resource and authorization-server metadata, dynamic client registration for loopback redirect URIs,
  authorization code with PKCE S256, rotating refresh tokens, revocation. The authorize step shows `/connect`, where
  the signed-in user names the device (new, or one of their own) and allows or denies.
- **FR-8 (S4, S5, S9)** A device token acts as its user with that user's roles on REST and MCP. Activity, files,
  builds and runs record user and device; labels read `Display Name @ device`.
- **FR-9 (S6)** `/devices` lists the signed-in user's devices (name, clients, connected at, last used, last project,
  expiry) and revokes one; revoking ends every token of that device at once.
- **FR-10 (S9)** Web-session-only actions (inviting, withdrawing, new link, changing roles, removing users, leaving,
  deleting a project, accepting or declining an invitation, approving or denying a connect request, revoking a
  device) refuse a device token with `forbidden` and a message saying so.
- **FR-11 (S5)** The CLI signs in with `devhub login <url>`, keeps its tokens in the user's credentials file,
  renews them by itself, and has `devhub logout` and `devhub whoami`. `DEVHUB_TOKEN` and `DEVHUB_URL` are no longer
  read.
- **FR-12** Machines go away: `/api/v1/machines*`, `create-machine`, the Machines panel, the machine tag, the
  workspace role. `create-owner` creates the first user as admin.
- **FR-13** Only the admin sees the storage status (`GET /api/v1/storage`).

## 5. Non-functional requirements
- **Security** (owner-approved §9): tokens 256-bit, stored as SHA-256, shown once; access token 1 hour; refresh token
  rotates on every use and expires 30 days after its issue (renewed while used); a reused refresh token revokes its
  grant, except one reuse within 60 seconds of its rotation (§9.8); authorization code 2 minutes, single use; connect request 10
  minutes, single decision; redirect URIs on the loopback interface only; invitation link 256-bit, hashed, bound to
  one e-mail, 7 days; registration, authorize and join rate limited per address; no token, code, link or request id
  in logs.
- **Contracts:** one breaking change of REST, MCP auth and MCP texts before the first deploy: server 0.2.0, plugin
  0.2.0, `min_plugin_version` 0.2.0 (ADR 0011). MCP tool names and inputs stay.
- **Data:** the migration keeps projects, files, builds and runs; every existing user becomes owner of every existing
  project and admin; machine tokens and the "pulled by" history are dropped (owner-approved).
- **Performance:** one indexed lookup per token check; `last_used_at` written at most once a minute per device.
- **Compatibility:** Claude Code with HTTP MCP and OAuth on Windows, macOS, Linux; the CLI stays standard-library
  Python.

## 6. Out of scope
- E-mail sending, password reset, changing a user's e-mail, deactivating users, a users screen for the admin: phase 2.
- Teams of users: phase 2. Personal API keys, per-device scopes: phase 3.
- Client ID Metadata Documents and the claude.ai web connector (https redirect URIs): a later plan (tech design D11).
- Activity page filters by user and device beyond the new `who` filter (mockup U8).

## 7. Mockup
Approved round: `mockups/003-users-and-agent-sign-in/round-1/` (owner, 2026-12-17). Screens: `login.html`,
`invitations.html`, `members.html` (built as the project's **Users** panel), `join.html`, `connect.html`,
`devices.html`. Differences, with reasons in the tech design: the panel title "Members" and counts "3 people" read
"Users" and "3 users" (glossary); the device name is prefilled from the user's devices or the client's registration,
because a browser cannot read the computer's name (D5.4); "Copy link" on a pending invitation is "New link", since
only the hash of a link is kept (D10.6); the devices table shows the client's own name, not an operating system.

## 8. Acceptance criteria
- **AC-1 (S1, FR-1)** A user without a role in a project gets `not_found` on every route and MCP tool of that project;
  a member gets exactly the member rights. Integration tests per route and tool; e2e.
- **AC-2 (S2, S3, S8, FR-2…FR-6)** Invite, accept, decline, join, withdraw, new link, expiry, last owner and every
  refusal reason pass as integration tests and in the e2e browser walk.
- **AC-3 (S4, FR-7)** OAuth conformance against the server in the process: metadata, registration (a body like Claude
  Code's, with and without `token_endpoint_auth_method`, with and without `scope`), authorize → `/connect` → allow →
  code → token → MCP call → refresh → reuse → revoke, and the refusals of D6.
- **AC-4 (S4)** Manual, owner: on a real machine `claude mcp add` + `/mcp` connects Claude Code to the local stack and
  `list_projects` answers; screenshots of the connect page.
- **AC-5 (S5, FR-11)** e2e: two users with one device each run the plan 001 scenarios through `devhub login` and MCP,
  with no token in any environment variable.
- **AC-6 (S6, S9, FR-9, FR-10)** A revoked device is refused on its next REST and MCP call; every web-session-only
  route refuses a device token. Integration tests.
- **AC-7 (FR-12)** The word "machine" appears in `server/app`, `web/src`, the plugin, `contracts/` and the harness
  texts only where the allow-list of the naming check gives a reason (a computer as a place). `python scripts/check.py`.
- **AC-8** `python scripts/check.py --full` and `python scripts/e2e.py --down` green; scenario evals pass; the
  `reviewer` subagent finds nothing open; every page checked in a browser in light and dark with a clean console.

## 9. Decisions of the owner
Answered 2026-12-17, "ok đồng ý 7 yêu cầu":
1. Lifetimes: invitation link 7 days; access token 1 hour; refresh token 30 days without use; code 2 minutes.
2. The CLI keeps its tokens in `%APPDATA%\dev-hub\credentials.json` (Windows) or `~/.config/dev-hub/credentials.json`
   (others), readable only by the user; this replaces "the token is never written to disk" in `clients/CLAUDE.md`.
3. The migration drops machine tokens (machines connect again); projects, files, builds and runs stay.
4. Dynamic client registration open to anyone, loopback redirect URIs only.
5. Whoever holds an invitation link is trusted to own its e-mail (no e-mail is sent yet).
6. Contract break and version 0.2.0 on server and plugin.
7. Headless machines cannot complete the browser sign-in for now; personal API keys in phase 3.

Answered by the owner, 2026-12-17: "Grace 60 s (Recommended)":

8. **Refresh grace window** (security). Two Claude Code windows on one device can refresh with the same token at the
   same moment; strict reuse detection then revokes the device and asks to sign in again. Options: (a) strict, the
   OAuth 2.1 default; (b) the previous refresh token works once more within 60 seconds of its rotation, which the
   OAuth security best-practice document allows. Recommendation: (b). **Chosen: (b).**
