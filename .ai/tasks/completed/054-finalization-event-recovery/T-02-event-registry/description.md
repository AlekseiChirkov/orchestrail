## Goal
Keep one durable event for each project, task and generation, with exactly one accepted result for each version, across races, crashes and replays.

## Context
- Dependencies: none
- Constraints: Python 3.11 standard library with annotations. Synthetic, offline fixtures with an injected clock and no waiting. English files without planning identifiers. The exact shapes, statuses and reason codes are in the parent state under Solution Design → Decision.
- Reason: Uniqueness, ordering and leases form one transactional format and must be reviewed together.
- Exclusive resources: none

Off-limits: No change to scripts/phase-finalize.py, the finalization journal, its response or any cleanup archive. No finalization is started, repeated or completed by the observer. No synthesized finish response, receipt, completion marker or closure result. A missing proof stays missing. No import or call of the observer from delivery or finalization code, and no change to the results of the existing functions of scripts/delivery_closure.py. No access to the run log, its store or a loader dataset, and no expense, price or resource claim is created, copied or changed. No active behavior without an explicit owner policy. No scheduler, daemon, service, hook, network access, live data, paid run, deployment or edit of installed copies. No deletion of events, proofs, results or hints, and no automatic migration or repair of a damaged or unknown registry. No new check in the frozen validator inventory and no change to its baseline. Only the source guard digests forced by the changed dependency are refreshed. No new stop line in a workflow and no change to the order of finalization or delivery stages.

## Scope
- **In scope:** Registry file, lock, immutable proof and result files, registration order, generations, leases, results, effects, clock rule and damaged or unknown versions.
- **Out of scope:** Reading of closure evidence, policy, sweep, triage content, command line, hints, documentation and suite registration.
- **Target files:** scripts/retro_events.py, scripts/check-retro-events.py

## Steps
1. Create `scripts/check-retro-events.py` with a builder for closure proof records written by hand in the frozen shape. Do not import the closure verifier. Use an injected time and an injected token source, and no sleep.
2. Add `scripts/retro_events.py` with `Registry(directory)`. Require an absolute directory with mode 0700, owned by the user, outside every Git directory and outside the log store. Reuse `check_directory` and `open_private`. Take the exclusive lock without waiting and return `busy` when another writer holds it.
3. Read `registry.json` strictly. A missing file in a new directory is an empty registry. Damaged JSON, unknown fields, an unknown schema version or a missing referenced file refuses every write and names the file.
4. Install proof bytes under their SHA-256 with `open_publication_file` and `install_publication_file`, then replace the registry once through a synchronized temporary file. An existing file with equal bytes is reused, and different bytes are a conflict.
5. Implement `register(proof, now)`. Compute the event ID from the canonical project, task and generation. Compare fact sets by inclusion and return `created`, `superseded`, `unchanged` or `reconciliation_required`.
6. Advance the generation only for a different closure identity whose creation time is after a verified reopening of the latest generation. Otherwise record `reopening_unproven` and keep the event.
7. Implement `claim(event_id, version, now, lease_seconds)` with a fresh random token and a stored UTC expiry. Only the current pending version without an unsettled effect can be leased.
8. Implement `save_result` and `acknowledge`. Saving stores the exact result bytes and digest under the active token. Acknowledgement checks version, token and stored digest. An equal repeated acknowledgement returns the saved result.
9. Implement `start_effect` and `settle_effect`. Starting needs the active token. Settling needs an evidence digest and stays possible after expiry, so that an owner can close an uncertain effect.
10. Implement `recover(now)`. An expired lease with a stored result becomes done. One without a result returns to pending only without an unsettled effect.
11. Store the highest accepted time. An earlier time sets `clock_uncertain`, and claims and recovery return that status until `confirm_clock` with the expected registry revision resets it and limits open leases to their original duration.
12. Test every write boundary with an injected failure and two processes that register the same proof at once. Keep process starts below ten.

## Acceptance Criteria
- Registering one verified proof creates a single pending event with version 1, and `snapshot` shows it after a new open. (covers: AC-01)
- Two processes that register the same proof, followed by a third registration with relocated paths, leave one event with one ID and one version. A writer that finds the lock held returns `busy` without a write and succeeds on retry. (covers: AC-05)
- After a crash between result storage and acknowledgement, recovery at expiry marks the version done with the saved digest. A stale token cannot save, acknowledge or start an effect on a newer version, and the registry bytes stay equal. (covers: AC-07)
- A defect fact creates a new version of the old event. A later closure after a proven reopening creates generation 2 with another event ID, and one without that proof creates nothing. (covers: AC-08)
- A superset registered during a lease makes the old token invalid and leaves the successor pending under the original event ID. (covers: AC-11)
- Replaying an earlier subset after the terminal version is done returns `unchanged`, and nothing becomes pending. (covers: AC-12)
- Every operation has the statuses of the parent design, and a refused operation changes no file of the registry. (covers: interface:event-registry)

## Test Plan
- **Level:** unit, contract, integration
- **Quick command:** `python3 -I -B scripts/check-retro-events.py` (target below 15 seconds for the whole suite)
- **Scenarios:**
  - AC-01 → Registering one verified proof creates a single pending event with version 1, and `snapshot` shows it after a new open.
  - AC-05 → Two processes that register the same proof, followed by a third registration with relocated paths, leave one event with one ID and one version. A writer that finds the lock held returns `busy` without a write and succeeds on retry.
  - AC-07 → After a crash between result storage and acknowledgement, recovery at expiry marks the version done with the saved digest. A stale token cannot save, acknowledge or start an effect on a newer version, and the registry bytes stay equal.
  - AC-08 → A defect fact creates a new version of the old event. A later closure after a proven reopening creates generation 2 with another event ID, and one without that proof creates nothing.
  - AC-11 → A superset registered during a lease makes the old token invalid and leaves the successor pending under the original event ID.
  - AC-12 → Replaying an earlier subset after the terminal version is done returns `unchanged`, and nothing becomes pending.
  - event-registry → Every operation has the statuses of the parent design, and a refused operation changes no file of the registry.
- **Edge cases:** equal facts with different finish bytes, incomparable sets, facts after abandonment, expiry exactly at the instant, clock moved backwards, expired lease with an unsettled effect, full disk before and after each file, truncated registry, unknown version, wrong permissions, symbolic link, result digest changed on disk

### Deferred to the final check of the specification
Full contract validator, `scripts/check-run-tests.py`, `scripts/check-lint-instructions.py`, `scripts/check-phase-finalize.py`, `scripts/check-finalization-safety.py`, `scripts/check-finalization-worktree.py`, `scripts/check-finalization-record.py`, `scripts/check-delivery-cleanup.py`, `scripts/check-delivery-integration.py`, `scripts/check-delivery-rebuild.py`, `scripts/check-delivery-handoffs.py`, `scripts/check-delivery-state.py`, `scripts/check-delivery-cost.py`, `scripts/check-deploy-skills.py` and the new suites on Python 3.12. Run them once after all leaves and report them as not run until then. `scripts/check-run-tests.py` reports the new suites as unregistered until the last leaf registers them.
