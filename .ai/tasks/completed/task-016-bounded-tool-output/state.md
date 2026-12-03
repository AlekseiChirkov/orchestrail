spec_path: .ai/specs/completed/016-bounded-tool-output.md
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
- Discovery ran in autonomous orchestrated mode in a dedicated worktree detached at `e732e29`; the parallel orchestrator-overhead delivery is not a prerequisite (spec 016 C-7 row 015).
- flow: full — gate: 1fail 2fail 3fail 4pass (more than three files; new invariants such as single execution and bounded previews; changed workflow and hook behaviour; no schema migration).
- The specification's "Implementation order" is a hint (Notes); seven leaves replace its five stages so that each leaf satisfies leaf health and one atomic cycle (plan.md → Decomposition Decisions) (source: `contract-subtask-decomposition → ## Decomposition Rules`).
- Criteria that need `read` or `verify` before those subcommands exist are split: earlier leaves assert the stored files and manifest directly, T-04 adds the read and verify assertions (source: spec C-8 "Every other AC is a RED case"; `contract-tdd-tests → ## RED — what counts`).
- T-01 accepts only `--parser auto|none` and selects no parser; T-03 adds the four parser identifiers (source: DM-5 independence; REQ-33 is the no-parser behaviour).
- AC-38 and the unchanged-decision events of AC-40 are pins added at the start of the hook leaf's implementation and observed on the unchanged hook; only decisions that change form the RED set (source: `contract-tdd-characterization → ### When it applies` item 3; `/atomic-execution-implement → ## Test Set Discipline (GREEN)` "Adding tests is allowed"; `contract-git-commits → ## Commits` two-commit minimum).
- The new rule is added to the two closed inventories of `scripts/check-lint-instructions.py` additively, recorded as a Description Amendment by the leaf (source: task-014 Description Amendments; REQ-55 limits only `scripts/validate-contracts.sh` and `tests/`).
- No provisional ADR is created during Discovery; the delivery leaf writes the Accepted ADR that REQ-57 requires with the C-9 content and the next free number at implementation time (source: shared-file discipline under `/spec-run`; task-014 precedent; `/validation-finalize → ## Instructions → ### ADR schema` trigger fires).
- Design basis is computed with this worktree's own `scripts/context-pack.sh`, because the configured `ORCHESTRAIL_HOME` checkout is used by a parallel session (source: Orchestrator instruction to work only inside the worktree).
- Model selection uses the parent-directed conservative path: session default for every leaf (see `## Model Selection`).

## Open Questions (batch)

None.

## Decomposition
- decomposition: complete
- subtasks: T-01, T-02, T-03, T-04, T-05, T-06, T-07

## Subtask Progress

T-01 | Capture a check once with a bounded preview | atomic-tests: green | atomic-execution: complete | atomic-validation: complete
  last_action: pav-close done — DONE: AC-01–AC-10 met; frozen suite 43/43 OK in 50 s (unchanged since b7585c6, red digest matches); bash -n lint OK; no critical or important findings; reviewed at 05b55a5
  target_files: scripts/capture-output.sh, scripts/capture-output.py, scripts/check-capture-output.py
  blocker: none
  notes: context-packet: implementer sha256:0d4721d9a19f484052dba3027ccb6f04d96bdb67cdc9e6184fc2c4c9cc2e8e68; context-packet: validator sha256:3370e979ea0929928ab1ae1082b1e972d6f343cf44571bc81399f70734db9ddd
         tdd: integration — 43 tests, AC coverage 10/10; contract level added for the CLI, manifest, preview and limits contracts
         tdd: red digest — AC-01 → test_sweep_empty_output, test_sweep_ascii_lines_on_both_streams, test_sweep_single_long_line_without_newline, test_sweep_multibyte_text, test_sweep_all_byte_values, test_sweep_malformed_text_and_controls; AC-02 → test_special_argument_words_reach_child_unchanged; AC-03 → test_store_location_and_modes_and_byte_accounting, test_disable_switch_values_refuse_or_capture; AC-04 → test_alternating_large_writes_on_both_pipes_are_exact; AC-05 → test_concurrent_runs_across_worktrees_publish_distinct_artifacts, test_git_environment_redirection_keeps_working_directory_store; AC-06 → test_outside_repository_refuses, test_symbolic_link_store_refuses_unchanged, test_read_only_common_directory_refuses; AC-07 → test_missing_program_is_launch_error_enoent, test_non_executable_program_is_launch_error_eacces, test_exit_codes_and_signal_map_to_helper_exit, test_successful_run_prints_only_preview; AC-08 → test_limits_prints_exact_json, test_default_limit_is_recorded, test_limit_minimum_and_malformed_values, test_missing_python_prints_launcher_line; AC-09 → test_malformed_text_whole_block_shows_expected_escapes, test_whole_layout_boundary_and_one_byte_more, test_stderr_shown_before_large_stdout, test_layout_budget_c_zero_and_one, test_binary_stream_shows_marker_only, test_binary_marker_at_minimum_limit, test_stderr_excerpts_precede_binary_marker, test_identical_runs_give_identical_previews; AC-10 → test_refusal_words_refuse_before_any_git_call, test_delimiter_joined_words_capture_normally, test_engine_imports_standard_library_only, test_engine_starts_processes_only_through_subprocess, test_json_keys_exclude_accounting_words, test_large_single_line_run_stays_below_memory_bound; edge → test_store_with_wrong_mode_or_type_refuses, test_option_grammar_refusals, test_purpose_and_explicit_parser_are_recorded, test_unknown_subcommand_is_usage, test_old_python_prints_launcher_line; seams → test_engine_exposes_replaceable_seams
         tdd: decision — the C=0 and C=1 budgets of AC-09 are unreachable through run (every limit of at least M leaves more body budget than the head and tail headers need), so that case calls the engine's layout_body(budget, stream_paths) directly
         tdd: decision confirmed — option A by the orchestrator: layout_body(budget, stream_paths) stays a pure engine function returning (layout, body_bytes, ranges); a later records keyword defaults to none; an internal test seam consistent with the replaceable-seam contract
         tdd: green — python3 -I scripts/check-capture-output.py: 43 tests OK in 47 s; frozen set intact (no amendment); runbook lint passed (shellcheck not installed); no diff under tests/ or scripts/validate-contracts.sh; full validator not run (delivery gate)
         impl: minimum_limit_bytes is 1037 on this host (longest named label launch-error:ENOTRECOVERABLE; fallback SIG<n>/E<n> labels use a 10-digit integer width); store_write returns the accepted byte count; write errors already stop storing per stream and report capture-partial, but the write-error, publish, internal-error, timeout, signal and preview-delivery fault paths remain for the fault-handling subtask
         architecture: delta proposed (orchestrator applies) — capture helper scripts entry
         validation: DONE at 05b55a5 — packet fresh (stable,contract); python3 -I scripts/check-capture-output.py 43 OK (2 conditional skips not triggered: non-root, Linux); test file byte-identical to b7585c6, 43 names equal the red digest, no added skip/xfail; runbook lint bash -n OK, shellcheck not installed (evidence gap); no diff under tests/, scripts/validate-contracts.sh, scripts/log-step.sh or hooks/; no pipeline identifiers or attribution in the three product files or commit messages (spec fixture labels F1/F3 in two suite docstrings noted as optional); manual probes: new process group, stdin /dev/null, caller umask inherited, unborn HEAD gives null, disable value OFF refuses
         validation: proposals — Do Later: none; Optional: 4 (staging descriptor leak on refusal path, diagnostic detail cap 200 bytes, F1/F3 docstring labels, layout_body docstring wording); full text returned to the orchestrator as the proposals delta
  branch: feat/bounded-capture-run
  base_branch: main
  base_commit: e732e29db8ba93dd0a090d4dfe2d46cd1186d823
  commits: 7f803aece437606e6c8dcdba9498a4e10bc39c30, b7585c6c60bcbe59ec41ace97ad650e2a7b3e385, 05b55a5febc1b65ac54b7c54b8129783b2f48569, 3d817bffc65c554d3558f0ba62e92bfeaf4ab070, da91043ca362de3277304f85a88c5d676fe32f00, 1088affd5e73e3ce75c575032135b90595b476ce
  pr: https://github.com/AlekseiChirkov/orchestrail/pull/213

