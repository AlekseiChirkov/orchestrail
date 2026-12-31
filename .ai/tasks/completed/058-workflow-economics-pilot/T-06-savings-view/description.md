## Goal
Offer one separate absolute-savings view in the golden report module that binds plan, register, ledger, statistics, planning and verdict in one reproducible report.

## Context
- Dependencies: T-01 (frozen protocol and assignment register), T-02 (cost and acceptance ledger), T-04 (noise, sample size, threshold and precision), T-05 (safeguards, stop rules and ordered verdict)
- Constraints: Python 3.11 standard library with annotations. Exact integers and Fraction for every amount, rate and bound. Synthetic, offline fixtures that do not depend on the clock. English files without planning identifiers. Exact record shapes, formulas and worked examples are in the parent state under Solution Design → Decision.
- Reason: Only the assembled view can show that a gate in one part prevents promotion in the whole and that existing methods stay unchanged.
- Exclusive resources: none

Off-limits: No trial, model call, paid run, network access, live data, deployment or edit of installed copies. No access to the testing-method reserve and no change of `scripts/testing_pilot.py` or its policy. No change to the behavior or output of existing golden methods, delivery reports or coverage records. No float in a decision, no dropped or replaced draw, and no new check in the frozen validator inventory.

## Scope
- **In scope:** `absolute_savings_view`, `validate_savings_view`, the projections between the parts, the use of coverage records and comparisons, sensitivity, independent recomputation and end-to-end fixtures.
- **Out of scope:** Commands, files, documentation, suite registration, the pinned source digests and any change to existing functions.
- **Target files:** scripts/golden_report.py, scripts/check-economics-report.py

## Steps
1. Pin the comparison row, the intervals and the keys of the existing report on a synthetic input before the module changes.
2. Add the view after the existing functions with imports inside it, so that loading the module and all existing calls need no new file.
3. Validate the request. Rebuild the register from the plan and refuse a different register, a changed baseline or candidate digest, or a calibration table that the plan does not bind.
4. Project register rows to ledger assignments, join the ledger rows to the block table, and join outcome rows to safeguards. Every assignment appears once. A missing or extra ID or an incomplete flag makes the evidence incomplete.
5. Validate each finished coverage record and use it as procedural evidence by the recorded rule: after check, complete, same task and delivered revision, not later than the cutoff, named by its `record_digest`. Call `compare_arms` for every matched pair with two accepted results. A missing, unknown or denied pair prevents promotion.
6. Run calibration, interval, threshold, adverse cases, precision, leave-one-out, realized net and feedback, then `decide`. Report exposure groups separately and keep all assigned costs in the primary population.
7. Compare with an independently supplied recomputation record. Its absence is inconclusive and a difference is a conflict. Project every replication item, finished or not, and the channel statement onto plain facts.
8. Add `validate_savings_view`, which returns a finished report unchanged or raises `ValueError`, and check the relations inside the report and all results of `decide` from its facts. Exclude observation times and generated IDs from the normalized output and digest.
9. Run enabled and disabled fixtures on equal inputs and compare the digests of all input files before and after.
10. Supply all 16 gates in every stage. Pass a digest of the joint cell key, not the plain cell ID, in `subject.cells` and in the cells of each replication, because two plans can use one cell ID for different workloads. State in the report documentation that a replication whose verification is lost is excluded, so the register must keep every failed trial. Copy `export_blockers` of the verdict into the top-level fields of `economics_report`, after `export_allowed`. The command refuses a revision in which a finished report of a replication became null or lost an adverse reason, also when the adverse value became unknown, as it refuses a dropped ID.

## Acceptance Criteria
- A series with one failed control class gives no promotion although its savings exceed H. (covers: AC-01)
- Cold, repeated, unknown and violating assignments are listed in their own groups, and the primary totals equal the totals of all assignments. (covers: AC-05)
- A complete synthetic series with a fixed seed reports the interval of the statistics module. One undefined draw or one undersized stratum gives `inconclusive`. (covers: AC-10)
- One report shows the primary result with its outlier, the leave-one-out result, audit miss rate, duplicate rate, tested hypothesis share, level costs and realized net. (covers: AC-14)
- Zero acceptance of the shadow arm in one draw withholds the interval and gives `inconclusive`. (covers: AC-16)
- A winning tuning sample with a changed implementation digest gives no release eligibility. The same data with an exact fresh contrast passes this gate. (covers: AC-19)
- The series at 100, 104 and 101 reports 4, 3 and −1 and no promotion. (covers: AC-22)
- A repeated triple keeps the original costs in the same independent block. Removing one control ID gives `inconclusive`, and zero acceptance in the shadow arm with complete evidence gives `failure`. (covers: AC-23)
- A change of the frozen mix from 90/10 to 50/50 turns 2/5 into −2, retains the losing cell and withholds the broad claim. (covers: AC-26)
- The gate `obligations` passes only when every matched pair with two accepted results is `equal`. A missing comparison, another task, a denied pair, a finished result instead of an input and a comparison with another `record_digest` each prevent it or are refused. A pair with a result that is not accepted is listed as not compared.
- The literal copies of stages, roles, stratum IDs and component states in the parts are equal to those of their owners.
- The view rebuilds the register from the plan and refuses one changed row. (covers: interface:pilot-protocol)
- Table costs equal the ledger totals of each arm, and the unweighted price equals the simple ledger price when weights are the assigned shares. (covers: interface:arm-ledger)
- The reported estimate and interval equal a direct call of the statistics module on the projected table. (covers: interface:savings-draws)
- Reported noise, H, adverse cases and precision equal direct calls of the planning module. (covers: interface:planning-results)
- The reported outcome equals a direct call of `decide` with the recorded facts. (covers: interface:pilot-verdict)
- `realized` equals a direct call of `realized_net` with basis and unit of the plan. An entry without a positive verification gives `evidence_missing`, no entries give `no_entries`, and neither changes the outcome. (covers: interface:planning-results)
- A critical failure only in the control arm gives `failure` with only the control in `failed_arms`, also after the check of the finished report. (covers: AC-23)
- The report copies `qualification_digest` of the complete signed statement from `check_channel`, and a statement with another signer or validity gives another digest and another input digest. (covers: interface:pilot-verdict)
- The report has the recorded top-level fields. The lower bound is at `estimate.interval.value.lower`, basis and unit are at the top level, the conservative net is at `planning.threshold.net`, and every gate is in `facts.gates`. (covers: interface:savings-view)
- `validate_savings_view` returns every built report unchanged and refuses an unknown field or version, a lower bound, H or net that contradicts the other values, and a changed reason, outcome, portability state or export state. (covers: interface:savings-view)
- A confirmatory series with one factor reaches `local_only`. The same series in the stage single_factor stays `inconclusive`. A failed, running and absent replication give the states `failed`, `incomplete` and `missing`, and only the first disables export on a qualified channel. (covers: AC-06, AC-13)
- Existing comparison rows, intervals and report keys equal the outputs pinned before the change.

