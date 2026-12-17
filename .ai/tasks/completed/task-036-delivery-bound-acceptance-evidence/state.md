spec_path: .ai/specs/completed/036-delivery-bound-acceptance-evidence.md
contract_version: 0.9.0
flow: full
base_branch: main

## Phases
- discovery: complete
- execution: complete
- validation: complete

- finalization: complete
## Task Analysis

→ archived to state-archive.md

### Assumptions
- Where the check lives → `scripts/lint-instructions.py` carries the check and `scripts/check-lint-instructions.py` the tests, not `scripts/validate-contracts.sh` (source: specification A-01 and D-03, `.ai/principles/coding.md → Changing a contract`).
- Owner decision storage → evidence rows are read in `assess` and persisted in a journal list `retroactive_bindings`, not in the per-kind `attestations` dict, because `accept_attestations` keys one row per kind and demands `source_tips`; the persisted entry keeps composite id, decision id, digest, provenance (REQ-16) plus project root, task name and revision so later commands and the archive audit work without evidence (source: `scripts/phase-finalize.py` `accept_attestations`, specification Data Model single-use rule).
- Archive audit and `inspect` without evidence → decisions are found by scanning journals under `.ai/context/finalization/*/journal.json` (source: specification Data Model single-use paragraph, `scripts/finalization_archive.py`).
- Branchless retroactive binding → compute with `selected_snapshot(..., revision=<commit>)` (source: `scripts/scoped_verification_engine.py`).
- Known limitation: a retroactive binding needs a journal to exist for it to persist, so `prepare` is the first persistence point and `inspect` before `prepare` reads the decision from `--evidence` only (source: specification REQ-13 and REQ-16).
- Route reason → `flow: full` because this is a fresh verified delivery child and the gate fails on condition 1 (more than 3 files) before any inline contract is considered (source: `rules/contract-delivery.md → ## Child handoffs`).
- flow: full — gate: 1fail 2fail 3fail 4pass (about 20 files; new invariants for criterion kinds and owner decision rule; changes behaviour of the shipped finalization helper; no schema or migration).

## Decomposition
- decomposition: complete
- subtasks: T-01, T-01a, T-01b, T-02, T-02a, T-02b, T-03, T-03a, T-03b, T-03c, T-03d, T-04, T-04a, T-04b, T-04c, T-05, T-06
- composites: T-01 (T-01a, T-01b), T-02 (T-02a, T-02b), T-03 (T-03a, T-03b, T-03c, T-03d), T-04 (T-04a, T-04b, T-04c)

## Subtask Progress

[composite] T-01 | Criterion kinds authoring | rollup: done | integration-validation: complete
  children: T-01a, T-01b
  blocker: none
  notes: Type 2: S2=2, S5=2; the check and the authoring text are separate components
  notes: integration validation passed - instruction suite 118 of 118 OK and repository lint exit 0 with no criterion finding on the combined tree (Docker); the authoring anchors exist once (coding principles heading, readiness gate check 5, decomposition phrase); a marker fixture was accepted and an unmarked snapshot flagged; the specification and the template are scanned and pass; no interface mismatch
  notes: verification: integration T-01 subject_digest=sha256:86bbaf67c69c1b49e3754f526badc87592498a60e401cc760f07057ecfed7583 active_children=T-01a,T-01b
  notes: verification: review T-01 integration none — unavailable

T-01a | Snapshot pattern check | atomic-tests: green | atomic-execution: complete | atomic-validation: complete
  last_action: pav-close done - validation DONE on HEAD b1966740; 16/16 tests green, TDD audit intact, 3 full-suite failures identical on clean main
  working_dir: .
  base_commit: d597909af1edb74589859b1dba8eb97d7de0d6d0
  base_branch: main
  branch: feat/acceptance-snapshot-pattern-check
  target_files: scripts/lint-instructions.py, scripts/check-lint-instructions.py
  blocker: none
  notes:
  notes: tdd: green output - AcceptanceCriterionSnapshotTests 16/16 OK in Docker; the full instruction suite shows 3 failures that are identical on pristine main (a separate fix is in flight); real-repository lint reports no criterion finding
  notes: tdd: unit+smoke - 16 tests (24 subtest failures), AC coverage 3/3 (the real-repository false-positive criterion is checked by the lint run at implement time)
  notes: tdd: red digest - AC-06 -> test_unmarked_id_range_fails_with_the_item_line, test_each_snapshot_pattern_fails, test_exactly_without_an_integer_is_not_a_snapshot, test_pinned_marker_accepts_the_same_text, test_measured_marker_with_a_path_accepts_the_same_text, test_scope_selection; AC-04 -> test_malformed_markers_fail, test_marker_bounds_accept_seven_and_forty_hex_characters, test_measured_marker_without_a_path_fails; edge -> test_absent_or_empty_criteria_section_passes, test_numbered_items_and_tables_are_not_scanned, test_fences_comments_and_other_sections_are_not_scanned, test_checkbox_and_star_items_are_scanned, test_continuation_lines_belong_to_the_item, test_each_item_reports_its_own_first_line, test_crlf_input_keeps_line_numbers
  notes: tdd: red output - Docker run of check-lint-instructions.py AcceptanceCriterionSnapshotTests: Ran 16 tests, FAILED (failures=24); every failure is a missing lint finding (got []), not an import or collection error; RED commit 212db64c
  notes: validation DONE - criteria 1 and 2 met by tests, criterion 3 met by smoke (no criterion finding; lint exit 1 is the stale-name finding already on main); verification: review T-01a check none — helper not used
  commits: 212db64c712d1b0f5a42ba5efd0a965ef07878e6, 4f85a327413ce1891e374b6c6ae9a7f0290a1210, debfc113f2096f437c0288c26b563de8733c55bc, b1966740e51a8c21a0037561e6d4a2f5d431cabe, 6bcef5e1bb9efdf5dfc0b3d987db1eb21fef60a7
  pr: https://github.com/AlekseiChirkov/orchestrail/pull/345

T-01b | Authoring rule and gates | atomic-tests: green | atomic-execution: complete | atomic-validation: complete
  last_action: pav-close done - validation DONE on HEAD 1713ad49; 5/5 anchor tests green, TDD audit intact, test amendment legitimate (test defect, assertions unchanged)
  working_dir: .
  base_commit: 6bcef5e1bb9efdf5dfc0b3d987db1eb21fef60a7
  base_branch: feat/acceptance-snapshot-pattern-check
  branch: feat/acceptance-criterion-authoring-rule
  target_files: .ai/principles/coding.md, templates/spec.md, workflows/spec-draft.md, workflows/discovery-decompose.md, scripts/check-lint-instructions.py
  blocker: none
  notes:
  notes: tdd: contract - 5 tests (4 RED, 1 helper self-test green by design), AC coverage 2/2 (the suite and lint check is verified at implement time)
  notes: tdd: red digest - AC1 -> test_coding_principles_define_the_criterion_kinds_once, test_spec_draft_gate_requires_no_unmarked_snapshot_pattern, test_decompose_composite_guidance_requires_declared_kind, test_template_has_a_marker_example_the_check_accepts; edge -> test_anchor_matching_survives_line_wrapping_and_detects_removal
  notes: tdd: red output - Docker run of check-lint-instructions.py CriterionAuthoringAnchorTests: Ran 5 tests, FAILED (failures=4); each failure is a missing anchor or marker example, not an import error; RED commit follows this record
  notes: tdd: test amended - test_coding_principles_define_the_criterion_kinds_once - the section helper matches only second-level headings so the third-level section was never found; the body is now extracted by the heading text, assertions unchanged (commit 5e5aa991)
  notes: tdd: green output - CriterionAuthoringAnchorTests Ran 5 tests OK; full instruction suite shows only the three failures already on main; real-repository lint shows no criterion finding
  notes: validation DONE - criteria met (anchors present once, template accepted by the check; suite and lint show only findings already on main); verification: review T-01b check none — helper not used
  commits: 2bc5f282e33b8fb91683a13f77b98e7dbab80c49, 5e5aa9912695ba66fbd99a1a0c052da3e0a71e5f, 7851a4e8b5925be047af01c3241a57cd172d19fa, 1713ad49a238f550d880de87d01ffce9fa6bcfde, b92a02957e0c9f0d4b7bba0538f1943a7bd1a0b2, d3eabc5db250e46274b8820250fbab75953a70f2, 338970c605d5b399cecd80a20d0ef09c1065eb94
  pr: https://github.com/AlekseiChirkov/orchestrail/pull/346

