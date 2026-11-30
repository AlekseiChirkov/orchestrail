# ADR-0031: Share evidence checks across PR readiness and finalization

## Status
Accepted

## Date
2026-11-30

## Context
The InvestAI delivery exposed gaps between the records produced by Validation and
the evidence required after merge. SHA-only history lists also lost every item before
the last comma when parsed by the finalization helper.

## Decision
Validate exact contract bullets and their review rows with one parser. Record actual
command results, verification time and tested source revisions in Validation. Retain
legacy evidence readers for earlier deliveries. Run pre-review with the same Validation,
inventory and branch-ownership checks and a fresh GitHub PR read. Require integration
and an independent source-bound attestation only during post-merge finalization.

For a metadata commit containing its own progress file, retain the final SHA in
task-scoped evidence. The helper validates that it is one direct child with changes to
the task's approved metadata files only, compares it with the authoritative PR head
before review, and binds it to the finalization journal. Preserve all the original
recorded SHAs as arrays through Git evidence checks.

## Alternatives
A second readiness parser would let Validation and Finalization drift again. Writing a
commit's SHA into the tracked state it contains would create a new commit and a new SHA.

## Verification
The [task record](../tasks/completed/task-028-finalization-readiness/state.md) contains
the test-first and isolated closure evidence.
