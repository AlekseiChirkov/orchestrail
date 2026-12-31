## Goal
Derive the noise bound, an affordable sample size, the adoption threshold with its adverse cases, the precision of each safeguard and the realized net from frozen inputs.

## Context
- Dependencies: T-03 (weighted prices and block resampling)
- Constraints: Python 3.11 standard library with annotations. Exact integers and Fraction for every amount, rate and bound. Synthetic, offline fixtures that do not depend on the clock. English files without planning identifiers. Exact record shapes, formulas and worked examples are in the parent state under Solution Design → Decision.
- Reason: These planning rules reuse the interval of the preceding leaf and decide feasibility, not the outcome of a finished trial.
- Exclusive resources: none

Off-limits: No trial, model call, paid run, network access, live data, deployment or edit of installed copies. No access to the testing-method reserve and no change of `scripts/testing_pilot.py` or its policy. No change to the behavior or output of existing golden methods, delivery reports or coverage records. No float in a decision, no dropped or replaced draw, and no new check in the frozen validator inventory.

## Scope
- **In scope:** Calibration summary and noise, projection of ordinary pairs, nested simulation, size selection with full budget, threshold H, break-even volume, adverse scenarios, exact binomial bounds and realized net.
- **Out of scope:** The resampling algorithm itself, ledger reconciliation, the ordered verdict, files and any real trial.
- **Target files:** scripts/economics_planning.py, scripts/check-economics-planning.py

## Steps
1. Calibrate one ordinary-versus-ordinary table. Return the gaps of the paired prices, their median and quartiles by nearest rank, the count of undefined pairs and the noise as rank ceil(0.95·D) of the absolute differences. Withhold noise below or without the frozen minimum.
2. Project the ordinary pairs onto control and candidate. Subtract S times the accepted count from every block and cell of the second arm. A negative cost in any baseline block invalidates the sizing.
3. For each affordable size in ascending order draw the simulated samples and reuse one nested index matrix for all simulations of that size. Count a success only when the lower bound is strictly above H, by counting draws at or below H.
4. Select the smallest size whose power reaches the target and which meets every block minimum and safeguard unit count, with contrast, shadow and safeguard cost inside the budget. Otherwise label the series exploratory with a reason for each size.
5. Refuse a request above the frozen work limit before any draw and archive the ordered IDs and all sample and nested indices.
6. Compute H as the larger of noise and investment plus reserve divided by the conservative forecast. Require the lower bound strictly above H and a positive conservative net. Without a forecast return the break-even volume.
7. Recompute estimate, interval, noise, H and net for lower volume, added maintenance, changed cache mix and a costly rollback. Report missing scenarios, sign reversals and losing cells, and keep the booked investment unchanged.
8. Implement exact one-sided binomial limits, the exact comparison with a margin, the required count of zero-event units, the correction for several safeguards and the comparative limit.
9. Implement `realized_net` with the recorded entry, result and order of reasons. Count each entry once and return no amount when one reason applies.
10. Read the four frozen fields `multiplicity`, `look`, `interval_method` and `minimum_units` of a safeguard. Refuse another value than the literals of the parent design. A selected size meets `minimum_units` of every safeguard, and `check_precision` is not passed below it.
11. Use only these reason codes in the gates, because the verdict refuses every other one: `threshold_missing` and `savings_not_above_threshold` in `threshold`, `sensitivity_missing` and `sensitivity_failed` in `sensitivity`. A gate that passed has no reason, and a gate that did not pass has at least one.

