## Goal
Save the intent before a worker dispatch or a check starts, and run or reuse a check through the existing helper within the two-launch limit.

## Context
- Dependencies: T-01 (interfaces recovery-record and recovery-decision), T-02 (interface runtime-pin)
- Constraints: Python 3.11 standard library with annotations. Synthetic, offline fixtures with an injected clock and no waiting. English files without planning identifiers. The exact record and result shapes are in the parent state under Solution Design → Decision.
- Reason: The verification helper publishes a receipt only after a run and does not record undeclared inputs. A wrapper closes both gaps and leaves the helper unchanged.
- Exclusive resources: none

Off-limits: No second coordinator, no blanket permission to retry, no change to provider authority and no wider repair concurrency. No change to the behavior of existing helper commands, delivery actions or records when the new field is absent. No upgrade of an old receipt, no restored repair attempt and no retry of an unknown outcome. No network, live data, paid run, deployment or edit of installed copies. No new check in the frozen validator inventory.

## Scope
- **In scope:** The private journal, intent before launch, the extended snapshot, the call of the verification helper, launch and refresh counts, quarantine of conflicting bytes.
- **Out of scope:** Changes to the verification helper or its receipts, provider operations, the repair ledger and a verdict of the review.
- **Target files:** scripts/recovery_records.py, scripts/check-recovery-records.py

## Steps
1. Create the journal `orchestrail-recovery` in the Git common directory on first use with private modes. Reuse the safe directory, lock and no-replace publication helpers that exist.
2. Save each record revision as one file that is never replaced. Serialize writers by operation key and expected revision. Move conflicting bytes to quarantine, report them and keep the saved revision.
3. Save a prepared record before a worker dispatch or a check launch. If the write fails, start nothing.
4. Build the extended snapshot: input digest of the helper, declared ignored files, tools, policy, requirements, command, environment and runtime pin. A value that cannot be determined is null with a reason.
5. Bind a finished receipt reference to its snapshot. Ask the helper for reuse only when a bound snapshot equals the current one. An older receipt without a snapshot stays as it is and leads to a fresh run.
6. Call `scoped-verification.py run` unchanged, with `--reuse` only as decided. Take the result, the refusal reasons and the start fact from its output. Never read a receipt as an own reuse authority.
7. Count launches for each check of a review reference, and input changes for each review reference, from the journal. A first request of a second check must not see the launches of another check, because a counted launch without record and receipt stops as uncertain. Supply an unusable receipt with its state and never leave it out. Save times with a fraction of a second, so that evidence lies strictly after the last saved step. An actual reuse or a proven non-start uses no launch. A possible start without usable evidence stops the review.
8. After an interruption read the journal again before any launch. Return the decision, the receipt reference, the open operation and `independent_review: required`.

## Acceptance Criteria
- After an interruption between the saved intent and the end of a check or worker dispatch, a new process reads the operation, its last verified reference and its open obligations from the journal. (covers: AC-01)
- With a declared check, a published review record and an unchanged snapshot the helper reports reuse, no check process starts, and the result still requires the independent review. (covers: AC-02)
- A change in one ignored but declared file, policy, command or requirement at the same HEAD, or a receipt that was made under another pin, starts one fresh check. At two launches the result is a blocker without a verdict. (covers: AC-03)
- A damaged receipt is refused and leads to a fresh run with full review scope. After an uncertain earlier launch no check starts. (covers: AC-04)
- A refreshed check whose dependency changes again starts no third process, and the review holds the blocker. (covers: AC-09)
- With a moved helper or changed profile neither reuse nor a launch happens, and the saved intent stays readable. (covers: AC-14)
- Every saved revision validates as a recovery record, and a wrong expected revision writes nothing. (covers: interface:recovery-record)
- Reuse, rerun and stop come only from the decision function, and the helper is called exactly as decided. (covers: interface:recovery-decision)
- The state of the runtime measurement is part of every snapshot, and unknown disables reuse. (covers: interface:runtime-pin)
- run_check and prepare_operation keep the intent before any process starts, and list_operations returns the latest valid revision of each operation in a stable order. (covers: interface:recovery-journal)

## Test Plan
- **Level:** integration, contract, unit
- **Quick command:** `python3 -I -B scripts/check-recovery-records.py` (target below 25 seconds)
- **Scenarios:**
  - AC-01 → After an interruption between the saved intent and the end of a check or worker dispatch, a new process reads the operation, its last verified reference and its open obligations from the journal.
  - AC-02 → With a declared check, a published review record and an unchanged snapshot the helper reports reuse, no check process starts, and the result still requires the independent review.
  - AC-03 → A change in one ignored but declared file, policy, command or requirement at the same HEAD, or a receipt that was made under another pin, starts one fresh check. At two launches the result is a blocker without a verdict.
  - AC-04 → A damaged receipt is refused and leads to a fresh run with full review scope. After an uncertain earlier launch no check starts.
  - AC-09 → A refreshed check whose dependency changes again starts no third process, and the review holds the blocker.
  - AC-14 → With a moved helper or changed profile neither reuse nor a launch happens, and the saved intent stays readable.
  - recovery-record → Every saved revision validates as a recovery record, and a wrong expected revision writes nothing.
  - recovery-decision → Reuse, rerun and stop come only from the decision function, and the helper is called exactly as decided.
  - runtime-pin → The state of the runtime measurement is part of every snapshot, and unknown disables reuse.
  - recovery-journal → run_check and prepare_operation keep the intent before any process starts, and list_operations returns the latest valid revision of each operation in a stable order.
- **Edge cases:** journal directory with wrong modes, symbolic link in the store, two writers, interrupted publication, conflicting bytes, unknown version in the store, receipt that existed before the journal, undefined check, helper unavailable, start error, check ended by a signal, input change during the run, journal files that must not change the input digest

### Deferred to the final check of the specification
Full contract validator, `scripts/check-controller-step.py`, `scripts/check-repair-episode.py`, `scripts/check-scoped-verification.py`, `scripts/check-delivery-integration.py`, `scripts/check-delivery-handoffs.py`, `scripts/check-delivery-state.py`, `scripts/check-delivery-locks.py`, `scripts/check-delivery-workflows.py`, `scripts/check-delivery-rebuild.py`, `scripts/check-retro-closure.py`, `scripts/check-retro-sweep.py`, `scripts/check-context-tiering.py`, `scripts/check-lint-instructions.py`, `scripts/check-inventory-amendment.py`, `scripts/check-run-tests.py` and all new suites on Python 3.12. Run them once after all leaves and report them as not run until then. The new suites are registered in the last leaf, so the completeness check of `scripts/check-run-tests.py` reports them until then.