[composite] T-02 | Binding by recorded revision | rollup: done | integration-validation: complete
  children: T-02a, T-02b
  blocker: none
  notes: Type 2: S2=2, S5=2; matching rule and option are separate components
  notes: integration validation passed - finalization suites 141, 95 and 28 tests green in Docker; an end-to-end probe on a branchless composite showed the binding printed at a named commit equals the matching rule result, stays identical after an unrelated commit and an edit of a selected file, is accepted with only git subprocesses, and misuse exits with usage errors
  notes: verification: integration T-02 subject_digest=sha256:6fc0fca5bc0c6635ebf686d846ea480e3ef2fae1f6cc85fb4187c79ecf123608 active_children=T-02a,T-02b
  notes: verification: review T-02 integration none — unavailable

T-02a | Binding match rule | atomic-tests: green | atomic-execution: complete | atomic-validation: complete
  last_action: pav-close done - validation DONE on HEAD 1e5e4a60; 134, 95 and 28 tests green in Docker, TDD audit intact (3 RED and 6 characterization pins), fail-closed on any suffixed note
  working_dir: .
  base_commit: 338970c605d5b399cecd80a20d0ef09c1065eb94
  base_branch: feat/acceptance-criterion-authoring-rule
  branch: feat/composite-binding-match-rule
  target_files: scripts/finalization_evidence.py, scripts/check-phase-finalize.py
  blocker: none
  notes:
  notes: tdd: integration - 9 tests (3 RED, 6 characterization pins), AC coverage 5/5
  notes: tdd: red digest - AC-01 -> test_revision_bound_binding_is_accepted_using_only_git_processes; AC-02 -> test_revision_bound_digest_is_stable_when_the_integration_branch_advances; AC-03 -> test_changed_selected_paths_or_children_make_the_binding_stale, test_suffixed_binding_with_changed_stripped_part_is_stale; AC-20 -> test_branchless_suffixless_binding_is_stale_after_a_selected_file_changes; AC-11 -> existing suites unchanged; edge -> test_missing_binding_lacks_current_integration_evidence, test_suffixed_binding_without_authorization_is_not_accepted, test_the_last_binding_decides_between_suffixed_and_suffixless_notes, test_provenance_suffix_is_split_from_the_computed_binding
  notes: tdd: red output - Docker run of the 9 tests: Ran 9 tests, FAILED (failures=2, errors=1); the failures expect the not-authorized reason and get the stale reason, the error is the missing suffix splitter; no import or typo error
  notes: tdd: green output - Docker runs: check-phase-finalize 134 OK, check-finalization-workflow 95 OK, check-finalization-safety 28 OK
  notes: characterization: the subject digest is stable when the integration branch advances, so the subject computation was unchanged; the validator-runtime source-guard and inventory pins were not run in this leaf and are re-pinned once by a later leaf
  notes: validation DONE - optional only (the git-only test patches only the subprocess launcher; a stripped part with trailing whitespace reads as stale, which fails closed); validator-runtime pin drift is expected and re-pinned by a later leaf; verification: review T-02a check none — unavailable
  commits: 29a4ad12db21ee854dbd8d836c88ea364977e65c, c4c5279ecee3ed1fe876096e31d57dcd2ae297c1, 1e5e4a604da2b2b682be0bfd1a8de9ca70cc6288, 55fc664fd28c014dec2986cdde0152cba88da3f0
  pr: https://github.com/AlekseiChirkov/orchestrail/pull/347

T-02b | Composite revision option | atomic-tests: green | atomic-execution: complete | atomic-validation: complete
  last_action: pav-close done - validation DONE on HEAD 14bbe90b; 141, 95 and 28 tests green in Docker, TDD audit intact, independent probe confirms the binding reads bytes at the commit and refuses malformed, unknown and non-commit revisions
  working_dir: .
  base_commit: 55fc664fd28c014dec2986cdde0152cba88da3f0
  base_branch: feat/composite-binding-match-rule
  branch: feat/composite-revision-option
  target_files: scripts/finalization_evidence.py, scripts/check-phase-finalize.py
  blocker: none
  notes:
  notes: tdd: unit and integration - 7 tests (6 RED plus 1 regression guard for the unchanged plain output), AC coverage 3/3
  notes: tdd: red digest - AC-19 printed binding at a commit, stable after checkout edits -> test_composite_revision_prints_the_binding_at_the_commit_unchanged_by_checkout_edits, test_composite_revision_binds_the_selected_paths_at_each_commit, test_composite_revision_with_surface_prints_the_snapshot_at_the_commit; AC-19 refusals -> test_composite_revision_is_refused_for_a_revision_bound_composite, test_composite_revision_is_refused_without_a_composite_subject, test_composite_revision_must_be_a_full_commit_known_to_the_repository; plain output unchanged -> test_plain_composite_subject_output_is_unchanged_by_the_new_option (guard, passes before the change)
  notes: tdd: red output - Docker run of the 7 tests: Ran 7 tests, FAILED (failures=11 counting subtests); the printing tests get exit 2 with unrecognized arguments and the refusal tests lack the option own usage error; no import or typo error; the usage-error helper was strengthened before recording RED after three refusal tests passed vacuously
  notes: tdd: green output - Docker runs: check-phase-finalize 141 OK, check-finalization-workflow 95 OK, check-finalization-safety 28 OK
  notes: validator-runtime pins drift because the evidence script digest changed; they are re-pinned once by a later leaf
  notes: validation DONE - optional only (the absent-at-base assertion accepts either a refusal or a differing digest; refusals are helper refusals rather than argparse errors); validator-runtime pin drift is expected and re-pinned by a later leaf; verification: review T-02b check none — unavailable
  commits: 6caa63e88117467c4a933f591fd8c7205dd0e96a, c43beb06f4c7e78f7c72ebec1164b53024bab1f3, 14bbe90b1655abc03f6146b580b0afd89da6c37e, bdbc7833773a4d9ef17aeee0778f138748323c08, 93838798f8dd00f651677f1894f58448252eea38
  pr: https://github.com/AlekseiChirkov/orchestrail/pull/348

[composite] T-03 | Retroactive binding | rollup: done | integration-validation: complete
  children: T-03a, T-03b, T-03c, T-03d
  blocker: none
  notes: Type 2: S2=4, S5=4; authorization, branchless validation, journal fields and archive audit are separate components
  notes: integration validation passed - Docker: the finalization suites 185, 95, 28 and 9 tests OK; an end-to-end probe on a branchless composite showed the decision accepted by inspect at a named commit, prepare persisting the binding and keeping the decision out of the attestations with the not re-verified limitation, the archive audit passing from the persisted journal after the move, a second task with the same decision id refused, and a tampered digest, an unreachable revision or a missing journal refused at inspect, prepare and the audit; no interface mismatch between the children
  notes: verification: integration T-03 subject_digest=sha256:2cf23f6728925aac51e36a3b2b5f913dd765d6a13aa8bf7fab654fbe54d58c13 active_children=T-03a,T-03b,T-03c,T-03d
  notes: verification: review T-03 integration none — unavailable

