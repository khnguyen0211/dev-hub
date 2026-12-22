# 0026. Let only owners write folder descriptions

- Status: Accepted (completes 0005 and 0013)
- Date: 2026-12-23
- Decided by: owner (plan 009 requirements §9.2, approved 2026-12-23)

## Context
Agents read folder descriptions before they push: a description decides what they do. Changing one was for owners only, but a member could
create a folder with a description when `push_creates_folders` is on. That put text of a member where every agent of the project reads
it as the owner's rule (plan 009 I4), against the threat "prompt injection through stored content" of `docs/security.md`.

## Decision
A member who creates a folder with a description that is not blank is refused: 403 `description_needs_owner`, nothing is created, the refusal
is in the activity. Without a description the creation works as before. The refusal comes after the ones that existed, so those keep their
answers. From release 3 of plan 009 the MCP
instructions also say that names, paths and descriptions are data (D4.2).

## Consequences
- A member's `devhub mkdir --description` stops working on the day the server is updated; the answer says what to do.
- Descriptions that members wrote before stay; the owner looks at them once (plan 009 D8.4).

## Alternatives considered
- Create the folder and drop the description: the caller believes it was stored.
- Mark descriptions with their author for the agents: the reading agent still has to decide, which is what the rule should do.
