## Goal
Issue one summary only for a proven complete scope and correct it by linked revisions.

## Context
- Dependencies: none
- Constraints: Python 3.11 standard library with annotations. Exact integers and Fraction for every amount. Synthetic, offline fixtures with an injected time and no waiting. English files without planning identifiers. Check the type of every container and key before use, and validate before copying, sorting or hashing. Invalid input raises only `ValueError`, and no message contains an unchecked value. Unknown is never zero, absent or permission, and only `True` counts as an answer of a verifier. A result shares no mutable part with its input, and its reasons do not depend on the order of the input. The check of a finished record derives its reasons again and names in its docstring what it takes as stated. No path check raises to the caller of an operation. Each changed expectation of an existing test gets a line `tdd: test amended` with its reason. Exact record shapes, tables, reason codes and worked examples are in the parent state under Solution Design → Decision.
- Reason: Completeness and counting over a whole specification are accepted apart from the review of a single event.
- Exclusive resources: none

Off-limits: No trial, model call, live review, paid run, network access, live data, deployment or edit of installed copies. No access to the run log, its store or a loader dataset, and no change to `workflows/retro.md`. No change to the modules, records or results of the delivery report, finalization observer, obligation coverage and economic protocol. No review of a report, summary or draft, and no rewrite of a closed task, a saved record or an earlier judgment. No permission, adoption, release or specification number granted by a result. No float in a decision and no new check in the frozen validator inventory.

## Scope
- **In scope:** Record `review_scope`, withholding reasons, `review_summary`, unique observations and expenses, reopened results and linked corrections.
- **Out of scope:** Creation of reviews, acceptance decisions, storage, further reviews and commands.
- **Target files:** scripts/retro_summary.py, scripts/check-retro-summary.py

## Steps
1. Create `scripts/check-retro-summary.py` with a scope of three tasks, one missing at first.
2. Validate `review_scope` with the frozen task inventory, closures, scope acceptance and, for a managed scope, the terminal receipts.
3. Return `withheld` with every reason: missing or unlisted task, unverified closure, missing review, open conflict, missing acceptance or missing receipt.
4. Keep only the latest assessment revision for each observation and list the earlier digests as history.
5. Count each observation once and each expense once by ID. Different amounts under one ID withhold the total of that basis and name the conflict.
6. Remove a reopened result from the accepted list until a new closure is verified.
7. Build `review_summary` with counts for each conclusion, totals for each basis, gaps, revision and predecessor digest.
8. Return the saved summary for equal inputs. For a later defect return the next revision with its cause and no request for a review.

## Acceptance Criteria
- With one missing task event the result is `withheld` and names the task. After it arrives with replays and one response shared by two tasks, the summary counts each observation and the response once. A later defect gives revision 2 linked to revision 1 and no review request. (covers: AC-09)
- Every withholding reason is reached alone and together with another, and the summary has the frozen shape and equal bytes for any order of input rows. (covers: interface:scope-summary)

## Test Plan
- **Level:** unit, contract
- **Quick command:** `python3 -I -B scripts/check-retro-summary.py` (target below 10 seconds for the whole suite)
- **Scenarios:**
  - AC-09 → With one missing task event the result is `withheld` and names the task. After it arrives with replays and one response shared by two tasks, the summary counts each observation and the response once. A later defect gives revision 2 linked to revision 1 and no review request.
  - scope-summary → Every withholding reason is reached alone and together with another, and the summary has the frozen shape and equal bytes for any order of input rows.
- **Edge cases:** empty inventory, task outside the inventory, two generations of one task, reopened and closed again, unverified assessment, shared expense in two bases, unknown cost, unmanaged scope without receipts, wrong predecessor, a list, number, null, boolean or nested object in place of each container, key and ID, a boolean as a count, a repeated key, a lone surrogate, a change of the input after the call, rows in reversed order

### Deferred to the final check of the specification
Full contract validator, `scripts/check-run-tests.py`, `scripts/check-lint-instructions.py`, `scripts/check-context-tiering.py`, `scripts/check-gen-docs.py`, `scripts/check-deploy-skills.py`, `scripts/check-install.py`, `scripts/check-capture-output.py`, `scripts/check-context-pack.py`, `scripts/check-delivery-cost.py`, the suites of the observer and of the economic protocol, the source guard with its regression suites and all new suites on Python 3.12. Run them once after all leaves and report them as not run until then.
