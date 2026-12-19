spec_path: .ai/specs/completed/040-delivery-recovery-and-abandonment.md
contract_version: 0.9.0
flow: full

## Phases
- discovery: complete
- execution: complete
- validation: complete

- finalization: complete
## Task Analysis

→ archived to state-archive.md

### Assumptions
- Command syntax and receipt encoding → chosen during design, existing entry points stay compatible (source: spec A-02 and Contracts & Interfaces).
- Owner authorization for a different record → the delivery session accepts it only as a live-owner evidence object bound to the record digest and an exact action; stored journals and receipts are never authority (source: spec Contracts & Interfaces, rules/contract-delivery.md invocation rule).
- Abandonment confirmation bound to record digest plus reason, supplied by the live owner through the controller, replay after durability returns the existing disposition without a write (source: spec REQ-07, AC-07).
- Tests extend the six existing registered delivery check scripts; no new registered unit (source: scripts/check-run-tests.py unit inventory, ADR-0040 frozen inventory).
- Execution is on macOS: full validator is slow and `scripts/run-tests.sh` is Linux-only; leaf acceptance uses targeted check scripts and `bash scripts/validate-task.sh` (source: memory macos-validator-workaround, ADR-0043).
- The prior blocked record for spec 032 has no intent or pending effect and needs no recovery for this run; it is reported by preflight discovery only (source: observed record `.git/orchestrail-delivery`).
- flow: full — gate: 1fail 2fail 3fail 4pass (more than 3 files; new invariant that an abandoned record is terminal and never complete; changes delivery authority and persisted record format; additive schema with atomic restartable migration). Fresh verified delivery child: full flow with the explicit route reason above (source: contract-delivery Child handoffs).

## Open Questions (batch)
None.

## Decomposition
- decomposition: complete
- subtasks: T-01, T-02, T-03, T-04, T-05, T-06, T-07, T-08

## Model Selection
- selection: complete
- provider: anthropic
- catalog: unavailable (~/.config/orchestrail/model-catalog.md missing); refreshed: none
- support evidence: not observed; the worker tool exposes no exact model identifiers, so availability, context and tools are unknown (2026-12-18)
- confidence: preliminary — configured fallback from ~/.config/orchestrail/model-fallback.json (anthropic claude-sonnet-5-5, profile by quality floor); unknowns: catalog-unlisted, harness-unavailable, quality-unknown, traits-unknown, reasoning-effort-support-unverified, cost-quality-optimality-unverified
- actual execution identity: unknown until separately observed
- T-01: floor 3; recommendation claude-sonnet-5-5; confidence preliminary; reasoning medium (heuristic, support unverified); description sha256:013b794ee91c6b73eee69f65ece23689fb969f264a02a39957ef6b0ea0548bcf; plan-row sha256:eee691c37ea56c505f5c5b1664f64953d674d33465d4ebc88cb2c8cdbbe5e3a8
- T-02: floor 3; recommendation claude-sonnet-5-5; confidence preliminary; reasoning medium (heuristic, support unverified); description sha256:b85db5258c6bbea2ce0f1a25cf68bebdff151bbbf4768a6f4e60807cf733e92c; plan-row sha256:2580d6810b08625e4fa6fd24655c2ca7c8b882a4a38c3b60c018ee52ea935c30
- T-03: floor 4; recommendation claude-sonnet-5-5; confidence preliminary; reasoning high (heuristic, support unverified); description sha256:070f2a39f2aca747791ad1f609e4618d60a5dbdaba523ee751b40edb03263c71; plan-row sha256:a2da13966fa2cd698cdd808dca5e842380df674b0b9dd7b45873ad59b547708c
- T-04: floor 4; recommendation claude-sonnet-5-5; confidence preliminary; reasoning high (heuristic, support unverified); description sha256:a9677ea99808a0100a8672b816b82f8735137a95f3a826640c4183fb9546d8c1; plan-row sha256:d8c85f8a93f2a57c858ef2cfbe556dca411d5e5451607918afd3f703fb6fe441
- T-05: floor 3; recommendation claude-sonnet-5-5; confidence preliminary; reasoning medium (heuristic, support unverified); description sha256:7225b92d9aa0a7dc853e283bef0de52cd3a5e85bcf98d759c673077e062f15d6; plan-row sha256:e01b29081f9253ad7e25c667319e99e190778f7dfc5d531980dd5e405464b41d
- T-06: floor 2; recommendation claude-sonnet-5-5; confidence preliminary; reasoning low (heuristic, support unverified); description sha256:a4eeb3c164f6e14bd4cb4cc0df3c0758f76e183a70fc3a2a8233d294cf70b79f; plan-row sha256:e38c8f76ddf0102d260a93d85612632e5e6178a63c040fee2b13bd1d37accb51
- T-07: floor 3; recommendation claude-sonnet-5-5; confidence preliminary; reasoning medium (heuristic, support unverified); description sha256:aea54f84e978684b911ac2d193013be60ac7d6aece69fc837439a65384e1d844; plan-row sha256:b55b5f0d79f06d83f30317a1a4e80631e842a34816e1a5021f10ac30945c78ee

## Subtask Progress