T-02 | Keep capture outcomes truthful under interruption and failure | atomic-tests: green | atomic-execution: complete | atomic-validation: complete
  last_action: pav-close done — DONE: AC-01–AC-05 met; frozen suite 59/59 OK in 60 s (test file unchanged since 2951ca5, 16 new identities equal red digest plus 2 pins; 14 observed failing and 2 pins passing against the pre-change engine); bash -n lint OK; no critical or important findings; reviewed at 8d9a22c
  target_files: scripts/capture-output.py, scripts/check-capture-output.py
  blocker: none
  notes: context-packet: implementer sha256:a2cac2128a01b83fa617b7a50986ca99be5c86cd0daabc823efba03cdb4b50ed; context-packet: validator sha256:0b77d4161fff2973b421fe2e337856ef6bd6050b77e4e6f759523c57431679d0; context-receipt: implementer packet sha256:a2cac2128a01b83fa617b7a50986ca99be5c86cd0daabc823efba03cdb4b50ed fresh epoch 1; context-expansion: implementer spec:016-bounded-tool-output.md → Requirements, Data Model, Contracts & Interfaces, Acceptance Criteria — interface
         tdd: integration — 16 tests (14 RED, 2 passing before the change), AC coverage 5/5; contract level added for the --timeout-seconds grammar, the timeout_seconds and command_status manifest fields and the interrupted, timeout and failed exit rows
         tdd: red digest — AC-01 → test_publish_failure_prints_unpublished_preview_and_runs_child_once; AC-02 → test_timeout_kills_child_and_grandchild_group, test_timeout_fires_on_pending_drain_after_child_exit, test_timeout_fires_after_streams_close_early; AC-03 → test_terminate_signal_is_forwarded_and_artifact_published, test_trapped_terminate_signal_still_reports_interruption; AC-05 → test_publish_failure_prints_unpublished_preview_and_runs_child_once, test_parse_failure_is_internal_error_and_keeps_child_exit, test_store_write_error_drains_full_pipes_and_waits_for_child, test_preview_delivery_failure_keeps_artifact_and_maps_exit; edge → test_timeout_option_grammar_and_recorded_value, test_interrupt_and_hangup_signals_map_to_their_exit, test_second_signal_kills_process_group, test_interruption_takes_precedence_over_later_timeout, test_closed_stdout_reader_reports_preview_io_error
         tdd: pins — passing before the change, kept frozen with the RED set: AC-01 and AC-04 → test_short_write_then_no_space_keeps_prefix_and_reports_partial; AC-05 → test_post_publication_sync_failure_keeps_artifact (short-write prefix accounting with capture-partial and the post-rename store-sync-failed diagnostic were already delivered by the capture run)
         tdd: decision needed — premature passes under contract-tdd-tests → ## RED — what counts; recommended option A (hold the two as pins beside the RED set); see the RED report
         tdd: helper — assert_manifest_shape and assert_captured gained an optional timeout_seconds argument defaulting to None; the 43 earlier tests are otherwise unchanged and pass (43 OK in 48 s)
         tdd: pins — option A decided by the orchestrator: the two tests above stay frozen as pins of behaviour the capture run already delivered (short-write prefix accounting with capture-partial, post-rename store-sync-failed); that code was kept, not re-implemented, and both pins stayed green through the drain and write rewrite
         tdd: green — python3 -I scripts/check-capture-output.py (all classes): 59 tests OK in 75 s, no skips; FaultHandlingTests and TimeoutAndSignalTests repeated twice more, OK both times; test file byte-identical to the RED commit 2951ca5 (sha256 487fc949…12193), 16 new identities equal the red digest plus pins, no amendment
         impl: supervise() replaces drain(): one selectors loop over both pipes plus a signal wake pipe; the child is polled only after both pipes closed, so its process-group id stays reserved while signalled; a deadline or second signal goes through force_finish (killpg SIGKILL, reap, one nonblocking read per open pipe, undrained streams keep drained false); each select wait is capped at 3600 s because select rejects a 999999999-second timeout
         impl: unexpected errors inside the loop switch to count-and-discard until end of file under the same timeout and signals; an exception escaping the loop itself falls back to closing the pipes and waiting (no further signal); OSError while syncing, writing or renaming the staged files is publish-failed, any other post-launch exception is internal-error; handlers are installed just before launch, forward a signal that arrived during launch, and are restored after the child is reaped
         impl: out of scope, noted for the retrieval step that owns the launcher — the usage line in the scripts/capture-output.sh header comment does not list --timeout-seconds yet
         verification: lint bash -n over scripts/*.sh hooks/*.sh tests/*.sh OK, shellcheck not installed; typecheck none configured; build not run (deploys); no diff under tests/, scripts/validate-contracts.sh, scripts/log-step.sh or hooks/; no pipeline identifiers in the engine diff; no stray emitter processes after the suite
         architecture: delta proposed (orchestrator applies) — Bounded tool output paragraph: fault handling now implemented; context-receipt: validator packet sha256:0b77d4161fff2973b421fe2e337856ef6bd6050b77e4e6f759523c57431679d0 fresh epoch 1
         validation: DONE at 8d9a22c — packet fresh (stable,contract); python3 -I scripts/check-capture-output.py 59 OK, no stray processes; RED re-observed independently (new classes run against the 2951ca5 tree: 14 fail, the 2 recorded pins pass); runbook lint bash -n OK, shellcheck not installed (evidence gap); no diff under tests/, scripts/validate-contracts.sh, scripts/log-step.sh or hooks/; no pipeline identifiers or attribution in product files or commit messages; probe of the declared loop-escape fallback: no second launch and an unpublished internal-error result, but the deadline is not enforced there and closing the pipes can end a still-writing child (recorded as optional, not reachable through any declared seam)
         validation: proposals — Do Now: none; Do Later: 1 (launcher usage comment lacks --timeout-seconds, owned by the launcher's subtask); Optional: 2 (loop-escape fallback honouring deadline and second signal without closing the pipes; late signal after reaping recorded as interruption); full text returned to the orchestrator as the proposals delta
  branch: feat/capture-interruption-and-failure
  base_branch: feat/bounded-capture-run
  base_commit: 3d817bffc65c554d3558f0ba62e92bfeaf4ab070
  commits: efccf27f76de4e08dc7ebc1607444fca2c2e10b5, 2951ca56614178e06e0eca5eeb6a81451a9a8cc4, 8d9a22cddce6f2a52eda811b22972265daf0f69f, 10d25013b4bdc8545e82b640d5225e8355e09da6, 26de80c956b70cf2cb1081b7c0e157b82197154e, ee77ed6f66b22f72755f187793c3476c8951e457
  pr: https://github.com/AlekseiChirkov/orchestrail/pull/215

T-03 | Surface failing records first in captured previews | atomic-tests: green | atomic-execution: complete | atomic-validation: complete
  last_action: pav-close done — DONE: AC-01–AC-04 met; frozen suite 79/79 OK in 72 s (test file byte-identical to 44effd8, 18 RED identities and 2 pins equal the red digest); bash -n lint OK; no critical or important findings; reviewed at cb11405
  target_files: scripts/capture-output.py, scripts/check-capture-output.py
  blocker: none
  notes: context-packet: implementer sha256:9a7d60a3ccbe6c070634abf1cd21e3662a887218c7efd551324ef0cb88040d3b; context-receipt: implementer packet sha256:9a7d60a3ccbe6c070634abf1cd21e3662a887218c7efd551324ef0cb88040d3b fresh epoch 1; context-expansion: implementer spec:016-bounded-tool-output.md → Preview, Diagnostics, DM-2, DM-4, DM-5, C-3, C-8, AC-02, AC-22–AC-24 — interface
         tdd: integration — 20 tests (18 RED, 2 passing before the change), AC coverage 4/4; contract level added for the --parser identifiers, the diagnostics header line and block, and the manifest diagnostics, records_shown and next_record fields
         tdd: red digest — AC-01 → test_pytest_failures_are_shown_first_with_a_pointer_to_the_next, test_record_that_cannot_fit_leaves_no_diagnostics_block; AC-02 → test_parsers_are_selected_automatically_in_order, test_real_unittest_run_selects_unittest_parser_with_its_counts; AC-03 → test_real_unittest_run_selects_unittest_parser_with_its_counts, test_validator_summary_counts_leave_errors_unknown; AC-04 → test_long_lines_are_never_matched_and_are_counted; edge → test_line_limit_counts_raw_bytes_including_carriage_return, test_explicit_parser_identifiers_are_used_as_given, test_records_and_summaries_follow_stream_order, test_crlf_lines_match_after_one_carriage_return_is_removed, test_pytest_summary_items_duplicates_and_wide_counts, test_unittest_summary_variants, test_validator_summary_after_last_heading, test_binary_streams_supply_no_diagnostics, test_whole_layout_counts_every_record_as_shown, test_excerpts_with_every_record_shown_have_no_next_pointer, test_records_sweep_matches_oracle_at_every_limit, test_parsing_large_output_stays_below_memory_bound
         tdd: pins — passing before the change, proposed to stay frozen with the RED set: AC-02 → test_explicit_none_leaves_pytest_output_unparsed; AC-03 → test_free_text_success_claim_with_exit_one_selects_no_parser (explicit none and the no-parser result were delivered by the capture run); inside RED tests the free-text subtest of the auto-selection test and the auto subtest of the binary test also pass before the change for the same reason
         tdd: decision needed — premature passes under contract-tdd-tests → ## RED — what counts; recommended option A (hold the two as pins beside the RED set, as decided for the fault-handling pins); see the RED report
         tdd: helper — Diagnostics (expected parser, selection, records, counts, long lines), record_line and diagnostics_block added; layout_body, header_lines, body_budget, expected_preview, assert_captured and sweep gained an optional diagnostics argument (sweep also options) defaulting to no parser; the 59 earlier tests are otherwise unchanged and pass (59 OK in 56 s)
         tdd: pins — option A decided by the orchestrator: test_explicit_none_leaves_pytest_output_unparsed and test_free_text_success_claim_with_exit_one_selects_no_parser stay frozen as pins of behaviour the capture run already delivered (explicit none is recorded as given; no selected parser reports zero records and unknown counts)
         tdd: readings — orchestrator-confirmed against DM-5: (1) a record range ends before its LF, so a trailing CR stays in the range and renders as \x0d; (2) raw bytes before LF, CR included, are counted against the limit; a line of exactly the limit is eligible; (3) error and errors items in one pytest summary are one duplicated field, so errors is unknown; (4) a unittest Ran count over 20 digits makes passed unknown while the result-line counts stay known; (5) an explicit parser that recognizes nothing records its id with zero records and unknown counts; (6) a summary line in a binary stream does not occur for auto-selection; (7) a validator summary line missing after the last heading leaves that count unknown
         tdd: green — python3 -I scripts/check-capture-output.py (all classes): 79 tests OK in 72 s, no skips; DiagnosticsTests 20 OK; test file byte-identical to the RED commit 44effd8 (sha256 bb005b31…8df16a), the 18 RED identities and 2 pins equal the red digest, no amendment
         impl: one streaming pass (scan_lines) reads each stored text stream in 64 KiB chunks, counts and drops lines over the limit without buffering them, removes one CR before matching and lets a Collector gather every parser's records and summary evidence; selection runs after the pass; binary streams are skipped
         impl: parse keeps only the first limit // 24 + 2 records of each parser (a block within half the limit holds fewer record lines of at least 12 bytes, plus one for the next pointer) and returns their total as record_count, so memory does not grow with the record count; layout_sources renders the fitting record prefix within half of the excerpts budget before the stream excerpts and returns the shown count; layout_body takes records as (parser id, records) and keeps its three-value result
         impl: the stale wording "no parser is available yet" and "records are not rendered yet" was replaced by docstrings describing the finished parse and layout_body behaviour
         verification: lint bash -n over scripts/*.sh hooks/*.sh tests/*.sh OK, shellcheck not installed; typecheck none configured; build not run (deploys); no diff under tests/, scripts/validate-contracts.sh, scripts/log-step.sh or hooks/ since the base commit; no pipeline identifiers in the engine diff; no stray emitter processes after the suite
         architecture: delta proposed (orchestrator applies) — Bounded tool output paragraph: diagnostic parsers now implemented
         plan: delta proposed (orchestrator applies) — T-03 → done; context-packet: validator sha256:f486231148ef46ad01d4eaa6d15667926b64977bac141fcd93938fd93f2d0054; context-receipt: validator packet sha256:f486231148ef46ad01d4eaa6d15667926b64977bac141fcd93938fd93f2d0054 fresh epoch 1
         validation: DONE at cb11405 — packet fresh (stable,contract); python3 -I scripts/check-capture-output.py 79 OK in 72 s, DiagnosticsTests 20 OK, no skips, no stray processes; RED re-observed independently (44effd8 suite against the unchanged base engine from git archive: 18 tests fail on assertions, the 2 recorded pins pass); test file sha256 bb005b31…8df16a equals 44effd8, helper edits additive (the no-parser manifest assertion is kept when no diagnostics are expected), no added skip or xfail; runbook lint bash -n OK, shellcheck not installed (evidence gap); no diff under tests/, scripts/validate-contracts.sh, scripts/log-step.sh, hooks/, workflows/ or rules/; no pipeline identifiers or attribution in the added product lines or the three commit messages
         validation: record cap — parse keeps limit // 24 + 2 records per parser; a block line is at least 19 bytes (12-byte range prefix, 6-byte shortest record, LF) and the block gets at most ⌊T/2⌋ < L/2, so shown ≤ L/38 and records[shown] always exists when shown < records; the whole layout never indexes records; probes: 20000 short records of locations@1, pytest@1 (ERROR x), orchestrail-validator@1 and pytest-shaped lines at about 48 limits from M to 400000 gave next_record exactly at record shown+1 and block starts equal to the first shown records; 64 MiB of FAILED test_example.py::test_item lines with --parser pytest@1 gave records=1973760, shown=72, next=stdout:2448 and peak RSS 19.9 MiB (auto without a summary correctly selects none)
         validation: proposals — Do Now: none; Do Later: 1 (the records half of the 64 MiB memory fixture has no owning leaf and the suite never exercises the record cap); Optional: 3 (unpublished header after a post-parse failure shows records=n shown=0 next=none; validator duplicate summary lines take the first instead of unknown; scan_lines visit typed Any); full text returned to the orchestrator as the proposals delta
  branch: feat/captured-failure-diagnostics
  base_branch: feat/capture-interruption-and-failure
  base_commit: 10d25013b4bdc8545e82b640d5225e8355e09da6
  commits: b687b437d92b58f61886a8d004940568a58a2835, 44effd8483a6db48df48b90d6c890e96990fd042, cb11405c34c3316cb978951e33d39e38e83520b3, 2880fda870d997281dfd3de628a3a215f0dafe3d, d457c276c6c4e5756995ee67f39ccff8c0d3d48f, 66f5af6ecc97b28b9c8358427d627d0f4b14de39
  pr: https://github.com/AlekseiChirkov/orchestrail/pull/216

T-04 | Retrieve and verify exact captured bytes | atomic-tests: green | atomic-execution: complete | atomic-validation: complete
  last_action: pav-close done — DONE: AC-01–AC-05 met; frozen suite 116/116 OK in 99 s (test file byte-identical to c40a6da, 36 RED identities and 1 pin equal the red digest); bash -n lint OK; no critical or important findings; reviewed at 48a4eb3
  target_files: scripts/capture-output.py, scripts/capture-output.sh, scripts/check-capture-output.py
  blocker: none
  notes: context-packet: implementer sha256:c6277514badefd2dd97ff1a88e79db37a60627a052a6b7fac575a4bdec9097cf; context-receipt: implementer packet sha256:c6277514badefd2dd97ff1a88e79db37a60627a052a6b7fac575a4bdec9097cf fresh epoch 1; context-expansion: implementer spec:016-bounded-tool-output.md → Terminology, REQ-04, REQ-35–REQ-39, REQ-42, REQ-45, DM-1, DM-2, DM-6–DM-8, C-1–C-3, C-8, Edge Cases, AC-02, AC-03, AC-05, AC-07, AC-13, AC-25, AC-26, AC-30, AC-39 — interface
         tdd: integration — 37 tests (36 RED, 1 passing before the change), AC coverage 5/5; contract level added for the read and verify grammars, the DM-7 record, the DM-8 objects, the C-2 reader codes and the launcher usage text
         tdd: red digest — AC-01 → test_full_and_range_reads_print_exact_stored_bytes, test_changed_missing_and_corrupt_artifacts_print_nothing, test_invalid_ranges_exit_two_with_empty_stdout; AC-02 → test_preview_reference_verifies_with_success_object, test_mismatched_reference_fields_are_reference_mismatch, test_changed_streams_are_artifact_changed, test_malformed_references_are_reference_malformed, test_missing_and_corrupt_artifacts_keep_the_reference_identifier, test_read_with_wrong_manifest_digest_is_reference_mismatch, test_invalid_artifact_ids_are_usage_before_any_lookup, test_symbolic_link_artifact_directory_reads_as_missing; AC-03 → test_successful_reads_append_one_record_each, test_unusable_read_log_keeps_successful_read, test_concurrent_reads_append_complete_records, test_partial_append_is_repaired_by_later_readers, test_incomplete_trailing_fragment_is_repaired; AC-04 → test_usage_text_names_exactly_the_four_subcommands, test_earlier_artifacts_stay_identical_across_every_subcommand; AC-05 → test_next_record_pointer_reads_the_first_unshown_failure, test_zero_fit_record_reference_verifies_and_points_at_the_record, test_disabled_capture_still_reads_and_counts_reads, test_concurrent_worktree_references_verify_and_read_across_worktrees, test_redirected_git_environment_keeps_explicit_store_for_readers, test_fault_case_artifacts_verify_and_read, test_full_read_of_large_stream_stays_below_memory_bound; edge → test_read_option_grammar_is_usage, test_verify_option_grammar_emits_no_json, test_staging_entries_are_never_read, test_unsafe_artifact_entries_are_missing_or_corrupt, test_strict_manifest_schema_violations_are_corrupt, test_closed_stdout_during_read_is_io_error_without_record, test_unsafe_store_is_io_error_for_readers, test_missing_store_reads_as_missing_and_is_not_created, test_outside_repository_readers_report_not_a_git_repository, test_readers_use_only_the_common_directory_lookup, test_read_waits_for_a_held_log_lock
         tdd: pins — passing before the change, proposed to stay frozen with the RED set: AC-05 (records half of spec AC-39, assigned by the orchestrator) → test_parsing_many_short_records_stays_below_memory_bound (the record cap in parse was delivered by the diagnostics step)
         tdd: decision needed — premature pass under contract-tdd-tests → ## RED — what counts; recommended option A (hold the pin beside the RED set, as decided for earlier pins); and confirmation of the non-literal readings listed in the RED report
         tdd: helper — install_logging_git moved unchanged from RefusalTests to CaptureCase; FAULT_DRIVER gained the append-read-record-seven-bytes fault; imports fcntl and secrets added; the 79 earlier tests are otherwise unchanged and pass (79 OK in 70 s)
         tdd: controls — the read and verify grammar tests and the invalid-identifier test end with a well-formed call that must succeed, because the unknown-subcommand usage path otherwise satisfied them before the change
         tdd: gap — link substitution after open is a race with no declared seam; DM-1 open checks are covered by symbolic link, hard link, named pipe, mode and type substitutions made before the call
         tdd: pins — option A decided by the orchestrator: test_parsing_many_short_records_stays_below_memory_bound stays frozen as a pin of the record cap in parse delivered by the diagnostics step (64 MiB of short FAILED records with --parser pytest@1 stays below 32 MiB peak RSS with a byte-exact stored stream)
         tdd: readings — orchestrator-confirmed against DM-1 (unsafe store → io-error for a reader; unsafe artifact directory → artifact-missing; unsafe manifest or stream → artifact-corrupt), DM-7 (an exclusive advisory lock serializes appenders; tail repair), DM-8 (JSON only for a recognized verify; artifact_id kept only for a well-formed reference), C-2 (reader exit classes) and the C-3 retrieval paragraph (schema first, then digest and reference fields; the whole stream is hashed before even a range is emitted; a stdout failure is io-error without an append): (R1) every read and verify error writes one stderr line capture-output: <code>: <detail> without started=, verify beside its JSON object, success writes no stderr; (R2) AC-30 is checked by one dedicated test running every subcommand against a store of three artifacts with a snapshot after each call; (R3) a missing store reads as artifact-missing and readers never create it; (R4) verify validates the manifest schema before the reference digest, so a truncated manifest is artifact-corrupt; (R5) a read waits for the log lock instead of failing; (R6) literal and enumerated manifest values are types, and integers exclude booleans and floats; (R7) an unsafe store gives io-error exit 3 for read and verify; (R8) verify never writes reads.jsonl; (R9) a reference must match the whole value, and --work . resolves against the current directory; (R10) the launcher header names exactly the four subcommands and every option, and the engine usage diagnostic names the four; (R11) a closed stdout during a read is io-error exit 3 without a record; (R12) range reads also check the whole stream; (R13) a valid 20-digit offset past the end is range-invalid; (R14) not-a-git-repository from verify prints a JSON error with exit 2
         tdd: green — python3 -I scripts/check-capture-output.py (all classes): 116 tests OK in 111 s, no skips; the 37 new tests OK in 23 s on the first implementation run; ReadLogTests and ArtifactImmutabilityTests repeated twice more, OK both times; test file byte-identical to the RED commit c40a6da (sha256 d74809ef…72fef0), 36 RED identities and 1 pin equal the red digest, no amendment
         impl: read and verify select the store with only git -C <work> rev-parse --path-format=absolute --git-common-dir (environment stripped as for run), open store, artifact directory and files descriptor-relative with O_NOFOLLOW and O_NONBLOCK, and require owner, mode 0700 or 0600, type and one link; a missing store is artifact-missing and is never created
         impl: the manifest is accepted only when its bytes equal the canonical encoding plus LF (duplicate keys and NaN or Infinity rejected while decoding) and every key, type and literal of schema version 1 matches, with artifact_id equal to the directory name; manifests over 16 MiB are corrupt
         impl: read validates the range against stored_bytes, creates an unnamed private response (a .read-<random> file unlinked at once) under the store, hashes the whole stream in 64 KiB chunks while copying the requested slice, compares size and digest, then copies the response to stdout; any earlier failure leaves stdout empty and a stdout failure is io-error without an append; the reader runs under umask 077
         impl: the read log is opened with O_APPEND, O_NOFOLLOW and O_NONBLOCK (created exclusively when absent), checked for owner, mode 0600, regular type and one link, locked with flock LOCK_EX, cut back to its last LF, then written through append_read_record; a short or failed write is truncated back and reported as read-log-failed while the read still exits 0
         verification: lint bash -n over scripts/*.sh hooks/*.sh tests/*.sh OK, shellcheck not installed; typecheck none configured; build not run (deploys); no diff under tests/, scripts/validate-contracts.sh, scripts/log-step.sh or hooks/ since the base commit; no pipeline identifiers in the engine or launcher diff; no stray emitter processes after the suite; full validator not run (delivery gate)
         architecture: delta proposed (orchestrator applies) — Bounded tool output paragraph: retrieval and verification now implemented
         plan: delta proposed (orchestrator applies) — T-04 → done; compress-state not run (shared state file; orchestrator decides); context-packet: validator sha256:b4b79fb3db55d22e4c994519df70f5adc2314c62864327eb61c4098c958bd280; context-receipt: validator packet sha256:b4b79fb3db55d22e4c994519df70f5adc2314c62864327eb61c4098c958bd280 fresh epoch 1
         validation: DONE at 48a4eb3 — packet fresh (stable,contract); python3 -I scripts/check-capture-output.py 116 OK in 99 s, no skips, no stray processes; RED re-observed independently (c40a6da suite against the 2880fda engine from git archive: 36 new tests fail on assertions, the recorded pin test_parsing_many_short_records_stays_below_memory_bound passes); test file sha256 d74809ef…72fef0 equals c40a6da, the only earlier-test edit is the unchanged move of install_logging_git, added skips are the two Linux-only rusage conditions; runbook lint bash -n OK, shellcheck not installed (evidence gap); no diff under tests/, scripts/validate-contracts.sh, scripts/log-step.sh, hooks/, workflows/ or rules/; no pipeline identifiers or attribution in the engine and launcher diff or the three commit messages (one DM-7 label in a new suite docstring noted as optional)
         validation: probes — a named pipe in place of reads.jsonl gives exit 0, the bytes and read-log-failed without blocking; stdout on /dev/full gives io-error exit 3 with no record and no response entry left in the store; verify --work on a missing path gives the not-a-git-repository JSON object with exit 2; offset equal to the size is range-invalid; an artifact directory of mode 0000 or 0500 reads as artifact-missing; launcher usage comment names the four subcommands and every option including --timeout-seconds (earlier Do Later closed); the records half of the 64 MiB memory criterion is held by the frozen pin (earlier Do Later closed)
         validation: proposals — Do Now: none; Do Later: none; Optional: 4 (response-file crash window, response write failure detail, DM-7 docstring label, timing-based lock-wait assertion); full text returned to the orchestrator as the proposals delta
  branch: feat/captured-output-retrieval
  base_branch: feat/captured-failure-diagnostics
  base_commit: 2880fda870d997281dfd3de628a3a215f0dafe3d
  commits: 0accdbb1147e5c362d5e657d8c830d659bbc72db, c40a6da712dc4f1805e576aab537c792a6995774, 48a4eb3e941dac992e69ade4e3b0d1a70af95f15, ad42f510e52c7f36b949d73493bc0ef9c738e364, 451fcdd616d936dd7250d385375f660d04d12fbf, 4a203658030f22d54d4a712ffa2416e6ea976378
  pr: https://github.com/AlekseiChirkov/orchestrail/pull/218

T-05 | Recognize the capture wrapper in git rails | atomic-tests: green | atomic-execution: complete | atomic-validation: complete
  last_action: pav-close done — DONE: AC-01–AC-03 met; suite 140/140 OK in 127 s (test file byte-identical to 5a6cf10, 24 identities equal the red digest); --git-rails-only 2336 OK, exit 0, tests/ unchanged; lint-instructions exit 0; no critical or important findings; reviewed at 2d5b65f
  target_files: hooks/git-rails.sh, hooks/git_rails.py, harness/claude/capabilities.md, scripts/check-capture-output.py
  blocker: none
  notes: context-packet: implementer sha256:6eb9323e4ebda4163a0bc8a86af5dd72eb317958091c448001d587c9718392a0; context-receipt: implementer packet sha256:6eb9323e4ebda4163a0bc8a86af5dd72eb317958091c448001d587c9718392a0 fresh epoch 1; context-expansion: implementer spec:016-bounded-tool-output.md → C-1, C-6, C-8 F4, REQ-40, REQ-64, AC-38, AC-40 — reference
         tdd: integration — 24 tests (11 RED, 13 pins), AC coverage 3/3; the real hook entry point runs end to end on F4 events with an isolated registry
         tdd: characterize — 13 pins of capture-wrapper hook decisions verified passing before the change
         tdd: red digest — AC-01 → pins test_hook_pin_wrapped_git_status_is_unsupported_form, test_hook_pin_wrapped_python_run_is_allowed, test_hook_pin_dynamic_helper_path_with_git_description_is_unsupported_form; AC-02 → red test_hook_denies_wrapped_runbook_git_status, test_hook_denies_dynamic_child_program, test_hook_denies_relative_helper_path, test_hook_denies_run_without_delimiter, pins test_hook_pin_literal_run_with_options_is_allowed, test_hook_pin_wrapped_runbook_command_without_git_is_allowed, test_hook_pin_read_verify_and_limits_are_allowed, test_hook_pin_native_harmless_git_keeps_its_decision, test_hook_pin_wrapper_name_only_in_description_keeps_its_decision; AC-03 → red test_capability_record_names_the_wrapper_form_once; edge → red test_hook_denies_dynamic_helper_path_without_git_word, test_hook_denies_nested_direct_git_path_in_runbook, test_hook_denies_dynamic_nested_command_string, test_hook_denies_child_argument_with_git_word, test_hook_denies_helper_in_executable_position, test_hook_denies_relative_helper_path_without_head_or_tr, pins test_hook_pin_quoted_literal_helper_paths_are_allowed, test_hook_pin_direct_git_path_and_gh_children_are_unsupported_form, test_hook_pin_wrapper_mention_outside_command_position_is_allowed, test_hook_pin_unregistered_project_keeps_its_decision, test_hook_pin_supported_run_without_head_or_tr_is_allowed
         tdd: decision — the observed partition differs from the anticipated one: the unchanged hook allows the wrapped bash -c 'git status' runbook event (the nested string is not a git program word), so that event is RED, not a pin; the pins are written and observed with the RED set in the test-only change, as the orchestrator directed
         decision: readings confirmed by the orchestrator against spec C-6 — the wrapped bash -c 'git status' event is RED; dynamic program word after -- is the dynamic child invocation; any dynamic word among the wrapper's own words (path, subcommand, options, direct child) is unsupported-form; inside a literal bash -c child the existing recursive walk decides (an inner dynamic program word is opaque, an inner dynamic argument of a non-git program is not); recognition is lexical and never reads the helper file; behaviour outside the wrapper is unchanged
         residual-risk proposal: outside the wrapper, bash <other script> … bash -c 'git status' stays allowed (the nested string is not a git program word) — record as an X1 example, no behaviour change
         tdd: green — python3 -I scripts/check-capture-output.py: 140 tests OK in 115 s (24 new: 11 RED now passing, 13 pins still passing); frozen set intact (test file byte-identical to 5a6cf10, no amendment); bash scripts/validate-contracts.sh --git-rails-only: 2336 tests OK in 292 s, exit 0, tests/git-rails.sh unchanged; python3 -I scripts/lint-instructions.py exit 0; bash scripts/measure-context.sh check --root . passed; runbook lint bash -n on scripts, hooks and tests OK (shellcheck not installed); no diff under tests/ or scripts/validate-contracts.sh
         impl: no new reason code, rule id or NEXT_STEPS entry; the wrapper form is checked in Walker.shell before the git-word fallback, the wrapper basename in program position is opaque in dispatch, and the run child is walked as a simple command so bash -c '<literal>' reuses the recursive parser; any invocation or opaque item found in the child collapses to one opaque item, so the existing registry anchoring decides
         architecture: delta proposed (orchestrator applies) — hook entrypoint, decision core and bounded-output status lines; context-packet: validator sha256:2f0f649ffcadcc89a0b8c2a8349493c5d3048a29d279b0971dc69194ddbaf27d; context-receipt: validator packet sha256:2f0f649ffcadcc89a0b8c2a8349493c5d3048a29d279b0971dc69194ddbaf27d fresh epoch 1
         validation: DONE at 2d5b65f — packet fresh (stable,contract); python3 -I scripts/check-capture-output.py 140 OK in 127 s, no stray processes; bash scripts/validate-contracts.sh --git-rails-only 2336 OK in 286 s, exit 0; python3 -I scripts/lint-instructions.py exit 0; bash -n hooks/git-rails.sh OK; capture-output.sh appears on one line of harness/claude/capabilities.md, inside ## git-rails, and no exactly-once capability pattern of the validator matches the new capture-wrapper: key; RED re-observed independently (5a6cf10 suite against the unchanged hook from git archive: the 11 RED tests fail on assertions, the 13 pins pass); test file byte-identical to 5a6cf10, 24 names equal the red digest, no skip or amendment; no diff under tests/, scripts/validate-contracts.sh, permission files, the installer, log-step or the logging hook; no pipeline identifiers or attribution in hooks/, harness/ or the three commit messages
         validation: probes (base hook vs changed hook, F4-style registry) — 39 events in a registered and an unregistered repository: every unregistered decision is unchanged; non-wrapper commands without the name keep their decisions; wrapper forms sh, bash -x, executable position, command-wrapped, a path outside /scripts/, unknown or missing subcommand, duplicate, unknown or = options, empty child, -- without child, tilde path, nested quoted git (g""it, two levels), nested eval and zsh -c all deny unsupported-form; read with a git data word changes deny → allow (data unexamined, C-6); env-prefixed and busybox sh -c children allow; an event naming capture-output.sh only in its description or as a non-command operand now reaches the core, so an opaque form in it (bash -c "$CMD", printf x | bash, cat scripts/capture-output.sh | bash) denies as it already did with a git word or without head and tr (optional)
         validation: proposals — Do Now: none; Do Later: none; Optional: 3 (capability line sentence on core-decided name mentions, X12 wording for the wrapper name, F4 docstring label); residual-risk proposal: 1 (JSON-escaped wrapper name skips the prefilter); full text returned to the orchestrator as the proposals delta
  branch: feat/capture-wrapper-git-rails
  base_branch: feat/captured-output-retrieval
  base_commit: ad42f510e52c7f36b949d73493bc0ef9c738e364
  commits: e0913ffb2d6d66286a70a49406bbb7283fcc1e11, 5a6cf10581b04d58a95e62d2f692c67fb5b2200f, 2d5b65f39c31dcff4260627183fbc0fb9128d2ec, 9ab9a2ba9d348ebd115b427f1858dc78c61890fa, 241d1b5da0b6c128bb9fcd0091f327d20a80f1f1, a5e267c2c4aa09812c90dee1448bb085367e8de4
  pr: https://github.com/AlekseiChirkov/orchestrail/pull/219

T-06 | Guide workers to capture and cite check output | atomic-tests: green | atomic-execution: complete | atomic-validation: complete
  last_action: pav-close done — DONE: AC-01–AC-04 met; check-capture-output 156/156 OK in 138 s (test file byte-identical to 9d8cda5, 18 identities equal the red digest); check-lint-instructions 87 OK; context-tiering 288 OK; lint-instructions, meter check and workflow-instructions exit 0; no critical or important findings; reviewed at 77275e3
  target_files: rules/contract-output.md, workflows/atomic-execution-tests.md, workflows/atomic-execution-implement.md, workflows/atomic-validation-check.md, workflows/bugfix.md, workflows/composite-validation.md, scripts/check-lint-instructions.py, scripts/check-capture-output.py
  blocker: none
  notes: context-packet: implementer sha256:c8890f76bbbfbdc3b5f68cbdd15a0c8855975e432538aa133301bd85fbcc4020; context-receipt: implementer packet sha256:c8890f76bbbfbdc3b5f68cbdd15a0c8855975e432538aa133301bd85fbcc4020 fresh epoch 1; context-expansion: implementer spec:016-bounded-tool-output.md → REQ-05, REQ-47–REQ-54, C-4, C-5, C-8, C-9, AC-31–AC-33 — interface
         tdd: contract — 18 tests (16 in scripts/check-capture-output.py, 2 inventory expectations in scripts/check-lint-instructions.py), AC coverage 4/4; text contracts of the rule and the five workflows, section-selected loads through the meter's own declaration parser, and the meter and workflow-instruction checks run read-only on this source tree
         tdd: red digest — AC-01 → test_output_rule_front_matter_declares_only_description_and_on_demand_load, test_output_rule_holds_exactly_the_three_sections_and_their_verbatim_lines, test_output_rule_stays_within_the_word_limit, test_one_word_changed_in_the_search_line_fails_the_rule_check; AC-02 → test_red_step_captures_reads_and_records_output, test_red_templates_end_with_the_red_output_line, test_red_report_includes_output_lines, test_final_verification_captures_and_records_green_output, test_validation_check_captures_reads_and_cites_output, test_bugfix_captures_reproduction_red_green_and_verification, test_composite_bootstrap_captures_service_checks, test_each_workflow_states_the_shared_reading_sentence_once_after_its_first_capture, test_workflow_instruction_check_resolves_every_output_citation; AC-03 → test_each_guided_workflow_declares_exactly_the_cited_output_sections, test_context_meter_reports_no_finding_with_the_output_rule_loaded; AC-04 → test_delivered_rule_metadata_preserves_rule_names_and_load_policy, test_name_map_and_usage_declare_each_canonical_source (check-lint-instructions.py); edge → test_rule_check_rejects_a_copy_over_the_word_limit
         tdd: red observed — python3 -I scripts/check-capture-output.py: 156 tests, 25 failures (16 new tests, subtests per workflow), the 140 earlier tests pass; every failure is an assertion (rule missing, insertion missing or out of order, template last line is still the digest, no contract-output load entry); python3 -I scripts/check-lint-instructions.py: 87 tests, 3 failures = the 2 inventory expectations (contract-output expected, absent) + 1 pre-existing failure
         tdd: pre-existing — check-lint-instructions.py test_delivered_capabilities_preserve_prior_text_and_validate (claude) fails at HEAD 9ab9a2b: the capture-wrapper line added to harness/claude/capabilities.md by 2d5b65f lies inside the hashed 11057-byte prefix (c46c9d15… at ad42f51, 16a4c20e… since 2d5b65f); AC-04 needs a decision
         tdd: dry run — the draft rule and insertions applied to a scratch copy pass all 16 new tests, lint-instructions, the meter check, workflow-instructions and check-context-tiering (288 OK); rule 687 words
         tdd: readings — orchestrator-confirmed against C-4 and C-5: (R1) row 3b keeps the lowercase "run" after the `green` list label; (R2) rows 3b, 4a, 4d, 4e, 4f and 5 insert "through `contract-output → ## Capture`" into the existing sentence, no word removed; (R3) row 4c's unquoted "Run the frozen RED test through `contract-output → ## Capture`." is required in Step 3 (placed after "run it and observe failure for the defect's reason."), the red-observed sentence follows the evidence-recording sentence; (R4) in /bugfix the shared sentence follows the `## Reproduction` block with row 4b; (R5) the shared sentence appears once per workflow right after its first Capture citation; (R6) each workflow declares one mandatory entry with sections ["## Capture", "## Reading output", "## Evidence"] and no conditional entry; (R7) rule layout: front matter, three headings, each line its own paragraph, S1, S2, S4, S5 under Capture, S3 under Evidence, description joined into one line; (R8) the meter check must report zero findings and measure must include the rule for every harness
         tdd: test amended — scripts/check-lint-instructions.py test_delivered_capabilities_preserve_prior_text_and_validate — the earlier git-rails step added the spec-required capture-wrapper: line inside ## git-rails, within the pinned 11057-byte prefix; the test now asserts that line appears exactly once inside ## git-rails and removes it before hashing, keeping the original length 11057 and digest c46c9d15… pinned (orchestrator decision D1 option A; not part of the RED set)
         tdd: green — python3 -I scripts/check-capture-output.py: 156 tests OK in 122 s (16 new now pass, 140 earlier pass), test file byte-identical to the RED commit 9d8cda5 (sha256 ebc608c0…dade), 18 RED identities equal the red digest, no amendment to the RED set; python3 -I scripts/check-lint-instructions.py 87 OK (the 2 inventory RED tests pass, the amended capability test passes); python3 -I scripts/check-context-tiering.py 288 OK; python3 -I scripts/lint-instructions.py exit 0; bash scripts/measure-context.sh check --root . passed; python3 tests/workflow-instructions.py exit 0
         impl: rules/contract-output.md holds only the C-4 front matter, ## Capture, ## Reading output, ## Evidence, the nine anchored lines and S1–S5; workflows/atomic-execution-tests.md rows 1a–1e and the shared sentence; atomic-execution-implement.md row 2 paragraph after item 5 and the shared sentence; atomic-validation-check.md rows 3a, 3b and the shared sentence; bugfix.md rows 4a–4f and the shared sentence; composite-validation.md row 5 and the shared sentence; each with a mandatory rules/contract-output.md load of the three sections
         verification: lint bash -n over scripts/*.sh hooks/*.sh tests/*.sh OK, shellcheck not installed; typecheck none configured; build not run (deploys); every earlier workflow word is retained in order (inline edits only add text); no diff under tests/ or scripts/validate-contracts.sh since 9ab9a2b; workflows/spec-run.md and orchestration rules untouched; no pipeline identifiers in the rule; full validator not run (delivery gate)
         architecture: delta proposed (orchestrator applies) — Bounded tool output paragraph: rule and workflow citations now implemented
         plan: delta proposed (orchestrator applies) — T-06 → done; compress-state not run (shared state file; orchestrator decides); context-packet: validator sha256:4fa0251aa081c2305f8a37136808def4986d6e621e84d96b1880d45b3aec9845; context-receipt: validator packet sha256:4fa0251aa081c2305f8a37136808def4986d6e621e84d96b1880d45b3aec9845 fresh epoch 1
         validation: DONE at 77275e3 — packet fresh (stable,contract); python3 -I scripts/check-capture-output.py 156 OK in 138 s; python3 -I scripts/check-lint-instructions.py 87 OK run alone (a run concurrent with the capture suite gave 3 errors that did not reproduce alone or with scripts/__pycache__ present); check-context-tiering 288 OK; lint-instructions exit 0; measure-context check passed and measure includes contract-output for all five workflows; tests/workflow-instructions.py exit 0; runbook lint bash -n OK, shellcheck not installed (evidence gap); full validator not run (delivery gate, evidence gap)
         validation: text — the nine C-4 lines each once in their section, S1, S2, S4, S5 under ## Capture and S3 under ## Evidence verbatim (spec wrapping joined), nothing else, front matter exactly description and load: on-demand, 687 words; every base word of the five workflows retained in order (trailing punctuation aside where the spec inserts before a period); each C-5 text present once normalized; shared sentence once per workflow after its first Capture citation; no whole-line pin in scripts/validate-contracts.sh or tests/ touches a changed line; no diff under scripts/validate-contracts.sh, tests/, workflows/spec-run.md or orchestration rules; no pipeline identifiers or attribution in the product diff or the four commit messages
         validation: tdd — RED re-observed on a 9d8cda5 archive: the 16 new suite tests fail on assertions (25 with subtests), the 2 inventory tests fail on assertions; the capability prior-text test fails at 9ab9a2b as recorded; amendment e1abac4 keeps length 11057 and digest c46c9d15… pinned over every pre-existing byte and tolerates exactly one capture-wrapper: line inside ## git-rails, so no earlier protection is weakened (the new line's content is left unpinned, optional)
         validation: proposals — Do Now: none; Do Later: none; Optional: 3 (row 3b case reading, unpinned capture-wrapper line content, concurrent-run sensitivity of check-lint-instructions); full text returned to the orchestrator as the proposals delta
  branch: feat/capture-output-guidance
  base_branch: feat/capture-wrapper-git-rails
  base_commit: 9ab9a2ba9d348ebd115b427f1858dc78c61890fa
  commits: 2a97a0ff01267693fd4a0b96509944c1bc433589, 9d8cda51f1f4a13c074d4ece405bbbb805e9f3ed, e1abac4bb63c1fe83460b9b79d47804b37fa6a54, 77275e3b789c3dcca048dee38f02594451624d6e, b8dac00e725b67324ef8f01d0f7cb449159fd428, b020dea766dc0a7b17120b63c336f281e45162b8, e5231cec630bba6648eb8e9292e631d75e4f4df5
  pr: https://github.com/AlekseiChirkov/orchestrail/pull/221

T-07 | Document bounded output and pass the delivery gates | atomic-tests: green | atomic-execution: complete | atomic-validation: complete
  last_action: pav-close done — DONE at bb9fb47: the 0035 collision is resolved (record, H1, index row and links say 0036; no collision with docs/controller-delivery or main); AC-01 met by suite and re-check, AC-02–AC-04 met by recorded gate evidence plus a rerun meter and lint; capture suite 167 OK, check-context-pack 128 OK, check-lint-instructions 87 OK; no critical or important findings
  target_files: docs/USAGE.md, scripts/README.md, .ai/context/runbook.md, .ai/principles/domain.md, .ai/memory/architecture.md, .ai/adr/index.md, .ai/adr/0036-task-016-bounded-tool-output.md, harness/claude/capabilities.md, scripts/check-capture-output.py
  blocker: none
  notes: context-packet: implementer sha256:4e4ef2f2ad0bde4ac6c9ad8dbe29cf800ad53b28c9384e42c1a712e705e3ca02; context-receipt: implementer packet sha256:4e4ef2f2ad0bde4ac6c9ad8dbe29cf800ad53b28c9384e42c1a712e705e3ca02 fresh epoch 1; context-expansion: implementer spec:016-bounded-tool-output.md → Terminology, REQ-55–REQ-59, DM-1, DM-4, DM-6, C-1, C-2, C-8, C-9, AC-34–AC-37 — interface; context-expansion: implementer workflows/validation-finalize.md → ### ADR schema — reference
         tdd: contract — 11 tests (10 RED, 1 pin) in scripts/check-capture-output.py, AC coverage 4/4 (AC-01 by suite cases; AC-02, AC-03 and AC-04 are delivery gates run outside the fixture runner per spec C-8)
         tdd: red digest — AC-01 → test_domain_vocabulary_defines_the_four_output_terms, test_scripts_index_lists_the_helper_engine_and_suite, test_runbook_names_the_suite_disable_switch_and_store_removal, test_usage_manual_documents_bounded_tool_output, test_architecture_describes_the_delivered_output_components, test_architecture_inventory_counts_match_the_tree, test_decision_record_is_indexed_as_accepted, test_decision_record_states_each_required_decision, test_documentation_never_claims_that_the_helper_saves_tokens_cost_or_time; orchestrator-assigned residual-risk record → test_capture_wrapper_capability_line_records_its_residual_risks; edge (pinned USAGE ledger line) → pin test_identity_ledger_rows_of_the_usage_manual_still_match; AC-02, AC-03, AC-04 → delivery gates (validator, meter, lint, frozen-path diff; golden-runs; staging byte comparison)
         tdd: red observed — python3 -I scripts/check-capture-output.py: 167 tests, 19 failures (the 10 new tests, subtests per term, script and pattern), 156 earlier tests and the 1 pin pass; every failure is an assertion on missing documentation (no USAGE section, no domain rows, no script rows, no runbook suite line, planned architecture section and stale inventory 67/14/70 against 68/15/72, no indexed decision record, capability line without residual notes), run through the native path because the capture helper is absent under the configured ORCHESTRAIL_HOME checkout, so no OUTPUT line exists
         tdd: pins — orchestrator-accepted: test_identity_ledger_rows_of_the_usage_manual_still_match passes before the change and guards the pinned docs/USAGE.md ledger line 256 against a misplaced insertion
         tdd: pre-existing — orchestrator-accepted: scripts/check-context-pack.py test_architecture_inventory_counts_match_current_source_files fails at the RED commit (architecture states 67 rules, 14 shell and 70 Python files against 68, 15 and 72 in the tree since the earlier leaves); the inventory update of this step makes it pass
         decision: D1 option A by the orchestrator — the three residual-risk notes for the capture wrapper (X1 example, X12 extension, core decision for any event naming the wrapper) extend the single capture-wrapper: line of harness/claude/capabilities.md, which the instruction-suite prefix pin removes whole before hashing; the X1 and X12 rows inside the pinned prefix stay unchanged
         tdd: readings — orchestrator-confirmed: (R1) the savings search scans the whole USAGE section, architecture section and decision record plus every output-marker paragraph of the C-9 documents and the Claude capability record, paragraphs split at blank lines, list items, table rows and headings, sentences at . ! ? before whitespace or the end, with a positive and a negative detector control; (R2) any NNNN-…bounded-tool-output.md record is accepted when index number, link, H1 and Status agree and say Accepted, the number need not be the highest; (R3) each C-9 decision item is checked by keywords; (R4) the USAGE section covers run, preview lines, read, verify, limits, disable switch, store, removal and size diagnostics without planning identifiers; (R5) the suite command sits under ## Commands, the disable switch and the removal sentence anywhere in the runbook; (R6) architecture also lists contract-output.md among the Layer 1 key files and its section cites rule, store, suite, unsupported-form and disable switch with no planned wording; (R7) the inventory check also covers the reference-file count and the nested shell count
         tdd: green — python3 -I scripts/check-capture-output.py: 167 tests OK in 119 s (the 10 RED tests and the pin pass, 156 earlier tests pass); test file byte-identical to the RED commit d646300 (sha256 37977ff7…d7d3), 11 identities equal the red digest, no amendment; native path (helper absent under the configured ORCHESTRAIL_HOME), so no OUTPUT line
         verification: check-context-pack 128 OK (the stale inventory test now passes), check-lint-instructions 87 OK (prefix pin intact), check-context-tiering 288 OK, lint-instructions exit 0, measure-context check exit 0, tests/workflow-instructions.py exit 0, validate-task 19/0/2; lint bash -n over scripts, hooks and tests OK, shellcheck not installed; no diff under scripts/validate-contracts.sh or tests/ since e732e29; git diff --check clean; no planning identifiers or savings wording in the product diff
         gates: AC-03 — tests/golden-runs.py 318 OK, exit 0, in 709 s with pytest 9.2.0 from a scratch virtual environment (without pytest the suite exits 3 with 120 skips, the documented provisioning diagnostic); expected results unchanged
         gates: AC-02 and AC-04 — MISE_PYTHON_VERSION=3.12.16 bash scripts/sync.sh --from <worktree> --stage <empty scratch directory>, exit 0 in 1424 s: its validate-contracts.sh preflight reported 880 passed, 0 failed, 2 skipped (the two optional private hygiene scans); both staged rule-contract-output/SKILL.md files are byte-identical to rules/contract-output.md; the operator home is untouched; another session's validator was running on the host at the same time
         nfr: instruction load (mandatory words, claude/codex, meter of this tree on the base e732e29 archive and on HEAD) — atomic-execution-tests 11553/9413 → 12431/10193; atomic-execution-implement 13227/11087 → 14084/11846; atomic-validation-check 12443/10303 → 13288/11050; bugfix 13292/11152 → 14167/11929; composite-validation 11157/9017 → 11979/9741 (recorded, not gated)
         nfr: runtime overhead (three runs each in a scratch repository) — 1-byte output captured 90–94 ms against 19–20 ms native; 64 MiB stdout captured 209–211 ms against 20–23 ms native (recorded, not gated)
         architecture: applied in this step as product content (orchestrator-assigned) — inventory 68 rules, 15 shell, 72 Python, 16 nested shell; Layer 1 row contract-output.md; Layer 5 rows for the three capture scripts; the planned section replaced by the delivered Bounded tool output section
         plan: delta proposed (orchestrator applies) — T-07 → done; compress-state not run (shared state file; orchestrator decides); context-packet: validator sha256:cdc52f2b3f330fff2d991b06d2d56ee6f80490f23f05923c437b537e636ce777; context-receipt: validator packet sha256:cdc52f2b3f330fff2d991b06d2d56ee6f80490f23f05923c437b537e636ce777 fresh epoch 1; context-expansion: validator local:adr/index.md — design-basis; context-expansion: validator local:principles/domain.md — design-basis; context-expansion: validator spec:016-bounded-tool-output.md → REQ-55–REQ-59, C-9, AC-34–AC-37 — reference; context-expansion: validator workflows/validation-finalize.md → ### ADR schema — reference; context-expansion: validator docs/controller-delivery → .ai/adr/0035-task-015-deterministic-checkpoint-boundaries.md — invariant
         validation: NEEDS WORK at 56399ac — packet fresh (stable,contract); AC-01 met (11 suite cases, my independent sav/token|cost|time search over every added product line clean); AC-02 met by recorded evidence (validator preflight 880/0/2 inside staging; spot-checked: meter check exit 0, lint-instructions exit 0, frozen-path diff since e732e29 empty for scripts/validate-contracts.sh, tests/ and scripts/log-step.sh); AC-03 met by recorded evidence (golden runs 318 OK, tests/ unchanged); AC-04 met by recorded evidence (staging not rerun by instruction); TDD audit: test file byte-identical to d646300, 11 identities equal the red digest, no skip/xfail, pin passes; native reruns: check-capture-output 167 OK in 146 s, check-context-pack 128 OK, check-lint-instructions 87 OK (run alone); USAGE section 12, scripts index and launcher header agree with the engine (smoke run in a scratch repository: limits JSON, preview header order, OUTPUT line, verify ok, disabled and git-command-refused exit 125, read --full, modes 0700/0600)
         validation: important — .ai/adr/0035-task-016-bounded-tool-output.md and its .ai/adr/index.md row reuse number 0035, which the parallel checkpoint delivery claimed in its target files at acb1e22 (06:49) and pinned in a frozen test at 19c38f8 (09:38, scripts/check-controller-step.py expects 0035-task-015-deterministic-checkpoint-boundaries.md) before this step's 3df9ed3 (09:42); the description required the next free number unless that delivery claimed 0035, and both branches now add a different ADR-0035; fix: renumber to 0036 (file name, H1, index row, architecture link, memory and progress text); the suite accepts any number (reading R2), so no test change
         validation: proposals — not run (check stopped at NEEDS WORK); candidate Optional items returned to the orchestrator
         rework: NEEDS WORK fixed — the decision record moved to .ai/adr/0036-task-016-bounded-tool-output.md (H1 ADR-0036) because the parallel checkpoint delivery claimed 0035; 0035 file deleted; index row and architecture link updated; the record now says its only Git calls are read-only git rev-parse lookups (common directory, top level, HEAD) with the Git environment stripped; the USAGE unpublished-preview sentence names retrieve: none — <code>; the architecture git-rails paragraph now says residual risks X1–X20
         tdd: rework exemption — documentation-only: unit and integration do not apply (no code), the contract-level suite already accepts any NNNN record number and checks the touched texts, and smoke is covered by rerunning the fast checks; no new test; context-packet: validator sha256:a44fd9b2647b5790e7d5642156a1136fa88b1044afd2498ec170b42bb8e4958c; context-receipt: validator packet sha256:a44fd9b2647b5790e7d5642156a1136fa88b1044afd2498ec170b42bb8e4958c fresh epoch 1; context-expansion: validator local:adr/index.md — design-basis; context-expansion: validator local:principles/domain.md — design-basis; context-expansion: validator origin/docs/controller-delivery and main → .ai/adr/index.md — invariant; context-expansion: validator scripts/capture-output.py → git_read callers and unpublished retrieve line — reference
         validation: DONE at bb9fb47 (re-validation after rework) — packet fresh (stable,contract); finding resolved: .ai/adr/0036-task-016-bounded-tool-output.md has H1 ADR-0036, the index row number, title link and target agree and say Accepted, architecture.md links 0036, no 0035 reference to this record remains outside task records, and no other local or remote branch adds a 0036 record (docs/controller-delivery and main hold 0035-task-015-deterministic-checkpoint-boundaries.md only); rework claims verified against the engine: the only Git calls are git_read rev-parse lookups (common directory, top level, HEAD; common directory again on read and verify) with git_environment(), and the unpublished preview renders "retrieve: none — <code>" before "OUTPUT none — <code>"; X1–X20 matches the capability record; the inserted USAGE line (about 1305) sits below the pinned ledger line 256
         validation: checks — python3 -I scripts/check-capture-output.py 167 OK in 148 s; check-context-pack 128 OK; check-lint-instructions 87 OK (run alone, sequentially); measure-context check exit 0; lint-instructions exit 0; test file sha256 37977ff7…d7d3 byte-identical to d646300, 11 identities equal the red digest, no skip/xfail, no amendment; rework documentation-only exemption accepted (contract suite covers the touched texts and accepts any record number); no diff under scripts/validate-contracts.sh, tests/ or scripts/log-step.sh since e732e29; git diff --check clean; no sav+token/cost/time wording and no planning identifiers in added USAGE, scripts index or capability lines; the full validator, staging and golden runs were not rerun (by instruction; recorded evidence 880/0/2, 318 OK predates the documentation-only rework); the suite's subprocess left scripts/__pycache__, removed
         validation: proposals — Do Now: none; Do Later: 1 (integrating the stack onto main conflicts in six files and moves the inventory counts); Optional: 2 (solo full-validator run before integration, runbook note on the linked-worktree store location); full text returned to the orchestrator as the proposals delta
  branch: docs/bounded-output-delivery
  base_branch: feat/capture-output-guidance
  base_commit: b8dac00e725b67324ef8f01d0f7cb449159fd428
  commits: bdfdc2d939b129f4051de17799e8d39d5de52378, d646300b99f97144f1949e030aa90dccc636ae0c, 3df9ed37634cd6d6494e5eda498428dfbfbb1f02, 56399ac865aca433d683ede6791d222ca307c847, bb9fb477a483591251301da16374f51fef1f14ff, 914e3fc433e0aed910c173eec29dbc46a69f6ec7, 8197a80d33c5d34319d89685f43d10b2819e660d, 2b09cedf03e537a75607fc8eb36fb1abee9f5ed8, ea966b067631afb10a8c8f4e64194204e138902e, ee31585cb2d9e03d875b1b76f397f59800b695a6, 18708bb24e9c40a7c95557749c98643311b665ea, 42be61f68edaf05b45487a1a7626dba20511b992
  pr: https://github.com/AlekseiChirkov/orchestrail/pull/224

## Model Selection

selection: complete
provider: anthropic (Claude Code session; the Orchestrator spawns workers through its sub-agent tool)
mode: session default for every leaf — parent-directed conservative path; no `Model (Claude)` value is written and no `Model (Codex)` column is added
catalog: ~/.config/orchestrail/model-catalog.md
catalog_refreshed: 2026-11-09 (dated notice, 24 days old)
support: unknown — exact identities, context windows and tool bounds of candidate workers were not directly observed on 2026-12-03 (the sub-agent tool exposes only the aliases sonnet, opus, haiku and fable); every catalog model is `harness-unavailable`
fallback: owner configuration names only `openai/gpt-6.1-terra` with effort `high`; it is cross-provider for the Claude column, and below the quality floor 5 of T-01, T-02, T-04 and T-05 (helper status `stopped`, "Configured fallback has known incompatibilities: quality-below-floor"); for T-03, T-06 and T-07 the helper returns it as preliminary
recovery: add an Anthropic fallback profile (and a quality-floor-5 profile) to `~/.config/orchestrail/model-fallback.json`, or record observed worker identities, then rerun bulk `/discovery-select-model`
economics: no qualified comparable-task cost evidence; `cost_comparisons` empty
actual execution identity and effort: unobserved
- T-01: session default, no verified or preliminary recommendation (floor 5, `core-invariant`, traits heavy-reasoning; scores C4 A2 V3 R4 Ver3 Crit2 RW4), reasoning recommendation high (owner-configured fallback effort; preliminary, support unverified), description_sha256: faa34012aa84bba16f0227ddcbf98cec7458c2278144237e4a381098a512a283, row_sha256: d2ad15608b4afd1e63060d2a32a14b87a12cb65fb68f3d2c87adc72d3fa46dde
- T-02: session default, no verified or preliminary recommendation (floor 5, `core-invariant`, traits heavy-reasoning; scores C4 A2 V3 R4 Ver3 Crit2 RW3), reasoning recommendation high (owner-configured fallback effort; preliminary, support unverified), description_sha256: fd6fa8b4c983820727bdac052b88b1d2a19be58333005beb1dc364c6d1dd8d5e, row_sha256: 74ca8b8a4b6ebb4492cce53fdf2126c13f55ce5a86cd226f4261f88630eae5cd
- T-03: session default; the helper's preliminary fallback `openai/gpt-6.1-terra` is not written to the Claude column (floor 2, no hard category; scores C3 A2 V2 R3 Ver3 Crit2 RW3), reasoning recommendation high (owner-configured fallback effort; preliminary, support unverified), description_sha256: 3f8ad0fd90596df0502c25408dad2c99b1470bec40c4464a3bda9d614135b713, row_sha256: 0a9928d8f137f151596adffc2059ddcb65dc8121c0e996ba2206675d0d55f3c9
- T-04: session default, no verified or preliminary recommendation (floor 5, `core-invariant`, traits heavy-reasoning; scores C3 A2 V3 R4 Ver3 Crit2 RW3), reasoning recommendation high (owner-configured fallback effort; preliminary, support unverified), description_sha256: 56b1d4c2855bb0dc4196450fcfd01bff03f57d85e19e8ae15779836ef97d814e, row_sha256: a0274800738812ebf252f7b5bd41201a06890914afcc6d656a80373ded0e3b79
- T-05: session default, no verified or preliminary recommendation (floor 5, `security`, traits heavy-reasoning; scores C4 A3 V4 R4 Ver3 Crit4 RW4), reasoning recommendation high (owner-configured fallback effort; preliminary, support unverified), description_sha256: bc260af636087413f1a1236c6555fad054ee919b30f48fae57ce6fd0763bb48b, row_sha256: f636c286fe28ed7809c2dadd9433bf2d0e04a47cf9a74c48f4548fc75bfddc6f
- T-06: session default; the helper's preliminary fallback `openai/gpt-6.1-terra` is not written to the Claude column (floor 2, no hard category; scores C2 A1 V3 R3 Ver4 Crit3 RW2), reasoning recommendation high (owner-configured fallback effort; preliminary, support unverified), description_sha256: 1472e081fd690748809d17d2dad05479fb734ca9623e7a0810786b16be2b65cd, row_sha256: 795d02415407de639b3d3785a295d3716b7d503325cfc344ea360a1b61cafd0e
- T-07: session default; the helper's preliminary fallback `openai/gpt-6.1-terra` is not written to the Claude column (floor 2, no hard category; scores C2 A2 V4 R2 Ver4 Crit2 RW2), reasoning recommendation high (owner-configured fallback effort; preliminary, support unverified), description_sha256: d3e5348e6ee438432bfc76241619a06c53d09c2a15af6f56fce7ede036267687, row_sha256: 0a3db83c7dabfb846b678b479cb0cce1739c9f604f2ab92ad9c77e2ffb08bf18

## Solution Design

### Variants

→ archived to state-archive.md

### Decision
Variant 1. It is the specification's contract (Scope 1, C-1, C-8 seams, C-9 file list), matches the existing optional-helper pattern (ADR-0001 optional runtimes, ADR-0034 context packs, single-file `hooks/git_rails.py`), and keeps every fault seam in one module. Deliver it in seven sequential leaves: capture run, interruption and faults, parsers, retrieval, hook recognition, rule and workflows, documentation and gates.

adr: triggered (new optional helper, store location, exit mapping, refusal policy, hook wrapper recognition) — no provisional record during Discovery; the delivery leaf writes the Accepted ADR required by REQ-57 with the C-9 content and the next free number at implementation time.

design-basis: v1 local:adr/index.md=ba0f88790d7514be5a6414595fc76cc1b626e221568a36bffba03a85ef323a4a; local:principles/architecture.md=0d3c81b3aa7c0a3bae451ddfbb9701e8e8c5bf261f5c1197b255e95118a783c8; local:principles/coding.md=b5cf4c24c7b142ec9226198cb663dfc2692881c76d2deb90fb41a29019215d93; local:principles/domain.md=8d6bf46dd7b2a7287aa40d4f8f19b7bc6178179a0eab5d294bcee372f226bf55; spec:016-bounded-tool-output.md=30940966ea4ca7a00a224304bd35ca9573721166285eeb7c36aabb1e2f44ebb8

### Autonomous Decision
| Variant | Simplicity | Reversibility | Codebase fit | Testability | Blast radius | Total |
|---|---|---|---|---|---|---|
| Variant 1 | 4 | 5 | 5 | 5 | 4 | 23 |
| Variant 2 | 3 | 4 | 4 | 4 | 3 | 18 |
| Variant 3 | 3 | 5 | 2 | 1 | 4 | 15 |

**Winner:** Variant 1 — the specification's exact file and seam contract with the established single-engine optional-helper pattern.
**Anti-overengineering check:** passed — no abstraction beyond the specification's named seams; Variant 2's module split solves no current problem stated in the task.
**Evidence:** spec 016 Scope, C-1, C-8, C-9 and Notes → Rejected alternatives; ADR-0001 and ADR-0009 Decision 6 (optional standard-library runtimes); ADR-0034 (context-pack launcher and engine); ADR-0017 Decision 6 (named wrapper recognition); `.ai/principles/architecture.md` P1, P3, P6, P7, P9, P10.

### Scope
#### In
- Optional capture helper with `run`, `read`, `verify` and `limits`, the artifact store, manifest, preview, parsers, exit mapping, refusals and disable switch (spec 016 Scope 1–7).
- Git-rails recognition of the literal capture-wrapper form in registered projects (C-6).
- `rules/contract-output.md` and its citation and section-selected loads in five workflows (C-4, C-5).
- Standalone acceptance suite, knowledge base, documentation and an Accepted ADR (C-8, C-9).
#### Out
- Git and gh commands through the helper, orchestrator inspections and delta rendering (spec 015), evidence reuse (017), repair policy (019), parallel scheduling (027), 013 evidence formats, 006 telemetry objects and any savings claim or paid run.
- Automatic deletion, retention and pinning; preview masking; interleaved logs; progress output; interactive input; Windows; hook enforcement of helper use.

### Rejected

→ archived to state-archive.md

### Off-limits
- No change to `scripts/validate-contracts.sh` or any file under `tests/`, including `tests/golden` expected results and `tests/git-rails.sh`.
- No change to `scripts/log-step.sh`, the run-log contract, runbook command values, permission files, harness truncation behaviour, or deployed copies under `~/.claude` and `~/.codex`.
- No change to `workflows/spec-run.md`, the orchestration rules, or the checkpoint and delta rules owned by the orchestrator-overhead specification.
- No change to status vocabularies, protected sections, test-first order, stops, or hook behaviour outside the named capture wrapper.
- No helper code path that deletes a published artifact, reruns a child, opens a network connection, or emits a key containing `token`, `cost`, `price` or `cache`.

### Invariants
- `run` starts its child at most once per invocation under every capture, parsing, rendering or publication failure.
- The whole preview never exceeds the limit, and the preview limit never cuts stored bytes.
- The command outcome and the capture status are recorded and reported independently; `exit:0` with incomplete capture is never a pass.
- A published artifact is immutable except for complete `reads.jsonl` appends and repair of an incomplete trailing record.
- `read` and `verify` emit artifact data only after the whole stored stream matches its manifest.
- Arguments carrying a git, gh or log-step word are refused before any Git lookup or launch; Git, gh and logging keep their native paths.
- The helper is optional: when disabled, refused before launch or unavailable, workers use the existing authorized native path.

### Acceptance Criteria
- Every fixture criterion of spec 016 (AC-01–AC-33, AC-36, AC-38–AC-40) passes in `python3 -I scripts/check-capture-output.py`, each written and observed failing (or, for pins, passing) before its implementation.
- The delivered tree passes the unchanged `bash scripts/validate-contracts.sh`, `bash scripts/measure-context.sh check --root .`, `python3 -I scripts/lint-instructions.py` and `python3 -I tests/golden-runs.py`, with no diff under `scripts/validate-contracts.sh` or `tests/` since the first leaf's base commit.
- Staging the declared adapters produces both `rule-contract-output/SKILL.md` files byte-identical to `rules/contract-output.md`.

### Description Amendments
- 2026-12-03 — The output rule adds one canonical name to the two closed standalone instruction-suite rule inventories.
- Original: The rule leaf stages its output acceptance cases and instruction changes.
- Amended: It also stages the exact additive `contract-output` expectations in `scripts/check-lint-instructions.py`. Existing assertions, the default validator and deployment scripts are preserved.
- 2026-12-03 — The capture-wrapper capability line added by the git-rails step sits inside the byte prefix of `harness/claude/capabilities.md` that the instruction suite pins.
- Original: The pinned prior-text digest of the Claude capability record covers the unchanged prefix.
- Amended: The output-rule step amends that check to remove the single known `capture-wrapper:` line (asserted exactly once inside `## git-rails`) before hashing, keeping the original length and digest pinned. Orchestrator decision (option A); the git-rails step's validation did not run that suite.

## Execution Report

All seven planned leaves have an independent atomic review on the stacked branches. Each
leaf kept its test-only RED commit separate from its implementation; recorded pins were
observed passing before the change and frozen with the RED set. The orchestrated Step 4
progress blocks above are the source of this report, because `/spec-run` replaces
`/execution-execute`. There are no composites and no deferred, blocked or not-reached rows.

| Leaf | Status | Scope evidence |
| --- | --- | --- |
| T-01 | reviewed | 43 capture-run checks (limit sweep, byte accounting, refusals, store safety, exit mapping, determinism); reviewed at 05b55a5. |
| T-02 | reviewed | 59 checks with 14 RED and 2 pins for timeout, signal forwarding, write-error accounting, unpublished and internal-error paths; reviewed at 8d9a22c. |
| T-03 | reviewed | 79 checks with 18 RED and 2 pins for the four parsers, auto-selection, counts, long lines and the diagnostics block; reviewed at cb11405. |
| T-04 | reviewed | 116 checks with 36 RED and 1 pin for read, verify, strict manifest, read log lock and repair; reviewed at 48a4eb3. |
| T-05 | reviewed | 140 capture checks (11 RED, 13 pins) and the git-rails suite 2336 OK; reviewed at 2d5b65f. |
| T-06 | reviewed | 156 capture checks, 87 instruction checks, 288 tiering checks, meter and workflow-instruction checks; reviewed at 77275e3. |
| T-07 | reviewed | 167 capture checks, 128 context-pack checks, golden runs 318 OK, staging preflight 880/0/2; reviewed after rework at bb9fb47. |

spec-run: proposals retained for post-delivery review; no application. Do Now: 0. Do Later
open: 0 (the T-02 launcher usage item was closed by T-04; the T-03 record-memory fixture was
closed by the T-04 pin; the T-05 residual-risk notes were delivered by T-07; the T-07
integration onto main was done by the integration merges ending at ea966b0). Optional
retained: 19 (T-01: 4, T-02: 2, T-03: 3, T-04: 4, T-05: 1, T-06: 3, T-07: 2); the
two T-05 residual-risk proposals were delivered in the capability record.

Integrated stack tip: ea966b0 on `docs/bounded-output-delivery`, merged with `origin/main`
(checkpoint delivery). Fast suites on the integrated tip (2026-12-03, MISE_PYTHON_VERSION=3.12.16):
check-capture-output 167 OK; check-context-pack 128 OK; check-lint-instructions 87 OK;
check-context-tiering 288 OK; lint-instructions, measure-context check and
tests/workflow-instructions.py exit 0.

## Improvement Proposals (T-01)

### Do Now
None

### Do Later
None

### Optional
1. Close the staging directory descriptor in `create_staging` when `fchmod` or file creation fails after `os.open`, before `remove_staging` (`scripts/capture-output.py:493-502`).
   Outcome (2026-12-03): applied in 01b70c1 (RED case in f470e56): `create_staging` and `create_file` close every opened descriptor before removing the staging entries.
2. Cap the diagnostic `<detail>` itself at 200 UTF-8 bytes instead of truncating the whole line at 400 characters (`scripts/capture-output.py:117`).
   Outcome (2026-12-03): applied in 01b70c1 (RED case in f470e56): `capped_detail` cuts the detail at 200 UTF-8 bytes on a character boundary; specification C-2 states it.
3. Replace the "F1:" and "F3:" docstring prefixes in the capture suite with plain descriptions (`scripts/check-capture-output.py:555`, `:1263`).
   Outcome (2026-12-03): applied in c79b18d: both suite docstrings carry plain descriptions.
4. Reword "no parser is available yet" and "records are not rendered yet" when the parser subtask changes those functions (`scripts/capture-output.py:84`, `:323`).
   Outcome (2026-12-03): closed earlier (the parser and preview subtasks replaced both texts; neither occurs in `scripts/capture-output.py`).

## Improvement Proposals (T-02)

### Do Now
None

### Do Later
- Launcher usage comment: the usage line in the `scripts/capture-output.sh` header does not list `--timeout-seconds`; update it in the subtask that owns the launcher.
  Outcome (2026-12-03): closed earlier (the retrieval subtask added `--timeout-seconds` to the launcher usage line).

### Optional
- Loop-escape fallback (`settle()` and the except branch of `launch_and_supervise` in `scripts/capture-output.py`): when an exception escapes the drain loop itself, keep enforcing the deadline and a second interrupting signal, and read-and-discard the pipes instead of closing them, so a still-writing child is not ended by a broken pipe. Probe evidence: an 8 s sleeper under `--timeout-seconds 2` ran 9 s and was reported `exit:0`; a 1 MiB writer ended with exit 120 after the pipes were closed. No declared fault seam reaches this path.
  Outcome (2026-12-03): applied in 01b70c1 (RED cases in f470e56): `settle` reads and discards both pipes without a selector, keeps the pipes open, and still enforces the deadline and a second interrupting signal.
- Late interrupting signal: record `interrupted_by` only while a forward can still reach the unreaped child, so a signal arriving between reaping and handler restoration does not override a timeout that already fired or turn a normal end into 128 + n.
  Outcome (2026-12-03): applied in 01b70c1 (RED cases in f470e56): a signal is recorded and forwarded only while the child is not yet reaped; specification C-3 states it.

## Improvement Proposals (T-03)

### Do Now
None

### Do Later
- Memory fixture for many records: the records half of the 64 MiB peak-memory criterion (one 64 MiB stdout stream of short `FAILED test_example.py::test_item` lines selecting `pytest@1`, peak RSS below 32 MiB, byte-exact stored stream) had no owning leaf; the existing memory case writes a single record, so the record cap in `parse` is never exercised. Assigned by the orchestrator to the retrieval subtask, which owns the read half of the same criterion. Probe evidence at cb11405 with `--parser pytest@1`: records=1973760, shown=72, next=stdout:2448, peak RSS 19.9 MiB.
  Outcome (2026-12-03): closed earlier (the retrieval subtask pinned `test_parsing_many_short_records_stays_below_memory_bound`).

### Optional
- Unpublished header after parsing (`report_unpublished` in `scripts/capture-output.py`): when publication fails after `parse` has updated the diagnostics, the header shows `records=<n> shown=0 … next=none`; either report `next` as the first record or document that an unpublished preview never points into stored bytes.
  Outcome (2026-12-03): applied as documentation: specification DM-4.1 states that an unpublished preview has `shown` 0 and `next` `none`; the `report_unpublished` docstring says so in 01b70c1, and f470e56 pins it (`test_unpublished_preview_after_parsing_points_into_no_stored_bytes`).
- Validator duplicate summary lines (`Collector.visit`): a repeated `  Passed:`, `  Failed:` or `  Skipped:` line after the last `=== Contract Validation ===` takes the first value; DM-5 also says duplicate numeric fields within a summary are unknown — record which reading applies.
  Outcome (2026-12-03): applied in 01b70c1 (RED case in f470e56) after the owner decided Q-07 ("duplicates are unknown"): a repeated count line after the last heading makes that count unknown; the specification DM-5 parser row states it.
- Type `scan_lines`'s `visit` parameter as `Callable[[int, int, str], None]` instead of `Any`.
  Outcome (2026-12-03): applied in 01b70c1.

## Improvement Proposals (T-04)

### Do Now
None

### Do Later
None

### Optional
- Response file crash window (`create_response` in `scripts/capture-output.py`): a reader killed between creating `.read-<hex>` and unlinking it leaves a private file in the store that nothing removes; open the response with `O_TMPFILE` on the store descriptor where the platform supports it, keeping the named create-and-unlink path as the fallback.
  Outcome (2026-12-03): applied in 01b70c1 (RED cases in f470e56): `create_response` opens the response with `O_TMPFILE` and falls back to the named create-and-unlink path only when unnamed files are unsupported; specification C-3 states it.
- Response write failure detail (`check_stream` in `scripts/capture-output.py`): an `OSError` while writing the private response (for example `ENOSPC` in the store) is reported as `io-error: a stored stream cannot be read`; give response-write failures their own detail so the stored artifact is not implied to be unreadable.
  Outcome (2026-12-03): applied in 01b70c1 (RED case in f470e56): a response write failure is `io-error` with its own detail; specification C-3 states it.
- Spec label in the suite (`RetrievalCase.read_records` docstring in `scripts/check-capture-output.py`): replace "DM-7 records" with a plain description such as "read-log records".
  Outcome (2026-12-03): applied in c79b18d.
- Lock-wait assertion (`test_read_waits_for_a_held_log_lock`): the waiting check depends on a 1.5-second sleep; also assert that the log still holds exactly one record while the lock is held, so a slow start cannot satisfy the case without the read actually waiting.
  Outcome (2026-12-03): applied in c79b18d: the case also asserts that the log holds exactly one record while the lock is held.

## Improvement Proposals (T-05)

### Do Now
None

### Do Later
- Residual-risk documentation, assigned by the orchestrator to the delivery subtask: in `harness/claude/capabilities.md`, (a) record as an X1 example that outside the wrapper `bash <other script> … bash -c 'git status'` stays allowed because the nested string is not a git program word; (b) extend X12 to say the prefilter also matches only the literal `capture-output.sh` text, so JSON-escaped letters in the name skip the core (deliberate evasion, outside the threat model); (c) add to the `capture-wrapper:` line that an event naming `capture-output.sh` anywhere, the description included, gets the core's ordinary decision, so an opaque form in it (`bash -c "$CMD"`, `… | bash`) denies in a registered project as it does with a git word.
  Outcome (2026-12-03): closed earlier (the delivery subtask recorded all three notes in the capability record).

### Optional
- Spec label in the suite (`HookRecognitionTests` docstring in `scripts/check-capture-output.py`): replace "F4:" with a plain description, as earlier leaves were advised for F1, F3 and DM-7.
  Outcome (2026-12-03): applied in c79b18d.

## Improvement Proposals (T-06)

### Do Now
None

### Do Later
None

### Optional
- Spec AC-32 / C-5 row 3b case: the delivered `green` item keeps the original lowercase "run" after the list label (orchestrator reading R1), while row 3b's quoted text starts with "Run". Record through /spec-sync that AC-32's normalized comparison treats that sentence-initial case as equivalent.
  Outcome (2026-12-03): closed earlier (the specification sync recorded the lowercase reading in C-5 row 3b and AC-32).
- The `capture-wrapper:` line in `harness/claude/capabilities.md` (`## git-rails`) is now excluded from the prior-text digest, and the capture suite only asserts that it appears once inside `## git-rails`; consider pinning its exact text (or a digest) in `scripts/check-capture-output.py` so content drift is caught.
  Outcome (2026-12-03): applied in c79b18d: `test_capture_wrapper_line_keeps_its_recorded_text` pins the line's byte size and SHA-256 digest.
- `python3 -I scripts/check-lint-instructions.py` gave 3 errors in a run that overlapped `python3 -I scripts/check-capture-output.py`, and passed 87/87 alone; capture the error text in a future overlapped run and harden the affected cases or document "run alone" in the runbook.
  Outcome (2026-12-03): applied in c79b18d: reproduced as the 15-second subprocess timeout of the full-tree lint runs under concurrent load; the limit is now a 120-second hang guard.

## Improvement Proposals (T-07)

### Do Now
None

### Do Later
- Integration onto main: the stack is based on `e732e29`, and `main` now contains the checkpoint delivery. A trial `git merge-tree main HEAD` reports content conflicts in `.ai/adr/index.md`, `.ai/memory/architecture.md`, `.ai/memory/progress.md`, `.ai/principles/domain.md`, `scripts/README.md` and `scripts/check-lint-instructions.py`. When merging, keep the index rows in order 0035 then 0036, recompute the architecture inventory counts from the merged tree, keep both rule inventories in `scripts/check-lint-instructions.py`, and rerun the capture, context-pack and lint-instructions suites on the merged result.
  Outcome (2026-12-03): closed earlier (the integration merges ending at ea966b0 and the final tip 42be61f resolved these conflicts).

### Optional
- Run the full `bash scripts/validate-contracts.sh` alone on the final integrated tree before integration; the recorded 880/0/2 came from the staging preflight while another session's validator was running on the host, and it predates the documentation-only rework.
  Outcome (2026-12-03): closed earlier (run alone on the final tip 42be61f: 895 passed, 0 failed, 2 skipped).
- Runbook `### Manage captured output`: state explicitly that in a linked worktree `<git-common-dir>` is the main checkout's `.git`, so captures made from a scratch or orchestrated worktree land in the primary checkout's `.git/orchestrail-output/` and survive removal of that worktree.
  Outcome (2026-12-03): applied in ae7e80f.

## Contract Check

contract-format: exact

Checked on the integrated stack tip ea966b067631afb10a8c8f4e64194204e138902e (branch
`docs/bounded-output-delivery`, merge base with main 5ed94179ede9413e4424401cfcc53ae4313664dc)
and rechecked on the final tip 42be61f68edaf05b45487a1a7626dba20511b992, merged again with
main at 5697482ec33420e70a4e04ef1d26bc5b97942487. Between the two tips only `.ai/` records
changed (main's checkpoint archival and this task's records); the product files are identical.
This delivery's own diff is `git diff 5697482 42be61f`.

### Invariants

| Invariant | Status |
| --- | --- |
| `run` starts its child at most once per invocation under every capture, parsing, rendering or publication failure. | PASS: `launch_and_supervise` holds the only `subprocess.Popen` of the child; the loop-escape path `settle` closes pipes and waits without relaunching; `test_publish_failure_prints_unpublished_preview_and_runs_child_once`, `test_parse_failure_is_internal_error_and_keeps_child_exit` and `test_store_write_error_drains_full_pipes_and_waits_for_child` pass in the 167-test suite on the integrated tip. |
| The whole preview never exceeds the limit, and the preview limit never cuts stored bytes. | PASS: The limit sweeps (`test_sweep_*`, `test_records_sweep_matches_oracle_at_every_limit`, `test_whole_layout_boundary_and_one_byte_more`) and the byte-accounting cases (`test_store_location_and_modes_and_byte_accounting`, `test_alternating_large_writes_on_both_pipes_are_exact`) pass; stored streams are written before and independently of `layout_body`. |
| The command outcome and the capture status are recorded and reported independently; `exit:0` with incomplete capture is never a pass. | PASS: `command_status` and `capture_status_of` are computed separately and both reach the manifest and preview header; the launcher maps an incomplete capture of a zero exit to 125; the `## Reading output` Outcome line of `rules/contract-output.md` forbids treating it as a pass; `test_short_write_then_no_space_keeps_prefix_and_reports_partial` passes. |
| A published artifact is immutable except for complete `reads.jsonl` appends and repair of an incomplete trailing record. | PASS: The only unlink calls remove this invocation's staging files and the unnamed read response; `record_read` appends under `flock` and truncates only an incomplete tail; `test_earlier_artifacts_stay_identical_across_every_subcommand`, `test_partial_append_is_repaired_by_later_readers` and `test_incomplete_trailing_fragment_is_repaired` pass. |
| `read` and `verify` emit artifact data only after the whole stored stream matches its manifest. | PASS: `retrieve` copies the requested slice into a private unlinked response while `check_stream` hashes the whole stream, and calls `emit_response` only after size and digest match; `test_changed_missing_and_corrupt_artifacts_print_nothing` and `test_strict_manifest_schema_violations_are_corrupt` pass. |
| Arguments carrying a git, gh or log-step word are refused before any Git lookup or launch; Git, gh and logging keep their native paths. | PASS: `prelaunch` raises `git-command-refused` and `log-step-refused` before the first `git_read`; `test_refusal_words_refuse_before_any_git_call` and `test_delimiter_joined_words_capture_normally` pass; the hook additionally denies wrapped Git in registered projects (`test_hook_denies_wrapped_runbook_git_status`). |
| The helper is optional: when disabled, refused before launch or unavailable, workers use the existing authorized native path. | PASS: The disable switch refuses with `disabled` and `started=no` (exit 125); the launcher prints `python-unavailable: started=no` without Python 3.11; the `## Capture` Not started line of the rule directs workers to the native path; `test_disable_switch_values_refuse_or_capture` and `test_missing_python_prints_launcher_line` pass. |

### Acceptance Criteria

| Criterion | Status |
| --- | --- |
| Every fixture criterion of spec 016 (AC-01–AC-33, AC-36, AC-38–AC-40) passes in `python3 -I scripts/check-capture-output.py`, each written and observed failing (or, for pins, passing) before its implementation. | PASS: 167 tests OK on the integrated tip (2026-12-03, MISE_PYTHON_VERSION=3.12.16); every leaf recorded a RED digest observed failing on assertions, and every leaf validator re-observed RED independently against the pre-change tree from `git archive`; pins were observed passing before their change and frozen with the RED set. |
| The delivered tree passes the unchanged `bash scripts/validate-contracts.sh`, `bash scripts/measure-context.sh check --root .`, `python3 -I scripts/lint-instructions.py` and `python3 -I tests/golden-runs.py`, with no diff under `scripts/validate-contracts.sh` or `tests/` since the first leaf's base commit. | PASS: On the final tip 42be61f68edaf05b45487a1a7626dba20511b992, each run alone with MISE_PYTHON_VERSION=3.12.16: `bash scripts/validate-contracts.sh` 895 passed, 0 failed, 2 skipped (exit 0; also 895/0/2 on ea966b0); `python3 -I tests/golden-runs.py` 318 tests OK in 654 s with pytest 9.2.0 provisioned; `bash scripts/measure-context.sh check --root .` "Instruction check: passed" and `python3 -I scripts/lint-instructions.py` exit 0. `git diff 5697482 42be61f -- scripts/validate-contracts.sh tests/` is empty (the merge base with main, as AC-34 allows; the two `tests/fixtures/validator-runtime/source_guard*` changes since e732e29 come from main's checkpoint delivery). |
| Staging the declared adapters produces both `rule-contract-output/SKILL.md` files byte-identical to `rules/contract-output.md`. | PASS: The T-07 staging gate (`scripts/sync.sh --from <worktree> --stage <empty directory>`, exit 0) found both staged skills byte-identical; `rules/contract-output.md` and `scripts/sync.sh` are unchanged since that gate (only `scripts/setup-new-project.sh` changed, through main). |

### Off-limits

| Constraint | Status |
| --- | --- |
| No change to `scripts/validate-contracts.sh` or any file under `tests/`, including `tests/golden` expected results and `tests/git-rails.sh`. | PASS: `git diff --stat 5ed9417 HEAD -- scripts/validate-contracts.sh tests/` is empty. |
| No change to `scripts/log-step.sh`, the run-log contract, runbook command values, permission files, harness truncation behaviour, or deployed copies under `~/.claude` and `~/.codex`. | PASS: No diff under `scripts/log-step.sh`, `rules/contract-run-log*.md` or `rules/procedure-run-log.md`; the runbook diff only adds the suite note and `### Manage captured output`; under `harness/` only the capability record gains the `capture-wrapper:` line; staging used an empty scratch directory and left the operator home untouched (T-07 gate record). |
| No change to `workflows/spec-run.md`, the orchestration rules, or the checkpoint and delta rules owned by the orchestrator-overhead specification. | PASS: `git diff 5ed9417 HEAD` touches none of `workflows/spec-run.md`, `rules/contract-orchestration*.md`, `rules/protocol-orchestration-escalation.md`, `rules/contract-checkpoint*.md` or `rules/contract-delta-*.md`; the only rule change is the new `rules/contract-output.md`. |
| No change to status vocabularies, protected sections, test-first order, stops, or hook behaviour outside the named capture wrapper. | PASS: The five workflow diffs only insert text and one `loads:` entry each (every removed line is re-added with its words in order); the hook adds the wrapper branch and the C-6 prefilter extension; the 13 hook pins and 39 base-versus-changed probe events keep every unregistered and non-wrapper decision. Events that name `capture-output.sh` now reach the core as C-6 requires, so an opaque form in such an event denies in a registered project; this is recorded as a residual risk in the capability record. |
| No helper code path that deletes a published artifact, reruns a child, opens a network connection, or emits a key containing `token`, `cost`, `price` or `cache`. | PASS: The engine imports only standard-library modules without `socket` or URL clients; unlink and rmdir touch only staging entries and the read response; one child launch per `run`; `test_json_keys_exclude_accounting_words` and `test_engine_imports_standard_library_only` pass. |

## Code Review

### Findings

1. `scripts/capture-output.py:44` and `:1027` — `LIMIT_RE = re.compile(r"^[0-9]{1,12}$")` is applied with `.match`, and `$` also matches before a trailing LF, so `--limit-bytes $'8192\n'` is accepted while REQ-23 requires a decimal integer of 1–12 digits; `TIMEOUT_RE` and the reader grammars already use `fullmatch`. Use `fullmatch` here too. Severity: optional.
2. `hooks/git-rails.sh:62` and `hooks/git_rails.py` (`Walker.shell`) — any event naming `capture-output.sh`, even only in its description, now reaches the core, so an opaque form in that event (`bash -c "$CMD"`, `… | bash`) denies in a registered project where it was allowed before. C-6 requires this prefilter extension, the T-05 validator recorded it and the capability record documents it as a residual risk; no change is needed beyond keeping that record. Severity: optional.
3. Retained leaf proposals — the 19 Optional items under `## Improvement Proposals (T-01)` to `(T-07)` remain open for post-delivery review (staging descriptor leak, diagnostic detail cap, spec labels in suite docstrings, loop-escape deadline, late signal, unpublished header pointer, validator duplicate summary lines, response crash window and write-failure detail, lock-wait timing, row 3b case reading, unpinned capture-wrapper line, overlapped-suite sensitivity, solo validator run, linked-worktree store note). Severity: optional.

External observations, not defects of this delivery:
- `scripts/check-controller-step.py` passes 156/156 under the system Python 3.14 but fails under Python 3.12 with `NameError: name 'Context' is not defined` at `scripts/controller-step.py:739`; it is pre-existing on main (checkpoint delivery) and outside this task's scope.
- `origin/main` advanced after the first integration merge (526fdf8 and 5697482 archive the checkpoint delivery) and conflicted in `.ai/memory/progress.md`. Resolved: the Orchestrator merged main through the whole stack again (final tip 42be61f, both progress entries kept), and `git merge-tree --write-tree origin/main 42be61f` is now clean.
- The golden runs and the full validator were rerun alone on the final tip 42be61f (318 OK; 895/0/2), replacing the pre-integration evidence (318 OK; staging preflight 880/0/2).

### Summary

0 critical, 0 important, 3 optional. The engine, launcher, hook recognition, rule and
workflow insertions match the chosen single-engine design and the C-1 to C-6 contracts. Tests
were audited as code: every leaf kept its RED commit test-only, the frozen suite file is
byte-identical to each RED commit, the two recorded amendments (`check-lint-instructions.py`
inventories and the capability prefix pin) correct tests made wrong by spec-required content,
not by implementation convenience, and no skip or xfail was added beyond two Linux-only
resource conditions.

## Issue List

Split applied automatically under the `/spec-run` override: approve `critical` and
`important`, defer `optional`.

### Approved

None

### Deferred

1. Strict `--limit-bytes` grammar (`scripts/capture-output.py:44`, `:1027`) — optional; use `fullmatch` so a trailing LF is a usage refusal.
2. Wrapper-name prefilter forwarding (`hooks/git-rails.sh:62`) — optional; spec-required by C-6 and documented as a residual risk.
3. Retained leaf proposals (19 Optional items, T-01 to T-07) — optional; kept for post-delivery review.

## Fix-Tasks

fixes-created: complete
fixes-count: 0
Created: none

## Deferred

(none)

## Deferred Resolution

Resolved on 2026-12-03 by owner instruction ("fix the bug, apply all proposals, then move the
spec to completed") on the follow-up branch `fix/bounded-output-follow-ups`, based on main at
868f847. The three items formerly listed under `## Deferred`:

- [1] Strict `--limit-bytes` grammar — fixed test-first: f470e56 adds the failing cases (a
  limit, timeout or reader value with a trailing line feed is `usage`), 01b70c1 matches
  `LIMIT_RE` with `fullmatch`. Specification C-1 now states that every value grammar matches
  the whole argument and lists the `--limit-bytes` form.
- [2] Wrapper-name prefilter forwarding — accepted by the owner as the documented residual risk
  on the `capture-wrapper:` line of `harness/claude/capabilities.md`; no behaviour change.
  c79b18d pins that line's exact size and SHA-256 digest
  (`test_capture_wrapper_line_keeps_its_recorded_text`), so any drift of the recorded risk
  fails the capture suite.
- [3] Retained leaf proposals (19 Optional items) — each is now applied or was already closed;
  the outcome is recorded under its proposal in `## Improvement Proposals (T-01)` to `(T-07)`.
  Applied: 01b70c1 (RED cases in f470e56) for the engine items, c79b18d for the suite items,
  ae7e80f for the runbook note. Q-07 was resolved by owner decision ("duplicates are
  unknown").

Follow-up verification (2026-12-03, MISE_PYTHON_VERSION=3.12.16): check-capture-output 183
OK; check-lint-instructions 87 OK; check-context-pack 128 OK; check-context-tiering 288 OK.
The specification was reconciled (DM-4.1, DM-5, C-1, C-2, C-3, Q-07 and the change log; no
identifier added, removed or renumbered) and moved to
`.ai/specs/completed/016-bounded-tool-output.md`.

## Final Verification

verification-record: {"commands":[{"argv":["bash","scripts/validate-contracts.sh"],"exit_code":0,"stdout":"=== Contract Validation ===\n  Passed: 895\n  Failed: 0\n  Skipped: 2\n\nAll required contracts valid.\n","stderr":""},{"argv":["/tmp/claude-1000/-home-scareface-Documents-projects-alterra-orchestrail/992277b8-4a42-49ee-a890-d3e821cbeb0f/scratchpad/pytest-venv/bin/python","-I","tests/golden-runs.py"],"exit_code":0,"stdout":"","stderr":"Ran 318 tests in 653.713s\n\nOK\n"},{"argv":["python3","-I","scripts/check-capture-output.py"],"exit_code":0,"stdout":"","stderr":"Ran 167 tests in 99.466s\n\nOK\n"},{"argv":["python3","-I","scripts/check-context-pack.py"],"exit_code":0,"stdout":"","stderr":"Ran 128 tests in 23.258s\n\nOK\n"},{"argv":["python3","-I","scripts/check-lint-instructions.py"],"exit_code":0,"stdout":"","stderr":"Ran 87 tests in 77.848s\n\nOK\n"},{"argv":["python3","-I","scripts/check-context-tiering.py"],"exit_code":0,"stdout":"","stderr":"Ran 288 tests in 56.538s\n\nOK\n"},{"argv":["python3","-I","scripts/lint-instructions.py"],"exit_code":0,"stdout":"info reserved-names-absent claude\ninfo reserved-names-absent codex\n","stderr":""},{"argv":["bash","scripts/measure-context.sh","check","--root","."],"exit_code":0,"stdout":"Instruction check: passed\n","stderr":""},{"argv":["python3","tests/workflow-instructions.py"],"exit_code":0,"stdout":"","stderr":""}],"coverage":"Changed surface of the delivery (git diff 5697482 42be61f): capture launcher, engine and acceptance suite; capture-wrapper recognition in hooks/git-rails.sh and hooks/git_rails.py and its capability line; rules/contract-output.md and the five citing workflows; scripts/check-lint-instructions.py inventories and prefix pin; usage manual, scripts index, runbook, domain vocabulary, architecture snapshot and ADR-0036. Every command ran alone on the clean committed tip with MISE_PYTHON_VERSION=3.12.16; the golden runs used a scratch virtual environment with Python 3.12.16 and pytest 9.2.0. stdout and stderr hold the summary lines of each run; full test listings are omitted. Not rerun: the isolated staging of rule-contract-output (verified byte-identical before integration; rules/contract-output.md and scripts/sync.sh unchanged since) and the git-rails-only suite (2336 OK at the hook step; hook files unchanged since). check-controller-step.py from the checkpoint delivery passes 156 under Python 3.14 and fails under 3.12 with a pre-existing NameError outside this task.","observed_at":"2026-12-03T12:05:00+06:00","provenance":"Commands run by the Orchestrator session alone on the exact tip; their logs were inspected and this record was written by the independent task-level validator, which built no part of the delivery.","source_tips":{".":"42be61f68edaf05b45487a1a7626dba20511b992"}}

Earlier attempts are kept for reference: the pre-integration gates (golden runs 318 OK; staging
preflight 880/0/2 with both `rule-contract-output/SKILL.md` files byte-identical) and the full
validator on the first integrated tip ea966b0 (895/0/2). No failed attempt was recorded.

## Spec Sync

sync: complete
synced_at: 2026-12-03T12:20:00+06:00
deltas: 2 (implemented-differently: 1, not-implemented: 0, implemented-beyond: 1)
spec: .ai/specs/016-bounded-tool-output.md

C-5 row 3b and AC-32 record the preserved lowercase "run" after the `green` list label. C-9
now lists the approved additive `scripts/check-lint-instructions.py` amendments. The ADR
number 0036 and the orchestrator-confirmed readings changed no requirement and are recorded
in the change log only. Q-07 (non-blocking) records the open choice for repeated validator
count lines. The readiness checklist was rerun (14 of 14 PASS) and the completion marker
was added, because every criterion passed and nothing in the specification was deferred.
