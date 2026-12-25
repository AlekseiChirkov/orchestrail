spec_path: .ai/specs/044-parallel-spec-worktrees.md
contract_version: 0.9.0
flow: full
branch_model: per-composite
adr: .ai/adr/0062-task-unknown-parallel-spec-worktrees.md (Provisional)

## Phases
- discovery: complete
- execution: in-progress
- validation: not-started

## Task Analysis

→ archived to state-archive.md


### Assumptions
- Base of the stack → `origin/main` at `26651210`; the local `main` is behind and belongs to the owner's checkout (source: user, ADR-0062)
- Approval → the owner approved the specification and ADR-0062 on 2026-12-25; merge of the implementation and deployment need separate approval (source: user)
- Work location → a separate worktree; the source checkout stays unchanged while it serves live runs (source: specification Notes)
- Defects found in review → repaired without a new question while the approved requirements stay unchanged, test first and with a new independent validation, at most two attempts per subtask; then the owner decides (source: user, 2026-12-25)
- Order of subtasks → the split in the specification Notes, one stacked branch per subtask (source: specification Notes)
- flow: full — gate: 1fail 2fail 3fail 4fail (more than three files, public contracts, several modules, irreversible operations)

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

T-03 | Worktree provisioning and environment | atomic-tests: not-started | atomic-execution: not-started | atomic-validation: not-started
  last_action: created by decomposition
  target_files: scripts/delivery_workspace.py, scripts/delivery_state.py, scripts/delivery-session.py, scripts/check-delivery-workspace.py, templates/.ai/context/runbook.md
  blocker: none
  notes: context-packet: implementer none — unavailable; from review: a checkout that was moved to another path no longer matches its unresolved record in same_checkout (scripts/delivery_state.py), so a standalone writer opens in that working tree; recognize a moved checkout; from review: a bugfix task must keep one specification lock identity in todo and completed
  branch: feat/spec-worktrees
  base_branch: feat/record-overlap
  base_commit: fb0a1c219d3090eb55dc4b7fc5335897a030032f
  commits: none
  pr: none

T-04 | Number reservation | atomic-tests: not-started | atomic-execution: not-started | atomic-validation: not-started
  last_action: created by decomposition
  target_files: scripts/delivery_numbers.py, scripts/delivery-session.py, scripts/check-delivery-numbers.py
  blocker: none
  notes:

T-05 | Integration lock and moved base | atomic-tests: not-started | atomic-execution: not-started | atomic-validation: not-started
  last_action: created by decomposition
  target_files: scripts/delivery_controller.py, scripts/delivery_git.py, scripts/delivery_state.py, scripts/delivery-session.py, scripts/testing_candidate.py, scripts/testing_evidence.py, scripts/check-delivery-git.py, scripts/check-delivery-integration.py
  blocker: none
  notes:

T-06 | Knowledge deltas and rendering | atomic-tests: not-started | atomic-execution: not-started | atomic-validation: not-started
  last_action: created by decomposition
  target_files: scripts/delivery_knowledge.py, scripts/finalization_archive.py, scripts/check-delivery-knowledge.py
  blocker: none
  notes:

T-07 | Worktree-scoped restack and composite records | atomic-tests: not-started | atomic-execution: not-started | atomic-validation: not-started
  last_action: created by decomposition
  target_files: hooks/git_rails.py, scripts/composite_run.py, workflows/restack.md, tests/git-rails.sh, scripts/check-composite-run.py
  blocker: none
  notes:

T-08 | Finalization from a spec worktree | atomic-tests: not-started | atomic-execution: not-started | atomic-validation: not-started
  last_action: created by decomposition
  target_files: scripts/finalization_evidence.py, scripts/finalization_knowledge.py, scripts/finalization_archive.py, scripts/phase-finalize.py, hooks/git_rails.py, tests/git-rails.sh, scripts/check-phase-finalize.py, scripts/check-finalization-worktree.py
  blocker: none
  notes:

T-09 | Closure on a moving base | atomic-tests: not-started | atomic-execution: not-started | atomic-validation: not-started
  last_action: created by decomposition
  target_files: scripts/delivery_closure.py, scripts/delivery_controller.py, scripts/delivery-session.py, scripts/check-delivery-closure.py
  blocker: none
  notes: from review: reserve_closure_branch accepts a branch that another delivery reserved but did not create yet

