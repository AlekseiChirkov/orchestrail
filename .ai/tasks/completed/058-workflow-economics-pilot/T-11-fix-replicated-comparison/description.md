## Goal
Count a replication only when it repeats the same frozen comparison on a reserve that no counted trial has used.

## Context
- Dependencies: T-07 (the reviewed command with the complete view)
- Constraints: Python 3.11 standard library with annotations. Exact integers and Fraction for every amount, rate and bound. Synthetic, offline fixtures that do not depend on the clock. English files without planning identifiers. The rules of the recorded design stay as they are except for the change named here.
- Reason: A replication with another basis, a soft safeguard with margin 0.99 instead of the hard one, another delay limit or the same holdout family still counts as successful and lifts the series to `eligible_for_owner_review` with export. The specification replicates without tuning.
- Exclusive resources: none

Off-limits: No trial, model call, paid run, network access, live data, deployment or edit of installed copies. No change to `scripts/testing_pilot.py`, `scripts/golden-eval.py`, `scripts/retro_delivery.py`, `scripts/retro_delivery_report.py`, `scripts/obligation_coverage.py` or to existing golden methods. No weaker existing test: a correction of a test needs a stated reason. No new check in the frozen validator inventory.

## Scope
- **In scope:** A digest of the frozen comparison in the report and in the facts of a replication, the use of holdout families across trials, the guide.
- **Out of scope:** Proof that a second project is independent, other gates of the verdict.
- **Target files:** scripts/economics_view.py, scripts/economics_decision.py, scripts/check-economics-report.py, scripts/check-economics-decision.py, docs/WORKFLOW-ECONOMICS.md

## Steps
1. Add failing tests for each single difference: basis, unit, claim, margin, `hard`, confidence, minimum units, set of safeguards, delay limit, interval rule, and the holdout family of the subject or of a counted replication.
2. Add `comparison_digest` to the report: the digest of the frozen basis, unit, safeguards, observation limits and statistical rules that decide support. It leaves out what another project must be free to choose: project, tasks, arm names, seed, sample size, budget, dates, the ordinary release of its control. Decide the exact fields from the design and list them in the guide.
3. A replication with another digest is excluded with its own reason, and its adverse findings keep counting as they do now. A holdout family that the subject or a counted replication used excludes the row with the existing reason.
4. Show the release of the control of each replication in the report and name in the limits that it may differ.

## Acceptance Criteria
- Every single difference in the frozen comparison excludes the replication, and export stays disabled. (covers: AC-13)
- A replication of the same comparison with another project, seed, size, arm names and ordinary release counts. (covers: AC-13)
- A holdout family of the subject or of a counted replication never counts twice. (covers: AC-06)
- An adverse replication with another comparison still counts against the candidate as before. (covers: AC-13)
- All existing tests pass. Every changed assertion is named with its reason.

## Test Plan
- **Level:** unit, integration, contract
- **Quick command:** `python3 -I -B scripts/check-economics-report.py`
- **Scenarios:**
  - AC-13 → Every single difference in the frozen comparison excludes the replication, and export stays disabled.
  - AC-13 → A replication of the same comparison with another project, seed, size, arm names and ordinary release counts.
  - AC-06 → A holdout family of the subject or of a counted replication never counts twice.
  - AC-13 → An adverse replication with another comparison still counts against the candidate as before.
- **Edge cases:** two replications with the same family, order of the rows, safeguards in another order, equal numbers in another spelling, a running replication without a report
