## Goal
Let a later program and an operator read a finished review without opening the private journal, and explain every reason code with a way on.

## Context
- Dependencies: T-10 (guards between the parts), T-11 (packet of the critic)
- Constraints: Python 3.11 standard library with annotations. Exact integers and Fraction for every amount. Synthetic, offline fixtures with an injected time and no waiting. English files without planning identifiers. Check the type of every container and key before use, and validate before copying, sorting or hashing. Invalid input raises only `ValueError`, and no message contains an unchecked value. Unknown is never zero, absent or permission, and only `True` counts as an answer of a verifier. A result shares no mutable part with its input, and its reasons do not depend on the order of the input. The check of a finished record derives its reasons again and names in its docstring what it takes as stated. No path check raises to the caller of an operation. Each changed expectation of an existing test gets a line `tdd: test amended` with its reason. Exact record shapes, tables, reason codes and worked examples are in the parent state under Solution Design → Decision.
- Reason: No operation returns a saved decision, although it is the output for later consumers, and the row in `status` looks better than the decision. Of 83 reason codes that the suite provokes 67 are explained nowhere.
- Exclusive resources: none

Off-limits: No trial, model call, live review, paid run, network access, live data, deployment or edit of installed copies. No access to the run log, its store or a loader dataset, and no change to `workflows/retro.md`. No change to the modules, records or results of the delivery report, finalization observer, obligation coverage and economic protocol. No review of a report, summary or draft, and no rewrite of a closed task, a saved record or an earlier judgment. No permission, adoption, release or specification number granted by a result. No float in a decision and no new check in the frozen validator inventory.

## Scope
- **In scope:** One reading operation `decision`, additional fields of the status rows, the operation in the command, the table of reasons, ways on and limits in guide and workflow.
- **Out of scope:** New rules of the review, changes to saved records, a verifier of economic evidence.
- **Target files:** scripts/retro_review.py, scripts/retro_review_records.py, scripts/retro-review.py, scripts/check-retro-review.py, scripts/check-retro-review-command.py, docs/RETROSPECTIVE-REVIEW.md, workflows/retro-review.md, scripts/README.md, scripts/test-set.json, scripts/check-run-tests.py

## Steps
1. Add failing tests of a consumer that knows only an event ID.
2. Add `decision`: it returns the saved record of a key with its digest and says with fixed reasons whether it is still the present one. It writes nothing and needs no more permission than `status`.
3. Add task, closure version, `provisional`, `positive_allowed` and `gaps` to the decision rows of `status`. Existing fields keep name and meaning.
4. Offer the operation in the command.
5. Write one table of all reason codes with meaning and way on, and a test that derives the codes from the modules.
6. Add the ways on after a released trial, after a decision without a critic and after a clock that was ahead, the meaning of `unassigned`, of `accepted` and of `verified`, and the limit of `depends_on`.

## Acceptance Criteria
- A program that knows only an event ID gets the saved decision with its digest, and equal calls give equal bytes and no record. (covers: interface:review-operations)
- Each single cause that replaces or weakens a decision (newer input, newer hypothesis, reopened finding, changed closure, changed policy, confirmed audit miss) is named by its own reason. (covers: AC-08, AC-18, interface:review-operations)
- The status rows name task, closure version, provisional state, positive permission and gaps of the decision. (covers: AC-15, interface:review-operations)
- Every reason code that an operation can return is in the table of the guide with a way on, and the table names no other code. (covers: interface:review-operations)
- Guide and workflow name the way on after a released trial, a decision without a critic and a clock that was ahead, and the named limits. (covers: AC-03, AC-14)
- All existing tests pass. Every changed assertion is named with its reason.

## Test Plan
- **Level:** unit, integration, contract
- **Quick command:** `python3 -I -B scripts/check-retro-review-command.py`
- **Scenarios:**
  - interface:review-operations → A program that knows only an event ID gets the saved decision with its digest, and equal calls give equal bytes and no record.
  - AC-08, AC-18, interface:review-operations → Each single cause that replaces or weakens a decision (newer input, newer hypothesis, reopened finding, changed closure, changed policy, confirmed audit miss) is named by its own reason.
  - AC-15, interface:review-operations → The status rows name task, closure version, provisional state, positive permission and gaps of the decision.
  - interface:review-operations → Every reason code that an operation can return is in the table of the guide with a way on, and the table names no other code.
  - AC-03, AC-14 → Guide and workflow name the way on after a released trial, a decision without a critic and a clock that was ahead, and the named limits.
- **Edge cases:** an event without a decision, a decision of an earlier input, a finding `event`, a disabled policy, a damaged journal, an unknown event, a decision with a trial of a later register