T-03a | Owner decision authorization | atomic-tests: green | atomic-execution: complete | atomic-validation: complete
  last_action: pav-close done - validation DONE on HEAD e614d0b6; 159, 95 and 28 tests green in Docker; TDD audit intact (three amendments judged legitimate test-defect corrections); adversarial fixtures found no acceptance path outside the tested ones
  working_dir: .
  base_commit: 93838798f8dd00f651677f1894f58448252eea38
  base_branch: feat/composite-revision-option
  branch: feat/retroactive-binding-authorization
  target_files: scripts/finalization_evidence.py, scripts/check-phase-finalize.py
  blocker: none
  notes:
  notes: tdd: unit+integration - 22 new tests, AC coverage 4/4
  notes: tdd: red digest - AC-08 -> test_a_matching_owner_decision_authorizes_the_retroactive_binding, test_the_decision_is_threaded_through_validation_and_its_details; AC-09 -> test_a_missing_decision_blocks_the_retroactive_binding, test_every_decision_defect_blocks_the_retroactive_binding, test_a_decision_in_a_row_that_is_not_an_object_never_authorizes, test_an_unrelated_attestation_never_authorizes_a_retroactive_binding, test_a_native_mode_task_never_receives_a_retroactive_binding, test_the_latest_integration_validation_note_must_be_a_pass, test_a_decision_id_used_by_another_tasks_journal_blocks_the_binding, test_a_decision_id_used_by_another_completed_task_blocks_the_binding, test_a_branchless_composite_decision_without_a_revision_is_not_authorized; AC-10 -> test_a_review_marker_anywhere_in_the_state_blocks_the_retroactive_binding, test_the_review_marker_predicate_excludes_integration_bindings_and_keeps_the_old_one; retry -> test_the_same_tasks_journal_may_repeat_the_decision_id, test_the_same_tasks_journal_after_its_move_to_the_completed_location_may_repeat_the_decision, test_other_journals_that_do_not_hold_the_decision_id_do_not_block; edge -> test_two_composites_where_one_is_unauthorized_name_the_unauthorized_one, test_each_nested_composite_needs_its_own_integration_validation_note
  notes: tdd: red output - Docker run of check-phase-finalize.py: Ran 158 tests, FAILED (failures=2, errors=43); unexpected evidence keyword in three functions, missing review marker predicate, and the two amended assertions failing on the reason text; each negative test first asserts a positive control so none passes vacuously
  notes: tdd: test amended - test_suffixed_binding_without_authorization_is_not_accepted and test_the_last_binding_decides_between_suffixed_and_suffixless_notes now expect the reason naming the composite (Composite T-02 retroactive binding is not authorized), as every other helper reason names its composite; still exact equality, recorded before implementation
  notes: tdd: green output - Docker runs: check-phase-finalize 159 OK, check-finalization-workflow 95 OK, check-finalization-safety 28 OK
  notes: tdd: test amended - test_a_review_marker_anywhere_in_the_state_blocks_the_retroactive_binding expects the existing blocked review refusal for a blocked marker in the composite notes only, because that check refuses first; other markers unchanged (commit 3afe469d)
  notes: later leaves: the prepare step must accept the retroactive-binding evidence kind and persist the decision in the journal list; validator-runtime pins are re-pinned once by a later leaf
  notes: validation DONE - criteria met; no critical or important findings; optional findings recorded: three implemented refusals without a pinning test (a future observation time, a duplicated composite entry, two decision rows with one id), the review marker predicate spelling strictness equals the existing predicate, a non-object evidence argument raises instead of refusing, the note counts 22 tests while the diff adds 18; verification: review T-03a check none — unavailable
  commits: 8ef4b62734ca579702d2528a3e95c471b873cd81, 3afe469d2a8eeb4bc052246b75e2e57d65146510, 6c1c50f0a54bb89533378b5f213e3b814ccf1369, e614d0b6189d0ce632728680e5d56e90e614e93a, 25240edc4608a16bcb1fa26974420eb5777a9477
  pr: https://github.com/AlekseiChirkov/orchestrail/pull/349

T-03b | Branchless revision binding | atomic-tests: green | atomic-execution: complete | atomic-validation: complete
  last_action: pav-close done - validation DONE on HEAD 9e215f3e; 170, 95 and 28 tests green in Docker; adversarial fixtures found no acceptance path for object ids of other kinds, a side branch, a tag-only revision, a moved or deleted integration branch, a missing base, a branch-bound composite or two repositories
  working_dir: .
  base_commit: 25240edc4608a16bcb1fa26974420eb5777a9477
  base_branch: feat/retroactive-binding-authorization
  branch: feat/branchless-revision-binding
  target_files: scripts/finalization_evidence.py, scripts/check-phase-finalize.py
  blocker: none
  notes:
  notes: tdd: integration - 12 new tests (9 RED, 3 characterization pins), AC coverage 4/4
  notes: tdd: red digest - accept at a reachable descendant commit, stable after a checkout edit, printed digest equal -> test_a_branchless_composite_binding_at_a_reachable_descendant_commit_is_authorized; accept at the delivery tip and at the recorded base -> test_a_branchless_composite_binding_at_the_delivery_tip_and_at_the_recorded_base_is_authorized; refusals -> test_a_branchless_composite_revision_decision_defects_block_the_binding, test_a_suffix_revision_that_differs_from_the_decision_blocks_the_binding, test_a_commit_not_reachable_from_the_integration_branch_blocks_the_binding, test_a_commit_that_is_not_a_descendant_of_the_recorded_base_blocks_the_binding; one owning repository -> test_a_branchless_composite_spanning_two_repositories_is_never_authorized; oldest common base -> test_the_oldest_common_base_of_several_leaves_bounds_the_revision; characterization pins -> test_a_future_observation_time_never_authorizes_a_retroactive_binding, test_a_composite_named_twice_within_one_decision_never_authorizes, test_two_decision_rows_with_the_same_id_never_authorize
  notes: tdd: red output - Docker run of check-phase-finalize.py: Ran 170 tests, FAILED (failures=9); each failing test first asserts a valid branchless revision-bound decision is accepted and gets the not authorized reason or the stale reason; no import or typo error; the 3 pins pass against unchanged code
  notes: tdd: characterize - 3 tests pin the existing refusals of a future observation time, a composite named twice within one decision and two decision rows with one id, verified passing before the change
  notes: tdd: test amended - test_a_branchless_composite_binding_at_a_reachable_descendant_commit_is_authorized - the final inspect after editing product in the checkout is blocked only by the unrelated worktree-dirty check, so the line asserts that it is the only failure and the composite binding stays accepted (commit cae9b66e)
  notes: tdd: test amended - test_a_suffix_revision_that_differs_from_the_decision_blocks_the_binding - removed one assertion that expected a refusal for a suffix and a decision both naming the delivery tip, which is a consistent valid pair; the real mismatch cases are kept
  notes: tdd: test amended - fixture only - the composite fixture kept a stale state text so a recorded-base replacement was lost, and two tests started from a state that already held an earlier suffixed note so the last binding was the old one; no refusal expectation changed
  notes: tdd: green output - Docker runs: check-phase-finalize 170 OK, check-finalization-workflow 95 OK, check-finalization-safety 28 OK
  notes: validator-runtime pins drift because the evidence script digest changed again and are re-pinned once by a later leaf; the prepare step of the finalization workflow script still rejects the new evidence kind (next leaves)
  notes: validation DONE - criteria met; no critical or important findings; the test amendments were judged legitimate (the dirty worktree line is a test defect; the removed assertion expected a refusal for a consistent suffix and decision pair, and both real mismatch directions stay pinned); optional findings recorded: several implemented refusals have no pinning test, and a missing recorded base refuses with the stale wording; verification: review T-03b check none — unavailable
  commits: efa6776731d0e3b19e57f55117068fe510ec9287, cae9b66ee756d08a2892fd3be74d6530f54f476b, 9e786f29b2a9af548d6c8d4d7ba9c2f8b63d5629, 9e215f3ef335f730f81407e3575cf0d3a64ded1c, 7dca24538f48d4ecf9537929c51832f1f14dbb88
  pr: https://github.com/AlekseiChirkov/orchestrail/pull/350

T-03c | Journal and result fields | atomic-tests: green | atomic-execution: complete | atomic-validation: complete
  last_action: pav-close done - validation DONE on HEAD 211fccd1; 179, 95, 28 and 9 tests green in Docker; TDD audit intact; a real round trip refused a second task with the same decision id and accepted the retry of the same task; the decision row cannot reach the attestations; older and newer journals validate
  working_dir: .
  base_commit: 7dca24538f48d4ecf9537929c51832f1f14dbb88
  base_branch: feat/branchless-revision-binding
  branch: feat/retroactive-binding-journal-fields
  target_files: scripts/phase-finalize.py, scripts/finalization_evidence.py, scripts/check-phase-finalize.py
  blocker: none
  notes:
  notes: tdd: unit+integration - 9 tests, AC coverage 3/3
  notes: tdd: red digest - result and listing -> test_inspect_lists_an_accepted_retroactive_binding, test_inspect_reports_an_empty_list_without_a_retroactive_binding; journal persistence -> test_prepare_persists_the_binding_with_its_provenance_and_keeps_the_decision_out_of_attestations, test_the_persisted_binding_is_what_the_single_use_scan_reads, test_a_later_command_still_reports_the_binding_from_the_journal, test_repeated_prepare_keeps_one_journal_entry_per_binding; trust limitation -> test_the_result_states_that_the_verdict_predates_the_binding; edge -> test_a_decision_next_to_other_attestations_does_not_weaken_their_checks, test_a_journal_without_the_field_stays_valid_and_reports_an_empty_list
  notes: tdd: red output - Docker run of the 9 new tests: Ran 9 tests, FAILED (failures=1, errors=8); the result lacks the new fields, prepare rejects the decision kind as an unknown attestation kind, and the single-use scan finds no persisted list; no import or fixture error; the six existing authorization tests still pass
  notes: tdd: test amended - test_inspect_reports_an_empty_list_without_a_retroactive_binding - the fixture rewrote the state without the composite but left the plan listing it, so the helper rightly blocked on an unreviewed plan scope; the fixture now rewrites the plan too and asserts ready; the empty-list assertion is unchanged (commit be0150a2); one test was also renamed before RED was recorded
  notes: implementation - the composite checks return the rows of authorized retroactive bindings; the result lists composite, decision and digest; the journal persists composite, decision, digest, provenance, revision, project root and task name in a dedicated list; the decision kind is skipped by the attestation acceptance without weakening other kinds; the not re-verified limitation is added; the archive validation needed no change because it ignores unknown optional fields
  notes: tdd: green output - Docker runs: check-phase-finalize 179 OK, check-finalization-workflow 95 OK, check-finalization-safety 28 OK, check-delivery-closure 9 OK; check-knowledge-inventory fails identically without this change because of the untracked finalization context directory in the working copy
  notes: validator-runtime pins drift because the evidence and finalization script digests changed and are re-pinned once by a later leaf
  notes: validation DONE - criteria met; no critical or important findings; optional findings: the journal list overrides a fresher assessed list in the response, the persisted task name and project root are provenance only, non-object rows in a journal list are tolerated, and the single-use refusal has no end-to-end test through a second task (verified manually in Docker); verification: review T-03c check none — unavailable
  commits: 41aa35cf1b212f90256b86415b2b8870b150532b, be0150a29024c1ba8f64230fe2150d628f1771d0, 5d6ca640f839b3d34003a5468e52025b3e6672e9, 211fccd17a3e72eed913b31af40d6de9bebca5ff, 9d86059c6787e17008c9db927123e7d8b744a4b0
  pr: https://github.com/AlekseiChirkov/orchestrail/pull/351

