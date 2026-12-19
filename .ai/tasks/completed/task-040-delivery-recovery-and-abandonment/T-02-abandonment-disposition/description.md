## Goal
A versioned terminal abandonment disposition persists atomically for the exact record, is bound to the record digest and reason, is idempotent on replay, never marks the delivery complete, and stops excluding other runs only when no provider effect is pending.

## Context
- Dependencies: T-01
- Constraints: The disposition holds original identity, record digest, nonempty reason, UTC RFC 3339 timestamp, exact-record owner confirmation receipt bound to digest and reason, and evidence disposition (references plus unresolved non-provider gaps); existing fields and history are preserved; legacy records migrate atomically and restartably; an abandoned record is never resumed or overwritten by a later run, which needs a distinct run identity.
- Reason: One component: the persisted terminal record and its invariants (REQ-06, REQ-07, REQ-08, REQ-10, REQ-11).

Off-limits: No existing assertion in `scripts/check-delivery-*.py` is edited, removed, skipped or weakened; the unit inventory of `scripts/check-run-tests.py` and the frozen inventory of `scripts/validate-contracts.sh` are unchanged (new cases go into existing registered check scripts); the exclusive writer lease and the fail-closed provider reconciliation contract are not weakened; no repository merge policy, provider protection or history is changed; no Git write command, push or provider call is made by any helper under test; existing `/deliver-spec` invocation and resume behavior stays compatible; `.ai/specs/040-delivery-recovery-and-abandonment.md` is not edited.

## Scope
- **In scope:** `abandonment` field and schema handling in `load_record`, an `abandon` operation on the lease, exclusion rules, replay, atomic write, migration of legacy records.
- **Out of scope:** Session actions and owner authorization transport (T-05), recovery evidence (T-03, T-04).
- **Target files:** scripts/delivery_state.py, scripts/check-delivery-state.py

## Steps
1. Add failing tests: abandon with nonempty reason and matching confirmation persists a disposition and keeps stage unchanged and `complete` false; empty reason, wrong digest, confirmation of another record and cancellation change nothing; pending provider effects refuse abandonment; non-provider evidence gaps are recorded; replay after durable abandonment returns the same disposition without a write; a crash before the replace leaves the record intact and requires a fresh confirmation; abandoned records no longer exclude other runs but are never resumed or overwritten; legacy records stay readable.
2. Add the schema (versioned disposition) and its validation in `load_record`.
3. Add `Lease`-level `abandon` using the existing atomic write and exact digest check; compute the record digest over the canonical bytes excluding the disposition.
4. Update the exclusion scans (`require_resolved`, `Lease.__enter__`, `resume`) so an abandoned record is terminal for its original delivery and cannot be bound again.
5. Run the delivery check scripts.

## Acceptance Criteria
- Given recovery cannot proceed and no provider outcome is uncertain, when the exact record is confirmed with a nonempty reason, then an auditable abandoned disposition persists and completion remains false; cancellation, empty reason or mismatched confirmation changes nothing (AC-04, REQ-06, REQ-07).
- Given all provider effects are resolved but non-provider evidence is unavailable, when abandonment is confirmed, then the disposition persists with the gaps listed (AC-08).
- Given a pending provider effect, then abandonment is refused and the record is unchanged (AC-05 part, REQ-08).
- Given a crash before durability then a retry, a fresh confirmation is required; given a retry after durability, the same disposition is returned with no new write (AC-07 part, REQ-10).
- Given an abandoned record, a later run of the same specification needs a distinct run identity and does not overwrite or resume it (Data Model).

## Test Plan
- **Level:** unit and integration (atomic persistence and crash points on disposable repositories); contract for the record schema
- **Scenarios:**
  - Valid abandonment -> disposition present, stage unchanged, not complete
  - Empty reason / wrong digest / other record -> no change
  - Pending provider effect -> refused
  - Replay after durability -> same disposition, file bytes unchanged
  - Simulated failure before replace -> record unchanged, fresh confirmation needed
  - Legacy record migration interrupted and repeated -> converges
- **Edge cases:** Whitespace-only reason, oversized reason, duplicate disposition, concurrent holder (lock refused), credentials in reason not stored by the helper's own fields.
