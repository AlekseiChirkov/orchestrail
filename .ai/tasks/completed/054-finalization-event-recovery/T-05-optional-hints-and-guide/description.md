## Goal
Tell the observer about a finished delivery without being able to change, delay or fail it, and give the owner one guide for start, repair and rollback.

## Context
- Dependencies: T-04
- Constraints: Python 3.11 standard library with annotations. Synthetic, offline fixtures with an injected clock and no waiting. English files without planning identifiers. The exact shapes, statuses and reason codes are in the parent state under Solution Design → Decision.
- Reason: The critical path is changed last, after recovery without hints is proven.
- Exclusive resources: none

Off-limits: No change to scripts/phase-finalize.py, the finalization journal, its response or any cleanup archive. No finalization is started, repeated or completed by the observer. No synthesized finish response, receipt, completion marker or closure result. A missing proof stays missing. No import or call of the observer from delivery or finalization code, and no change to the results of the existing functions of scripts/delivery_closure.py. No access to the run log, its store or a loader dataset, and no expense, price or resource claim is created, copied or changed. No active behavior without an explicit owner policy. No scheduler, daemon, service, hook, network access, live data, paid run, deployment or edit of installed copies. No deletion of events, proofs, results or hints, and no automatic migration or repair of a damaged or unknown registry. No new check in the frozen validator inventory and no change to its baseline. Only the source guard digests forced by the changed dependency are refreshed. No new stop line in a workflow and no change to the order of finalization or delivery stages.

## Scope
- **In scope:** The `relay` and `managed` commands in their own small script, one optional step in each of the two workflows, the operation guide, the script table, generated references and the registration of all four suites.
- **Out of scope:** Scheduling, live activation, changes of finalization or delivery scripts, `docs/USAGE.md`, always-on files, rules and new stops.
- **Target files:** scripts/retro_hint.py, scripts/retro_observer.py, scripts/check-retro-observer.py, workflows/finalization.md, workflows/deliver-spec.md, docs/FINALIZATION-EVENTS.md, docs/README.md, docs/reference/manifest.json, docs/reference/commands.md, scripts/README.md, scripts/test-set.json, scripts/check-run-tests.py, scripts/check-delivery-closure.py

## Steps
1. Extend `scripts/check-retro-observer.py` with the hint checks and with text checks of both workflows. Confirm that they fail before the change.
2. Add `scripts/retro_hint.py` with the `relay` command. It is separate from the registry code, uses only the standard library, and copies standard input to standard output unchanged. It flushes that output before any other work and then saves the exact bytes and one hint only when they are a complete finish response.
3. Add its `managed` command for a managed delivery. It writes one pointer with checkout and specification path and never copies a receipt.
4. Read the policy path from `ORCHESTRAIL_OBSERVER_POLICY`. Without the variable, an enabled policy and enabled hints nothing is written. Install files without replacement in the private directories, take no lock, stop at a deadline of one second and exit with 0 in every case.
5. Extend `workflows/finalization.md`: only a standalone invocation with the variable set pipes `finish` through the relay with `pipefail`. A dry run and a managed child never use it. Without the variable the command stays as it is.
6. Extend Stage 4 of `workflows/deliver-spec.md`: with the variable set, the parent runs the `managed` command once after the finalization receipt is saved. Its result is ignored. Publication needs no further hint, because the next pass reads the record again.
7. Write `docs/FINALIZATION-EVENTS.md`: policy, start, status, claim and result, triage, retention, repair of a damaged registry, clock confirmation, limits of the evidence, required separate approvals and rollback. Link it from `docs/README.md` and add the eight scripts to `scripts/README.md`. State that a hint without a response digest and without a delivery record stays unresolved in every pass, that `--token` is visible in the local process list, that a busy lock is tried three times without a pause, and what the sweep does not report. State also: "A finished project keeps its entries in the roster, marked `closed`. The registry does not store that an assignment was closed, so without the roster its interruptions are open again and every pass reports `roster_incomplete`." and "Other names in `hints` and `responses` are reported as invalid, except an empty staging file `.report-<32 hex digits>.tmp`."
8. Register `retro-closure`, `retro-events`, `retro-sweep` and `retro-observer` in `scripts/test-set.json`, and extend the ordered unit list and the provisional starting values in `scripts/check-run-tests.py`. Confirm with `python3 -I scripts/check-run-tests.py DeliveredDefinitionTest`.
9. Regenerate the references with `python3 -I scripts/gen-docs.py --write` and confirm with `--check`. Run `python3 -I scripts/check-delivery-workflows.py`.
10. In `setUp` of `scripts/check-delivery-closure.py` switch off background Git maintenance (`maintenance.auto false`, `gc.auto 0`), as the sibling suites do. Change no assertion.
11. Name the cleanup and stacked merge suites as a gate of the final check. The notifications may not be enabled before `check-delivery-cleanup.py`, `check-delivery-integration.py`, `check-finalization-safety.py` and `check-finalization-worktree.py` pass on the integrated revision.
12. Say in the guide that finishes are counted by event ID and not by rows, because a policy entry keeps its own row beside a hint. Say also that the owner puts corrections on the managed candidate if the finish has a delivery record, because a correction on a standalone candidate beside it gives `facts_incomparable`.
13. Correct the comment on the revision in `_registration_order` of `scripts/retro_observer.py`: two proofs with equal facts can reach it when the journal of a registered response was rewritten later, and the result does not change. Change nothing else there.

