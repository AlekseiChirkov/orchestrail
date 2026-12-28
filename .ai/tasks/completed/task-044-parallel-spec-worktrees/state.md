spec_path: .ai/specs/completed/044-parallel-spec-worktrees.md
contract_version: 0.9.0
flow: full
branch_model: per-composite
adr: .ai/adr/0062-task-unknown-parallel-spec-worktrees.md (Provisional)

## Phases
- discovery: complete
- execution: complete
- validation: in-progress

## Integration checks

The owner authorized integration into main and scoped runtime evidence for this session
on 2026-12-27. Defer heavy tests and live deployment until all portfolio implementations exist.
The independent recovery checkout preserves the original stack and its starting tip.
The integration candidate f46bb541 incorporates main at 8863e4f8. The combined context
budget initially failed. Moving workspace instructions into an on-demand section restored
the budget. Focused checks passed for context, deployment (3), early deferral and validation
reuse (2), workflow contracts (21), the source guard and task structure (19 passed, 2 skipped).
At that checkpoint full coverage, deployment, integration and archival were pending.

PR #460 integrated the reviewed stack into main at 6f729370 on 2026-12-27.
The merged tree matched its source. The Linux run at 146b12f9 passed all 64 units.
Independent review at 7a26cd43 identified two late archive refusals. The untracked
destination regression failed at prepare and a CRLF link plan recorded the wrong
digest. Both focused checks passed after correction. All 12 pinned-content cases,
146 knowledge cases and 21 delivery workflow checks passed. The follow-up also
addresses the T-06 through T-09 Do Now proposals below, including separate
tests for changed or missing files during storage and a stash-only detached tip.
Combined verification and formal task validation remain open.
The source checkout, active consumer sessions and live installation remain unchanged.

## Task Analysis

→ archived to state-archive.md


### Assumptions
- Base of the stack → `origin/main` at `26651210`; the local `main` is behind and belongs to the owner's checkout (source: user, ADR-0062)
- Approval → the owner approved the specification and ADR-0062 on 2026-12-25; merge of the implementation and deployment need separate approval (source: user)
- Work location → a separate worktree; the source checkout stays unchanged while it serves live runs (source: specification Notes)
- Defects found in review → repaired without a new question while the approved requirements stay unchanged, test first and with a new independent validation, at most two attempts per subtask; then the owner decides (source: user, 2026-12-25)
- Order of subtasks → the split in the specification Notes, one stacked branch per subtask (source: specification Notes)
- flow: full — gate: 1fail 2fail 3fail 4fail (more than three files, public contracts, several modules, irreversible operations)
- Heavy checks → long suites, the full validator and mass generators run once after the last unit; problems found then get a separate new unit (source: user, 2026-12-26)

## Open Questions (batch)
None

## Solution Design

### Variants
→ archived to state-archive.md

### Decision
Variant 1, chosen by the owner on 2026-12-25 and recorded in ADR-0062. New behaviour goes into small modules for locks, workspaces, numbers, knowledge and cleanup, and the existing session, controller and hook call them.

### Scope
#### In
Locks, overlap rules, worktree lifecycle, numbers, merge order, knowledge rendering, Finalization and closure from a worktree, scoped hook records, CodeGraph, deployment and workflow contracts.
#### Out
Parallel subtasks inside one specification, coordination between clones or machines, automatic conflict resolution, deployment of this change.

### Rejected
→ archived to state-archive.md

### Off-limits
- Do not change the source checkout, deployed copies, or processes, records and locks of live runs.
- Do not weaken git-rails, base branch protection, the forced push ban or exact pull request head checks.
- Do not use `--force`, `git clean`, stash or repository-wide configuration writes in the new behaviour.

### Invariants
- Interface session-locks — sessions obtain the gate, specification, worktree, allocation and integration locks only through the lock module, in the C-3 order, and receive the C-4 refusal fields
- Interface record-overlap — one decision function receives the requesting identity, checkout and operation and returns the blocking record or none under REQ-22 to REQ-25
- Interface workspace-record — the C-2 workspace record in the shared Git directory is the only source of worktree path, home branch, origin, setup and removal data
- Interface number-collision — one read-only function compares numbers added by a stack with a base commit and returns every number that the base holds under another name
- Interface knowledge-rendering — a function of file bytes, ordered deltas, replacements and relocation paths returns rendered bytes or named conflicts and writes nothing
- Interface scoped-records — records of a spec worktree live below a directory named by the SHA-256 of its physical path, and matches are counted there and in the unscoped location together
- Interface closure-attempts — the ordered C-9 attempts in the delivery record hold branch, parent, tree, head, number and state
- Subtask order, test-first evidence, independent review and recovery inside one specification stay unchanged.
- Existing delivery records, unscoped journals and version 1 receipts keep their current meaning.

### Acceptance Criteria
- Every criterion of the specification passes in temporary repositories with real processes where it names them.
- The full contract validator passes on the stack tip.

## Decomposition
- decomposition: complete
- subtasks: T-01, T-02, T-03, T-04, T-05, T-06, T-07, T-08, T-09, T-10, T-11, T-12, T-13

## Subtask Progress

T-01 | Session locks and compatibility gate | atomic-tests: green | atomic-execution: complete | atomic-validation: complete
  last_action: reviewed, DONE — all 5 criteria met, no critical or important finding open
  target_files: scripts/delivery_locks.py, scripts/delivery_state.py, scripts/delivery-session.py, scripts/check-delivery-locks.py, scripts/check-delivery-state.py, scripts/check-run-tests.py, scripts/test-set.json, scripts/deploy-skills.py, scripts/check-deploy-skills.py, scripts/check-context-tiering.py, scripts/check-lint-instructions.py, tests/validator-runtime-oracle.py, tests/fixtures/validator-runtime/inventory-amendment.json, tests/fixtures/validator-runtime/source_guard.py, tests/fixtures/validator-runtime/source_guard_exceptions.json, scripts/selection_checkpoint.py, scripts/testing_evidence.py, scripts/check-testing-evidence.py, docs/audits/2026-11-25-rule-migration-map.md
  blocker: none
  notes: context-packet: implementer none — unavailable; context-packet: implementer successor none — no-packet; context-packet: validator none — unavailable
         tdd: integration — 20 tests, AC coverage 5/5
         tdd: red digest — AC-02 → test_a_second_session_for_one_specification_gets_spec_busy_and_the_holder, test_a_refusal_leaves_the_lock_file_of_the_holder_untouched; AC-03 → test_a_second_session_in_one_worktree_gets_worktree_busy_and_the_holder, test_a_standalone_holder_is_described_without_a_specification, test_every_delivery_mode_takes_the_worktree_lock; AC-28 → test_a_running_earlier_session_refuses_every_new_one, test_earlier_code_is_refused_until_the_last_new_session_ends, test_earlier_code_opens_beside_finished_records_and_files_of_new_sessions, test_the_listing_shows_a_running_earlier_session; AC-35 → test_opposite_request_orders_always_end_with_success_or_a_refusal, test_a_refused_lock_set_releases_the_locks_it_already_took; session-locks → test_sessions_use_kernel_locks_only_through_the_lock_module, test_sessions_for_different_specifications_in_different_worktrees_are_open_together; edge → test_a_killed_holder_frees_every_lock_for_the_next_session, test_lock_files_are_private_describe_the_holder_and_stay_after_release, test_an_unusable_holder_description_is_unknown_and_does_not_free_the_lock, test_a_lock_path_that_is_not_private_refuses_the_session_unchanged, test_a_short_shared_probe_does_not_refuse_a_session, test_the_listing_names_every_held_lock_and_its_holder, test_the_listing_writes_nothing
         tdd: test amended — check-delivery-state.py test_lease_serializes_linked_worktrees — another specification in another worktree is now admitted and the same one refused, because worktree and specification locks replace the exclusive lease (REQ-13, REQ-14)
         tdd: test amended — check-delivery-state.py test_standalone_writer_and_delivery_exclude_each_other_across_worktrees — the standalone writer names the specification, because a writer without one holds only its worktree lock (REQ-13, REQ-14)
         tdd: green — 21 of 21 in check-delivery-locks.py, 57 of 57 in check-delivery-state.py; the 20 frozen tests are unchanged
         tdd: test added — test_a_writer_cannot_name_a_path_outside_the_project_records
         tdd: test amended — check-run-tests.py test_provisional_units_hold_the_starting_values — the new suite is registered with the starting values of a provisional unit; the registration had omitted them
         inventory amendment — the lock module joins the CodeGraph deployment files, their fixtures and the reviewed source fingerprints, because delivery_state.py imports it
         CodeGraph builds take the gate exclusively and are refused while a session is open until T-11; unresolved records keep the old rules until T-02
         architecture: session locks section applied
         review finding (important) — scripts/selection_checkpoint.py:323 — the shared dispatch ledger lost its single writer: two sessions in two worktrees both reserved one row in 32 of 60 trials without --spec and 34 of 60 with different --spec values, and one execution id was lost; the earlier code refused the second session; no later subtask owns this
         acceptance criteria — all 5 met by the listed tests; the finding concerns the Shared resources rule of the specification for selection dispatch ledgers
         verification: review T-01 check none — unavailable
         repair 1 of 2 — owner decision of 2026-12-25: a short exclusive lock around each read and replacement of the dispatch ledger; also refuse a specification path whose letter case differs from the file name
         tdd: repair 1 — integration, 7 tests added in check-delivery-locks.py, existing tests unchanged; full file: 28 run, 6 tests red (11 failures with subtests), 1 skipped
         tdd: repair 1 red digest — dispatch ledger → test_a_request_during_another_reservation_is_stopped_and_reserves_nothing, test_a_request_that_waited_decides_on_the_published_reservation, test_a_receipt_cannot_replace_one_that_another_session_is_storing, test_a_killed_reservation_blocks_no_other_task_and_frees_its_own, test_the_listing_names_a_held_ledger_lock_and_its_holder; spelling → test_a_path_spelled_unlike_its_directory_entry_is_refused
         tdd: repair 1 pin — test_files_whose_names_differ_only_in_case_are_separate_specifications passes before the repair on a case-sensitive volume and is skipped by a probe on the host volume; the spelling refusal test is skipped by the same probe on a case-sensitive volume
         tdd: repair 1 — evidence files, added by the coordinator: 4 tests in check-testing-evidence.py; red before the change: test_evidence_that_another_session_is_still_writing, test_evidence_after_a_killed_writer, test_damaged_evidence_is_restored_and_kept; pin: test_evidence_path_that_is_not_private_is_refused_unchanged
         tdd: repair 1 green — check-delivery-locks.py 28 run, 1 skipped by the volume probe; check-testing-evidence.py 17 of 17; the red tests are unchanged; the review race script reports 0 double reservations and 0 lost execution ids in 60 trials without --spec and 60 with different --spec values
         evidence files — published through a private temporary file and a link that never replaces; a file whose bytes do not match its digest is copied to damaged-<sha256> before it is restored
         check-context-tiering.py fails on this host with the same counts as before the repair (358 failures, 1 error), because its sandboxes find a system Python older than 3.11
         context-packet: validator none — unavailable (repair 1)
         acceptance criteria — all 5 met by the listed tests; the constraint that existing records keep their meaning is not met
         review finding (important) — scripts/delivery_state.py:106 through lookup_delivery at :552 — the spelling check also applies to the path stored in an existing record: a delivery that the earlier code started as CHANGE.md for the file change.md, or with another Unicode form, can no longer be resumed under either spelling; the earlier code resumes it (REQ-49); reproduced
         review — the dispatch ledger finding is closed: 0 double reservations and 0 lost execution ids in 40 trials without --spec and 40 with different --spec values
         verification: review T-01 check none — unavailable
         review (optional, open) — one lock file that is not private makes the whole --locks listing fail without naming the file; a killed evidence writer leaves a private .evidence-* file; until T-02 two open deliveries that both store an intent block the resume of each other
         repair 2 of 2 — recorded specification paths stay accepted and lock under the spelling of the directory entry; only new bindings and standalone --spec refuse another spelling
         tdd: repair 2 — integration, 11 tests in check-delivery-locks.py, each run for letter case and for both Unicode directions (33 runs); existing tests unchanged, the earlier-code setup moved to a shared fixture class; full file: 61 run, 30 red (42 failures with subtests), 1 skipped
         tdd: repair 2 red digest — resume → test_a_draft_record_resumes_and_reconciles_its_write, test_a_record_of_a_later_stage_resumes, test_an_archived_record_resumes_under_both_recorded_paths, test_a_start_without_resume_reopens_the_record_it_names; archival → test_finalization_accepts_the_recorded_archive_path, test_an_interrupted_archive_resumes; exclusion → test_a_resumed_record_excludes_other_sessions_for_its_file, test_an_archived_record_excludes_other_sessions_for_its_file, test_a_writer_for_the_file_excludes_the_resumed_and_the_recovered_record; recovery and abandonment → test_a_recovered_record_excludes_other_sessions_and_can_be_abandoned
         tdd: repair 2 pin — test_an_unresolved_record_refuses_a_new_delivery_for_the_file passes before the repair
         tdd: repair 2 — 2 tests added during implementation and observed red first: test_another_name_of_the_same_file_does_not_change_the_lock, test_a_record_that_disappears_before_the_lock_is_not_created_again; the committed tests are unchanged
         tdd: repair 2 green — check-delivery-locks.py 67 run, 1 skipped by the volume probe; on a case-sensitive image 67 run, 14 skipped by the probes, and the Unicode tests run there; check-delivery-state.py 57 of 57, check-delivery-handoffs.py 60 of 60
         repair 2 — the specification lock and its holder description use the directory entry of the original file, or of the archived file when the original is gone; the spelling refusal applies to standalone --spec and to a binding without a record, and the lease repeats it under its locks before it creates a record
         known limit — after Finalization moved a file to the spelling of its record, that checkout locks the recorded spelling, while a worktree that still has the original file locks the original one; this needs two worktrees with different file states, and sessions in one worktree still exclude each other
         for T-02 — the check for a specification that already belongs to a delivery compares spellings: a record without an intent under another spelling of the same file does not stop a new delivery, in the earlier code and now
         tdd: test amended — check-lint-instructions.py test_migrated_sections_name_current_readers_and_evidence — new digest of the migration map, which gained a row for the historical invocation value in the lock suite fixture
         context-packet: validator none — unavailable (repair 2)
         acceptance criteria — all 5 met; both earlier important findings are closed: 0 double reservations and 0 lost execution ids in 400 rounds, and earlier records with another spelling resume, recover and can be abandoned
         Do Later: measure the lock suite and replace its provisional 5 second estimate, 206 s were observed at a load average above 30
         Optional: name the unusable file in a --locks failure and list the other locks; remove .evidence-* files of killed writers; print an escaped form of the name in the spelling refusal, because two Unicode forms look equal
         verification: review T-01 check none — unavailable
         dispatch — no selection-dispatch reservation was made before the workers of this subtask started; found after closure, no ledger entry was written afterwards
  branch: feat/session-locks
  base_branch: main
  base_commit: 26651210d3775e3d1c3a5fafcda0f6bc3f842bf3
  commits: f037ff747abd21c9f28d4bd8bcb7d75100401941, 72550b6ed3d7f9b26d0fadde7ed135dad2ea3220, 8c737a6a27e1ff181ac1e80f9de737ee756ed3b7, 7101b9723dc880d8e4d9859b999fb0a493f9efaa, ce2f620476669435550e2f0ca95fb5f1c17f3899, 3396bf279643e8887482bf68c01ca031e2aae91c, c219f858af5e761e33306bb151118fd6a735e3f7, 2a0da69b8672b616f860746a24d0d6dcb1509d2c, 7ab3a5d01ba8902df348cd246b94f874325676f8, 68940fca5195bdb9aec070d3a7a462890d29177d, a8d45ae3b0d09a880120c78d6da285b6e443698c, 5ef37d0f3193c38f99cbb23f74b76b8278b18492, 8c1d4b480639849d2269c72a8ac8ce62d6a8fd4b
  pr: none