T-10 | Worktree cleanup | atomic-tests: not-started | atomic-execution: not-started | atomic-validation: not-started
  last_action: created by decomposition
  target_files: scripts/delivery_cleanup.py, scripts/delivery-session.py, scripts/check-delivery-cleanup.py
  blocker: none
  notes:

T-11 | CodeGraph builds beside open sessions | atomic-tests: not-started | atomic-execution: not-started | atomic-validation: not-started
  last_action: created by decomposition
  target_files: scripts/codegraph_cache.py, scripts/codegraph-navigation.py, scripts/check-codegraph-cache.py
  blocker: none
  notes:

T-12 | Deployment gate | atomic-tests: not-started | atomic-execution: not-started | atomic-validation: not-started
  last_action: created by decomposition
  target_files: scripts/delivery-session.py, scripts/sync.sh, scripts/deploy-skills.py, scripts/check-delivery-deployment.py, scripts/check-deploy-skills.py
  blocker: none
  notes: from review: exclusive_gate does not retry, so a lock listing can briefly refuse deployment

T-13 | Workflows, rules and documentation | atomic-tests: not-started | atomic-execution: not-started | atomic-validation: not-started
  last_action: created by decomposition
  target_files: workflows/deliver-spec.md, workflows/spec-run.md, workflows/spec-draft.md, workflows/bugfix.md, workflows/discovery-finalize.md, workflows/execution-finalize.md, workflows/validation-finalize.md, workflows/finalization.md, rules/contract-phase-control.md, rules/contract-delivery.md, rules/contract-delivery-recovery.md, docs/USAGE.md, .ai/context/runbook.md, .ai/specs/027-parallel-execution-program.md, scripts/check-delivery-workflows.py, scripts/validate-contracts.sh
  blocker: none
  notes: from review: scripts/README.md still describes one common-directory lease