T-01 | Discover unresolved deliveries | atomic-tests: green | atomic-execution: complete | atomic-validation: complete
  last_action: pav-close done — DoD met 4/4 AC; 34/34 state checks and git, handoffs, host, workflows checks pass; closure check has macOS temp-directory cleanup errors in untouched code; snapshot helper amendment judged non-weakening
  branch: feat/discover-unresolved-deliveries
  base_branch: main
  base_commit: c74bf5d1129c4f41e2085d50d0c6bf87f078058a
  commits: a577d0d02825a5aafd35ba117a300adb8740c40c, 41acd34e0952789bf5b6c13ac2812ea5d36e9410, 6ca8ab6536678ad616e60d4210e7a80e5264d5d9, bbe5f078872cc4234fd07a5533ff10614a49c82e
  pr: https://github.com/AlekseiChirkov/orchestrail/pull/386
  target_files: scripts/delivery_state.py, scripts/delivery-session.py, scripts/check-delivery-state.py
  blocker: none
  notes: tdd: unit+integration — 19 tests (class UnresolvedDeliveryDiscoveryTests), AC coverage 4/4
         tdd: red digest — AC-1 → test_legacy_intent_record_is_reported_with_identity_target_stage_and_intent, test_legacy_pending_effects_only_record_is_reported_with_effect_keys, test_report_carries_no_unrelated_intent_fields, test_lease_exclusion_errors_keep_their_prefix_and_name_the_first_blocker, test_standalone_writer_refusal_names_the_blocker, test_bound_session_returns_an_empty_listing_and_a_blocked_start_names_the_blocker; AC-2 → test_every_blocker_is_reported_in_a_stable_order; AC-3 → test_malformed_record_refuses_naming_the_file_without_writing, test_identity_that_differs_from_the_record_key_refuses_naming_the_file, test_each_unsafe_record_file_kind_is_refused, test_unreadable_record_refuses_naming_the_file, test_inspect_session_reports_a_malformed_record_as_a_refusal; AC-4 → test_absent_or_clean_directory_lists_nothing_and_writes_nothing, test_inspect_session_lists_blockers_before_binding_without_a_write, test_inspect_session_works_while_another_writer_holds_the_lease_and_is_read_only; edge → test_record_for_another_checkout_root_is_still_a_blocker
         tdd: red output — python3 -B scripts/check-delivery-state.py: Ran 34, 19 new fail (15 errors ImportError unresolved_deliveries missing, 4 failures: --inspect unknown, error text lacks blocker identity, blockers action unrecognized); 16 pre-existing pass
         design: listing function unresolved_deliveries(common_dir) -> list of {identity, stage, intent (summary dict, no unrelated fields), pending_provider_effects (sorted key list), digest (sha256 of record bytes), record (file name)}; pre-bind session mode --root R --inspect (no lease, answers blockers only); bound dispatch also answers blockers
         tdd: test amended — UnresolvedDeliveryDiscoveryTests.snapshot helper — it counted the lease lock file that the existing writer lease always creates, so write-free assertions failed on a non-record file; the helper now ignores the lock file
         tdd: green output — python3 -B scripts/check-delivery-state.py: Ran 34, OK; git/handoffs/host/workflows checks OK; closure check has macOS temp-directory cleanup errors identical on the unmodified code
         verification: review T-01 check none — unavailable
         proposals (optional): first_blocker re-reads all records on the error path; inspect() duplicates the request loop; add an explicit no-lock-created assertion for the listing

T-02 | Abandonment disposition | atomic-tests: green | atomic-execution: complete | atomic-validation: complete
  last_action: pav-close done — DoD met 5/5 AC; 47/47 state checks pass; frozen-test amendment judged non-weakening
  branch: feat/record-delivery-abandonment
  base_branch: feat/discover-unresolved-deliveries
  base_commit: bbe5f078872cc4234fd07a5533ff10614a49c82e
  commits: 11cd156b1f1cf7fd29cebb096bdd05598e0fe306, 0bf8d163e85e5758e0d757e4c2332cee7ee89208, 84768239b367bad118a9313234ea490fe1d44064
  pr: https://github.com/AlekseiChirkov/orchestrail/pull/387
  target_files: scripts/delivery_state.py, scripts/check-delivery-state.py
  blocker: none
  notes: tdd: unit+integration — 13 tests, AC coverage 5/5
         tdd: red digest — AC-1 → test_confirmed_abandonment_persists_an_auditable_disposition_and_never_completes, test_unusable_reason_or_confirmation_changes_nothing, test_record_digest_covers_the_canonical_bytes_without_the_disposition; AC-2 → test_non_provider_evidence_gaps_and_references_are_recorded, test_malformed_evidence_changes_nothing; AC-3 → test_pending_provider_effects_refuse_abandonment; AC-4 → test_replay_after_durability_returns_the_same_disposition_without_a_write, test_crash_before_the_replace_leaves_the_record_and_requires_a_fresh_confirmation; AC-5 → test_an_abandoned_record_is_never_resumed_reused_or_overwritten, test_a_later_run_needs_a_distinct_run_identity, test_abandoned_records_no_longer_exclude_other_deliveries; edge → test_only_an_active_lease_can_abandon_and_a_concurrent_holder_is_refused, test_legacy_records_stay_readable_and_a_tampered_disposition_is_rejected
         tdd: red output — python3 -B scripts/check-delivery-state.py: Ran 47, 13 new tests fail (AttributeError Lease.abandon missing; ImportError record_digest missing); 34 pre-existing pass
         tdd: test amended — AbandonmentDispositionTests.test_replay_after_durability_returns_the_same_disposition_without_a_write — the two Lease constructions now pass allow_abandoned=True; the original entered the lease on an abandoned record with default arguments, which contradicted the never-reused test that requires that same entry to be refused; assertions unchanged
         tdd: green output — python3 -B scripts/check-delivery-state.py: Ran 47, OK; git/handoffs/host/workflows checks OK; closure check has 4 macOS temp-directory cleanup errors (Directory not empty), pre-existing; validate-task.sh: 19 passed, 0 failed
         architecture: no architecture.md change applied; proposed as delta
         verification: review T-02 check none — unavailable
         proposals (do later): leaf 5 must pass allow_abandoned=True on replay and return the stored disposition WITHOUT requiring a new confirmation (spec REQ-10/AC-07; current helper needs the identical confirmation again); optional: reason/evidence strings stored verbatim, redact credential patterns at the transport layer