T-02 | Overlap rules for unresolved records | atomic-tests: green | atomic-execution: complete | atomic-validation: complete
  last_action: reviewed, DONE — all 5 criteria met, no critical or important finding open
  target_files: scripts/delivery_state.py, scripts/delivery_controller.py, scripts/check-delivery-state.py, scripts/check-delivery-handoffs.py, scripts/check-delivery-locks.py, scripts/delivery_locks.py, tests/validator-runtime-oracle.py, tests/fixtures/validator-runtime/inventory-amendment.json, tests/fixtures/validator-runtime/source_guard.py, tests/fixtures/validator-runtime/source_guard_exceptions.json
  blocker: none
  notes: context-packet: implementer none — unavailable; from review: compare specification identity by directory entry, not by text — an old record under another spelling, without an open intent, does not refuse a new delivery for the same file (Lease.__enter__, Checkpoints.continuation)
         tdd: integration — 18 tests, AC coverage 5/5; 2 more tests pin refusals that must stay
         tdd: red digest — AC-08 → test_a_killed_development_leaves_other_specifications_free_and_resumes_where_it_stopped, test_an_unresolved_operation_leaves_other_work_in_other_checkouts_free, test_two_deliveries_with_open_operations_resume_together; AC-10 → test_an_unreadable_record_stops_only_new_deliveries, test_an_unreadable_record_refuses_a_merge_and_is_named, test_an_unreadable_record_blocks_the_continuation_and_is_named; AC-27 → test_records_of_the_earlier_version_resume_at_every_stage_beside_each_other; AC-36 → test_a_draft_and_its_development_continue_after_the_base_advances; AC-09 → test_a_pending_merge_leaves_the_development_of_another_specification_free, test_a_pending_merge_refuses_a_merge_into_the_same_base_until_it_is_settled, test_a_pending_effect_refuses_publication_of_the_same_pull_request_or_branch, test_a_pending_effect_refuses_a_closure_branch_of_the_same_name, test_an_unresolved_record_of_another_checkout_is_listed_and_does_not_stop_the_continuation; edge: diverged base → test_a_base_without_the_starting_tip_stops_an_open_draft_and_names_both_tips, test_a_base_without_the_starting_tip_stops_the_start_of_development, test_a_base_without_the_starting_tip_stops_a_resumed_draft_and_development; edge: spelling → test_a_record_without_an_open_operation_refuses_a_new_delivery_for_the_file, test_a_recovery_does_not_continue_with_a_file_that_another_record_owns
         tdd: pins outside RED — test_an_unresolved_operation_admits_only_its_own_delivery_there, test_a_delivery_whose_own_record_is_unreadable_is_not_resumed pass before the change
         tdd: test amended — check-delivery-handoffs.py test_live_session_holds_the_lease_between_commands — the refused base is now one that does not contain the starting tip, because a descendant base is admitted (REQ-59)
         tdd: fixtures extended — the recorder in check-delivery-locks.py also reaches the closure stage and can leave a provider effect; plant in check-delivery-handoffs.py accepts record fields
         evidence gap — output capture unavailable, ORCHESTRAIL_HOME is unset
         tdd: green — check-delivery-state.py 66 of 66, check-delivery-handoffs.py 70 of 70, check-delivery-locks.py 73 run, 1 skipped by the volume probe; the committed tests are unchanged
         tdd: test added — check-delivery-state.py test_a_lost_checkout_or_file_does_not_release_the_specification, written after the code; it passes with the code and fails in a scratch copy whose comparison accepts missing names
         known gap until the integration lock (T-05) — the overlap check and the stored pending effect are separate steps, so two sessions that request a merge into one base at the same moment can both pass; the same holds for two simultaneous publications of one pull request or branch
         missing checkout or specification — spellings that some volumes treat as equal count as one specification, so an unresolved record still refuses the same specification; its former checkout no longer refuses other work
         unreadable record — it stops new deliveries and merges and is named; a resume or a standalone writer continues beside it (REQ-25), and a standalone writer cannot learn whether that record belongs to its checkout
         for T-05 — an integration intent without a pending effect no longer stops merges of other deliveries; the first delivery is then refused at publication because the target moved, until re-planning exists
         for T-05 — the refusal of merges and publications that overlap a pending effect exists as Checkpoints.refuse_publication; the integration lock has to cover the check and the stored effect together
         for T-11 — WriterLease.require_resolved, which CodeGraph index builds use, still refuses on any unresolved record of the repository
         check-delivery-closure.py fails at times while a temporary repository is removed (Directory not empty: .git): 2 of 4 runs with this change, 3 of 9 runs of the committed code before it
         architecture: recovery section applied; context-packet: validator none — unavailable
         acceptance criteria — all 5 met by the listed tests; the frozen tests fail on the product code of the RED commit and pass now; test_a_lost_checkout_or_file_does_not_release_the_specification fails there and under 3 separate mutations of the comparison
         review (optional, open) — a checkout moved to another path no longer matches its unresolved record, so a writer or another specification starts in it, which the earlier code refused; the record stays closed there until the checkout is moved back
         review (optional, open) — a misnamed copy of a record beside it stops the resume of its delivery without naming the copy, as in the earlier code; two earlier records of one file under two spellings both stop until one is abandoned; a NUL character in a recorded root ends the session with a traceback; a repository renamed on the host hides a pending effect stored under its old name; a damaged effect without a number and branch does not refuse a retarget or a closure branch; two deliveries can reserve one closure branch before either creates it
         check-delivery-workflows.py fails 1 of 17 tests (test_owner_invocation_is_the_workflow_authorization), with the same result at base_commit
         Do Later: recognize a moved checkout in the overlap decision (T-03); compare reserved closure branches of other deliveries (T-09)
         Optional: name the misnamed copy in the resume refusal; name the owning record in the "already belongs" refusal; treat a recorded root that cannot be compared as unreadable; compare repository_id beside origin; refuse on a damaged effect without a number and branch
         verification: review T-02 check none — unavailable
  branch: feat/record-overlap
  base_branch: feat/session-locks
  base_commit: a47d08b383bbaf65e181c068729ca8e3f9f86af3
  commits: d082218c74b9f8f043d6e90b7ee8f09a744c5b0a, d68840a20c724bee34052e9ed2e059e8b0a9720e, 23e11f4c57c6d0129acc669b0f05a92f3222cc93, e60e433a1fc2e8a018130e36e7fc49dd751cb332
  pr: none

T-03 | Worktree provisioning and environment | atomic-tests: green | atomic-execution: complete | atomic-validation: complete
  last_action: reviewed, DONE — all 10 criteria met, no critical or important finding open
  target_files: scripts/delivery_workspace.py, scripts/delivery_state.py, scripts/delivery-session.py, scripts/check-delivery-workspace.py, templates/.ai/context/runbook.md, scripts/delivery_locks.py, scripts/check-delivery-handoffs.py, scripts/test-set.json, scripts/check-run-tests.py, scripts/deploy-skills.py, scripts/check-deploy-skills.py, scripts/check-context-tiering.py, scripts/check-lint-instructions.py, tests/validator-runtime-oracle.py, tests/fixtures/validator-runtime/inventory-amendment.json, tests/fixtures/validator-runtime/source_guard.py, tests/fixtures/validator-runtime/source_guard_exceptions.json
  blocker: none
  notes: context-packet: implementer none — unavailable; from review: a checkout that was moved to another path no longer matches its unresolved record in same_checkout (scripts/delivery_state.py), so a standalone writer opens in that working tree; recognize a moved checkout; from review: a bugfix task must keep one specification lock identity in todo and completed
         tdd: integration — 52 tests, AC coverage 10/10
         tdd: red digest — AC-01 → test_two_specifications_are_committed_at_once_and_the_main_checkout_stays_unchanged, test_the_exclude_entry_is_added_once_and_other_content_stays, test_simultaneous_starts_of_one_specification_create_one_worktree, test_a_start_beside_an_open_session_of_the_specification_is_refused, test_a_creation_waits_for_the_allocation_lock; AC-23 → test_a_configured_setup_command_runs_in_the_worktree_and_is_recorded, test_a_failed_setup_stops_the_run_before_development_and_keeps_the_worktree, test_a_runbook_without_a_usable_setup_command_is_reported_as_not_configured, test_a_setup_result_is_stored_only_for_a_workspace_and_only_when_it_is_valid, test_a_session_lost_before_the_setup_leaves_the_setup_to_the_next_start; AC-24 → test_missing_environment_files_are_named_and_never_copied, test_only_the_first_worktree_warns_about_commands_from_the_repository_root; AC-32 → test_a_suitable_linked_worktree_is_adopted, test_an_unsuitable_linked_worktree_stays_unchanged_and_a_new_one_is_created, test_a_worktree_of_another_specification_is_not_adopted, test_a_linked_worktree_that_another_session_uses_is_not_adopted; AC-33 → test_an_occupied_target_path_is_named, test_an_existing_home_branch_without_a_record_is_named, test_a_base_that_tracks_the_worktree_directory_stops_the_start, test_a_worktree_directory_that_leads_elsewhere_stops_the_start, test_a_base_without_the_knowledge_base_stops_the_start, test_an_origin_that_cannot_be_reached_stops_the_start, test_a_specification_that_only_the_current_checkout_holds_is_named, test_a_specification_that_only_its_worktree_holds_is_resolved_there, test_a_name_that_cannot_be_a_branch_stops_the_start, test_a_recorded_workspace_is_not_used_for_another_base; AC-34 → test_an_in_place_delivery_needs_no_state_of_the_local_base_branch, test_a_run_holds_every_participating_checkout_and_creates_no_worktree, test_an_unresolved_delivery_in_a_participating_checkout_stops_the_run, test_an_unusable_repository_set_is_refused_and_named; AC-40 → test_a_missing_worktree_is_created_again_only_when_the_owner_names_its_path, test_a_worktree_without_a_registration_returns_on_its_home_branch, test_a_detached_or_locked_registration_stops_the_recreation, test_a_recreated_worktree_lets_recovery_settle_the_pending_merge; AC-41 → test_a_drafted_specification_survives_the_move_to_the_live_base, test_a_divergence_stops_the_delivery_and_is_named; AC-42 → test_different_repository_sets_of_one_specification_exclude_each_other, test_the_state_directory_defaults_to_the_home_directory; workspace-record → test_the_workspace_record_describes_the_worktree_and_is_private, test_a_repeated_start_returns_the_recorded_worktree_with_its_commits, test_a_damaged_workspace_record_is_named, test_a_delivery_of_the_earlier_version_keeps_its_checkout, test_a_delivery_record_names_its_workspace_record_and_copies_nothing, test_a_delivery_stops_when_the_workspace_record_names_another_checkout; edge: killed start → test_a_start_that_was_killed_during_the_creation_is_completed, test_a_start_that_was_killed_before_the_creation_uses_the_live_base, test_an_interrupted_start_does_not_take_what_differs_from_its_record; edge: ended lifecycle → test_a_removed_worktree_starts_again_from_the_live_base, test_a_home_branch_with_other_commits_is_not_used_again; edge: moved checkout → test_a_moved_linked_worktree_keeps_its_unresolved_delivery, test_a_moved_repository_keeps_the_unresolved_delivery_of_its_main_checkout; edge: bugfix identity → test_a_bugfix_task_keeps_one_specification_in_both_task_directories
         evidence gap — output capture unavailable, ORCHESTRAIL_HOME is unset; full file: 52 run, 80 failures with subtests, no errors
         decided by the coordinator — a multi-repository session repeats --repo <directory>; the provisioning reply has a setup field with command, command_sha256 and required, or null; both are recorded in contract C-1
         before the test commit the coordinator moved one digest out of an f-string expression, because Python 3.11 cannot parse a backslash there; no assertion changed; continuation context-packet: implementer successor none — no-packet
         tdd: green — check-delivery-workspace.py 52 of 52, the committed file is unchanged; check-delivery-state.py 66 of 66, check-delivery-handoffs.py 70 of 70, check-delivery-locks.py 73 run, 1 skipped by the volume probe; full validator exit 0, 2 skipped
         tdd: test amended — check-delivery-handoffs.py test_an_unresolved_record_of_another_checkout_is_listed_and_does_not_stop_the_continuation — its planted record now has the checkout name of another worktree; without it the record could belong to the current checkout at an earlier path and has to stop the session; every assertion is unchanged
         evidence gap — output capture unavailable, so no green output digest; Python 3.11 syntax checked only with ast.parse(feature_version), run with 3.13
         a base fetch is tried up to 4 times, because Git refuses one of two simultaneous updates of the origin reference
         known limit — a start killed while Git still writes the files of the new worktree leaves an incomplete one; the repeated start refuses it and names the path
         check-delivery-workflows.py fails 1 of 17 tests and check-context-tiering.py has 358 failures and 1 error, the counts recorded before this change; the full check-run-tests.py needs Linux and was not run, its 5 definition tests pass
         architecture: worktree section, session locks and moved checkouts applied; context-packet: validator none — unavailable
         acceptance criteria — not fully met: AC-33 (sparse main checkouts and NFD names are refused only after the branch, worktree and record exist), AC-40 (a killed or failed re-creation); the other criteria are met by the listed tests
         review finding (important) — scripts/delivery_workspace.py:323-330, 515-545 — a re-creation killed while Git writes files stays ready; the next start, a standalone session and a resume accept the partial worktree, whose index lists every file as deleted; reproduced
         review finding (important) — scripts/delivery_workspace.py:532, 539-541 — the registration is removed before the worktree is added, so a failed or killed re-creation forgets the working branch and the repeated one uses the home branch; reproduced
         review finding (important) — scripts/delivery_workspace.py:443-471 — a start killed during the checkout leaves a registration that Git locked; after the directory is deleted the start is still refused, and no message names git worktree unlock and prune; the recorded known limit is graded too low; reproduced
         review finding (important) — scripts/delivery_workspace.py:440-454 — a sparse main checkout and NFD names of the specification or a parent directory fail the final check after every write, with a general message, and each retry fails; reproduced
         review finding (important) — scripts/delivery_state.py:942, 967-974, 1117 — a missing or damaged workspace record stops resume, recovery and abandonment of its delivery, and a pending merge then blocks its base for all deliveries; reproduced
         review finding (important) — scripts/delivery_state.py:573, 590 — an unresolved record of the earlier version whose linked worktree was removed and pruned stops the main checkout and older worktrees for other specifications (REQ-22); reproduced
         review — the amended test in check-delivery-handoffs.py passes unamended at 7ef176a9 and fails unamended now; the amendment is justified for a moved main checkout and hides the REQ-22 narrowing for removed worktrees, which no test covers
         review (optional, open) — a removed setup line keeps an earlier setup failure in force; the message for a missing worktree does not mention a move, and a re-creation after a repository rename uses the old location; an interrupted adoption whose worktree is gone cannot continue; two specifications with one stem can share a worktree after a killed start; a reused Git worktree name stops an unrelated checkout; an abandoned delivery followed by a new run is not fast-forwarded; a second phase cannot adopt a worktree while the home branch exists; an uncommitted edit of a tracked specification is not reported
         review evidence — RED replayed at 7ef176a9: 52 of 52 tests fail; now check-delivery-workspace.py 52 of 52, check-delivery-state.py 66 of 66, check-delivery-handoffs.py 70 of 70, check-delivery-locks.py 73 run, 1 skipped; full validator exit 0, 2 skipped
         verification: review T-03 check none — unavailable
         decided by the coordinator — REQ-22 stands: an earlier record stops another checkout only with positive evidence that it belongs there; the earlier instruction to refuse an ambiguous record contradicted it and is withdrawn; a main checkout moved with an unresolved earlier record is a recorded limit
         tdd: red digest (review repair) — killed or failed re-creation → test_a_killed_recreation_is_continued_on_the_working_branch, test_a_failed_recreation_keeps_the_working_branch_for_the_next_one, test_a_recreation_killed_while_git_writes_files_is_never_used_before_it_finished; killed start → test_a_start_killed_while_git_writes_files_finishes_after_the_named_owner_step, test_an_owner_lock_stops_a_start_that_was_killed_while_git_wrote_files; refusal before a write → test_a_sparse_main_checkout_stops_every_creation_before_a_write, test_a_specification_with_decomposed_letters_gets_its_worktree, test_a_repository_below_a_directory_with_decomposed_letters_gets_its_worktrees; lost workspace record → test_a_delivery_is_abandoned_without_a_usable_workspace_record, test_a_repeated_start_rebuilds_a_missing_workspace_record_from_the_delivery, test_a_missing_workspace_record_lets_recovery_settle_the_pending_merge, test_a_damaged_workspace_record_lets_recovery_settle_the_pending_merge; REQ-22 → test_a_removed_worktree_stops_only_its_own_specification, test_an_older_worktree_with_the_same_directory_name_is_another_checkout; owner messages → test_a_setup_failure_ends_with_the_setup_command_of_the_runbook, test_a_worktree_that_was_moved_works_again_after_the_named_owner_step
         tdd: pins outside RED — test_a_recovery_needs_the_recorded_checkout_of_this_repository, test_a_start_rebuilds_nothing_for_a_checkout_that_is_not_registered pass before the change
         tdd: test amended — test_a_moved_repository_keeps_the_unresolved_delivery_of_its_main_checkout — the earlier-record half now expects admission of other specifications and refusal of its own, because REQ-22 stands; the new-format half is unchanged
         tdd: test restored — check-delivery-handoffs.py test_an_unresolved_record_of_another_checkout_is_listed_and_does_not_stop_the_continuation has its bytes of 7ef176a9 again and fails with the current code
         tdd: green (review repair) — check-delivery-workspace.py 70 of 70 and check-delivery-handoffs.py 70 of 70, both files as committed; no test changed during the repair
         repair — the workspace record is intended with the optional field recreate (the branch to check out) from before the first Git write of a re-creation until its worktree is verified; then it has its earlier bytes
         repair — real kills before and after worktree unlock and worktree remove, and before worktree add, for a start and for a re-creation: the repeated command finished each time (scratch script, not committed)
         known limit — a main checkout that moved with an unresolved record of the earlier version admits sessions of other specifications
         architecture: session, worktree and moved-checkout paragraphs applied for the repair; context-packet: second validator none — unavailable
         evidence gap (review repair) — output capture unavailable, ORCHESTRAIL_HOME is unset; Python 3.11 syntax checked only with ast.parse(feature_version)
         acceptance criteria (second review) — AC-33 is not fully met: a start from a locked linked worktree is refused after its writes; the other criteria are met by the listed tests
         review finding (important) — scripts/delivery_workspace.py:544, 600, 618, 629, 647 — a clean linked worktree that is locked with git worktree lock counts as suitable; the run writes the intended record, creates the home branch and switches the worktree, and only then refuses because of the lock; sessions in that worktree and every start of the specification stay refused, and after the worktree is removed neither a start nor --recreate can continue; isolated agent worktrees of Claude Code are locked (docs/analysis/2026-12-08-claude-capability-probe.md); present before the repair too; reproduced
         review — the six earlier important findings are closed; the optional item about an interrupted adoption whose worktree is gone is graded too low while the locked worktree finding is open
         review (optional, open) — a re-creation reports setup.required false although installed dependencies are gone; a kill before Git writes HEAD of a new registration ends in a refusal without a step; the delete step is also printed for an original directory that was put back after a failed re-creation; files that a fresh checkout shows as modified repeat the delete step without end; an interrupted fast-forward is reported only as a changed path; a lost workspace record together with a lost directory needs manual Git steps; a copied repository inherits the unresolved record of its main checkout; a linked worktree with a merge in progress is refused after the record is written
         review evidence — check-delivery-workspace.py 70 of 70, check-delivery-state.py 66 of 66, check-delivery-handoffs.py 70 of 70, check-delivery-locks.py 73 run, 1 skipped; full validator exit 0, 2 skipped; repair tests replayed at e86cbede: 21 run, 48 failures with subtests; kills beside each Git write and 60 kills at random moments recovered with the main checkout unchanged
         verification: second review T-03 check none — unavailable
         decided by the coordinator — a linked worktree that is locked or has an unfinished Git operation is unsuitable for adoption, so the run creates its own worktree and leaves that one alone; a re-creation needs the setup command again
         tdd: red digest (second review) — unsuitable worktrees → test_a_locked_linked_worktree_stays_unchanged_and_a_new_one_is_created, test_a_linked_worktree_with_an_unfinished_operation_stays_unchanged, test_a_linked_worktree_with_a_leftover_git_lock_file_stays_unchanged, test_a_worktree_that_is_locked_while_its_start_waits_stays_unchanged; stopped adoption → test_a_stopped_adoption_whose_worktree_is_gone_gets_its_own_worktree, test_a_stopped_adoption_whose_worktree_changed_gets_its_own_worktree, test_a_stopped_adoption_that_holds_the_home_branch_continues_after_the_named_step, test_a_home_branch_that_is_not_free_stops_a_stopped_adoption; setup after a re-creation → test_a_recreated_worktree_needs_its_setup_again; directory without the creation mark → test_an_original_directory_that_was_put_back_is_never_marked_for_deletion, test_the_directory_of_a_killed_start_is_never_marked_for_deletion_when_git_finished_it; registration without HEAD → test_a_registration_without_a_head_is_finished_after_the_named_owner_step; late refusals → test_a_base_that_spoils_its_own_checkout_can_be_repaired_on_the_base, test_an_interrupted_move_to_the_live_base_continues_after_the_named_owner_step, test_a_killed_start_names_the_worktree_that_holds_its_home_branch
         tdd: pins outside RED (second review) — test_a_killed_adoption_is_finished_while_its_worktree_matches, test_an_adoption_that_stopped_between_the_branch_and_the_switch_continues, test_an_unchanged_directory_that_was_put_back_finishes_the_recreation, test_a_failed_start_is_finished_by_the_next_one pass before the change
         built by hand, no real kill — a registration without HEAD, and a home branch that Git created before it moved HEAD
         tdd: green (second repair) — check-delivery-workspace.py 89 of 89 and check-delivery-handoffs.py 70 of 70, both files as committed; no test changed during the repair
         repair — an unfinished creation whose directory is gone moves its home branch forward to the live base; the optional record field moved_from holds the earlier tip until the worktree is ready
         repair — real kills beside each Git write of starts, re-creations and adoptions, beside update-ref, inside the fast-forward and at random moments continued with the printed steps (scratch scripts, not committed)
         check-delivery-closure.py ended with 1 cleanup error of its temporary directory in 2 of 4 runs at a host load above 100 and passed 21 of 21 in the others; no assertion failed and it does not load the changed module
         architecture: worktree section, data model and adoption contract applied for the second repair; context-packet: third validator none — unavailable
         evidence gap (second repair) — output capture unavailable, ORCHESTRAIL_HOME is unset; Python 3.11 syntax checked only with ast.parse(feature_version)
         acceptance criteria (third review) — all 10 met; the seven earlier important findings are closed
         review evidence (third review) — check-delivery-workspace.py 89 of 89, check-delivery-state.py 66 of 66, check-delivery-handoffs.py 70 of 70, check-delivery-locks.py 73 run, 1 skipped; full validator exit 0; the three classes with the new tests replayed at 12d9ebd5: 24 run, 46 failures with subtests; the test files are unchanged since that commit
         review experiments (third review) — kills before and after each writing Git command of starts, adoptions, re-creations and reused branches, a second kill during the continuation with a moved base, and 55 kills at random moments: every start continued or named a working step, and the main checkout stayed unchanged (scratch scripts, not committed)
         review (optional, open) — the workspace-diverged refusal prints commands that discard owner edits when only files that the base also changed are edited, although no move was interrupted; it warns before the commands, as contract C-2 says; reproduced
         review (optional, open) — a start that always fails, for example because a required filter does not work in linked worktrees, leaves an intended record that also refuses the in-place delivery of that specification, and a start with a mistaken base refuses the right one; only deleting the record by hand helps, and the cleanup conditions in C-7 would not end such a record; reproduced for an intended record
         review (optional, open) — a leftover lock file of the home branch or of ORIG_HEAD and an ignored file in the way end in a refusal without a cause; a directory that was moved away shares the Git data of the new worktree at its former path; a start from a suitable linked worktree does not name a draft that only the main checkout holds; when the base replaced a file by a directory, one printed removal command reports an error, but the repeated start works; a rewound base leaves an unfinished start on the old tip
         Do Later: let the owner end a workspace record without a delivery (T-10); print restore commands only for content that equals the old or the new tip
         Optional: name the cause when Git refuses a branch update or a fast-forward; name a draft of the main checkout before an adoption; say that a directory that was moved away no longer has its own Git data
         verification: review T-03 check none — unavailable
  branch: feat/spec-worktrees
  base_branch: feat/record-overlap
  base_commit: fb0a1c219d3090eb55dc4b7fc5335897a030032f
  commits: bdfeb792a3022b15c63feae40baa2edfcb772ff5, 7ef176a99198eea42f854adbff4a7ec9715eebf0, 91d437d9fd8e7a7475effb1c94f78649df25d7fa, 602409559308dd3a397d88fcd4527a224ad8a955, 1ba6fa6384148ad40ad26a58f469a139dcde381d, edf08ae77c81ab9997ab730a27a4e796c4dbe647, e86cbede7b4822b7d4f8c6b80d4d9f03cfb0bff0, 49ecb84fd1b221a071b73321dc5efd9149d8a64a, 71d7641e2975a89b5aefcf4f77137418f397430d, 397adb4ed229ed75167b20124023aa5bee28b1ad, 12d9ebd57635b67a8912452f51493eb8a5caf897, 4a018c0313d97adc2aa6f848203cdf066e9d144a, f2f327a70059c8e80f417b41650578b49d03ee83
  pr: none

