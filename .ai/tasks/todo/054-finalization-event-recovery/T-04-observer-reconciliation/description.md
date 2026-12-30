## Goal
Let the owner run one explicit pass that recovers every provable event, keeps every gap visible and can be repeated safely.

## Context
- Dependencies: T-01, T-02, T-03
- Constraints: Python 3.11 standard library with annotations. Synthetic, offline fixtures with an injected clock and no waiting. English files without planning identifiers. The exact shapes, statuses and reason codes are in the parent state under Solution Design → Decision.
- Reason: The combined behavior of proofs, registry and sweep is one operation for the owner and carries the integration evidence.
- Exclusive resources: none

Off-limits: No change to scripts/phase-finalize.py, the finalization journal, its response or any cleanup archive. No finalization is started, repeated or completed by the observer. No synthesized finish response, receipt, completion marker or closure result. A missing proof stays missing. No import or call of the observer from delivery or finalization code, and no change to the results of the existing functions of scripts/delivery_closure.py. No access to the run log, its store or a loader dataset, and no expense, price or resource claim is created, copied or changed. No active behavior without an explicit owner policy. No scheduler, daemon, service, hook, network access, live data, paid run, deployment or edit of installed copies. No deletion of events, proofs, results or hints, and no automatic migration or repair of a damaged or unknown registry. No new check in the frozen validator inventory and no change to its baseline. Only the source guard digests forced by the changed dependency are refreshed. No new stop line in a workflow and no change to the order of finalization or delivery stages.

## Scope
- **In scope:** Policy file, identity mapping, reconciliation pass, hint reading, storage of reviews, cursors and links, status output, command line and exit codes.
- **Out of scope:** Writing of hints, workflow text, user documentation, suite registration, scheduling and live use.
- **Target files:** scripts/retro_events.py, scripts/check-retro-observer.py

## Steps
1. Create `scripts/check-retro-observer.py` with one synthetic project that has two mapped worktrees, one cleanup archive, a delivery record and an assignment roster. Pass time, tokens and failures in.
2. Read the `observer_policy` file as a private bounded file. An absent policy, `enabled: false` or unconfirmed retention starts no pass, and an explicit check of one candidate stays available.
3. Map checkouts and task aliases to the project and stable task IDs of the policy. An unmapped or doubly mapped identity is `unresolved`.
4. Implement the pass: read the policy closures, all hints and all saved responses, resolve the last two against the mapped checkouts and tasks of the policy, verify each candidate and register each verified proof. Continue after an unresolved, unavailable or conflicting candidate and keep its cause.
5. Add the `triage`, `links` and `cursors` fields of the registry format. Run the sweep on the policy roster and store reviews, links and next cursors in one registry replacement. A failed replacement leaves both unchanged.
6. Run `recover` and read the policy again before the replacement, so that a withdrawn authorization stops the replay. A changed policy revision returns `inconclusive`.
7. Return one row for each closure with `verified`, `provisional` or `unresolved`, the triage, gap and conflict rows, coverage, duration, the policy revision and a reason for each null.
8. Add the commands `reconcile`, `status`, `check`, `claim`, `save-result`, `acknowledge`, `settle-effect` and `confirm-clock`. Use exit code 0 for a complete pass, 1 for visible gaps or a refused operation, 2 for invalid input and 3 for a busy or unavailable registry.
9. Test the joined shapes: every proof of the closure verifier is accepted by the registry without conversion, and every verified proof is accepted by the sweep as a closure.
10. Compare one pass with an equal repeated pass, a pass after each injected interruption, and the input digests before and after. Stop the observer, keep the registry and show that the manual binding of the delivery report still works on the same fixture.

