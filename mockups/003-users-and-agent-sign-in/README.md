# Mockups for plan 003: users, project invitations, agent sign-in

> **Terms (owner, 2026-12-17, after approval):** this round was drawn before `docs/glossary.md`. Where it says
> person, people, account or members, the build uses **user**, **users of a project** (panel "Users", counts "3
> users") and **role** (`owner` / `member`); the pages themselves are kept as approved. Plan 003 requirements §7.


## Request
Owner, 2026-12-17: "chuẩn hóa khái niệm, ko dùng machine để phân quyền & role nữa mà dùng user. 1 projects có
nhiều users. token & api cũng đi theo user. còn machine thì có thể xem như một khái niệm phụ, detail information
… khi tạo 1 project, người đang login, trực tiếp tạo project, chính là owner. và có thể MỜI người khác, thông qua
cách nhập email … khi vừa login có thể thấy được lời mời, và có thể approve / reject"; and "khi claude connect ->
mở một page cho nhập token … ko có chuyện setup powershell env trước".

Decided by the owner (2026-12-17): sign-up only through an invitation; the invite is a copyable link (no e-mail
service yet); roles owner / member per user; the connect page signs the person in and names the device; the
contracts break before the first deploy.

## Round 1 (status: Approved)

Owner, 2026-12-17: "OK , mockup looks good". Plan: `plans/003-users-and-agent-sign-in/`.

Entry: `round-1/index.html`. Same design system as the approved rounds 4 and 5 of plan 001 (`assets/app.css`,
`assets/login.css` unchanged copies); `assets/users.css` adds what this round needs; `assets/app.js` is the
round 5 script with the rail of the user model.

### Concept
- **Metaphor:** a person carries a badge into several rooms. The person (user) holds the rights; each machine
  where that person runs Claude Code is a device that carries the person's badge, never rights of its own.
- **Signature element: the `who @ where` chip.** Everywhere an action is shown (members, activity, devices,
  connect) it reads as `[AT] an.tran @ dev-pc`: the person in ink, the device in the machine colour after an
  `@`. It replaces the machine-only tag `▪ dev-pc` and says at once who did it and from where.
- **Connect page signature:** the round 5 relay reduced to two nodes, *this device* → *dev-hub*, with the
  badge (`who @ where`) travelling along the wire once the person allows it.
- Palette, type, density and radius are round 4/5: paper and graphite, IBM Plex Sans / Mono / Condensed labels,
  2 px radius, hairlines, ink buttons; machine colours (dev teal, test orange) now colour devices only.
- Avoided: avatars with photos, gradient "welcome" banners, onboarding carousels, a separate admin console.

### Screens and states

| Screen | Purpose | Scenario | States |
|---|---|---|---|
| `login.html` | Sign in as a person | Any user signs in | normal · wrong password · from an invite (`?invite`) |
| `invitations.html` | Invitations waiting for me, right after sign-in | Binh signs in and sees An's invitation to `sample-project` | two invitations · accepted (toast, project opens) · declined · none · invitation withdrawn |
| `members.html` | Project members are people; invite by e-mail | An (owner) invites `chi@example.com` as member | members + pending · invite sent (link to copy) · already a member · last owner cannot leave · member's view (read only) |
| `join.html` | Create an account from an invite link | Chi, new, opens the link | new account · has an account (sign in to accept) · link expired or withdrawn · signed in as another e-mail |
| `connect.html` | Claude Code asks to connect (MCP OAuth) | `claude mcp add dev-hub https://hub.example.com/mcp`, `/mcp` → browser opens | signed in → name the device, Allow · not signed in · allowed (back to Claude Code) · denied · unknown request |
| `devices.html` | My devices and tokens | Binh revokes the laptop he lost | devices · revoke confirm · none yet (how to connect) |

### Decisions this round makes
| # | Decision | Open for the owner? |
|---|---|---|
| U1 | The rail's machine chip becomes the person (`me`), with an **Invitations** count and **My devices**; the project picker shows *your* role in each project | — |
| U2 | Invitations open as a page after sign-in when any are waiting; later they stay reachable from the rail with a count | Yes: a page vs only a banner on Overview |
| U3 | An invitation is for one e-mail, one project, one role; it expires after 7 days; the owner can copy its link again or withdraw it | Yes: 7 days |
| U4 | Joining creates the account **and** accepts the invitation in one step; the e-mail is fixed by the invitation | — |
| U5 | The connect page asks only for a device name (prefilled from the client, e.g. `dev-pc`); the device acts **as the person**, with the person's roles; no per-device scopes in this plan | Yes: per-device read-only option later |
| U6 | A device token expires after 30 days without use and is renewed silently while used (OAuth refresh); revoking a device ends its access at once | Yes: 30 days |
| U7 | Machines disappear as a page and a member type; "Machines and tokens" becomes **My devices** (each person sees only their own) | — |
| U8 | Activity and members read `who @ where` | — |

### Checked
Every screen and state at 1280, 1440 and 1920 px, light and dark, plus Vietnamese at 1440: no horizontal
scroll, no broken asset, no script error (Playwright on a local static server). Screenshots: `round-1/screenshots/`.
Fixed during the check: member e-mails moved under the name (the table overflowed at 1280 px), device tags
spaced, the connect badge always visible, the rail of a person with no project yet reads "No project yet".

### Not in this round
Activity with `who @ where` (U8) is described, not drawn; the rail's MVP items stay visible for a person with no
project (the plan decides whether they are hidden). No screen for the server owner (who creates the first user):
proposed in the plan as the existing `create-owner` command, unchanged.
