**Status:** Waiting for approval — 2026-12-17 — people hold roles and tokens; invitations; Claude Code signs in through the browser (MCP OAuth)

# Plan 003: Users, project invitations and agent sign-in — Requirements

Phase 1 (MVP, `docs/vision.md`), before the first deploy. Plans 001 and 002 made **machines** the subject of
roles and tokens (ADR 0005, ADR 0006): the owner creates a machine, copies its `DEVHUB_TOKEN` and sets it as an
environment variable on that machine. The owner calls that design wrong from the start: people hold roles,
machines are only where a person works. Changing it now costs no production data, since nothing is deployed;
after the first deploy every client would have to migrate. It also lays the ground for phase 2 (Team) and
phase 3 (API keys).

## 1. Request
Owner, 2026-12-17, about the connection:
> "tôi ko muốn setup gì trước bằng powershell cả. khi claude connect -> mở một page cho nhập token, nhập đúng ->
> authen thành công, rồi sử dụng app, ko có chuyện setup powershell env trước."

Owner, 2026-12-17, about the model:
> "chuẩn hóa khái niệm, ko dùng machine để phân quyền & role nữa mà dùng user. 1 projects có nhiều users. token &
> api cũng đi theo user. còn machine thì có thể xem như một khái niệm phụ, detail information, machine mà user đó
> sử dụng. tương tự role owner, member trong project cũng phải apply cho user. NOT machine. khi tạo 1 project,
> người đang login, trực tiếp tạo project, chính là owner. và có thể MỜI người khác, thông qua cách nhập email của
> user khác. lúc này, người được mời hoàn toàn có thể thấy được project đó, tốt hơn nữa thì khi vừa login có thể
> thấy được lời mời, và có thể approve / reject. sau khi approve, thì thấy hoàn toàn project … đây cũng là tiền đề
> cho phần TEAM, và cách quản lý api, role của user. nên làm cho chuẩn chỉnh"

Owner answers, 2026-12-17: connect page "Đăng nhập + chọn máy"; sign-up "Chỉ qua lời mời"; invitation delivery
"Copy link mời"; timing "Trước lần deploy đầu"; roles "owner / member". Mockup round 1: "OK, mockup looks good".

## 2. Goals
1. A **user** (a person with an e-mail and a password) is the only subject of roles, tokens and access checks.
   A **device** is a named machine of one user, a label on that user's tokens and in the activity; it has no
   rights of its own.
2. Each project has members (users) with the role `owner` or `member`. Whoever creates a project is its owner.
3. An owner invites a person by e-mail; the invited person accepts or declines at sign-in; a new person creates
   the account from the invitation link. There is no other way to sign up.
4. Claude Code connects without any environment variable: `claude mcp add` once, `/mcp` → the browser opens a
   dev-hub page → sign in, name the device, Allow. The `devhub` CLI signs in the same way (`devhub login`).
5. Each person sees and revokes their own devices.
6. No machine token, machine page or machine role is left in the server, the web, the plugin or the contracts.

## 3. Users and scenarios
Sample people: An Tran (`an@example.com`, first user, server admin), Binh Le (`binh@example.com`), Chi Pham
(`chi@example.com`, no account yet). Machines: `dev-pc` (An), `test-rig-1` (Binh).

- **S1 Create and own.** An signs in on the web, creates `sample-project`, is its owner. Binh, signed in, does not
  see it.
- **S2 Invite a person with an account.** An opens the project's members, types `binh@example.com`, role member,
  Invite. dev-hub answers with an invitation and a link. Binh signs in: the Invitations page opens with An's
  invitation; Binh accepts and the project opens. Declining instead leaves Binh without access; An sees
  "declined".
- **S3 Invite a new person.** An invites `chi@example.com` and sends Chi the copied link through any channel.
  Chi opens it, sets a display name and a password, and is signed in as a member of `sample-project`.
- **S4 Connect Claude Code.** On `dev-pc` An runs `claude mcp add --transport http --scope user dev-hub
  https://hub.example.com/mcp`, then `/mcp` → dev-hub → Authenticate. The browser opens the dev-hub connect page;
  An is signed in (or signs in), names the device `dev-pc`, presses Allow, returns to Claude Code; the MCP tools
  work with An's projects and roles.
- **S5 Connect the CLI.** In the repository An's agent runs `devhub login https://hub.example.com`; the same page
  opens; An picks the existing device `dev-pc` and allows; `devhub push` works without `DEVHUB_TOKEN`.
- **S6 Revoke a device.** Binh revokes `test-rig-1` under My devices; the next MCP call or CLI call from it is
  refused; its files and runs stay, credited to `Binh Le @ test-rig-1`.