T-03d | Archive audit binding | atomic-tests: green | atomic-execution: complete | atomic-validation: complete
  last_action: pav-close done - validation DONE on HEAD 56966e35; 185, 95, 28 and 9 tests green in Docker; adversarial fixtures found no acceptance path for forged, mismatching, reused or invalid journals; the persisted path trusts journal bytes consistent with the existing attested model
  working_dir: .
  base_commit: 9d86059c6787e17008c9db927123e7d8b744a4b0
  base_branch: feat/retroactive-binding-journal-fields
  branch: feat/retroactive-binding-archive-audit
  target_files: scripts/finalization_evidence.py, scripts/check-phase-finalize.py
  blocker: none
  notes:
  notes: tdd: integration - 6 tests, AC coverage 2/2; each test opens with a positive control so none passes vacuously
  notes: tdd: red digest - archive acceptance -> test_the_archive_audit_accepts_a_moved_task_with_its_persisted_decision, test_the_archive_audit_accepts_a_finalized_task_with_its_persisted_decision, test_the_archive_audit_finds_the_decision_among_several_journals; refusal -> test_the_archive_audit_refuses_a_binding_without_a_journal, test_the_archive_audit_refuses_every_mismatching_persisted_decision, test_the_archive_audit_ignores_a_journal_naming_another_task
  notes: tdd: red output - Docker run of check-phase-finalize.py: Ran 185 tests, FAILED (failures=6), exactly the new tests; each fails because the audit path has no evidence argument and no journal lookup and refuses a matching persisted decision as not authorized; no import or fixture error
  notes: tdd: green output - Docker runs: check-phase-finalize 185 OK, check-finalization-workflow 95 OK, check-finalization-safety 28 OK, check-delivery-closure 9 OK
  notes: tdd: test amended - test_the_archive_audit_finds_the_decision_among_several_journals - the fixture second journal kept the first task authorization path so journal validation correctly refused it; the fixture was given its matching authorization, assertions unchanged (commit 1f8b7f92); validator-runtime pins drift and are re-pinned once by a later leaf
  notes: validation DONE - criteria met; no critical or important findings; optional findings: the raw integration note match for the historical archive shortcut is redundant and ignores the fenced example convention, the fail-closed branches of the persisted lookup are untested although verified manually, a planted journal needs no snapshot or finalized status (same attested trust model); verification: review T-03d check none — unavailable
  commits: 8a40301f6c3526d592d9b7864ce421a330f32030, 1f8b7f92b2e062383358bd90800e45bafd170de0, efc2086f3a535535f64ed584a863ebc112b133a5, 56966e354a2316b719120ba831f5e17cc4883cdb, d810aa04e2df4ae82d0392b5881d10e2a743c62f, b0764642a51d524be6bdee694a4c9c2e3c18b0fb
  pr: https://github.com/AlekseiChirkov/orchestrail/pull/352

[composite] T-04 | Workflow and policy text | rollup: done | integration-validation: complete
  children: T-04a, T-04b, T-04c
  blocker: none
  notes: Type 2: S2=3, S5=3; three documents with separate readers
  notes: integration validation passed - the criterion kinds section, the retroactive binding section and the policy section agree on commands, field names, eligibility, the three refusal reasons and the trust limitation, and every statement matches the evidence and finalization scripts; Docker: check-finalization-workflow 101 OK, check-finalization-safety 28 OK, the instruction lint reports no finding, the instruction suite shows only the known oracle pin drift failure; optional only: the policy and the two workflow sections do not cross-reference each other, the suffix-less sentence is not scoped to composites with a branch, the policy does not repeat the not re-verified limitation, and the composite validation guard treats a suffixed retroactive note as stale which is conservative
  notes: verification: integration T-04 subject_digest=sha256:7af992aeeda0422bab2754127a9b5bb1846fc84e290246314f2d5d05a0816656 active_children=T-04a,T-04b,T-04c
  notes: verification: review T-04 integration none — unavailable

T-04a | Composite validation kinds | atomic-tests: green | atomic-execution: complete | atomic-validation: complete
  last_action: pav-close done - validation DONE on HEAD 69d505bd; 4 anchor tests green, TDD audit intact, lint exit 0, one known pin-drift failure in the full suite
  working_dir: .
  base_commit: b0764642a51d524be6bdee694a4c9c2e3c18b0fb
  base_branch: feat/retroactive-binding-archive-audit
  branch: feat/composite-validation-criterion-kinds
  target_files: workflows/composite-validation.md, scripts/check-lint-instructions.py
  blocker: none
  notes:
  notes: tdd: contract - 4 tests, AC coverage 2/2
  notes: tdd: red digest - section and verification wording -> test_criterion_kinds_section_exists_once_after_the_guard, test_criterion_kinds_state_revision_and_record_verification, test_criterion_kinds_do_not_restate_the_definition; guard wording -> test_guard_reports_a_matching_binding_as_current
  notes: tdd: red output - Docker run of CompositeValidationKindsAnchorTests: Ran 4 tests, FAILED (failures=9); the criterion kinds section and the guard phrases are absent, not an import error; the no-restate test gained a non-empty-body assertion before RED because it passed vacuously against the missing section
  notes: tdd: green output - CompositeValidationKindsAnchorTests 4 of 4 pass; the instruction lint reports no finding after a retained names row was added for the fixture line introduced by an earlier leaf; check-finalization-workflow 95 OK; the full instruction suite has one failure from the validator-runtime pin drift that a later step re-pins once
  notes: note: the stale name finding of the archive audit fixture line was fixed by the orchestrator in a separate commit (b5088bd9) by recording the retained literal, as done for the delivery closure fixture
  notes: validation DONE - criteria met by workflow text and tests; the criterion kinds section cross-references the coding principles without restating it; the guard reports a matching binding as current and needs explicit owner confirmation to re-run; the retained names row is correct and minimal; optional: step 1 lacks a pinned and measured exemption clause, the cross-reference lacks the path prefix, a cosmetic line wrap; verification: review T-04a check none — unavailable
  commits: aaf7feaa01dc1bc926450c347926341df585beb4, 48ee573bc05d7fcc66dc42d7a7ca4ebde7a241ab, b5088bd9da2bf21f243bd83c24bf43ba060b0026, 69d505bd4050ce490aa930b876d6f78eff97ba18, 15121167a67e99448ee62f0f8b2fa84ca99e1b42
  pr: https://github.com/AlekseiChirkov/orchestrail/pull/353

