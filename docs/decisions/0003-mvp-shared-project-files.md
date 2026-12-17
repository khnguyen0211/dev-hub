# 0003. Scope the MVP as shared project files between two machines

- Status: Superseded by 0004
- Date: 2026-12-17
- Decided by: owner

## Context

The first MVP draft (vision phase 1, mockup round 2) modelled threads per ticket with typed entries
(brief, test run, question, answer), a checklist matrix and a computed "next move". The owner rejected it:
"server chỉ là nơi chuyển tiếp các file thôi, nó ko phân luồng đến từng ticket … cũng ko cần biết turn đó
là của ai và hiện tại chỉ có 2 thành phần tham gia, tôi (máy dev), và máy test".

The owner's MVP scenario: the dev machine's agent extracts knowledge and the harness into files and pushes
them; the test machine pushes logs after testing; the test agent reads knowledge and harness to explain odd
behaviour; the dev agent pulls the logs and finds the cause. Both machines work on one active project; the
design must hold many projects, the MVP uses one.

## Decision

- The MVP stores and serves **files per project**, on three shelves: knowledge and harness (versioned, pushed
  by the dev machine) and logs (pushed by the test machine, grouped by date and session).
- Agents **push, read, search and pull** files through MCP; the web UI shows projects, files, machines and
  activity. The server does not route work, model tickets or decide whose turn it is.
- A workspace holds projects; one project is **active** for all machines of the workspace, and every agent
  call is scoped to it.

## Consequences

- Smaller MVP: no thread, entry or checklist model; the file, version and project model must be designed
  well because later phases build on it (team rights per project, app API, cross-project knowledge search).
- MCP tools become file-shaped (push, list, read, search, pull, active project); names are drafted in plan 001
  and approved by the owner as contracts.
- Threads per ticket may return in a later phase if the owner asks; nothing in the MVP depends on them.

## Alternatives considered

- Threads per ticket with typed entries (round 2): rejected by the owner as more than the MVP needs.