T-04 | Number reservation | atomic-tests: green | atomic-execution: complete | atomic-validation: complete
  last_action: reviewed, DONE — both criteria met, the findings of the first review are closed, no critical or important finding open
  target_files: scripts/delivery_numbers.py, scripts/delivery-session.py, scripts/check-delivery-numbers.py, scripts/test-set.json, scripts/check-run-tests.py, scripts/delivery_locks.py, scripts/delivery_state.py, tests/validator-runtime-oracle.py, tests/fixtures/validator-runtime/inventory-amendment.json, tests/fixtures/validator-runtime/source_guard.py, tests/fixtures/validator-runtime/source_guard_exceptions.json
  blocker: none
  notes: context-packet: implementer none — unavailable
         tdd: integration — 26 tests, AC coverage 2/2
         tdd: red digest — AC-17 → test_simultaneous_reservations_get_different_numbers_above_every_known_number, test_a_reservation_exceeds_the_numbers_of_every_source; AC-18 → test_a_number_that_the_base_gained_under_another_name_is_a_collision, test_every_collision_of_a_stack_is_returned, test_a_number_that_the_base_held_before_the_stack_is_a_collision, test_the_same_entry_on_the_base_is_no_collision, test_a_moved_or_renamed_form_of_one_entry_is_no_collision, test_the_task_of_a_specification_does_not_collide_with_a_bugfix, test_a_collision_is_refused_with_its_code_and_both_names, test_a_commit_that_cannot_be_read_is_never_reported_as_free_of_collisions; edge → test_a_reservation_counts_the_commits_of_a_missing_worktree, test_a_directory_that_cannot_be_listed_stops_the_reservation, test_numbers_are_padded_by_kind_and_grow_past_their_width, test_only_the_names_of_a_kind_give_it_a_number, test_a_reservation_is_stored_privately_beside_the_earlier_ones, test_a_session_killed_during_its_reservation_frees_the_lock_and_keeps_a_stored_number, test_a_damaged_reservation_file_is_refused_and_never_replaced, test_a_reservation_file_that_is_not_private_is_refused, test_a_reservation_directory_that_is_not_private_is_refused, test_an_unusable_slug_is_refused_before_a_write, test_an_incomplete_or_mixed_request_is_a_usage_error_before_a_write, test_a_root_outside_a_repository_is_refused, test_a_busy_allocation_lock_is_reported_with_its_holder_after_the_limit, test_a_session_of_an_earlier_version_stops_a_reservation, test_a_reservation_succeeds_beside_open_sessions_and_changes_no_checkout, test_a_damaged_delivery_record_does_not_stop_a_reservation
         evidence gap — output capture unavailable, ORCHESTRAIL_HOME is unset; full file: 26 run, 122 failures with subtests, no errors; Python 3.11 syntax checked only with ast.parse(feature_version)
         tdd: subtests outside RED — the 10 refused requests of test_an_incomplete_or_mixed_request_is_a_usage_error_before_a_write are usage errors before the change too; the test fails through its accepted request
         tdd: reading — a task directory with the number and name of a specification in the same tree belongs to that specification, so it collides with no bugfix; the two kinds are numbered independently
         tdd: interface — delivery_numbers.collisions(root, point, head, live_tip) returns rows with kind, number, added and existing; refuse_collisions with the same arguments raises Blocked with code number-collision
         tdd: tests added in GREEN — test_a_date_in_a_name_is_no_number, test_a_slug_that_turns_its_number_into_a_date_is_refused and test_a_date_in_a_name_is_no_collision failed against the first version of the code; test_names_with_any_bytes_keep_their_numbers, test_a_file_name_that_is_no_text_keeps_its_number and test_the_check_reads_no_missing_object_from_the_network passed from the start
         tdd: green — check-delivery-numbers.py 32 run, 3 subtests skipped, because this volume stores only names that are text; the 26 committed tests are unchanged
         decided by the coordinator — names that begin with a date (YYYY-MM-DD) carry no number, in the sources and in the collision check
         measured — one reservation takes 0.25 s with 300 local and 300 origin branches, 0.13 s of it for the start of the command; the number of Git commands does not grow with the branches
         evidence gap (GREEN) — output capture unavailable; run with Python 3.13 on macOS only
         check-run-tests.py CompletenessTest.test_the_repository_is_complete fails for 13 scripts that are no units; none belongs to this subtask
         architecture: numbers section applied; context-packet: validator none — unavailable
         acceptance criteria — AC-17 partial: untracked numbers in the main checkout of a submodule are missed; AC-18 met for the function, its use before a merge belongs to T-05
         review finding F1 (important) — scripts/delivery_numbers.py:154 (known_numbers) — Git lists the main checkout of a submodule, or of a repository with a separate Git directory, under its Git directory, so the files of the requesting checkout are never read: with an untracked 006-draft in a submodule a reservation returns 006 without a refusal (C-6, REQ-35); a linked worktree that was moved with mv has the same cause; reproduced
         review (optional, open) — a missing tree object of .ai/specs reads as an empty directory in the reservation and in the collision check; a reservation file at 4 MiB (about 23000 entries) is stored and then refused as damaged; --repository-id 0 is accepted beside --allocate
         for T-05 — pass the point, head and live tip of each pull request (Entry.point): 342 merges of the real history give no false collision with the merge base, but the start of a whole stack reports ADR 0054, which that stack renamed after its first part was merged
         verification: review T-04 check none — unavailable
         tdd: red digest (review repair) — listed checkouts → test_the_asking_checkout_is_listed_under_any_path_that_git_reports, test_the_main_checkout_of_a_submodule_is_listed_for_its_linked_worktree, test_a_configured_main_checkout_is_listed_for_a_separate_git_directory, test_a_main_checkout_that_cannot_be_located_stops_the_reservation; missing objects → test_a_missing_directory_object_stops_the_reservation, test_a_missing_directory_object_stops_the_check; read limit → test_a_reservation_file_never_grows_past_its_read_limit; options → test_every_given_option_is_a_usage_error_beside_a_reservation; merge base → test_a_commit_that_is_not_the_merge_base_is_refused
         tdd: pins outside RED (review repair) — test_a_bare_main_repository_stops_nothing, test_the_commit_of_a_checkout_that_is_gone_still_counts, test_a_later_part_that_renames_its_own_merged_record_is_no_collision pass before the change
         tdd: red (review repair) — check-delivery-numbers.py 44 run, 53 failures with subtests, no errors, 3 subtests skipped; the 32 committed tests pass unchanged; output capture unavailable
         tdd: tests added in repair GREEN — test_a_configured_checkout_that_is_not_one_of_the_repository_stops_the_reservation, test_a_separate_git_directory_with_the_usual_name_is_read_where_git_knows_its_checkout and test_an_unreadable_history_is_refused_and_not_fetched failed before the change; test_a_configured_main_checkout_that_is_gone_stops_nothing passed from the start
         tdd: green (review repair) — check-delivery-numbers.py 48 run, 3 subtests skipped; the 44 committed tests are unchanged
         tdd: interface — the second argument of delivery_numbers.collisions and refuse_collisions is now merge_base, verified with git merge-base --all; the live tip must be the commit that the pull request will merge into
         known limit — a separate Git directory named .git, without core.worktree, asked from a linked worktree: Git reports its parent as the main checkout, so untracked numbers of the real one are missed without a refusal; reproduced
         measured (review repair) — one reservation takes 0.30 s with 300 local and 300 origin branches; 8 to 11 Git commands for 1 branch and for 300
         architecture: numbers section updated after the repair; evidence gap — output capture unavailable
         acceptance criteria (second review) — AC-17 met, AC-18 met for the function, its use before a merge belongs to T-05
         review finding F1 — closed, reproduced on the code before the repair and gone after it; the four optional findings of the first review are closed too
         measured (second review) — 458 merges of the real history, 2 with several merge bases: no refusal, 6 collisions in 5 merges, each a real double number
         verification: review T-04 check none — unavailable
  branch: feat/spec-numbers
  base_branch: feat/spec-worktrees
  base_commit: 0dee0349151532c617b344ee8e8581f2759b1d83
  commits: 99c71e22a8cd589b3c8a4e32d4b27acf1a7d2bd9, 081b1de1c0f2f48322fdbefc01cbbdfadd77ccfe, eb47036315e26d23bb60023ce95df9ca44d5fb75, 2f1581a117fe38e58d16cb9a3c730da25f59daea, 5eb961a1618c3883dbc25eef0855c550ef426a22, dc80e39cc0014c02af78796d34dd1209dea68da2, 1f0ad18a434959cf52082695956c55483c1903de
  pr: none