- **S7 Roles.** An makes Binh an owner, then Binh removes An; An loses access. The last owner of a project cannot
  leave, be removed or become a member.
- **S8 Withdraw and expire.** An withdraws Chi's pending invitation; Chi's link then shows "no longer valid". A
  link older than 7 days shows the same.
- **S9 Agents stay agents.** Through MCP or the CLI an agent reads, pushes files, publishes builds and pushes
  runs with its person's role; it cannot invite, change roles, remove people, delete a project or revoke a device
  (web only).

## 4. Functional requirements
- **FR-1 (S1)** Every signed-in user may create a project and becomes its owner (a `project_members` row). A user
  sees only projects of which they are a member; every project read and write checks membership (no workspace
  owner bypass).
- **FR-2 (S2, S3)** A project owner creates an invitation for one e-mail and one role. The answer carries a link
  `<public_url>/join/<token>`, shown once. An e-mail that is already a member is refused (`already_member`). A
  second pending invitation for the same project and e-mail is refused (`invitation_pending`), and the owner
  takes a new link for the pending one instead.
- **FR-3 (S2)** After sign-in, a user with pending invitations lands on `/invitations`; the rail shows their count.
  Accept adds the membership with the invited role; Decline closes the invitation. Both work only for the
  invitation's own e-mail.
- **FR-4 (S3)** `/join/<token>` shows the project, the inviter, the e-mail and the role. For an e-mail without an
  account, one form (display name, password of at least 12 characters) creates the user, accepts the invitation
  and starts a web session. For an e-mail with an account it asks to sign in. An expired, withdrawn, used or
  unknown link shows "no longer valid". A visitor signed in as another e-mail is told to sign out first.
- **FR-5 (S8)** An owner lists the pending invitations of the project, withdraws one, or takes a new link (the
  old link stops working). Invitations expire 7 days after the newest link.
- **FR-6 (S7)** An owner changes a member's role or removes a member; any member leaves a project. The last owner
  cannot be removed, demoted or leave (`last_owner`).
- **FR-7 (S4, S5)** dev-hub is an OAuth 2.1 authorization server for its own MCP endpoint (MCP authorization
  spec): protected-resource and authorization-server metadata, dynamic client registration for loopback
  redirect URIs, authorization code with PKCE (S256), refresh tokens, revocation. The authorize step shows the
  web page `/connect`, where the signed-in user names the device (a new name, or one of their existing devices)
  and allows or denies.
- **FR-8 (S4, S5, S9)** A device token acts as its user, with that user's roles, on REST and MCP. Activity, files,
  builds and runs record the user and the device; labels read `Display Name @ device`.
- **FR-9 (S6)** `/devices` lists the signed-in user's devices (name, clients, connected at, last used, expiry) and
  revokes one; revoking ends every token of that device at once.
- **FR-10 (S9)** Inviting, withdrawing, changing roles, removing members, deleting a project and revoking devices
  need a web session; a device token gets `forbidden` with a message that says so.
- **FR-11 (S5)** The plugin CLI signs in with `devhub login <url>` through the same connect page, stores its
  tokens in the user's credentials file, renews them by itself and has `devhub logout` and `devhub whoami`.
  `DEVHUB_TOKEN` and `DEVHUB_URL` are no longer read.
- **FR-12** Machines go away: the endpoints `/api/v1/machines*`, the `create-machine` CLI command, the Machines
  panel and the machine tag are removed. `create-owner` creates the first user (server admin).
- **FR-13** The server admin (the user made by `create-owner`) alone sees the storage status (`GET /api/v1/storage`),
  as the owner does today.

## 5. Non-functional requirements
- **Security:** follows `docs/security.md` and D6 of the tech design: tokens 256-bit, stored as SHA-256, shown
  once; access tokens live 1 hour; refresh tokens rotate on every use, expire after 30 days without use, and
  a reused refresh token revokes its device grant; authorization codes live 2 minutes and work once; redirect
  URIs only on the loopback interface; invitation tokens 256-bit, hashed, bound to one e-mail; join and client
  registration rate limited per address.
