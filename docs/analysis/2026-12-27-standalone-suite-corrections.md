# Standalone suite corrections

Each row identifies an assertion and the change that made its earlier expectation stale.
The group checks compare the complete ordered list, including duplicates.

| Suite and test | Previous expectation | Current expectation | Contract change |
|---|---|---|---|
| `check-repo-set.py` · `InstructionContractTests.test_spec_run_accepts_a_repository_set_and_keeps_single_repository_rules` | Invocation ends with `[--dry-run]` | Invocation ends with `[--dry-run] [--repair-policy bounded-local]` | `7612856e` added opt-in repair |
| `check-controller-step.py` · `ControllerWorkflowTests.test_split_owners_cite_canonical_contracts_and_stop_without_losing_old_rules` | Seven unconditional stop conditions | Eight, including the explicit repair stop and checkpoint stop | `7612856e` added the repair stop |
| `check-scoped-verification.py` · `ReviewRefreshGateTests.test_all_review_deltas_wait_for_publication_or_fallback_verification` | Recovery precedes “Push the branch” | Recovery precedes the full sentence starting “For a new publication, push the branch” and ending with the draft against the verified base | `2ed652a3` distinguished reuse from new publications |
| `check-run-tests.py` · `ValidatorRealRegionTest.test_groups_ending_in_reverse_order_print_in_order_like_one_job` | Baseline plus CodeGraph navigation | Baseline including CodeGraph navigation once | `c96dca51` recorded the group |
| `check-run-tests.py` · `ValidatorRealRegionTest.test_one_job_runs_every_group_in_the_validator_shell_with_the_four_job_stdout` | Baseline plus CodeGraph navigation | Baseline including CodeGraph navigation once | `c96dca51` recorded the group |
| `check-run-tests.py` · `ValidatorRealRegionTest.test_binary_noise_on_both_streams_replays_byte_for_byte` | Baseline plus CodeGraph navigation | Baseline including CodeGraph navigation once | `c96dca51` recorded the group |
| `check-run-tests.py` · `ValidatorRealRegionTest.test_failing_programs_in_every_wrapper_form_keep_results_and_the_summary` | Baseline plus CodeGraph navigation | Baseline including CodeGraph navigation once | `c96dca51` recorded the group |
| `check-run-tests.py` · `ValidatorRealRegionTest.test_groups_read_no_validator_input_with_one_or_four_jobs` | Baseline plus CodeGraph navigation | Baseline including CodeGraph navigation once | `c96dca51` recorded the group |
| `check-run-tests.py` · `ValidatorRealRegionFirstGroupTest.test_the_declared_groups_start_before_later_groups_and_print_in_registration_order` | Baseline plus CodeGraph navigation | Baseline including CodeGraph navigation once | `c96dca51` recorded the group |
| `check-context-pack.py` · `ContextWorkflowContractTests.test_dispatch_helper_resolution_keeps_context_ownership_and_protected_steps` (resume) | Step 0 digest 362b1277 | Step 0 digest b09cab6f | `08c4705f` added integration recovery and `7612856e` added repair resume |
| `check-context-pack.py` · `ContextWorkflowContractTests.test_dispatch_helper_resolution_keeps_context_ownership_and_protected_steps` (publication) | Step 5 onward digest 34b1386d | Step 5 onward digest 02732739 | `7612856e` bounded repair and `2d311ac2` allowed task numbers |
| `check-context-pack.py` · `ContextWorkflowContractTests.test_dispatch_helper_resolution_keeps_context_ownership_and_protected_steps` (resume) | Step 0 digest b09cab6f | Step 0 digest ccc06108 | Conditional policy rechecks, independent reviewers and separate leaf measurements in `992de3b7` |
| `check-context-pack.py` · `ContextWorkflowContractTests.test_dispatch_helper_resolution_keeps_context_ownership_and_protected_steps` (publication) | Step 5 onward digest 02732739 | Step 5 onward digest 3d145ac0 | `f19fb73a` scoped sequential restrictions to the sequential route |
| `check-repo-set.py` · `InstructionContractTests.test_spec_run_accepts_a_repository_set_and_keeps_single_repository_rules` | Invocation ends with repair policy | Invocation includes sequential and worker limit options | `f19fb73a` added scheduling flags |
