## Goal
Close the gaps between the operations that only a whole life of a review shows, so that no summary, audit or trial rests on something the journal already contradicts.

## Context
- Dependencies: T-09 (reservation record of an imported trial)
- Constraints: Python 3.11 standard library with annotations. Exact integers and Fraction for every amount. Synthetic, offline fixtures with an injected time and no waiting. English files without planning identifiers. Check the type of every container and key before use, and validate before copying, sorting or hashing. Invalid input raises only `ValueError`, and no message contains an unchecked value. Unknown is never zero, absent or permission, and only `True` counts as an answer of a verifier. A result shares no mutable part with its input, and its reasons do not depend on the order of the input. The check of a finished record derives its reasons again and names in its docstring what it takes as stated. No path check raises to the caller of an operation. Each changed expectation of an existing test gets a line `tdd: test amended` with its reason. Exact record shapes, tables, reason codes and worked examples are in the parent state under Solution Design → Decision.
- Reason: A summary accepts a task whose newest input has an undecided critical finding, and it leaves out the known cost of interrupted work. The author can audit an own judgment. A confirmed critical miss of the audit reaches no other reader. A decision without a critic and a later seal close the event as a conflict. The budget of the cohort and the remaining trials of a hypothesis are recorded and never enforced.
- Exclusive resources: none

Off-limits: No trial, model call, live review, paid run, network access, live data, deployment or edit of installed copies. No access to the run log, its store or a loader dataset, and no change to `workflows/retro.md`. No change to the modules, records or results of the delivery report, finalization observer, obligation coverage and economic protocol. No review of a report, summary or draft, and no rewrite of a closed task, a saved record or an earlier judgment. No permission, adoption, release or specification number granted by a result. No float in a decision and no new check in the frozen validator inventory.

## Scope
- **In scope:** Guards of `summarize`, `scan`, `status`, `draw_audit`, `record_audit`, `seal`, `conclude` and `reserve_trial`, derived from existing records.
- **Out of scope:** New record kinds, new stores, changes to saved records, the reading operation for decisions, the guide.
- **Target files:** scripts/retro_review.py, scripts/retro_review_records.py, scripts/retro_review_results.py, scripts/retro_audit.py, scripts/retro_trials.py, scripts/retro_summary.py, scripts/check-retro-review.py, scripts/check-retro-audit.py, scripts/check-retro-trials.py, scripts/check-retro-summary.py

## Steps
1. Add failing tests for each reproduction of the review of the whole specification.
2. Refuse a summary while the newest input of an event of its tasks has an undecided finding, or while an event that was reviewed without a task is now linked to a task of the scope and no input with this task was decided. `scan` lists the second kind of event.
3. Check the reviewer of an audit with the same role check as the critic. An answer of an excluded worker that was saved earlier stays visible and does not count as audited.
4. Derive from the journal that a confirmed missed level opens its event until a later input was decided, and show it in `status`, `scan` and `summarize`.
5. Refuse a seal for an input that was decided without a critic, without a record and without a conflict. Treat a repeated conclusion that differs only in its measured duration as unchanged.
6. Enforce the remaining trials of the hypothesis and the budget of the cohort at a new reservation.

## Acceptance Criteria
- No summary is issued for a task whose event has a newer input with an undecided finding, whatever the earlier decision was, and `conclude` opens the way again. (covers: AC-09, AC-05)
- The known cost of interrupted work that is later linked to a task of the scope is either part of the summary or the summary is refused with a reason, and `scan` lists the event until it was reviewed with its task. (covers: AC-09, AC-15)
- An author, coordinator or experimenter gets no audit packet and no counted answer. (covers: AC-18)
- A confirmed missed level is visible in `status` and `scan` and holds back a new summary until a later input was decided. A withdrawn answer has no effect, and the audited judgment is unchanged. (covers: AC-10, AC-18)
- A seal after a decision without a critic is refused without a conflict, a further input revision gives a sealed review, and a repeated conclusion with another duration is unchanged. (covers: AC-14, interface:review-operations)
- A new trial is refused when the hypothesis has no remaining trial or when the holds and expenses of the cohort would exceed its budget. An accepted imported trial and the repeat of the last hypothesis stay possible as before. (covers: AC-08)
- All existing tests pass. Every changed assertion is named with its reason.

## Test Plan
- **Level:** unit, integration, contract
- **Quick command:** `python3 -I -B scripts/check-retro-review.py`
- **Scenarios:**
  - AC-09, AC-05 → No summary is issued for a task whose event has a newer input with an undecided finding, whatever the earlier decision was, and `conclude` opens the way again.
  - AC-09, AC-15 → The known cost of interrupted work that is later linked to a task of the scope is either part of the summary or the summary is refused with a reason, and `scan` lists the event until it was reviewed with its task.
  - AC-18 → An author, coordinator or experimenter gets no audit packet and no counted answer.
  - AC-10, AC-18 → A confirmed missed level is visible in `status` and `scan` and holds back a new summary until a later input was decided. A withdrawn answer has no effect, and the audited judgment is unchanged.
  - AC-14, interface:review-operations → A seal after a decision without a critic is refused without a conflict, a further input revision gives a sealed review, and a repeated conclusion with another duration is unchanged.
  - AC-08 → A new trial is refused when the hypothesis has no remaining trial or when the holds and expenses of the cohort would exceed its budget. An accepted imported trial and the repeat of the last hypothesis stay possible as before.
- **Edge cases:** several events of one task, a finding that vanished in the newest input, an event linked to another task later, an audit of a decision that was replaced, a miss confirmed twice, a cohort budget in another unit, trials of one cohort in two registers, a rival writer before each record