- **Contracts:** breaking change of REST and MCP auth, allowed before the first deploy (owner, "Trước lần deploy
  đầu"): server 0.2.0, plugin 0.2.0, `min_plugin_version` 0.2.0, ADR 0011. MCP tool names and inputs stay; texts
  that say "machine" change to "device" or "person".
- **Data:** the migration keeps projects, files, builds and runs: every existing user becomes owner of every
  existing project and server admin; machine tokens are dropped (dev and staging connect again).
- **Performance:** one token check per request (one indexed lookup); `last_used_at` written at most once a minute
  per device.
- **Compatibility:** Claude Code with HTTP MCP and OAuth (dynamic client registration) on Windows, macOS, Linux;
  the CLI stays standard-library Python.

## 6. Out of scope
- E-mail sending (SMTP), password reset, changing the e-mail of an account: backlog, phase 2.
- Account deletion, a user list for the admin, more than one workspace: phase 2 (Team).
- Personal API keys for headless machines and CI, per-device scopes (read only): phase 3 (Apps & API).
- Client ID Metadata Documents (the newer MCP client registration) and the claude.ai web connector (https
  redirect URIs): a later plan; D11.
- The Activity page redesign with `who @ where` beyond the new labels (described in the mockup, not drawn).

## 7. Mockup
Approved round: `mockups/003-users-and-agent-sign-in/round-1/` (owner, 2026-12-17: "OK, mockup looks good").
Screens: `login.html`, `invitations.html`, `members.html`, `join.html`, `connect.html`, `devices.html`.
Differences the design makes, with reasons in the tech design: the device name is prefilled from the user's
devices (a browser cannot read the computer's name; D5.4); "Copy link" on a pending invitation becomes "New link"
(only the hash of a link is kept; D10.6); the devices table shows the client's own name instead of an OS.

## 8. Acceptance criteria
- **AC-1 (S1, FR-1)** A user who is not a member gets `not_found` for every project route and MCP tool of that
  project; a member gets the role's rights. Integration tests per route and tool, and the e2e run.
- **AC-2 (S2, S3, S8, FR-2…FR-5)** Invite, accept, decline, join, withdraw, new link, expiry and the refusals of
  FR-2 and FR-4 pass as integration tests and as the e2e browser walk.
- **AC-3 (S4, FR-7)** The OAuth flow passes a conformance test against the server in the process (metadata,
  registration, authorize → `/connect` → allow → code → token → MCP call → refresh → revoke), including the
  refusals of D6.
- **AC-4 (S4)** Manual, owner: on a real machine, `claude mcp add` + `/mcp` connects Claude Code to the local stack
  and `list_projects` answers; screenshots of the connect page.
- **AC-5 (S5, FR-11)** e2e: two devices of two users run the plan 001 scenarios through `devhub login` and MCP,
  with no environment variable holding a token.
- **AC-6 (S6, S9, FR-9, FR-10)** A revoked device is refused on its next REST and MCP call; web-only actions refuse
  device tokens. Integration tests.
- **AC-7 (FR-12)** No `machine` route, table, column, CLI command or UI text remains, except in migrations, ADRs,
  plans and the journal (`scripts/checks` rule).
- **AC-8** `python scripts/check.py --full` and `python scripts/e2e.py --down` green; the `reviewer` subagent
  finds nothing open; every page checked in a browser in light and dark with a clean console.

## 9. Decisions waiting for the owner
1. **Lifetimes.** Invitation link 7 days; access token 1 hour; refresh token 30 days without use (renewed while
   used); authorization code 2 minutes. Recommendation: as written.
2. **Token on disk for the CLI.** `devhub login` keeps the refresh token in `%APPDATA%\dev-hub\credentials.json`
   (Windows) or `~/.config/dev-hub/credentials.json` (others), readable only by the user, as `gh` and Claude Code
   do. This replaces the rule "the token is never written to disk" of `clients/CLAUDE.md`. Alternative: the OS
   keychain, which needs a new dependency in a standard-library CLI. Recommendation: the file.
3. **Dropping machine tokens in the migration** (data drop, `server/CLAUDE.md`): existing machines must connect
   again; projects, files, builds and runs stay. Recommendation: yes.
4. **Dynamic client registration open to anyone, loopback redirect URIs only.** Registration grants nothing by
   itself; nobody gets a token without a signed-in person pressing Allow. Recommendation: yes; Client ID Metadata
   Documents in a later plan.
5. **The person behind an invitation link is trusted to own the e-mail** (no e-mail is sent, so nothing proves
   it). The owner sends the link over a channel they trust. Recommendation: accept, revisit with SMTP.
6. **Contract break and version bump** to 0.2.0 on server and plugin (rule 6). Recommendation: yes, before the
   first deploy.
7. **Headless machines** (no browser) cannot complete the browser sign-in; `devhub login --no-browser` prints the
   link to open on another computer, but the answer must reach the loopback port of the headless machine.
   Recommendation: accept for now (test machines here have a desktop); personal API keys in phase 3.