## Acceptance Criteria
- One pass over a verified standalone finish leaves a single pending event, and an equal second pass changes no byte. (covers: AC-01)
- Dry-run, record-only and still validating candidates stay in the pass report and create no event. (covers: AC-02)
- A receipt with interrupted publication gives an event with provisional delivery status, and a later pass with the closure receipt gives the next version of the same event. (covers: AC-03)
- A delivery with all receipts and an open parent run is reported as complete with a provisional cost status. (covers: AC-04)
- Passes from two mapped worktrees and after relocation return the same event ID. (covers: AC-05)
- With no hint and no earlier registration, a pass restores the event of a retained trusted finish and lists the candidate with missing proof as unresolved. (covers: AC-06)
- A policy correction of kind defect updates the old event, and a proven reopening followed by a new closure creates a distinct generation. (covers: AC-08)
- A disabled policy, a busy registry, a full disk and an unreadable file each end the pass with a reported cause, and no delivery or finalization file changes. (covers: AC-09)
- A complete marker and journal without a trusted response stay visible in every pass and can never be claimed. (covers: AC-10)
- Publication evidence found during a lease leaves the successor pending, and the old token is refused through the command. (covers: AC-11)
- An earlier provisional proof replayed by a pass leaves the terminal version done and queues nothing. (covers: AC-12)
- Two passes past expiry store one triage item and no event. A new epoch adds one, and a crash before the replacement repeats the same item once. (covers: AC-13)
- A later finish is linked once to the interrupted result, and the digest of the retained expense records is unchanged. (covers: AC-14)
- Two passes without proof and two with proof store one interruption and then one event, and the signal gap remains in the status output. (covers: AC-15)
- Every proof that the closure verifier returns for the standalone, managed and relocated fixtures is registered without conversion. (covers: interface:closure-proof)
- The commands reach every registry operation, and each refusal gives its documented status and exit code without a write. (covers: interface:event-registry)
- The sweep receives the policy roster and the verified proofs, and its reviews, links and next cursors are stored exactly as returned. (covers: interface:assignment-sweep)
- The pass result and the hint reader have the shapes of the parent design, and a damaged hint is reported without stopping the pass. (covers: interface:observer-pass)

## Test Plan
- **Level:** unit, contract, integration
- **Quick command:** `python3 -I -B scripts/check-retro-observer.py` (target below 20 seconds for the whole suite)
- **Scenarios:**
  - AC-01 → One pass over a verified standalone finish leaves a single pending event, and an equal second pass changes no byte.
  - AC-02 → Dry-run, record-only and still validating candidates stay in the pass report and create no event.
  - AC-03 → A receipt with interrupted publication gives an event with provisional delivery status, and a later pass with the closure receipt gives the next version of the same event.
  - AC-04 → A delivery with all receipts and an open parent run is reported as complete with a provisional cost status.
  - AC-05 → Passes from two mapped worktrees and after relocation return the same event ID.
  - AC-06 → With no hint and no earlier registration, a pass restores the event of a retained trusted finish and lists the candidate with missing proof as unresolved.
  - AC-08 → A policy correction of kind defect updates the old event, and a proven reopening followed by a new closure creates a distinct generation.
  - AC-09 → A disabled policy, a busy registry, a full disk and an unreadable file each end the pass with a reported cause, and no delivery or finalization file changes.
  - AC-10 → A complete marker and journal without a trusted response stay visible in every pass and can never be claimed.
  - AC-11 → Publication evidence found during a lease leaves the successor pending, and the old token is refused through the command.
  - AC-12 → An earlier provisional proof replayed by a pass leaves the terminal version done and queues nothing.
  - AC-13 → Two passes past expiry store one triage item and no event. A new epoch adds one, and a crash before the replacement repeats the same item once.
  - AC-14 → A later finish is linked once to the interrupted result, and the digest of the retained expense records is unchanged.
  - AC-15 → Two passes without proof and two with proof store one interruption and then one event, and the signal gap remains in the status output.
  - closure-proof → Every proof that the closure verifier returns for the standalone, managed and relocated fixtures is registered without conversion.
  - event-registry → The commands reach every registry operation, and each refusal gives its documented status and exit code without a write.
  - assignment-sweep → The sweep receives the policy roster and the verified proofs, and its reviews, links and next cursors are stored exactly as returned.
  - observer-pass → The pass result and the hint reader have the shapes of the parent design, and a damaged hint is reported without stopping the pass.
- **Edge cases:** empty policy lists, alias used by two tasks, hint for an unmapped checkout, duplicate hints, policy changed during the pass, clock uncertain during the pass, registry of an unknown version, roster unavailable, empty roster, one failing candidate between two valid ones

### Deferred to the final check of the specification
Full contract validator, `scripts/check-run-tests.py`, `scripts/check-lint-instructions.py`, `scripts/check-phase-finalize.py`, `scripts/check-finalization-safety.py`, `scripts/check-finalization-worktree.py`, `scripts/check-finalization-record.py`, `scripts/check-delivery-cleanup.py`, `scripts/check-delivery-integration.py`, `scripts/check-delivery-rebuild.py`, `scripts/check-delivery-handoffs.py`, `scripts/check-delivery-state.py`, `scripts/check-delivery-cost.py`, `scripts/check-deploy-skills.py` and the new suites on Python 3.12. Run them once after all leaves and report them as not run until then. `scripts/check-run-tests.py` reports the new suites as unregistered until the last leaf registers them.