T-03 | Recovery lease and effect reconciliation | atomic-tests: green | atomic-execution: complete | atomic-validation: complete
  last_action: pav-close done — DoD met 3/3 AC; state 57 and handoffs 24 checks pass apart from the intermittent macOS temp-directory teardown flake; the single frozen-test amendment (sorted listing) judged a genuine test bug; recovery reuses the writer lock and calls no provider
  branch: feat/reconcile-delivery-recovery
  base_branch: feat/record-delivery-abandonment
  base_commit: 84768239b367bad118a9313234ea490fe1d44064
  commits: 7f6c64def858ec5e5f3f3ce8c724c27324840617, 0b67d648ca0d8e13c39cc86fa5f9d37c00528d79, e1e8689595e9a13970631e953b25c9e121a5fd28
  pr: https://github.com/AlekseiChirkov/orchestrail/pull/388
  target_files: scripts/delivery_state.py, scripts/delivery_controller.py, scripts/check-delivery-state.py, scripts/check-delivery-handoffs.py
  blocker: none
  notes: tdd: unit+integration — 21 tests (13 state sub-cases/tests in RecoveryLeaseTests, 8 in HandoffTests), AC coverage 3/3
         tdd: red digest — AC-1 → test_recovery_without_authoritative_evidence_stays_blocked_and_names_what_is_missing, test_an_outstanding_intent_without_a_provider_effect_is_reported_not_guessed, test_an_explicit_refusal_without_effect_is_confirmed_once_and_persists_its_deadline, test_recovery_does_not_poll_before_a_scheduled_window, test_retry_deadlines_and_pending_effects_survive_a_restart; AC-2 → test_a_resolved_effect_is_recorded_once_and_a_replay_records_nothing, test_a_resolved_retarget_replays_without_a_second_write, test_a_second_holder_is_refused_by_the_lock_and_nothing_is_written, test_an_unknown_malformed_or_ambiguous_record_is_refused_without_a_write, test_a_different_repository_origin_or_base_is_refused_without_a_write, test_an_abandoned_record_cannot_be_recovered, test_ambiguous_or_malformed_pending_effects_are_refused_without_a_write, test_an_interrupted_write_keeps_the_record_and_a_replay_succeeds_once, test_the_recovery_lease_reads_the_record_and_never_creates_one, test_recovering_one_record_is_not_blocked_by_another_unresolved_record; AC-3 → test_recovery_binds_the_exact_persisted_identity_and_keeps_the_request_separate, test_recovery_keeps_the_original_identity_and_the_requested_target_separate, test_recovery_does_not_need_the_spec_file_or_a_clean_checkout
         tdd: red output — check-delivery-state.py Ran 57, 13 errors (ImportError recover/RecoveryLease); check-delivery-handoffs.py Ran 24, 8 errors (ImportError RecoveryLease)
         tdd: test amended — RecoveryLeaseTests.test_an_interrupted_write_keeps_the_record_and_a_replay_succeeds_once — the directory listing was compared to an unsorted list while the actual listing is sorted, so a hash-led file name sorts before "lock"; the expected list is now sorted, assertion intent unchanged
         tdd: green output — check-delivery-state.py Ran 57 OK; check-delivery-handoffs.py Ran 24 OK; git, host, workflows OK; closure check has pre-existing macOS temp-directory cleanup errors; validate-task.sh 0 failed
         architecture: no architecture.md change applied; proposed as delta (new recovery interface)
         design: recover(work, key, base, origin, repository_id, requested) is read-only; RecoveryLease never creates a record and is not blocked by other unresolved records; blocked reports keep unmet_evidence stable and put observation-specific text in reason
         verification: review T-03 check none — unavailable
         validation: check-delivery-state.py errors vary per run and are all OSError Directory not empty in temp-directory teardown (macOS host flake)

T-04 | Integrated change evidence | atomic-tests: green | atomic-execution: complete | atomic-validation: complete
  last_action: pav-close done — DoD met 4/4 AC; git 19, handoffs 33 checks pass; frozen-test amendment (rebase fixture) judged a genuine test bug; verify_integrated, verify_moved_path and reconcile_external_integration prove external integration read-only and fail closed
  branch: feat/prove-integrated-delivery-changes
  base_branch: feat/reconcile-delivery-recovery
  base_commit: e1e8689595e9a13970631e953b25c9e121a5fd28
  commits: 452edaa2a76819d0cb47b65eb503df31942b65ea, 261344621d69e518ad9c4dc960f09714d5827314, 6425a655d0dc9e7c7b72fdc9c8ee2185e2d4e7ed
  pr: https://github.com/AlekseiChirkov/orchestrail/pull/389
  target_files: scripts/delivery_controller.py, scripts/delivery_git.py, scripts/check-delivery-git.py, scripts/check-delivery-handoffs.py
  blocker: none
  notes: tdd: unit+integration — 26 tests (10 in check-delivery-git.py, 16 test cases in 9 tests in check-delivery-handoffs.py), AC coverage 4/4
         tdd: red digest — AC-1 → test_manual_integration_with_a_deleted_branch_resumes_finalization_and_closure, test_an_interrupted_merge_with_a_pending_provider_effect_is_resolved_by_the_manual_merge, test_archived_spec_is_bound_to_the_original_identity_and_resumes_finalization, test_a_content_preserving_move_to_the_completed_alias_is_proven_by_history, test_merge_squash_and_rebase_integrations_verify_even_after_the_target_advanced, test_the_second_pull_must_descend_from_the_accepted_first_integration, test_a_squash_integration_is_recognized_after_the_target_advanced, test_replaying_an_accepted_integration_writes_nothing; AC-2 → test_manual_integration_with_a_deleted_branch_resumes_finalization_and_closure, test_a_deleted_branch_and_pruned_head_still_verify_from_the_integrated_content, test_a_partially_integrated_stack_keeps_finalization_blocked_until_every_pull_is_proven; AC-3 → test_an_unreachable_or_unknown_merge_commit_is_not_integration, test_conflicting_or_incomplete_provider_evidence_is_refused, test_a_claimed_merge_without_the_recorded_content_is_refused, test_integrated_content_that_differs_from_the_recorded_changes_stays_blocked, test_a_move_without_history_proof_is_refused, test_an_edited_copied_or_widened_relocation_is_refused, test_a_move_without_receipt_or_history_proof_is_refused_and_nothing_is_written; AC-4 → test_unavailable_or_insufficient_provider_evidence_blocks_without_any_write, test_verification_writes_nothing_and_calls_no_provider
         tdd: red output — check-delivery-git.py Ran 19, 10 ImportError (verify_integrated, verify_moved_path missing); check-delivery-handoffs.py Ran 33, 16 AttributeError (reconcile_external_integration missing)
         tdd: green output — check-delivery-git.py Ran 19 OK; check-delivery-handoffs.py Ran 33 OK; state, host, workflows OK; closure and one state run show only macOS temp-directory teardown errors (Directory not empty), state rerun clean; validate-task.sh 19 passed, 0 failed
         design: delivery_state.py unchanged; blocked external reports append "authoritative integration evidence for pull request #N" to unmet_evidence only in the new method, recovery_report unchanged; accepted prefix of a stack is written in one atomic record write
         architecture: no architecture.md change applied; proposed as delta (new evidence verification interface)
         tdd: test amended — check-delivery-git.py IntegratedChangeTests.test_merge_squash_and_rebase_integrations_verify_even_after_the_target_advanced — the fixture cherry-picked onto the same parent and reproduced a byte-identical commit, so the test's own precondition assertNotEqual(rebased, first) failed deterministically; a preceding unrelated target commit makes the cherry-pick a real rebase, and every assertion is unchanged
         verification: review T-04 check none — unavailable
         validation: check-delivery-git.py test_verification_writes_nothing_and_calls_no_provider fails intermittently on this macOS host (a host commit hook writes refs/notes/ai during the ref snapshot); optional hardening: isolate hooks in the RepositoryCase fixture
         proposals (optional): reject merge_commit equal to the accepted tip for a later PR; replace the assert in verify_integrated with an explicit Blocked

