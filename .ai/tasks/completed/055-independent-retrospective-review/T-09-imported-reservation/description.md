## Goal
Let the review judge a trial that a later decision registry has reserved after it has taken over the register.

## Context
- Dependencies: T-08 (command, guide and registration)
- Constraints: Python 3.11 standard library with annotations. Exact integers and Fraction for every amount. Synthetic, offline fixtures with an injected time and no waiting. English files without planning identifiers. Check the type of every container and key before use, and validate before copying, sorting or hashing. Invalid input raises only `ValueError`, and no message contains an unchecked value. Unknown is never zero, absent or permission, and only `True` counts as an answer of a verifier. A result shares no mutable part with its input, and its reasons do not depend on the order of the input. The check of a finished record derives its reasons again and names in its docstring what it takes as stated. No path check raises to the caller of an operation. Each changed expectation of an existing test gets a line `tdd: test amended` with its reason. Exact record shapes, tables, reason codes and worked examples are in the parent state under Solution Design → Decision.
- Reason: After the takeover only the other register reserves trials. Without a reservation record here `conclude` never counts such a trial, so an independently replicated benefit could never be shown.
- Exclusive resources: none

Off-limits: No trial, model call, live review, paid run, network access, live data, deployment or edit of installed copies. No access to the run log, its store or a loader dataset, and no change to `workflows/retro.md`. No change to the modules, records or results of the delivery report, finalization observer, obligation coverage and economic protocol. No review of a report, summary or draft, and no rewrite of a closed task, a saved record or an earlier judgment. No permission, adoption, release or specification number granted by a result. No float in a decision and no new check in the frozen validator inventory.

## Scope
- **In scope:** The reservation record for an imported reserved row, its guards, its pure rule in the trial part, one passage of the guide about the order of a takeover.
- **Out of scope:** New operations, starts or releases of a foreign trial here, automatic handover between registers, changes of budgets.
- **Target files:** scripts/retro_review.py, scripts/retro_trials.py, scripts/check-retro-review.py, scripts/check-retro-trials.py, docs/RETROSPECTIVE-REVIEW.md

## Steps
1. Add failing tests for the whole way: export with trial count 0, reservation in the other register, import of the reserved row, `reserve_trial` here, start and settlement there, import, ruling, the equal settlement here, `conclude`.
2. Put the rule about the row into the trial part as a pure function: state, origin, plan digest, held amount, grant and roles.
3. Let `reserve_trial` use it when the register already has the row from another origin. All guards of the operation stay in force. Write the reservation record without a budget record and without a change of the row.
4. Refuse every other state of the row with its existing reason where one fits.
5. State the limits in the module text and the order in the guide: the other register hands over the reserved row before it starts the trial.

## Acceptance Criteria
- A trial that another register has reserved after the takeover gets its reservation record here while its row is still `reserved`. After import, ruling and the equal settlement its result is judged like one that was reserved here. (covers: AC-16, interface:trial-register)
- The record is refused for a row that is started, unresolved, settled, released or in conflict, for another plan digest and for another held amount. Nothing is written then. (covers: AC-13, AC-16)
- The signal, the safe case, the seal, the hypothesis with its checks, the grant with its roles, the open decision and the single original are checked as for an own reservation. Each of them alone refuses the record. (covers: AC-03, AC-05)
- The record adds no hold, no expense and no trial to the budget. It is possible with `max_trials` 0, and the start here stays refused with `trial_not_local`. (covers: AC-08, interface:trial-register)
- An equal repeat is `unchanged`, another content is a conflict, and a rival writer that starts or changes the row in between makes the call read again and refuse. (covers: interface:review-journal)
- The seal and the hypothesis have a lower journal number than this record, and the module text says that the beginning of the trial itself is a statement of the other register. (covers: AC-14)
- All existing tests pass. Every changed assertion is named with its reason.

## Test Plan
- **Level:** unit, integration, contract
- **Quick command:** `python3 -I -B scripts/check-retro-review.py`
- **Scenarios:**
  - AC-16, interface:trial-register → A trial that another register has reserved after the takeover gets its reservation record here while its row is still `reserved`. After import, ruling and the equal settlement its result is judged like one that was reserved here.
  - AC-13, AC-16 → The record is refused for a row that is started, unresolved, settled, released or in conflict, for another plan digest and for another held amount. Nothing is written then.
  - AC-03, AC-05 → The signal, the safe case, the seal, the hypothesis with its checks, the grant with its roles, the open decision and the single original are checked as for an own reservation. Each of them alone refuses the record.
  - AC-08, interface:trial-register → The record adds no hold, no expense and no trial to the budget. It is possible with `max_trials` 0, and the start here stays refused with `trial_not_local`.
  - interface:review-journal → An equal repeat is `unchanged`, another content is a conflict, and a rival writer that starts or changes the row in between makes the call read again and refuse.
  - AC-14 → The seal and the hypothesis have a lower journal number than this record, and the module text says that the beginning of the trial itself is a statement of the other register.
- **Edge cases:** replication in a second project, trial of an earlier input, vanished signal, second original, conflict between two copies of the row, late import of a started copy after the record, release by the other register after the record, disabled policy, exhausted budget
