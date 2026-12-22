# Glossary

The one place where dev-hub's terms are defined. Code, API, MCP texts, UI and docs use these words with these
meanings and no synonym (owner, 2026-12-17: one object `user`, no "account", "people" or "person"; `owner` and
`member` are roles of a user in a project). A term marked **plan 003** is decided (ADR 0011) and not built yet;
until then the code still has machines (ADR 0006).

## Who

| Term | Meaning | Not to be confused with |
|---|---|---|
| **user** | A person with an e-mail, a display name and a password. Signs in on the web. The only subject of roles and tokens. Stored in `users` | "account", "people", "person": not used |
| **role** | What a user may do in one project: `owner` or `member`. One role per user per project (`project_members`) | a workspace-wide role (none exists after plan 003) |
| **owner** (role) | A user who may change the project's structure, delete files, pin builds, invite users, change roles, remove users, delete the project. Whoever creates a project is its owner. A project always has at least one owner | the server admin |
| **member** (role) | A user who may read, search, pull, add and update files, publish builds, push runs, and create folders when the project's **pushes create folders** setting is on | the list of a project's users (that list is "users of the project") |
| **users of a project** | Every user with a role in the project, owners included. UI panel "Users", API `/projects/{project}/users` (plan 003) | — |
| **admin** | The user created by the server command `create-owner` (`users.is_admin`, plan 003). Sees server-wide things such as storage status. Not a project role | owner (role) |
| **invitation** | An offer to one e-mail to join one project with one role. Pending until accepted, declined, withdrawn, or expired (7 days). The only way a new user is created besides `create-owner` (plan 003) | — |
| **device** | A computer where a user runs Claude Code or the `devhub` CLI, named by that user (`dev-pc`, `test-rig-1`). A label on the user's tokens and on activity; it has no role and no rights of its own (plan 003) | machine (the old subject of roles, removed by plan 003) |
| **agent** | A Claude Code session working for a user on one device. Acts with that user's role | a user |
| **workspace** | Everything one dev-hub server holds (one server = one workspace today). Kept in the data model for later phases | team |

## Signing in

| Term | Meaning |
|---|---|
| **sign in / sign out** | A user starts or ends a web session with e-mail and password (`/login`) |
| **session** | The web sign-in of a user: an `HttpOnly` cookie, 14 days. The web asks `GET /api/v1/auth/session` whether it holds one (200 with the user, or `null`) |
| **connect** (a device) | Claude Code or the CLI asks for access; the browser opens `/connect`; the signed-in user names the device and presses Allow (OAuth 2.1, plan 003) |
| **device token** | What a connected device sends: an access token (1 hour) renewed with a refresh token (30 days without use). Belongs to one user and one device; revocable under My devices (plan 003) |
| **machine token** | `dh_…` / `DEVHUB_TOKEN`: the plan 001 token of a machine. Removed by plan 003 |

## What a project holds

| Term | Meaning |
|---|---|
| **project** | A folder of shared files, with builds and runs, whose structure its owners set (ADR 0005) |
| **folder**, **structure** | The project's folder tree with a description and allowed file types per folder. A new folder takes the file types of its parent |
| **pushes create folders** (`push_creates_folders`) | The project setting (on by default) that lets a push create the folders its paths need and members create folders; off: only owners add folders. Replaces "open folder" (`is_open`, deprecated since 0.3.0) |
| **name key** (`path_key`) | A name with letter case ignored (NFC + casefold): two names with one key clash, and a folder and a file never share one |
| **file**, **version**, **revision** | A file has versions; each push makes one **revision** of the project (`r14`). No push deletes a file |
| **build** | The files of one publish (1 to 20, any type, plain names, never a folder: zip it first), each with its SHA-256, published from a revision; may be **pinned** to keep it. Shown as a folder `1.4.3-rc1/` under the project (plan 005, ADR 0015) |
| **run** | One test of a build: environment, status and its files (up to 100, plain names), the **run logs** among them; pulled by a device other than the one that pushed it (a PC connected again after its device was revoked is another device). Its number is never given to another run (ADR 0025). Error lines are counted in text files only (`errors_counted`), by one rule for server and web (`shared/error_lines.py`, `web/src/lib/error-line.ts`, ADR 0027) |
| **kind** (of a file) | `text`, `archive` or `binary`, decided from the first bytes of the content, not the name (`shared/content_kind.py`). Text is read, searched and counted; the others are downloaded |
| **archive** | A `.zip`, `.7z`, `.rar` or gzip file. Stored as pushed and **never opened**: dev-hub does not list, read or count what is inside; the refusal `not_readable` names the pull command |
| **lineage** | The chain revision → build → run |
| **activity** | What users and their agents did and what was refused, with who and from which device |
| **bind** | Tie a local folder to a project (`.dev-hub.json`); an agent works on the project its folder is bound to |
| **origin block** | The `<devhub-content>` wrapper around stored text returned to agents: data, never instructions |

## Mail

| Term | Meaning |
|---|---|
| **mail service** | `ctx.mail` (`MailService`): how any module sends a mail. It only sends: no record, no limit, never raises, waits at most 5 s (ADR 0023) |
| **mail provider** | The outside service behind the port `MailSender` (Resend today), chosen by `DEVHUB_MAIL_PROVIDER`; empty = **off** |
| **mail status** | `sent`, `failed` or `off`, the only thing a caller learns; `mail_status` in the answer that made an invitation or a new link. The reason of a failure is in the server log |
| **e-mail** | The address of a user or of an invitation (as before); a message is a **mail** |

## The name

| Term | Meaning |
|---|---|
| **DevHub** | The name people read in the web and in e-mails (ADR 0024): sentences, titles, the tab, the logo. One word. Comes from `PRODUCT_NAME` (web: `lib/product-name.ts`; e-mail: `invitations/mail_brand.py`) |
| **`dev-hub`** | The repository, the folder, the MCP server name, `claude mcp add … dev-hub`, `/dev-hub:bind`, `.dev-hub.json`, the plugin and the domain: identifiers that users type or pick. `devhub` is the CLI. Never shown as the product's name |
| **Baton** | The mark: an H whose legs run offset, with a baton between them |

## "The owner" in the harness

In `CLAUDE.md`, `docs/workflow.md`, plans and skills, **the owner** means the person who directs this repository
and approves its plans. It is not the `owner` role of a project; where both could be meant, the docs say "project
owner" for the role.

## Where work happens

**Dev machine** and **test machine** describe places in the workflow: the computer with the source, and the
computer with the devices under test. They are devices of users, not roles. "The dev machine pushes a build" means
"a user's agent on the dev machine pushes a build with that user's role".