T-05 | Recovery session and continuation | atomic-tests: green | atomic-execution: complete | atomic-validation: complete
  last_action: pav-close done — DoD met 4/4 AC; handoffs 52 tests (RecoverySessionTests 19/19) with only macOS teardown flakes; git, host, workflows, state OK; RED set intact, added observations test judged acceptable
  branch: feat/resume-delivery-after-recovery
  base_branch: feat/prove-integrated-delivery-changes
  base_commit: 6425a655d0dc9e7c7b72fdc9c8ee2185e2d4e7ed
  commits: 5af3b4f77b5032de625d2896fed03045be335518, 1f3b663d233de56b446178d46f574a4f2894fa23, 9570c86b0568c8add7eacd6fc174ef0df6e1388e
  pr: https://github.com/AlekseiChirkov/orchestrail/pull/390
  target_files: scripts/delivery-session.py, scripts/delivery_controller.py, scripts/delivery_state.py, scripts/check-delivery-handoffs.py
  blocker: none
  notes: tdd: integration — 18 tests (RecoverySessionTests in check-delivery-handoffs.py), AC coverage 4/4
         tdd: red digest — authorization → test_recovery_and_abandonment_need_live_authorization_naming_the_exact_record, test_a_stored_authorization_is_never_accepted, test_only_a_recovery_session_accepts_actions_on_a_prior_record; cancellation/empty reason/mismatch → test_abandonment_confirmation_is_bound_to_the_record_digest_and_reason, test_credentials_in_the_reason_or_evidence_are_refused_without_a_write; continuation → test_confirmed_abandonment_persists_never_completes_and_continues_the_requested_delivery, test_another_remaining_blocker_prevents_continuation, test_a_failed_original_preflight_prevents_continuation_until_it_passes, test_recovery_that_completes_repeats_the_original_preflight_and_continues, test_recovery_with_another_remaining_blocker_does_not_continue, test_recovery_that_completes_but_fails_the_original_preflight_does_not_continue; replay → test_replay_after_durable_abandonment_returns_the_disposition_without_confirmation_or_write, test_a_retry_before_durable_abandonment_needs_a_fresh_confirmation; edge → test_the_requested_spec_equal_to_the_abandoned_spec_needs_a_distinct_run, test_recheck_needs_no_authorization_and_writes_nothing, test_a_pending_provider_effect_blocks_abandonment_through_the_session, test_the_session_refuses_malformed_ambiguous_and_oversized_requests, test_a_missing_record_or_a_concurrent_holder_stops_the_session_before_any_action
         tdd: green output — check-delivery-handoffs 51/51 OK; closure, git, host, workflows OK; state OK apart from known macOS teardown 'Directory not empty' flake (different test each run); validate-task.sh 19 passed 0 failed
         tdd: no test amended
         tdd: test added after implementation — observations path (test_externally_merged_stack_is_recovered_from_authoritative_observations); red shown by temporarily neutralizing the branch
         architecture: no change applied (session surface only; no architecture.md edit needed)
         tdd: test added after implementation — test_externally_merged_stack_is_recovered_from_authoritative_observations was added after the RED commit (not red-first); its red was shown by temporarily neutralizing the observations branch and reproduced by the validator; judged non-weakening, beyond the AC, no RED test touched
         proposals (optional): remove unused `as error` in continuation(); add a test for requested spec equal to the recovered (non-abandoned) record's spec; credential scan covers abandonment text only, not recover outcome/evidence
         verification: review T-05 check none — unavailable

