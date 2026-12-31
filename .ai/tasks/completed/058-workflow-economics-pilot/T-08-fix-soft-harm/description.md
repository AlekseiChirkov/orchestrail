## Goal
Withhold support when the candidate shows more harm than the control under any safeguard, also under a soft one.

## Context
- Dependencies: T-07 (the reviewed command with the complete view)
- Constraints: Python 3.11 standard library with annotations. Exact integers and Fraction for every amount, rate and bound. Synthetic, offline fixtures that do not depend on the clock. English files without planning identifiers. The rules of the recorded design stay as they are except for the change named here.
- Reason: A confirmatory series with harm in 3 of 24 candidate blocks and in no control block reaches `local_only` with a broad claim, because only hard safeguards are compared and the precision check compares only the limit with the margin. The specification requires no deterioration on any safeguard, and the recorded assumption makes a worse soft safeguard `inconclusive`.
- Exclusive resources: none

Off-limits: No trial, model call, paid run, network access, live data, deployment or edit of installed copies. No change to `scripts/testing_pilot.py`, `scripts/golden-eval.py`, `scripts/retro_delivery.py`, `scripts/retro_delivery_report.py`, `scripts/obligation_coverage.py` or to existing golden methods. No weaker existing test: a correction of a test needs a stated reason. No new check in the frozen validator inventory.

## Scope
- **In scope:** The comparison of observed harm in the view, its reason in the verdict, the check of a finished report, replications that carry the reason, the guide.
- **Out of scope:** New statistics, other margins, the treatment of hard losses, which stay a failure.
- **Target files:** scripts/economics_view.py, scripts/economics_decision.py, scripts/check-economics-report.py, scripts/check-economics-decision.py, docs/WORKFLOW-ECONOMICS.md, scripts/README.md

## Steps
1. Add failing tests of the outcome for one absolute and one comparative soft safeguard with more harmed blocks of the candidate than of the control.
2. Compare the share of harmed independent blocks of the candidate with that of the control for every safeguard, for absolute and comparative claims alike. More harm gives the existing adverse reason of a worse safeguard and the outcome `inconclusive`. Use one existing reason if it fits, otherwise add one code to the ordered table.
3. Keep a hard loss as `failure` with its arm. An unknown count still withholds support by its own reason.
4. Let a replication with this reason count against the candidate as a worse safeguard does, and let `validate_savings_view` derive the reason from the report.
5. Say in the guide and module text what is compared, for which arms, and that harm of the shadow under a soft safeguard is shown and does not decide. Correct the two rows of the protocol in the script index, which name amendments that do not exist: it is the single repeat of a block.

## Acceptance Criteria
- More harmed candidate blocks than control blocks under a soft safeguard give `inconclusive` with an adverse reason, for absolute and comparative claims. (covers: AC-11)
- Equal or less harm of the candidate under a soft safeguard keeps support, and one harm under a hard safeguard keeps `failure`. (covers: AC-11)
- A replication with more harm under a soft safeguard counts against the candidate, and a later revision cannot lose the finding. (covers: AC-13)
- A finished report without this reason but with its events is refused by the check. (covers: interface:savings-view)
- All existing tests pass. Every changed assertion is named with its reason.

## Test Plan
- **Level:** unit, integration, contract
- **Quick command:** `python3 -I -B scripts/check-economics-report.py`
- **Scenarios:**
  - AC-11 → More harmed candidate blocks than control blocks under a soft safeguard give `inconclusive` with an adverse reason, for absolute and comparative claims.
  - AC-11 → Equal or less harm of the candidate under a soft safeguard keeps support, and one harm under a hard safeguard keeps `failure`.
  - AC-13 → A replication with more harm under a soft safeguard counts against the candidate, and a later revision cannot lose the finding.
  - interface:savings-view → A finished report without this reason but with its events is refused by the check.
- **Edge cases:** one harmed block more, equal shares with other blocks, teams and projects as units, harm only in the shadow, unknown count in one arm, several safeguards of which one is worse
