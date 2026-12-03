spec_path: .ai/specs/029-test-suite-optimization.md
contract_version: 0.9.0
flow: full

## Phases
- discovery: complete
- execution: not-started
- validation: not-started

## Task Analysis
→ archived to state-archive.md

### Assumptions
- Task tier → `flow: full — gate: 1fail 2fail 3fail 4pass` (far more than 3 files; new invariants: ceiling guard and coverage baseline; behaviour change to the shipped contract validator; no schema or migration) (source: `protocol-quick-flow-gate → ## The escalation gate`).
- Phase scope → single-phase spec (no `## Phase N` headings); task directory `.ai/tasks/todo/task-029-test-suite-optimization` (source: `contract-spec-phases → ## Multi-Phase Spec Rules`).
- Base revision → the worktree base `af4596d` replaces the spec's verification revision `1c048be` for citations; only capture and finalization suites changed in between, so C-7 method counts for U-12 and U-19 may differ and are re-counted by the profile (source: `git diff --stat 1c048be..af4596d`).
- DM-5 evidence for prerequisite review records (REQ-20 last sentence) → the validator results file and group logs (REQ-43a) land before the controller and lint prerequisites, so their review records can carry DM-5 records before and after; for the REQ-43a change itself, "before" is the parent revision's stdout result lines (status and description equal what DM-5 records), "after" is the DM-5 file plus byte-identical stdout (source: REQ-20, DM-5 definition, `scripts/validate-contracts.sh:589–613`).
- Evidence location → DM-5 before/after files and stress or measurement evidence are committed under `docs/analysis/` beside the dated records, following the 2026-12-02 context-tiering JSON evidence precedent; the independent review record is the Validator's verdict in this task's validation record, which DM-4 allows (source: `docs/analysis/2026-12-02-context-tiering-*.json`; DM-4 review record definition).
- `approval_reference` in `scripts/test-coverage-baseline.json` → never names an `.ai/` path; it names the stack pull request review or comment URL when one exists, otherwise a tracked `docs/` record that quotes the reviewer's verdict (source: `.ai/principles/architecture.md → P8`; DM-4 allows a URL or a tracked path).
- Order of the parallel scheduler → after the baseline profile, as the spec's implementation order hints and because unit-level parallelism is listed among the optimization levers that REQ-45 requires a baseline record before; the sequential forms of AC-29, AC-30, AC-31 and AC-33 are tested with the runner core and their concurrent clauses with the scheduler (source: spec Notes → Implementation order and lever table; REQ-45).
- Process ownership before the profile → per-unit `user_seconds`/`system_seconds` and `peak_tree_rss_mib` (REQ-64) are required content of the REQ-45 record, so isolation, attribution and RSS sampling land in the runner core (source: REQ-45, REQ-64, REQ-36 "with isolation").
- Validator memory at four slots → the profile records the validator's sequential peak as provisional; the validator concurrency work runs `run-tests.sh --only contract-validator --jobs 4` and updates the budget table, which AC-41 checks on the final record (source: REQ-46 update clause; AC-41).
- Profile leaf RED → smoke level observed through the runner's own validating commands (for example `--compare-coverage` exiting 2 on the missing baseline); no committed RED test, because any failing test in a unit source at the baseline revision blocks REQ-20's every-unit-passed condition (source: `contract-tdd-tests → ## Test-level gate`; REQ-20).
- "Merged" in REQ-20, REQ-45 and REQ-46 → the order in which commits enter the strictly sequential branch stack; the stack is expected to be integrated with merge commits as earlier deliveries were, which keeps the baseline `revision` commit reachable (source: `.ai/memory/state.md → ## Known conditions` "integrated in dependency order using merge commits"; ADR-0005).
- REQ-51 outcome → if 10 consecutive loaded runs pass, no code changes and the leaf records evidence only (test level none, with its justification); a failure first commits a reproduction for the identified cause, then the fix; the stress is repeated on the delivery revision for the acceptance record (source: REQ-51, AC-44, REQ-57).
- CPython 3.11 for AC-46 → provisioned with `mise install python@3.11` outside any measured run; unavailable provisioning fails AC-46 and is reported as a blocker, never skipped (source: spec A-34).
- Interpreters during the run → suites run with `MISE_PYTHON_VERSION=3.12.16` or through the provisioned virtual environments with `pytest` (3.12: `…/scratchpad/pytest-venv/bin/python`; 3.14: `…/scratchpad/venv314/bin/python`, both under the orchestrating session's scratchpad); the scratchpad can be wiped, so a lost venv is recreated by the spec A-35 procedure (source: memory "mise python shim", "Scratchpad wiped"; spec A-35).
- Heavy-run policy → never run two heavy suites at once; the full contract validator (about 20–25 min) runs alone; it is run where a leaf changes the validator, a file under `tests/` or ledger-pinned documentation, where a criterion requires a complete run (DM-5 before/after, profile, AC-55, acceptance), and once on the final tree; runner-only leaves rely on `scripts/check-run-tests.py` and focused checks (source: `.ai/context/runbook.md:28`; owner memory 2026-12-03 "avoid redundant full-validator runs until spec 029 is delivered" and 2026-11-18 "run the complete validator once a subtask is GREEN").
- Acceptance record commit → the measured revision is the delivery tree; the record commit adds only `docs/analysis/<date>-test-suite-acceptance.md`, its evidence, its index line and, when values differ, refreshed measured numbers in the documentation; documentation-only changes do not alter unit work, and the leaf's own validator run re-checks correctness (source: REQ-55, REQ-57; `.ai/principles/coding.md → Documentation` "numbers updated in the same change").
- Decision points where the run stops and reports the profile to the owner → (1) the profile's budget table cannot plan a makespan ≤ 720 s per reference interpreter without a `removed`, `skipped`, `count-reduced` or `unit-removed` change; (2) after the levers, a parallel measurement on a quiet host still exceeds 900 s under either interpreter with no lever left that avoids owner approval; (3) the acceptance series cannot reach three consecutive qualifying passes without such a change. Independently reviewed `reduced-scale` and `clock-injected` changes do not need that stop (source: spec Edge Cases last row; Notes "If the ceiling cannot be met …"; D-05).
- Frozen-inventory discipline → every leaf that edits the validator or a shell/Python file under `tests/` re-pins the source guard by the fixture README procedure in the same change, records outer-result changes as schema-2 amendments and refreshes moved identity-ledger rows (source: REQ-44; C-5; `tests/fixtures/validator-runtime/README.md`; `.ai/principles/coding.md → Documentation`).
- Shared files → this worker writes only the task directory; the provisional ADR, `.ai/memory/state.md` and `.ai/memory/architecture.md` updates are returned as deltas for the Orchestrator, and the delivery ADR of REQ-56 is likewise applied by the Orchestrator from the documentation leaf's delta (source: `contract-orchestration-state → ## Shared-file discipline`).
- Run logging → this Discovery runs as a `/spec-run` worker; the parent owns the run log, so no independent discovery run is opened (source: `/discovery → ## Run Logging` "A parent-owned run uses the parent's routing").

- Orchestrator capability guard → the always-on records declare `sub-agents`, `agent-messaging` and `git` as `state: unknown` (no versioned verification), which the `/spec-run` Guard treats as a stop; the orchestrating session had already spawned workers, continued a retained worker by message across three rounds and run git on 2026-12-03, so the owner's explicit request to run `/spec-run` proceeds on that observed session evidence; the records themselves stay `unknown` (source: owner request of 2026-12-03; observed session tools).
- Checkpoint route → manual (`ORCHESTRAIL_CONTROLLER_STEP=off`), because this delivery changes `scripts/controller-step.py` itself (REQ-52) (source: `contract-checkpoint-manual → ## Manual route`).
- Model selection → empty model intent for every leaf; every worker is a session-default worker without a model override or identity claim (source: `/spec-run` Step 2 default-worker path).

- ADR at T-09a → no provisional ADR exists (Solution Design: "no provisional record during Discovery"); T-09a returns a new Accepted ADR (next free number) as a delta instead of promoting one; its description's "promotes or supersedes the provisional ADR" reads as "creates" (source: Arbiter check 2026-12-03; `.ai/adr/` ends at 0036).
- Run mode before the parallel scheduler → until the jobs resolution of REQ-24 lands (parallel scheduling leaf), the effective `jobs` is 1, so a run without options is the REQ-36 sequential fallback: `mode` `sequential`, verdict `not-enforced (sequential-fallback)` with its banners; the ceiling leaf proves AC-14 through the verdict computation with the run context stubbed as full, parallel and default jobs (source: spec REQ-16, REQ-24, REQ-36).
- Acceptance-group names and timing → the validator results leaf writes `<results>.groups/index.tsv`, one line per acceptance group in group order, `<two-digit ordinal><TAB><result description>`, beside the `NN.log` files; the runner names each `validator_groups` entry from that index and takes its `time_ms` from the `  time_ms=` line that follows the same result in the validator's stdout log; the sequential-runner leaf parses this format against fixtures before the validator writes it (source: spec DM-3, DM-5, REQ-43, REQ-43a; smallest reversible interface).
- Leaf diffs on the first branch → commit `66c2834` holds only Discovery planning files; the first leaf's Validator reviews `66c2834..HEAD` for its product diff, while `base_commit` stays the branch point (source: `contract-git-branches → ## Branch model — the stack`).
- Unit id of the finalization coordinator suite (approved divergence from spec C-7 U-12) → the id is `finalization-coordinator`, not `phase-finalize`: `docs/name-map.json` retires `phase-finalize` as a workflow name and `scripts/lint-instructions.py` reports the bare word as a stale name in `scripts/**`, so the spec's id would fail units U-04 and U-16 of the same test set; the frozen test's starting-unit row is amended for this repository constraint only, and `/spec-sync` records the divergence (source: lint-instructions run of 2026-12-03; `docs/name-map.json:89`).
- Ceiling reason order (resolves a leaf-description conflict) → REQ-16's first-matching order governs: a `--sequential --only …` run reports `not-enforced (sequential-fallback)`, not `not-applicable (partial-selection)`; the ceiling leaf follows the spec over the composite criterion text (source: spec REQ-16; T-01c implementer finding 2026-12-03).
## Open Questions (batch)
None

## Decomposition
- decomposition: complete
- subtasks: T-01, T-01a, T-01b, T-01c, T-01d, T-01e, T-02, T-02a, T-02b, T-03, T-04, T-04a, T-04b, T-05, T-06, T-07, T-07a, T-07b, T-08, T-09, T-09a, T-09b
- composites: T-01 (T-01a, T-01b, T-01c, T-01d, T-01e); T-02 (T-02a, T-02b); T-04 (T-04a, T-04b); T-07 (T-07a, T-07b); T-09 (T-09a, T-09b)

## Subtask Progress

[composite] T-01 | Sequential test runner | rollup: in-progress | integration-validation: not-started
  children: T-01a, T-01b, T-01c, T-01d, T-01e
  blocker: none
  notes: classifier — S2=5, S5=5: definition, bootstrap, execution/reporting, process ownership and ceiling/host each have their own verifiable done-state and AC cluster; nested as Type 2

T-01a | Test-set definition, launcher and completeness guard | atomic-tests: green | atomic-execution: complete | atomic-validation: complete
  last_action: pav-close done — DoD met (AC-01–AC-03); independent check DONE, frozen set 36/36 green under 3.14 and 3.12.16, 1 Do Now and 5 Optional proposals recorded for later review
  branch: feat/test-set-definition
  base_branch: main
  base_commit: af4596d24fcad9a031a92c85086163775c8a1fdf
  target_files: scripts/run-tests.sh, scripts/run-tests.py, scripts/test-set.json, scripts/check-run-tests.py
  blocker: none
  notes: context-receipt: implementer packet sha256:b914ef8932bfca558afa0dddcf7d66c98c246567b21e8e3a8741ccc256e3eb24 fresh epoch 1
         tdd: contract — 36 tests (69 failing records with subtests), AC coverage 3/3; suite command `python3 -I scripts/check-run-tests.py` (standalone, outside the runbook `test:` validator, per the Test Plan)
         tdd: red digest — AC-01 → test_missing_definition_is_rejected_before_any_unit_starts, test_invalid_json_is_rejected_before_any_unit_starts, test_a_definition_that_is_an_array_is_rejected, test_each_schema_violation_names_its_json_path_and_rule, test_only_the_first_violation_is_reported, test_list_rejects_an_invalid_definition_like_a_run; AC-02 → test_list_prints_the_initial_units_in_order, test_units_match_the_initial_commands, test_provisional_units_hold_the_starting_values, test_units_stay_provisional_until_a_coverage_baseline_exists, test_only_the_container_matrix_is_excluded; AC-03 → test_a_complete_fixture_has_no_violation, test_the_repository_is_complete, test_an_extra_check_script_is_named_until_it_is_a_unit_or_excluded, test_a_reference_does_not_account_for_a_check_script, test_the_golden_suite_must_be_a_unit_or_excluded, test_an_untracked_check_script_is_ignored, test_an_orphan_test_file_is_named_until_accounted_for, test_a_reference_chain_from_the_validator_reaches_a_test_file, test_a_reference_from_a_unit_source_reaches_a_test_file, test_a_reference_from_an_unreachable_file_does_not_count, test_a_longer_name_containing_the_basename_is_not_a_reference, test_nested_test_files_are_outside_the_scan, test_every_unaccounted_path_is_named; edge (boundaries, defaults, unicode) → test_an_id_of_48_characters_is_accepted, test_64_slots_are_accepted, test_a_timeout_of_exactly_twice_the_expected_seconds_is_accepted, test_sixteen_shards_are_accepted_for_a_unittest_unit, test_an_exclusion_reason_with_unicode_is_accepted, test_omitted_fields_with_defaults_are_accepted; command line (help, usage error, list, launcher probe) → test_help_prints_usage_and_exits_zero, test_an_unknown_option_is_a_usage_error, test_an_unexpected_argument_is_a_usage_error, test_list_prints_each_unit_in_definition_order, test_launcher_requires_python_3_11, test_launcher_reports_a_missing_python
         tdd: red output — OUTPUT 836b703aa95dc2cc1bfa20c056b7eef2 | sha256:296b8589b7edeac651c28a6f536c85b5d9f995b49efe86172c11383908307c1c | exit:1 | capture:complete
         tdd: interface — diagnostic line `ERROR: scripts/test-set.json: <JSON path>: <rule>` with `$`-rooted paths and rule tokens file-missing, invalid-json, type, unknown-key, required-key, non-empty, duplicate-id, id-pattern, argv-program, python-first-only, single-validator, range, timeout-below-twice-expected, shards-unittest-only; `--list` line `<id> <kind> <expected_seconds> <slots> <shards>` without header; completeness scan exposed as `completeness_violations(root) -> list[str]` in the engine, one message per unaccounted path; basename references are delimited (a longer name such as big-orphan.py is no reference); `scripts/check-*` and `tests/golden-runs.py` are accounted for only by a unit or an exclusion (REQ-03), top-level `tests/*` also by a reference chain
         tdd: green output — OUTPUT 7aaa0ebff7c89cc79dcb56b21ae55047 | sha256:b9b7e7f058938ff95052b22e95a5c6b22bcad314a7f0559018cb9e31e8516107 | exit:0 | capture:complete (frozen set 36/36 under 3.14, test file unchanged at sha256 1a0b129a…); 3.12.16 run OUTPUT 451ee5bf811f951a427cdd6f5b48a7be | sha256:f01b3a1ee1b761d0df39ad32b803dbd6e1894d6ef04eb53cfb575b9f08778f91 | exit:0 | capture:complete
         verification — lint-instructions OUTPUT 33362ddb19c93153096f2d0adbee0a38 | sha256:2711f9e21c126e003bfd42ecd487f746ce2747dc65af98ef62820b848f361bbf | exit:1 | capture:complete (stale-name phase-finalize, see blocker); check-spec-draft OUTPUT 5a3396990633b9c6bbd7fa3270b0d128 | sha256:8136580196a0bc06fec0af0b1d94973b79dfbd0925f1f495a20b7b5822baa034 | exit:0 | capture:complete; runbook lint OUTPUT 7e02cb830be2578a9ba5d623f2bff95b | sha256:265888e877a647f188e776dee89c163ed1136dd7d353e99f9c19ef8faf4e7d9d | exit:0 | capture:complete (shellcheck not installed)
         tdd: test amended — test_units_match_the_initial_commands, test_list_prints_the_initial_units_in_order, test_provisional_units_hold_the_starting_values (shared STARTING_UNITS row at scripts/check-run-tests.py:74) — the unit id `phase-finalize` became `finalization-coordinator`, nothing else changed; the test encoded a name the repository's stale-name rule forbids (`docs/name-map.json` retires `phase-finalize`, `scripts/lint-instructions.py` flags it in `scripts/**`); approved divergence recorded in Assumptions; new test fingerprint sha256:a4d0e9a9c890d4d28d0b995a7436498e624398c5245eb00d6c347393f34c4066
         tdd: green output — OUTPUT be02474ce94d7a8e54c70baca3f61458 | sha256:dc482e5ac77fa9bb154d83141bb241f66a1b5a53a7fba172d17580fce24c7cae | exit:0 | capture:complete (frozen set 36/36 after the amendment, 3.14); 3.12.16 OUTPUT cb144ce452bcf901dbdd80b3fdfe682f | sha256:6e2433adaf7326b8d2d1b2321f73e5ae9879688424d46458b625b7b0e177a8e0 | exit:0 | capture:complete
         verification — lint-instructions OUTPUT d533b441793f39d3e33937bda7330ee5 | sha256:111917d3f25240469140d66e86a70bfa91d6f7fffd0d4aee98913ac616230625 | exit:0 | capture:complete; check-lint-instructions 87 tests OUTPUT 3c31b4d382786c735a8bdf77c2f2a1c5 | sha256:7909949da431afd514bc92e3c36d33384e5c8ad46f5b50e5e10eac5dabf10e10 | exit:0 | capture:complete; check-spec-draft OUTPUT 247c7903322325be08151cf2d42f3af2 | sha256:bafbc23664bd812b50268764e084f384283628433689b26890db51f07dc59e6f | exit:0 | capture:complete; full validator not run (runner-only leaf, orchestrator instruction)
         finalize — architecture.md lacks the runner modules: proposed delta returned (not applied); plan T-01a → done, composite T-01 rollup and plan row → in-progress and compress-state request returned as deltas; context-receipt: validator packet sha256:7bac0f6cdc617898b9c805f7aeec4c1201514b5dd2d6f96924ae19208c4ab860 fresh epoch 1
         validation — check DONE on 66c2834..ec3ea35: AC-01/AC-02/AC-03 met; frozen set 36/36 intact against the red digest (one recorded amendment, unit id only); 3.14 OUTPUT 611877d72dbd8f7b2a5a2509d0aca7cf | sha256:b7b7081ee729fe91afbed41956ad3c78f0c4c6e979db51ca90d390e25d7749fa | exit:0 | capture:complete; 3.12.16 OUTPUT 3e2609a519c138d2685a2dbfa5ceb00f | sha256:98675c531a5ac12791034ef48d6a90870a12da2d7260315294681775775111ac | exit:0 | capture:complete; lint-instructions OUTPUT 539a057a8072ad4530c3034fc1e322ac | sha256:a8deacac8fdd0e2407302ee183a278bdc896258833821b90540ac6a583679b31 | exit:0 | capture:complete; runbook lint OUTPUT f35dd42f2ffaeea2eb2f357d873c6d0a | sha256:2aed8e5d8d8c1a655cb8a735d87be2ed2fa73ca4becd6ec610f22316f612d75c | exit:0 | capture:complete (shellcheck not installed); full validator not run (runner-only leaf, heavy-run policy); 6 optional findings, none critical or important
         proposals (batch, recorded via delta, none applied) — Do Now 1: subtests for the untested definition-rule branches; Do Later: none; Optional 5: duplicate-key path precision, two-word interpreter flags, unit-source-also-excluded rejection, reference chains through excluded or helper files, rule name for unavailable git
  context-packet: implementer sha256:b914ef8932bfca558afa0dddcf7d66c98c246567b21e8e3a8741ccc256e3eb24
  commits: 66c2834, 2223c54, 319025a, ec3ea35
  context-packet: validator sha256:7bac0f6cdc617898b9c805f7aeec4c1201514b5dd2d6f96924ae19208c4ab860
  pr: https://github.com/AlekseiChirkov/orchestrail/pull/230

T-01b | Unit bootstrap | atomic-tests: green | atomic-execution: complete | atomic-validation: complete
  last_action: pav-close done — DoD met (AC-49, shard selection); independent check DONE, frozen set 21/21 green under 3.14 and 3.12.16, real-suite parity confirmed; 1 Do Later and 3 Optional proposals recorded; architecture inventory count delta returned
  branch: feat/test-unit-bootstrap
  base_branch: feat/test-set-definition
  base_commit: 57ced1d6b356863f13c6c3f50ee9a9373050e178
  target_files: scripts/run_tests_unit.py, scripts/check-run-tests.py
  blocker: none
  notes: context-receipt: implementer packet sha256:2e479eb74d52931c1550edeeae09f0d3c2489bef8d01fc71405f1f3c0b6882e9 fresh epoch 1; context-expansion: implementer spec:029-test-suite-optimization.md → REQ-37, REQ-59, DM-6, coverage identity — interface
         tdd: integration — 21 tests (real interpreter subprocesses, each fixture program run directly and through the bootstrap under no flag, -I and -P), AC coverage 2/2; suite command `python3 -I scripts/check-run-tests.py BootstrapParityTest BootstrapEdgeCaseTest BootstrapRecordReaderTest BootstrapShardTest` (standalone, per the Test Plan); test file fingerprint sha256:b11f0f9ac9b93d397286c3218102a82e122ca402487cc651747fe6d53239fd7b
         tdd: red digest — AC-49 → test_unittest_main_matches_direct_execution, test_main_without_exit_keeps_the_program_exit_status, test_a_custom_runner_receives_the_argv_and_runs_its_selection, test_a_failing_subtest_is_fail_and_an_erroring_subtest_is_error, test_a_nested_runner_is_neither_recorded_nor_filtered, test_a_test_added_twice_yields_one_record_with_the_worst_outcome, test_a_sibling_import_succeeds_only_where_direct_execution_succeeds, test_duplicate_ids_merge_to_the_worst_outcome_in_first_seen_order; shard selection → test_each_test_is_recorded_only_in_the_shard_its_digest_selects, test_a_shard_selecting_no_test_exits_zero_with_an_empty_record_file, test_a_nested_runner_runs_unfiltered_in_every_shard; edge (outcome mapping, record format, dots and unicode, zero tests, non-integer exit, crash, truncated line, usage errors, identity) → test_expected_failures_are_pass_and_unexpected_successes_are_fail, test_each_record_is_one_json_line_with_the_documented_fields, test_ids_with_dots_and_unicode_are_recorded_exactly, test_a_suite_without_tests_matches_direct_execution_with_an_empty_record_file, test_a_non_integer_exit_code_matches_direct_execution, test_records_written_before_a_crash_are_kept, test_a_truncated_last_line_keeps_the_complete_lines, test_an_empty_record_file_holds_no_record, test_invalid_command_lines_are_usage_errors, test_coverage_identity_strips_only_a_leading_main_prefix
         tdd: red output — OUTPUT 7f6afd969bf263a62ddbff2aaa326a26 | sha256:cc2cec4efc5c493828c2142668c90af633dd31aa797d210397fbf1f0996ee022 | exit:1 | capture:complete (all 44 failing records: AssertionError: the bootstrap scripts/run_tests_unit.py does not exist; 0 errors)
         tdd: interface — CLI `<python> <flags> scripts/run_tests_unit.py --records <file> [--shard k/N] -- <source> <argv…>`, usage errors (missing --records, missing source, shard outside 0 ≤ k < N or malformed) exit 2 without running the source; the record file is created even when no test runs; one DM-6 line per executed test, flushed per line (a test added twice may write two lines); module functions shared with the engine: `read_records(path) -> (records, complete)` merges duplicate ids to the worst outcome in first-seen order and keeps complete lines, `complete` false on a truncated or unparseable line, and `coverage_identity(source, test_id) -> str`; observation parity covers sys.argv, the whole sys.path, __name__ and the resolved __file__
         verification — lint-instructions OUTPUT 204a4b4c173d7158b2bbcc4d37ba52b5 | sha256:c695c0cbd422c8e842bb8cc473a276d63a25b52c43b0eeaa67ee902485c28f56 | exit:0 | capture:complete; fixture programs probed directly under 3.14 and 3.12.16 with the expected exit codes and test counts before RED
         tdd: green output — OUTPUT 715e11c6e7b11b02bd6cfa21e709b541 | sha256:7a8770cc40c83529d6ffd750a3eadaae078c1f0b838f16e986ef3ac592a8a28b | exit:0 | capture:complete (whole suite 57/57 under 3.14: frozen set 21/21 intact, test file unchanged at sha256 b11f0f9a…, plus the earlier 36); 3.12.16 OUTPUT 76bdb8abd61cdbacbef914679fd8908d | sha256:40f8f21f02bedf86ac41e9bebbab1527507e32012c7b5e19793192333be019a0 | exit:0 | capture:complete (57/57)
         verification — lint-instructions OUTPUT 7c4b4993aa4aebf3de529003fb90843c | sha256:e9578b47089e6e44e56e91337bee45d03ec5abba1fbc05b03d1d189f5dd5d76b | exit:0 | capture:complete; bootstrap smoke on scripts/check-repo-set.py exit 0, 38 records all pass, reader complete; runbook lint: not applicable (no shell file changed); typecheck: none configured; build: not run (deploys, owner-run); full validator not run (runner-only leaf, orchestrator instruction); implementation sha256 c082d325be054a978209f85ff6528fd89b78fb92b17ad7866965af3ca212ca61
         tdd: implementation note — an empty shard of a non-empty suite maps the `unittest.main` no-tests exit 5 to 0; an error reported outside any test (class or module fixture) is written immediately under the reporting object's id
         finalize — architecture.md lacks the bootstrap module and still lists it as planned: proposed delta returned (not applied); plan T-01b → done returned as a delta; composite T-01 rollup stays in-progress (T-01c–T-01e not started), no change; compress-state request returned; validate-task OUTPUT be4f85b137f99e970fc0c8a1b9e3ba49 | sha256:5211a1b898dae521da71aa0e33ad3c087349c14d7c1a1904cf8072e68472c743 | exit:0 | capture:complete (20 passed, 0 failed, 2 skipped)
         validation — context-receipt: validator packet sha256:199b59baf0c8534a420a9cfac867b8ad509e60fba0c86156c8586774f2b5e928 fresh epoch 1; context-expansion: validator spec:029-test-suite-optimization.md → REQ-37, REQ-59, DM-6, AC-34, AC-49 — verify; check DONE on 57ced1d..e929ac9: AC-49 and shard selection met; frozen set 21/21 matches the red digest, test file unchanged since RED (sha256 b11f0f9a…); 3.14 OUTPUT 5461b05197382f0d119119b871071aa8 | sha256:575c40c5f7038122b90b0545ef13506ca8107c55b5adaeaf461ab66ba9672517 | exit:0 | capture:complete (57/57); 3.12.16 OUTPUT 64b176e461fabd794b9f40aac8742ffb | sha256:a5140b9f7e49e461ce0b3f6a6c7caa2220117c0b1bb5375cebced1806e4fa9e7 | exit:0 | capture:complete (57/57); lint-instructions OUTPUT ea650370ef0716a141a0b9739212bd7c | sha256:6861d5abc7f03b0dc2672b69af2522c61ea3f1d70af86c4d8a1a64f80818df60 | exit:0 | capture:complete; runbook lint OUTPUT d90d5a1fe0ac49afaaace3d30d976642 | sha256:fdd2bfbb7e75917e614dacd310fa0e99cb76bdc946b2c8a996d74bf3579c3f97 | exit:0 | capture:complete; real-suite parity (exit, Ran N, records = N, outcome counts) for knowledge-inventory, repo-set, run-tests-suite, context-pack, golden-runs GoldenOperatingManualTests (nested runner) and finalization-safety StagingChecks (custom runner, argv filter); full validator not run (runner-only leaf, heavy-run policy)
         validation — cross-leaf important finding (not in this leaf's target files, present since base_commit): `.ai/memory/architecture.md` inventory line still says 15 shell and 74 Python files while scripts/ holds 16 and 77, so scripts/check-context-pack.py test_architecture_inventory_counts_match_current_source_files fails (directly and through the bootstrap); fix returned as an architecture.md delta for the Orchestrator; optional findings: lone-surrogate test id aborts the run (ensure_ascii=False), relative `__file__`/absent `__loader__` versus direct execution, preloaded stdlib modules cannot be shadowed by a sibling module
         proposals (batch, recorded via delta, none applied) — Do Now: none; Do Later 1: the sequential-execution engine passes the test-set `source` string verbatim and runs units from the repository root, pinned by a fixture, so shard digests equal coverage identities and relative `__file__` resolves; Optional 3: ASCII-escaped record lines for any test id, header note on `__file__`/`__loader__` and preloaded-module differences, tolerate result objects without the optional reporting methods
  context-packet: implementer sha256:2e479eb74d52931c1550edeeae09f0d3c2489bef8d01fc71405f1f3c0b6882e9
  commits: d90186b, e28cb16, e929ac9
  context-packet: validator sha256:199b59baf0c8534a420a9cfac867b8ad509e60fba0c86156c8586774f2b5e928
  pr: https://github.com/AlekseiChirkov/orchestrail/pull/231

T-01c | Sequential execution and reporting | atomic-tests: green | atomic-execution: complete | atomic-validation: complete
  last_action: pav-close done — DoD met (AC-04–AC-12, AC-17); suite 92/92 under 3.14.4 and 3.12.16, frozen set intact; five improvement proposals returned, none applied; plan T-01c → reviewed returned as a delta
  branch: feat/sequential-test-runs
  base_branch: feat/test-unit-bootstrap
  base_commit: 7b716fa61449794fe1d2949e316b133da0ea2dc8
  target_files: scripts/run-tests.py, scripts/check-run-tests.py
  blocker: none
  notes: context-receipt: implementer packet sha256:d4b1c35ba21e19792cfb3746e578602a9e0e08a747f8d01523a09cd7f988a768 fresh epoch 1; context-expansion: implementer spec:029-test-suite-optimization.md → REQ-04–REQ-12, REQ-16, REQ-18, REQ-30–REQ-37, REQ-43, REQ-43a, DM-2, DM-3, DM-5, C-1–C-3, Edge Cases, AC-04–AC-17 — interface; context-expansion: implementer task:state.md → ## Improvement Proposals (T-01b) — other
         tdd: integration — 35 tests (42 failing records with subtests), AC coverage 10/10 (AC-04–AC-12, AC-17) plus the sequential-order, validator-environment, log-separation and unit-location scenarios; suite command `python3 -I scripts/check-run-tests.py` (standalone, per the Test Plan); test file fingerprint sha256:85d1cc017640636358f255176e3d15bdc268060f949bfbce77f59c68394f1a60
         tdd: red digest — AC-04 → test_each_unit_runs_exactly_once_when_one_unit_fails; AC-05 → test_a_missing_unit_source_stops_the_run_before_any_unit, test_an_interpreter_older_than_3_11_stops_the_run, test_a_missing_pytest_stops_the_run_with_the_provisioning_line, test_pytest_is_not_required_when_no_unit_lists_it, test_a_missing_or_non_executable_interpreter_stops_the_run; AC-06 → test_units_see_the_virtual_environment_of_the_run_interpreter, test_a_relative_interpreter_path_is_a_usage_error, test_without_the_variable_the_interpreter_is_python3_on_the_path; AC-07 → test_each_unit_outcome_maps_to_its_status, test_a_unit_that_cannot_be_launched_is_an_error, test_a_platform_other_than_linux_stops_the_engine; AC-08 → test_stdout_holds_only_the_summary_block_and_stderr_the_progress; AC-09 → test_the_report_validates_and_its_path_is_the_summary_report_value (every report read also runs the schema check); AC-10 → test_a_failing_unit_shows_its_last_60_lines_and_keeps_the_run_directory; AC-11 → test_the_exit_code_follows_every_outcome_and_its_precedence, test_a_run_exits_0_when_every_unit_passes_and_1_otherwise (2, 3 and 5 end to end in the report-directory, precondition and lock tests); AC-12 → test_a_second_run_of_the_same_checkout_exits_5_naming_the_holder; AC-17 → test_coverage_holds_unittest_check_and_validator_records; sequential order and validator environment → test_units_run_one_at_a_time_in_test_set_order, test_the_validator_receives_one_job_its_results_file_and_timings, test_a_sharded_unit_runs_once_without_shards; log separation → test_unit_output_stays_in_its_own_log_files; unit source and working directory (bootstrap review, Do Later) → test_a_unit_runs_from_the_repository_root_with_its_source_as_written; edge (empty output, unwritable log, report directory, truncated records, colon and repeated descriptions, group counts and times, run-directory removal, partial selection) → test_a_unit_that_prints_nothing_passes_on_its_exit_code, test_a_log_that_cannot_be_written_is_an_error, test_an_unusable_report_directory_is_a_usage_error, test_an_empty_existing_report_directory_is_used, test_a_record_file_ending_mid_line_is_an_error_that_keeps_complete_records, test_a_truncated_results_file_is_an_error_that_keeps_complete_records, test_validator_identities_number_repeated_descriptions_and_keep_colons, test_validator_groups_take_names_from_the_index_and_times_from_the_validator_log, test_a_passing_run_removes_its_temporary_run_directory_unless_kept, test_only_runs_the_named_units_in_test_set_order, test_only_with_an_unknown_id_is_a_usage_error
         tdd: red output — OUTPUT 1e5eb0c947fde9b4f8095592630761b0 | sha256:698a0c83f6398d8b1a77cc2b3af04f1da6d43e75ebca7294b4b8d392db8bd09c | exit:1 | capture:complete (3.14, whole suite: 92 tests, 42 failures, 0 errors; every failure is the runner refusing to start units or the new options, or the missing exit_code function)
         tdd: red correction — the first run of the new classes (OUTPUT 5c422c9f38b7cdd2af17376a7e5bc9ed | sha256:036ceecf8f3c0feed9d6aa7ca228b7cbe333cf89fa67c7085ee35f6e28caea36 | exit:1 | capture:complete) showed test_an_unusable_report_directory_is_a_usage_error passing prematurely: its assertion was vacuous, because the unknown-option error also exits 2 and repeats the path; before the RED record it was strengthened to reject the unknown-option message and now fails in all three cases (whole-suite run OUTPUT 0c16a234c01eafc5c3fd0903606e1d16 | sha256:7348b49a40f6edf2aa36d9a97c3140bf264de3e3623fc3136b50b9cf1a2ae4a1 | exit:1 | capture:complete, then the recorded run above after a docstring-only edit)
         tdd: interface — engine function `exit_code(*, usage_error=False, precondition_failed=False, lock_held=False, interrupted_by=None, units_passed=True, coverage_violation=False, verdict=None) -> int` (pre-run outcomes tested one at a time); `main(argv)` is callable in process and checks the platform before anything that starts a unit; the interpreter is probed with `<interpreter> [flags] -c <code>` reading `sys.version_info`, and pytest by importing it in that code (no `-m`, no `--version`, no future import in the probe); one `ERROR: ` line per failed precondition naming the missing source or interpreter path, the version line naming 3.10 and 3.11, the pytest line followed directly by a line holding `-m venv` and `pip install pytest`, exactly `ERROR: Linux is required`; usage errors as `ERROR: ` lines naming ORCHESTRAIL_TEST_PYTHON, the report directory or the unknown `--only` id; `interpreter.path` is ORCHESTRAIL_TEST_PYTHON verbatim, otherwise the `sys.executable` of `python3` on PATH, `interpreter.version` its `sys.version`; `units[].logs` are the absolute `<run dir>/logs/<id>.out` and `.err`; sequential units report `shards: []`; `--only` reports only the selected units; unittest `counts` come from the merged records (ran includes skipped); validator identity `<description>#<n>` with n from 1 for every description; check identity is the unit id; `validator_groups` from `<results>.groups/index.tsv` and `NN.log`, `time_ms` from the `  time_ms=` line after the matching result line of the validator's stdout log, null when absent; a passing run without `--report-dir` or `--keep` still prints `Report:` and removes `${TMPDIR}/orchestrail-tests.*`; `revision.dirty_paths` includes untracked files; the run directory's bin is the first PATH entry of a unit; a missing results file is left unconstrained
         tdd: test amended — test_units_run_one_at_a_time_in_test_set_order, test_a_sharded_unit_runs_once_without_shards, test_only_runs_the_named_units_in_test_set_order, test_validator_groups_take_names_from_the_index_and_times_from_the_validator_log — each passing run that reads report.json now passes `--keep`; the originals read the report of a passing run made without `--report-dir` or `--keep`, whose run directory the removal rule deletes (pinned by the frozen test_a_passing_run_removes_its_temporary_run_directory_unless_kept), so they contradicted the specified behaviour; no assertion changed; new test fingerprint sha256:1b9565f55d390d199e27f0850528b34944e84940760231d9f9bc110034d2b5d4
         tdd: green output — OUTPUT 6fc9b652609bb535e74383311d3e7a37 | sha256:60d125012bd4afdbfcf1e9ae6c6fb40287e783c5bd327f2498846d89cd747157 | exit:0 | capture:complete (3.14, whole suite 92/92: frozen set 35/35 intact against the red digest, the 57 earlier tests unchanged); 3.12.16 OUTPUT 0a0e66dedd0f7a95561b2b6499eeb1ad | sha256:b8a47e3cabc7ea75db79b75e531b4adbec9ac4edd4ca59243a9b0ca6bf9d6e5e | exit:0 | capture:complete (92/92)
         verification — lint-instructions OUTPUT 8fca0f82a996593f0cb72c42898c3134 | sha256:926499d53c58c1e505e8d95d829c53b3f23299f98f1e42b2a0523ac03d724f76 | exit:0 | capture:complete; real tree `--only spec-draft-contract,measure-context` OUTPUT 71d4ca3d2e361133b033f983f6588e1b | sha256:5da91258b515954ed0d5c35c8e21c4c6f679ab4b8686599dc73a942045c3cee5 | exit:0 | capture:complete (two [PASS] lines in test-set order, temporary run directory removed); real tree `--only repo-set --report-dir` OUTPUT 54991a4f18f41be6c94a714abb38316e | sha256:574cca3949559de4459f09070e4ccc4fac2ac971ead74561e98779a7f8f44ebf | exit:0 | capture:complete (38 coverage records through the bootstrap, run directory holds only report.json, logs/, records/, bin/); runbook lint not applicable (no shell file changed); typecheck none configured; build not run (deploys, owner-run); full validator not run (runner-only leaf, orchestrator instruction); implementation sha256 6fecbfb8c5cd65cc1a008bae3da2b0df02eb963d8723964fd744ebe5d9045578
         tdd: implementation note — the engine uses plain classes, not dataclasses, because the suite loads it by path without registering a module; a signal-killed unit records exit 128+N; the validator's counts are ran, skipped and failures from its results records with errors null; the excerpt joins the stdout log, the stderr log and a launch or log diagnostic before taking the last 60 lines; with `--only`, preconditions check only the selected units
         observation — the composite criterion expects `--sequential --only …` to report `not-applicable (partial-selection)`, while the ceiling requirement orders `sequential-fallback` before `partial-selection`; the verdict is owned by the ceiling leaf, which should reconcile the two (this leaf always reports `not-enforced (sequential-fallback)` as a placeholder); the launcher's usage comment still lists only `--list` and `--help`
         finalize — architecture.md still describes the engine as not running units: proposed delta returned (not applied); no top-level file added under scripts/, inventory counts unchanged; plan T-01c → done returned as a delta; composite T-01 rollup stays in-progress (T-01d and T-01e not started), no change; compress-state request returned
         context-receipt: validator packet sha256:5aab6dc7170fe2d9da5a6c5df70a050abf225a2ba70d7e8353119cb560fbb9a4 fresh epoch 1; context-expansion: validator spec:029-test-suite-optimization.md → REQ-04–REQ-18, REQ-31–REQ-37, REQ-48, DM-2–DM-7, C-1–C-3, G5 — interface
         pav-check — verdict DONE (validator commit range 7b716fa..ffa30cc); AC-04–AC-12 and AC-17 met; frozen set 35/35 present once each against the red digest, test fingerprint sha256:1b9565f55d390d199e27f0850528b34944e84940760231d9f9bc110034d2b5d4 and implementation sha256:6fecbfb8c5cd65cc1a008bae3da2b0df02eb963d8723964fd744ebe5d9045578 equal the recorded values; the four amendments only add `--keep` (reason blames the tests: DM-2 removal rule); no skip or xfail introduced; suite 92/92 under 3.14.4 OUTPUT af7ab294dc48f363f6eeed7c4e74f5a7 | sha256:fb858d1ceb5a7b13124eb3a5b968eb386e306ddeceb3c7678f2aa19be3f388df | exit:0 | capture:complete and 3.12.16 OUTPUT 1b98391b6cbd97b8b77a68c3eb5a6e8e | sha256:3d182fa9320724da4d0c57a92f86147f3fd0fa31791c138885d8f816061a8167 | exit:0 | capture:complete; lint-instructions OUTPUT dcffb5c3c77e14be41c5748c6b62cd97 | sha256:539db2343efa8ea9456663e29f6e18be79c5971e8b52b606ce71cbd5eb5e6bfe | exit:0 | capture:complete; runbook lint OUTPUT 85d0cbd07a1ce80d85bf5312a6e1afd9 | sha256:84e6deea5ddc824a1195095871b116917e5db98dd75c6ab2913383dda9a5b859 | exit:0 | capture:complete; real tree `--sequential --only spec-draft-contract,measure-context,repo-set --report-dir` exit 0, three [PASS] lines in test-set order, run directory holds only report.json, logs/, records/, bin/; no planning identifier in the product diff or commit messages; full validator not run (runner-only leaf); optional findings only — (1) the engine's by-path load of run_tests_unit.py writes scripts/__pycache__/run_tests_unit.cpython-*.pyc into the checkout during a run (bytecode is permitted checkout state by REQ-48, but G5 says the runner writes only its run directory and lock); (2) an unwritable lock location (git dir or runtime dir) raises an uncaught PermissionError, a traceback and exit 1, which C-2 reserves for a unit that did not pass; an unwritable report.json likewise; (3) `time_ms` pairs results with stdout `[PASS] `/`[FAIL] `/`[SKIP] ` lines by position, so a multi-line failure message containing such a line shifts later group times; (4) a validator that exits 0 without a results file passes with no coverage records — acceptable until the validator writes the file, then it should be `error`; (5) the launcher's header comment still lists only `--list` and `--help`
         pav-propose (batch) — 5 proposals returned as a section-append delta for `## Improvement Proposals (T-01c)`: Do Now 2 (no bytecode write by the engine; explicit ERROR and C-2 code for an unusable lock location or report file), recorded for later review and not applied; Do Later 1 (missing validator results file → `error` once the validator writes it); Optional 2 (pair `time_ms` with results by description text, not position; refresh the launcher header comment)
         pav-close — orchestrated mode: plan.md T-01c done → reviewed and the compress-state request returned as deltas, not written; composite T-01 integration validation waits for T-01d and T-01e (atomic-validation not-started)
  context-packet: implementer sha256:d4b1c35ba21e19792cfb3746e578602a9e0e08a747f8d01523a09cd7f988a768
  commits: 9f35c3a, b8dd087, ffa30cc
  context-packet: validator sha256:5aab6dc7170fe2d9da5a6c5df70a050abf225a2ba70d7e8353119cb560fbb9a4
  pr: https://github.com/AlekseiChirkov/orchestrail/pull/232

T-01d | Process ownership and watchdogs | atomic-tests: not-started | atomic-execution: not-started | atomic-validation: not-started
  last_action: created by discovery-decompose
  branch: feat/test-process-ownership
  base_branch: feat/sequential-test-runs
  base_commit: f950e2bcfc5d40b30d726e0c222c48c62feb232a
  target_files: scripts/run-tests.py, scripts/check-run-tests.py
  blocker: none
  notes:
  context-packet: implementer sha256:8ed514c09c50e1dc7a77f57999b11511b76d51b26e9d8ecf8ab7b4ff978672ea

T-01e | Wall clock, host facts, conditions and ceiling verdicts | atomic-tests: not-started | atomic-execution: not-started | atomic-validation: not-started
  last_action: created by discovery-decompose
  target_files: scripts/run-tests.py, scripts/check-run-tests.py
  blocker: none
  notes:

[composite] T-02 | Coverage invariant tooling | rollup: not-started | integration-validation: not-started
  children: T-02a, T-02b
  blocker: none
  notes: classifier — S2=2, S5=2: the static inventory (AC-18) and baseline writing/comparison/history (AC-19–AC-22, AC-52, AC-56) are separately verifiable; nested as Type 2

T-02a | Static test inventory | atomic-tests: not-started | atomic-execution: not-started | atomic-validation: not-started
  last_action: created by discovery-decompose
  target_files: scripts/run-tests.py, scripts/check-run-tests.py
  blocker: none
  notes:

T-02b | Coverage baseline writing, comparison and history guard | atomic-tests: not-started | atomic-execution: not-started | atomic-validation: not-started
  last_action: created by discovery-decompose
  target_files: scripts/run-tests.py, scripts/check-run-tests.py
  blocker: none
  notes:

T-03 | Validator results file, group logs and opt-in timing | atomic-tests: not-started | atomic-execution: not-started | atomic-validation: not-started
  last_action: created by discovery-decompose
  target_files: scripts/validate-contracts.sh, tests/fixtures/validator-runtime/inventory-amendment.json, tests/fixtures/validator-runtime/source_guard.py, tests/fixtures/validator-runtime/source_guard_exceptions.json, .ai/tasks/completed/task-002-git-source-of-truth/state.md, scripts/check-run-tests.py, docs/analysis/<date>-test-suite-prerequisite-results/
  blocker: none
  notes:

[composite] T-04 | Baseline prerequisites | rollup: not-started | integration-validation: not-started
  children: T-04a, T-04b
  blocker: none
  notes: classifier — S2=2, S5=2: the controller helper repair (AC-46) and the lint suite contention check (AC-44) are independent components jointly required by the baseline; nested as Type 2

T-04a | Controller helper under Python 3.11 and later | atomic-tests: not-started | atomic-execution: not-started | atomic-validation: not-started
  last_action: created by discovery-decompose
  target_files: scripts/controller-step.py, scripts/check-controller-step.py, docs/analysis/<date>-test-suite-prerequisite-results/
  blocker: none
  notes:

T-04b | Lint suite under CPU contention | atomic-tests: not-started | atomic-execution: not-started | atomic-validation: not-started
  last_action: created by discovery-decompose
  target_files: scripts/check-lint-instructions.py, docs/analysis/<date>-test-suite-prerequisite-results/
  blocker: none
  notes:

T-05 | Baseline profile, budget and coverage baseline | atomic-tests: not-started | atomic-execution: not-started | atomic-validation: not-started
  last_action: created by discovery-decompose
  target_files: scripts/test-conditions.json, scripts/test-coverage-baseline.json, scripts/test-set.json, docs/analysis/<date>-test-suite-baseline.md, docs/analysis/<date>-test-suite-baseline/, docs/README.md
  blocker: none
  notes:

T-06 | Parallel scheduling and sharding | atomic-tests: not-started | atomic-execution: not-started | atomic-validation: not-started
  last_action: created by discovery-decompose
  target_files: scripts/run-tests.py, scripts/check-run-tests.py, scripts/test-set.json
  blocker: none
  notes:

[composite] T-07 | Validator acceptance concurrency | rollup: not-started | integration-validation: not-started
  children: T-07a, T-07b
  blocker: none
  notes: classifier — S2=2, S5=2, S4=true: the scheduler core proven on stub groups (AC-35, AC-37, AC-50, AC-51) and its integration with the 37 real groups (AC-36, AC-38, AC-40) are separately verifiable; nested as Type 2

T-07a | Acceptance scheduler core | atomic-tests: not-started | atomic-execution: not-started | atomic-validation: not-started
  last_action: created by discovery-decompose
  target_files: scripts/validate-contracts.sh, scripts/check-run-tests.py, tests/fixtures/validator-runtime/inventory-amendment.json, tests/fixtures/validator-runtime/source_guard.py, tests/fixtures/validator-runtime/source_guard_exceptions.json
  blocker: none
  notes:

T-07b | Validator integration of the scheduler | atomic-tests: not-started | atomic-execution: not-started | atomic-validation: not-started
  last_action: created by discovery-decompose
  target_files: scripts/validate-contracts.sh, scripts/check-run-tests.py, tests/fixtures/validator-runtime/inventory-amendment.json, tests/fixtures/validator-runtime/source_guard.py, tests/fixtures/validator-runtime/source_guard_exceptions.json, .ai/tasks/completed/task-002-git-source-of-truth/state.md, docs/analysis/<date>-test-suite-baseline.md, scripts/test-set.json
  blocker: none
  notes:

T-08 | Suite optimization levers and budget verification | atomic-tests: not-started | atomic-execution: not-started | atomic-validation: not-started
  last_action: created by discovery-decompose
  target_files: scripts/test-set.json, tests/golden-runs.py, scripts/check-inventory-amendment.py, tests/git-rails.sh, scripts/check-capture-output.py, scripts/validate-contracts.sh, scripts/test-coverage-baseline.json, tests/fixtures/validator-runtime/, docs/analysis/<date>-test-suite-baseline.md
  blocker: none
  notes: target files are candidates; the baseline budget's lever plan determines the actual set

[composite] T-09 | Documentation, decision record and acceptance | rollup: not-started | integration-validation: not-started
  children: T-09a, T-09b
  blocker: none
  notes: classifier — S2=2, S5=2: documentation with the decision record (AC-47) and the acceptance measurement (AC-48, AC-55) are separately verifiable; nested as Type 2

T-09a | Documentation and decision record | atomic-tests: not-started | atomic-execution: not-started | atomic-validation: not-started
  last_action: created by discovery-decompose
  target_files: .ai/context/runbook.md, scripts/README.md, docs/USAGE.md, docs/GOLDEN-RUNS.md, scripts/check-run-tests.py, .ai/tasks/completed/task-002-git-source-of-truth/state.md
  blocker: none
  notes: the ADR file, its index row and the ADR-0018 status line are returned as a delta for the Orchestrator

T-09b | Acceptance measurement and record | atomic-tests: not-started | atomic-execution: not-started | atomic-validation: not-started
  last_action: created by discovery-decompose
  target_files: docs/analysis/<date>-test-suite-acceptance.md, docs/analysis/<date>-test-suite-acceptance/, docs/README.md, .ai/context/runbook.md, scripts/README.md, docs/USAGE.md, docs/GOLDEN-RUNS.md
  blocker: none
  notes:
### Do Now
- Stop the engine writing interpreter bytecode into the checkout: loading the bootstrap by path creates scripts/__pycache__/run_tests_unit.cpython-*.pyc during every run that has a unittest unit, while the runner is to write only its run directory and lock; set sys.dont_write_bytecode = True before the load or start the engine with -B (scripts/run-tests.py → load_bootstrap; scripts/run-tests.sh) — assigned to the process-ownership leaf
- Report an unusable lock location or report file as an ERROR line with a contract exit code instead of a traceback with exit 1, which is reserved for a unit that did not pass: catch OSError from opening the lock file (git dir or XDG_RUNTIME_DIR) and from writing report.json (scripts/run-tests.py → acquire_lock, run_units) — assigned to the process-ownership leaf
### Do Later
- Once the contract validator writes its results file, treat a validator unit that exits successfully without that file as error instead of a pass with no coverage records; today a missing file counts as complete so that runs before that change still pass (scripts/run-tests.py → read_results, collect_validator) — assigned to the validator results leaf
### Optional
- Pair each time_ms value with its result by description text rather than by counting [PASS]/[FAIL]/[SKIP] stdout lines, so a multi-line failure message containing such a line cannot shift later acceptance-group times (scripts/run-tests.py → result_times, validator_groups)
- Refresh the launcher header comment, which still lists only --list and --help and omits exit codes 1 and 5 (scripts/run-tests.sh)

## Model Selection

selection: complete
provider: anthropic (Claude Code session; the Orchestrator spawns workers through its sub-agent tool)
mode: session default for every leaf — conservative path following the recorded precedent of the bounded-output task (same orchestrating session lineage); the helper wrote empty `Model (Claude)` and `Model (Codex)` columns, and no model identity is written to either
catalog: ~/.config/orchestrail/model-catalog.md
catalog_refreshed: 2026-11-09 (dated notice, 24 days old)
support: unknown — exact identities, context windows and tool bounds of candidate workers were not directly observed on 2026-12-03 (the sub-agent tool exposes only the aliases sonnet, opus, haiku and fable); every catalog model is `harness-unavailable`
fallback: owner configuration names only `openai/gpt-6.1-terra` with effort `high` (quality 4); it is cross-provider for the Claude column and below quality floor 5 of T-01b, T-01d, T-02b, T-03, T-05, T-07a, T-07b and T-08 (helper status `stopped`); for the other leaves the helper returns it as preliminary
recovery: add an Anthropic fallback profile (and a quality-floor-5 profile) to `~/.config/orchestrail/model-fallback.json`, or record observed worker identities, then rerun bulk `/discovery-select-model`
economics: no qualified comparable-task cost evidence; `cost_comparisons` empty
actual execution identity and effort: unobserved
- T-01a: session default; the helper's preliminary fallback `openai/gpt-6.1-terra` is not written to the Claude column (floor 2, no hard category, traits heavy-reasoning; scores C3 A2 V2 R3 Ver3 Crit2 RW2), reasoning recommendation high (owner-configured fallback effort; preliminary, support unverified), description_sha256: 39321781283bd434ca3f517abf36379ae00e5689c61446785d05ab015b961ee0, row_sha256: af5122838be02801bb4492471d5834a34828b6b74128a90061a8db07076f279d
- T-01b: session default, no verified or preliminary recommendation (floor 5, `core-invariant`, traits heavy-reasoning; scores C4 A2 V2 R4 Ver3 Crit3 RW3; helper status `stopped`: the configured fallback is below the floor and every Anthropic candidate is `harness-unavailable`), reasoning recommendation high (owner-configured fallback effort; preliminary, support unverified), description_sha256: 71a547286de3bf83bd6b6b28fc0f962ead3bacbb684d1509b0481247b0c33f96, row_sha256: 0dbf71b50cdaa63e68cb0bb6e0a9a02964b7a62e3b6743fd6feacde4cf5ac002
- T-01c: session default; the helper's preliminary fallback `openai/gpt-6.1-terra` is not written to the Claude column (floor 3, no hard category, traits heavy-reasoning; scores C4 A2 V3 R3 Ver3 Crit3 RW3), reasoning recommendation high (owner-configured fallback effort; preliminary, support unverified), description_sha256: 13d42f808ea8decc81fe36c1c4a1a7190b943b808deae1a5fea17d1e2fd8d191, row_sha256: e804450ac4509ca16a8d2b94d8440f794d238294e9b11579014f476adc8419a1
- T-01d: session default, no verified or preliminary recommendation (floor 5, `high-blast-radius`, traits heavy-reasoning; scores C5 A2 V3 R4 Ver3 Crit3 RW4; helper status `stopped`: the configured fallback is below the floor and every Anthropic candidate is `harness-unavailable`), reasoning recommendation high (owner-configured fallback effort; preliminary, support unverified), description_sha256: 70c40b62f285cf293cdfcf3af248f1ab8f7934db6424bb5647b4f7b83c4a8f51, row_sha256: dd3729580c9949cc7a5c50bab9f683b8c10dd3eb115e5ec970ed76e235491cf9
- T-01e: session default; the helper's preliminary fallback `openai/gpt-6.1-terra` is not written to the Claude column (floor 3, no hard category, traits heavy-reasoning; scores C3 A2 V2 R3 Ver4 Crit3 RW2), reasoning recommendation high (owner-configured fallback effort; preliminary, support unverified), description_sha256: 29746e34e7c925f7a8859e1b78f30b6554c2b3dd33457bbd82954031eff3c8f0, row_sha256: ea974e96d899239fae5bc71eee46349152a4cb81b18b5130abc8123184b07dd1
- T-02a: session default; the helper's preliminary fallback `openai/gpt-6.1-terra` is not written to the Claude column (floor 3, no hard category, traits heavy-reasoning; scores C3 A2 V2 R3 Ver4 Crit3 RW2), reasoning recommendation high (owner-configured fallback effort; preliminary, support unverified), description_sha256: 34c8fa7db5a021792fb81bace38367d4afa7401f64ee903eb88192250678be35, row_sha256: 6fc76ab9b3a41d09c8d55432fcec3651d78efc9d093dddbf40bc3a9d6b13ea25
- T-02b: session default, no verified or preliminary recommendation (floor 5, `core-invariant`, traits heavy-reasoning; scores C4 A2 V3 R4 Ver3 Crit4 RW3; helper status `stopped`: the configured fallback is below the floor and every Anthropic candidate is `harness-unavailable`), reasoning recommendation high (owner-configured fallback effort; preliminary, support unverified), description_sha256: 4dd9eeefba6cffce97dc6de85d0e567ee07a188fdc5d0bc3c9f508476841b6f0, row_sha256: 9ac3716470b7fc14b9b047bde521a04ba87ffe5696d6acbc6ab15f4ff21f19b7
- T-03: session default, no verified or preliminary recommendation (floor 5, `core-invariant`, traits heavy-reasoning; scores C4 A3 V4 R4 Ver3 Crit4 RW4; helper status `stopped`: the configured fallback is below the floor and every Anthropic candidate is `harness-unavailable`), reasoning recommendation high (owner-configured fallback effort; preliminary, support unverified), description_sha256: 8114fc20d1fc8515c748f069e9296222c1318301beb31d840c586ce9dc1405fd, row_sha256: 155b4cf38d74dc3d4809df960caa5f0c122049b88f6bf39a751c9c37f902dc30
- T-04a: session default; the helper's preliminary fallback `openai/gpt-6.1-terra` is not written to the Claude column (floor 2, no hard category, no trait; scores C2 A1 V2 R2 Ver4 Crit2 RW2), reasoning recommendation high (owner-configured fallback effort; preliminary, support unverified), description_sha256: ac98cf3a5f43133ea4cb91e2eb8651f64b879c47784159eaf11192d3d05fe72c, row_sha256: d02da0457093b6ed6ec54caeeab4660168b25834bbeb4df8f5d3926ec4f0a6a6
- T-04b: session default; the helper's preliminary fallback `openai/gpt-6.1-terra` is not written to the Claude column (floor 3, no hard category, traits heavy-reasoning; scores C3 A3 V2 R3 Ver3 Crit2 RW2), reasoning recommendation high (owner-configured fallback effort; preliminary, support unverified), description_sha256: ce2995d9c515b02603eca9e35c0a9f73d61ae17dd92375a427580f68229235bd, row_sha256: 09642721b8f46111d4fb21f7a2637725920a63958a1d8a132858950bfbaf812b
- T-05: session default, no verified or preliminary recommendation (floor 5, `architecture`, `core-invariant`, traits heavy-reasoning; scores C4 A3 V4 R4 Ver2 Crit4 RW4; helper status `stopped`: the configured fallback is below the floor and every Anthropic candidate is `harness-unavailable`), reasoning recommendation high (owner-configured fallback effort; preliminary, support unverified), description_sha256: f4715aa9267829bc4b2516f3a062ea175e4efeb1e0dd98dc083f041275ef523c, row_sha256: d378469bed79da8b78e21fbfb770cd0c9190cff44ec9b7d50b35b9cc1554f430
- T-06: session default; the helper's preliminary fallback `openai/gpt-6.1-terra` is not written to the Claude column (floor 3, no hard category, traits heavy-reasoning; scores C4 A2 V3 R4 Ver3 Crit3 RW3), reasoning recommendation high (owner-configured fallback effort; preliminary, support unverified), description_sha256: 0712a6d4df2199c12b40ffb7d29996fa9d84bdf8409a6832a15a54ba7df656a1, row_sha256: 77e2e39bd846cf91e6a0ff9e7ecb439ed1bc046ea3eeab3a5e14993695f669bf
- T-07a: session default, no verified or preliminary recommendation (floor 5, `core-invariant`, `high-blast-radius`, traits heavy-reasoning; scores C5 A3 V4 R5 Ver3 Crit4 RW4; helper status `stopped`: the configured fallback is below the floor and every Anthropic candidate is `harness-unavailable`), reasoning recommendation high (owner-configured fallback effort; preliminary, support unverified), description_sha256: 19f88376def0e3868f4df0f576b6292e0218ecf11f2561138e34b54b63022391, row_sha256: cad2911e8ee72810a411f922fa3d5e6e1da5b82b28b9d4446c42feee0f59b626
- T-07b: session default, no verified or preliminary recommendation (floor 5, `core-invariant`, traits heavy-reasoning; scores C5 A3 V4 R5 Ver3 Crit4 RW4; helper status `stopped`: the configured fallback is below the floor and every Anthropic candidate is `harness-unavailable`), reasoning recommendation high (owner-configured fallback effort; preliminary, support unverified), description_sha256: 5406c4fc81a843f5ee85b1d8f7dd5b0c70bde59d49dac520d6fc83a7d73a6dd5, row_sha256: 4e864be549f0c27b1ec91bea04d212a5783a8cfb612a30d53bf9465a715a8fe8
- T-08: session default, no verified or preliminary recommendation (floor 5, `core-invariant`, traits heavy-reasoning; scores C4 A4 V4 R4 Ver3 Crit4 RW4; helper status `stopped`: the configured fallback is below the floor and every Anthropic candidate is `harness-unavailable`), reasoning recommendation high (owner-configured fallback effort; preliminary, support unverified), description_sha256: e7ae4e193da902a3b00cfef69619720fe7c9284cd05f79c90453c52f3fa19432, row_sha256: ccfe800637ae0534c414ee0e85ebb2595ab4c5cb0e11d026dbfabd042283e3fb
- T-09a: session default; the helper's preliminary fallback `openai/gpt-6.1-terra` is not written to the Claude column (floor 2, no hard category, no trait; scores C2 A2 V3 R2 Ver4 Crit2 RW2), reasoning recommendation high (owner-configured fallback effort; preliminary, support unverified), description_sha256: 00388e350d177863b474ea86e87b3290e723b593d9c1811e2774a088f5fb16f2, row_sha256: 84465a99a7fa79683aa471b113d2d098d08ba761b668ef404a056e0467e463b0
- T-09b: session default; the helper's preliminary fallback `openai/gpt-6.1-terra` is not written to the Claude column (floor 3, no hard category, traits heavy-reasoning; scores C3 A2 V3 R3 Ver2 Crit3 RW3), reasoning recommendation high (owner-configured fallback effort; preliminary, support unverified), description_sha256: 28564ada5868ce524baf5f9e185d4e30a2427e0bc5a43cac9cd19439551bb2ea, row_sha256: 3f20ac617189cd82b7e6fa62139c4cbe9d74f19ed2002bc6c40a364de472c89d

## Solution Design

### Variants
→ archived to state-archive.md

### Decision
Variant 1. It is the only variant that satisfies the spec's requirements as written (REQ-01–REQ-67, C-1–C-8) while leaving `scripts/sync.sh` and the validator's existing contract unchanged; it follows the launcher pattern of `scripts/measure-context.sh`, the standalone-suite placement of ADR-0029 Decision 3 and the bounded-concurrency design of ADR-0018 Decisions 2–3 with D-02's timing; and it makes the owner's stop condition explicit at three decision points (T-05 step 8, T-08 step 9, T-09b step 7). Decomposition: nine top-level subtasks, seventeen leaves, executed strictly sequentially in plan order.
adr: triggered (new runner and its placement, coverage invariant, ceiling guard D-01/D-04, validator concurrency and timing D-02, interpreter policy D-06, reduced-scale rule D-05) — no provisional record during Discovery because `.ai/adr/` is an Orchestrator-owned shared file; T-09a returns the Accepted ADR required by REQ-56 (next free number, currently 0037) and the ADR-0018 status change as a delta for the Orchestrator.
design-basis: v1 local:adr/index.md=8f35d5c2185b96927c73e02b64057d9db3137ac3e88af0a14b465c3536604f14; local:principles/architecture.md=0d3c81b3aa7c0a3bae451ddfbb9701e8e8c5bf261f5c1197b255e95118a783c8; local:principles/coding.md=b5cf4c24c7b142ec9226198cb663dfc2692881c76d2deb90fb41a29019215d93; local:principles/domain.md=14eca00aa079726365a2113a71669c9cea85a93850ae6c54d4179631ee503fdf; spec:029-test-suite-optimization.md=06c99502808c49f10f2fff2cf2bd81900c054db8269f2efc5ca6bd324da046c8

### Scope
#### In
- Test-set definition, completeness guard, launcher, engine and unit bootstrap (REQ-01–REQ-12, REQ-59).
- Ceiling measurement, verdicts, busy-host warning and host record (REQ-13–REQ-17, REQ-66, REQ-67).
- Coverage invariant: records, static inventory, baseline, comparison, approved changes, history guard, automatic comparison, review obligation (REQ-18–REQ-23, REQ-62, REQ-63, REQ-65).
- Runner scheduling, isolation, attribution, signals, watchdogs, sharding, sequential fallback, tree RSS (REQ-24–REQ-37, REQ-64).
- Validator concurrency and timing under the frozen inventory, guard and ledger (REQ-38–REQ-44, REQ-60, REQ-61).
- Profile, budget and levers (REQ-45–REQ-50, REQ-53, REQ-54); prerequisite repairs (REQ-51, REQ-52).
- Documentation, ADR, acceptance record and unchanged sync preflight (REQ-55–REQ-58).
#### Out
- Cross-run result reuse and scoped check selection (spec 017); pipeline, agent or worktree parallelism (spec 027).
- Spec 008's identity-scan read-error correction; remote CI, containers, the Docker git matrix, paid or live golden runs, deployment.
- Changes to `scripts/sync.sh`, the runbook `test:`/`lint:`/`build:` keys, the 3.11 Python floor, migration to pytest, third-party dependencies other than `pytest` for the golden suite.
- Per-test wall-time assertions; retries; medians of runs.

### Rejected
→ archived to state-archive.md

### Off-limits
- `scripts/sync.sh` must not change (`git diff 1c048be -- scripts/sync.sh` stays empty).
- The runbook `## Commands` keys `test:`, `lint:` and `build:` keep their current values.
- No test is deleted, skipped, sampled, renamed or weakened, and no assertion, table row, `subTest` parameter set or work-determining literal is reduced, without a REQ-22-complete approved change of the permitted kind.
- No `removed`, `skipped`, `count-reduced` or `unit-removed` change is made without the owner's approval; the run stops and reports instead.
- No byte before the warning call at `scripts/validate-contracts.sh:583` changes.
- No new exception in the nested-run guard admits a complete contract validator run.
- No third-party dependency other than `pytest` for the golden suite; no change to the Python 3.11 minimum.
- No result reuse across test runs except interpreter bytecode removed by a cold start.
- No retry of a failed, timed-out or crashed unit, shard or acceptance attempt.
- No wall-time assertion inside an individual test; watchdogs stay watchdogs.
- No planning identifier, `.ai/` path or tool attribution in product files, commit messages, branch names or pull requests.
- No edit of deployed copies under `~/.claude` or `~/.codex`; no write by the runner outside its run directory and lock.
- No heavy suite runs concurrently with another heavy suite on the host during delivery measurements.

### Invariants
- Every unit of `scripts/test-set.json` runs exactly once per full test run and no unit or test executed before the change disappears from a full run.
- The coverage baseline is committed before any later change to a unit source, a file under `tests/` or the contract validator, and every later baseline version keeps every committed identity, count and approved change unless a complete approved change permits otherwise.
- The contract validator's stdout with one job equals its stdout with four jobs byte for byte, and its no-argument command, summary block, exit rule and every focused flag keep their behaviour.
- Every edit to the validator or to a shell or Python file under `tests/` carries its schema-2 amendment (for outer-result changes), a reviewed source-guard re-pin and refreshed identity-ledger rows in the same change.
- The validator, oracle, characterization, warning, nested-guard and identity suites pass on every leaf that touches their inputs.
- Fixture tests coordinate through handshake files, never timing, and fixture runs execute in their own temporary git checkouts.
- Each leaf's tests are written and observed RED before implementation, except where the leaf's Test Plan records a justified smoke or `none` level.

### Acceptance Criteria
- AC-01: every DM-1 violation makes `run-tests.sh` exit 2 naming `scripts/test-set.json`, the JSON path and the rule, with no unit started.
- AC-02: `run-tests.sh --list` prints exactly U-01–U-19 in order with the budget table's slots and shards, and `excluded` holds exactly `scripts/audit-git-matrix/run.sh`.
- AC-03: the completeness test fails naming an extra `scripts/check-*.py` or an unreferenced top-level `tests/*.py` and passes after a unit, exclusion or validator reference is added.
- AC-04: a fixture run with one failing unit leaves exactly one line in each unit's counter file.
- AC-05: a missing source, a 3.10 interpreter or a missing required `pytest` exits 3 with the matching `ERROR:` line (and provisioning line) and starts no unit.
- AC-06: a unit sees the virtual-environment prefix of `ORCHESTRAIL_TEST_PYTHON`, the report's `interpreter.path` equals it, and a relative value exits 2.
- AC-07: unit statuses `pass`, `fail`, `missing-dependency`, `empty`, `error` and `timeout` are assigned as specified, and a non-Linux platform exits 3 with `ERROR: Linux is required`.
- AC-08: stdout holds only the C-3 block with results in test-set order, and stderr holds the progress lines.
- AC-09: every `report.json` validates against DM-3 and its absolute path is the summary's `Report:` value.
- AC-10: a failing unit's last 60 lines follow its excerpt header and the run directory remains.
- AC-11: every C-2 outcome yields its exit code with the specified precedence.
- AC-12: a held lock makes a second run in the same checkout exit 5 with the holder's pid, while a second worktree runs.
- AC-13: `wall_seconds` and `boottime_seconds` have three decimals and differ by 0 to 1.000 s.
- AC-14: wall times 900.001, 900.000, 810.001 and 810.000 s on quiet and busy reference hosts produce exactly the verdicts, stderr lines and exit codes of spec AC-14.
- AC-15: each REQ-16 condition yields its verdict and reason, exit depends only on units and coverage (SIGINT exits 130), and the sequential banner appears twice.
- AC-16: `reference`, `quiet`, `cold_start` and foreign-process counts follow DM-1 and the definitions, run descendants never count, and a foreign suite appearing mid-run turns `quiet` false.
- AC-17: coverage records hold normalized unittest outcomes, one record per check unit and per DM-5 line, and validator inner counts 7 and 2 for the fixture.
- AC-18: `--static-inventory` lists every fixture method in DM-4 identity forms with correct labels and skip markers without running any test.
- AC-19: `--write-baseline` writes a DM-4 baseline only from a clean passing full report of `HEAD` (refusing otherwise), and the delivery history commits the baseline before every later change to a unit source, `tests/` or the validator, with the review records of the REQ-43a, REQ-51 and REQ-52 changes holding before/after DM-5 records and test counts.
- AC-20: `--compare-coverage` reports each REQ-21 violation kind, accepts equivalent `--jobs 1` and `--jobs 3` reports, and relaxes only DM-7 conditional identities within `max_extra_skips`, treating `unknown` as differing and evaluating conditions in the unit environment.
- AC-21: incomplete or wrongly approved records exit 2 naming the index, and complete owner `removed` and `reduced-scale` records by either approver are accepted.
- AC-22: a baseline unit missing from the test set is `unit-missing` unless a complete `unit-removed` change exists.
- AC-23: invalid `--jobs` or `ORCHESTRAIL_TEST_JOBS` values exit 2 naming the source, 1000 clamps to 64, and affinity 6 with a 2-CPU quota defaults to 2.
- AC-24: running slots never exceed `jobs`, and the validator unit receives its effective slots in `ORCHESTRAIL_TEST_JOBS`.
- AC-25: an exclusive unit never overlaps another unit, and units sharing a resource token never overlap.
- AC-26: memory admission keeps the sum of running `memory_mib` within 80 % of `MemAvailable` unless a unit runs alone.
- AC-27: free slots start the admissible unit with the largest `expected_seconds` without waiting for running units.
- AC-28: each unit gets a distinct private `TMPDIR` removed afterwards, and `private` units get private HOME/XDG, an empty git global file and the caller's hygiene pattern path.
- AC-29: each unit's log files hold only its own lines with `--jobs 2` and `--jobs 1`, the runner's streams hold none, and results are equal.
- AC-30: marked leaked descendants stop when their unit ends, unmarked orphans stop when the run ends, `leaked_processes` counts both, and the caller's process group receives no signal.
- AC-31: SIGINT or SIGTERM stops all owned processes within 5 s, marks running units `interrupted` and unstarted units `not-run`, writes the report and exits 130 or 143.
- AC-32: a unit over its `timeout_seconds` is `timeout` while other units continue, and the run exits 1.
- AC-33: `--sequential` runs units one at a time in order without shards, passes `ORCHESTRAIL_TEST_JOBS=1` to the validator and yields `not-enforced`.
- AC-34: each test runs in exactly the shard its digest selects, the shard union equals an unsharded run, shards respect `jobs`, and unit CPU times sum over shards.
- AC-35: invalid `ORCHESTRAIL_TEST_JOBS` makes the default validator exit 2 after the warning and before any result, focused flags ignore it, and the prefix digest at `:4769` is unchanged.
- AC-36: with four jobs, result blocks appear in original order with unchanged text, excerpts and counters, and every group runs once.
- AC-37: the acceptance region starts after earlier checks, hygiene starts after every group tree ends, no group descendant survives, and SIGINT exits 130 with no summary.
- AC-38: with one job the groups run in the validator's own shell without a supervisor, and its stdout equals the four-job stdout.
- AC-39: `ORCHESTRAIL_TEST_TIMINGS=1` adds exactly one `time_ms` line per result, `ORCHESTRAIL_TEST_RESULTS` writes one DM-5 record per result and complete group logs, and stdout is otherwise unchanged.
- AC-40: oracle, characterization, warning, nested-guard and identity suites pass on the delivery revision, every amendment difference carries before, after, requirement and reason, and the guard admits no complete validator run.
- AC-41: the baseline record holds every unit's per-interpreter wall, user, system and peak RSS, validator `time_ms` and inner counts, 20 slowest tests per unit, resource and scale inventories, host facts, revision, the four-slot validator memory run, a budget with predicted makespan ≤ 720 s per interpreter, and the 10 loaded runs for any unit made non-exclusive.
- AC-42: a suite with shared setup fails in teardown when a test writes into the shared fixture and passes otherwise.
- AC-43: a second run opens no path of the first run's directory, every `clock-injected` record names a passing retained real-time test, and every scale value is unchanged or covered by a complete `reduced-scale` record.
- AC-44: the lint suite passes 10 consecutive runs under one busy loop per usable CPU, with a prior failing reproduction committed if any run failed.
- AC-45: every single-pass replacement produces byte-identical results and diagnostics on the current tree and the characterization fixtures.
- AC-46: `controller-step.py version` exits 0 under CPython 3.11, 3.12.16 and 3.14, and the controller suite passes under each reference interpreter.
- AC-47: the runbook, `scripts/README.md`, `docs/USAGE.md` and `docs/GOLDEN-RUNS.md` state the REQ-55 items without the 34–52 minute claim, the Accepted ADR records D-01–D-06, ADR-0018's status names it, and `scripts/sync.sh` is unchanged.
- AC-48: under each reference interpreter, three consecutive qualifying runs of the delivery revision exit 0 with verdict `within` or `within-margin-warning`, no coverage violation, `/usr/bin/time -v` elapsed ≤ 15:00.00 and equal unit statuses, with every attempt recorded.
- AC-49: the bootstrap matches direct execution in exit code and outermost tests for every fixture form, ignores nested runners, merges duplicate ids and preserves the import path rule.
- AC-50: a group's output replays on its own streams at its block, and a group whose worker record is missing prints `acceptance worker record missing` and makes the validator exit 1 while later groups still run.
- AC-51: an acceptance group absent from the `parallel` table never runs concurrently with another group.
- AC-52: a full run against a baseline with a newly skipped test exits 6 with the violation in the report and stdout, and `--only` performs no comparison.
- AC-53: every change that modified a test file has an independent review record containing the REQ-63 statement.
- AC-54: a unit whose two children hold 100 MiB each reports `peak_tree_rss_mib` ≥ 200.
- AC-55: complete default validator runs with one and four jobs have identical stdout without `time_ms` lines and identical results files, every group log yields inner counts, and both runs are recorded.
- AC-56: the history check and `--write-baseline --previous` fail on a later baseline version that silently drops a test, an approved change, a count or a pass outcome, pass with complete approved changes, and fail with `baseline history unavailable` without history.

### Autonomous Decision
| Variant | Simplicity | Reversibility | Codebase fit | Testability | Blast radius | Total |
|---|---|---|---|---|---|---|
| Variant 1 | 2 | 4 | 5 | 5 | 3 | 19 |
| Variant 2 | 3 | 2 | 1 | 3 | 1 | 10 |
| Variant 3 | 3 | 4 | 2 | 3 | 3 | 15 |

**Winner:** Variant 1 — the only variant meeting the specified requirements while keeping the sync preflight and the validator's existing contract unchanged, with per-step deterministic fixtures and explicit rollback.
**Anti-overengineering check:** passed — the runner and the validator scheduler are new abstractions, but each solves a current, concrete problem stated in the spec (the owner's 15-minute requirement, REQ-01–REQ-44); no element serves only a hypothetical need.
**Evidence:** spec 029 C-1–C-8 and Rejected alternatives; ADR-0018 Decisions 2–3; ADR-0020; ADR-0029 Decisions 2–3; `.ai/principles/architecture.md` P3, P7, P8; `.ai/principles/coding.md → Shell scripts`; `scripts/measure-context.sh` launcher pattern; `.ai/tasks/completed/task-008-test-suite-runtime/state.md:76–77` (failed DEBUG timing and cgroup ownership).

## Improvement Proposals (T-01a)

### Do Now
- [batch, not applied] Add subtests for the definition-rule branches the suite does not yet pin: range (timeout_seconds > 3600, memory_mib < 64, expected_seconds < 1), success_exit_codes empty and out of range, requires enum, source-in-argv, unittest-python, interpreter-flags, resource-pattern, duplicate-resource, isolation.home enum, untracked source and exclusion path, duplicate-source, duplicate-path, kind enum, const and type of the top-level constants, NaN and BOM as invalid-json (scripts/check-run-tests.py → test_each_schema_violation_names_its_json_path_and_rule; tests only, adds regression protection for about 20 diagnostics confirmed so far only by a validator probe)
### Do Later
None
### Optional
- Report a duplicate JSON key at the containing object's path instead of `$` (scripts/run-tests.py → reject_duplicate_keys)
- Accept interpreter flags whose value is a separate argv word, such as `-X dev` or `-W error`, between `{python}` and the source (scripts/run-tests.py → check_argv)
- Reject a path that is both a unit source and an excluded path (scripts/run-tests.py → check_exclusions)
- Decide whether basename reference chains may pass through excluded test files or non-test helper scripts; the current reading is fail-closed (scripts/run-tests.py → reachable_test_files)
- Use a distinct rule token instead of `untracked` when git is unavailable or the root is not a checkout (scripts/run-tests.py → tracked_files)

## Improvement Proposals (T-01b)

### Do Now
None
### Do Later
- The sequential-execution engine passes the test-set `source` string verbatim to the bootstrap and runs every unit from the repository root, pinned by a fixture that compares a sharded unit's records with digests of the coverage identities: the bootstrap computes shard digests from the source string it receives and runs it with a relative `__file__`, so a rewritten source or another working directory would misplace shards and break suites that resolve `__file__` later (scripts/run-tests.py → unit launch; owned by the sequential execution leaf)
### Optional
- Write record lines with ASCII escaping (`ensure_ascii=True`) so that any test id, including a custom `id()` with a lone surrogate, round-trips through `read_records` instead of aborting the run with UnicodeEncodeError (scripts/run_tests_unit.py → Recorder.write)
- State in the bootstrap header that `__file__` is the source as passed, `__loader__` is None and stdlib modules the bootstrap imports cannot be shadowed by a module next to the source, unlike direct execution (scripts/run_tests_unit.py → module docstring)
- Tolerate custom result objects without optional reporting methods such as addSubTest or addUnexpectedSuccess by wrapping only the methods present (scripts/run_tests_unit.py → Recorder.attach)