T-06 | Authority contract and workflow | atomic-tests: green | atomic-execution: complete | atomic-validation: complete
  last_action: pav-close done — DoD met 4/4 AC; delivery workflow checks 13/13; lint shows only the 3 baseline failures that also fail on the unmodified base; tiering suite not runnable on this host (its subprocesses require Python 3.11)
  branch: docs/delivery-recovery-authority
  base_branch: feat/resume-delivery-after-recovery
  base_commit: 9570c86b0568c8add7eacd6fc174ef0df6e1388e
  commits: a7d84c7d5802e85f8f4a27981feb775e8228a1ea, 2e1afaf974e842dfa4860076b52c674785a63a8e, 81f560387293b34df585722ccd8e5ec5edac4f6a, 289e0f4732a37e7520553211afe6b7d6bc0a769d, 6ca3477beadbf486ad39ddb372a7e348f6565e5d
  pr: https://github.com/AlekseiChirkov/orchestrail/pull/391
  target_files: rules/contract-delivery.md, workflows/deliver-spec.md, scripts/check-delivery-workflows.py
  blocker: none
  notes: tdd: contract — 7 anchor tests (4 initial, 3 from the fix cycle), AC coverage 4/4 (AC-4 by lint and tiering checks whose failures on this macOS host are identical on the unmodified base)
         tdd: red digest — AC-1 → test_recovery_needs_live_owner_authorization_naming_the_prior_record, test_a_receipt_is_never_authority_for_recovery; AC-2 → test_abandonment_needs_confirmation_and_reason_and_is_never_complete; AC-3 → test_guard_discovers_blockers_before_binding_and_points_to_the_rule, test_recovery_reports_blockers_before_binding_and_repeats_preflight, test_guard_recovery_names_binding_arguments_and_the_abandon_action, test_guard_repeats_the_original_request_in_its_own_form
         tdd: red output — python3 -B scripts/check-delivery-workflows.py: 4 new anchor tests failed on missing rule section and Guard text; after the validation finding 3 more failed on missing wording
         tdd: green output — python3 -B scripts/check-delivery-workflows.py: Ran 13, OK; validate-task.sh 0 failed
         fix cycle: first validation NEEDS WORK — Guard said to repeat the original request with --resume and omitted the binding arguments of --recover; fixed by commits 81f56038 (test) and 289e0f47 (docs)
         verification: review T-06 check none — unavailable

T-07 | End-to-end acceptance and records | atomic-tests: green | atomic-execution: complete | atomic-validation: complete
  last_action: pav-close done — DoD met 3/3 AC; handoffs 60 OK on the clean run (RecoveryAcceptanceTests 8), workflows 16, git 19, host 12 and validate-task 19/0 pass; state and closure show only the intermittent macOS teardown flake; one-line controller fix judged correct and non-weakening
  branch: test/delivery-recovery-acceptance
  base_branch: docs/delivery-recovery-authority
  base_commit: 6ca3477beadbf486ad39ddb372a7e348f6565e5d
  commits: 2c1d1b1b7fd4d9336c040dd327e37f976df7ba1b, cef29cd01e90c2b059e36ddbff5d9b61ab0a1373, 81422964815eda747fa01ba48381f81a78570d5a, d49fbb8282489e6cb8a5ae839a294864d0af75ab, d6b39ddbe63de6732daca9fe4e6a3265a8964201, 1ce363ee7faf3b4e0bb6d914f255235a3494acfb, f972a2df3ab7a6a89b533ca650d50c0894907794
  pr: https://github.com/AlekseiChirkov/orchestrail/pull/392
  target_files: scripts/check-delivery-handoffs.py, scripts/check-delivery-workflows.py, scripts/delivery_controller.py, .ai/adr/0050-delivery-recovery-and-abandonment.md, .ai/adr/index.md, .ai/memory/architecture.md, .ai/context/runbook.md
  blocker: none
  notes: tdd: unit+integration+smoke — 8 end-to-end tests (class RecoveryAcceptanceTests in check-delivery-handoffs.py) and 3 smoke tests (class RecoveryRecordTests in check-delivery-workflows.py); AC coverage 3/3
         tdd: red digest — AC-A → test_a_blocked_recovery_never_persists_the_relocated_spec_until_the_whole_stack_is_proven, test_a_partially_proven_stack_accepts_the_verified_prefix_but_not_the_relocated_spec (genuine RED, commit cef29cd0); AC-A composition → test_manual_integration_branch_deletion_and_archival_recover_and_resume_to_closure, test_the_recovered_delivery_resumes_the_session_through_the_command_line, test_recovery_authorized_for_one_record_never_touches_a_sibling_or_malformed_record; AC-B → test_abandoning_an_unrecoverable_record_never_completes_and_the_requested_delivery_continues, test_an_abandoned_delivery_is_terminal_across_restarts_and_rebinding, test_an_unresolved_provider_effect_blocks_abandonment_and_any_overlapping_mutation; AC-C → RecoveryRecordTests (3 tests)
         tdd: red output — the 6 composition tests passed on arrival because earlier leaves already implemented the behavior (deliberate acceptance of existing behavior); the 2 tests above failed with spec_current persisted after a gap
         tdd: test amended — none
         amendment: scripts/delivery_controller.py (component of an earlier leaf) outside this leaf's original target_files — one-line fix `if relocated is not None and gap is None` so spec_current persists only with full-stack proof; defect found by acceptance
         tdd: green output — handoffs 60 OK on the clean run, workflows 16, git 19, host 12 OK, validate-task 19 passed 0 failed 2 skipped; state and closure only intermittent macOS "Directory not empty" teardown errors, different tests on each run, passing on rerun
         proposals (do later): add per-persistence-boundary crash-injection acceptance; replace the copied setUp/helper attributes in RecoveryAcceptanceTests with a shared mixin
         proposals (optional): shorten runbook step 6 wording
         verification: review T-07 check none — unavailable

T-08 | Keep the delivery rules within their limits | atomic-tests: green | atomic-execution: complete | atomic-validation: complete
  last_action: validation fix — rule split, oracle re-pin and validation record independently reviewed
  branch: fix/keep-delivery-rules-within-limits
  base_branch: test/delivery-recovery-acceptance
  base_commit: f972a2df3ab7a6a89b533ca650d50c0894907794
  commits: ec40c24b92197356694be2942d6e42d5c5d843c4, d45cfef416148813cf8e9c60b6ddaa9683c3b7b6, c8fcaa557ae25a021044392317fc50fd19047e62, 26c26222324fb6aab025964f45a19456b5837ce9, 8f539a52d0f038eae86010ad8e9adec70ce5d0db, 03757da45d0e80f9606033d36c7192eb76e23920, c5f960ad83bea9ae4cdbde12df08cad81ab18a5b
  pr: https://github.com/AlekseiChirkov/orchestrail/pull/393
  target_files: rules/contract-delivery.md, rules/contract-delivery-recovery.md, workflows/deliver-spec.md, scripts/check-delivery-workflows.py, scripts/check-lint-instructions.py, tests/fixtures/validator-runtime/inventory-amendment.json, tests/validator-runtime-oracle.py
  blocker: none
  notes: tdd: unit — the rule size and own-file expectations failed first, then the rule split made them pass
         tdd: test amended — none
         verification: review T-08 check none — unavailable