T-05 | Integration lock and moved base | atomic-tests: green | atomic-execution: complete | atomic-validation: complete
  last_action: reviewed, DONE — all 11 criteria met, the findings of two reviews are closed, no critical or important finding open
  target_files: scripts/delivery_controller.py, scripts/delivery_git.py, scripts/delivery_state.py, scripts/delivery-session.py, scripts/testing_candidate.py, scripts/testing_evidence.py, scripts/check-delivery-git.py, scripts/check-delivery-integration.py, scripts/test-set.json, scripts/check-run-tests.py, scripts/delivery_locks.py, scripts/check-delivery-handoffs.py, tests/validator-runtime-oracle.py, tests/fixtures/validator-runtime/inventory-amendment.json, tests/fixtures/validator-runtime/source_guard.py, tests/fixtures/validator-runtime/source_guard_exceptions.json, tests/fixtures/native-reports.json
  blocker: none
  notes: from review: call the number collision check for each pull request with its merge base, its head and the live tip; the start of a whole stack reports false collisions after an earlier part was merged
         from review: with several merge bases the answer can depend on the choice; treat an entry of any merge base as known, or decide and record which one the merge gate passes
         from review: name the restack as the next step when the first part of a stack was squash-merged and a later part renames its record
         context-packet: implementer none — unavailable
         tdd: integration — 34 tests, AC coverage 11/11
         tdd: red digest — AC-04 → test_two_processes_merge_one_after_the_other_and_the_second_plans_on_the_new_tip; AC-05 → test_a_merge_request_without_the_lock_is_refused_and_stores_nothing, test_a_released_lock_allows_no_further_merge_request, test_a_closure_merge_needs_the_lock; AC-06 → test_waiting_for_checks_leaves_the_lock_to_others, test_a_run_that_stops_leaves_the_lock_to_others, test_a_confirmed_merge_frees_the_lock, test_a_candidate_check_leaves_the_lock_to_others; AC-07 → test_a_wait_ends_at_the_limit_with_the_fields_of_the_holder, test_a_new_wait_has_the_whole_limit; AC-09 → test_a_run_killed_before_its_request_blocks_nobody_and_continues_on_the_new_tip, test_a_run_killed_with_an_unsent_request_blocks_its_base_until_the_result_is_known, test_a_run_killed_after_its_merge_blocks_its_base_until_it_is_reconciled, test_an_earlier_record_with_a_pending_merge_blocks_its_base_and_settles; AC-11 → test_an_advance_over_reviewed_paths_sends_no_request_and_names_the_paths, test_a_base_that_diverged_stops_the_plan_with_both_tips, test_a_plan_with_another_tree_or_beside_a_pending_request_is_refused, test_a_base_that_moved_between_plan_and_request_needs_a_new_plan, test_a_new_plan_binds_the_new_tip_and_keeps_the_earlier_plan_and_the_retarget; AC-12 → test_a_merge_on_an_advanced_parent_settles_only_with_the_recomputed_tree, test_recovery_settles_a_merge_on_an_advanced_parent; AC-13 → test_the_third_check_that_a_moving_base_invalidates_stops_the_run; AC-18 → test_a_number_that_the_base_gained_stops_before_the_merge_request, test_a_squashed_first_part_names_the_restack_as_the_next_step; AC-39 → test_a_pending_retarget_refuses_only_the_same_pull_request_or_branch, test_two_simultaneous_requests_for_one_branch_store_one_effect; AC-47 → test_a_merge_on_another_tip_is_accepted_only_after_the_check_of_its_tree, test_a_failed_check_of_a_merged_tree_stops_only_its_delivery; edge → test_a_pending_merge_keeps_the_lock_until_its_result_is_known, test_a_repeated_acquire_or_release_has_the_same_result, test_merges_into_different_bases_do_not_wait_for_each_other, test_the_lock_file_is_private_and_the_listing_names_its_holder, test_one_session_never_holds_the_allocation_and_the_integration_lock, test_an_allocation_of_another_process_does_not_delay_a_merge
         tdd: pins outside RED — test_a_retarget_needs_no_lock, test_a_pull_request_with_several_merge_bases_gets_no_plan pass before the change
         tdd: red — check-delivery-integration.py 36 run, 34 failures, no errors; output capture unavailable, ORCHESTRAIL_HOME is unset
         tdd: satisfiability — a throwaway prototype in a temporary directory, written after the tests, passed them; it is not product code
         tdd: test amended — check-delivery-handoffs.py HandoffTests.begin_publication (helper) — it acquires the integration lock before a merge request, because REQ-16 allows no merge request without it; approved by the coordinator; no assertion, test name or test body changed
         tdd: tests added in GREEN, each seen failing first — test_two_simultaneous_reservations_of_one_closure_branch_store_one, test_a_busy_publication_check_refuses_without_a_change_and_ends_with_its_holder, test_a_lock_that_is_free_after_the_limit_is_acquired, test_the_wait_for_the_lock_does_not_use_up_the_time_for_checks, test_a_session_that_ends_frees_the_lock_and_its_pending_merge_still_protects_the_base, test_a_new_plan_keeps_the_waits_that_the_provider_demanded, test_a_run_lost_while_it_settles_a_merge_on_an_advanced_parent_continues, test_a_closure_merge_is_planned_again_unless_the_base_changed_its_paths, test_a_closure_merge_on_an_advanced_parent_settles_only_for_other_paths, test_a_resumed_run_counts_moved_bases_anew, test_a_delivery_that_waits_for_the_check_of_its_merge_can_be_abandoned, test_a_delivery_that_is_not_ready_to_merge_cannot_take_the_lock
         tdd: test added after the code — test_session_locks_that_end_free_the_integration_lock_too passed at once; it fails when the release at the end of the session locks is removed
         tdd: green — check-delivery-integration.py 49 of 49; the 36 frozen tests are unchanged; output capture unavailable, ORCHESTRAIL_HOME is unset
         seeded defects — 16 on a scratch copy, 15 caught; the last one led to the test added after the code
         closure on a moved base — a disjoint advance is planned again and settled here; a change on closure paths is refused with its paths until the rebuild of T-09
         for T-13 — /deliver-spec does not send acquire-integration yet, so its merges are refused until the workflow text changes; do not deploy the scripts before it
         decided by the coordinator — harness/claude/delivery is not in use and stays unchanged; it may not send a merge until it takes the integration lock through the session
         check-delivery-closure.py failed 1 of 4 runs while a temporary repository was removed (Directory not empty: .git), as recorded for T-02
         architecture: integration lock section returned as a delta
         context-packet: validator none — unavailable
         review finding (important) — scripts/delivery_controller.py:332 — AC-13 not met: base-moving is raised only by replan-merge; when the base moves during each check before the first begin-merge, 7 invalidated checks gave only an unresolved candidate guarantee
         review finding (important) — scripts/delivery_controller.py:436 — REQ-26 partial: the polling window moves to the new tip and includes the candidate check; a 1000 s check after an unrelated base move ends in an exhausted reconciliation budget, and only a new session continues
         review finding (important) — scripts/testing_candidate.py:264 — AC-47 partial: a complete failed check of a merged tree that raises TypeError or fails at import gives no merged-candidate-failed and no merge commit
         review finding (optional) — scripts/delivery_controller.py:360 — a window opened during a lock wait is extended by the whole wait; the 900 s confirmation budget reached about 2000 s with the lock held
         review finding (optional) — the integration lock can be acquired while a candidate check of the same session is running
         for T-13 — while an effect is pending, confirm-unapplied and a retarget reconciliation need the recorded planned tip, not the live tip; a retarget is requested without the lock
         acceptance criteria — AC-04, 05, 06, 07, 09, 11, 12, 18, 39 met; AC-13 not met; AC-47 partial
         tdd audit — 36 frozen tests unchanged, red commit reproduced with 34 failures of 36, the handoff helper weakens no assertion
         verification: review T-05 check none — unavailable
         tdd: repair 1 — 17 tests added to check-delivery-integration.py, 8 fail and 9 are pins; the bodies of the 49 earlier tests are unchanged; the CandidateTests helpers setUp and passes were split into develop and approve without a change of behaviour
         tdd: repair 1 red digest — base-moving before the first plan → test_the_third_check_that_a_moving_base_invalidates_stops_a_run_without_a_plan, test_a_later_pull_request_of_a_stack_counts_moved_bases_anew; time for checks → test_a_candidate_check_does_not_use_up_the_time_for_checks_of_the_new_plan, test_the_time_before_a_new_plan_does_not_use_up_the_time_for_checks, test_a_wait_for_the_lock_extends_the_time_for_checks_only_by_their_common_part; failed check of a merged tree → test_every_complete_unsuccessful_check_of_a_merged_tree_names_its_merge; lock during an own check → test_a_run_cannot_take_the_lock_during_its_own_candidate_check, test_a_run_cannot_take_the_lock_while_it_checks_its_merged_tree
         tdd: repair 1 pins — test_invalidated_checks_before_and_after_the_first_plan_count_together, test_only_checks_that_a_moved_base_invalidated_are_counted, test_a_repeated_plan_for_one_tip_gives_no_further_time_for_checks, test_a_new_plan_gives_no_further_merge_attempts, test_a_pending_merge_has_a_limited_time_for_its_result_while_the_lock_is_held, test_a_report_that_proves_no_failure_of_the_merged_tree_is_refused_as_before, test_an_unsuccessful_check_before_the_merge_is_refused_as_before, test_other_readers_of_a_report_still_accept_only_assertion_failures, test_a_candidate_check_that_is_over_does_not_block_the_lock pass before the change
         tdd: repair 1 red — check-delivery-integration.py 66 run, 8 tests fail with 12 failures (subtests), no errors; output capture unavailable, ORCHESTRAIL_HOME is unset
         tdd: repair 1 satisfiability — a throwaway prototype outside the repository passes 66 of 66; it is not product code
         repair 1 rule for the time for checks — a new plan on another tip starts a new window of 900 seconds; attempts, retry delays and a demanded fresh poll carry over; a repeated plan for the same tip gives no time
         repair 1 rule for the lock — acquire-integration is refused while a check begun by this session on the current tip, or on the recorded first parent of a confirmed merge, is open; a check on a tip that the base left does not count, as the earlier test of the third invalidated check takes the lock in that state
         tdd: repair 1 tests added in GREEN, seen failing on the committed code — test_a_failure_with_a_further_error_at_teardown_fails_the_merged_tree, test_a_check_that_cannot_be_finished_after_the_base_changed_does_not_block_the_lock; test_a_merge_that_landed_elsewhere_gets_no_further_time_for_checks passed at once and fails when a landed merge opens a new window
         repair 1 decided in GREEN — only an open check on exactly the fetched base tip blocks the lock; blocking for a tip ahead of it could last forever after a rewound base, because a check on another tip cannot be finished
         repair 1 limit — a repeated case other than a failure followed by a teardown error, and an exit code other than 1 or 2, stay ordinary refusals
         tdd: repair 1 green — check-delivery-integration.py 69 of 69, the 66 frozen tests are unchanged; neighbouring suites and the full validator pass; check-delivery-closure.py failed once while a temporary repository was removed and passed when repeated; output capture unavailable, ORCHESTRAIL_HOME is unset
         context-packet: second validator none — unavailable
         acceptance criteria (second review) — AC-04, 05, 06, 07, 09, 11, 12, 13, 18, 39 met; AC-47 partial
         review (second) — base-moving before the first plan, the time for checks after a new plan, the window during a lock wait and the lock during an own open check are closed; the failed check of a merged tree is closed only in part
         review finding (important) — scripts/testing_candidate.py:186 — AC-47 partial: a complete pytest run whose setup and teardown both fail, or a skipped case with a teardown error, writes two results in one case; the merged tree then gives "ambiguous result" without merged-candidate-failed and without the merge commit; the delivery stays awaiting-candidate, nothing is accepted and the base is not blocked; reproduced with pytest 9.2.0
         review (optional, open) — an import error in conftest.py ends pytest with exit code 4 and no report, which C-1 excludes while REQ-69 and the runbook read as if it were named; a resumed session can take the lock and finish a check that a lost session left open; the lock can be taken between finish and review; schedule-poll during a lock wait restarts its limit; a base rewound to a checked tip leaves a held lock beside its open check
         for T-13 — finish and review a candidate check before acquire-integration; request a plan after every invalidated check, because only a plan request reports base-moving; do not send schedule-poll inside the wait for the lock
         tdd audit (second review) — the 49 and 66 earlier test bodies are unchanged; the repair RED was replayed with 66 run, 8 tests failing, 12 failures; parse_native gives the same results as before the change on 60000 generated reports
         review evidence (second review) — check-delivery-integration.py 69 of 69, handoffs 70, state 66, locks 73 with 1 skipped, closure 21, testing-candidate 13, testing-evidence 17; full validator exit 0, 970 passed, 2 skipped
         verification: second review T-05 check none — unavailable
         tdd: repair 2 — 4 tests added to check-delivery-integration.py with 82 recorded runs of pytest 9.2.0 in tests/fixtures/native-reports.json; the 69 earlier tests are unchanged
         tdd: repair 2 red digest — AC-47 → test_every_failed_run_that_the_runner_can_report_names_the_merge (19 of its 54 runs fail), test_a_failed_run_with_repeated_or_hidden_results_names_the_merge (9 of 9 runs fail)
         tdd: repair 2 pins — test_a_recorded_run_that_did_not_fail_is_refused_as_before, test_only_recorded_runs_without_any_other_result_are_read_as_successful pass before the change
         tdd: repair 2 conflict — five hand-made reports in frozen tests have the shape of real complete failed runs: another count of cases, one case twice, the error first, a success beside it, a second error; the coordinator decides before GREEN
         tdd: test amended — check-delivery-integration.py — five hand-made reports removed from the expected ordinary refusals (another count of cases, one case twice, the error first, a success beside it, a second error); pytest 9.2.0 writes each shape for a complete failed run, two reproduced by the coordinator; the recorded runs in tests/fixtures/native-reports.json now cover them with the correct result
         repair 2 rule — a finished check of a merged tree failed when its report has a failure or an error, every case has a name, the totals of errors, failures and skipped cases match and the exit code is 1 or 2; the total of tests and repeated cases are not compared; an exit code 4 without a report stays an ordinary refusal
         tdd: repair 2 green — check-delivery-integration.py 73 of 73, tests unchanged; neighbouring suites and the full validator pass (970 passed, 2 skipped); check-delivery-closure.py failed once while a temporary repository was removed and passed when repeated; output capture unavailable, ORCHESTRAIL_HOME is unset
         context-packet: third validator none — unavailable
         acceptance criteria (third review) — AC-04, 05, 06, 07, 09, 11, 12, 13, 18, 39, 47 met
         review (third) — the failed check of a merged tree is closed: 82 recorded runs replayed with pytest 9.2.0 without a difference, 49 further runs give no missed complete failure that wrote a report and no named success; nothing is accepted wrongly
         review (optional, open) — scripts/testing_candidate.py unsuccessful — a run interrupted in setup, in teardown or between tests after an earlier failure has only named cases, so it is named when the caller sends complete true; the comment there is too general
         for T-13 — send complete false for every interrupted run or pytest.exit, whatever its report contains
         tdd audit (third review) — the five removed reports each match a real complete failed run; no other earlier test changed; repair 2 RED replayed with 28 failures (19 and 9)
         review evidence (third review) — check-delivery-integration.py 73 of 73, handoffs 70, state 66, locks 73 with 1 skipped, closure 21, testing-candidate 13, testing-evidence 17; full validator exit 0, 970 passed, 2 skipped
         verification: third review T-05 check none — unavailable
  branch: feat/integration-lock
  base_branch: feat/spec-numbers
  base_commit: 1d271f5072ed5b133bbc1a5ea1e78f655365bccf
  commits: e9251956f37c30c75888cd1e16205c9c3e191bf3, 0580d656e6cac6551a7c1c7480709eb49a90b1c3, 63dba62cdafc19e55524fff199b8baaa7fa3c6b2, d5f6e1be65661c4b7ed75b2a5d5891a4dc6953d6, b01a41cd51d04f0b091e624ce9fa5ce08aecfdf5, 72df70dd52072bbc89ec2098db65c4a0ee87cfbd, a5e80a76d2a6b2630876ede6a7712c703430fa73, 475bfc089a876b630b88348b891c9227b2546b94, e50f37b648361c2d7231ef56555038aad4a57229, 04d2b30f4ec160395351a0788bd671cb8b63b855, 1902d4fbb533fd5de2a7b2f886f97e934abed56c, c9526ea87f58bc79dda653e86e513bf5ea3cfc2c
  pr: none

