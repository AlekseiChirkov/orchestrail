## Goal
A recovery path under the existing exclusive writer lease binds the exact persisted identity, keeps the requested target separate, and reconciles an outstanding intent and pending provider effects fail-closed using authoritative observations, without duplicating an external effect.

## Context
- Dependencies: T-02
- Constraints: Reuse `WriterLease`; no bypass of the lock; the recovery target is the exact persisted identity while the user's requested spec and target stay separate; repository ID, origin and base must match the stored binding; unavailable or contradictory provider evidence keeps the record blocked and names the missing evidence and next action; replays are idempotent.
- Reason: One component: the recovery lease and intent/effect reconciliation (REQ-02, REQ-05, REQ-08, REQ-10, REQ-11).

Off-limits: No existing assertion in `scripts/check-delivery-*.py` is edited, removed, skipped or weakened; the unit inventory of `scripts/check-run-tests.py` and the frozen inventory of `scripts/validate-contracts.sh` are unchanged (new cases go into existing registered check scripts); the exclusive writer lease and the fail-closed provider reconciliation contract are not weakened; no repository merge policy, provider protection or history is changed; no Git write command, push or provider call is made by any helper under test; existing `/deliver-spec` invocation and resume behavior stays compatible; `.ai/specs/040-delivery-recovery-and-abandonment.md` is not edited.

## Scope
- **In scope:** A recovery binding and lease constructor, reuse of `reconcile_publication`/`poll_pending`/`confirm_unapplied` semantics for a non-current record, blocker report with unmet evidence and next action, concurrency refusal.
- **Out of scope:** Integration-evidence proof and moved-path binding (T-04), session action wiring (T-05).
- **Target files:** scripts/delivery_state.py, scripts/delivery_controller.py, scripts/check-delivery-state.py, scripts/check-delivery-handoffs.py

## Steps
1. Add failing tests: recovery of a record whose repository ID, origin or base differs is refused; a second holder is refused by the lock; an unknown provider outcome or unavailable evidence leaves the record and its pending effect untouched and reports the specific missing evidence and next action; a resolved effect is recorded once and a replay does not repeat it; a malformed or ambiguous record is refused with no mutation.
2. Add the recovery binding (`recover` resolving by exact identity key) and its lease.
3. Route effect reconciliation through the existing reconcile and confirm paths for that record, recording evidence without replacing the original audit identity.
4. Add the structured blocker (identity, unmet evidence, next action).
5. Run the delivery check scripts.

## Acceptance Criteria
- Given an unknown provider outcome or unavailable evidence needed to establish a provider outcome, when recovery is attempted, then no later overlapping mutation occurs and the record remains blocked (AC-05, REQ-05, REQ-08).
- Given an interruption, replay, concurrent lease holder, malformed record or ambiguous identity, when recovery is retried, then persisted evidence is preserved, no external operation is duplicated and unsafe mutations are refused (AC-07, REQ-10, REQ-11).
- Given recovery under the lease, then the original identity is unchanged and the requested target is kept separately (AC-02 part, REQ-02).

## Test Plan
- **Level:** unit and integration (lease, restart and concurrency on disposable repositories)
- **Scenarios:**
  - Mismatched repository ID / origin / base -> refusal
  - Concurrent holder -> lock refusal, no write
  - Unknown outcome -> blocked with named missing evidence
  - Resolved effect then replay -> one receipt
  - Malformed or ambiguous record -> refusal
- **Edge cases:** Timeout and retry deadlines persisted across restart, effect resolved concurrently by the provider, partial write, multiple pending keys.