T-04b | Finalization retroactive prompt | atomic-tests: green | atomic-execution: complete | atomic-validation: complete
  last_action: pav-close done - validation DONE on HEAD 9ab204af; 101 workflow tests and lint green, only the known oracle pin drift failure remains; both important findings fixed test-first; TDD audit intact
  working_dir: .
  base_commit: 15121167a67e99448ee62f0f8b2fa84ca99e1b42
  base_branch: feat/composite-validation-criterion-kinds
  branch: feat/finalization-retroactive-binding-prompt
  target_files: workflows/finalization.md, scripts/check-finalization-workflow.py
  blocker: none
  notes:
  notes: tdd: contract - 3 tests, AC coverage 1/1
  notes: tdd: red digest - prompt content and explicit yes -> test_retroactive_binding_section_names_prompt_content_and_requires_explicit_yes, test_execution_steps_reference_the_retroactive_binding_section; edge -> test_retroactive_binding_heading_is_required_by_the_checker
  notes: tdd: red output - Docker run of the three named tests of check-finalization-workflow.py: Ran 3 tests, FAILED (failures=3); the workflow has no retroactive binding section and the execution steps do not reference it; no import or collection error
  notes: tdd: green output - Docker runs: check-finalization-workflow 98 OK, the instruction lint reports no finding, the full instruction suite has the one known oracle pin drift failure identical to the baseline
  notes: note: the section carries no bold stop marker because the protected line inventory pins those lines; the invocation ends instead
  notes: validation NEEDS WORK (first pass on HEAD a30d4a44) - the criterion was met; two important accuracy findings: the decision row omitted its kind and its placement in the attestations array, and the compute step named the helper without the evidence reader script and the state path argument; optional findings folded in
  notes: tdd: contract - 3 tests added after the validator findings (new tests, none amended): test_retroactive_binding_names_the_exact_reader_command_and_evidence_placement, test_retroactive_binding_states_commit_choice_and_random_id_mechanism, test_retroactive_binding_section_carries_no_bold_stop_marker (guard, green on arrival); red output - two of the three failed because the command form and the commit choice text were absent from the section (commit bb9c8e47); fix commit 75d46abd; green output - check-finalization-workflow 101 OK, the instruction lint clean, the one known oracle pin drift failure
  notes: validation DONE (second pass) - the criterion is met; the reader command, the decision row kind in the attestations and the note form were verified against the evidence script; verification: review T-04b check none — unavailable
  commits: 55bb7fb761a6377bbf5f41bd6bc486795b5c3e42, 897a63e425a52951e1fa7ae4fc71dda21a2eedb9, a30d4a44468fb0916fa7802240f36d5852239e40, bb9c8e47270d5ffa0923b41862a00c74007c92c3, 75d46abd6ac99157a8654dcf103a952a24c3716f, 9ab204af82b05cc61549a63335efc39489e4f877, 408331b383322c45a89dea8cd2d35ec93184429f
  pr: https://github.com/AlekseiChirkov/orchestrail/pull/354

T-04c | Policy section | atomic-tests: green | atomic-execution: complete | atomic-validation: complete
  last_action: pav-close done - validation DONE on HEAD bd33eb20; six policy anchor tests green, TDD audit intact, lint clean, one known pin drift failure in the full suite; the policy text matches the evidence and finalization scripts
  working_dir: .
  base_commit: 408331b383322c45a89dea8cd2d35ec93184429f
  base_branch: feat/finalization-retroactive-binding-prompt
  branch: feat/delivery-bound-evidence-policy
  target_files: rules/contract-git-finalization.md, scripts/check-lint-instructions.py
  blocker: none
  notes:
  notes: tdd: contract - 6 tests, AC coverage 1/1
  notes: tdd: red digest - anchor and failure reasons -> test_policy_heading_exists_once, test_policy_names_the_three_failure_reasons; policy content -> test_policy_accepts_recorded_revision_and_never_reruns_criteria, test_policy_defines_the_decision_row_and_single_use, test_policy_states_eligibility_native_exclusion_and_archive_audit; edge -> test_policy_leaves_the_deletion_rules_untouched
  notes: tdd: red output - Docker run of DeliveryBoundEvidencePolicyAnchorTests: Ran 6 tests, FAILED (failures=25); the policy section is missing so every anchor assertion fails on an empty body; no import or collection error
  notes: tdd: green output - the six anchor tests pass inside the instruction suite (128 tests, only the known oracle pin drift failure); the instruction lint reports no finding; check-finalization-workflow 101 OK; check-finalization-safety 28 OK
  notes: note: the first draft exceeded the rule size limit and tripped the staged parity checks, so the section was shortened and no pin moved; no reader pointer was added in this leaf, readers of the earlier text leaves can cite the new section
  notes: validation DONE - criterion met; the policy statements were verified against the evidence and finalization scripts; minor findings: the suffix-less sentence should be scoped to composites with a branch, the not re-verified limitation is not mentioned, the eligibility condition of no binding is a workflow gate; verification: review T-04c check none — unavailable
  commits: 820c2e3f54e23c628a5380a2454dd7016d17e330, 96d38a02c4fdcab57fdba7956add35d1764ad40b, bd33eb20b31367e7832ded89fe9fa02e7b73913f, 6605c28f73f7a2b3586fb9e3ce522cb47ef5e4ef, 350f75207d20f5bb701dbecf19abcfd78096e934
  pr: https://github.com/AlekseiChirkov/orchestrail/pull/355

T-05 | Records | atomic-tests: green | atomic-execution: complete | atomic-validation: complete
  last_action: pav-close done - validation DONE (second pass) on HEAD 42bde2f0; three anchor tests green, TDD audit intact, records verified against the code and the policy text after the accuracy corrections, lint clean, one known oracle pin drift failure
  working_dir: .
  base_commit: 350f75207d20f5bb701dbecf19abcfd78096e934
  base_branch: feat/delivery-bound-evidence-policy
  branch: feat/delivery-bound-evidence-records
  target_files: .ai/adr/index.md, .ai/memory/architecture.md, .ai/specs/README.md, docs/USAGE.md
  blocker: none
  notes:
  notes: tdd: contract - 3 tests, AC coverage 2/2 (2 RED, 1 characterization pin already green)
  notes: tdd: red digest - decision record index row -> test_adr_index_holds_a_delivery_bound_row (pin, passes); records -> test_architecture_memory_describes_the_delivered_contract, test_specification_index_row_is_no_longer_marked_not_started
  notes: tdd: red output - Docker run of DeliveryBoundRecordsAnchorTests: Ran 3 tests, FAILED (failures=4) from the two failing tests (the architecture test has three missing anchors plus a stale planned paragraph); the decision record index row pin passes against the provisional record written at design time
  notes: tdd: green output - DeliveryBoundRecordsAnchorTests 3 of 3 pass; the instruction suite has one known oracle pin drift failure; the instruction lint is clean; the knowledge inventory ledger failure comes only from the untracked finalization context directory in the working copy
  notes: note: docs usage and pipeline readers were reviewed and need no change; the architecture text avoids naming the finalization rule because the migration audit table lists its consumers, and avoids the retired name flagged by the lint
  notes: validation NEEDS WORK (first pass on HEAD fd893b67) - the criteria were met by tests; three important accuracy findings in the records: the single use was described as no reuse across journals while the code refuses only another task journal and lets the same task repeat it, the composite revision option was described as binding while it only prints the binding and authorization checks the commit, and the eligibility wording was undefined and incomplete; optional: the lint component row lacked the criterion check
  notes: tdd: exempt - accuracy correction of prose records after validation (commit ede31e74); the contract level is covered by the existing anchor tests and unit, integration and smoke levels are inapplicable to prose accuracy; green output - the anchor tests pass, the instruction suite shows only the known oracle pin drift failure, the instruction lint reports no finding
  notes: validation DONE (second pass on HEAD 42bde2f0) - criteria met; the corrected records match the helper, the coordinator and the policy text; inventory counts verified (42 workflows, 76 rules, 18 shell files, 106 Python files); the knowledge inventory passes on a clean clone; optional: the specification index status wording is new vocabulary and was kept; verification: review T-05 check none — unavailable
  commits: 1efef954bcd2febe89e0966062b269f0b8fc6978, f9edcfb54179862a623a128ce9e8743608914b4b, fd893b678dbde9ca80a8fc34f11f8334c4a90729, ede31e748ec03e81d12c6245bc66adb8536c4104, 42bde2f031def62c28487c2d66ef9bff4520357b, f2a664711aa3e89963ff04fa415ab30de805978d
  pr: https://github.com/AlekseiChirkov/orchestrail/pull/356

