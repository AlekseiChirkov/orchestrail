## Goal
Draw a repeatable random sample of low-priority judgments from a plan that existed before them and report missed signals and cost without guessing.

## Context
- Dependencies: none
- Constraints: Python 3.11 standard library with annotations. Exact integers and Fraction for every amount. Synthetic, offline fixtures with an injected time and no waiting. English files without planning identifiers. Check the type of every container and key before use, and validate before copying, sorting or hashing. Invalid input raises only `ValueError`, and no message contains an unchecked value. Unknown is never zero, absent or permission, and only `True` counts as an answer of a verifier. A result shares no mutable part with its input, and its reasons do not depend on the order of the input. The check of a finished record derives its reasons again and names in its docstring what it takes as stated. No path check raises to the caller of an operation. Each changed expectation of an existing test gets a line `tdd: test amended` with its reason. Exact record shapes, tables, reason codes and worked examples are in the parent state under Solution Design → Decision.
- Reason: The sample, its blindness and the miss rate form one result that is checked by hand-made populations.
- Exclusive resources: none

Off-limits: No trial, model call, live review, paid run, network access, live data, deployment or edit of installed copies. No access to the run log, its store or a loader dataset, and no change to `workflows/retro.md`. No change to the modules, records or results of the delivery report, finalization observer, obligation coverage and economic protocol. No review of a report, summary or draft, and no rewrite of a closed task, a saved record or an earlier judgment. No permission, adoption, release or specification number granted by a result. No float in a decision and no new check in the frozen validator inventory.

## Scope
- **In scope:** Record `audit_plan`, eligible population, draw with indices, blinded packet, reassessment, miss rate, cost by depth and its own budget.
- **Out of scope:** Depth rules, trial budget, storage, dispatch of a reviewer and commands.
- **Target files:** scripts/retro_audit.py, scripts/check-retro-audit.py

## Steps
1. Create `scripts/check-retro-audit.py` with the worked example of the design and a second straightforward implementation of the draw.
2. Validate `audit_plan`: depths 1 and 2, half-open interval, seed, sample size, budget and a freeze time that is not after the start of the interval.
3. List the latest judgment of each finding recorded inside the interval, ordered by judgment ID. A judgment recorded before the plan is refused.
4. Draw without replacement and keep draw number, remaining count, index and ID. Take all when fewer judgments qualify than planned.
5. Build a packet without the original depth, reason and reviewer. Refuse a reviewer who made the original judgment.
6. Compare confirmed reassessments with the originals. A confirmed higher depth is a miss, and a critical one is returned for escalation at once.
7. Count each audit expense once by its ID against the audit budget only.
8. Report audited and eligible counts, misses, critical misses, unresolved cases, cost for each depth and the rate. Any missing or unresolved case gives a null rate with a reason.

## Acceptance Criteria
- A complete audit reports missed signals over audited cases as a reduced fraction and the review cost for each depth. A depth without a known cost shows null with a reason. (covers: AC-10)
- Two cases drawn from five with one confirmed missed critical signal give one miss in two and one immediate escalation. A replay from the stored indices gives the same cases and adds no expense. (covers: AC-18)
- A plan frozen after the first judgment, a missing reassessment and an exhausted audit budget each give an unknown rate with the exact reason, and equal inputs in any order give equal results. (covers: interface:audit-sample)

## Test Plan
- **Level:** unit, contract
- **Quick command:** `python3 -I -B scripts/check-retro-audit.py` (target below 10 seconds for the whole suite)
- **Scenarios:**
  - AC-10 → A complete audit reports missed signals over audited cases as a reduced fraction and the review cost for each depth. A depth without a known cost shows null with a reason.
  - AC-18 → Two cases drawn from five with one confirmed missed critical signal give one miss in two and one immediate escalation. A replay from the stored indices gives the same cases and adds no expense.
  - audit-sample → A plan frozen after the first judgment, a missing reassessment and an exhausted audit budget each give an unknown rate with the exact reason, and equal inputs in any order give equal results.
- **Edge cases:** no eligible judgment, population equal to the sample size, one case, judgment at both ends of the interval, revised judgment, reassessment for a case outside the draw, repeated expense ID, confirmed lower depth, a list, number, null, boolean or nested object in place of each container, key and ID, a boolean as a count, a repeated key, a lone surrogate, a change of the input after the call, rows in reversed order

### Deferred to the final check of the specification
Full contract validator, `scripts/check-run-tests.py`, `scripts/check-lint-instructions.py`, `scripts/check-context-tiering.py`, `scripts/check-gen-docs.py`, `scripts/check-deploy-skills.py`, `scripts/check-install.py`, `scripts/check-capture-output.py`, `scripts/check-context-pack.py`, `scripts/check-delivery-cost.py`, the suites of the observer and of the economic protocol, the source guard with its regression suites and all new suites on Python 3.12. Run them once after all leaves and report them as not run until then.