## Acceptance Criteria
- A hint written by the parent after the saved receipt leads to a provisional event in the next pass, and the later publication updates the same event without another hint. (covers: AC-03)
- With a full disk, a missing directory, a held registry lock, a blocked file and an invalid policy, the relay gives byte-identical output and the exit code of `finish` is unchanged. The bytes are complete before the save starts, and the command ends within its deadline. (covers: AC-09)
- Hints and saved responses use exactly the paths and shapes that the registry directory defines, and removing every hint loses no event whose response, receipt or policy entry is retained. (covers: interface:event-registry)
- The pass reads every hint that the two commands write, and deleting a hint does not change the result for a policy closure. (covers: interface:observer-pass)
- Both workflows name the optional step only under its condition, the managed child and the dry run emit nothing, the stage order is unchanged, and no stop line is added.
- The generated references are current, all four suites are registered, and the guide describes start, repair and rollback without a planning identifier.

## Test Plan
- **Level:** unit, contract, integration
- **Quick command:** `python3 -I -B scripts/check-retro-observer.py` (target below 45 seconds for the whole suite on a busy machine)
- **Second quick command:** `python3 -I scripts/gen-docs.py --check` (about one second)
- **Scenarios:**
  - AC-03 → A hint written by the parent after the saved receipt leads to a provisional event in the next pass, and the later publication updates the same event without another hint.
  - AC-09 → With a full disk, a missing directory, a held registry lock, a blocked file and an invalid policy, the relay gives byte-identical output and the exit code of `finish` is unchanged. The bytes are complete before the save starts, and the command ends within its deadline.
  - event-registry → Hints and saved responses use exactly the paths and shapes that the registry directory defines, and removing every hint loses no event whose response, receipt or policy entry is retained.
  - observer-pass → The pass reads every hint that the two commands write, and deleting a hint does not change the result for a policy closure.
  - Boundary → Both workflows name the optional step only under its condition, the managed child and the dry run emit nothing, the stage order is unchanged, and no stop line is added.
  - Boundary → The generated references are current, all four suites are registered, and the guide describes start, repair and rollback without a planning identifier.
- **Edge cases:** variable set to a missing file, relay with incomplete, failed or non-JSON output, closed standard output, output above the size limit, equal hint written twice, unwritable directory, relay in a project that the policy does not map

### Deferred to the final check of the specification
Full contract validator, `scripts/check-run-tests.py`, `scripts/check-lint-instructions.py`, `scripts/check-phase-finalize.py`, `scripts/check-finalization-safety.py`, `scripts/check-finalization-worktree.py`, `scripts/check-finalization-record.py`, `scripts/check-delivery-cleanup.py`, `scripts/check-delivery-integration.py`, `scripts/check-delivery-rebuild.py`, `scripts/check-delivery-handoffs.py`, `scripts/check-delivery-state.py`, `scripts/check-delivery-cost.py`, `scripts/check-deploy-skills.py` and the new suites on Python 3.12. Run them once after all leaves and report them as not run until then.
