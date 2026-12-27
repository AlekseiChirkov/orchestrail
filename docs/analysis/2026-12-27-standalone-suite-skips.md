# Approved conditional standalone suite skips

The owner approved exactly these 92 cases on 2026-12-27 only after a demonstrated host limitation. These tests must still run wherever the corresponding probe succeeds.

| Test | Reason |
|---|---|
| `scripts/check-audit-instructions.py::UnreadableRootTests.test_file_name_that_is_not_utf8_is_refused_without_writing` | File system rejects non-UTF-8 names (EILSEQ) |
| `scripts/check-audit-instructions.py::VerifyDeepTreeTests.test_file_below_a_deep_directory_chain_is_inventory_stale_without_a_traceback` | File system rejects the deep fixture path (ENAMETOOLONG) |
| `scripts/check-audit-instructions.py::ReaderWalkTests.test_reader_below_a_deep_directory_chain_is_extracted_without_a_traceback` | File system rejects the deep fixture path (ENAMETOOLONG) |
| `scripts/check-audit-instructions.py::OutputBoundaryPinToolTests.test_root_unreadable_line_for_a_name_with_a_line_break_stays_one_line` | File system rejects non-UTF-8 names (EILSEQ) |
| `scripts/check-run-tests.py::SequentialRunTest.test_each_unit_runs_exactly_once_when_one_unit_fails` | All-tests runner refuses execution (exit 3, Linux is required) |
| `scripts/check-run-tests.py::SequentialRunTest.test_units_run_one_at_a_time_in_test_set_order` | All-tests runner refuses execution (exit 3, Linux is required) |
| `scripts/check-run-tests.py::SequentialRunTest.test_the_validator_receives_one_job_its_results_file_and_timings` | All-tests runner refuses execution (exit 3, Linux is required) |
| `scripts/check-run-tests.py::SequentialRunTest.test_stdout_holds_only_the_summary_block_and_stderr_the_progress` | All-tests runner refuses execution (exit 3, Linux is required) |
| `scripts/check-run-tests.py::SequentialRunTest.test_unit_output_stays_in_its_own_log_files` | All-tests runner refuses execution (exit 3, Linux is required) |
| `scripts/check-run-tests.py::SequentialRunTest.test_a_unit_runs_from_the_repository_root_with_its_source_as_written` | All-tests runner refuses execution (exit 3, Linux is required) |
| `scripts/check-run-tests.py::SequentialRunTest.test_a_sharded_unit_runs_once_without_shards` | All-tests runner refuses execution (exit 3, Linux is required) |
| `scripts/check-run-tests.py::SequentialRunTest.test_only_runs_the_named_units_in_test_set_order` | All-tests runner refuses execution (exit 3, Linux is required) |
| `scripts/check-run-tests.py::SequentialRunTest.test_a_unit_that_prints_nothing_passes_on_its_exit_code` | All-tests runner refuses execution (exit 3, Linux is required) |
| `scripts/check-run-tests.py::PreconditionTest.test_a_missing_unit_source_stops_the_run_before_any_unit` | All-tests runner refuses execution (exit 3, Linux is required) |
| `scripts/check-run-tests.py::PreconditionTest.test_an_interpreter_older_than_3_11_stops_the_run` | All-tests runner refuses execution (exit 3, Linux is required) |
| `scripts/check-run-tests.py::PreconditionTest.test_a_missing_pytest_stops_the_run_with_the_provisioning_line` | All-tests runner refuses execution (exit 3, Linux is required) |
| `scripts/check-run-tests.py::PreconditionTest.test_pytest_is_not_required_when_no_unit_lists_it` | All-tests runner refuses execution (exit 3, Linux is required) |
| `scripts/check-run-tests.py::PreconditionTest.test_a_missing_or_non_executable_interpreter_stops_the_run` | All-tests runner refuses execution (exit 3, Linux is required) |
| `scripts/check-run-tests.py::PreconditionTest.test_units_see_the_virtual_environment_of_the_run_interpreter` | All-tests runner refuses execution (exit 3, Linux is required) |
| `scripts/check-run-tests.py::PreconditionTest.test_without_the_variable_the_interpreter_is_python3_on_the_path` | All-tests runner refuses execution (exit 3, Linux is required) |
| `scripts/check-run-tests.py::UnitStatusTest.test_each_unit_outcome_maps_to_its_status` | All-tests runner refuses execution (exit 3, Linux is required) |
| `scripts/check-run-tests.py::UnitStatusTest.test_a_unit_that_cannot_be_launched_is_an_error` | All-tests runner refuses execution (exit 3, Linux is required) |
| `scripts/check-run-tests.py::UnitStatusTest.test_a_record_file_ending_mid_line_is_an_error_that_keeps_complete_records` | All-tests runner refuses execution (exit 3, Linux is required) |
| `scripts/check-run-tests.py::UnitStatusTest.test_a_log_that_cannot_be_written_is_an_error` | All-tests runner refuses execution (exit 3, Linux is required) |
| `scripts/check-run-tests.py::ReportTest.test_the_report_validates_and_its_path_is_the_summary_report_value` | All-tests runner refuses execution (exit 3, Linux is required) |
| `scripts/check-run-tests.py::ReportTest.test_a_failing_unit_shows_its_last_60_lines_and_keeps_the_run_directory` | All-tests runner refuses execution (exit 3, Linux is required) |
| `scripts/check-run-tests.py::ReportTest.test_a_passing_run_removes_its_temporary_run_directory_unless_kept` | All-tests runner refuses execution (exit 3, Linux is required) |
| `scripts/check-run-tests.py::ReportTest.test_an_empty_existing_report_directory_is_used` | All-tests runner refuses execution (exit 3, Linux is required) |
| `scripts/check-run-tests.py::ExitCodeTest.test_a_run_exits_0_when_every_unit_passes_and_1_otherwise` | All-tests runner refuses execution (exit 3, Linux is required) |
| `scripts/check-run-tests.py::LockTest.test_a_second_run_of_the_same_checkout_exits_5_naming_the_holder` | All-tests runner refuses execution (exit 3, Linux is required) |
| `scripts/check-run-tests.py::CoverageRecordTest.test_coverage_holds_unittest_check_and_validator_records` | All-tests runner refuses execution (exit 3, Linux is required) |
| `scripts/check-run-tests.py::CoverageRecordTest.test_validator_identities_number_repeated_descriptions_and_keep_colons` | All-tests runner refuses execution (exit 3, Linux is required) |
| `scripts/check-run-tests.py::CoverageRecordTest.test_a_truncated_results_file_is_an_error_that_keeps_complete_records` | All-tests runner refuses execution (exit 3, Linux is required) |
| `scripts/check-run-tests.py::CoverageRecordTest.test_a_validator_that_exits_zero_without_its_results_file_is_an_error` | All-tests runner refuses execution (exit 3, Linux is required) |
| `scripts/check-run-tests.py::CoverageRecordTest.test_validator_groups_take_names_from_the_index_and_times_from_the_validator_log` | All-tests runner refuses execution (exit 3, Linux is required) |
| `scripts/check-run-tests.py::IsolationTest.test_each_unit_gets_its_own_temporary_directory_removed_at_its_end` | All-tests runner refuses execution (exit 3, Linux is required) |
| `scripts/check-run-tests.py::IsolationTest.test_a_private_home_unit_gets_private_directories_and_the_callers_hygiene_path` | All-tests runner refuses execution (exit 3, Linux is required) |
| `scripts/check-run-tests.py::IsolationTest.test_the_hygiene_pattern_path_is_resolved_from_the_caller` | All-tests runner refuses execution (exit 3, Linux is required) |
| `scripts/check-run-tests.py::ProcessOwnershipTest.test_each_unit_runs_as_a_session_leader_with_its_marker` | All-tests runner refuses execution (exit 3, Linux is required) |
| `scripts/check-run-tests.py::ProcessOwnershipTest.test_leaked_processes_are_stopped_counted_and_reported` | All-tests runner refuses execution (exit 3, Linux is required) |
| `scripts/check-run-tests.py::ProcessOwnershipTest.test_a_leaked_child_that_ignores_term_is_killed_before_the_next_unit` | All-tests runner refuses execution (exit 3, Linux is required) |
| `scripts/check-run-tests.py::ProcessOwnershipTest.test_a_descendant_that_exits_before_the_scan_is_not_counted` | All-tests runner refuses execution (exit 3, Linux is required) |
| `scripts/check-run-tests.py::ProcessOwnershipTest.test_a_foreign_process_with_another_runs_marker_is_never_signalled` | All-tests runner refuses execution (exit 3, Linux is required) |
| `scripts/check-run-tests.py::ProcessIdentityTest.test_stopping_signals_only_processes_whose_identity_still_matches` | Process identity needs /proc/self/stat |
| `scripts/check-run-tests.py::InterruptAndTimeoutTest.test_sigint_and_sigterm_stop_owned_processes_and_write_the_report` | All-tests runner refuses execution (exit 3, Linux is required) |
| `scripts/check-run-tests.py::InterruptAndTimeoutTest.test_a_unit_over_its_timeout_is_stopped_and_the_next_unit_runs` | All-tests runner refuses execution (exit 3, Linux is required) |
| `scripts/check-run-tests.py::InterruptAndTimeoutTest.test_a_signal_while_the_report_is_written_still_completes_it` | All-tests runner refuses execution (exit 3, Linux is required) |
| `scripts/check-run-tests.py::TreeMemoryTest.test_the_peak_tree_memory_sums_the_units_processes` | All-tests runner refuses execution (exit 3, Linux is required) |
| `scripts/check-run-tests.py::RunnerFootprintTest.test_a_run_writes_nothing_into_the_checkout` | All-tests runner refuses execution (exit 3, Linux is required) |
| `scripts/check-run-tests.py::RunnerFootprintTest.test_an_unusable_lock_location_is_an_error_line_before_any_unit` | All-tests runner refuses execution (exit 3, Linux is required) |
| `scripts/check-run-tests.py::RunnerFootprintTest.test_an_unwritable_report_file_is_an_error_line_not_a_traceback` | All-tests runner refuses execution (exit 3, Linux is required) |
| `scripts/check-run-tests.py::OwnedProcessStopTest.test_a_stop_signal_stops_the_unit_and_every_other_owned_process_in_one_wave` | All-tests runner refuses execution (exit 3, Linux is required) |
| `scripts/check-run-tests.py::OwnedProcessStopTest.test_an_unmarked_child_of_a_marked_process_is_stopped_when_its_unit_ends` | All-tests runner refuses execution (exit 3, Linux is required) |
| `scripts/check-run-tests.py::HygienePathTest.test_a_relative_hygiene_variable_is_passed_as_an_absolute_path` | All-tests runner refuses execution (exit 3, Linux is required) |
| `scripts/check-run-tests.py::WallClockTest.test_wall_and_boottime_are_measured_over_one_interval_with_three_decimals` | All-tests runner refuses execution (exit 3, Linux is required) |
| `scripts/check-run-tests.py::BootTimeRoundingTest.test_a_boot_interval_read_slightly_shorter_than_the_wall_interval_is_never_below_it` | All-tests runner refuses execution (exit 3, Linux is required) |
| `scripts/check-run-tests.py::CeilingRunTest.test_the_wall_time_decides_the_verdict_line_and_exit_code_on_quiet_and_busy_hosts` | All-tests runner refuses execution (exit 3, Linux is required) |
| `scripts/check-run-tests.py::CeilingReasonTest.test_each_reason_leaves_the_exit_code_to_the_units` | All-tests runner refuses execution (exit 3, Linux is required) |
| `scripts/check-run-tests.py::CeilingReasonTest.test_an_interrupted_run_is_not_applicable_and_exits_130` | All-tests runner refuses execution (exit 3, Linux is required) |
| `scripts/check-run-tests.py::CeilingReasonTest.test_the_sequential_fallback_banner_precedes_the_first_unit_and_follows_the_summary` | All-tests runner refuses execution (exit 3, Linux is required) |
| `scripts/check-run-tests.py::ForeignSuiteProcessTest.test_suite_processes_started_by_units_leave_the_host_quiet` | All-tests runner refuses execution (exit 3, Linux is required) |
| `scripts/check-run-tests.py::ForeignSuiteProcessTest.test_a_foreign_suite_appearing_mid_run_makes_the_host_busy` | All-tests runner refuses execution (exit 3, Linux is required) |
| `scripts/check-run-tests.py::ConditionTest.test_conditions_are_evaluated_at_start_in_the_unit_environment` | All-tests runner refuses execution (exit 3, Linux is required) |
| `scripts/check-run-tests.py::ConditionTest.test_a_condition_running_longer_than_ten_seconds_is_unknown_and_stopped` | All-tests runner refuses execution (exit 3, Linux is required) |
| `scripts/check-run-tests.py::WriteBaselineTest.test_a_passing_report_of_the_clean_head_becomes_a_valid_baseline` | All-tests runner refuses execution (exit 3, Linux is required) |
| `scripts/check-run-tests.py::WriteBaselineTest.test_each_refusal_exits_2_and_writes_nothing` | All-tests runner refuses execution (exit 3, Linux is required) |
| `scripts/check-run-tests.py::AutomaticComparisonTest.test_a_full_run_compares_with_the_committed_baseline_and_a_partial_run_does_not` | All-tests runner refuses execution (exit 3, Linux is required) |
| `scripts/check-run-tests.py::AutomaticComparisonTest.test_a_differing_condition_is_listed_in_the_reports_relaxed_conditions` | All-tests runner refuses execution (exit 3, Linux is required) |
| `scripts/check-run-tests.py::PreviousBaselineTest.test_a_regenerated_baseline_keeps_every_test_and_pass_unless_a_change_approves_it` | All-tests runner refuses execution (exit 3, Linux is required) |
| `scripts/check-run-tests.py::SequentialBaselineReportTest.test_a_report_of_a_parallel_run_is_refused` | All-tests runner refuses execution (exit 3, Linux is required) |
| `scripts/check-run-tests.py::PreviousUnitRemovalTest.test_an_owner_approved_unit_removal_covers_the_units_runtime_and_static_identities` | All-tests runner refuses execution (exit 3, Linux is required) |
| `scripts/check-run-tests.py::JobsResolutionTest.test_a_jobs_value_above_64_runs_with_64_jobs` | All-tests runner refuses execution (exit 3, Linux is required) |
| `scripts/check-run-tests.py::JobsResolutionTest.test_a_jobs_value_longer_than_the_integer_conversion_limit_runs_with_64_jobs` | All-tests runner refuses execution (exit 3, Linux is required) |
| `scripts/check-run-tests.py::JobsResolutionTest.test_the_default_jobs_are_the_usable_cpus_and_one_selects_the_sequential_fallback` | All-tests runner refuses execution (exit 3, Linux is required) |
| `scripts/check-run-tests.py::SlotAdmissionTest.test_running_slots_never_exceed_the_jobs_and_the_validator_receives_its_slots` | All-tests runner refuses execution (exit 3, Linux is required) |
| `scripts/check-run-tests.py::SlotAdmissionTest.test_a_unit_with_more_slots_than_jobs_runs_with_jobs_slots` | All-tests runner refuses execution (exit 3, Linux is required) |
| `scripts/check-run-tests.py::ExclusionTest.test_an_exclusive_unit_runs_alone_and_port_units_never_overlap` | All-tests runner refuses execution (exit 3, Linux is required) |
| `scripts/check-run-tests.py::MemoryAdmissionTest.test_memory_admission_bounds_overlaps_and_a_large_unit_runs_alone` | All-tests runner refuses execution (exit 3, Linux is required) |
| `scripts/check-run-tests.py::MemoryAdmissionTest.test_units_each_above_the_budget_run_one_at_a_time` | All-tests runner refuses execution (exit 3, Linux is required) |
| `scripts/check-run-tests.py::StartOrderTest.test_free_slots_start_the_longest_admissible_unit_without_waiting` | All-tests runner refuses execution (exit 3, Linux is required) |
| `scripts/check-run-tests.py::ShardTest.test_each_test_runs_in_the_shard_its_digest_selects_and_the_union_equals_an_unsharded_run` | All-tests runner refuses execution (exit 3, Linux is required) |
| `scripts/check-run-tests.py::ShardTest.test_shards_respect_the_jobs_start_in_index_order_and_sum_their_cpu_times` | All-tests runner refuses execution (exit 3, Linux is required) |
| `scripts/check-run-tests.py::ShardTest.test_a_crashing_shard_fails_and_a_hanging_shard_times_out_while_the_others_pass` | All-tests runner refuses execution (exit 3, Linux is required) |
| `scripts/check-run-tests.py::ConcurrentLogTest.test_each_log_holds_only_its_units_lines_with_two_jobs_and_one` | All-tests runner refuses execution (exit 3, Linux is required) |
| `scripts/check-run-tests.py::ConcurrentOwnershipTest.test_a_units_leaked_child_stops_when_it_ends_while_another_unit_runs` | All-tests runner refuses execution (exit 3, Linux is required) |
| `scripts/check-run-tests.py::ConcurrentInterruptTest.test_a_stop_signal_interrupts_every_running_unit_in_one_wave` | All-tests runner refuses execution (exit 3, Linux is required) |
| `scripts/check-run-tests.py::SequentialOptionTest.test_sequential_runs_in_order_without_shards_although_the_default_jobs_are_eight` | All-tests runner refuses execution (exit 3, Linux is required) |
| `scripts/check-run-tests.py::JobsCeilingReasonTest.test_a_jobs_override_is_not_applicable_and_units_decide_the_exit` | All-tests runner refuses execution (exit 3, Linux is required) |
| `scripts/check-run-tests.py::JobsCoverageEquivalenceTest.test_reports_with_one_and_three_jobs_both_compare_without_violation` | All-tests runner refuses execution (exit 3, Linux is required) |
| `scripts/check-run-tests.py::ValidatorJobCountTest.test_the_default_job_count_follows_the_usable_cpus_up_to_four` | CPU affinity unavailable (sched_getaffinity) |
| `scripts/check-run-tests.py::ValidatorJobCountTest.test_the_default_job_count_follows_the_cgroup_cpu_quota` | CPU affinity unavailable (sched_getaffinity) |
| `scripts/check-run-tests.py::ValidatorJobCountTest.test_the_default_job_count_follows_a_live_cgroup_cpu_quota` | CPU affinity unavailable (sched_getaffinity) |

## Earlier host probes

On 2026-12-27 the owner separately approved two conditional markers from e6187e87, each restricted to actual probe failure.

- `scripts/check-scoped-verification.py::CheckRunTests.test_unmerged_unreadable_and_non_utf8_paths_are_unknown` — The file system rejects non-UTF-8 names.
- `scripts/check-scoped-verification.py::ReceiptBoundaryTests.test_unreadable_shell_is_unknown_input_even_when_it_executes` — The host cannot execute a file without read permission.