## Execution Report

- completed: T-01..T-07, all `reviewed`; seven stacked branches, one draft pull request each (#386..#392).
- blocked: none. deferred: none. not-reached: none.
- fix cycles: T-04 amended one fixture in the frozen RED set (rebase fixture, a genuine test bug, recorded); T-06 first validation returned NEEDS WORK for inaccurate resume wording, fixed test-first; T-07 acceptance found and fixed one defect (a blocked recovery persisted the relocated spec path) in the controller of an earlier leaf, recorded as an amendment.
- verification: targeted delivery check scripts green (state 57, git 19, host 12, workflows 16, handoffs 60) apart from the intermittent macOS temp-directory teardown error ('Directory not empty', different test each run, passes on rerun); lint shows only the three failures that also occur on the unmodified base; tiering and full validator not run on this host.
- improvement proposals: retained pending for post-delivery review (spec-run).

## Validation Fixes (pre-validation)

The first contract check found two regressions caused by this delivery, both absent on `main`: `rules/contract-delivery.md` grew to 963 words against the 700-word rule limit (which also broke the user-hook installation acceptance through the context tiering check), and the validator runtime oracle pins for the delivery state directory shifted. Both were fixed test-first on `fix/keep-delivery-rules-within-limits`: ec40c24b (test: the recovery section is read from its own rule), d45cfef4 (fix: the section moved verbatim into `rules/contract-delivery-recovery.md`, pointer left, workflow loads it), c8fcaa55 (fix: line numbers, digests and one lexical port match re-pinned, source guard fingerprints refreshed). An independent read-only review passed with no blocking findings, and the full validator on that head passed (920 PASS, 0 FAIL).

Correction: the earlier leaf notes said the lint and tiering failures "also occur on the unmodified base". Those comparisons used a base commit that already contained the stack's changes. Against `main` the suites are green, so those failures were real regressions, now fixed.

## Contract Check
contract-format: exact

### Invariants
| Invariant | Status |
|-----------|--------|
| At most one writer holds the delivery lease for a Git common directory at any time. | PASS: recovery reuses the single writer lock (`RecoveryLease` subclasses `Lease` over `WriterLease`); tests assert a second holder is refused with "already active" in the state, handoffs and acceptance suites; no second lock exists. |
| An unresolved provider effect always excludes overlapping mutations and abandonment until authoritative reconciliation establishes its outcome. | PASS: `Lease.abandon` refuses with "provider effect" before any write; session `begin-merge` and new delivery starts are refused while an effect is pending; asserted by `test_an_unresolved_provider_effect_blocks_abandonment_and_any_overlapping_mutation` and the abandonment suite. |
| A record in the abandoned disposition is never reported or recorded as finalization or delivery complete. | PASS: the disposition lives beside the unchanged stage; tests assert the stage is not `complete` after abandonment and across restarts. |
| Existing record fields, receipts and history are preserved; the original audit identity never changes. | PASS: `abandon` and `reconcile_external_integration` write the whole record with unchanged identity, receipts and unknown fields; tests assert identity stays original after recovery and relocation. |
| Owner confirmation is accepted only as live session evidence bound to the exact record digest, action and reason. | PASS: `check_authorization` and `check_confirmation` require the exact key set from the request line only; stored receipts and journals are never consulted; tests refuse stale digests, other records, other reasons and stored authorization. |

### Acceptance Criteria
| Criterion | Status |
|-----------|--------|
| Given a legacy record with an intent or only pending provider effects, when another delivery starts, then its identity, target, stage, intent and provider-effect status are reported before any mutation. | PASS: `unresolved_deliveries`, `--inspect` and the identity-bearing exclusion errors; `UnresolvedDeliveryDiscoveryTests` and the acceptance scenario. |
| Given authoritative matching merge evidence and verified relocated paths, when recovery runs under the lease, then the original finalization and closure gates resume with the original identity intact. | PASS: `verify_integrated`, `verify_moved_path`, `reconcile_external_integration`; the end-to-end recorded scenario reaches `complete` through finalization and closure with the original identity. |
| Given a deleted recorded branch, when integration and all remaining obligations are independently proven, then finalization resumes; when evidence is insufficient, it stays blocked and names the gap. | PASS: pruned-head and deleted-branch tests verify from merge commit ancestry and tree content; four blocked variants and a partial stack name the missing pull request and write nothing about relocation. |
| Given recovery cannot proceed and no provider outcome is uncertain, when the owner confirms the exact record with a nonempty reason, then an auditable abandoned disposition persists and completion remains false; cancellation, empty reason or mismatched confirmation changes nothing. | PASS: `AbandonmentDispositionTests`, `RecoverySessionTests` and the acceptance abandonment test assert persistence, non-completion and byte-identical records for each refused form. |
| Given an unknown provider outcome or unavailable provider evidence, when recovery or abandonment is attempted, then no later overlapping mutation occurs and the record remains blocked. | PASS: `reconcile_recovered` and `reconcile_external_integration` return blocked reports with unmet evidence and next action and no write; the acceptance test shows recheck stays blocked. |
| Given recovery completes or safe abandonment succeeds with no other blocker, then the original requested delivery repeats preflight and continues; another blocker or a failed preflight prevents it. | PASS: `continuation()` relists every record and reruns the original bind; four session tests and the sibling-blocker acceptance test. |
| Given an interruption, replay, concurrent lease holder, malformed record or ambiguous identity, then persisted evidence is preserved, no external operation is duplicated and unsafe mutations are refused; a crash before durable abandonment requires fresh confirmation and a retry after it returns the same disposition without a write. | PASS: replay tests assert unchanged bytes and mtime; failed `os.replace` leaves the record and requires fresh confirmation; malformed and mismatched records are refused naming the file. |
| Given all provider effects are resolved but non-provider evidence is unavailable, when the owner confirms abandonment of the exact record with a nonempty reason, then the abandoned disposition persists. | PASS: evidence gaps are stored in the disposition; covered by the abandonment suites and the acceptance abandonment test. |

### Off-limits
| Constraint | Status |
|------------|--------|
| The exclusive writer lease and the fail-closed provider reconciliation contract are not weakened or bypassed. | PASS: no change to `WriterLease`; recovery goes through it; reconciliation reuses `reconcile_publication` and `confirm_unapplied`; the added behavior only blocks more. |
| No existing assertion in `scripts/check-delivery-*.py` is edited, removed, skipped or weakened, and the unit inventory in `scripts/check-run-tests.py` stays unchanged. | PASS: `git diff main..HEAD` removes exactly one line from those scripts (an import extended with `asdict`); `scripts/check-run-tests.py` and `scripts/validate-contracts.sh` show no diff; recorded test amendments only corrected defective new fixtures. |
| No helper under test performs a Git write, a push or a provider mutation. | PASS: the added lines in the delivery modules contain no push, commit, merge, reset, ref-update or network call; verification uses read-only Git and caller-supplied observations. |
| `.ai/specs/040-delivery-recovery-and-abandonment.md` is not edited by the implementation. | PASS: no commit touches the spec after the plan commit; its single edit is the reviewed citation fix recorded in that commit. |

### Check Findings
- test (`bash scripts/validate-contracts.sh`, repository root): exit 0, 920 PASS, 0 FAIL, 2 skipped, run on head c8fcaa55 (full run cited from /private/tmp/claude-502/s/637627799566/scratchpad/full-validator.log; head verified unchanged before use).
- lint (shell syntax): not applicable, no `.sh` file changed relative to `main`.
- typecheck: undefined in the runbook (evidence gap, none required).
- The earlier regressions (rule size, validator runtime oracle) are recorded under `## Validation Fixes (pre-validation)`; none remain.
verification: review task contract none — unavailable

## Code Review

### Findings
1. `scripts/delivery_state.py` `Lease.abandon` and `scripts/delivery_controller.py` `abandon_record` — a publication intent without a pending provider effect does not block abandonment (the specification allows abandoning a record with an outstanding intent when no provider effect is uncertain). A legacy record whose merge or retarget may have reached the provider before the effect was recorded is therefore abandonable on the owner's confirmation alone, and the disposition's evidence lists only gaps the caller supplies. Safe by design (explicit live confirmation, digest-bound), but the controller could add the outstanding intent operation to the stored evidence gaps automatically. — optional
2. `scripts/delivery_state.py` `CREDENTIAL` — the `token|secret|password ... [=:] \S{6,}` branch also refuses harmless reasons such as `token: expired`. It fails closed and the owner can reword, but the message does not say which pattern matched. — optional
3. `scripts/delivery_controller.py` `continuation` — `except (KeyError, TypeError) as error` leaves `error` unused. — optional
4. `scripts/check-delivery-handoffs.py` — `RecoveryAcceptanceTests` copies `setUp` and helper attributes from other test classes instead of sharing a mixin; one session test was added after its implementation and its failure shown by disabling the branch it covers. — optional
5. Crash injection at every persistence boundary is only partly composed end to end (replay after recovery and after abandonment are covered; a crash inside finalization or closure is covered by the earlier finalization suites, not by the acceptance scenario). — optional
6. Evidence gap: the tiering and audit suites run on this macOS host show failures identical to `main` for the Linux-only parts, and `check-delivery-closure.py` and the state script show intermittent `Directory not empty` temp-directory teardown errors that pass on rerun; the full validator on this head passed (920 PASS, 0 FAIL). — optional

### Summary
0 critical, 0 important, 6 optional. The stack implements every requirement and criterion of the specification: read-only blocker discovery, the recovery lease under the single writer lock, fail-closed reconciliation, evidence-based integration and moved-path proof, the terminal abandonment disposition bound to digest and reason, strict live authorization, and the recheck before continuation. No finding changes behavior. The two regressions found by the first contract check are fixed and recorded under `## Validation Fixes (pre-validation)`.
verification: review task review none — unavailable

## Issue List

### Approved
None

### Deferred
1. Record the outstanding publication intent operation as an evidence gap when abandoning
    Reason: optional; spec-run override defers optional findings; abandonment already needs explicit live confirmation bound to the digest.
2. Name the matched credential pattern in the refusal and narrow the key-value branch
    Reason: optional; spec-run override defers optional findings; the check fails closed.
3. Remove the unused exception variable in `continuation`
    Reason: optional; spec-run override defers optional findings; no behavior effect.
4. Share the recovery session fixtures through a mixin
    Reason: optional; spec-run override defers optional findings; test-only refactoring.
5. Add crash injection at every persistence boundary to the acceptance scenario
    Reason: optional; spec-run override defers optional findings; the boundaries are covered by the unit and session suites.
6. Confirm the macOS-only suite failures and teardown flake on Linux
    Reason: optional; environment evidence gap; the full validator passed on this head.

## Fix-Tasks
fixes-created: complete
fixes-count: 0
Created: none

## Deferred
- Record the outstanding publication intent operation as an evidence gap when abandoning [source: issues] — optional
- Name the matched credential pattern in the refusal and narrow the key-value branch [source: issues] — optional
- Remove the unused exception variable in `continuation` [source: issues] — optional
- Share the recovery session fixtures through a mixin [source: issues] — optional
- Add crash injection at every persistence boundary to the acceptance scenario [source: issues] — optional
- Confirm the macOS-only suite failures and teardown flake on Linux [source: issues] — optional environment evidence

## Final Verification
verification-record: {"observed_at": "2026-12-18T20:55:10+00:00", "provenance": "orchestrator-run full contract validator on the stack tip after the regression fixes; the leaves and the fixes were each reviewed by separate read-only reviewer agents", "coverage": "whole delivered stack main..c8fcaa55 (delivery state, controller, git evidence and session scripts, delivery rule and its recovery rule, workflow guard, validator runtime oracle re-pin, decision record, architecture and runbook); the validator ran on the macOS host, where scripts/run-tests.sh is Linux-only and the check scripts show intermittent temp-directory teardown errors that pass on rerun", "source_tips": {".": "c8fcaa557ae25a021044392317fc50fd19047e62"}, "commands": [{"argv": ["bash", "scripts/validate-contracts.sh"], "exit_code": 0, "stdout": "Passed: 920 Failed: 0 Skipped: 2 — All required contracts valid.", "stderr": ""}]}
earlier-attempt: the first contract check on head f972a2df found two regressions (rule size 963 > 700 words; validator runtime oracle pins) and was superseded by the fixes recorded under Validation Fixes (pre-validation)

## Spec Sync
sync: complete
synced_at: 2026-12-18T21:00:10+00:00
deltas: 0 (implemented-differently: 0, not-implemented: 0, implemented-beyond: 0)
spec: .ai/specs/completed/040-delivery-recovery-and-abandonment.md
note: every requirement and criterion was delivered as written (spec-was-right), including the distinct run identity for a later run of an abandoned specification; no completion marker is added before integration and finalization, following the earlier delivered specs

## Solution Design

### Variants

→ archived to state-archive.md

### Decision
Variant 1. Recovery and abandonment are additions to the record and session that already own the lease, intents and provider effects: `load_record` validates the new disposition, `WriterLease`/`Lease` stay the only lock holders, `reconcile_publication`/`confirm_unapplied`/`poll_pending` are reused for the blocking record, and the session adds strict structured actions. Owner authorization is a live-session object bound to the record digest and the exact action; stored journals and receipts are evidence only. Abandonment is a terminal disposition inside the same record, never a stage advance, so `report` can never claim `complete` for it.
adr: deferred to T-07 — the decision record for the abandonment disposition and recovery authority is a deliverable of the final leaf and is authored there test-first, in the same delivery; a provisional record now would duplicate it and would add an untracked file to a task that makes no commits during Discovery.

### Scope
#### In
- Read-only blocker discovery before binding (REQ-01, REQ-11).
- Recovery lease path and fail-closed reconciliation of intents and provider effects (REQ-02, REQ-05, REQ-08, REQ-10).
- Evidence-based integration proof, moved-path binding and the deleted-branch rule (REQ-03, REQ-04).
- Versioned terminal abandonment disposition with replay and migration safety (REQ-06, REQ-07).
- Session actions, owner authorization and the post-recovery recheck of all records and the original preflight (REQ-09).
- Authority contract and workflow text, ADR, architecture and runbook updates.
#### Out
- Changing repository merge policy, bypassing provider protection, deleting or rewriting history.
- Resolving ambiguous external effects by assertion.
- A second lock, journal or state store; a new registered test unit.
- Changes to the stage order of delivery or to the semantics of a successful `complete` record.

### Rejected

→ archived to state-archive.md

### Off-limits
- The exclusive writer lease and the fail-closed provider reconciliation contract are not weakened or bypassed.
- No existing assertion in `scripts/check-delivery-*.py` is edited, removed, skipped or weakened, and the unit inventory in `scripts/check-run-tests.py` stays unchanged.
- No helper under test performs a Git write, a push or a provider mutation.
- `.ai/specs/040-delivery-recovery-and-abandonment.md` is not edited by the implementation.

### Invariants
- At most one writer holds the delivery lease for a Git common directory at any time.
- An unresolved provider effect always excludes overlapping mutations and abandonment until authoritative reconciliation establishes its outcome.
- A record in the abandoned disposition is never reported or recorded as finalization or delivery complete.
- Existing record fields, receipts and history are preserved; the original audit identity never changes.
- Owner confirmation is accepted only as live session evidence bound to the exact record digest, action and reason.

### Acceptance Criteria
- Given a legacy record with an intent or only pending provider effects, when another delivery starts, then its identity, target, stage, intent and provider-effect status are reported before any mutation.
- Given authoritative matching merge evidence and verified relocated paths, when recovery runs under the lease, then the original finalization and closure gates resume with the original identity intact.
- Given a deleted recorded branch, when integration and all remaining obligations are independently proven, then finalization resumes; when evidence is insufficient, it stays blocked and names the gap.
- Given recovery cannot proceed and no provider outcome is uncertain, when the owner confirms the exact record with a nonempty reason, then an auditable abandoned disposition persists and completion remains false; cancellation, empty reason or mismatched confirmation changes nothing.
- Given an unknown provider outcome or unavailable provider evidence, when recovery or abandonment is attempted, then no later overlapping mutation occurs and the record remains blocked.
- Given recovery completes or safe abandonment succeeds with no other blocker, then the original requested delivery repeats preflight and continues; another blocker or a failed preflight prevents it.
- Given an interruption, replay, concurrent lease holder, malformed record or ambiguous identity, then persisted evidence is preserved, no external operation is duplicated and unsafe mutations are refused; a crash before durable abandonment requires fresh confirmation and a retry after it returns the same disposition without a write.
- Given all provider effects are resolved but non-provider evidence is unavailable, when the owner confirms abandonment of the exact record with a nonempty reason, then the abandoned disposition persists.

### Autonomous Decision
| Variant | Simplicity | Reversibility | Codebase fit | Testability | Blast radius | Total |
|---|---|---|---|---|---|---|
| Variant 1 | 3 | 4 | 5 | 5 | 4 | 21 |
| Variant 2 | 2 | 3 | 2 | 3 | 2 | 12 |
| Variant 3 | 5 | 5 | 2 | 1 | 1 | 14 |

**Winner:** Variant 1 — it extends the one lock, one record validator and one reconciliation path that already exist.
**Anti-overengineering check:** passed (one additive field, one recovery binding and four session actions for the concrete recorded scenario; no new store, lock or framework).
**Evidence:** `.ai/principles/architecture.md` additive-contract and single-writer principles; `scripts/delivery_state.py` (`load_record`, `WriterLease.require_resolved`, `Lease.__enter__`, `resume`, `Lease.accept`); `scripts/delivery_controller.py` reconciliation and `report`; spec Contracts & Interfaces ("do not bypass the existing lock").