## Model Selection
selection-anthropic: {"decisions":{"T-01":{"confidence":"preliminary","description_sha256":"372d5c44c346d7b92a2e493dd3ff7aea3cfda52f3d0dcf4709d89885797fb339","effort":null,"evidence":["current Claude Code session","Agent tool without a model argument inherits the session model; used in this session for the review agent"],"kind":"session-default","model":null,"observation_date":"2026-12-25","observed_default":{"id":"claude-opus-5-6","provider":"anthropic"},"provider":"anthropic","reasons":["No verified candidate with current support and requested effort","claude-sonnet-5-5: current-support-unknown-or-unavailable, effort-unsupported-or-unknown, hard-quality-proof-required","claude-sonnet-5-5: current-support-unknown-or-unavailable, effort-unsupported-or-unknown, hard-quality-proof-required","Observed permitted session route"],"route_observation":"Agent tool without a model argument inherits the session model; used in this session for the review agent","row_sha256":"cb97b26416b3f863e379b66c5fce25d0ed3ebab24fef39a8b62e94f4b4d5c924","status":"selected","unknowns":["verified-effort-support-unconfirmed","claude-sonnet-5-5: catalog-unlisted","claude-sonnet-5-5: harness-unavailable","claude-sonnet-5-5: quality-unknown","claude-sonnet-5-5: traits-unknown","claude-sonnet-5-5: current-support-unknown-or-unavailable","claude-sonnet-5-5: effort-unsupported-or-unknown","claude-sonnet-5-5: catalog-unlisted","claude-sonnet-5-5: harness-unavailable","claude-sonnet-5-5: quality-unknown","claude-sonnet-5-5: traits-unknown","claude-sonnet-5-5: current-support-unknown-or-unavailable","claude-sonnet-5-5: effort-unsupported-or-unknown","inherited-effort","quality-unknown"]},"T-02":{"confidence":"preliminary","description_sha256":"2dd976410b421b7498488d817835ae7ea49c09d7eb4633f922610d548aa14ab2","effort":null,"evidence":["current Claude Code session","Agent tool without a model argument inherits the session model; used in this session for the review agent"],"kind":"session-default","model":null,"observation_date":"2026-12-25","observed_default":{"id":"claude-opus-5-6","provider":"anthropic"},"provider":"anthropic","reasons":["No verified candidate with current support and requested effort","claude-sonnet-5-5: current-support-unknown-or-unavailable, effort-unsupported-or-unknown, hard-quality-proof-required","claude-sonnet-5-5: current-support-unknown-or-unavailable, effort-unsupported-or-unknown, hard-quality-proof-required","Observed permitted session route"],"route_observation":"Agent tool without a model argument inherits the session model; used in this session for the review agent","row_sha256":"2262579cf7a04e5a3e93668b44324d9806dc3651a8088cc920befe00b2a0d921","status":"selected","unknowns":["verified-effort-support-unconfirmed","claude-sonnet-5-5: catalog-unlisted","claude-sonnet-5-5: harness-unavailable","claude-sonnet-5-5: quality-unknown","claude-sonnet-5-5: traits-unknown","claude-sonnet-5-5: current-support-unknown-or-unavailable","claude-sonnet-5-5: effort-unsupported-or-unknown","claude-sonnet-5-5: catalog-unlisted","claude-sonnet-5-5: harness-unavailable","claude-sonnet-5-5: quality-unknown","claude-sonnet-5-5: traits-unknown","claude-sonnet-5-5: current-support-unknown-or-unavailable","claude-sonnet-5-5: effort-unsupported-or-unknown","inherited-effort","quality-unknown"]},"T-03":{"confidence":"preliminary","description_sha256":"9a43182c99544a43034eedb31f4146be6c92224151a42171d22c3d21740386cf","effort":null,"evidence":["current Claude Code session","Agent tool without a model argument inherits the session model; used in this session for the review agent"],"kind":"session-default","model":null,"observation_date":"2026-12-25","observed_default":{"id":"claude-opus-5-6","provider":"anthropic"},"provider":"anthropic","reasons":["No verified candidate with current support and requested effort","claude-sonnet-5-5: current-support-unknown-or-unavailable, effort-unsupported-or-unknown","claude-sonnet-5-5: current-support-unknown-or-unavailable, effort-unsupported-or-unknown","Observed permitted session route"],"route_observation":"Agent tool without a model argument inherits the session model; used in this session for the review agent","row_sha256":"842115a41801df646c1997a9ede7dcc71201e454572c93108e906adadfed69e8","status":"selected","unknowns":["verified-effort-support-unconfirmed","claude-sonnet-5-5: catalog-unlisted","claude-sonnet-5-5: harness-unavailable","claude-sonnet-5-5: quality-unknown","claude-sonnet-5-5: traits-unknown","claude-sonnet-5-5: current-support-unknown-or-unavailable","claude-sonnet-5-5: effort-unsupported-or-unknown","claude-sonnet-5-5: catalog-unlisted","claude-sonnet-5-5: harness-unavailable","claude-sonnet-5-5: quality-unknown","claude-sonnet-5-5: traits-unknown","claude-sonnet-5-5: current-support-unknown-or-unavailable","claude-sonnet-5-5: effort-unsupported-or-unknown","inherited-effort","quality-unknown"]},"T-04":{"confidence":"preliminary","description_sha256":"835ea27b6e36aa10a527ca354067b31a573b7aab500a040113e68568b8c19324","effort":null,"evidence":["current Claude Code session","Agent tool without a model argument inherits the session model; used in this session for the review agent"],"kind":"session-default","model":null,"observation_date":"2026-12-25","observed_default":{"id":"claude-opus-5-6","provider":"anthropic"},"provider":"anthropic","reasons":["No verified candidate with current support and requested effort","claude-sonnet-5-5: current-support-unknown-or-unavailable, effort-unsupported-or-unknown","claude-sonnet-5-5: current-support-unknown-or-unavailable, effort-unsupported-or-unknown","Observed permitted session route"],"route_observation":"Agent tool without a model argument inherits the session model; used in this session for the review agent","row_sha256":"cac64eeab0e62617348874c06416841693979eeecac6035551156a63e35ece76","status":"selected","unknowns":["verified-effort-support-unconfirmed","claude-sonnet-5-5: catalog-unlisted","claude-sonnet-5-5: harness-unavailable","claude-sonnet-5-5: quality-unknown","claude-sonnet-5-5: traits-unknown","claude-sonnet-5-5: current-support-unknown-or-unavailable","claude-sonnet-5-5: effort-unsupported-or-unknown","claude-sonnet-5-5: catalog-unlisted","claude-sonnet-5-5: harness-unavailable","claude-sonnet-5-5: quality-unknown","claude-sonnet-5-5: traits-unknown","claude-sonnet-5-5: current-support-unknown-or-unavailable","claude-sonnet-5-5: effort-unsupported-or-unknown","inherited-effort","quality-unknown"]},"T-05":{"confidence":"preliminary","description_sha256":"a5a163f394efbea5e4a0d1898a493734a24660a08db7c83521f8b2c42e56b357","effort":null,"evidence":["current Claude Code session","Agent tool without a model argument inherits the session model; used in this session for the review agent"],"kind":"session-default","model":null,"observation_date":"2026-12-25","observed_default":{"id":"claude-opus-5-6","provider":"anthropic"},"provider":"anthropic","reasons":["No verified candidate with current support and requested effort","claude-sonnet-5-5: current-support-unknown-or-unavailable, effort-unsupported-or-unknown, hard-quality-proof-required","claude-sonnet-5-5: current-support-unknown-or-unavailable, effort-unsupported-or-unknown, hard-quality-proof-required","Observed permitted session route"],"route_observation":"Agent tool without a model argument inherits the session model; used in this session for the review agent","row_sha256":"0ceb746f6fae9323ee518a0e46a560b4bf01b0005cf16da1b52a7a3804061028","status":"selected","unknowns":["verified-effort-support-unconfirmed","claude-sonnet-5-5: catalog-unlisted","claude-sonnet-5-5: harness-unavailable","claude-sonnet-5-5: quality-unknown","claude-sonnet-5-5: traits-unknown","claude-sonnet-5-5: current-support-unknown-or-unavailable","claude-sonnet-5-5: effort-unsupported-or-unknown","claude-sonnet-5-5: catalog-unlisted","claude-sonnet-5-5: harness-unavailable","claude-sonnet-5-5: quality-unknown","claude-sonnet-5-5: traits-unknown","claude-sonnet-5-5: current-support-unknown-or-unavailable","claude-sonnet-5-5: effort-unsupported-or-unknown","inherited-effort","quality-unknown"]},"T-06":{"confidence":"preliminary","description_sha256":"268ad26b86b3867cf519d042722d66a5e63cb448cdaf81c14be5d1f73e2bf874","effort":null,"evidence":["current Claude Code session","Agent tool without a model argument inherits the session model; used in this session for the review agent"],"kind":"session-default","model":null,"observation_date":"2026-12-25","observed_default":{"id":"claude-opus-5-6","provider":"anthropic"},"provider":"anthropic","reasons":["No verified candidate with current support and requested effort","claude-sonnet-5-5: current-support-unknown-or-unavailable, effort-unsupported-or-unknown","claude-sonnet-5-5: current-support-unknown-or-unavailable, effort-unsupported-or-unknown","Observed permitted session route"],"route_observation":"Agent tool without a model argument inherits the session model; used in this session for the review agent","row_sha256":"c3472f40c1300c62a3aa350b5d9b438e5bf348f996385220a750467998c3302c","status":"selected","unknowns":["verified-effort-support-unconfirmed","claude-sonnet-5-5: catalog-unlisted","claude-sonnet-5-5: harness-unavailable","claude-sonnet-5-5: quality-unknown","claude-sonnet-5-5: traits-unknown","claude-sonnet-5-5: current-support-unknown-or-unavailable","claude-sonnet-5-5: effort-unsupported-or-unknown","claude-sonnet-5-5: catalog-unlisted","claude-sonnet-5-5: harness-unavailable","claude-sonnet-5-5: quality-unknown","claude-sonnet-5-5: traits-unknown","claude-sonnet-5-5: current-support-unknown-or-unavailable","claude-sonnet-5-5: effort-unsupported-or-unknown","inherited-effort","quality-unknown"]},"T-07":{"confidence":"preliminary","description_sha256":"b7299bbd2ae6806bd41ed29ca4e7d4374f9a854bd1e97f392640527c69544085","effort":null,"evidence":["current Claude Code session","Agent tool without a model argument inherits the session model; used in this session for the review agent"],"kind":"session-default","model":null,"observation_date":"2026-12-25","observed_default":{"id":"claude-opus-5-6","provider":"anthropic"},"provider":"anthropic","reasons":["No verified candidate with current support and requested effort","claude-sonnet-5-5: current-support-unknown-or-unavailable, effort-unsupported-or-unknown, hard-quality-proof-required","claude-sonnet-5-5: current-support-unknown-or-unavailable, effort-unsupported-or-unknown, hard-quality-proof-required","Observed permitted session route"],"route_observation":"Agent tool without a model argument inherits the session model; used in this session for the review agent","row_sha256":"7b1af7d495e8987a702664d6adf53553477a06bcd3db6185a76537ed51f0fc5b","status":"selected","unknowns":["verified-effort-support-unconfirmed","claude-sonnet-5-5: catalog-unlisted","claude-sonnet-5-5: harness-unavailable","claude-sonnet-5-5: quality-unknown","claude-sonnet-5-5: traits-unknown","claude-sonnet-5-5: current-support-unknown-or-unavailable","claude-sonnet-5-5: effort-unsupported-or-unknown","claude-sonnet-5-5: catalog-unlisted","claude-sonnet-5-5: harness-unavailable","claude-sonnet-5-5: quality-unknown","claude-sonnet-5-5: traits-unknown","claude-sonnet-5-5: current-support-unknown-or-unavailable","claude-sonnet-5-5: effort-unsupported-or-unknown","inherited-effort","quality-unknown"]},"T-08":{"confidence":"preliminary","description_sha256":"aef77b104a6deca1af10007e24fb07c00d246a1ecfdf1af6979675bd02091d20","effort":null,"evidence":["current Claude Code session","Agent tool without a model argument inherits the session model; used in this session for the review agent"],"kind":"session-default","model":null,"observation_date":"2026-12-25","observed_default":{"id":"claude-opus-5-6","provider":"anthropic"},"provider":"anthropic","reasons":["No verified candidate with current support and requested effort","claude-sonnet-5-5: current-support-unknown-or-unavailable, effort-unsupported-or-unknown, hard-quality-proof-required","claude-sonnet-5-5: current-support-unknown-or-unavailable, effort-unsupported-or-unknown, hard-quality-proof-required","Observed permitted session route"],"route_observation":"Agent tool without a model argument inherits the session model; used in this session for the review agent","row_sha256":"2eab8473d9cc474e9b8c284baa2040ab05576a1e87c91ff91778f59002d829ae","status":"selected","unknowns":["verified-effort-support-unconfirmed","claude-sonnet-5-5: catalog-unlisted","claude-sonnet-5-5: harness-unavailable","claude-sonnet-5-5: quality-unknown","claude-sonnet-5-5: traits-unknown","claude-sonnet-5-5: current-support-unknown-or-unavailable","claude-sonnet-5-5: effort-unsupported-or-unknown","claude-sonnet-5-5: catalog-unlisted","claude-sonnet-5-5: harness-unavailable","claude-sonnet-5-5: quality-unknown","claude-sonnet-5-5: traits-unknown","claude-sonnet-5-5: current-support-unknown-or-unavailable","claude-sonnet-5-5: effort-unsupported-or-unknown","inherited-effort","quality-unknown"]},"T-09":{"confidence":"preliminary","description_sha256":"06a8f7cf9d436a6fd00b1fe07da3fff56442a9279c6aca42dbf4427d0448c473","effort":null,"evidence":["current Claude Code session","Agent tool without a model argument inherits the session model; used in this session for the review agent"],"kind":"session-default","model":null,"observation_date":"2026-12-25","observed_default":{"id":"claude-opus-5-6","provider":"anthropic"},"provider":"anthropic","reasons":["No verified candidate with current support and requested effort","claude-sonnet-5-5: current-support-unknown-or-unavailable, effort-unsupported-or-unknown, hard-quality-proof-required","claude-sonnet-5-5: current-support-unknown-or-unavailable, effort-unsupported-or-unknown, hard-quality-proof-required","Observed permitted session route"],"route_observation":"Agent tool without a model argument inherits the session model; used in this session for the review agent","row_sha256":"246e0d880024c7c078863af541c9b9d7d6984895a6d69871c02acce610c90088","status":"selected","unknowns":["verified-effort-support-unconfirmed","claude-sonnet-5-5: catalog-unlisted","claude-sonnet-5-5: harness-unavailable","claude-sonnet-5-5: quality-unknown","claude-sonnet-5-5: traits-unknown","claude-sonnet-5-5: current-support-unknown-or-unavailable","claude-sonnet-5-5: effort-unsupported-or-unknown","claude-sonnet-5-5: catalog-unlisted","claude-sonnet-5-5: harness-unavailable","claude-sonnet-5-5: quality-unknown","claude-sonnet-5-5: traits-unknown","claude-sonnet-5-5: current-support-unknown-or-unavailable","claude-sonnet-5-5: effort-unsupported-or-unknown","inherited-effort","quality-unknown"]},"T-10":{"confidence":"preliminary","description_sha256":"b40cb5ac4fc75ca106d84a9b01a0acd5b178ebf55c99a5544965ffcdc0b1a40a","effort":null,"evidence":["current Claude Code session","Agent tool without a model argument inherits the session model; used in this session for the review agent"],"kind":"session-default","model":null,"observation_date":"2026-12-25","observed_default":{"id":"claude-opus-5-6","provider":"anthropic"},"provider":"anthropic","reasons":["No verified candidate with current support and requested effort","claude-sonnet-5-5: current-support-unknown-or-unavailable, effort-unsupported-or-unknown, hard-quality-proof-required","claude-sonnet-5-5: current-support-unknown-or-unavailable, effort-unsupported-or-unknown, hard-quality-proof-required","Observed permitted session route"],"route_observation":"Agent tool without a model argument inherits the session model; used in this session for the review agent","row_sha256":"d5190d4f76c5cf69655761ef8a7426a296ec46c9afd690695bffa904822aee98","status":"selected","unknowns":["verified-effort-support-unconfirmed","claude-sonnet-5-5: catalog-unlisted","claude-sonnet-5-5: harness-unavailable","claude-sonnet-5-5: quality-unknown","claude-sonnet-5-5: traits-unknown","claude-sonnet-5-5: current-support-unknown-or-unavailable","claude-sonnet-5-5: effort-unsupported-or-unknown","claude-sonnet-5-5: catalog-unlisted","claude-sonnet-5-5: harness-unavailable","claude-sonnet-5-5: quality-unknown","claude-sonnet-5-5: traits-unknown","claude-sonnet-5-5: current-support-unknown-or-unavailable","claude-sonnet-5-5: effort-unsupported-or-unknown","inherited-effort","quality-unknown"]},"T-11":{"confidence":"preliminary","description_sha256":"5390f7f1b1855fd9d7a59929eafbc796a23e7c445ac57ef618ce0659f9d230e7","effort":null,"evidence":["current Claude Code session","Agent tool without a model argument inherits the session model; used in this session for the review agent"],"kind":"session-default","model":null,"observation_date":"2026-12-25","observed_default":{"id":"claude-opus-5-6","provider":"anthropic"},"provider":"anthropic","reasons":["No verified candidate with current support and requested effort","claude-sonnet-5-5: current-support-unknown-or-unavailable, effort-unsupported-or-unknown","claude-sonnet-5-5: current-support-unknown-or-unavailable, effort-unsupported-or-unknown","Observed permitted session route"],"route_observation":"Agent tool without a model argument inherits the session model; used in this session for the review agent","row_sha256":"da2503ed8acd81ce6660a8fd07b87449a9409e9a1f549bb91dcdd94c2a74deff","status":"selected","unknowns":["verified-effort-support-unconfirmed","claude-sonnet-5-5: catalog-unlisted","claude-sonnet-5-5: harness-unavailable","claude-sonnet-5-5: quality-unknown","claude-sonnet-5-5: traits-unknown","claude-sonnet-5-5: current-support-unknown-or-unavailable","claude-sonnet-5-5: effort-unsupported-or-unknown","claude-sonnet-5-5: catalog-unlisted","claude-sonnet-5-5: harness-unavailable","claude-sonnet-5-5: quality-unknown","claude-sonnet-5-5: traits-unknown","claude-sonnet-5-5: current-support-unknown-or-unavailable","claude-sonnet-5-5: effort-unsupported-or-unknown","inherited-effort","quality-unknown"]},"T-12":{"confidence":"preliminary","description_sha256":"bb4557ff63620dfd597b6f801ca7f890e0a3a4b9ca86e1bc462408fe328b9721","effort":null,"evidence":["current Claude Code session","Agent tool without a model argument inherits the session model; used in this session for the review agent"],"kind":"session-default","model":null,"observation_date":"2026-12-25","observed_default":{"id":"claude-opus-5-6","provider":"anthropic"},"provider":"anthropic","reasons":["No verified candidate with current support and requested effort","claude-sonnet-5-5: current-support-unknown-or-unavailable, effort-unsupported-or-unknown, hard-quality-proof-required","claude-sonnet-5-5: current-support-unknown-or-unavailable, effort-unsupported-or-unknown, hard-quality-proof-required","Observed permitted session route"],"route_observation":"Agent tool without a model argument inherits the session model; used in this session for the review agent","row_sha256":"14f27604a090366e270b24f9725a9b12a6e14267592f6517306ac815e40ee807","status":"selected","unknowns":["verified-effort-support-unconfirmed","claude-sonnet-5-5: catalog-unlisted","claude-sonnet-5-5: harness-unavailable","claude-sonnet-5-5: quality-unknown","claude-sonnet-5-5: traits-unknown","claude-sonnet-5-5: current-support-unknown-or-unavailable","claude-sonnet-5-5: effort-unsupported-or-unknown","claude-sonnet-5-5: catalog-unlisted","claude-sonnet-5-5: harness-unavailable","claude-sonnet-5-5: quality-unknown","claude-sonnet-5-5: traits-unknown","claude-sonnet-5-5: current-support-unknown-or-unavailable","claude-sonnet-5-5: effort-unsupported-or-unknown","inherited-effort","quality-unknown"]},"T-13":{"confidence":"preliminary","description_sha256":"4802dce3df36021651598d8fefb189922c811606c2b528d8503d4cf6549764fe","effort":null,"evidence":["current Claude Code session","Agent tool without a model argument inherits the session model; used in this session for the review agent"],"kind":"session-default","model":null,"observation_date":"2026-12-25","observed_default":{"id":"claude-opus-5-6","provider":"anthropic"},"provider":"anthropic","reasons":["No verified candidate with current support and requested effort","claude-sonnet-5-5: current-support-unknown-or-unavailable, effort-unsupported-or-unknown","claude-sonnet-5-5: current-support-unknown-or-unavailable, effort-unsupported-or-unknown","Observed permitted session route"],"route_observation":"Agent tool without a model argument inherits the session model; used in this session for the review agent","row_sha256":"1be524e83e2f540b50e70e268b1f49ee9f0eb38ecced62b95d749ef1688b16b3","status":"selected","unknowns":["verified-effort-support-unconfirmed","claude-sonnet-5-5: catalog-unlisted","claude-sonnet-5-5: harness-unavailable","claude-sonnet-5-5: quality-unknown","claude-sonnet-5-5: traits-unknown","claude-sonnet-5-5: current-support-unknown-or-unavailable","claude-sonnet-5-5: effort-unsupported-or-unknown","claude-sonnet-5-5: catalog-unlisted","claude-sonnet-5-5: harness-unavailable","claude-sonnet-5-5: quality-unknown","claude-sonnet-5-5: traits-unknown","claude-sonnet-5-5: current-support-unknown-or-unavailable","claude-sonnet-5-5: effort-unsupported-or-unknown","inherited-effort","quality-unknown"]}},"provider":"anthropic","selection":"complete"}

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
