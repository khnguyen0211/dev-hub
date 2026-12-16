---
name: adr
description: Record an architecture decision for dev-hub as docs/decisions/NNNN-<slug>.md and add it to the index. Use when a choice shapes the architecture, a contract, security, data retention, deploy or the way of working — decided by the owner, or by the agent under rule 4 of CLAUDE.md — or when a decision supersedes an earlier one.
argument-hint: "<decision title in the imperative>"
---

# ADR

Format and rules: `docs/decisions/README.md`. Title: `$ARGUMENTS`.

1. **Is it an ADR?** Yes when it is costly to reverse or other work builds on it (a library, a table shape, a
   contract, an auth model, a deploy topology, a harness rule). A local choice inside one plan stays in the
   plan's D10 section instead.
2. **Number.** Next free four-digit number in `docs/decisions/`; English kebab-case slug.
3. **Write** with the format of the README: Status (`Accepted` when the owner decided or it is within the
   agent's rule-4 authority; `Proposed` when it waits for the owner), Date, Decided by, Context (facts with
   sources: file paths, docs URLs, measurements), Decision (precise enough to check code against it),
   Consequences (including how to undo it), Alternatives (each with why it lost).
4. **Supersede, never rewrite.** A changed decision gets a new ADR; the old one's status becomes
   `Superseded by NNNN`.
5. **Index.** Add the row to the table in `docs/decisions/README.md`; `python scripts/check.py` checks it.
6. **Point to it** from where it applies (plan D10, `docs/architecture.md`, STATE "Recent decisions").
7. A `Proposed` ADR is listed under "Waiting for the owner" in `docs/STATE.md`; nothing that depends on it is
   built before the owner accepts it.
