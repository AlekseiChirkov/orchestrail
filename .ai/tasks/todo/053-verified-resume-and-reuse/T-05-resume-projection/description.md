## Goal
Show one resumed coordinator all open operations, spent repair slots, open obligations and next actions without granting anything.

## Context
- Dependencies: T-01 (interfaces recovery-record and recovery-decision)
- Constraints: Python 3.11 standard library with annotations. Synthetic, offline fixtures with an injected clock and no waiting. English files without planning identifiers. The exact record and result shapes are in the parent state under Solution Design → Decision.
- Reason: Checkpoints, repair ledger, delivery record and private journal each know a part. A read-only projection joins them and changes none of them.
- Exclusive resources: none

Off-limits: No second coordinator, no blanket permission to retry, no change to provider authority and no wider repair concurrency. No change to the behavior of existing helper commands, delivery actions or records when the new field is absent. No upgrade of an old receipt, no restored repair attempt and no retry of an unknown outcome. No network, live data, paid run, deployment or edit of installed copies. No new check in the frozen validator inventory.

## Scope
- **In scope:** A pure projection over the output of the checkpoint, repair and delivery status commands, recovery records, an optional coverage record and an optional runtime measurement.
- **Out of scope:** Reading files, writing records, permission for a retry, changes to the checkpoint journal or the repair ledger and a new event registry.
- **Target files:** scripts/recovery_resume.py, scripts/check-recovery-resume.py

## Steps
1. Pin the present behavior of the sources: attempts are separate by role, and spent repair slots come from the ledger after a restart.
2. Accept each document with its digest. A missing document is null with a reason and leads to a stop for the operations that need it.
3. Join operations by the full identity. Evidence for one role never closes the operation of another role, even with equal numbers.
4. Report for each task the last verified intermediate reference and the open obligations. Check a coverage record with `validate_coverage` and use it exactly as the table in the design says: four sets as open obligations, gaps and changed pin states as holds.
5. Copy used slots and limits from the repair status and the unresolved findings from its classification. Without authorized escalation return stop. Never reduce a used count.
6. Order the next actions: read-back of pending effects, then safe checks, then new work. Mark the result as unable to authorize a retry, and compute an input digest.

## Acceptance Criteria
- From the documents of a run that stopped after preparation, the projection returns the last verified reference and every open obligation with its role. (covers: AC-01)
- With the local slot used and no authorized escalation the projection stops, shows one of one used local slot and lists the unresolved findings. A second resume gives the same values. (covers: AC-07)
- Two roles with equal attempt and operation numbers stay two operations. Proof for one leaves the other pending. (covers: AC-11)
- With a settled merge and one repair left, the projection shows no pending effect and exactly one remaining repair. (covers: AC-12)
- Records of all three operation types are read through the validator, and an unknown version is listed as held. (covers: interface:recovery-record)
- Each open operation shows the reason and next action of the decision function without change. (covers: interface:recovery-decision)
- project returns schema version 1 of kind recovery_resume with operations, repair, obligations, holds, next actions, input digest and `authorizes_retry: false`. (covers: interface:resume-projection)

## Test Plan
- **Level:** unit, contract
- **Quick command:** `python3 -I -B scripts/check-recovery-resume.py` (target below 15 seconds)
- **Scenarios:**
  - AC-01 → From the documents of a run that stopped after preparation, the projection returns the last verified reference and every open obligation with its role.
  - AC-07 → With the local slot used and no authorized escalation the projection stops, shows one of one used local slot and lists the unresolved findings. A second resume gives the same values.
  - AC-11 → Two roles with equal attempt and operation numbers stay two operations. Proof for one leaves the other pending.
  - AC-12 → With a settled merge and one repair left, the projection shows no pending effect and exactly one remaining repair.
  - recovery-record → Records of all three operation types are read through the validator, and an unknown version is listed as held.
  - recovery-decision → Each open operation shows the reason and next action of the decision function without change.
  - resume-projection → project returns schema version 1 of kind recovery_resume with operations, repair, obligations, holds, next actions, input digest and `authorizes_retry: false`.
- **Edge cases:** empty documents, missing journal, damaged document, two sources that disagree, coverage record with decision gaps, complete coverage record with pending items, coverage record of another task or an earlier form, coverage output with exit code 2 or 3, changed pin state, closed repair episode, cancelled repair attempt, unknown worker outcome, several pending effects

### Deferred to the final check of the specification
Full contract validator, `scripts/check-controller-step.py`, `scripts/check-repair-episode.py`, `scripts/check-scoped-verification.py`, `scripts/check-delivery-integration.py`, `scripts/check-delivery-handoffs.py`, `scripts/check-delivery-state.py`, `scripts/check-delivery-locks.py`, `scripts/check-delivery-workflows.py`, `scripts/check-delivery-rebuild.py`, `scripts/check-retro-closure.py`, `scripts/check-retro-sweep.py`, `scripts/check-context-tiering.py`, `scripts/check-lint-instructions.py`, `scripts/check-inventory-amendment.py`, `scripts/check-run-tests.py` and all new suites on Python 3.12. Run them once after all leaves and report them as not run until then. The new suites are registered in the last leaf, so the completeness check of `scripts/check-run-tests.py` reports them until then.