T-06 | Knowledge deltas and rendering | atomic-tests: green | atomic-execution: complete | atomic-validation: complete
  last_action: reviewed, DONE — the findings of two reviews are closed, no critical or important finding open; long suites deferred
  target_files: scripts/delivery_knowledge.py, scripts/knowledge_markdown.py, scripts/finalization_archive.py, scripts/check-delivery-knowledge.py, scripts/test-set.json, scripts/check-run-tests.py, tests/validator-runtime-oracle.py, tests/fixtures/validator-runtime/inventory-amendment.json, tests/fixtures/validator-runtime/source_guard.py, tests/fixtures/validator-runtime/source_guard_exceptions.json
  blocker: none
  notes: context-packet: implementer none — unavailable
         tdd: unit — 77 tests, AC coverage 2/2
         tdd: red digest — AC-15 → test_a_missing_anchor_is_a_conflict, test_a_repeated_heading_is_a_conflict, test_a_key_that_occurs_twice_in_its_section_is_a_conflict, test_a_decision_number_is_not_inserted_twice, test_other_original_text_is_a_conflict, test_a_change_of_an_absent_file_is_a_conflict, test_a_shared_file_that_is_not_utf_8_is_refused, test_unrelated_changes_apply_beside_a_conflict, test_changes_that_build_on_each_other_apply_in_their_order, test_a_change_that_needs_a_conflicting_one_is_a_conflict_too, test_an_absent_section_is_created_once, test_two_runs_that_both_lack_a_section_create_it_once, all 9 of ReplacementTests; knowledge-rendering → both of PurityTests, test_every_earlier_row_stays_as_it_was, all 5 of RelocationTests, test_an_entry_below_the_heading_precedes_the_earlier_ones, test_an_entry_at_the_end_follows_the_earlier_ones; delta file → all 14 of DeltaFileTests, all 4 of RecordingTests; operations and edge → the other tests of InsertionTests and EntryTests, all 3 of SectionTests
         tdd: red — check-delivery-knowledge.py 77 run, 77 tests fail with 248 failures (subtests), no errors: 243 the knowledge module is missing, 5 links of given contents cannot be relocated; output capture unavailable, ORCHESTRAIL_HOME is unset
         tdd: no stub — a helper asserts that the module and the relocation type exist, so each test fails by an assertion and not by an import error
         tdd: pins outside RED — none
         tdd: satisfiability — a throwaway prototype in a temporary directory passed 77 of 77, and 22 seeded defects in it were each caught; it is not product code
         tdd: registration — test_list_prints_the_initial_units_in_order of check-run-tests.py fails until check-delivery-knowledge.py is tracked by Git
         tdd: tests added in GREEN, seen failing on the prototype or the first version — test_a_row_needs_an_existing_table_in_its_section, test_a_code_block_inside_an_entry_belongs_to_it, test_two_identity_ledgers_are_refused_as_in_the_archive_step, test_a_link_file_that_is_not_utf_8_is_refused, test_names_that_have_no_utf_8_form_are_refused, test_code_in_one_line_opens_no_code_block
         tdd: tests added in GREEN that passed at once — test_a_status_with_a_remark_can_be_replaced, test_an_entry_that_begins_with_a_link_is_found_by_its_title; test_a_removed_last_entry_leaves_no_blank_line_at_the_end was added for a seeded defect that no test caught, and fails with it
         decided by the coordinator — a review binds the file after all deltas and before link relocation; a key is the start of the entry as it shows, for a linked entry its title; an ADR status is bare cell text; an absent section is created only for entry lines, and a row without a table is a conflict
         tdd: green — check-delivery-knowledge.py 86 of 86, the 77 frozen tests are unchanged; output capture unavailable, ORCHESTRAIL_HOME is unset
         tdd: green evidence — phase-finalize 197, finalization-workflow 101, finalization-safety 28, closure 21, handoffs 70, inventory-amendment 4, lint-instructions 131, deploy-skills 88 with 1 skipped, oracle 27, delivered definition 5; full validator exit 0, 970 passed, 2 skipped
         known failure — check-finalization-record.py 77 of 78: architecture.md records 137 Python files in scripts; it was out of date before this subtask and the correct number is returned as a delta
         seeded defects — 39 on a scratch copy; 35 caught at once, 3 led to added test cases, and one changes no result (a code block marker shown as text)
         architecture: knowledge deltas section and the file count returned as deltas
         for T-08 — finalization_knowledge.py may not import finalization_archive.py; delivery_knowledge.py imports only finalization_support.py, and the caller passes the relocation
         for T-08 and T-09 — the caller checks that a reviewer is independent and that observed_at is not in the future, and never finishes while conflicts remain
         context-packet: validator none — unavailable
         review finding (important) — scripts/delivery_knowledge.py review_conflicts and render — a replacement that is unfit in the first pass is applied in the second one without a check of its review, and its conflict is not reported; AC-15 and REQ-32 not met
         review finding (important) — scripts/delivery_knowledge.py Document and applied — a code block opened on a list line hides later headings, so an existing section of state.md is created again and its entry duplicated without a conflict; an entry can also land inside a code example
         review (optional, open) — quadratic TABLE_RULE and FENCE; lone carriage return in a row; decision number compared as text; headings in HTML comments; Unicode forms of keys; a valid list code block refused in new text
         review evidence — knowledge 86, phase-finalize 197, finalization-workflow 101, finalization-record 78, closure 21, oracle 27; full validator 970 passed, 2 skipped; RED replayed with 77 tests and 248 failures, frozen tests unchanged; archive relocation identical before and after on 1500 generated trees
         verification: review T-06 check none — unavailable
         context-packet: implementer none — unavailable (repair 1)
         tdd: repair 1 — unit, 18 tests added to check-delivery-knowledge.py, 17 fail and 1 is a pin; the 86 earlier tests are unchanged and pass
         tdd: repair 1 red digest — unreviewed text → test_a_replacement_that_fits_only_without_a_refused_one_is_not_written, test_a_fitting_replacement_is_not_written_beside_an_unfit_one, test_every_mix_of_replacements_is_written_completely_or_not_at_all; structure → test_a_complete_block_hides_only_its_own_lines, test_two_complete_blocks_do_not_change_the_result, test_an_insertion_does_not_land_in_a_code_example, test_a_heading_is_found_in_each_spelling_that_shows_the_same, test_a_file_with_an_unclear_structure_is_left_alone, test_an_unclear_file_does_not_stop_the_changes_of_another_one, test_an_entry_in_another_spelling_is_a_conflict, test_a_table_with_unclear_limits_is_left_alone, test_indented_text_does_not_change_its_entry, test_new_text_is_read_like_a_file; optional findings → test_a_key_in_another_unicode_form_is_a_conflict, test_a_decision_number_is_compared_without_brackets_and_link, test_another_line_separator_in_one_line_is_refused, test_long_lines_are_read_in_linear_time
         tdd: repair 1 pin — test_a_review_of_the_file_without_a_refused_replacement_does_not_count passes before the repair; it guards against a repair that checks the reviews again after dropping a refused replacement
         tdd: repair 1 red — check-delivery-knowledge.py 104 run, 17 tests fail with 229 failures (subtests), no errors; output capture unavailable, ORCHESTRAIL_HOME is unset
         tdd: repair 1 satisfiability — a throwaway prototype outside the repository passes 104 of 104 and 23 of 24 seeded defects in it are caught; the open one drops the repeated structure check of the result, for which no failing input is known; it is not product code
         repair 1 proposed rule for replacements — decide once per file on the first rendering; if one replacement is unfit or refused, report all of the file and render again without them and without the changes they replace
         repair 1 proposed rule for structure — recognise complete blocks, and report the new conflict structure-unclear for what cannot be decided; new text with an unclear structure is refused
         repair 1 module — the reading of Markdown moved to scripts/knowledge_markdown.py, which imports only the standard library; delivery_knowledge.py keeps input, application and reviews; finalization_archive.py is unchanged
         tdd: repair 1 tests added in GREEN, seen failing on the committed code — test_the_conflict_names_the_line_and_the_construct_to_correct, test_a_change_after_which_the_file_is_unclear_is_a_conflict, test_every_complete_raw_block_is_hidden, test_marks_that_only_style_a_heading_do_not_hide_it, test_a_code_block_behind_a_marker_and_a_tab_is_unclear, test_an_entry_keeps_its_nested_entries_and_no_block_below_it, test_a_rule_with_another_number_of_cells_begins_no_table, test_the_key_of_a_decision_can_have_brackets_and_a_link
         tdd: repair 1 tests added in GREEN that pass on the committed code — test_a_longer_link_title_is_another_entry failed on the first version of the repair, which refused a real entry of state.md; test_common_lines_do_not_make_a_file_unclear guards against refusing ordinary files
         repair 1 decided — the result of a change is checked again, because a new text without a list marker above a single dash becomes an underlined heading, and a removed entry or a tag can do the same to the lines around it
         tdd: repair 1 green — check-delivery-knowledge.py 114 of 114, the 104 frozen tests are unchanged; output capture unavailable, ORCHESTRAIL_HOME is unset
         repair 1 green evidence — phase-finalize 197, finalization-workflow 101, closure 21, deploy-skills 88, lint-instructions 131 with 1 skipped, oracle 27; source guard and lint-instructions pass; full validator exit 0, 970 passed, 2 skipped
         repair 1 known failure — check-finalization-record.py 77 of 78 until architecture.md records 147 Python files; the correction is returned as a delta
         repair 1 parser comparison — 1.9 million generated files against markdown-it-py outside the repository: no different heading in a file that counts as clear; 101548 written results have one section with the visible entry; 5630 table cases agree; corrected after the second review: the generator had no comments or raw blocks in list items, no underline below a later list number, and no HTML, reference links or titled links in headings, entries and decision numbers, so it could not show the wrong readings of these forms
         repair 1 seeded defects — 40 of 40 caught on a scratch copy; 10 of the first 44 were not, 4 of them pointed at code without effect that was removed and 6 led to added tests
         repair 1 limits — numbers that differ in leading zeros and names that differ in letter case stay different; a linked entry is known only by its whole title; character references in a heading are not resolved
         repair 1 delta for the specification, architecture and runbook returned to the coordinator
         context-packet: validator none — unavailable (repair 1)
         review round 2 — the finding on unreviewed replacements is closed: 82298 random replacement renderings, each file written with all approved replacements or none
         review round 2 finding (important) — scripts/knowledge_markdown.py opened_block — a comment or raw HTML block in a list item has indentation 0, so text left of it is hidden instead of unclear; an existing section and its entry are created again without a conflict; introduced by repair 1; AC-15 and C-8 not met
         review round 2 finding (important) — scripts/knowledge_markdown.py continues_text — an underlined heading whose last text line begins with a later list number is not reported, and an entry lands under another heading
         review round 2 finding (important) — scripts/knowledge_markdown.py loose and scripts/delivery_knowledge.py with_decision — headings and entries with inline HTML, headings with a reference link or a titled link with parentheses, and decision numbers in escaped brackets or HTML count as absent and are written twice
         review round 2 (optional, open) — ADR 0062 and #0062 not recognised; nested entries not matched; line number of an unclear result; time grows with deltas times file size
         review round 2 evidence — knowledge 114, phase-finalize 197, finalization-workflow 101, finalization-record 78, closure 21; lint-instructions and validate-task exit 0; full validator 970 passed, 2 skipped on the second run, the first one had 2 one-second timeouts under host load; 77 and 104 frozen tests unchanged; the parser comparison of repair 1 missed these forms
         verification: review T-06 check none — unavailable (round 2)
         tdd: repair 2 — unit, 15 tests added to check-delivery-knowledge.py and the stored structures tests/fixtures/knowledge-markdown/structures.json (140 generated files), 13 fail and 2 are pins; the 114 earlier tests are unchanged and pass
         tdd: repair 2 red digest — structure → test_a_raw_block_hides_later_lines_only_from_the_first_column, test_text_behind_the_end_of_a_raw_block_is_unclear, test_a_line_that_may_belong_to_a_paragraph_can_be_underlined, test_a_heading_in_a_list_or_a_quote_is_unclear, test_a_code_mark_in_an_unclear_place_is_unclear, test_a_table_without_a_border_at_the_left_is_unclear, test_generated_files_are_read_as_a_markdown_parser_reads_them; absence → test_a_heading_that_may_show_the_anchor_is_unclear, test_an_entry_that_may_show_the_key_is_not_added_again, test_an_indented_entry_that_is_no_part_of_another_one_is_unclear, test_a_decision_number_in_an_unknown_form_is_unclear, test_a_row_that_may_show_the_key_is_not_added_again; detail → test_the_detail_tells_when_a_line_belongs_to_the_result
         tdd: repair 2 pins — test_ordinary_text_beside_the_anchor_is_no_conflict and test_the_shared_files_of_this_repository_accept_ordinary_changes pass before the repair; they guard against a repair that refuses ordinary changes
         tdd: repair 2 red — check-delivery-knowledge.py 129 run, 13 tests fail with 228 failures (subtests), no errors; output capture unavailable, ORCHESTRAIL_HOME is unset
         tdd: repair 2 satisfiability — a throwaway prototype outside the repository passes 129 of 129 and 33 of 33 seeded defects in it are caught; it is not product code
         repair 2 comparison with a Markdown parser — committed code: 214368 generated files, 127332 written, 13911 with a wrong section, 1771 with a wrong entry, 735 with a wrong heading; prototype: 9163411 files, 3612499 written, 1 reported difference, which is an error of the comparison
         repair 2 proposed rule — raw HTML and comments count only from the first column; an underline is harmless only below a known form that is no paragraph; a line that may show the anchor or key in a form that is not known is a conflict
         repair 2 open for the coordinator — a frozen test keeps nested entries as content of their item, so a nested line that shows the key stays no conflict
         tdd: repair 2 green — check-delivery-knowledge.py 136 of 136, the 129 frozen tests and the stored structures are unchanged except for a message that names the file in test_the_shared_files_of_this_repository_accept_ordinary_changes; output capture unavailable, ORCHESTRAIL_HOME is unset
         tdd: repair 2 tests added in GREEN, seen failing first — test_a_specification_that_names_another_one_is_not_taken_for_it and test_a_long_first_cell_is_read_in_linear_time on the first version of the repair; test_an_anchor_or_key_in_an_unknown_form_is_compared_too, test_other_characters_that_look_the_same_are_unclear, test_many_quotes_inside_each_other_are_unclear and test_a_form_that_ends_a_block_or_an_item_clears_what_was_open on the committed code
         tdd: repair 2 pin added in GREEN — test_the_number_of_a_specification_can_follow_a_date_or_an_order guards against refusing ordinary rows
         repair 2 generator — extended with all operations and with decision and specification tables; it found one more error, a specification row taken for the one that a later cell names, and the count was started again; after the last code change 10173152 files and 10173152 table files without a difference
         repair 2 time — linear in the size of a file and about twice the time of the committed code; one pattern that grew with the square of a cell was found and corrected
         repair 2 real files — 1450 trial changes on the shared files and templates, none newly refused; 7 rows of the specification list in each of two trees report structure-unclear instead of anchor-repeated
         repair 2 seeded defects — 67 of 67 caught on a scratch copy; 11 of the first 67 were not; they led to added tests, to one removed line without effect and to one corrected defect definition
         repair 2 green evidence — phase-finalize 197, finalization-workflow 101, finalization-record 78, finalization-safety 28, closure 21, deploy-skills 88, lint-instructions 131 with 1 skipped, oracle 27, inventory-amendment 4; source guard and lint-instructions pass; full validator run alone, exit 0, 970 passed, 2 skipped
         repair 2 limits — front matter that holds only comment lines is read as headings; a link title that is longer than the key is another entry; leading zeros and letter case count; text nested in an entry is not compared
         repair 2 delta for the specification, architecture and runbook returned to the coordinator
         context-packet: implementer none — unavailable (repair 2)
         context-packet: validator none — unavailable (repair 2)
         acceptance criteria (third review) — AC-15 and REQ-32 met, INV-5 met; REQ-30, REQ-31 and AC-14 are supported and completed by later units
         review (third) — the three finding classes are closed: 20000 random replacement renderings, 100000 generated documents compared with a Markdown parser, 80000 and 150000 combinations of inline forms and 90000 tables without a plausible wrong result; six of six seeded defects caught
         review (optional, open) — a link target with an escaped or encoded closing parenthesis counts as a simple link; an HTML heading tag split over lines is not recognised; inline code that names a heading tag makes the file unclear; insert-entry accepts a table row outside a table; an order number of three digits hides the specification number; a minus sign or a Cyrillic look-alike counts as different
         review evidence (third review) — knowledge 136, closure 21, lint-instructions and validate-task exit 0; not completed and stopped by owner decision: phase-finalize, finalization-workflow, finalization-record; not run: full validator
         for the final run — repeat these four checks after the last unit
         verification: third review T-06 check none — unavailable
  branch: feat/knowledge-deltas
  base_branch: feat/integration-lock
  base_commit: b6e6c05aa60e944d94cc979b94330a900c1fbeb1
  commits: ac7d444f685fa7fa6678a35ee3914a224f279b0c, bcaeee300b2e458e9de7ddc3c824de88c06e9c36, 094acd1975934b9cf72c497a5f38bf18a7c1ba89, 381712f1bb1963673ee7384bad1df2869fc2d063, 084c3d995c2392e9c01fb1e918cd2e4055bc8e8d, 835261e0947f440384f47c6bdb644cf6fe39cbdb, d662452b8f68095a08868d2fdaeb99303ffa4e7e, 67a79bd9a73bdb4bccbec084cec98b30ac285330, c37541e409abc00fc8dc9eb098df9031cc4e110c, c86cb3a32d4728359eeb5023eaeb5aaeab13a87b, 97e187172a3d592f65a07befdb26ae3ddd36f32b, f85bf5aac1cd62269e97f59464e22f16c0287906
  pr: none

T-07 | Worktree-scoped restack and composite records | atomic-tests: green | atomic-execution: complete | atomic-validation: complete
  last_action: reviewed, DONE — all 3 criteria met, no critical or important finding; long suites deferred
  target_files: hooks/git_rails.py, scripts/composite_run.py, workflows/restack.md, tests/git-rails.sh, scripts/check-composite-run.py
  blocker: none
  notes: context-packet: implementer none — unavailable
         tdd: integration — 23 tests, AC coverage 3/3; 20 red, 3 pins; existing tests unchanged
         tdd: red digest — AC-19 → test_damaged_scoped_journal_affects_only_its_worktree, test_damaged_scoped_journal_stops_child_cleanup_only_in_its_worktree; AC-20 → test_replay_with_a_scoped_journal_is_allowed_only_in_its_worktree, test_lease_push_with_a_scoped_journal_is_allowed_only_in_its_worktree, test_continuing_a_rebase_needs_a_journal_of_the_worktree_that_runs_it, test_scoped_journal_allows_child_cleanup_only_in_its_worktree; AC-44 → test_journals_of_both_locations_count_together, test_lease_push_counts_journals_of_both_locations, test_child_cleanup_counts_attempts_of_both_locations, test_existing_journal_is_continued_where_it_is; edge → test_scope_follows_the_directory_of_the_command, test_scope_uses_the_physical_path_of_the_worktree, test_two_matching_journals_in_one_scope_are_ambiguous, test_journals_that_do_not_match_leave_the_other_location_in_force, test_many_scoped_journals_do_not_hide_the_matching_one, test_scoped_journal_of_a_removed_worktree_serves_only_the_same_path; writer and readers → test_new_journal_is_scoped_only_in_a_specification_worktree, test_workflows_ask_the_helper_for_their_journal, test_reader_accepts_a_scoped_journal_only_for_its_worktree, test_review_accepts_the_scoped_journal_of_its_worktree
         tdd: pins — test_damaged_shared_journal_still_stops_every_worktree, test_damaged_shared_journal_still_stops_child_cleanup_everywhere, test_shared_journal_is_continued_from_a_linked_worktree
         tdd: green — the 23 committed tests pass unchanged; 1 test added during implementation and observed red: test_journal_path_refuses_a_missing_task_directory; 95 related existing hook tests pass by name
         additional files — scripts/composite_review.py passes the checkout to the journal reader; workflows/spec-run.md and scripts/README.md name the journal-path command; the validator inventory, source guard records and their digests follow the changed hook suite and spec-run.md
         seeded defects — 7 of 8 in the hook are caught; the uncaught one removes the link check of the composite scope directory, which the journal reader repeats for every file
         known limit — the scope and the journal name use the exact spelling of the paths; a task path in another letter case names another journal
         deferred to the final run — tests/git-rails.sh and check-composite-run.py as a whole, finalization, integration and workspace suites, validate-contracts.sh
         context-packet: validator none — unavailable
         acceptance criteria (review) — AC-19 for restack and composite records, AC-20 and AC-44 met; REQ-37, REQ-38, REQ-63, REQ-64 met; the Finalization part of AC-19 belongs to T-08
         review (optional, open) — the recovery journal section of restack.md describes one directory; D and T are not explained in its command; a damaged workspace record of the same checkout gives the shared path; journal-path can miss a record when the task directory of another checkout or another letter case is given; subdirectories, dangling links and damaged foreign workspace records are not pinned by a test
         review evidence — 14 hook tests and 11 composite tests by name, source guard, lint-instructions and validate-task pass; 78 command and journal pairs decide as before the change; 6 of 10 seeded defects caught by the selected tests
         not run by owner decision — git-rails and composite suites as a whole, oracle suite, finalization, integration and workspace suites, full validator
         verification: review T-07 check none — unavailable
  branch: feat/scoped-hook-records
  base_branch: feat/knowledge-deltas
  base_commit: fd41b6cc3a8557167d75a396d62dee148db89fcd
  commits: 18deadfe809a2af0918c909e33752a07c7b3beff, 8f73a8c0bd8ef4bb35f5ee6d0366e1afed4f28aa, 280919a397a82d7f5240a3ea6cdd7686088d0bc6
  pr: none

