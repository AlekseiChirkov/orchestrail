## Goal
Report repeated optional reads as candidates for a controlled comparison and never count a required or ambiguous read as avoidable.

## Context
- Dependencies: none
- Constraints: Python 3.11 standard library with annotations. Synthetic, offline fixtures without waiting. English files without planning identifiers. The exact shapes and reason codes are in the parent state under Solution Design → Decision.
- Reason: The diagnosis works on finished records only and has consumers outside this specification.
- Exclusive resources: none

Off-limits: No change to mandatory loads, full packet consumption or direct reading of modified files. No index, cache, durable store or additional access grant. No network, live activation, paid run, deployment or edit of installed copies. No new check in the frozen validator inventory.

## Scope
- **In scope:** Read validation, matching key, exclusions, unknown reasons, conflicting identities, replay data, excess bytes and elapsed time.
- **Out of scope:** Suppressing any read, a cache, cost or saving claims, opening files, the command line, registration and documentation.
- **Target files:** scripts/context_reads.py, scripts/check-context-reads.py

## Steps
1. Add `scripts/context_reads.py` with `assess_reads(record)`. Reuse the JSON primitives of `scripts/usage_telemetry_contract.py`. Open no file.
2. Validate reads together with their receipt and transfer references. Collapse identical copies of one read ID and quarantine different bytes under one ID.
3. Exclude each read with a required necessity and name the reason. Count a read with missing necessity, interface state, dependencies, receipt or transfer as unknown.
4. Group the remaining reads by the full key in observation order. Start a new group when another read of the same place shows a different digest in between.
5. Report every read after the first of a group as a candidate pair and build the control and candidate read lists of the replay fixture.
6. Total excess bytes and elapsed time from the pairs only, with the rules for zero, unknown reads and an empty record from the decision.
7. Write `scripts/check-context-reads.py` and compare the serialized input before and after each call.

## Acceptance Criteria
- Three matching optional reads give two candidate pairs. The replay fixture lists three control reads and one candidate read, and the input stays byte-identical. (covers: AC-12)
- Identical bytes read by an independent reviewer and by a resumed worker give no candidate, zero excess bytes and one named exclusion for each. (covers: AC-13)
- `assess_reads` returns exactly the result fields of the decision, and its `for_review` object holds only excess bytes and elapsed time. (covers: interface:read-pairs)

## Test Plan
- **Level:** unit, contract
- **Quick command:** `python3 -I -B scripts/check-context-reads.py` (target below 5 seconds)
- **Scenarios:**
  - AC-12 → Three matching optional reads give two candidate pairs. The replay fixture lists three control reads and one candidate read, and the input stays byte-identical.
  - AC-13 → Identical bytes read by an independent reviewer and by a resumed worker give no candidate, zero excess bytes and one named exclusion for each.
  - read-pairs → `assess_reads` returns exactly the result fields of the decision, and its `for_review` object holds only excess bytes and elapsed time.
- **Edge cases:** empty list, single read, each required necessity alone, changed interface, unknown reason, missing receipt, other worker, epoch, authority, range, purpose or dependencies, content changed and restored between equal reads, duplicate read ID with equal and with different bytes, equal observation times, missing elapsed time, unknown read with and without a pair, reads of two workers in one record, repeated expense reference, unknown version

### Deferred to the final check of the specification
Everything outside the quick command: the full contract validator, `scripts/check-context-tiering.py`, `scripts/check-context-pack.py`, `scripts/check-obligation-coverage.py`, `scripts/check-run-tests.py` and this suite on Python 3.12. The suite is registered by the integration leaf, so the completeness check of the test runner fails until then. Report these as not run.
