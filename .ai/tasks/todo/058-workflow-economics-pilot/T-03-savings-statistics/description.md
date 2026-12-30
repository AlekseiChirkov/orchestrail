## Goal
Compute weighted prices and absolute savings with a deterministic, exact and fast interval that resamples whole matched blocks and never hides an undefined draw.

## Context
- Dependencies: none
- Constraints: Python 3.11 standard library with annotations. Exact integers and Fraction for every amount, rate and bound. Synthetic, offline fixtures that do not depend on the clock. English files without planning identifiers. Exact record shapes, formulas and worked examples are in the parent state under Solution Design → Decision.
- Reason: The estimator and its resampling form one numerical component that can be checked against hand-made tables and an independent slow oracle.
- Exclusive resources: none

Off-limits: No trial, model call, paid run, network access, live data, deployment or edit of installed copies. No access to the testing-method reserve and no change of `scripts/testing_pilot.py` or its policy. No change to the behavior or output of existing golden methods, delivery reports or coverage records. No float in a decision, no dropped or replaced draw, and no new check in the frozen validator inventory.

## Scope
- **In scope:** Block table version 1, weighted price, savings and shadow differences, draw indices, nearest ranks, interval, undersized strata, cell savings and the leave-one-out diagnostic.
- **Out of scope:** Reading a plan or ledger, noise, sample size, thresholds, the verdict and files.
- **Target files:** scripts/economics_statistics.py, scripts/check-economics-statistics.py

## Steps
1. Validate `economics_table` version 1. Weights are positive and sum to one, each block has one stratum that equals its sorted cells, and counts and costs are nonnegative. Order strata, blocks and cells by ascending ID.
2. Implement the price of one arm for block multiplicities as recorded under Formulas. An arm without an assignment in a positive-weight cell or with a zero denominator is undefined and has a reason.
3. Implement `draw_indices` with the recorded SHA-256 message, one stream name for each purpose and one multiplicity for each block across all its cells and arms.
4. Scale costs and weights to integers once. Compute draws by integer sums and compare two ratios by cross multiplication. Build a Fraction only for a value that is reported or ranked.
5. Compute the 95 percent interval with the ranks ceil(0.025·D) and ceil(0.975·D). Withhold it with a reason when any draw is undefined in any required arm, a stratum has fewer blocks than its minimum or the minimum is missing.
6. Return the replay archive with algorithm, seed, stream, ordered IDs and all indices, and its digest.
7. Compute shadow overhead and the difference between shadow and candidate as diagnostics, savings for each cell and the estimate without the block of largest combined cost, ties by ascending block ID.
8. Add `amount_text`, which writes a negative value as a minus sign and the text of its absolute value.
9. Verify the fast path against a separate slow Fraction oracle in the suite on seeded random tables.

## Acceptance Criteria
- Pairs (10,6), (20,18) and (8,7) with one acceptance each give the estimate 7/3, the draw A,A,B gives 10/3, and seed 7 with eight draws gives the recorded indices, lower bound 2 and upper bound 10/3. A block below the minimum withholds the interval, and both models of a model contrast stay in one block. (covers: AC-10)
- With costs (8,7), (12,9) and (4,6) and only the first two pairs accepted, savings are 1 and without the second pair −1, while the primary estimate stays 1. (covers: AC-18, AC-14)
- Positive acceptance in every arm with one draw that has zero acceptance in any required arm, the shadow arm included, withholds the interval, counts that draw and replaces nothing. (covers: AC-16)
- One acceptance for each arm at 100, 104 and 101 gives shadow overhead 4, difference to the shadow 3 and primary savings −1. (covers: AC-22)
- One team block with twenty sessions counts as one independent block, moves as a whole and withholds the interval under a minimum of two. (covers: AC-24)
- Equal acceptance with cell savings 1 and −5 gives 2/5 at weights 9/10 and 1/10 and −2 at equal weights. Equal shares, costs 4 and 8 and acceptance 1 and 1/2 give the price 8. (covers: AC-26)
- Two blocks with both cells in three arms and multiplicities 2 and 0 give weight two to all six contributions of the first block and zero to the second. An arm without an assignment in a positive-weight cell makes the draw undefined. (covers: AC-28)
- `amount_text` writes −1/4 as `-0.25`, −7/3 as `-7/3` and zero as `0`. (covers: interface:savings-draws)
- `draw_indices`, `arm_price`, `estimate_savings` and the compact table accept any order of rows and return the recorded shapes, and the fast path equals the slow oracle. (covers: interface:savings-draws)

## Test Plan
- **Level:** unit, contract
- **Quick command:** `python3 -I -B scripts/check-economics-statistics.py` (target below 10 seconds for the whole suite)
- **Scenarios:**
  - AC-10 → Pairs (10,6), (20,18) and (8,7) with one acceptance each give the estimate 7/3, the draw A,A,B gives 10/3, and seed 7 with eight draws gives the recorded indices, lower bound 2 and upper bound 10/3. A block below the minimum withholds the interval, and both models of a model contrast stay in one block.
  - AC-18, AC-14 → With costs (8,7), (12,9) and (4,6) and only the first two pairs accepted, savings are 1 and without the second pair −1, while the primary estimate stays 1.
  - AC-16 → Positive acceptance in every arm with one draw that has zero acceptance in any required arm, the shadow arm included, withholds the interval, counts that draw and replaces nothing.
  - AC-22 → One acceptance for each arm at 100, 104 and 101 gives shadow overhead 4, difference to the shadow 3 and primary savings −1.
  - AC-24 → One team block with twenty sessions counts as one independent block, moves as a whole and withholds the interval under a minimum of two.
  - AC-26 → Equal acceptance with cell savings 1 and −5 gives 2/5 at weights 9/10 and 1/10 and −2 at equal weights. Equal shares, costs 4 and 8 and acceptance 1 and 1/2 give the price 8.
  - AC-28 → Two blocks with both cells in three arms and multiplicities 2 and 0 give weight two to all six contributions of the first block and zero to the second. An arm without an assignment in a positive-weight cell makes the draw undefined.
  - savings-draws → `amount_text` writes −1/4 as `-0.25`, −7/3 as `-7/3` and zero as `0`.
  - savings-draws → `draw_indices`, `arm_price`, `estimate_savings` and the compact table accept any order of rows and return the recorded shapes, and the fast path equals the slow oracle.
- **Edge cases:** empty table, one block, zero cost, two strata, equal block costs, fraction weights, draw count one, very long amounts, unequal assigned counts, missing shadow row

### Deferred to the final check of the specification
Full contract validator, `tests/golden-runs.py`, `scripts/check-run-tests.py`, `scripts/check-lint-instructions.py`, `scripts/check-deploy-skills.py`, `scripts/check-capture-output.py`, `scripts/check-context-pack.py`, `scripts/check-scoped-verification.py`, `scripts/check-finalization-record.py`, the source guard with its regression suites and all new suites on Python 3.12. Run them once after all leaves and report them as not run until then.
