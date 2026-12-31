## Goal
Decide from retained bytes alone whether one finalization was accepted, and return its immutable proof or the exact missing evidence.

## Context
- Dependencies: none
- Constraints: Python 3.11 standard library with annotations. Synthetic, offline fixtures with an injected clock and no waiting. English files without planning identifiers. The exact shapes, statuses and reason codes are in the parent state under Solution Design → Decision.
- Reason: The trust boundary between a completed-looking archive and a trusted finish is reviewed before anything is registered.
- Exclusive resources: none

Off-limits: No change to scripts/phase-finalize.py, the finalization journal, its response or any cleanup archive. No finalization is started, repeated or completed by the observer. No synthesized finish response, receipt, completion marker or closure result. A missing proof stays missing. No import or call of the observer from delivery or finalization code, and no change to the results of the existing functions of scripts/delivery_closure.py. No access to the run log, its store or a loader dataset, and no expense, price or resource claim is created, copied or changed. No active behavior without an explicit owner policy. No scheduler, daemon, service, hook, network access, live data, paid run, deployment or edit of installed copies. No deletion of events, proofs, results or hints, and no automatic migration or repair of a damaged or unknown registry. No new check in the frozen validator inventory and no change to its baseline. Only the source guard digests forced by the changed dependency are refreshed. No new stop line in a workflow and no change to the order of finalization or delivery stages.

## Scope
- **In scope:** Candidate and proof shapes, standalone and managed evidence, relocated evidence in the cleanup archive, delivery status, parent run observation, corrections and reason codes.
- **Out of scope:** Registry, leases, sweep, policy file, command line, hints, documentation and suite registration.
- **Target files:** scripts/retro_closure.py, scripts/check-retro-closure.py

## Steps
1. Create `scripts/check-retro-closure.py` with builders for one synthetic project in a temporary directory: finish response, journal, state file, delivery record and cleanup archive. Load the module by path and let every test fail, not error, while the file is absent. Build the journal once for the class and change copies of it.
2. Add `scripts/retro_closure.py` with `verify_candidate(candidate, read_bytes)`. The caller supplies the bounded private reader. The module runs no Git command and never calls `phase-finalize.py`.
3. Validate the candidate strictly: exact fields, known mode, nonempty identities and absolute paths. Malformed input raises `ValueError` before any result.
4. For the standalone mode require the response fields that `accepted_finish` requires: command finish, status complete, complete true, the canonical journal path below the recorded root, the revision as SHA-256 of the exact journal bytes, and equal manifest, knowledge changes, outcomes and resolution paths. Reject a response whose status is `ready`, which a dry run returns even for a completed journal.
5. For the managed mode take the finalization receipt from the delivery record through `load_filed_record`, check the record identity against the task and apply the same checks to the receipt.
6. Validate the journal with `validate_journal_document` against its recorded project root, which may no longer exist. Find relocated bytes only through a cleanup archive manifest whose worktree and file digests match. Require the unique finalization marker and the `original_state_sha256` of the journal over the normalized state file.
7. Build the sorted fact set: closure identity, each command attempt, each managed stage receipt, a complete terminal report, abandonment and corrections. Keep the journal digest, paths and the parent run as metadata outside the set.
8. Derive the delivery status `not_managed`, `provisional`, `complete` or `abandoned`. Complete needs the stage complete, a complete terminal report and one valid receipt for each required stage, with a closure outcome `published` or `verified-no-op`. An open parent run never changes it.
9. Bind a correction to its finish revision, decision `defect` or `reopened`, authority, evidence digest and time. Return every failure as a fixed reason code, with `finish_response_missing` for a complete marker and journal without a response.
10. Add a table that runs `accepted_finish` and `verify_candidate` on the same live fixture and requires the same verdict for a valid finish, a missing response, a changed journal digest, a changed outcome and an incomplete marker.

## Acceptance Criteria
- A trusted complete response with a matching stable journal and a unique marker returns `verified` and one proof whose finish revision is the journal digest. (covers: AC-01)
- A dry-run response, a tracked finalization record alone and an archived task still in validation each return `unresolved` without a proof. (covers: AC-02)
- A saved finalization receipt followed by an interrupted publication returns a verified finish with delivery status `provisional`. (covers: AC-03)
- Verified development, integration, finalization and a published or verified-no-op closure return delivery status `complete` while an open parent run is reported apart. Removing any one receipt gives `provisional`. (covers: AC-04)
- The same completion read from two mapped worktrees and from the cleanup archive returns equal identity, facts and finish revision. (covers: AC-05)
- A retained trusted finish is verified after the original worktree is gone. A missing or changed archive file leaves the candidate unresolved with its reason. (covers: AC-06)
- A defect correction adds one fact to the old closure. A reopened correction is accepted only with authority, evidence digest and a time after that finish. (covers: AC-08)
- A complete marker and journal without a trusted response return `unresolved` with `finish_response_missing` and no proof. (covers: AC-10)
- The returned record has exactly the closure proof shape of the parent design, and the verdicts equal those of `accepted_finish` on every row of the comparison table. (covers: interface:closure-proof)

## Test Plan
- **Level:** unit, contract
- **Quick command:** `python3 -I -B scripts/check-retro-closure.py` (target below 10 seconds for the whole suite)
- **Scenarios:**
  - AC-01 → A trusted complete response with a matching stable journal and a unique marker returns `verified` and one proof whose finish revision is the journal digest.
  - AC-02 → A dry-run response, a tracked finalization record alone and an archived task still in validation each return `unresolved` without a proof.
  - AC-03 → A saved finalization receipt followed by an interrupted publication returns a verified finish with delivery status `provisional`.
  - AC-04 → Verified development, integration, finalization and a published or verified-no-op closure return delivery status `complete` while an open parent run is reported apart. Removing any one receipt gives `provisional`.
  - AC-05 → The same completion read from two mapped worktrees and from the cleanup archive returns equal identity, facts and finish revision.
  - AC-06 → A retained trusted finish is verified after the original worktree is gone. A missing or changed archive file leaves the candidate unresolved with its reason.
  - AC-08 → A defect correction adds one fact to the old closure. A reopened correction is accepted only with authority, evidence digest and a time after that finish.
  - AC-10 → A complete marker and journal without a trusted response return `unresolved` with `finish_response_missing` and no proof.
  - closure-proof → The returned record has exactly the closure proof shape of the parent design, and the verdicts equal those of `accepted_finish` on every row of the comparison table.
- **Edge cases:** empty or oversized files, invalid JSON, duplicate marker, marker inside a code fence, unknown schema version, symbolic link, response for another task, record of another project, two archives of one worktree, abandoned delivery, terminal report `blocked`

### Deferred to the final check of the specification
Full contract validator, `scripts/check-run-tests.py`, `scripts/check-lint-instructions.py`, `scripts/check-phase-finalize.py`, `scripts/check-finalization-safety.py`, `scripts/check-finalization-worktree.py`, `scripts/check-finalization-record.py`, `scripts/check-delivery-cleanup.py`, `scripts/check-delivery-integration.py`, `scripts/check-delivery-rebuild.py`, `scripts/check-delivery-handoffs.py`, `scripts/check-delivery-state.py`, `scripts/check-delivery-cost.py`, `scripts/check-deploy-skills.py` and the new suites on Python 3.12. Run them once after all leaves and report them as not run until then. `scripts/check-run-tests.py` reports the new suites as unregistered until the last leaf registers them.
