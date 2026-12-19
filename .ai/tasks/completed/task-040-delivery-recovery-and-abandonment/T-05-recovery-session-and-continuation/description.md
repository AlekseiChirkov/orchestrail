## Goal
The delivery session exposes recovery, abandonment and replay actions that require live owner authorization identifying the exact record, and after recovery or safe abandonment rechecks all records and the requested delivery's original preflight before continuing.

## Context
- Dependencies: T-04
- Constraints: A new delivery request alone never authorizes mutation of a different record; the authorization object names the record digest and the exact action (recover or abandon with reason) and is accepted only as live owner evidence from the session request, never from a stored journal or receipt; a receipt is not authority for a new owner action; abandonment confirmation is bound to digest and reason.
- Reason: One component: the session surface and continuation recheck (REQ-06, REQ-09, REQ-10, REQ-11).

Off-limits: No existing assertion in `scripts/check-delivery-*.py` is edited, removed, skipped or weakened; the unit inventory of `scripts/check-run-tests.py` and the frozen inventory of `scripts/validate-contracts.sh` are unchanged (new cases go into existing registered check scripts); the exclusive writer lease and the fail-closed provider reconciliation contract are not weakened; no repository merge policy, provider protection or history is changed; no Git write command, push or provider call is made by any helper under test; existing `/deliver-spec` invocation and resume behavior stays compatible; `.ai/specs/040-delivery-recovery-and-abandonment.md` is not edited.

## Scope
- **In scope:** New session actions, authorization validation, post-recovery recheck of all blockers and of bind preflight, report of disposition and continuation or blocker.
- **Out of scope:** Rule and workflow wording (T-06), ADR and records (T-07).
- **Target files:** scripts/delivery-session.py, scripts/delivery_controller.py, scripts/delivery_state.py, scripts/check-delivery-handoffs.py

## Steps
1. Add failing tests over the real dispatcher: recover and abandon without an authorization naming the exact record are refused; a confirmation for another record, an empty reason or a cancelled confirmation changes nothing; after recovery or abandonment another remaining blocker prevents continuation; with none, the original requested delivery repeats `bind` preflight and continues; a failed preflight prevents continuation; replay returns the existing disposition.
2. Add the `recover`, `abandon` and `recheck` actions with strict structured evidence.
3. Implement the recheck: list blockers again, then run the original bind preflight for the requested spec and target.
4. Return the resulting disposition and continuation or the identity, unmet evidence and next action.
5. Run the delivery check scripts.

## Acceptance Criteria
- Given recovery completes or safe abandonment succeeds, when no other blocker remains, then the original requested delivery repeats preflight and continues; another blocker or failed preflight prevents it (AC-06, REQ-09).
- Given an authorization that does not identify the prior record and its action, then the action is refused (Contracts & Interfaces, REQ-11).
- Given cancellation, empty reason or mismatched confirmation, then nothing changes (AC-04 part).
- Given a replay of a durable abandonment, then the same disposition is returned without a new confirmation or write (AC-07 part, REQ-10).

## Test Plan
- **Level:** integration (real dispatcher over disposable repositories) and unit for authorization validation
- **Scenarios:**
  - Missing or foreign authorization -> refusal
  - Recovery completes with another blocker -> no continuation
  - Recovery completes, preflight fails -> no continuation
  - Recovery completes, clean -> bind and continue
  - Replay after durable abandonment -> same disposition
- **Edge cases:** Authorization replayed from a journal, malformed request lines, oversized request, requested spec equals the recovered spec.