T-08 | Finalization from a spec worktree | atomic-tests: green | atomic-execution: complete | atomic-validation: complete
  last_action: reviewed, DONE — all criteria of this subtask met after two repairs, no critical or important finding; long suites deferred
  target_files: scripts/finalization_evidence.py, scripts/finalization_knowledge.py, scripts/finalization_archive.py, scripts/phase-finalize.py, hooks/git_rails.py, tests/git-rails.sh, scripts/check-phase-finalize.py, scripts/check-finalization-worktree.py
  blocker: none
  notes: context-packet: implementer none — unavailable
         tdd: level integration — scripts/check-finalization-worktree.py, 40 tests with real repositories, a bare origin, linked worktrees and the hook
         tdd: red — 37 of 40 tests fail; hook checks: the hook asks although a valid version 2 receipt exists; helper checks: the plan names the base branch, the receipt is unscoped, and the command that renders shared files is missing
         tdd: red limit — 9 tests of the class RenderedKnowledge stop in their fixture, because the planned switch to the base branch fails; their own assertions were not reached
         tdd: pins — test_decisions_in_the_main_checkout_stay_unchanged, test_decisions_in_another_linked_worktree_stay_unchanged, test_an_earlier_journal_is_continued_in_its_place
         check of the hook tests — all 22 pass on a prototype outside the repository, and 9 of 10 removed conditions are caught; the uncaught one is checked twice in the prototype
         not run by owner decision — check-phase-finalize.py, check-finalization-workflow.py, check-finalization-record.py, tests/git-rails.sh, integration and workspace suites, validate-contracts.sh
         tdd: green — all 42 tests of scripts/check-finalization-worktree.py pass; no frozen assertion changed; 2 tests for interruption and archive states were added after the implementation
         seeded defects — 15 of 17 removed conditions caught at first; one more after a test was made stricter; the explicit check that the home branch is no candidate is also covered by the checks of tips and checked-out branches
         related tests — 10 of check-phase-finalize.py, 9 of check-finalization-safety.py, 7 of check-finalization-workflow.py, 3 of the inventory oracle and 5 of check-run-tests.py pass; source guard and lint pass
         limit — some selected runs took longer than one minute under host load; the unit finalization-worktree needs about five minutes in sequence, so its provisional 60 s in scripts/test-set.json is too low
         for T-09 — a closure commit on the home branch moves it beyond the pinned tip, and every later Finalization command then stops with checkout-diverged
         not run by owner decision — the complete suites named above and the oracle suite as a whole
         for T-09 — a closure commit on the home branch moves it beyond the pinned tip and later Finalization commands stop with checkout-diverged; closure must commit on its own branch or handle this
         for T-13 — workflows/finalization.md: checkout and refresh actions, receipt limit per location, the render step with replacement review and conflicts, the pinned tip, insertions at an anchor; rules/contract-git-finalization.md: the switch and merge commands of a spec worktree and receipt version 2
         for the final run — measure finalization-worktree on a quiet host and correct expected_seconds
         context-packet: validator none — unavailable
         review finding (important) — scripts/phase-finalize.py base_files and render_knowledge — a shared file that is unclear or absent at the pinned tip is reported only after the pin and the deletions; the pin stays and no replacement can resolve it, so Finalization cannot finish; REQ-31 and REQ-32 partly met
         review (optional, open) — render --dry-run does not return conflicts; render is accepted before cleanup and the hook then asks for the deletions; an old audit row is accepted after a changed rendering; circular refusal for a shared file that only the base has; a foreign receipt with another spelling of this path is a non-match
         review evidence — 8 tests of the new file, 5 of check-phase-finalize.py and 5 of check-finalization-safety.py by name, source guard, lint-instructions, validate-task pass; 27 interruptions after single writes recover; 8 of 11 seeded defects caught, the others are redundant checks
         verification: review T-08 check none — unavailable
         repair 1: tdd red — 11 new tests in scripts/check-finalization-worktree.py, 10 fail because prepare accepts a pinned base that later steps refuse, the preview names no conflicts, render precedes the deletions, an older review counts and another spelling of the worktree is a non-match
         repair 1: tdd pin — test_a_conflict_that_a_replacement_resolves_does_not_stop_the_start
         repair 1: found besides the review — a task, specification, archive destination or link that differs at the pinned tip stops record or archive after the branches are deleted
         repair 1: tdd green — the 11 tests pass unchanged; 5 tests were added for a squash and a rebase merge, the first and the last phase of a specification, untracked and ignored files of the task, and a receipt path through a missing directory
         repair 1: decision — the start check reads the pinned tip and compares contents, not history; the archive planners take the files of that tip, so no link rule is copied
         repair 1: seeded defects — 8 removed conditions; 7 caught, the normalisation of receipt paths only after the test with a missing directory was added
         repair 1: limit — a record of another task that makes the archive step refuse (for example spec-phase-invalid) is not refused at the start
         repair 1: not run by owner decision — the complete suites named above, tests/git-rails.sh and the full validator
         context-packet: validator none — unavailable (second review)
         second review finding (important) — scripts/phase-finalize.py check_start and scripts/delivery_knowledge.py unusable — a decision index without exactly one clear table passes the first prepare, but no permitted replacement fits, so Finalization stops for good after the deletions; the pin test of repair 1 uses such an index
         second review (optional, open) — check_start discards refusals of spec_eligible, also for the own task; spec_path spelling and a repeated Delivery Contract section are not checked at the start; line-ending conversion stops record; knowledge_rendered_at is not in the response
         second review evidence — 19 tests of the new file, 6 of check-phase-finalize.py and 2 of check-finalization-safety.py by name, source guard, lint-instructions, validate-task pass; 6 of 6 seeded defects caught
         verification: review T-08 second check none — unavailable
         repair 2: tdd red — 6 new tests in scripts/check-finalization-worktree.py and 7 in scripts/check-delivery-knowledge.py fail; prepare accepts a base or an own record that render, record, archive or finish refuses, and the module has no check for conflicts without a permitted replacement
         repair 2: tdd pin — test_another_unfinished_task_of_the_specification_does_not_stop_the_start passes before the change
         repair 2: frozen test corrected — test_a_conflict_that_a_replacement_resolves_does_not_stop_the_start used a decision index without a table, which no permitted replacement can resolve; it now uses a decision number that is already taken and applies a fitting replacement for each listed conflict
         repair 2: coordinator decision before the tests were frozen — no start check for line endings that Git converts; the two drafted tests were removed and the case is a named limit
         repair 2: reproduced with the present code — each new refusal code occurs in render, record, archive or finish after the deletions; besides the review: an indented spec_path, a top-level heading behind the phases, a stored finalization record with other rows, and an untracked last phase
         repair 2: tdd green — the 13 red tests, the pin, the corrected test and the other tests of PinnedContents pass; one test was added for numbers and names in a file that hide a trial replacement, after a seeded defect showed the gap
         repair 2: decision — the start tries one permitted replacement of each form with the existing rendering; a new row needs a row and a status needs the row of its decision, so other forms do not count for the decision index
         repair 2: decision — the archive checks use the files of the pinned tip and the untracked files on disk; the checks of the pointer, the marker, the deployment field and the stored record are the ones of archive and finish, in the same order
         repair 2: cases run to the end in scratch — a last phase with an archived first one and its stored record, an adopted task in completed; the shared files of this repository give no unresolvable conflict
         repair 2: seeded defects — 10 on a scratch copy, 9 caught at once and the tenth after the added test
         repair 2: limit — Git conversion of line endings stops a later step; tried in scratch: a rule `.ai/** -text` in info/attributes of the common Git directory and writing the files again, before the start and after the stop
         repair 2: not run by owner decision — the complete suites named above, tests/git-rails.sh and the full validator
         context-packet: validator none — unavailable (third review)
         third review evidence — 20 tests of the new file, 21 of check-delivery-knowledge.py, 5 of check-phase-finalize.py, 17 of check-finalization-record.py, 4 of check-finalization-safety.py, source guard, lint-instructions, validate-task pass; 8 of 8 seeded defects caught; 279 task records of 21 other projects would stop no start
         third review (optional, open) — see Improvement Proposals (T-08)
         verification: review T-08 third check none — unavailable
  branch: feat/worktree-finalization
  base_branch: feat/scoped-hook-records
  base_commit: 86bc7bbe6e799ea3e036fd8f1b2691aed0edc85d
  commits: 950e53b7acd05e9e188327fcb5a3b234f90889ed, 6cfd9b1aaeb82d2d82b1ae77fc636b6e58a957f7, db3b35c317dca1f1631e42dfa1d7a5f39f2015b7, 882003d8d0c37a2794cc036d0686bb52c2a7f6b5, cbab6e086bfc0d509718bb17ec244e67588ecef6, a3932dabed3e8e06cc2b129d9ef50cb74c75cc0f, 2c33b05e4fb0e5bbd2fa32769ec4b585a2d0cdbd, 60f06af00b7955648f558ae7a00059193559c30b, 25d5550888a6be88743c7abfe3a6623f074de402, e5d75f101a7d4c2f6ec9b8fc812bb214eb045a3a, f7f96453a49c6bd9215169c1b30ebc629d116f07, 1c1484860eebf1b0f25e6150f028febf310d93f8, 5386124ca2b30141f02cbe29175fa5a085ab53e9
  pr: none

