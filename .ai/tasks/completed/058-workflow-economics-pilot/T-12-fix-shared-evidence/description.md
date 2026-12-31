## Goal
Count a replication only with evidence of its own, compare harm in every cell, and say plainly what a finished report cannot prove.

## Context
- Dependencies: T-10 (gaps of delivery reports in the verdict)
- Constraints: Python 3.11 standard library with annotations. Exact integers and Fraction for every amount, rate and bound. Synthetic, offline fixtures that do not depend on the clock. English files without planning identifiers. The rules of the recorded design stay as they are except for the change named here.
- Reason: two replications with an own project, authority and reserve that reuse every technical proof and every paid response of the series give central scope and export. More harm of the candidate in one cell is hidden by harm of the control in another cell, and the broad claim stays allowed. The list of values that the check of a finished report takes as stated reads as complete but is not.
- Exclusive resources: none

Off-limits: No trial, model call, paid run, network access, live data, deployment or edit of installed copies. No change to `scripts/testing_pilot.py`, `scripts/golden-eval.py`, `scripts/retro_delivery.py`, `scripts/retro_delivery_report.py`, `scripts/obligation_coverage.py` or to existing golden methods. No weaker existing test: a correction of a test needs a stated reason. No new check in the frozen validator inventory.

## Scope
- **In scope:** The facts and rows of replications, the comparison of harm by cell, the limits of the check of a finished report, the guide.
- **Out of scope:** New evidence kinds, a proof of origin for finished reports, a change of the comparison terms.
- **Target files:** scripts/economics_view.py, scripts/economics_decision.py, scripts/economics_ledger.py, scripts/workflow-economics.py, scripts/check-economics-report.py, scripts/check-economics-decision.py, scripts/check-economics-ledger.py, docs/WORKFLOW-ECONOMICS.md

## Steps
1. Propose the interface first: which digests and IDs of a finished report identify its evidence (technical proofs, coverage records, provider responses, delivery sets), how a trial shows them as facts without new private data, and which IDs are only local names that may be equal by chance.
2. Add failing tests: a replication that shares one proof or one paid response with the subject, two replications that share one with each other, and honest replications with equal local names.
3. Exclude such a trial from the successes with a reason of its own. The rule is symmetric and does not depend on order or naming. A failure still counts as a failure.
4. Add failing tests for more harm of the candidate in one cell beside harm of the control in another one, also with unknown counts, several strata, team and project blocks. List such a cell as losing, which withholds only the broad claim, as for the other safeguards.
5. State in the module and the guide that a finished report proves its own consistency and no absent flag, and that only the view computed from the records shows every flag. Keep the named values as examples, not as a complete list.

## Acceptance Criteria
- A replication that shares a technical proof, a coverage record, a delivery or a paid response with the series or with a counted replication is no success, and the report names the reason. (covers: AC-13)
- Honest replications keep their scope, also when local names are equal, and an adverse replication still counts. (covers: AC-13)
- A cell with more harmed blocks of the candidate than of the control is listed as losing and withholds the broad claim. (covers: AC-26)
- Guide and module say that a finished report does not prove the absence of a flag. A test shows one accepted report without its flag for each kind that was found. (covers: interface:savings-view)
- All existing tests pass. Every changed assertion is named with its reason.

## Test Plan
- **Level:** unit, integration, contract
- **Quick command:** `python3 -I -B scripts/check-economics-report.py`
- **Scenarios:**
  - AC-13 → A replication that shares a technical proof, a coverage record, a delivery or a paid response with the series or with a counted replication is no success, and the report names the reason.
  - AC-13 → Honest replications keep their scope, also when local names are equal, and an adverse replication still counts.
  - AC-26 → A cell with more harmed blocks of the candidate than of the control is listed as losing and withholds the broad claim.
  - interface:savings-view → Guide and module say that a finished report does not prove the absence of a flag. A test shows one accepted report without its flag for each kind that was found.
- **Edge cases:** a replication given twice under two IDs, a chain of three trials that share evidence in pairs, a replication of an earlier shape, a series without any provider response, a control without known counts
