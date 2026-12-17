# 0011. Users hold roles in projects; devices sign in through the browser

- Status: Accepted (built by plan 003)
- Date: 2026-12-17
- Decided by: owner ("ko dùng machine để phân quyền & role nữa mà dùng user … machine chỉ là thông tin bổ sung";
  "khi claude connect -> mở một page … ko có chuyện setup powershell env trước"; "member là owner là role của user
  đối với project"; "dùng lại user … ko đẻ ra thêm khái niệm account"; answers: "Chỉ qua lời mời", "Copy link mời",
  "Đăng nhập + chọn máy", "owner / member", "Trước lần deploy đầu", "đồng ý 7 yêu cầu")
- Supersedes: 0006 (machine tokens, owner-only web sign-in, `DEVHUB_TOKEN`); 0005 in part (the bullet "Members are
  machines"; the owner and member rights of 0005 stay, now held by users). 0010 stays: "the owner person" reads
  "a user who is owner of the project, signed in on the web".

## Context
Plans 001 and 002 made machines the subject of roles and tokens: the owner created a machine, copied its token and
set `DEVHUB_TOKEN` on it. The owner called this wrong from the start: people hold rights, a machine is where a person
works. A second person (a tester, a teammate) had no way in except a machine the owner made. Connecting Claude Code
needed environment variables. Nothing is deployed yet, so the change costs no production data.

## Decision
- **One object, `user`** (e-mail, display name, password; table `users`). No account, people or person concept.
- **Roles are per project**: `owner` or `member` of that project (`project_members.user_id`, `role`). Whoever
  creates a project is its owner; a project keeps at least one owner. No workspace-wide role.
- **Invitations**: an owner invites an e-mail with a role; the invited user accepts or declines after signing in;
  a new person creates the user from the invitation link (no other sign-up). The link is copied by the owner; no
  e-mail is sent yet.
- **Devices** are named computers of a user, labels on that user's tokens and on activity, without rights.
- **Agents sign in through the browser**: dev-hub is the OAuth 2.1 authorization server of its MCP endpoint;
  `claude mcp add` then `/mcp` opens `/connect`, where the signed-in user names the device and allows. The plugin
  CLI uses the same flow (`devhub login`). Device tokens expire and are revocable per device.
- **Web-only actions**: inviting, changing roles, removing users, deleting a project and revoking devices need a
  web session, never a device token.
- **Admin**: the user created by `create-owner` is the server admin (`is_admin`), for server-wide views only.
- The REST and MCP contracts break once, before the first deploy: server and plugin 0.2.0.

## Consequences
- No environment variable on any machine; one `claude mcp add` per machine.
- A second user joins by invitation with only the rights of the role given.
- Phase 2 (Team) starts from real users and roles instead of adding them on top of machines.
- Existing machine tokens stop working; dev and staging connect again. Projects, files, builds and runs stay.

## Alternatives considered
- Keep machines and add users on top (the plan 001 path): two subjects of rights, every check written twice.
- Static personal tokens pasted into a page: still a secret to copy and set; rejected by the owner.
- An external identity provider (Keycloak, Ory): a second service on a small VPS for one server's users.