T-09 | Closure on a moving base | atomic-tests: green | atomic-execution: complete | atomic-validation: complete
  last_action: reviewed, DONE — four checks, three repairs
  target_files: scripts/delivery_closure.py, scripts/delivery_controller.py, scripts/delivery-session.py, scripts/check-delivery-closure.py, scripts/check-delivery-rebuild.py, scripts/test-set.json, scripts/check-run-tests.py, scripts/delivery_state.py, scripts/phase-finalize.py, scripts/finalization_support.py, tests/validator-runtime-oracle.py, tests/fixtures/validator-runtime/inventory-amendment.json, tests/fixtures/validator-runtime/source_guard.py, tests/fixtures/validator-runtime/source_guard_exceptions.json
  blocker: none
  notes: from review: reserve_closure_branch accepts a branch that another delivery reserved but did not create yet
         from review: a closure commit on the home branch moves it beyond the pinned tip and later Finalization commands stop with checkout-diverged
         context-packet: implementer none — unavailable
         tdd: level integration — scripts/check-delivery-rebuild.py, 28 tests with real repositories, a bare origin, linked worktrees, real sessions, the hook and a simulated host; one unit test in scripts/check-delivery-closure.py
         tdd: red — 27 of 28 tests and the unit test fail; 25 stop at the first missing session action, one at an accepted foreign parent, one at blocked Finalization commands, the unit test at a refused link file
         tdd: red limit — a test that stops at a missing session action did not reach its later assertions
         tdd: pins — test_a_closure_of_an_earlier_version_is_finished
         check of the tests — all pass on a prototype outside the repository
         tdd: green — 48 tests of scripts/check-delivery-rebuild.py and 23 of scripts/check-delivery-closure.py pass, run in groups by class
         tdd: added in green — 20 session tests for a base that moves again, a foreign merge, a lost answer, reserved names and a delivery without a managed worktree; the frozen tests are unchanged, their shared fixture moved to a base class
         check of the added tests — 18 were run on the earlier code and fail there; the two branch-name tests were checked by seeded defects; one digest test of the link files is a pin
         seeded defects — 17 in a scratch copy, all caught; one was caught only after a test was added
         limit: a closure that somebody else merged stops the delivery; the owner can only abandon its record
         repair before validation: a rebuilt closure without an accepted review is planned again with other replacements while the base stays, outside the limit of three rebuilds
         repair tests — 6 added, 54 in the file; 4 fail on the earlier code because the base changed none of the closure paths, 2 are pins: test_an_accepted_closure_is_planned_again_only_on_a_changed_base, test_the_text_of_the_first_closure_is_not_replaced; 5 seeded defects caught
         context-packet: validator none — unavailable
         review finding (important) — scripts/delivery_controller.py rebuild_closure — conflicts and a repeated plan keep the integration lock while a review is due
         review finding (important) — scripts/delivery_controller.py commit_step and the runbook — the step write names removed paths, a foreign staged file or another branch without a refusal, and its documented command fails when it is repeated
         review finding (important) — scripts/delivery_controller.py commit_step — the step write overwrites an uncommitted foreign edit of a closure file without a refusal
         review (optional, open) — leftover_paths compares no index entries or modes; a branch that moved after its commit was recorded is not noticed; unclear refusals after a foreign squash merge and for a changed superseded head; no test of file modes; a new link in a file outside the closure causes no rebuild
         review evidence — 27 tests of the new file, 23 of check-delivery-closure.py, 7 handoff, 4 integration and 2 Finalization tests by name, source guard, lint-instructions, validate-task pass; 17 own scenarios; 7 of 8 seeded defects caught
         tdd: repair level integration — 37 tests added in scripts/check-delivery-rebuild.py (LockedRebuild, RebuiltSteps, LostClosure, FirstSteps), 91 in the file
         tdd: repair red — 32 of the 37 fail: the lock stays held, foreign or moved files, index entries, modes and branches are not refused, paths of the step write are not reduced, no step switch, no field command, refusals without a cause
         tdd: repair red limit — a failing test did not reach its later assertions; all 37 pass on a prototype outside the repository
         tdd: repair pins — test_a_pending_merge_keeps_the_integration_lock, test_the_merge_step_keeps_the_integration_lock, test_an_untracked_file_outside_the_closure_stops_nothing, test_a_recorded_commit_is_published_from_another_branch, test_a_shared_file_keeps_its_mode_on_the_base (catches the seeded mode defect)
         tdd: changed frozen helper — do_write no longer switches the branch silently but expects the closure branch, because the switch hid that no step names it
         tdd: corrected frozen test — test_an_index_that_differs_from_the_expected_tree_is_not_committed now expects a refusal that names the file, because the step write would destroy the foreign staged line; decided and committed by the coordinator
         tdd: repair green — all 93 tests of scripts/check-delivery-rebuild.py pass in groups by class, 23 of scripts/check-delivery-closure.py, 4 handoff, 3 integration and 2 unit definition tests by name
         tdd: added in repair green — test_an_unchanged_file_that_returned_to_a_removed_path_is_named (a seeded defect survived without it), test_a_directory_at_a_created_path_is_named
         tdd: file or link in place of a directory, red — two tests of the steps create and write fail, because the named command replaced the file or the link; green after worktree_identity refuses a parent that is no directory; 2 more seeded defects caught, 95 tests in the file, the focused groups were repeated
         seeded defects of the repair — 13 in a scratch copy, all caught, one only after a test was added
         decision: repeat means to ask closure-step again and to run the command that it names then
         limit: a superseded pull request with a changed head can only be abandoned
         timing: unit delivery-rebuild raised to 900 and 1800 seconds; the groups took about 22 minutes under heavy host load
         verification: review T-09 check none — unavailable
         second review finding (important) — scripts/delivery_controller.py step_command — the named create command replaces an ignored file whose path the base began to track; switch has the same form
         second review finding (important) — scripts/delivery_controller.py commit_step, scripts/delivery_closure.py open_paths and the runbook — after an unexpected commit of the first closure the named create fails without end, or removes the archived files from the checkout and refuses them with a wrong cause
         second review (optional, open) — a shared file with the execute bit stops a first closure because Finalization drops the bit; leftovers under a detached HEAD or after an interrupted create are refused as foreign; an untracked file in the way of create is named only by Git; a path with [ in its name is denied by the hook; refusals do not say whether text, mode or index differs
         second review evidence — the three findings of the first review are closed except for these two cases; 30 tests of the new file, 23 of check-delivery-closure.py, 5 integration tests, source guard, lint-instructions, validate-task pass; 18 own scenarios; 10 of 10 seeded defects caught
         tdd: second repair level integration — 21 tests added in scripts/check-delivery-rebuild.py, 116 in the file: 8 in RebuiltSteps, 13 in FirstSteps
         tdd: second repair red — 18 fail: create and switch replace an ignored file, the first closure names create or refuses its own files after an unexpected commit, and no refusal names a command that restores the text of Finalization
         tdd: second repair pins — test_an_ignored_file_at_a_closure_path_is_kept, test_an_ignored_file_is_kept_before_the_checkout_is_cleared, test_a_delivery_without_a_managed_worktree_starts_from_its_older_tip; test_the_commit_that_a_hook_changed_is_kept_by_its_new_name fails only because its command is not in backticks
         tdd: second repair check of the tests — all 21 pass on a prototype outside the repository
         decision: a refusal names a restore command only where it can lose no text: file or index entry missing, equal to HEAD or the expected tree, or its blob in a commit that a ref reaches; every other text has to be saved first
         tdd: amended before the freeze — test_the_text_of_finalization_is_restored_by_the_named_command, with 3 new tests for unsaved text, mixed paths and missing Git objects; all 4 fail on the committed code
         tdd: second repair green — the 24 tests of the repair and 3 added in green pass, 122 in the file; the committed tests of FirstSteps, FirstClosure and LostClosure and the foreign-change tests of RebuiltSteps pass in short groups
         tdd: added in second repair green — test_a_file_outside_the_closure_gets_the_text_of_its_own_branch_back, test_a_returned_file_has_to_be_moved_away, test_an_older_accepted_tip_needs_no_way_back, each because a seeded defect survived
         seeded defects of the second repair — 18 in a scratch copy, all caught
         limit: git gc removes unreferenced objects after its expiry; then the refusal says that the tree of the closure is no Git object
         known test defect — scripts/check-delivery-closure.py fails at times while it removes its temporary directory (Directory not empty: .git); 2 of 16 parallel runs, no assertion failed; for the unit after the final run
         third review finding (important) — scripts/delivery_closure.py store_first_tree and the runbook — a closure that an earlier version began cannot be reserved although its files are intact, and the documented way out does not work; introduced by the second repair
         third review finding (important, low plausibility) — scripts/delivery_controller.py commit_step — while a closure is rebuilt, create and switch leave a commit of a detached checkout without a ref
         third review (optional, open) — an unfinished merge makes the named soft reset fail again and again; the search for a kept text has no total time limit; no test for a failed search; added files are treated too cautiously; the message for a link speaks of a text; branch names in messages are not quoted
         third review evidence — both findings of the second review are closed for the reported cases; 76 tests of the new file, 5 handoff, 4 integration and 1 state test, source guard, lint-instructions, validate-task pass; check-delivery-closure.py 1 error of 23 with unknown cause, then 23 of 23; 7 of 8 seeded defects caught
         third repair (approved by the owner, beyond the limit of two) — store_first_tree stores a recorded file again when its Git object is missing and the file still has the recorded content and mode; it also compares the identity of the stored text; a changed or missing file is refused by name and nothing is reserved
         third repair — check_detached_commit refuses create and switch while the checkout is detached at a commit that no ref reaches, and names git branch <new name> <commit>
         tdd: third repair level integration — 9 tests added, 131 in the file; red — 7 fail for the missing behaviour, 2 are pins: test_a_detached_commit_with_a_ref_does_not_stop_the_new_branch, test_a_detached_commit_with_a_ref_does_not_stop_the_checkout_of_the_branch
         tdd: third repair, amended frozen test (approved by the owner) — FirstSteps.test_a_closure_without_stored_files_names_the_cause demanded a refusal for an intact file and a manual git hash-object, which was the defect itself; now a changed and a missing file are refused by name and the intact file is reserved; its part about the lost tree is unchanged
         tdd: third repair green — the 10 tests of the repair, 11 nearest tests of the same file and 4 integration tests pass; a scratch probe shows that a text changed between comparison and write is refused; no complete suite was run
         decision (owner, 2026-12-27) — recommended options are carried out without a question; unlikely findings without data loss go to the unit after the final run; only the deployment needs a separate approval
         fourth review evidence — DONE without important findings; the 6 tests for missing objects, 2 for detached commits, 3 nearest tests, 11 own scenarios, source guard and validate-task pass; 8 of 9 seeded defects caught, the comparison of the stored text has no test
         fourth review (optional, open) — a stash counts as a ref that keeps a detached commit; a file that disappears during the reservation is refused without its name; the runbook names only one cause of a detached commit
  branch: feat/closure-rebuild
  base_branch: feat/worktree-finalization
  base_commit: 01d00cfd1cff837b31370f95e27bd8a51957bc20
  commits: fc16cf7506c49ab8cb3088456e64e43773f44809, da9e06209243484b978b268c703d5f7c66adf68c, 286ff33c10c30cb3fdfadc6c587944c8a5b44ddf, 217d9042efa578bd2099b0bae152f74d3d87bcdb, 2c4f3d38cabed1f19621bb2b89ea90aa03e17824, a8f3dd77f6e07cb70e9277868663d6577b9f5ab7, 344656131a7ec229ddbf3f7197113c638c0bfc94, abe0a9272ad2c7a346a038f4d2e1b3b1f387087f, 905a1a4350d138d57bb0d611cf2975ca683cdf8f, 1ef8139a51093f006ed9d4f971f53b33c6b008d4, 028dbb3d087b4e3a107920ab53ab6eb5c38aab14, 1e4802f7da63e18958edddd03ea39cc388847d72, 20faf2430e5b737737c34aa78d26a73dd9d1d6d1, f9ab5c09d99570fa2577359cec1e3e0c41effaba, 0a75d021aec5926f7df352cfa481ad97a994fc87, e8cd984dbd45d3591685b8fe673e30c05625630e, 5c78bb265754df45516b201f9dbbf19cd8fe47fe
  pr: none

T-10 | Worktree cleanup | atomic-tests: green | atomic-execution: complete | atomic-validation: complete
  last_action: independent review passed for five cleanup regressions at aa3708d7; combined suite deferred
  review: previous closure authorized a fresh worktree, archive damage and late hook files escaped the final check
  repair: exclude earlier delivery keys, retain ambiguous legacy worktrees, check archived bytes and record inventory
  evidence: five focused regressions failed on their respective pre-fix revisions and passed after repair
  remaining: verify the combined candidate, preserve the previous stack and run deferred suites only after portfolio implementation
  target_files: scripts/delivery_cleanup.py, scripts/delivery-session.py, scripts/check-delivery-cleanup.py
  blocker: none
  notes: from review: a workspace record without a delivery needs an owner step that ends it; a start that always fails or that names a mistaken base otherwise also refuses the in-place delivery and the right base, and the conditions in C-7 would not end such a record
         from review: print the restore commands of the workspace-diverged refusal only for files whose content equals the old or the new tip, because agents read these messages too
         from the closure rebuild: a superseded attempt with a head is the recorded head of the cleanup contract, one with head null has its branch at parent, number null means never published
         from the closure rebuild: a closure that somebody else merged ends only by abandonment and leaves no closure receipt, so the cleanup needs an answer for this worktree
         decision (allowed by the owner, 2026-12-27) — C-7 lets an explicit owner request end a worktree without a delivery, or with an abandoned one, only when every commit is reachable from the base; this also covers a closure that somebody else merged without a squash; a squash merge keeps the worktree and names its commits
         context-packet: implementer none — unavailable
         tdd: level integration — scripts/check-delivery-cleanup.py, 32 tests with real sessions, worktrees and killed processes
         tdd: red — the 26 tests failed before the implementation, 25 with an unrecognized argument, one because restore commands covered files with their own text
         tdd: green — 32 of 32 pass, run in groups by class; the 26 frozen tests are unchanged
         tdd: added in green — test_a_condition_that_fails_after_an_interruption_moves_the_scoped_records_back, test_a_file_that_changes_before_the_removal_keeps_the_worktree, test_a_commit_that_only_the_head_log_knows_keeps_the_worktree (each red first); test_a_state_of_git_that_a_removal_would_lose_keeps_the_worktree, test_an_environment_file_in_the_evidence_keeps_the_worktree, test_a_logged_commit_without_an_object_does_not_stop_the_cleanup (passed at once)
         limits: no fetch; branches without a checkout or HEAD log are not seen; a half-done Git removal stays and is reported; a file written between the second check and the removal by Git is lost; commits are checked once
         for the final run — check-inventory-amendment.py has a limit of 30 seconds per case and fails under heavy load; run it alone
         context-packet: validator none — unavailable
         review finding (important) — scripts/delivery_cleanup.py checkouts — the check of the HEAD log passes silently with relative worktree paths, a log line that is not UTF-8 or the reftable format
         review finding (important) — scripts/delivery_cleanup.py — a repository below a directory with tracked files and files in an uninitialised submodule are listed by no Git command and are removed
         review finding (important) — scripts/delivery_cleanup.py — commits that only refs of the worktree hold are lost
         review finding (important) — scripts/delivery_cleanup.py and holds_only in scripts/delivery_workspace.py — a clean filter hides text that only the file holds, so it is removed, or a restore command discards it
         review finding (important) — scripts/delivery_cleanup.py late_reasons — a commit made while the evidence is archived is lost
         review finding (important) — scripts/delivery_cleanup.py and C-7 — the lock file of the state tool keeps every normal worktree
         review (optional, open) — a failed removal can lose the registration; a kill after the removal without evidence never completes; a missing registered directory after a rebuilt closure is refused without a cause; a creation time ahead of the clock waits without end; an initialised submodule is refused without a cause; new archive directories are not synchronised; three checks have no test
         review evidence — 8 cleanup tests, source guard, validate-task pass; 6 of 9 seeded defects caught; the procedure for a closure merged with a squash works
         tdd: repair level integration — 22 tests added, 54 in the file; red — 17 fail, 5 characterise checks that had no test or cases without an obstacle
         tdd: repair, corrected frozen test — Filters.test_a_filter_that_changes_every_file_is_no_obstacle had its clean and smudge commands reversed and failed in its own setup; the pair is swapped
         tdd: repair green — 54 of 54 pass in groups by class; the reproductions of the review are now kept with a reason
         added by the author — MERGE_AUTOSTASH of the worktree counts as a tip
         limits: disposable directories are not examined; without a HEAD log, abandoned detached commits are not seen; a filter comparison runs the configured command; line endings without a filter are not compared; work between the last check and the removal by Git is lost
         for the final run — check-inventory-amendment.py also exceeds 30 seconds alone at a load of about 36, on the earlier commit too; repeat it on a quiet host
  branch: fix/worktree-lifecycle
  base_branch: feat/closure-rebuild
  base_commit: e31fe0d778e63c3114acc82a469121e244f26f95
  commits: 143c2b321f504f9a7781f5d74e5a62d0c564df4c, dc0ebc20216c9342a69653c5dd1b6e54268c0e62, f7835836872d988c2cba082e10b5e3904b137883, ca1c8e5a3430b75a333529bdb8589dabd03fe488, 683ade36478d5e12da6dedf8ceb47d500c190f63, d8ef5a0eb9806a6c69319e6e65c763df3c6f1032, f86287894a5c50ef15813603b5f9bbb10c969c6e, feac58ed3177a401ba25ee5011c646646414a103, 2c4ddba8d87b27132948ada6f76b373f96230472, 6b3a7a854ed98efcf407d180f85a335ba4cb9e76, 3aaf0d79c718d6e0d2938a271d34043ea061b8bf, 02f59c55eb3c56ecafd5ee5d8d9b3bc1422d6a3f, aa3708d7029625d3c6c506a2e8d7a73283ad439d
  pr: none

T-11 | CodeGraph builds beside open sessions | atomic-tests: green | atomic-execution: complete | atomic-validation: complete
  last_action: independent focused validation passed
  target_files: scripts/codegraph_cache.py, scripts/codegraph-navigation.py, scripts/check-codegraph-cache.py
  blocker: none
  notes:
         red: two failing gate cases. Green: four focused checks. Independent review: three passed at 6a401da3. Session probes verified with owner permission.
  branch: feat/shared-index-gate
  base_branch: fix/worktree-lifecycle
  base_commit: 8f219e6a1c17533b30cf27dad0e3862439fe8ee2
  commits: d854f14bd9eba595fe7877d006d442eb89d3b850, 6a401da31f361094afaf34b0c901c951f0800773
  pr: none

T-12 | Deployment gate | atomic-tests: green | atomic-execution: complete | atomic-validation: complete
  last_action: independent focused validation passed
  target_files: scripts/delivery-session.py, scripts/sync.sh, scripts/deploy-skills.py, scripts/check-delivery-deployment.py, scripts/check-deploy-skills.py
  blocker: none
  notes: from review: exclusive_gate does not retry, so a lock listing can briefly refuse deployment
         red: three failures. Green: three isolated deployment cases, four regressions and one packaging check. Independent review passed three cases on e96543a8. Additional fixture in scripts/check-context-tiering.py.
  branch: feat/deployment-gate
  base_branch: feat/shared-index-gate
  base_commit: 8248688f8f47a28a571451560b553f368aed8df8
  commits: b4e5956451b695bee5c937a062330abf98bd2c10, e96543a8b40a39498f6efa101025c7d952840e5d
  pr: none

T-13 | Workflows, rules and documentation | atomic-tests: green | atomic-execution: complete | atomic-validation: complete
  last_action: independent focused validation passed
  target_files: workflows/deliver-spec.md, workflows/spec-run.md, workflows/spec-draft.md, workflows/bugfix.md, workflows/discovery-finalize.md, workflows/execution-finalize.md, workflows/validation-finalize.md, workflows/finalization.md, rules/contract-phase-control.md, rules/contract-delivery.md, rules/contract-delivery-recovery.md, docs/USAGE.md, .ai/context/runbook.md, .ai/specs/027-parallel-execution-program.md, scripts/check-delivery-workflows.py, scripts/validate-contracts.sh
  blocker: none
  notes: from review: scripts/README.md still describes one common-directory lease
         from review: a submodule or a repository with a separate Git directory gets no spec worktree, because the refusal takes the path from git worktree list; document this limit and name the cause in the refusal of scripts/delivery_workspace.py, test first
         red: entry, numbering, closure order, atomic architecture and retention. Green: 21 workflow tests and one retention test. Fresh review passed after numbering repair. Moved review after staging per reviewer. Both harness exports deferred.
  branch: feat/workspace-contracts
  base_branch: feat/deployment-gate
  base_commit: 1000e071647c456e4f1e2c312b5d7f539155aa79
  commits: 554237d62b7a8f87e9e477d7ba2257ccb159afcc, e04b867faa5e4e459fa6d5b15c2f3b2aa5e4af95, a9d173c58e17c734bad1c782b8f3a4958c067b67, 39ee58a41dd05947985da1089ec3aa0d8d0483f2, 2d177582f566780cf20b602911db9b08502b062b, ce5df0bd5486897500e67e2400e255307ebcab97, 23f67d4ba6229a408648b2446a832957339f335c
  pr: none

## Model Selection
selection-anthropic: {"decisions":{"T-01":{"confidence":"preliminary","description_sha256":"372d5c44c346d7b92a2e493dd3ff7aea3cfda52f3d0dcf4709d89885797fb339","effort":null,"evidence":["current Claude Code session","Agent tool without a model argument inherits the session model; used in this session for the review agent"],"kind":"session-default","model":null,"observation_date":"2026-12-25","observed_default":{"id":"claude-opus-5-6","provider":"anthropic"},"provider":"anthropic","reasons":["No verified candidate with current support and requested effort","claude-sonnet-5-5: current-support-unknown-or-unavailable, effort-unsupported-or-unknown, hard-quality-proof-required","claude-sonnet-5-5: current-support-unknown-or-unavailable, effort-unsupported-or-unknown, hard-quality-proof-required","Observed permitted session route"],"route_observation":"Agent tool without a model argument inherits the session model; used in this session for the review agent","row_sha256":"cb97b26416b3f863e379b66c5fce25d0ed3ebab24fef39a8b62e94f4b4d5c924","status":"selected","unknowns":["verified-effort-support-unconfirmed","claude-sonnet-5-5: catalog-unlisted","claude-sonnet-5-5: harness-unavailable","claude-sonnet-5-5: quality-unknown","claude-sonnet-5-5: traits-unknown","claude-sonnet-5-5: current-support-unknown-or-unavailable","claude-sonnet-5-5: effort-unsupported-or-unknown","claude-sonnet-5-5: catalog-unlisted","claude-sonnet-5-5: harness-unavailable","claude-sonnet-5-5: quality-unknown","claude-sonnet-5-5: traits-unknown","claude-sonnet-5-5: current-support-unknown-or-unavailable","claude-sonnet-5-5: effort-unsupported-or-unknown","inherited-effort","quality-unknown"]},"T-02":{"confidence":"preliminary","description_sha256":"2dd976410b421b7498488d817835ae7ea49c09d7eb4633f922610d548aa14ab2","effort":null,"evidence":["current Claude Code session","Agent tool without a model argument inherits the session model; used in this session for the review agent"],"kind":"session-default","model":null,"observation_date":"2026-12-25","observed_default":{"id":"claude-opus-5-6","provider":"anthropic"},"provider":"anthropic","reasons":["No verified candidate with current support and requested effort","claude-sonnet-5-5: current-support-unknown-or-unavailable, effort-unsupported-or-unknown, hard-quality-proof-required","claude-sonnet-5-5: current-support-unknown-or-unavailable, effort-unsupported-or-unknown, hard-quality-proof-required","Observed permitted session route"],"route_observation":"Agent tool without a model argument inherits the session model; used in this session for the review agent","row_sha256":"2262579cf7a04e5a3e93668b44324d9806dc3651a8088cc920befe00b2a0d921","status":"selected","unknowns":["verified-effort-support-unconfirmed","claude-sonnet-5-5: catalog-unlisted","claude-sonnet-5-5: harness-unavailable","claude-sonnet-5-5: quality-unknown","claude-sonnet-5-5: traits-unknown","claude-sonnet-5-5: current-support-unknown-or-unavailable","claude-sonnet-5-5: effort-unsupported-or-unknown","claude-sonnet-5-5: catalog-unlisted","claude-sonnet-5-5: harness-unavailable","claude-sonnet-5-5: quality-unknown","claude-sonnet-5-5: traits-unknown","claude-sonnet-5-5: current-support-unknown-or-unavailable","claude-sonnet-5-5: effort-unsupported-or-unknown","inherited-effort","quality-unknown"]},"T-03":{"confidence":"preliminary","description_sha256":"9a43182c99544a43034eedb31f4146be6c92224151a42171d22c3d21740386cf","effort":null,"evidence":["current Claude Code session","Agent tool without a model argument inherits the session model; used in this session for the review agent"],"kind":"session-default","model":null,"observation_date":"2026-12-25","observed_default":{"id":"claude-opus-5-6","provider":"anthropic"},"provider":"anthropic","reasons":["No verified candidate with current support and requested effort","claude-sonnet-5-5: current-support-unknown-or-unavailable, effort-unsupported-or-unknown","claude-sonnet-5-5: current-support-unknown-or-unavailable, effort-unsupported-or-unknown","Observed permitted session route"],"route_observation":"Agent tool without a model argument inherits the session model; used in this session for the review agent","row_sha256":"842115a41801df646c1997a9ede7dcc71201e454572c93108e906adadfed69e8","status":"selected","unknowns":["verified-effort-support-unconfirmed","claude-sonnet-5-5: catalog-unlisted","claude-sonnet-5-5: harness-unavailable","claude-sonnet-5-5: quality-unknown","claude-sonnet-5-5: traits-unknown","claude-sonnet-5-5: current-support-unknown-or-unavailable","claude-sonnet-5-5: effort-unsupported-or-unknown","claude-sonnet-5-5: catalog-unlisted","claude-sonnet-5-5: harness-unavailable","claude-sonnet-5-5: quality-unknown","claude-sonnet-5-5: traits-unknown","claude-sonnet-5-5: current-support-unknown-or-unavailable","claude-sonnet-5-5: effort-unsupported-or-unknown","inherited-effort","quality-unknown"]},"T-04":{"confidence":"preliminary","description_sha256":"835ea27b6e36aa10a527ca354067b31a573b7aab500a040113e68568b8c19324","effort":null,"evidence":["current Claude Code session","Agent tool without a model argument inherits the session model; used in this session for the review agent"],"kind":"session-default","model":null,"observation_date":"2026-12-25","observed_default":{"id":"claude-opus-5-6","provider":"anthropic"},"provider":"anthropic","reasons":["No verified candidate with current support and requested effort","claude-sonnet-5-5: current-support-unknown-or-unavailable, effort-unsupported-or-unknown","claude-sonnet-5-5: current-support-unknown-or-unavailable, effort-unsupported-or-unknown","Observed permitted session route"],"route_observation":"Agent tool without a model argument inherits the session model; used in this session for the review agent","row_sha256":"cac64eeab0e62617348874c06416841693979eeecac6035551156a63e35ece76","status":"selected","unknowns":["verified-effort-support-unconfirmed","claude-sonnet-5-5: catalog-unlisted","claude-sonnet-5-5: harness-unavailable","claude-sonnet-5-5: quality-unknown","claude-sonnet-5-5: traits-unknown","claude-sonnet-5-5: current-support-unknown-or-unavailable","claude-sonnet-5-5: effort-unsupported-or-unknown","claude-sonnet-5-5: catalog-unlisted","claude-sonnet-5-5: harness-unavailable","claude-sonnet-5-5: quality-unknown","claude-sonnet-5-5: traits-unknown","claude-sonnet-5-5: current-support-unknown-or-unavailable","claude-sonnet-5-5: effort-unsupported-or-unknown","inherited-effort","quality-unknown"]},"T-05":{"confidence":"preliminary","description_sha256":"a5a163f394efbea5e4a0d1898a493734a24660a08db7c83521f8b2c42e56b357","effort":null,"evidence":["current Claude Code session","Agent tool without a model argument inherits the session model; used in this session for the review agent"],"kind":"session-default","model":null,"observation_date":"2026-12-26","observed_default":{"id":"claude-opus-5-6","provider":"anthropic"},"provider":"anthropic","reasons":["No verified candidate with current support and requested effort","claude-sonnet-5-5: current-support-unknown-or-unavailable, effort-unsupported-or-unknown, hard-quality-proof-required","claude-sonnet-5-5: current-support-unknown-or-unavailable, effort-unsupported-or-unknown, hard-quality-proof-required","Observed permitted session route"],"route_observation":"Agent tool without a model argument inherits the session model; used in this session for the review agent","row_sha256":"0ceb746f6fae9323ee518a0e46a560b4bf01b0005cf16da1b52a7a3804061028","status":"selected","unknowns":["verified-effort-support-unconfirmed","claude-sonnet-5-5: catalog-unlisted","claude-sonnet-5-5: harness-unavailable","claude-sonnet-5-5: quality-unknown","claude-sonnet-5-5: traits-unknown","claude-sonnet-5-5: current-support-unknown-or-unavailable","claude-sonnet-5-5: effort-unsupported-or-unknown","claude-sonnet-5-5: catalog-unlisted","claude-sonnet-5-5: harness-unavailable","claude-sonnet-5-5: quality-unknown","claude-sonnet-5-5: traits-unknown","claude-sonnet-5-5: current-support-unknown-or-unavailable","claude-sonnet-5-5: effort-unsupported-or-unknown","inherited-effort","quality-unknown"]},"T-06":{"confidence":"preliminary","description_sha256":"268ad26b86b3867cf519d042722d66a5e63cb448cdaf81c14be5d1f73e2bf874","effort":null,"evidence":["current Claude Code session","Agent tool without a model argument inherits the session model; used in this session for the review agent"],"kind":"session-default","model":null,"observation_date":"2026-12-26","observed_default":{"id":"claude-opus-5-6","provider":"anthropic"},"provider":"anthropic","reasons":["No verified candidate with current support and requested effort","claude-sonnet-5-5: current-support-unknown-or-unavailable, effort-unsupported-or-unknown","claude-sonnet-5-5: current-support-unknown-or-unavailable, effort-unsupported-or-unknown","Observed permitted session route"],"route_observation":"Agent tool without a model argument inherits the session model; used in this session for the review agent","row_sha256":"c3472f40c1300c62a3aa350b5d9b438e5bf348f996385220a750467998c3302c","status":"selected","unknowns":["verified-effort-support-unconfirmed","claude-sonnet-5-5: catalog-unlisted","claude-sonnet-5-5: harness-unavailable","claude-sonnet-5-5: quality-unknown","claude-sonnet-5-5: traits-unknown","claude-sonnet-5-5: current-support-unknown-or-unavailable","claude-sonnet-5-5: effort-unsupported-or-unknown","claude-sonnet-5-5: catalog-unlisted","claude-sonnet-5-5: harness-unavailable","claude-sonnet-5-5: quality-unknown","claude-sonnet-5-5: traits-unknown","claude-sonnet-5-5: current-support-unknown-or-unavailable","claude-sonnet-5-5: effort-unsupported-or-unknown","inherited-effort","quality-unknown"]},"T-07":{"confidence":"preliminary","description_sha256":"b7299bbd2ae6806bd41ed29ca4e7d4374f9a854bd1e97f392640527c69544085","effort":null,"evidence":["current Claude Code session","Agent tool without a model argument inherits the session model; used in this session for the review agent"],"kind":"session-default","model":null,"observation_date":"2026-12-26","observed_default":{"id":"claude-opus-5-6","provider":"anthropic"},"provider":"anthropic","reasons":["No verified candidate with current support and requested effort","claude-sonnet-5-5: current-support-unknown-or-unavailable, effort-unsupported-or-unknown, hard-quality-proof-required","claude-sonnet-5-5: current-support-unknown-or-unavailable, effort-unsupported-or-unknown, hard-quality-proof-required","Observed permitted session route"],"route_observation":"Agent tool without a model argument inherits the session model; used in this session for the review agent","row_sha256":"7b1af7d495e8987a702664d6adf53553477a06bcd3db6185a76537ed51f0fc5b","status":"selected","unknowns":["verified-effort-support-unconfirmed","claude-sonnet-5-5: catalog-unlisted","claude-sonnet-5-5: harness-unavailable","claude-sonnet-5-5: quality-unknown","claude-sonnet-5-5: traits-unknown","claude-sonnet-5-5: current-support-unknown-or-unavailable","claude-sonnet-5-5: effort-unsupported-or-unknown","claude-sonnet-5-5: catalog-unlisted","claude-sonnet-5-5: harness-unavailable","claude-sonnet-5-5: quality-unknown","claude-sonnet-5-5: traits-unknown","claude-sonnet-5-5: current-support-unknown-or-unavailable","claude-sonnet-5-5: effort-unsupported-or-unknown","inherited-effort","quality-unknown"]},"T-08":{"confidence":"preliminary","description_sha256":"aef77b104a6deca1af10007e24fb07c00d246a1ecfdf1af6979675bd02091d20","effort":null,"evidence":["current Claude Code session","Agent tool without a model argument inherits the session model; used in this session for the review agent"],"kind":"session-default","model":null,"observation_date":"2026-12-26","observed_default":{"id":"claude-opus-5-6","provider":"anthropic"},"provider":"anthropic","reasons":["No verified candidate with current support and requested effort","claude-sonnet-5-5: current-support-unknown-or-unavailable, effort-unsupported-or-unknown, hard-quality-proof-required","claude-sonnet-5-5: current-support-unknown-or-unavailable, effort-unsupported-or-unknown, hard-quality-proof-required","Observed permitted session route"],"route_observation":"Agent tool without a model argument inherits the session model; used in this session for the review agent","row_sha256":"2eab8473d9cc474e9b8c284baa2040ab05576a1e87c91ff91778f59002d829ae","status":"selected","unknowns":["verified-effort-support-unconfirmed","claude-sonnet-5-5: catalog-unlisted","claude-sonnet-5-5: harness-unavailable","claude-sonnet-5-5: quality-unknown","claude-sonnet-5-5: traits-unknown","claude-sonnet-5-5: current-support-unknown-or-unavailable","claude-sonnet-5-5: effort-unsupported-or-unknown","claude-sonnet-5-5: catalog-unlisted","claude-sonnet-5-5: harness-unavailable","claude-sonnet-5-5: quality-unknown","claude-sonnet-5-5: traits-unknown","claude-sonnet-5-5: current-support-unknown-or-unavailable","claude-sonnet-5-5: effort-unsupported-or-unknown","inherited-effort","quality-unknown"]},"T-09":{"confidence":"preliminary","description_sha256":"06a8f7cf9d436a6fd00b1fe07da3fff56442a9279c6aca42dbf4427d0448c473","effort":null,"evidence":["current Claude Code session","Agent tool without a model argument inherits the session model; used in this session for the review agent"],"kind":"session-default","model":null,"observation_date":"2026-12-26","observed_default":{"id":"claude-opus-5-6","provider":"anthropic"},"provider":"anthropic","reasons":["No verified candidate with current support and requested effort","claude-sonnet-5-5: current-support-unknown-or-unavailable, effort-unsupported-or-unknown, hard-quality-proof-required","claude-sonnet-5-5: current-support-unknown-or-unavailable, effort-unsupported-or-unknown, hard-quality-proof-required","Observed permitted session route"],"route_observation":"Agent tool without a model argument inherits the session model; used in this session for the review agent","row_sha256":"246e0d880024c7c078863af541c9b9d7d6984895a6d69871c02acce610c90088","status":"selected","unknowns":["verified-effort-support-unconfirmed","claude-sonnet-5-5: catalog-unlisted","claude-sonnet-5-5: harness-unavailable","claude-sonnet-5-5: quality-unknown","claude-sonnet-5-5: traits-unknown","claude-sonnet-5-5: current-support-unknown-or-unavailable","claude-sonnet-5-5: effort-unsupported-or-unknown","claude-sonnet-5-5: catalog-unlisted","claude-sonnet-5-5: harness-unavailable","claude-sonnet-5-5: quality-unknown","claude-sonnet-5-5: traits-unknown","claude-sonnet-5-5: current-support-unknown-or-unavailable","claude-sonnet-5-5: effort-unsupported-or-unknown","inherited-effort","quality-unknown"]},"T-10":{"confidence":"preliminary","description_sha256":"b40cb5ac4fc75ca106d84a9b01a0acd5b178ebf55c99a5544965ffcdc0b1a40a","effort":null,"evidence":["current Claude Code session","Agent tool without a model argument inherits the session model; used in this session for the review agent"],"kind":"session-default","model":null,"observation_date":"2026-12-27","observed_default":{"id":"claude-opus-5-6","provider":"anthropic"},"provider":"anthropic","reasons":["No verified candidate with current support and requested effort","claude-sonnet-5-5: current-support-unknown-or-unavailable, effort-unsupported-or-unknown, hard-quality-proof-required","claude-sonnet-5-5: current-support-unknown-or-unavailable, effort-unsupported-or-unknown, hard-quality-proof-required","Observed permitted session route"],"route_observation":"Agent tool without a model argument inherits the session model; used in this session for the review agent","row_sha256":"d5190d4f76c5cf69655761ef8a7426a296ec46c9afd690695bffa904822aee98","status":"selected","unknowns":["verified-effort-support-unconfirmed","claude-sonnet-5-5: catalog-unlisted","claude-sonnet-5-5: harness-unavailable","claude-sonnet-5-5: quality-unknown","claude-sonnet-5-5: traits-unknown","claude-sonnet-5-5: current-support-unknown-or-unavailable","claude-sonnet-5-5: effort-unsupported-or-unknown","claude-sonnet-5-5: catalog-unlisted","claude-sonnet-5-5: harness-unavailable","claude-sonnet-5-5: quality-unknown","claude-sonnet-5-5: traits-unknown","claude-sonnet-5-5: current-support-unknown-or-unavailable","claude-sonnet-5-5: effort-unsupported-or-unknown","inherited-effort","quality-unknown"]},"T-11":{"confidence":"preliminary","description_sha256":"5390f7f1b1855fd9d7a59929eafbc796a23e7c445ac57ef618ce0659f9d230e7","effort":null,"evidence":["current Claude Code session","Agent tool without a model argument inherits the session model; used in this session for the review agent"],"kind":"session-default","model":null,"observation_date":"2026-12-27","observed_default":{"id":"claude-opus-5-6","provider":"anthropic"},"provider":"anthropic","reasons":["No verified candidate with current support and requested effort","claude-sonnet-5-5: current-support-unknown-or-unavailable, effort-unsupported-or-unknown","claude-sonnet-5-5: current-support-unknown-or-unavailable, effort-unsupported-or-unknown","Observed permitted session route"],"route_observation":"Agent tool without a model argument inherits the session model; used in this session for the review agent","row_sha256":"da2503ed8acd81ce6660a8fd07b87449a9409e9a1f549bb91dcdd94c2a74deff","status":"selected","unknowns":["verified-effort-support-unconfirmed","claude-sonnet-5-5: catalog-unlisted","claude-sonnet-5-5: harness-unavailable","claude-sonnet-5-5: quality-unknown","claude-sonnet-5-5: traits-unknown","claude-sonnet-5-5: current-support-unknown-or-unavailable","claude-sonnet-5-5: effort-unsupported-or-unknown","claude-sonnet-5-5: catalog-unlisted","claude-sonnet-5-5: harness-unavailable","claude-sonnet-5-5: quality-unknown","claude-sonnet-5-5: traits-unknown","claude-sonnet-5-5: current-support-unknown-or-unavailable","claude-sonnet-5-5: effort-unsupported-or-unknown","inherited-effort","quality-unknown"]},"T-12":{"confidence":"preliminary","description_sha256":"bb4557ff63620dfd597b6f801ca7f890e0a3a4b9ca86e1bc462408fe328b9721","effort":null,"evidence":["current Claude Code session","Agent tool without a model argument inherits the session model; used in this session for the review agent"],"kind":"session-default","model":null,"observation_date":"2026-12-27","observed_default":{"id":"claude-opus-5-6","provider":"anthropic"},"provider":"anthropic","reasons":["No verified candidate with current support and requested effort","claude-sonnet-5-5: current-support-unknown-or-unavailable, effort-unsupported-or-unknown, hard-quality-proof-required","claude-sonnet-5-5: current-support-unknown-or-unavailable, effort-unsupported-or-unknown, hard-quality-proof-required","Observed permitted session route"],"route_observation":"Agent tool without a model argument inherits the session model; used in this session for the review agent","row_sha256":"14f27604a090366e270b24f9725a9b12a6e14267592f6517306ac815e40ee807","status":"selected","unknowns":["verified-effort-support-unconfirmed","claude-sonnet-5-5: catalog-unlisted","claude-sonnet-5-5: harness-unavailable","claude-sonnet-5-5: quality-unknown","claude-sonnet-5-5: traits-unknown","claude-sonnet-5-5: current-support-unknown-or-unavailable","claude-sonnet-5-5: effort-unsupported-or-unknown","claude-sonnet-5-5: catalog-unlisted","claude-sonnet-5-5: harness-unavailable","claude-sonnet-5-5: quality-unknown","claude-sonnet-5-5: traits-unknown","claude-sonnet-5-5: current-support-unknown-or-unavailable","claude-sonnet-5-5: effort-unsupported-or-unknown","inherited-effort","quality-unknown"]},"T-13":{"confidence":"preliminary","description_sha256":"4802dce3df36021651598d8fefb189922c811606c2b528d8503d4cf6549764fe","effort":null,"evidence":["current Claude Code session","Agent tool without a model argument inherits the session model; used in this session for the review agent"],"kind":"session-default","model":null,"observation_date":"2026-12-27","observed_default":{"id":"claude-opus-5-6","provider":"anthropic"},"provider":"anthropic","reasons":["No verified candidate with current support and requested effort","claude-sonnet-5-5: current-support-unknown-or-unavailable, effort-unsupported-or-unknown","claude-sonnet-5-5: current-support-unknown-or-unavailable, effort-unsupported-or-unknown","Observed permitted session route"],"route_observation":"Agent tool without a model argument inherits the session model; used in this session for the review agent","row_sha256":"1be524e83e2f540b50e70e268b1f49ee9f0eb38ecced62b95d749ef1688b16b3","status":"selected","unknowns":["verified-effort-support-unconfirmed","claude-sonnet-5-5: catalog-unlisted","claude-sonnet-5-5: harness-unavailable","claude-sonnet-5-5: quality-unknown","claude-sonnet-5-5: traits-unknown","claude-sonnet-5-5: current-support-unknown-or-unavailable","claude-sonnet-5-5: effort-unsupported-or-unknown","claude-sonnet-5-5: catalog-unlisted","claude-sonnet-5-5: harness-unavailable","claude-sonnet-5-5: quality-unknown","claude-sonnet-5-5: traits-unknown","claude-sonnet-5-5: current-support-unknown-or-unavailable","claude-sonnet-5-5: effort-unsupported-or-unknown","inherited-effort","quality-unknown"]}},"provider":"anthropic","selection":"complete"}

## Improvement Proposals (T-01)

### Do Now
None

### Do Later
- Measure the lock suite on a quiet host and replace its provisional estimate of 5 seconds in scripts/test-set.json

### Optional
- Name the unusable file when --locks fails and still list the other locks
- Remove .evidence-* files that a killed evidence writer left
- Print an escaped form of the name in the spelling refusal, because two Unicode forms look equal

## Improvement Proposals (T-02)

### Do Now
None

### Do Later
- Recognize a checkout that was moved to another path when the overlap decision compares checkouts (T-03, workspace record)
- Compare a requested closure branch with the branches that other deliveries reserved but did not create yet (T-09)

### Optional
- Name the misnamed copy when a resume finds no unique record
- Name the owning record in the refusal for a specification that already belongs to a delivery
- Treat a recorded checkout path that cannot be compared as an unreadable record
- Compare the repository ID beside the origin name for pending effects
- Refuse a retarget and a closure branch beside a pending effect without a number and branch

## Improvement Proposals (T-03)

### Do Now
None

### Do Later
- Let the owner end a workspace record that has no delivery, because a start that always fails or has a mistaken base otherwise blocks the specification, also in place (T-10, needs a change of the C-7 conditions)
- Print the restore commands of the workspace-diverged refusal only for files whose content equals the old or the new tip (T-10)

### Optional
- Name the cause when Git refuses a branch update or a fast-forward, such as a leftover lock file or an ignored file in the way
- Name a specification that only the main checkout holds before a linked worktree is adopted
- Say that a directory that was moved away no longer has its own Git data

## Improvement Proposals (T-04)

### Do Now
None

### Do Later
- Decide which merge base the merge gate passes when a pull request has several, or treat an entry of any merge base as known, because a rename across criss-cross merges is otherwise reported as a collision (T-05)
- Name the restack as the next step when the first part of a stack was squash-merged and a later part renames its record, because the check then reports a false collision (T-05)

### Optional
- Name `git submodule update --init` in the refusal for a linked worktree whose submodule was deinitialized or is absent from the outer checkout
- Name a command that fetches missing directory objects, such as `git fetch --refetch --filter=blob:none`, in the refusal for a treeless clone
- Refuse or follow a committed symbolic link at a numbered directory, or state in C-6 that numbers behind it on other branches are not seen
- List the configured checkout of a submodule whose Git directory is marked bare by mistake

## Improvement Proposals (T-05)

### Do Now
None

### Do Later
- State in the delivery workflow: finish and review a candidate check before the lock is acquired, request a plan after every invalidated check, do not poll inside the wait for the lock, request a retarget without the lock, and reconcile with the recorded planned tip (T-13)
- Send complete false for every interrupted run in the workflow text (T-13)
- Measure the integration and workspace suites on a quiet host and correct expected_seconds in scripts/test-set.json, because a loaded host came close to the limit of 600 seconds

### Optional
- Say in the comment of unsuccessful that only an interruption in a test body leaves a case without a name
- Rewrap the architecture line on the missing closure rebuild
- Refuse the lock also for an open check that a lost session left, because finish with complete false can end it
- Store only the changed fields of superseded closure plans

## Improvement Proposals (T-06)

### Do Now
- Treat a link target with an escaped or encoded closing parenthesis as an unknown form (left for the unit after the final run)
- Recognise an HTML heading whose tag is split over lines (left for the unit after the final run)

### Do Later
- Refuse a single table row as new text of insert-entry outside the decision index, before workflows record deltas (T-13)
- Run phase-finalize, finalization-workflow, finalization-record and the full validator after the last unit

### Optional
- Ignore a heading tag inside complete inline code
- Report a conflict when a later cell of a specification row begins with the wanted number
- Map the minus sign to a hyphen when keys are compared

## Improvement Proposals (T-07)

### Do Now
- Say in the recovery journal section of restack.md that a damaged shared journal stops every worktree and a scoped one only its own, and explain D and T of the command (T-13)

### Do Later
- Pin with one assertion each: a command from a subdirectory of a worktree, a dangling link as existing journal, a damaged workspace record of another specification (unit after the final run)
- Refuse, or describe in the contract, a new journal when the workspace record of the same checkout is damaged (T-13)

### Optional
- Require that the task directory of journal-path lies in the given checkout

## Improvement Proposals (T-08)

### Do Now
- Read the bytes of a document in moving_link_plans, because a committed carriage return stops the archive step after the deletions; one test (unit after the final run)
- Count untracked files at an archive destination in the start check (unit after the final run)

### Do Later
- Refuse a decision key without a readable number when a change is recorded, and accept in the start check a status that another row can take (unit after the final run)
- Check the links of the previewed shared files instead of the pinned ones, and show the real path in the reason (unit after the final run)
- Complete the runbook: actions for the refusals of task and stored records, a reviewed replacement also corrects a change without a conflict, and a command that writes converted files again (T-13)

### Optional
- Use the current specification path for an adopted task whose specification stays
- Split check_start and remove the double reading branches of spec_eligible

## Improvement Proposals (T-09)

### Do Now
- Add a test for the comparison of the stored text, and name a file that disappears during the reservation (unit after the final run)
- Count only branches, tags and remote-tracking branches as refs that keep a detached commit (unit after the final run)

### Do Later
- Name an unfinished merge before a soft reset is named, limit the total time of the search for a kept text, and test a failed search (unit after the final run)
- Plan a closure again when the base adds a link in a file outside the closure, and keep the execute bit of a shared file in Finalization (unit after the final run)
- Settle a current closure that somebody else merged instead of requiring abandonment (unit after the final run)

### Optional
- Quote branch names in messages, say whether text, mode or index differs, and use the tree that store_first_tree returns