T-06 | Coverage baseline | atomic-tests: green | atomic-execution: complete | atomic-validation: complete
  last_action: validated: DONE
  working_dir: .
  base_commit: f2a664711aa3e89963ff04fa415ab30de805978d
  base_branch: feat/delivery-bound-evidence-records
  branch: feat/coverage-baseline-delivery-bound-evidence
  target_files: scripts/test-coverage-baseline.json
  blocker: none
  notes:
  notes: tdd: smoke — runner coverage comparison is the test; data file has no failing assertion, starting evidence is 199 executed identities absent from the committed baseline
  notes: tdd: red digest — AC-12 compare of committed baseline vs report exits 0 (new identities are not a violation until recorded); degraded image first showed 1 environment skip and 6 refused pass-to-skip losses
  notes: tdd: red output — sequential full run on capable container: 33 passed, 0 not passed, 0 coverage violations
  notes: tdd: green output — write-baseline with previous accepted; compare exit 0; 3479 runtime identities (3472 pass, 7 skip), 199 added, 16 approved retirements dropped; environment: git 2.45+, en_US.UTF-8, unshare --user --net, systemd user bus, non-root, pytest in a venv
  notes: validator DONE: only the baseline changed, 199 added and 16 approved retirements removed, no lost passes, compare clean; two new platform-conditional skips recorded from the Linux run; verification: review T-06 check none — unavailable
  commits: d223d1b36c0fc9ec2aec0949fdc97b84eeed1f63, 86c9f8e9b20998e56f28bb31a3782833a90b04c6, c96dca51779922d352efb81864ae16b85303737b, a0baea34e495e71ab087d2b22dfa6722bfddc951, 206956e94a1fd0b26736bd77ab0a7a5cbc004629, 11659476a807ea25a5fd387675cfb02fe0e68535, 9c3288f350a5c1670f907b4cffd6f1501ed51000, 11197e0cbe45f71292fb5b4ce99dc1c8b030b133, 825a4b8ab50c4d997023c53b7ab274d5e4893749
  pr: https://github.com/AlekseiChirkov/orchestrail/pull/358


## Model Selection
selection: complete
provider: anthropic (Claude Code session; workers spawned through the sub-agent tool)
catalog: absent (`~/.config/orchestrail/model-catalog.md`); no refresh authorized
source root: the Orchestrail checkout named by the delivery caller (`ORCHESTRAIL_HOME` was unset in this session)
fallback: owner configuration `~/.config/orchestrail/model-fallback.json`: default `anthropic/claude-opus-5-5`, effort `high`
support: unknown — exact identities, context windows and tool bounds of the worker tool not observed in this session
economics: no qualified comparable-task cost evidence; `cost_comparisons` empty
actual execution identity and effort: unobserved
note: no model override is requested at spawn unless eligibility is independently established; composite rows stay blank
- T-01a | model: `claude-opus-5-5` | confidence: preliminary | floor 3, no hard category | scores C3 A2 V3 R3 Ver4 Crit2 RW2 | reasoning: `high` (owner-configured fallback effort; support unverified) | actual: unknown
  description_sha256: cb45f126374132d59642db543141c44bebb26238c9428c5b8b2eeab3098c3c7a
  plan_row_sha256: 550b1ac45ae69cfe2af66ebf83a23be4eb694a80155506ce956f7e29ba9fd0ae
- T-01b | model: `claude-opus-5-5` | confidence: preliminary | floor 2, no hard category | scores C2 A2 V3 R2 Ver4 Crit2 RW1 | reasoning: `high` (owner-configured fallback effort; support unverified) | actual: unknown
  description_sha256: b194efad1f88d6adbe32812a70c463a1545cc36fee51395040ee13a289d2a4f1
  plan_row_sha256: c28b2d71949201ad66744b45a049605d8ccd7540f7202c73a1aee2a37092cc3d
- T-02a | model: `claude-opus-5-5` | confidence: preliminary | floor 5, hard: core-invariant | scores C4 A2 V3 R4 Ver3 Crit4 RW3 | reasoning: `high` (owner-configured fallback effort; support unverified) | actual: unknown
  description_sha256: a1e17e81e092f68cf1efaea3f93194da151d5c69ee3ed22573f1295af13100b3
  plan_row_sha256: 5394167861a9d0208505247e5cc19b8e9d87f372cd743b67178d8084485cfd25
- T-02b | model: `claude-opus-5-5` | confidence: preliminary | floor 2, no hard category | scores C2 A1 V2 R2 Ver4 Crit3 RW1 | reasoning: `high` (owner-configured fallback effort; support unverified) | actual: unknown
  description_sha256: ddf238de2cd335b977606f591949b908fde01fec0ef4f822475f2b7298083e5e
  plan_row_sha256: d0111e1ad64fc44117f1f800812e045dc67e86e23215ee4a627b7d00895959a5
- T-03a | model: `claude-opus-5-5` | confidence: preliminary | floor 5, hard: security | scores C4 A3 V3 R5 Ver3 Crit5 RW3 | reasoning: `high` (owner-configured fallback effort; support unverified) | actual: unknown
  description_sha256: 142a58822aa5983ae3367d70e0dc32a1aa74fafe2d09d747b9ca9393d7131c0e
  plan_row_sha256: 73210af7f1d6eaf1b4da0f253481e01f9aa4b4dbc1bd71b259829eeb347d5801
- T-03b | model: `claude-opus-5-5` | confidence: preliminary | floor 5, hard: security | scores C4 A3 V3 R4 Ver3 Crit4 RW3 | reasoning: `high` (owner-configured fallback effort; support unverified) | actual: unknown
  description_sha256: b7b038fc3ad9fbb2738a300b6e4b3e87178e1b94c10a38354deec85cc678c0f1
  plan_row_sha256: 58fe5d1215563077eab14531284d9799edd478c63cffdfbd0b4f57cbbb3e0dfe
- T-03c | model: `claude-opus-5-5` | confidence: preliminary | floor 3, no hard category | scores C3 A2 V3 R3 Ver4 Crit3 RW2 | reasoning: `high` (owner-configured fallback effort; support unverified) | actual: unknown
  description_sha256: f972b2852fb2031124865213ea7ecfccab7c5fde7d72535ad421d63a373c3e35
  plan_row_sha256: e91b6a434681300958bd999873ec3f2753d1924f9df2a68e634b83a968360464
- T-03d | model: `claude-opus-5-5` | confidence: preliminary | floor 3, no hard category | scores C3 A2 V3 R3 Ver4 Crit3 RW2 | reasoning: `high` (owner-configured fallback effort; support unverified) | actual: unknown
  description_sha256: 7aa34c8c6ee5005d7ebb2cb48f4b86f3a8402f2433ef4a77f8e61ed0103f8e7a
  plan_row_sha256: 7287c60abd943ea02d4a61b666cfd60e8dc0da4cb1ee0618f9465d9a3f07dc36
- T-04a | model: `claude-opus-5-5` | confidence: preliminary | floor 2, no hard category | scores C2 A2 V2 R2 Ver4 Crit2 RW1 | reasoning: `high` (owner-configured fallback effort; support unverified) | actual: unknown
  description_sha256: 510d04d9b19566a1461ba64dcdc46dd7fc1648fa630b7a14d6a0072fcd8508cc
  plan_row_sha256: 44b287d461f0772ca03e8fad380ef330de0f1b6644ea62e787939295ce4d3d93
- T-04b | model: `claude-opus-5-5` | confidence: preliminary | floor 2, no hard category | scores C2 A2 V2 R2 Ver4 Crit3 RW1 | reasoning: `high` (owner-configured fallback effort; support unverified) | actual: unknown
  description_sha256: de1ead536eb12a4ada9102d01e26de5afdb025bce53de7a9d330d21531403e60
  plan_row_sha256: b521f24b4d731a351aa36be264178d6640ef1631c9e00067f2fefc4d7b87d3ea
- T-04c | model: `claude-opus-5-5` | confidence: preliminary | floor 2, no hard category | scores C2 A2 V2 R2 Ver4 Crit3 RW1 | reasoning: `high` (owner-configured fallback effort; support unverified) | actual: unknown
  description_sha256: 85365c580d2aad0f30d747831a1af387b8d933b1f235c7a1f37c6da5d07c3c31
  plan_row_sha256: f7eaae92883203942ad6d89acd39ce1ee05d946ad5bc694f39a439a12e678769
- T-05 | model: `claude-opus-5-5` | confidence: preliminary | floor 2, no hard category | scores C2 A1 V3 R2 Ver4 Crit2 RW1 | reasoning: `high` (owner-configured fallback effort; support unverified) | actual: unknown
  description_sha256: 7afed782bd3bbde80c97c0a78b333f8c3f0669add8c29c482fc0e8c9686d93f3
  plan_row_sha256: f1ca9c3e81f0afc7aa25f723ba5fc066d44566527f9c2cf34f3641f2b6fbe2b9
- T-06 | model: `claude-opus-5-5` | confidence: preliminary | floor 2, no hard category | scores C2 A1 V2 R2 Ver3 Crit2 RW1 | reasoning: `high` (owner-configured fallback effort; support unverified) | actual: unknown
  description_sha256: 4dd958ff7b489e8ab50aac1dc6b078bbcd44f2dcc2378348a4bace06acf2b673
  plan_row_sha256: b47feacbb9e577b57ed5ac0d7ed60ceca90a161b6e83c0e40af7c218bcf7e3d7

