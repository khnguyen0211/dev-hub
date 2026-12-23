# Plan NNN: <Title> — Tech design

> Read with requirements.md. Every section D<n> is covered by tasks in tasks.md.

## D1. Overview
> The design in one diagram and a few lines: components, where the new code goes, what it reuses.

## D2. Architecture and modules
> Modules, layers, what each owns; how it follows docs/architecture.md principles and ADR 0007 (repository
> per module). For each structural rule: "Enforced by:" the check or test (scripts/checks/, a test); a new rule
> gets a task that adds its check first.

## D3. Data model
> Tables, columns with types and constraints, indexes, relations, migration steps (additive first).

## D4. Contracts
> MCP tools and REST endpoints: name, input schema, output shape, errors, limits, auth scope, idempotency.
> Mark each additive or breaking. Snapshot files that change.

## D5. Flows
> Sequence of the main scenarios (S1…), including failure paths.

## D6. Security impact
> Each threat of docs/security.md this plan touches, and its control here.

## D7. Failure behaviour
> What happens when the database, storage, network or a side feature fails mid-way.

## D8. Configuration and deploy
> New settings (name, type, default, required), containers, volumes, migrations at deploy time.

## D9. Testing strategy
> Unit, integration, contract, e2e, scenario evals: what each covers and where it lives.

## D10. Decisions
> D10.1… Each: the choice, the alternatives, the reason, `Decided by: owner | agent`. Versions with lookup date.

## D11. Risks and open points
> What could make this design wrong, how we would notice, the fallback.

## D12. Promises and their proof
> One row for each limit, guarantee ("never", "the same key returns the same result") and fallback above. The proof is a test, a probe
> or a measurement that would be red if the promise were false, at the limit itself. `scripts/checks/ledger_checks.py` wants the table
> when the plan goes to the owner, and existing tests in the last column when it is built. No promise at all: `None: <reason>`.

| Promise | What could make it false | Proof (`path::test`, or a measurement file) |
|---|---|---|