## Test Plan
- **Level:** integration, contract
- **Quick command:** `python3 -I -B scripts/check-economics-report.py` (target below 10 seconds for the whole suite)
- **Scenarios:**
  - AC-01 → A series with one failed control class gives no promotion although its savings exceed H.
  - AC-05 → Cold, repeated, unknown and violating assignments are listed in their own groups, and the primary totals equal the totals of all assignments.
  - AC-10 → A complete synthetic series with a fixed seed reports the interval of the statistics module. One undefined draw or one undersized stratum gives `inconclusive`.
  - AC-14 → One report shows the primary result with its outlier, the leave-one-out result, audit miss rate, duplicate rate, tested hypothesis share, level costs and realized net.
  - AC-16 → Zero acceptance of the shadow arm in one draw withholds the interval and gives `inconclusive`.
  - AC-19 → A winning tuning sample with a changed implementation digest gives no release eligibility. The same data with an exact fresh contrast passes this gate.
  - AC-22 → The series at 100, 104 and 101 reports 4, 3 and −1 and no promotion.
  - AC-23 → A repeated triple keeps the original costs in the same independent block. Removing one control ID gives `inconclusive`, and zero acceptance in the shadow arm with complete evidence gives `failure`.
  - AC-26 → A change of the frozen mix from 90/10 to 50/50 turns 2/5 into −2, retains the losing cell and withholds the broad claim.
  - Boundary → The gate `obligations` passes only when every matched pair with two accepted results is `equal`. A missing comparison, another task, a denied pair, a finished result instead of an input and a comparison with another `record_digest` each prevent it or are refused. A pair with a result that is not accepted is listed as not compared.
  - Boundary → The literal copies of stages, roles, stratum IDs and component states in the parts are equal to those of their owners.
  - pilot-protocol → The view rebuilds the register from the plan and refuses one changed row.
  - arm-ledger → Table costs equal the ledger totals of each arm, and the unweighted price equals the simple ledger price when weights are the assigned shares.
  - savings-draws → The reported estimate and interval equal a direct call of the statistics module on the projected table.
  - planning-results → Reported noise, H, adverse cases and precision equal direct calls of the planning module.
  - pilot-verdict → The reported outcome equals a direct call of `decide` with the recorded facts.
  - planning-results → `realized` equals a direct call of `realized_net` with basis and unit of the plan. An entry without a positive verification gives `evidence_missing`, no entries give `no_entries`, and neither changes the outcome.
  - AC-23 → A critical failure only in the control arm gives `failure` with only the control in `failed_arms`, also after the check of the finished report.
  - pilot-verdict → The report copies `qualification_digest` of the complete signed statement from `check_channel`, and a statement with another signer or validity gives another digest and another input digest.
  - savings-view → The report has the recorded top-level fields. The lower bound is at `estimate.interval.value.lower`, basis and unit are at the top level, the conservative net is at `planning.threshold.net`, and every gate is in `facts.gates`.
  - savings-view → `validate_savings_view` returns every built report unchanged and refuses an unknown field or version, a lower bound, H or net that contradicts the other values, and a changed reason, outcome, portability state or export state.
  - AC-06, AC-13 → A confirmatory series with one factor reaches `local_only`. The same series in the stage single_factor stays `inconclusive`. A failed, running and absent replication give the states `failed`, `incomplete` and `missing`, and only the first disables export on a qualified channel.
  - Boundary → Existing comparison rows, intervals and report keys equal the outputs pinned before the change.
- **Edge cases:** disabled view, unknown version, register from another plan, unauthorized calibration table, timeout recorded as unknown, two bases, repeated request, inputs in another order

### Deferred to the final check of the specification
Full contract validator, `tests/golden-runs.py`, `scripts/check-run-tests.py`, `scripts/check-lint-instructions.py`, `scripts/check-deploy-skills.py`, `scripts/check-capture-output.py`, `scripts/check-context-pack.py`, `scripts/check-scoped-verification.py`, `scripts/check-finalization-record.py`, the source guard with its regression suites and all new suites on Python 3.12. Run them once after all leaves and report them as not run until then.