## Acceptance Criteria
- Ordinary pairs (10,9), (12,14), (8,8) and (11,10) give median gap 1, quartiles 0 and 1, and with seed 7 and 40 draws noise 5/4. Noise is null below the minimum of independent blocks and when that minimum is missing. (covers: AC-02)
- Sizes 10 and 20 with 7 and 8 successes in ten archived simulations select 20 at target 0.8 and give exploratory only at 0.9. The recorded nested example gives 3 and 8 successes for sizes 2 and 4 and selects 4. (covers: AC-03)
- Investment 14, reserve 2, volume 20 and noise 0.9 give H 0.9, and a lower bound of 0.9 does not pass. (covers: AC-17)
- Zero harms in 20 units give a 95 percent limit shown as 13.91 percent that fails a ceiling of 1 percent. 299 units pass the absolute ceiling, 298 do not, and the comparative claim stays unproven. (covers: AC-25)
- Lower bound 2, noise 1, investment 12 and reserve 3 give H 1.5 at volume 10 and 3 at volume 5. The adverse case fails, booked investment stays 12, and a missing scenario prevents a pass. (covers: AC-27)
- Primary power met at cost 8 with shadow cost 3 under budget 10 and no other size gives exploratory only with `budget_exceeded`. (covers: AC-29)
- Realized net counts verified avoided costs less actual added recurring and one-time charges once and refuses an unused reserve, a forecast or an overlapping effect. (covers: AC-14)
- The recorded example gives credited 25/3, charged 5 and net 10/3. Each of the nine reasons alone gives three null amounts with this reason, two reasons give the first one in the amounts and both in the gate, a verified zero is counted, and an unknown amount is never zero. (covers: AC-14)
- Calibration and simulation use only the draws and prices of the statistics module and agree with its slow oracle on small tables. (covers: interface:savings-draws)
- Each planning result has the recorded shape, a passed flag and fixed reasons, and equal inputs give equal bytes. (covers: interface:planning-results)

## Test Plan
- **Level:** unit, contract
- **Quick command:** `python3 -I -B scripts/check-economics-planning.py` (target below 10 seconds for the whole suite)
- **Scenarios:**
  - AC-02 → Ordinary pairs (10,9), (12,14), (8,8) and (11,10) give median gap 1, quartiles 0 and 1, and with seed 7 and 40 draws noise 5/4. Noise is null below the minimum of independent blocks and when that minimum is missing.
  - AC-03 → Sizes 10 and 20 with 7 and 8 successes in ten archived simulations select 20 at target 0.8 and give exploratory only at 0.9. The recorded nested example gives 3 and 8 successes for sizes 2 and 4 and selects 4.
  - AC-17 → Investment 14, reserve 2, volume 20 and noise 0.9 give H 0.9, and a lower bound of 0.9 does not pass.
  - AC-25 → Zero harms in 20 units give a 95 percent limit shown as 13.91 percent that fails a ceiling of 1 percent. 299 units pass the absolute ceiling, 298 do not, and the comparative claim stays unproven.
  - AC-27 → Lower bound 2, noise 1, investment 12 and reserve 3 give H 1.5 at volume 10 and 3 at volume 5. The adverse case fails, booked investment stays 12, and a missing scenario prevents a pass.
  - AC-29 → Primary power met at cost 8 with shadow cost 3 under budget 10 and no other size gives exploratory only with `budget_exceeded`.
  - AC-14 → Realized net counts verified avoided costs less actual added recurring and one-time charges once and refuses an unused reserve, a forecast or an overlapping effect.
  - AC-14 → The recorded example gives credited 25/3, charged 5 and net 10/3. Each of the nine reasons alone gives three null amounts with this reason, two reasons give the first one in the amounts and both in the gate, a verified zero is counted, and an unknown amount is never zero.
  - savings-draws → Calibration and simulation use only the draws and prices of the statistics module and agree with its slow oracle on small tables.
  - planning-results → Each planning result has the recorded shape, a passed flag and fixed reasons, and equal inputs give equal bytes.
- **Edge cases:** no pairs, undefined pair price, negative synthetic cost, equal bound and H, zero investment, missing forecast, target power one, zero units, all units with an event, scenario that reverses the sign

### Deferred to the final check of the specification
Full contract validator, `tests/golden-runs.py`, `scripts/check-run-tests.py`, `scripts/check-lint-instructions.py`, `scripts/check-deploy-skills.py`, `scripts/check-capture-output.py`, `scripts/check-context-pack.py`, `scripts/check-scoped-verification.py`, `scripts/check-finalization-record.py`, the source guard with its regression suites and all new suites on Python 3.12. Run them once after all leaves and report them as not run until then.
