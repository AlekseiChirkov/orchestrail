# ADR-0050: Delivery recovery and abandonment

## Status

Accepted

## Date

2026-12-19

## Related Task

- Related files: `scripts/delivery_state.py`, `scripts/delivery_controller.py`, `scripts/delivery_git.py`, `scripts/delivery-session.py`, `rules/contract-delivery.md`, `rules/contract-delivery-recovery.md`, `workflows/deliver-spec.md`, `.ai/memory/architecture.md`, `.ai/context/runbook.md`

## Summary

A delivery record that is stuck with an obsolete intent or a pending provider effect is resolved through the same record and lease that own it. The owner either recovers it from authoritative evidence or abandons it with an exact, audited confirmation. An abandoned record is terminal and never complete.

## Context

A delivery interrupted at integration kept its intent and pending provider effect forever when the owner then merged the pull requests by hand, deleted the branches and archived the specification. Every later delivery in the checkout was refused and the only way out was editing the record by hand, which loses audit and can mask unintegrated work. A receipt or journal found in the repository cannot stand in for the owner's decision to act on a different delivery.

## Decision

- Extend the existing delivery record and the single writer lease in place. No second journal, lock or state store.
- Discovery before binding: `delivery-session.py --inspect` lists every unresolved record (identity, stage, intent operation, pending provider effect keys, record digest) read-only and without the lease. A bound session and a blocked new delivery name the first blocker.
- Recovery lease: `--recover KEY` opens a session for one prior record under the same writer lock through a recovery lease. Only the actions `blockers`, `status`, `recover`, `abandon` and `recheck` are accepted there.
- Authority: every `recover` and `abandon` request carries a live authorization object naming the exact record key, its current record digest and the action (plus the reason for abandonment). Stored records, journals and receipts are evidence only and are never accepted as authority.
- Evidence-based recovery: integration is accepted from caller-supplied authoritative provider observations and reachable Git objects, oldest pull request first, verifying merge commit, target ancestry and integrated content. A deleted branch is acceptable when every obligation is proven independently. A moved specification path is bound to the original identity only in the same write that proves the whole stack, and only with archive receipts or Git history proving a content-preserving move; a blocked recovery writes nothing about relocation.
- Abandonment: an additive, versioned `abandonment` disposition inside the same record, written only on a confirmation bound to the record digest, the action and a nonempty bounded reason, with evidence references and gaps and no credentials. It never advances the stage, so a report can never state completion. A retry before durability needs a fresh confirmation; a replay afterwards returns the stored disposition with no write. Abandonment is refused while a provider effect is pending or its outcome cannot be established.
- Continuation: after recovery or abandonment the controller rechecks every record and repeats the original request's preflight. Another blocker or a failed preflight prevents continuation. A later delivery of an abandoned spec needs a distinct run identity (`--run`).

## Alternatives

- A second recovery journal and lock: rejected because it duplicates the lease and effect state and splits the brain after a crash.
- A documented manual edit or deletion of the record: rejected because it asserts reconciliation without evidence, leaves no audited confirmation and can lose unintegrated work.
- Treating an abandoned record as a complete delivery or as a rewritten stage: rejected because it would let a report claim an outcome that never happened.
- Accepting a stored receipt or journal as owner authorization: rejected because repository content must never grant authority over a different delivery.

## Consequences

- A stuck checkout has one audited way out, and the original identity and receipts are preserved in either case.
- Recovery and abandonment are fail-closed: unknown provider outcomes, unavailable evidence, malformed sibling records and a concurrent writer all refuse without a write.
- The record format gains an optional field; older readers that ignore it would not recognize the terminal state, so the writer validates it on every load.
- Abandoned records stay on disk and are skipped by blocker discovery.

## Verification

Covered by the delivery state, Git, closure, host, workflow and handoff checks, including an end-to-end composition of manual integration, branch deletion, archival, recovery and resumed finalization and closure, and the abandonment and blocked paths.

## References

- Related documents: `.ai/specs/completed/040-delivery-recovery-and-abandonment.md`
