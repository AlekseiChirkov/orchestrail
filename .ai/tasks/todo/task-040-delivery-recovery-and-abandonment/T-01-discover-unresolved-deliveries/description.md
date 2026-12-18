## Goal
Before binding a new run, preflight reports every unresolved delivery record in the Git common directory with its specification, target, stage, intent and pending provider-effect status, and refuses malformed or ambiguous records.

## Context
- Dependencies: none
- Constraints: Read-only inspection; `load_record` stays the single record validator; legacy records (no new fields) remain readable; a record with only pending provider effects is a blocker like one with an intent; no credentials are placed in reports.
- Reason: One component: blocker discovery and its report (REQ-01, REQ-11).

Off-limits: No existing assertion in `scripts/check-delivery-*.py` is edited, removed, skipped or weakened; the unit inventory of `scripts/check-run-tests.py` and the frozen inventory of `scripts/validate-contracts.sh` are unchanged (new cases go into existing registered check scripts); the exclusive writer lease and the fail-closed provider reconciliation contract are not weakened; no repository merge policy, provider protection or history is changed; no Git write command, push or provider call is made by any helper under test; existing `/deliver-spec` invocation and resume behavior stays compatible; `.ai/specs/040-delivery-recovery-and-abandonment.md` is not edited.

## Scope
- **In scope:** A read-only listing function over the record directory, the blocker report shape, use of it by `Lease.__enter__`/`WriterLease.require_resolved` error text, and a pre-bind session action that returns the listing.
- **Out of scope:** Reconciliation, abandonment, workflow text.
- **Target files:** scripts/delivery_state.py, scripts/delivery-session.py, scripts/check-delivery-state.py

## Steps
1. Add failing tests in `scripts/check-delivery-state.py`: legacy record with an intent, legacy record with only pending provider effects, two blockers at once, a malformed record, and a record whose identity does not match its filename each produce the specified report or refusal; a clean directory reports no blocker.
2. Add the read-only listing returning identity (spec, base, origin, repository ID), stage, intent summary, pending provider effect keys and record digest for each unresolved record, in a stable order.
3. Make the existing exclusion errors carry the first blocker identity while keeping their current messages as a prefix.
4. Add a `blockers` session action usable before binding (standalone and bound) that returns the listing without any write.
5. Run `python3 -B scripts/check-delivery-state.py` and the other delivery check scripts unchanged.

## Acceptance Criteria
- Given a legacy record with an intent or only pending provider effects, when another delivery starts, then its identity, target, stage, intent and provider-effect status are reported before any mutation (AC-01, REQ-01).
- Given several blocking records, then each is reported and none is skipped (Edge case Multiple blockers).
- Given a malformed record or an identity that does not match the record key, then the listing refuses with a named blocker and writes nothing (AC-07 part, REQ-11).
- Given no unresolved record, then the listing is empty and existing delivery behavior is unchanged.

## Test Plan
- **Level:** unit (listing and refusal on disposable repositories); integration (session action over the real dispatcher)
- **Scenarios:**
  - Legacy intent record -> reported with identity, target, stage, intent
  - Pending-effects-only record -> reported with effect status
  - Two blockers -> both reported
  - Malformed JSON or key mismatch -> refusal naming the file, no write
  - Empty directory -> empty listing
- **Edge cases:** Oversized record, symlinked record file, non-regular file, unreadable permissions, record for another repository root.
