## Goal
Let the critic see which metric the cohort bounds belong to, so that a value of another metric never looks as if it lay inside them.

## Context
- Dependencies: T-02 (sealed assessment), T-10 (order of the branches only)
- Constraints: Python 3.11 standard library with annotations. Exact integers and Fraction for every amount. Synthetic, offline fixtures with an injected time and no waiting. English files without planning identifiers. Check the type of every container and key before use, and validate before copying, sorting or hashing. Invalid input raises only `ValueError`, and no message contains an unchecked value. Unknown is never zero, absent or permission, and only `True` counts as an answer of a verifier. A result shares no mutable part with its input, and its reasons do not depend on the order of the input. The check of a finished record derives its reasons again and names in its docstring what it takes as stated. No path check raises to the caller of an operation. Each changed expectation of an existing test gets a line `tdd: test amended` with its reason. Exact record shapes, tables, reason codes and worked examples are in the parent state under Solution Design → Decision.
- Reason: With a cohort for a cost and an observation of a latency the packet shows the range of the cost beside the latency and names no gap, while the depth table treats the latency as a missing baseline.
- Exclusive resources: none

Off-limits: No trial, model call, live review, paid run, network access, live data, deployment or edit of installed copies. No access to the run log, its store or a loader dataset, and no change to `workflows/retro.md`. No change to the modules, records or results of the delivery report, finalization observer, obligation coverage and economic protocol. No review of a report, summary or draft, and no rewrite of a closed task, a saved record or an earlier judgment. No permission, adoption, release or specification number granted by a result. No float in a decision and no new check in the frozen validator inventory.

## Scope
- **In scope:** The facts packet, its list of withheld fields and its check.
- **Out of scope:** The depth table, new gaps, the other withheld fields of the cohort.
- **Target files:** scripts/retro_assessment.py, scripts/check-retro-assessment.py, scripts/check-retro-review.py

## Steps
1. Add failing tests with a cohort of one metric and observations of the same and of another metric, unit and direction.
2. Add metric, unit and direction to the bounds of the packet and take them out of the withheld names. Cohort ID, revision, members, budget and stop rule stay withheld.
3. Name for each observation without fitting bounds the same gap that the depth table uses, from one shared rule if that is possible without a cycle.
4. Check that no other field of the packet can reveal an arm, a cause or the draft.

## Acceptance Criteria
- The packet names metric, unit and direction of its bounds, and an observation of another metric or unit has the gap of a missing baseline. (covers: AC-06, interface:sealed-assessment)
- The packet and the depth table agree for every observation on whether the cohort gives a baseline. (covers: AC-02, interface:sealed-assessment)
- Cohort ID, revision, members, budget, stop rule, arm labels, cause and proposal stay withheld and are named as withheld. (covers: AC-06)
- All existing tests pass. Every changed assertion is named with its reason.

## Test Plan
- **Level:** unit, integration, contract
- **Quick command:** `python3 -I -B scripts/check-retro-assessment.py`
- **Scenarios:**
  - AC-06, interface:sealed-assessment → The packet names metric, unit and direction of its bounds, and an observation of another metric or unit has the gap of a missing baseline.
  - AC-02, interface:sealed-assessment → The packet and the depth table agree for every observation on whether the cohort gives a baseline.
  - AC-06 → Cohort ID, revision, members, budget, stop rule, arm labels, cause and proposal stay withheld and are named as withheld.
- **Edge cases:** a null cohort, equal metric with another unit, two observations of which one fits, a metric whose name contains an arm label