## Solution Design

### Variants

→ archived to state-archive.md

### Decision
Variant A. The recorded verdict is bound to a recorded revision; criteria are authored as invariants or explicitly marked pinned or measured; the owner decision is a dedicated evidence row persisted in the journal list `retroactive_bindings` (composite id, decision id, digest, provenance, plus project root, task name and revision so later commands and the archive audit resolve it without re-supplied evidence). The check lives in `scripts/lint-instructions.py` with tests in the standalone instruction suite, not in the frozen contract validator. The decomposition is six top-level subtasks, four of them composites, executed strictly in order.
adr: provisional — see `.ai/adr/0048-task-036-delivery-bound-acceptance-evidence.md`

### Scope
#### In
- Authoring rule with three criterion kinds, marker syntax, and the creation-time instruction check over the specification template and specifications numbered 036 or higher.
- Binding acceptance by recorded revision for revision-bound composites, with distinct stale and not-authorized reasons.
- Retroactive binding for recorded-repository composites with a recorded complete verdict, including owner decision validation, single use, review-marker rejection, owner-named commit for branchless composites, the `--composite-revision` option, result and journal fields, trust limitation and archive audit.
- Workflow, policy, template and principle text; an ADR, architecture memory, specification index and the coverage baseline.
#### Out
- Closing task 029 and any edit of existing specifications, task descriptions or archived records.
- Native-mode tasks, leaf review evidence and contract-check evidence, re-verification of measured criteria, the validator's frozen inventory, git-rails hook behaviour and deletion rules.

### Rejected

→ archived to state-archive.md

### Off-limits
- The helper starts no process other than `git` and executes no acceptance criterion at finalization.
- `scripts/validate-contracts.sh` inventory, `scripts/test-set.json` and the existing finalization test expectations are not changed or weakened.
- Native-mode tasks never receive a retroactive binding.
- No existing specification, task description or archived record is edited, and `.ai/tasks/todo/task-029-*`, `.ai/context/finalization/` and `.claude/` are untouched.
- Git-rails hook behaviour and branch and pull-request deletion rules are unchanged.

### Invariants
- Every binding written in the current format keeps its meaning, including a suffix-less binding of a branchless composite compared by strict equality with the subject computed from the current checkout.
- A retroactive binding is accepted only with a matching single-use owner decision, no review marker anywhere in the state, a latest integration-validation note that begins `integration validation passed`, and a recorded-repository task; every other case blocks with `retroactive binding is not authorized`.
- The subject of a revision-bound composite is a pure function of its recorded revision and selected paths, independent of later integration-branch commits.
- A retroactive binding is always visible as a note with a provenance suffix and is reported with a trust limitation stating that its verdict was not re-verified.
- The snapshot check scans only `templates/spec.md` and specifications numbered 036 or higher, and never task descriptions or completed specifications.
- Every contract change starts with a failing check, then the canonical definition, then every reader, then the record.

### Acceptance Criteria
- A revision-bound composite whose last binding equals the subject computed from its recorded revision is accepted without executing any criterion, and the same digest results after the integration branch advances.
- A last binding whose stripped part differs from the computed subject blocks with `composite-incomplete` and the stale reason.
- The instruction lint fails an unmarked snapshot pattern or a malformed criterion marker in an in-scope specification and passes marked text and out-of-scope files.
- A retroactive binding with a valid owner decision is accepted, listed in `retroactive_bindings`, recorded in the journal with composite id, decision id, digest and provenance, and accompanied by the not-re-verified trust limitation.
- Every defect of the owner decision or of the composite's eligibility blocks with `retroactive binding is not authorized`.
- A branchless composite binds only at an owner-named full commit reachable from the integration branch and descending from the recorded base, and `--composite-revision` prints the same digest the helper computes.
- A task moved to the completed location with a retroactive binding passes the archive audit under the same rules.
- The required anchors exist in the principles, workflows, policy rule, readiness gate, decomposition guidance and ADR index, and the runner's coverage comparison reports no violation.

### Autonomous Decision
| Variant | Simplicity | Reversibility | Codebase fit | Testability | Blast radius | Total |
|---|---|---|---|---|---|---|
| Variant A | 3 | 4 | 4 | 5 | 3 | 19 |
| Variant B | 3 | 3 | 3 | 3 | 2 | 14 |
| Variant C | 2 | 3 | 2 | 1 | 2 | 10 |

**Winner:** Variant A — it satisfies the specification's fail-closed and no-execution targets, fits the existing journal and evidence conventions, and keeps every new rule directly testable with fixture repositories.
**Anti-overengineering check:** passed — the one new structure (journal list `retroactive_bindings`) solves the current, concrete problem that the per-kind attestation dict cannot hold several single-use decisions without `source_tips`.
**Evidence:** `.ai/principles/coding.md` (changing a contract; frozen validator inventory), `scripts/finalization_evidence.py` (`check_composite_bindings`, `composite_subject`), `scripts/phase-finalize.py` (`accept_attestations`, `response`, `prepare`), `scripts/finalization_archive.py` (journal scan), `scripts/scoped_verification_engine.py` (`selected_snapshot` revision support), specification decisions D-01 to D-03.

## Contract Check
contract-format: exact

### Invariants
| Invariant | Status |
|---|---|
| Every binding written in the current format keeps its meaning, including a suffix-less binding of a branchless composite compared by strict equality with the subject computed from the current checkout. | PASS: suffix-less bindings keep strict equality with the computed subject (`check_composite_bindings`, tests in `scripts/check-phase-finalize.py` for the legacy form) |
| A retroactive binding is accepted only with a matching single-use owner decision, no review marker anywhere in the state, a latest integration-validation note that begins `integration validation passed`, and a recorded-repository task; every other case blocks with `retroactive binding is not authorized`. | PASS: `retroactive_binding_authorized` requires the single-use decision row, no review marker, a latest note beginning `integration validation passed` and a recorded repository; every other case yields `Composite <id> retroactive binding is not authorized`; the exact refusals are pinned by tests |
| The subject of a revision-bound composite is a pure function of its recorded revision and selected paths, independent of later integration-branch commits. | PASS: `composite_subject(..., revision=)` computes the digest from the recorded revision and selected paths, so integration-branch commits do not change it (test for the unchanged digest after the branch advances) |
| A retroactive binding is always visible as a note with a provenance suffix and is reported with a trust limitation stating that its verdict was not re-verified. | PASS: the binding note carries ` provenance=retroactive decision=<id>` and the journal response adds the not-re-verified trust limitation (`scripts/phase-finalize.py`) |
| The snapshot check scans only `templates/spec.md` and specifications numbered 036 or higher, and never task descriptions or completed specifications. | PASS: `criterion_scope` in `scripts/lint-instructions.py` covers only `templates/spec.md` and specifications numbered 036 or higher; tests cover completed and task description paths as out of scope |
| Every contract change starts with a failing check, then the canonical definition, then every reader, then the record. | PASS: every leaf recorded a RED observation (or a justified smoke exception for the data-file leaf) before implementation, then the record and reader updates |

### Acceptance Criteria
| Criterion | Status |
|---|---|
| A revision-bound composite whose last binding equals the subject computed from its recorded revision is accepted without executing any criterion, and the same digest results after the integration branch advances. | PASS: tests for a revision-bound composite accepted with an unchanged digest after the integration branch advances (AC-01, AC-20); no criterion is executed |
| A last binding whose stripped part differs from the computed subject blocks with `composite-incomplete` and the stale reason. | PASS: stale-binding test blocks with `composite-incomplete` and `integration evidence is stale` (AC-02) |
| The instruction lint fails an unmarked snapshot pattern or a malformed criterion marker in an in-scope specification and passes marked text and out-of-scope files. | PASS: `scripts/check-lint-instructions.py` criterion-scanner tests fail unmarked snapshots and malformed markers and pass marked and out-of-scope text (131 OK in the container) |
| A retroactive binding with a valid owner decision is accepted, listed in `retroactive_bindings`, recorded in the journal with composite id, decision id, digest and provenance, and accompanied by the not-re-verified trust limitation. | PASS: journal tests show `retroactive_bindings` rows with composite id, decision id, digest and provenance plus the trust limitation (AC-13, AC-14) |
| Every defect of the owner decision or of the composite's eligibility blocks with `retroactive binding is not authorized`. | PASS: refusal tests for each decision or eligibility defect return `retroactive binding is not authorized` (AC-08..AC-10, AC-18) |
| A branchless composite binds only at an owner-named full commit reachable from the integration branch and descending from the recorded base, and `--composite-revision` prints the same digest the helper computes. | PASS: branchless revision tests (reachable, descends from base) and the `--composite-revision` equality test (AC-19) |
| A task moved to the completed location with a retroactive binding passes the archive audit under the same rules. | PASS: archive-audit tests accept a completed-location task with a persisted retroactive binding (AC-17) |
| The required anchors exist in the principles, workflows, policy rule, readiness gate, decomposition guidance and ADR index, and the runner's coverage comparison reports no violation. | PASS: anchors exist (coding principles `Acceptance criterion kinds`, composite-validation `Criterion kinds`, finalization `Retroactive binding`, git-finalization policy, spec template, spec-draft, decompose, ADR 0048 accepted in the index); `--compare-coverage` of the refreshed baseline reports no violation |

