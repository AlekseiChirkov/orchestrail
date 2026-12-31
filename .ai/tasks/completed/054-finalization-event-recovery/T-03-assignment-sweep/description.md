## Goal
Turn authorized assignment metadata into one provisional triage item for each distinct negative, late or missing signal without ever claiming a finish.

## Context
- Dependencies: none
- Constraints: Python 3.11 standard library with annotations. Synthetic, offline fixtures with an injected clock and no waiting. English files without planning identifiers. The exact shapes, statuses and reason codes are in the parent state under Solution Design → Decision.
- Reason: Operational incidents follow producer sequences, not closure proofs, and are judged by their own rules.
- Exclusive resources: none

Off-limits: No change to scripts/phase-finalize.py, the finalization journal, its response or any cleanup archive. No finalization is started, repeated or completed by the observer. No synthesized finish response, receipt, completion marker or closure result. A missing proof stays missing. No import or call of the observer from delivery or finalization code, and no change to the results of the existing functions of scripts/delivery_closure.py. No access to the run log, its store or a loader dataset, and no expense, price or resource claim is created, copied or changed. No active behavior without an explicit owner policy. No scheduler, daemon, service, hook, network access, live data, paid run, deployment or edit of installed copies. No deletion of events, proofs, results or hints, and no automatic migration or repair of a damaged or unknown registry. No new check in the frozen validator inventory and no change to its baseline. Only the source guard digests forced by the changed dependency are refreshed. No new stop line in a workflow and no change to the order of finalization or delivery stages.

## Scope
- **In scope:** One pure function in the existing closure module, review keys, expiry, gaps, conflicts, proposed cursors, links to closures and the digests forced by the changed file.
- **Out of scope:** Storage of keys and cursors, reading of files, policy, command line, any change of the existing closure functions and any expense record.
- **Target files:** scripts/delivery_closure.py, scripts/check-retro-sweep.py, tests/fixtures/validator-runtime/source_guard_exceptions.json, tests/fixtures/validator-runtime/source_guard.py

## Steps
1. Create `scripts/check-retro-sweep.py` with in-memory rosters, signals and closures in the record shapes of the delivery cost report. Pin the results of the existing public functions of the closure module on one small fixture before the change.
2. Add `sweep_assignments` to `scripts/delivery_closure.py`. Import the signal and assignment validators inside the function, so that importing the module for a delivery loads nothing new.
3. Validate every input before a result: project scope, known schema versions, unique identities, positive epochs and sequences, UTC times. Raise `ValueError` for the whole call.
4. Build the review key from project, result ID, attempt, signal revision (writer epoch, sequence) and kind (phase and outcome code). Queue negative and late signals. An equal key with equal bytes is skipped, and one with different bytes goes to `conflicts` without moving a cursor.
5. For an assignment past its deadline without a heartbeat add one item with the synthetic revision (`timeout`, assignment revision), the attempt from the inventory or the reserved `unstarted` marker, kind `expired` and state `interrupted-unconfirmed`.
6. Compare watermarks and expected phases with the received signals and return every missing sequence or final signal as a gap, also when a closure is known.
7. Propose for each result, attempt and epoch the highest contiguous sequence as next cursor. A timeout proposes no cursor. The caller stores reviews and cursors in one step.
8. Link a verified closure to earlier reviews by result ID. Return only identifiers, never an expense value or a changed expense list.
9. Refresh the entries for `scripts/delivery_closure.py` in the source guard exceptions and the manifest digest in the guard, as the README beside them describes. Change no other entry and run the guard.

## Acceptance Criteria
- A lost session without an archive swept twice past expiry gives one provisional triage item and no finish. Sequence one in a new epoch gives a distinct item, and a replay in the same epoch gives none. (covers: AC-13)
- An interrupted assignment with a later verified closure gives one link by result ID. Replaying the cursor adds nothing, and the expense IDs of the inputs are unchanged. (covers: AC-14)
- Two sweeps without proof give one interruption and zero links. Two sweeps with a valid closure give one link, and the signal gap is still returned. (covers: AC-15)
- The function has the signature and result fields of the parent design, changes none of its arguments and gives equal results for permuted lists. (covers: interface:assignment-sweep)
- The pinned results of the existing closure functions are identical, and importing the closure module does not load the usage modules.
- The nested source guard passes with only the entries of the changed dependency and its manifest digest refreshed.

## Test Plan
- **Level:** unit, contract
- **Quick command:** `python3 -I -B scripts/check-retro-sweep.py` (target below 5 seconds for the whole suite)
- **Second quick command:** `python3 -I -B tests/fixtures/validator-runtime/source_guard.py --root .` (about 5 seconds)
- **Existing focused check:** `python3 -B scripts/check-delivery-closure.py`
- **Scenarios:**
  - AC-13 → A lost session without an archive swept twice past expiry gives one provisional triage item and no finish. Sequence one in a new epoch gives a distinct item, and a replay in the same epoch gives none.
  - AC-14 → An interrupted assignment with a later verified closure gives one link by result ID. Replaying the cursor adds nothing, and the expense IDs of the inputs are unchanged.
  - AC-15 → Two sweeps without proof give one interruption and zero links. Two sweeps with a valid closure give one link, and the signal gap is still returned.
  - assignment-sweep → The function has the signature and result fields of the parent design, changes none of its arguments and gives equal results for permuted lists.
  - Boundary → The pinned results of the existing closure functions are identical, and importing the closure module does not load the usage modules.
  - Boundary → The nested source guard passes with only the entries of the changed dependency and its manifest digest refreshed.
- **Edge cases:** heartbeat exactly at the deadline, assignment never started, two attempts of one result, equal result ID in another project, sequence gap, epoch lower than the last one, closure without a matching result, empty roster

### Deferred to the final check of the specification
Full contract validator, `scripts/check-run-tests.py`, `scripts/check-lint-instructions.py`, `scripts/check-phase-finalize.py`, `scripts/check-finalization-safety.py`, `scripts/check-finalization-worktree.py`, `scripts/check-finalization-record.py`, `scripts/check-delivery-cleanup.py`, `scripts/check-delivery-integration.py`, `scripts/check-delivery-rebuild.py`, `scripts/check-delivery-handoffs.py`, `scripts/check-delivery-state.py`, `scripts/check-delivery-cost.py`, `scripts/check-deploy-skills.py` and the new suites on Python 3.12. Run them once after all leaves and report them as not run until then. `scripts/check-run-tests.py` reports the new suites as unregistered until the last leaf registers them.
