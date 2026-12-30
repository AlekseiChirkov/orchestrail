## Goal
Return one of reuse, rerun or stop, with a reason and the next permitted action, from a recovery record and the facts that the caller supplies.

## Context
- Dependencies: none
- Constraints: Python 3.11 standard library with annotations. Synthetic, offline fixtures with an injected clock and no waiting. English files without planning identifiers. The exact record and result shapes are in the parent state under Solution Design → Decision.
- Reason: All other leaves need one record shape and one decision. A pure module can be tested without files, Git or a clock.
- Exclusive resources: none

Off-limits: No second coordinator, no blanket permission to retry, no change to provider authority and no wider repair concurrency. No change to the behavior of existing helper commands, delivery actions or records when the new field is absent. No upgrade of an old receipt, no restored repair attempt and no retry of an unknown outcome. No network, live data, paid run, deployment or edit of installed copies. No new check in the frozen validator inventory.

## Scope
- **In scope:** The record of schema version 1, the operation key, state transitions, the mapping of an external request reference, grants, the launch and attempt limits, and the decision for worker, check and provider operations.
- **Out of scope:** Files, locks, runtime measurement, the provider transport, projections over several sources and the command line.
- **Target files:** scripts/recovery_decision.py, scripts/check-recovery-decision.py

## Steps
1. Validate a `recovery_operation` record strictly. Reject unknown fields, empty identifiers, wrong types and times that are not UTC RFC 3339. Return `unsupported-version` for another schema version, so the caller holds the bytes for review.
2. Build the operation key as the SHA-256 of the canonical JSON of all six identity fields. No reader may use the attempt or operation number alone.
3. Create a record in state prepared and move it only with the expected revision. Allow prepared or uncertain to applied or verified-unapplied, and prepared to uncertain. An equal repeat returns the saved record. Different content at one revision is a conflict.
4. Accept applied and verified-unapplied only with evidence that is marked authoritative, names the same target, payload digest and external reference, and was observed after the preparation. Keep applied records and pins immutable.
5. Map an external request reference to exactly one record. No match or several matches block reconciliation.
6. Check a grant for its operation (submit or read-back), project, target, policy generation, time limits, revocation and earlier use. A submit grant allows one attempt. A read-back grant never allows a submission. Research also needs a positive remaining reservation.
7. Implement `decide` with the rows D1 to D12 in the recorded order. Decide for a check: reuse with the validated receipt, rerun a safe check while fewer than two launches started and no second input change happened, otherwise stop. A null snapshot field means that the dependency cannot be proven and disables reuse.
8. Decide for a worker or provider operation: stop while the effect is prepared or uncertain and name the reconciliation action. After verified-unapplied allow a new attempt only with a valid submit grant, an unchanged runtime and attempts left. Link the new attempt to its predecessor.
9. Return the operation key and the read-back permission with every stop. Return `review_scope: full` for a damaged receipt or a reported new risk.

## Acceptance Criteria
- With an unchanged target, a runtime that equals its own pin and one snapshot field of dependency, policy, runtime, command or requirement that differs from the receipt, a check gets the decision rerun while fewer than two launches started, and stop without a verdict at the limit. A token cache hit in the measurements changes nothing. (covers: AC-03)
- A damaged receipt or a reported new risk refuses reuse and returns the full review scope. At the launch limit or after an uncertain launch the decision is stop. (covers: AC-04)
- A provider record in state prepared or uncertain gives stop with the reconciliation action. Only authoritative evidence for the same target and request moves it to verified-unapplied, and the next submission still needs a valid submit grant. (covers: AC-05)
- After one refresh a second input change gives stop, names the blocker and allows no launch. (covers: AC-09)
- A verified-unapplied record with an expired, revoked, used or missing submit grant gives stop with no submission allowed. (covers: AC-10)
- Two records that differ only in the role have different keys. Evidence for one role leaves the other record byte-identical and pending. (covers: AC-11)
- An expired submit grant gives stop with the pending operation key, and a separate valid read-back grant still allows a read. (covers: AC-13)
- validate_record accepts exactly the documented shape, a stale expected revision is refused, an equal repeat returns the saved record, and an applied record never changes. (covers: interface:recovery-record)
- decide returns the result of the first matching row D1 to D12 with all recorded fields. It gives equal results for equal inputs in any list order. (covers: interface:recovery-decision)

## Test Plan
- **Level:** unit, contract
- **Quick command:** `python3 -I -B scripts/check-recovery-decision.py` (target below 5 seconds)
- **Scenarios:**
  - AC-03 → With an unchanged target, a runtime that equals its own pin and one snapshot field of dependency, policy, runtime, command or requirement that differs from the receipt, a check gets the decision rerun while fewer than two launches started, and stop without a verdict at the limit. A token cache hit in the measurements changes nothing.
  - AC-04 → A damaged receipt or a reported new risk refuses reuse and returns the full review scope. At the launch limit or after an uncertain launch the decision is stop.
  - AC-05 → A provider record in state prepared or uncertain gives stop with the reconciliation action. Only authoritative evidence for the same target and request moves it to verified-unapplied, and the next submission still needs a valid submit grant.
  - AC-09 → After one refresh a second input change gives stop, names the blocker and allows no launch.
  - AC-10 → A verified-unapplied record with an expired, revoked, used or missing submit grant gives stop with no submission allowed.
  - AC-11 → Two records that differ only in the role have different keys. Evidence for one role leaves the other record byte-identical and pending.
  - AC-13 → An expired submit grant gives stop with the pending operation key, and a separate valid read-back grant still allows a read.
  - recovery-record → validate_record accepts exactly the documented shape, a stale expected revision is refused, an equal repeat returns the saved record, and an applied record never changes.
  - recovery-decision → decide returns the result of the first matching row D1 to D12 with all recorded fields. It gives equal results for equal inputs in any list order.
- **Edge cases:** empty identity part, unknown schema version, unknown field, two records for one external reference, evidence for another target, evidence older than the preparation, null observation without a reason, exhausted reservation with a research purpose, protective purpose without a submit grant, wrong revision, grant at its exact expiry time, two rows that match at once, first attempt without a record, unknown runtime with an applied record

### Deferred to the final check of the specification
Full contract validator, `scripts/check-controller-step.py`, `scripts/check-repair-episode.py`, `scripts/check-scoped-verification.py`, `scripts/check-delivery-integration.py`, `scripts/check-delivery-handoffs.py`, `scripts/check-delivery-state.py`, `scripts/check-delivery-locks.py`, `scripts/check-delivery-workflows.py`, `scripts/check-delivery-rebuild.py`, `scripts/check-retro-closure.py`, `scripts/check-retro-sweep.py`, `scripts/check-context-tiering.py`, `scripts/check-lint-instructions.py`, `scripts/check-inventory-amendment.py`, `scripts/check-run-tests.py` and all new suites on Python 3.12. Run them once after all leaves and report them as not run until then. The new suites are registered in the last leaf, so the completeness check of `scripts/check-run-tests.py` reports them until then.