### Off-limits
| Constraint | Status |
|---|---|
| The helper starts no process other than `git` and executes no acceptance criterion at finalization. | PASS: `scripts/finalization_evidence.py` spawns only `git` through its `run`/`git` wrappers and no criterion is executed at finalization; independent validator scan found no other subprocess |
| `scripts/validate-contracts.sh` inventory, `scripts/test-set.json` and the existing finalization test expectations are not changed or weakened. | PASS: `git diff main...HEAD` shows no change to `scripts/validate-contracts.sh` or `scripts/test-set.json`; existing finalization tests keep their expectations (check-phase-finalize 185 OK) |
| Native-mode tasks never receive a retroactive binding. | PASS: `check_composite_bindings` rejects native mode before any other check (fail-closed test in `scripts/check-phase-finalize.py`) |
| No existing specification, task description or archived record is edited, and `.ai/tasks/todo/task-029-*`, `.ai/context/finalization/` and `.claude/` are untouched. | PASS: the diff holds no edit of a task description, archived record, `.ai/tasks/todo/task-029-*`, `.ai/context/finalization/` or `.claude/`; existing specification rows are only extended in the index |
| Git-rails hook behaviour and branch and pull-request deletion rules are unchanged. | PASS: no change to `hooks/` or the git-rails rules; branch and pull-request deletion rules untouched (diff stat) |

## Code Review

### Findings
1. `.ai/adr/0048-task-036-delivery-bound-acceptance-evidence.md` Verification — stated that an oracle pin drift remained to be re-pinned although the pins were refreshed. Severity: important (record accuracy).
2. `.ai/memory/state.md` — the task row still read planned only. Severity: optional.
3. `scripts/phase-finalize.py` `bind()` does not refresh `retroactive_bindings` on an existing journal. Severity: optional (benign: the flow reaches `prepare` before any journal exists).
4. Single use is enforced against journals only, so two tasks inspecting one decision before either runs `prepare` both pass until the second `prepare` is refused. Severity: optional.
5. A few refusals have no pinning test and a non-object `--evidence` argument raises instead of refusing. Severity: optional.

### Summary
0 critical, 1 important, 4 optional (independent task-level validator, 2026-12-15, tip a0baea34). Every requirement and acceptance criterion is implemented and covered; invariants and off-limits hold; no forgery path was found in the retroactive binding within the trust model of the specification (unauthenticated evidence rows, as for every attestation). The five failing checks of the full contract validator are identical on main and on the delivery tip.

## Issue List
Split applied automatically under the delivery override: no approval of a code change was needed; record fixes were applied in validation finalization.

### Approved
None

### Deferred
1. ADR Verification statement on the oracle pin (important) — status: resolved in validation finalization (Verification rewritten, record promoted to Accepted).
2. Task row in the current-state memory (optional) — status: resolved in validation finalization.
3. `bind()` does not refresh `retroactive_bindings` on an existing journal (optional) — status: resolved as a documented limitation in the ADR consequences; revisit if a flow reaches `bind` first.
4. Single use enforced against journals only (optional) — status: resolved as a documented limitation in the ADR consequences.
5. Missing pinning tests for a few refusals and a raising non-object `--evidence` (optional) — status: deferred; revisit at the next change to the evidence reader.

## Fix-Tasks

fixes-created: complete
fixes-count: 0
Created: none

## Final Verification
verification-record: {"observed_at":"2026-12-15T20:20:00+06:00","provenance":"Orchestrator-run suites in a throwaway Linux container on a clean clone of the delivery tip; an independent task-level validator ran the instruction and finalization suites on the previous tip","coverage":"instruction lint suite, finalization coordinator, finalization workflow, finalization safety, delivery closure and validator oracle suites on the delivery tip; the refreshed coverage baseline compared clean against the full sequential report; the complete contract validator shows the same five failing checks on main and on the tip, so it is not recorded as a passing command","source_tips":{".":"9c3288f350a5c1670f907b4cffd6f1501ed51000"},"commands":[{"argv":["python3","-B","scripts/check-lint-instructions.py","scripts/check-phase-finalize.py","scripts/check-finalization-workflow.py","scripts/check-finalization-safety.py","scripts/check-delivery-closure.py","tests/validator-runtime-oracle.py"],"exit_code":0,"stdout":"lint-instructions 131 OK; phase-finalize 185 OK; finalization-workflow 101 OK; finalization-safety 28 OK; delivery-closure 9 OK; validator-runtime-oracle 27 OK (each suite exit 0)","stderr":""}]}

## Improvement Proposals (T-01a)
### Do Now
None
### Do Later
- Authoring text: state that a measured marker needs a repository-relative path with a file extension.
- Add an automated smoke test that runs the lint over the real repository and asserts no criterion finding.
### Optional
None

## Improvement Proposals (T-01b)
### Do Now
None
### Do Later
- Update the readers of the acceptance-criteria contract in docs/PIPELINE.md and docs/USAGE.md to mention the criterion kinds.
### Optional
- Reword the first bullet of the criterion kinds section in the coding principles for parallel phrasing.

## Improvement Proposals (T-02a)
### Do Now
None
### Do Later
None
### Optional
- Extend the git-only subprocess test to also patch os.system and the os.exec and os.spawn families.

## Improvement Proposals (T-02b)
### Do Now
None
### Do Later
None
### Optional
- Tighten the absent-at-base assertion in the per-commit binding test to the observed outcome.

## Improvement Proposals (T-03a)
### Do Now
None
### Do Later
- The single-use scan reads only the journal list of retroactive bindings, so the journal leaf must persist the decision there or cover attestations too; harden the review marker predicate spelling together with the existing predicate; re-pin the validator-runtime digests once.
### Optional
- Pin the three untested refusals with tests; guard a non-object evidence argument; restrict the observation time to UTC offsets.

## Improvement Proposals (T-03b)
### Do Now
None
### Do Later
None
### Optional
- Add pinning tests for the implemented refusals that no test pins: blob, tree and tag ids, a missing recorded base or integration branch, the integration branch moved or deleted, a branch-bound composite carrying a revision, and a revision present in two repositories.

## Improvement Proposals (T-03c)
### Do Now
None
### Do Later
None
### Optional
- Add an end-to-end test of the single-use refusal through a second task.

## Improvement Proposals (T-03d)
### Do Now
None
### Do Later
- Replace the raw integration note match in the historical archive shortcut with a visible-lines match with a word boundary or remove it; add tests for the fail-closed branches of the persisted lookup (rows disagreeing, an invalid sibling journal, a decision reused by a second task, a duplicate composite row).
### Optional
- Harden the persisted path by requiring the journal task location to be under the completed tasks or its snapshot to exist and by validating the persisted row schema; make the persisted mode an explicit parameter instead of deriving it from missing evidence.

## Improvement Proposals (T-04a)
### Do Now
None
### Do Later
None
### Optional
- Add a one-clause pointer in step 1 that pinned and measured criteria follow the criterion kinds section; write the cross-reference with the principles path prefix; re-flow the hard line wrap.

## Improvement Proposals (T-04b)
### Do Now
None
### Do Later
- Put the decision row schema and the single-use rule into the canonical policy section, because the finalization script header does not document the row.
### Optional
- The heading removal test only exercises a fixture string and not the checker.

## Improvement Proposals (T-04c)
### Do Now
None
### Do Later
- Cite the policy from the finalization and composite validation workflow sections; scope the suffix-less sentence to composites with a branch; mention the not re-verified trust limitation.
### Optional
- Shorten the single-use sentence in the policy.

## Improvement Proposals (T-06)
### Do Now
None
### Do Later
None
### Optional
None

## Spec Sync
sync: complete
synced_at: 2026-12-17T17:43:28+06:00
deltas: 1 (implemented-differently: 1, not-implemented: 0, implemented-beyond: 0)
spec: .ai/specs/completed/036-delivery-bound-acceptance-evidence.md
