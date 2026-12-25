# Test suite baseline profile and budget

Date: 2026-12-04. Revision: `8d9b7d8ee0191aad5a8b1a5da4783c030c4e98c8`. Host: the owner's machine (reference host; quiet at the start of the 3.14 run only).

This record is the measured starting point for making the whole test set finish within the
15-minute ceiling. It holds one sequential cold-start run of every unit under each reference
interpreter, the contract validator's per-result times and acceptance group counts, the 20
slowest tests of each unittest unit, the resource, scale and skip-site inventories, and the
critical-path budget that the parallel runner and the suite changes are planned against,
recalibrated on the first full parallel run and the capture helper suite's loaded runs.
Raw reports and derived data are in [the evidence directory](2026-12-04-test-suite-baseline/).

## Runs

Each run was `/usr/bin/time -v bash scripts/run-tests.sh --sequential --keep` from a clean
checkout of `8d9b7d8ee0191aad5a8b1a5da4783c030c4e98c8` after every `__pycache__` directory had been removed (cold start),
with no other test suite on the host and no command naming a suite program issued during
the run. The 3.14 run started once the one-minute load average was below 1.0. The CPython 3.12.16 run set `MISE_PYTHON_VERSION=3.12.16`; the CPython 3.14 run left
it unset. Both virtual environments hold the same packages (pytest 9.2.0 and its
dependencies; only the 3.12.16 environment also holds pip). The run directory was the
runner's default under `/tmp`, copied afterwards; in the committed report copies the
virtual environment prefix is replaced by `<scratchpad>` (one occurrence each).

| Interpreter | Version | Started (UTC) | Runner wall s | time -v elapsed | time -v user s | time -v system s | Runner max RSS MiB | Exit | Original report sha256 | Captured output |
|---|---|---|---:|---|---:|---:|---:|---|---|---|
| 3.12.16 | 3.12.16 | 2026-12-04T01:49:29.332+00:00 | 2188.927 | 36:29.00 | 1865.18 | 680.13 | 121 | 0 | `d78ed11a1a10570b…` | `OUTPUT b0095ec27356b90f6e1f6ce8942d782b \| sha256:cd7a8400103ba072bae7aed925a9366d921314609c1d8bc1bb641cfed91b9942 \| exit:0 \| capture:complete` |
| 3.14 | 3.14.4 | 2026-12-04T02:26:45.123+00:00 | 2252.508 | 37:32.60 | 1912.26 | 702.52 | 131 | 0 | `1af6e0dd3128467b…` | `OUTPUT 72fea5e16c2d8ee6fbf54c53a2c87257 \| sha256:052a8e8604e3a13911532bbd2f0a48068b9ea69e40e2ddaecab83a468d351ea9 \| exit:0 \| capture:complete` |

Every unit passed in both runs; the runner stopped no leaked process. The reports are
`report-3.12.16.json` and `report-3.14.json`; `time-3.12.16.txt` and `time-3.14.txt` hold the
complete `/usr/bin/time -v` output.

Discarded attempts. A first CPython 3.12.16 run of an earlier revision (2212.6 s) failed two
units for reasons outside the code under test: the unit bootstrap ran a relative program
path, so `__file__` differed from direct execution and the finalization coordinator suite
could not find its helper inside a fixture; and one hook installation test chose its
expectation from whether the absolute fixture path contained `claude`, which the run
directory's path did. A second pair of runs of the next revision passed under both
interpreters (2196.2 s and 2269.3 s), but the coverage baseline written from it repeats
contract validator result names that contain retired workflow names, and the instruction
checker's retired-name scan of `scripts/` reported them; the checker now leaves the
generated baseline out of that scan. All three causes were corrected before this
revision, and those runs are not used; their unit times were within a few percent of these.

## Host facts

| Fact | 3.12.16 | 3.14 |
|---|---|---|
| `cpu_model` | 11th Gen Intel(R) Core(TM) i7-1185G7 @ 3.00GHz | 11th Gen Intel(R) Core(TM) i7-1185G7 @ 3.00GHz |
| `usable_cpus` | 8 | 8 |
| `affinity_cpus` | 8 | 8 |
| `cgroup_cpu_limit` | None | None |
| `mem_total_mib` | 15178 | 15178 |
| `mem_available_mib` | 2950 | 6564 |
| `loadavg_1m` | 0.59 | 0.97 |
| `kernel` | 7.0.0-44-generic | 7.0.0-44-generic |
| `other_suite_processes` | 0 | 0 |
| `other_suite_processes_during_run` | 0 | 0 |
| `reference` | True | True |
| `quiet` | False | True |
| `cold_start` | True | True |

Tools: bash `GNU bash, version 5.3.9(1)-release (x86_64-pc-linux-gnu)`; git `git version 2.53.0`.

Quiet: the CPython 3.12.16 run started with 2950 MiB available, below the
6144 MiB quiet threshold, because an interactive browser held most of the memory; the 3.14 run
started with 6564 MiB available and a load of 0.97, so it was quiet at its start (memory
is sampled only at the start; foreign suite processes are sampled throughout and none
appeared). Small page cache mostly inflates I/O-heavy wall and system times (the golden
suite, the validator's git-rails, state tool and finalization fixtures); user CPU and peak
RSS are much less affected, and the two runs differ by about 3 % in total wall time. Test
conditions evaluated to the same values in both runs:

| Condition | Value |
|---|---|
| `effective-user-root` | false |
| `setsid-available` | true |
| `temporary-path-git-word` | false |
| `hygiene-patterns-configured` | false |
| `locale-c-utf8` | true |
| `locale-en-us-utf8` | true |
| `git-2-41-or-later` | true |
| `git-2-45-or-later` | true |
| `git-before-2-41` | false |
| `git-before-2-31` | false |
| `git-overlong-attribute-filter` | false |
| `temporary-filesystem-case-insensitive` | false |
| `dev-full-present` | true |
| `dev-null-character-device` | true |
| `search-only-directory-semantics` | true |
| `unnamed-temporary-files` | true |
| `unshare-user-network-namespace` | true |
| `ed25519-verifier` | false |

## Per-unit profile

Wall is the unit's `duration_seconds`; user and system are the CPU seconds of its process
tree; peak is `peak_tree_rss_mib`, the largest once-per-second sum of the tree's resident memory.

| Unit | Kind | Tests (3.12.16) | 3.12.16 wall s | 3.12.16 user s | 3.12.16 system s | 3.12.16 peak MiB | 3.14 wall s | 3.14 user s | 3.14 system s | 3.14 peak MiB |
|---|---|---|---:|---:|---:|---:|---:|---:|---:|---:|
| `contract-validator` | validator | 897 (2 skipped) | 666.9 | 484.4 | 189.5 | 233.9 | 668.4 | 479.7 | 197.7 | 253.3 |
| `golden-runs` | unittest | 318 (0 skipped) | 644.5 | 404.3 | 243.2 | 151.3 | 684.9 | 431.8 | 260.3 | 178.8 |
| `context-tiering` | unittest | 288 (0 skipped) | 54.3 | 45.9 | 8.3 | 74.1 | 53.1 | 45.1 | 8.1 | 80.6 |
| `lint-instructions-suite` | unittest | 89 (0 skipped) | 80.3 | 77.8 | 2.3 | 107.6 | 82.5 | 80.2 | 2.3 | 117.2 |
| `context-pack` | unittest | 128 (0 skipped) | 23.7 | 20.7 | 4.7 | 58.8 | 23.0 | 20.2 | 4.7 | 65.9 |
| `controller-step` | unittest | 158 (0 skipped) | 87.3 | 71.7 | 15.8 | 96.2 | 89.5 | 74.0 | 16.0 | 83.2 |
| `inventory-amendment` | unittest | 4 (0 skipped) | 76.1 | 74.8 | 1.1 | 97.5 | 73.9 | 72.9 | 1.0 | 107.9 |
| `knowledge-inventory` | unittest | 3 (0 skipped) | 8.9 | 2.8 | 6.3 | 26.9 | 8.6 | 2.7 | 6.3 | 30.7 |
| `repo-set` | unittest | 38 (0 skipped) | 2.2 | 1.7 | 0.6 | 22.5 | 2.4 | 1.8 | 0.6 | 38.8 |
| `audit-instructions-suite` | unittest | 296 (3 skipped) | 135.3 | 119.3 | 15.7 | 91.0 | 143.4 | 126.9 | 16.6 | 100.2 |
| `deploy-skills` | unittest | 69 (0 skipped) | 11.5 | 9.9 | 1.6 | 57.5 | 11.8 | 10.1 | 1.7 | 68.4 |
| `finalization-coordinator` | unittest | 111 (0 skipped) | 52.9 | 36.4 | 17.0 | 52.3 | 55.3 | 40.1 | 16.1 | 60.8 |
| `finalization-safety` | unittest | 23 (0 skipped) | 13.1 | 8.2 | 5.1 | 56.5 | 13.0 | 8.2 | 5.0 | 65.5 |
| `finalization-workflow` | unittest | 83 (0 skipped) | 93.2 | 61.8 | 33.2 | 62.8 | 96.2 | 66.2 | 32.1 | 85.3 |
| `spec-draft-contract` | check | — | 0.1 | 0.0 | 0.0 | 4.4 | 0.1 | 0.0 | 0.0 | 4.4 |
| `lint-instructions` | check | — | 10.8 | 10.7 | 0.1 | 41.9 | 10.9 | 10.8 | 0.1 | 44.9 |
| `measure-context` | check | — | 0.2 | 0.2 | 0.0 | 4.0 | 0.2 | 0.2 | 0.0 | 3.9 |
| `run-tests-suite` | unittest | 189 (0 skipped) | 118.8 | 49.8 | 16.4 | 310.4 | 120.8 | 51.8 | 16.4 | 323.3 |
| `capture-output` | unittest | 187 (0 skipped) | 107.7 | 264.5 | 59.5 | 330.3 | 113.4 | 288.4 | 63.1 | 354.0 |
| **total** |  |  | 2187.8 | 1744.7 | 620.3 |  | 2251.5 | 1811.1 | 648.1 |  |

## Contract validator (CPython 3.12.16)

The validator's 897 results took 666.4 s by their `time_ms` lines: 117.2 s before the acceptance region, 496.7 s in its 37 acceptance groups and 52.5 s after it. The CPython 3.14 run's split was 126.8 s, 493.3 s and 47.9 s. The stream with the time lines is `validator-3.12.16.stdout`; the group index is `validator-groups-3.12.16.tsv`.

### Acceptance groups

| # | Group | time_ms | Inner tests run | Inner tests skipped | Files run |
|---|---|---:|---|---|---|
| 1 | `test_usage_warning_acceptance` | 14070 | 141 | 0 | 26 |
| 2 | `test_usage_report_acceptance` | 28380 | 175 | 1 | 28 |
| 3 | `test_usage_resolution_acceptance` | 11180 | 243 | 0 | 36 |
| 4 | `test_usage_publication_acceptance` | 6030 | 56 | 20 | 9 |
| 5 | `test_usage_contract_export_acceptance` | 610 | 7 | 0 | 1 |
| 6 | `test_usage_current_snapshot_acceptance` | 120 | 15 | 0 | 1 |
| 7 | `test_usage_projection_acceptance` | 6580 | 51 | 0 | 7 |
| 8 | `test_usage_receipt_acceptance` | 60 | 9 | 0 | 1 |
| 9 | `test_usage_analysis_corpus_acceptance` | 70 | 8 | 0 | 1 |
| 10 | `test_usage_warning_policy_acceptance` | 60 | 6 | 0 | 1 |
| 11 | `test_usage_pricing_scenario_acceptance` | 60 | 8 | 0 | 1 |
| 12 | `test_usage_price_snapshot_acceptance` | 70 | 11 | 0 | 1 |
| 13 | `test_usage_diagnostic_registry_acceptance` | 50 | 6 | 0 | 1 |
| 14 | `test_usage_diagnostic_acceptance` | 60 | 7 | 0 | 1 |
| 15 | `test_usage_segment_acceptance` | 60 | 6 | 0 | 1 |
| 16 | `test_usage_attribution_acceptance` | 60 | 7 | 0 | 1 |
| 17 | `test_usage_inventory_acceptance` | 70 | 9 | 0 | 1 |
| 18 | `test_usage_bounded_source_reads_acceptance` | 80 | 14 | 0 | 1 |
| 19 | `test_usage_source_normalization_acceptance` | 1570 | 28 | 0 | 2 |
| 20 | `test_usage_selection_acceptance` | 60 | 7 | 0 | 1 |
| 21 | `test_usage_source_profiles_acceptance` | 70 | 15 | 0 | 1 |
| 22 | `test_usage_entity_acceptance` | 70 | 8 | 0 | 1 |
| 23 | `test_usage_envelope_acceptance` | 70 | 21 | 0 | 1 |
| 24 | `test_usage_schema_acceptance` | 40 | 11 | 0 | 1 |
| 25 | `test_usage_canonical_acceptance` | 80 | 13 | 0 | 1 |
| 26 | `test_model_catalog_acceptance` | 310 | 18 | 0 | 1 |
| 27 | `test_model_selection_acceptance` | 360 | 24 | 0 | 1 |
| 28 | `test_model_plan_acceptance` | 640 | 26 | 0 | 1 |
| 29 | `test_workflow_instruction_contracts` | 40 | — | — | 1 |
| 30 | `test_model_workflow_acceptance` | 1250 | 30 | 0 | 1 |
| 31 | `test_hook_shell_quality_acceptance` | 2920 | 2 | 0 | 1 |
| 32 | `test_native_hook_adapter_acceptance` | 40410 | 38 | 0 | 1 |
| 33 | `test_workflow_hook_coverage_acceptance` | 11060 | 5 | 0 | 1 |
| 34 | `test_hook_timing_acceptance` | 23770 | 51 | 0 | 1 |
| 35 | `test_git_rails_acceptance` | 243200 | 2336 | 0 | 1 |
| 36 | `test_user_hook_installation_acceptance` | 23430 | 78 | 0 | 1 |
| 37 | `test_state_tool_acceptance` | 79670 | 383 | 0 | 1 |

`test_workflow_instruction_contracts` prints nothing when it passes, so it has no inner counts.

### Every result

Identity is the result description with its occurrence number, as the coverage baseline names it.

| # | Result | Status | time_ms |
|---|---|---:|---:|
| 1 | `## Task Analysis has writer#1` | PASS | 10 |
| 2 | `decomposition#1` | PASS | 0 |
| 3 | `## Solution Design has writer#1` | PASS | 0 |
| 4 | `## Subtask Progress has writer#1` | PASS | 0 |
| 5 | `## Execution Report has writer#1` | PASS | 0 |
| 6 | `## Contract Check has writer#1` | PASS | 0 |
| 7 | `## Code Review has writer#1` | PASS | 0 |
| 8 | `## Issue List has writer#1` | PASS | 0 |
| 9 | `## Fix-Tasks has writer#1` | PASS | 10 |
| 10 | `## Deferred has writer#1` | PASS | 0 |
| 11 | `Atomic status vocabulary line present in workflow-globals#1` | PASS | 0 |
| 12 | `Atomic status 'not-started' defined in workflow-globals vocabulary line#1` | PASS | 0 |
| 13 | `Atomic status 'in-progress' defined in workflow-globals vocabulary line#1` | PASS | 0 |
| 14 | `Atomic status 'complete' defined in workflow-globals vocabulary line#1` | PASS | 0 |
| 15 | `Atomic status 'blocked' defined in workflow-globals vocabulary line#1` | PASS | 0 |
| 16 | `Atomic status 'skipped' defined in workflow-globals vocabulary line#1` | PASS | 0 |
| 17 | `Atomic status 'failed' defined in workflow-globals vocabulary line#1` | PASS | 10 |
| 18 | `plan.md status 'not-started' has a row in the workflow-globals status table#1` | PASS | 0 |
| 19 | `plan.md status 'in-progress' has a row in the workflow-globals status table#1` | PASS | 0 |
| 20 | `plan.md status 'done' has a row in the workflow-globals status table#1` | PASS | 0 |
| 21 | `plan.md status 'reviewed' has a row in the workflow-globals status table#1` | PASS | 0 |
| 22 | `plan.md status 'deferred' has a row in the workflow-globals status table#1` | PASS | 0 |
| 23 | `plan.md status 'blocked' has a row in the workflow-globals status table#1` | PASS | 0 |
| 24 | `plan.md status 'not-reached' has a row in the workflow-globals status table#1` | PASS | 0 |
| 25 | `pd-analyze references memory/state.md#1` | PASS | 0 |
| 26 | `pd-analyze references principles/architecture.md#1` | PASS | 0 |
| 27 | `pae-implement references runbook.md#1` | PASS | 10 |
| 28 | `Translation table#1` | PASS | 0 |
| 29 | `Translation table#2` | PASS | 0 |
| 30 | `Translation table#3` | PASS | 0 |
| 31 | `Translation table#4` | PASS | 0 |
| 32 | `Translation table#5` | PASS | 0 |
| 33 | `pd-archive.md exists#1` | PASS | 0 |
| 34 | `compress-state protects state-archive pointers#1` | PASS | 0 |
| 35 | `workflow-globals has [composite] block kind#1` | PASS | 0 |
| 36 | `workflow-globals has rollup#1` | PASS | 10 |
| 37 | `workflow-globals has integration-validation#1` | PASS | 0 |
| 38 | `phase-composite-validation.md exists#1` | PASS | 0 |
| 39 | `pav-close triggers composite validation#1` | PASS | 0 |
| 40 | `pe-execute handles composite rows#1` | PASS | 0 |
| 41 | `pe-finalize has composite reconciliation#1` | PASS | 0 |
| 42 | `pae-finalize has composite rollup step#1` | PASS | 0 |
| 43 | `COMPOSITE#1` | PASS | 0 |
| 44 | `COMPOSITE#2` | PASS | 0 |
| 45 | `COMPOSITE#3` | PASS | 10 |
| 46 | `COMPOSITE#4` | PASS | 0 |
| 47 | `COMPOSITE#5` | PASS | 0 |
| 48 | `COMPOSITE#6` | PASS | 0 |
| 49 | `COMPOSITE#7` | PASS | 10 |
| 50 | `pd-decompose references autonomous classifier (S1-S5)#1` | PASS | 0 |
| 51 | `pd-decompose enforces depth-2 cap#1` | PASS | 0 |
| 52 | `workflow-reference has Autonomous Subtask Classifier#1` | PASS | 0 |
| 53 | `workflow-reference has Type 2 nesting rule (S2>=2 AND S5>=2)#1` | PASS | 0 |
| 54 | `workflow-reference has Type 3 rule (S4 AND S3>=2)#1` | PASS | 0 |
| 55 | `pv-create-fixes has D8 sibling naming#1` | PASS | 0 |
| 56 | `pv-create-fixes reverts composite on fix creation#1` | PASS | 0 |
| 57 | `pd-finalize exempts composites from Steps-count rule#1` | PASS | 10 |
| 58 | `pae-implement has tripwire check#1` | PASS | 0 |
| 59 | `## Decomposition Decisions in workflow-reference#1` | PASS | 0 |
| 60 | `C-1#1` | PASS | 0 |
| 61 | `C-1#2` | PASS | 0 |
| 62 | `C-1#3` | PASS | 0 |
| 63 | `C-1#4` | PASS | 0 |
| 64 | `C-2#1` | PASS | 0 |
| 65 | `C-2#2` | PASS | 10 |
| 66 | `C-2#3` | PASS | 0 |
| 67 | `C-2#4` | PASS | 0 |
| 68 | `C-2#5` | PASS | 0 |
| 69 | `C-2#6` | PASS | 0 |
| 70 | `C-2#7` | PASS | 0 |
| 71 | `C-2#8` | PASS | 0 |
| 72 | `C-3#1` | PASS | 0 |
| 73 | `C-3#2` | PASS | 10 |
| 74 | `M-1#1` | PASS | 0 |
| 75 | `M-1#2` | PASS | 0 |
| 76 | `M-2#1` | PASS | 0 |
| 77 | `M-2#2` | PASS | 0 |
| 78 | `M-3#1` | PASS | 0 |
| 79 | `TDD#1` | PASS | 0 |
| 80 | `TDD#2` | PASS | 20 |
| 81 | `TDD#3` | PASS | 0 |
| 82 | `TDD#4` | PASS | 0 |
| 83 | `TDD#5` | PASS | 0 |
| 84 | `TDD#6` | PASS | 10 |
| 85 | `TDD#7` | PASS | 0 |
| 86 | `TDD#8` | PASS | 0 |
| 87 | `TDD#9` | PASS | 0 |
| 88 | `TDD#10` | PASS | 0 |
| 89 | `TDD#11` | PASS | 0 |
| 90 | `TDD#12` | PASS | 0 |
| 91 | `TDD#13` | PASS | 0 |
| 92 | `TDD#14` | PASS | 10 |
| 93 | `TDD#15` | PASS | 0 |
| 94 | `TDD#16` | PASS | 0 |
| 95 | `TDD#17` | PASS | 0 |
| 96 | `TDD#18` | PASS | 0 |
| 97 | `TDD#19` | PASS | 10 |
| 98 | `TDD#20` | PASS | 0 |
| 99 | `TDD#21` | PASS | 0 |
| 100 | `TDD#22` | PASS | 0 |
| 101 | `TDD#23` | PASS | 0 |
| 102 | `TDD#24` | PASS | 10 |
| 103 | `TDD#25` | PASS | 0 |
| 104 | `TDD#26` | PASS | 0 |
| 105 | `TDD#27` | PASS | 0 |
| 106 | `TDD#28` | PASS | 0 |
| 107 | `TDD#29` | PASS | 0 |
| 108 | `TDD#30` | PASS | 10 |
| 109 | `TDD#31` | PASS | 0 |
| 110 | `TDD#32` | PASS | 0 |
| 111 | `TDD#33` | PASS | 200 |
| 112 | `TDD#34` | PASS | 0 |
| 113 | `TDD#35` | PASS | 0 |
| 114 | `ORCH#1` | PASS | 0 |
| 115 | `ORCH#2` | PASS | 0 |
| 116 | `ORCH#3` | PASS | 0 |
| 117 | `ORCH#4` | PASS | 0 |
| 118 | `ORCH#5` | PASS | 0 |
| 119 | `ORCH#6` | PASS | 20 |
| 120 | `ORCH#7` | PASS | 20 |
| 121 | `ORCH#8` | PASS | 0 |
| 122 | `ORCH#9` | PASS | 0 |
| 123 | `ORCH#10` | PASS | 10 |
| 124 | `ORCH#11` | PASS | 0 |
| 125 | `ORCH#12` | PASS | 0 |
| 126 | `ORCH#13` | PASS | 0 |
| 127 | `ORCH#14` | PASS | 0 |
| 128 | `ORCH#15` | PASS | 10 |
| 129 | `ORCH#16` | PASS | 0 |
| 130 | `ORCH#17` | PASS | 0 |
| 131 | `ORCH#18` | PASS | 0 |
| 132 | `ORCH#19` | PASS | 0 |
| 133 | `ORCH#20` | PASS | 10 |
| 134 | `ORCH#21` | PASS | 0 |
| 135 | `ORCH#22` | PASS | 0 |
| 136 | `ORCH#23` | PASS | 0 |
| 137 | `ORCH#24` | PASS | 0 |
| 138 | `ORCH#25` | PASS | 0 |
| 139 | `ORCH#26` | PASS | 10 |
| 140 | `ORCH#27` | PASS | 10 |
| 141 | `ORCH#28` | PASS | 0 |
| 142 | `ORCH#29` | PASS | 0 |
| 143 | `ORCH#30` | PASS | 10 |
| 144 | `ORCH#31` | PASS | 0 |
| 145 | `ORCH#32` | PASS | 0 |
| 146 | `ORCH#33` | PASS | 10 |
| 147 | `ORCH#34` | PASS | 0 |
| 148 | `ORCH#35` | PASS | 0 |
| 149 | `ORCH#36` | PASS | 10 |
| 150 | `ORCH#37` | PASS | 0 |
| 151 | `ORCH#38` | PASS | 0 |
| 152 | `ORCH#39` | PASS | 0 |
| 153 | `ORCH#40` | PASS | 10 |
| 154 | `ORCH#41` | PASS | 0 |
| 155 | `ORCH#42` | PASS | 0 |
| 156 | `ORCH#43` | PASS | 0 |
| 157 | `ORCH#44` | PASS | 0 |
| 158 | `ORCH#45` | PASS | 0 |
| 159 | `ORCH#46` | PASS | 0 |
| 160 | `ORCH#47` | PASS | 10 |
| 161 | `ORCH#48` | PASS | 0 |
| 162 | `ORCH#49` | PASS | 0 |
| 163 | `ORCH#50` | PASS | 0 |
| 164 | `ORCH#51` | PASS | 0 |
| 165 | `ORCH#52` | PASS | 0 |
| 166 | `ORCH#53` | PASS | 10 |
| 167 | `ORCH#54` | PASS | 0 |
| 168 | `ORCH#55` | PASS | 0 |
| 169 | `ORCH#56` | PASS | 0 |
| 170 | `ORCH#57` | PASS | 10 |
| 171 | `ORCH#58` | PASS | 0 |
| 172 | `ORCH#59` | PASS | 0 |
| 173 | `ORCH#60` | PASS | 0 |
| 174 | `ORCH#61` | PASS | 0 |
| 175 | `ORCH#62` | PASS | 10 |
| 176 | `ORCH#63` | PASS | 0 |
| 177 | `ORCH#64` | PASS | 0 |
| 178 | `ORCH#65` | PASS | 0 |
| 179 | `ORCH#66` | PASS | 10 |
| 180 | `ORCH#67` | PASS | 0 |
| 181 | `ORCH#68` | PASS | 0 |
| 182 | `ORCH#69` | PASS | 10 |
| 183 | `ORCH#70` | PASS | 120 |
| 184 | `REF#1` | PASS | 10 |
| 185 | `REF#2` | PASS | 0 |
| 186 | `REF#3` | PASS | 0 |
| 187 | `REF#4` | PASS | 0 |
| 188 | `REF#5` | PASS | 0 |
| 189 | `REF#6` | PASS | 10 |
| 190 | `REF#7` | PASS | 0 |
| 191 | `REF#8` | PASS | 0 |
| 192 | `REF#9` | PASS | 0 |
| 193 | `REF#10` | PASS | 0 |
| 194 | `REF#11` | PASS | 10 |
| 195 | `REF#12` | PASS | 0 |
| 196 | `REF#13` | PASS | 0 |
| 197 | `REF#14` | PASS | 0 |
| 198 | `REF#15` | PASS | 0 |
| 199 | `REF#16` | PASS | 0 |
| 200 | `REF#17` | PASS | 0 |
| 201 | `DESC#1` | PASS | 10 |
| 202 | `DESC#2` | PASS | 0 |
| 203 | `DESC#3` | PASS | 0 |
| 204 | `DESC#4` | PASS | 10 |
| 205 | `DESC#5` | PASS | 0 |
| 206 | `DESC#6` | PASS | 0 |
| 207 | `DESC#7` | PASS | 10 |
| 208 | `DESC#8` | PASS | 0 |
| 209 | `DESC#9` | PASS | 10 |
| 210 | `DESC#10` | PASS | 0 |
| 211 | `DESC#11` | PASS | 10 |
| 212 | `DESC#12` | PASS | 10 |
| 213 | `DESC#13` | PASS | 0 |
| 214 | `DESC#14` | PASS | 10 |
| 215 | `DESC#15` | PASS | 10 |
| 216 | `DESC#16` | PASS | 0 |
| 217 | `DESC#17` | PASS | 10 |
| 218 | `DESC#18` | PASS | 10 |
| 219 | `DESC#19` | PASS | 10 |
| 220 | `DESC#20` | PASS | 0 |
| 221 | `DESC#21` | PASS | 10 |
| 222 | `DESC#22` | PASS | 10 |
| 223 | `DESC#23` | PASS | 0 |
| 224 | `DESC#24` | PASS | 10 |
| 225 | `DESC#25` | PASS | 0 |
| 226 | `TDD#36` | PASS | 10 |
| 227 | `TDD#37` | PASS | 0 |
| 228 | `TDD#38` | PASS | 0 |
| 229 | `ARCH#1` | PASS | 10 |
| 230 | `ARCH#2` | PASS | 0 |
| 231 | `PROT#1` | PASS | 0 |
| 232 | `PROT#2` | PASS | 10 |
| 233 | `PROT#3` | PASS | 0 |
| 234 | `PROT#4` | PASS | 0 |
| 235 | `PROT#5` | PASS | 0 |
| 236 | `PROT#6` | PASS | 0 |
| 237 | `QUICK#1` | PASS | 10 |
| 238 | `QUICK#2` | PASS | 0 |
| 239 | `DEPLOY#1` | PASS | 0 |
| 240 | `DEPLOY#2` | PASS | 0 |
| 241 | `DEPLOY#3` | PASS | 10 |
| 242 | `DEPLOY#4` | PASS | 0 |
| 243 | `DEPLOY#5` | PASS | 0 |
| 244 | `DEPLOY#6` | PASS | 10 |
| 245 | `DEPLOY#7` | PASS | 0 |
| 246 | `DEPLOY#8` | PASS | 0 |
| 247 | `DEPLOY#9` | PASS | 0 |
| 248 | `DEPLOY#10` | PASS | 10 |
| 249 | `DEPLOY#11` | PASS | 0 |
| 250 | `DEPLOY#12` | PASS | 0 |
| 251 | `DEPLOY#13` | PASS | 0 |
| 252 | `DEPLOY#14` | PASS | 0 |
| 253 | `DEPLOY#15` | PASS | 10 |
| 254 | `DEPLOY#16` | PASS | 0 |
| 255 | `DEPLOY#17` | PASS | 0 |
| 256 | `DEPLOY#18` | PASS | 10 |
| 257 | `DEPLOY#19` | PASS | 0 |
| 258 | `DEPLOY#20` | PASS | 0 |
| 259 | `DEPLOY#21` | PASS | 10 |
| 260 | `DEPLOY#22` | PASS | 0 |
| 261 | `DEPLOY#23` | PASS | 0 |
| 262 | `DEPLOY#24` | PASS | 0 |
| 263 | `DEPLOY#25` | PASS | 10 |
| 264 | `DEPLOY#26` | PASS | 0 |
| 265 | `DEPLOY#27` | PASS | 0 |
| 266 | `DEPLOY#28` | PASS | 10 |
| 267 | `DEPLOY#29` | PASS | 0 |
| 268 | `DEPLOY#30` | PASS | 0 |
| 269 | `DEPLOY#31` | PASS | 10 |
| 270 | `DEPLOY#32` | PASS | 0 |
| 271 | `DEPLOY#33` | PASS | 10 |
| 272 | `DEPLOY#34` | PASS | 0 |
| 273 | `DEPLOY#35` | PASS | 10 |
| 274 | `DEPLOY#36` | PASS | 0 |
| 275 | `DEPLOY#37` | PASS | 10 |
| 276 | `DEPLOY#38` | PASS | 0 |
| 277 | `DEPLOY#39` | PASS | 10 |
| 278 | `DEPLOY#40` | PASS | 0 |
| 279 | `DEPLOY#41` | PASS | 0 |
| 280 | `DEPLOY#42` | PASS | 0 |
| 281 | `DEPLOY#43` | PASS | 10 |
| 282 | `DEPLOY#44` | PASS | 0 |
| 283 | `DEPLOY#45` | PASS | 0 |
| 284 | `DEPLOY#46` | PASS | 0 |
| 285 | `DEPLOY#47` | PASS | 0 |
| 286 | `DEPLOY#48` | PASS | 10 |
| 287 | `DEPLOY#49` | PASS | 0 |
| 288 | `DEPLOY#50` | PASS | 0 |
| 289 | `DEPLOY#51` | PASS | 0 |
| 290 | `DEPLOY#52` | PASS | 0 |
| 291 | `DEPLOY#53` | PASS | 10 |
| 292 | `DEPLOY#54` | PASS | 0 |
| 293 | `DEPLOY#55` | PASS | 0 |
| 294 | `DEPLOY#56` | PASS | 0 |
| 295 | `DEPLOY#57` | PASS | 0 |
| 296 | `DEPLOY#58` | PASS | 10 |
| 297 | `DEPLOY#59` | PASS | 0 |
| 298 | `DEPLOY#60` | PASS | 0 |
| 299 | `DEPLOY#61` | PASS | 0 |
| 300 | `DEPLOY#62` | PASS | 10 |
| 301 | `DEPLOY#63` | PASS | 0 |
| 302 | `DEPLOY#64` | PASS | 0 |
| 303 | `DEPLOY#65` | PASS | 10 |
| 304 | `DEPLOY#66` | PASS | 0 |
| 305 | `DEPLOY#67` | PASS | 0 |
| 306 | `DEPLOY#68` | PASS | 10 |
| 307 | `DEPLOY#69` | PASS | 0 |
| 308 | `DEPLOY#70` | PASS | 10 |
| 309 | `DEPLOY#71` | PASS | 0 |
| 310 | `DEPLOY#72` | PASS | 10 |
| 311 | `DEPLOY#73` | PASS | 0 |
| 312 | `DEPLOY#74` | PASS | 10 |
| 313 | `DEPLOY#75` | PASS | 0 |
| 314 | `DEPLOY#76` | PASS | 10 |
| 315 | `DEPLOY#77` | PASS | 0 |
| 316 | `DEPLOY#78` | PASS | 10 |
| 317 | `DEPLOY#79` | PASS | 0 |
| 318 | `DEPLOY#80` | PASS | 10 |
| 319 | `DEPLOY#81` | PASS | 10 |
| 320 | `DEPLOY#82` | PASS | 0 |
| 321 | `DEPLOY#83` | PASS | 10 |
| 322 | `DEPLOY#84` | PASS | 0 |
| 323 | `DEPLOY#85` | PASS | 10 |
| 324 | `DEPLOY#86` | PASS | 0 |
| 325 | `DEPLOY#87` | PASS | 10 |
| 326 | `DEPLOY#88` | PASS | 0 |
| 327 | `DEPLOY#89` | PASS | 10 |
| 328 | `DEPLOY#90` | PASS | 0 |
| 329 | `DEPLOY#91` | PASS | 10 |
| 330 | `DEPLOY#92` | PASS | 0 |
| 331 | `DEPLOY#93` | PASS | 10 |
| 332 | `DEPLOY#94` | PASS | 0 |
| 333 | `DEPLOY#95` | PASS | 10 |
| 334 | `DEPLOY#96` | PASS | 0 |
| 335 | `DEPLOY#97` | PASS | 10 |
| 336 | `DEPLOY#98` | PASS | 0 |
| 337 | `DEPLOY#99` | PASS | 10 |
| 338 | `DEPLOY#100` | PASS | 10 |
| 339 | `DEPLOY#101` | PASS | 0 |
| 340 | `DEPLOY#102` | PASS | 10 |
| 341 | `DEPLOY#103` | PASS | 0 |
| 342 | `DEPLOY#104` | PASS | 10 |
| 343 | `DEPLOY#105` | PASS | 0 |
| 344 | `DEPLOY#106` | PASS | 10 |
| 345 | `DEPLOY#107` | PASS | 0 |
| 346 | `DEPLOY#108` | PASS | 10 |
| 347 | `DEPLOY#109` | PASS | 0 |
| 348 | `DEPLOY#110` | PASS | 10 |
| 349 | `DEPLOY#111` | PASS | 0 |
| 350 | `DEPLOY#112` | PASS | 10 |
| 351 | `DEPLOY#113` | PASS | 0 |
| 352 | `DEPLOY#114` | PASS | 10 |
| 353 | `DEPLOY#115` | PASS | 0 |
| 354 | `DEPLOY#116` | PASS | 10 |
| 355 | `DEPLOY#117` | PASS | 0 |
| 356 | `DEPLOY#118` | PASS | 10 |
| 357 | `DEPLOY#119` | PASS | 0 |
| 358 | `DEPLOY#120` | PASS | 10 |
| 359 | `DEPLOY#121` | PASS | 0 |
| 360 | `DEPLOY#122` | PASS | 10 |
| 361 | `DEPLOY#123` | PASS | 0 |
| 362 | `DEPLOY#124` | PASS | 10 |
| 363 | `DEPLOY#125` | PASS | 10 |
| 364 | `DEPLOY#126` | PASS | 0 |
| 365 | `DEPLOY#127` | PASS | 10 |
| 366 | `DEPLOY#128` | PASS | 0 |
| 367 | `DEPLOY#129` | PASS | 10 |
| 368 | `DEPLOY#130` | PASS | 0 |
| 369 | `DEPLOY#131` | PASS | 0 |
| 370 | `DEPLOY#132` | PASS | 0 |
| 371 | `DEPLOY#133` | PASS | 10 |
| 372 | `DEPLOY#134` | PASS | 0 |
| 373 | `DEPLOY#135` | PASS | 0 |
| 374 | `DEPLOY#136` | PASS | 10 |
| 375 | `DEPLOY#137` | PASS | 0 |
| 376 | `DEPLOY#138` | PASS | 0 |
| 377 | `DEPLOY#139` | PASS | 10 |
| 378 | `DEPLOY#140` | PASS | 0 |
| 379 | `DEPLOY#141` | PASS | 10 |
| 380 | `DEPLOY#142` | PASS | 0 |
| 381 | `DEPLOY#143` | PASS | 10 |
| 382 | `DEPLOY#144` | PASS | 0 |
| 383 | `DEPLOY#145` | PASS | 10 |
| 384 | `DEPLOY#146` | PASS | 0 |
| 385 | `DEPLOY#147` | PASS | 10 |
| 386 | `DEPLOY#148` | PASS | 0 |
| 387 | `DEPLOY#149` | PASS | 10 |
| 388 | `DEPLOY#150` | PASS | 0 |
| 389 | `DEPLOY#151` | PASS | 10 |
| 390 | `DEPLOY#152` | PASS | 0 |
| 391 | `DEPLOY#153` | PASS | 10 |
| 392 | `DEPLOY#154` | PASS | 0 |
| 393 | `DEPLOY#155` | PASS | 10 |
| 394 | `DEPLOY#156` | PASS | 0 |
| 395 | `DEPLOY#157` | PASS | 10 |
| 396 | `DEPLOY#158` | PASS | 0 |
| 397 | `DEPLOY#159` | PASS | 10 |
| 398 | `DEPLOY#160` | PASS | 0 |
| 399 | `DEPLOY#161` | PASS | 10 |
| 400 | `DEPLOY#162` | PASS | 0 |
| 401 | `DEPLOY#163` | PASS | 10 |
| 402 | `DEPLOY#164` | PASS | 0 |
| 403 | `DEPLOY#165` | PASS | 10 |
| 404 | `DEPLOY#166` | PASS | 10 |
| 405 | `DEPLOY#167` | PASS | 0 |
| 406 | `DEPLOY#168` | PASS | 10 |
| 407 | `DEPLOY#169` | PASS | 0 |
| 408 | `DEPLOY#170` | PASS | 10 |
| 409 | `DEPLOY#171` | PASS | 0 |
| 410 | `DEPLOY#172` | PASS | 10 |
| 411 | `DEPLOY#173` | PASS | 0 |
| 412 | `DEPLOY#174` | PASS | 10 |
| 413 | `DEPLOY#175` | PASS | 0 |
| 414 | `DEPLOY#176` | PASS | 10 |
| 415 | `DEPLOY#177` | PASS | 0 |
| 416 | `DEPLOY#178` | PASS | 10 |
| 417 | `DEPLOY#179` | PASS | 0 |
| 418 | `DEPLOY#180` | PASS | 10 |
| 419 | `DEPLOY#181` | PASS | 0 |
| 420 | `DEPLOY#182` | PASS | 10 |
| 421 | `DEPLOY#183` | PASS | 0 |
| 422 | `DEPLOY#184` | PASS | 10 |
| 423 | `DEPLOY#185` | PASS | 0 |
| 424 | `DEPLOY#186` | PASS | 10 |
| 425 | `DEPLOY#187` | PASS | 0 |
| 426 | `DEPLOY#188` | PASS | 10 |
| 427 | `DEPLOY#189` | PASS | 10 |
| 428 | `DEPLOY#190` | PASS | 0 |
| 429 | `DEPLOY#191` | PASS | 10 |
| 430 | `DEPLOY#192` | PASS | 0 |
| 431 | `DEPLOY#193` | PASS | 10 |
| 432 | `DEPLOY#194` | PASS | 0 |
| 433 | `DEPLOY#195` | PASS | 10 |
| 434 | `DEPLOY#196` | PASS | 0 |
| 435 | `DEPLOY#197` | PASS | 10 |
| 436 | `DEPLOY#198` | PASS | 0 |
| 437 | `DEPLOY#199` | PASS | 10 |
| 438 | `DEPLOY#200` | PASS | 0 |
| 439 | `DEPLOY#201` | PASS | 10 |
| 440 | `DEPLOY#202` | PASS | 10 |
| 441 | `DEPLOY#203` | PASS | 0 |
| 442 | `DEPLOY#204` | PASS | 10 |
| 443 | `DEPLOY#205` | PASS | 0 |
| 444 | `DEPLOY#206` | PASS | 10 |
| 445 | `DEPLOY#207` | PASS | 0 |
| 446 | `DEPLOY#208` | PASS | 10 |
| 447 | `DEPLOY#209` | PASS | 10 |
| 448 | `DEPLOY#210` | PASS | 0 |
| 449 | `DEPLOY#211` | PASS | 0 |
| 450 | `DEPLOY#212` | PASS | 10 |
| 451 | `DEPLOY#213` | PASS | 0 |
| 452 | `DEPLOY#214` | PASS | 0 |
| 453 | `DEPLOY#215` | PASS | 10 |
| 454 | `DEPLOY#216` | PASS | 0 |
| 455 | `DEPLOY#217` | PASS | 0 |
| 456 | `DEPLOY#218` | PASS | 0 |
| 457 | `DEPLOY#219` | PASS | 10 |
| 458 | `DEPLOY#220` | PASS | 0 |
| 459 | `DEPLOY#221` | PASS | 0 |
| 460 | `DEPLOY#222` | PASS | 0 |
| 461 | `DEPLOY#223` | PASS | 0 |
| 462 | `DEPLOY#224` | PASS | 10 |
| 463 | `DEPLOY#225` | PASS | 0 |
| 464 | `DEPLOY#226` | PASS | 0 |
| 465 | `DEPLOY#227` | PASS | 0 |
| 466 | `DEPLOY#228` | PASS | 0 |
| 467 | `ORCH#71` | PASS | 0 |
| 468 | `ORCH#72` | PASS | 10 |
| 469 | `ORCH#73` | PASS | 0 |
| 470 | `ORCH#74` | PASS | 0 |
| 471 | `ORCH#75` | PASS | 10 |
| 472 | `ORCH#76` | PASS | 0 |
| 473 | `USAGE#1` | PASS | 0 |
| 474 | `USAGE#2` | PASS | 0 |
| 475 | `USAGE#3` | PASS | 0 |
| 476 | `DOC#1` | PASS | 10 |
| 477 | `DOC#2` | PASS | 0 |
| 478 | `DOC#3` | PASS | 0 |
| 479 | `DOC#4` | PASS | 10 |
| 480 | `DOC#5` | PASS | 0 |
| 481 | `DOC#6` | PASS | 0 |
| 482 | `DOC#7` | PASS | 10 |
| 483 | `DOC#8` | PASS | 0 |
| 484 | `DOC#9` | PASS | 0 |
| 485 | `DOC#10` | PASS | 10 |
| 486 | `DOC#11` | PASS | 0 |
| 487 | `DOC#12` | PASS | 10 |
| 488 | `DOC#13` | PASS | 0 |
| 489 | `DOC#14` | PASS | 0 |
| 490 | `DOC#15` | PASS | 10 |
| 491 | `DOC#16` | PASS | 0 |
| 492 | `DOC#17` | PASS | 10 |
| 493 | `DOC#18` | PASS | 0 |
| 494 | `DOC#19` | PASS | 10 |
| 495 | `DOC#20` | PASS | 0 |
| 496 | `DOC#21` | PASS | 0 |
| 497 | `DOC#22` | PASS | 10 |
| 498 | `DOC#23` | PASS | 0 |
| 499 | `DOC#24` | PASS | 10 |
| 500 | `DOC#25` | PASS | 0 |
| 501 | `DOC#26` | PASS | 10 |
| 502 | `DOC#27` | PASS | 0 |
| 503 | `DOC#28` | PASS | 10 |
| 504 | `DOC#29` | PASS | 0 |
| 505 | `DOC#30` | PASS | 10 |
| 506 | `DOC#31` | PASS | 0 |
| 507 | `DOC#32` | PASS | 0 |
| 508 | `DOC#33` | PASS | 10 |
| 509 | `DOC#34` | PASS | 0 |
| 510 | `DOC#35` | PASS | 0 |
| 511 | `DOC#36` | PASS | 10 |
| 512 | `DOC#37` | PASS | 0 |
| 513 | `DOC#38` | PASS | 0 |
| 514 | `DOC#39` | PASS | 0 |
| 515 | `DOC#40` | PASS | 10 |
| 516 | `DOC#41` | PASS | 0 |
| 517 | `DOC#42` | PASS | 0 |
| 518 | `DOC#43` | PASS | 0 |
| 519 | `DOC#44` | PASS | 10 |
| 520 | `DOC#45` | PASS | 0 |
| 521 | `DOC#46` | PASS | 0 |
| 522 | `RAIL#1` | PASS | 0 |
| 523 | `RAIL#2` | PASS | 10 |
| 524 | `RAIL#3` | PASS | 0 |
| 525 | `RAIL#4` | PASS | 10 |
| 526 | `RAIL#5` | PASS | 0 |
| 527 | `RAIL#6` | PASS | 0 |
| 528 | `RAIL#7` | PASS | 10 |
| 529 | `RAIL#8` | PASS | 100 |
| 530 | `RAIL#9` | PASS | 10 |
| 531 | `RAIL#10` | PASS | 0 |
| 532 | `QUICK#3` | PASS | 0 |
| 533 | `QUICK#4` | PASS | 0 |
| 534 | `QUICK#5` | PASS | 0 |
| 535 | `QUICK#6` | PASS | 0 |
| 536 | `QUICK#7` | PASS | 10 |
| 537 | `FIX#1` | PASS | 0 |
| 538 | `ADR#1` | PASS | 0 |
| 539 | `ADR#2` | PASS | 0 |
| 540 | `ADR#3` | PASS | 0 |
| 541 | `ADR#4` | PASS | 0 |
| 542 | `ADR#5` | PASS | 10 |
| 543 | `ADR#6` | PASS | 0 |
| 544 | `COMPOSITE#8` | PASS | 10 |
| 545 | `COMPOSITE#9` | PASS | 0 |
| 546 | `COMPOSITE#10` | PASS | 0 |
| 547 | `COMPOSITE#11` | PASS | 0 |
| 548 | `FIXNAME#1` | PASS | 10 |
| 549 | `FIXNAME#2` | PASS | 0 |
| 550 | `FIXNAME#3` | PASS | 0 |
| 551 | `FIXNAME#4` | PASS | 10 |
| 552 | `FIXNAME#5` | PASS | 0 |
| 553 | `FIXNAME#6` | PASS | 0 |
| 554 | `FIXNAME#7` | PASS | 0 |
| 555 | `TDD-GIT#1` | PASS | 10 |
| 556 | `TDD-GIT#2` | PASS | 0 |
| 557 | `TDD-GIT#3` | PASS | 0 |
| 558 | `TDD-GIT#4` | PASS | 0 |
| 559 | `TDD-GIT#5` | PASS | 10 |
| 560 | `TDD-GIT#6` | PASS | 0 |
| 561 | `TDD-GIT#7` | PASS | 0 |
| 562 | `SHARED#1` | PASS | 0 |
| 563 | `SHARED#2` | PASS | 10 |
| 564 | `SHARED#3` | PASS | 10 |
| 565 | `SHARED#4` | PASS | 10 |
| 566 | `SHARED#5` | PASS | 10 |
| 567 | `SHARED#6` | PASS | 0 |
| 568 | `SHARED#7` | PASS | 0 |
| 569 | `PIPE#1` | PASS | 10 |
| 570 | `PIPE#2` | PASS | 0 |
| 571 | `PIPE#3` | PASS | 0 |
| 572 | `PIPE#4` | PASS | 10 |
| 573 | `PIPE#5` | PASS | 0 |
| 574 | `PIPE#6` | PASS | 0 |
| 575 | `PIPE#7` | PASS | 0 |
| 576 | `PIPE#8` | PASS | 0 |
| 577 | `PIPE#9` | PASS | 10 |
| 578 | `BATCH#1` | PASS | 0 |
| 579 | `BATCH#2` | PASS | 0 |
| 580 | `BATCH#3` | PASS | 0 |
| 581 | `BATCH#4` | PASS | 10 |
| 582 | `BATCH#5` | PASS | 0 |
| 583 | `BATCH#6` | PASS | 0 |
| 584 | `BATCH#7` | PASS | 10 |
| 585 | `BATCH#8` | PASS | 0 |
| 586 | `BATCH#9` | PASS | 0 |
| 587 | `RESUME#1` | PASS | 0 |
| 588 | `RESUME#2` | PASS | 10 |
| 589 | `RESUME#3` | PASS | 0 |
| 590 | `RESUME#4` | PASS | 0 |
| 591 | `RESUME#5` | PASS | 0 |
| 592 | `RESUME#6` | PASS | 0 |
| 593 | `RESUME#7` | PASS | 0 |
| 594 | `RESUME#8` | PASS | 10 |
| 595 | `SEED#1` | PASS | 0 |
| 596 | `SEED#2` | PASS | 10 |
| 597 | `SEED#3` | PASS | 0 |
| 598 | `SEED#4` | PASS | 0 |
| 599 | `SEED#5` | PASS | 0 |
| 600 | `SEED#6` | PASS | 0 |
| 601 | `SEED#7` | PASS | 0 |
| 602 | `SEED#8` | PASS | 10 |
| 603 | `SEED#9` | PASS | 0 |
| 604 | `LOG#1` | PASS | 100 |
| 605 | `GATE#1` | PASS | 0 |
| 606 | `GATE#2` | PASS | 0 |
| 607 | `GATE#3` | PASS | 0 |
| 608 | `GATE#4` | PASS | 0 |
| 609 | `GATE#5` | PASS | 10 |
| 610 | `GATE#6` | PASS | 0 |
| 611 | `GATE#7` | PASS | 0 |
| 612 | `GATE#8` | PASS | 0 |
| 613 | `GATE#9` | PASS | 0 |
| 614 | `GATE#10` | PASS | 0 |
| 615 | `APPROVE#1` | PASS | 10 |
| 616 | `APPROVE#2` | PASS | 0 |
| 617 | `APPROVE#3` | PASS | 10 |
| 618 | `APPROVE#4` | PASS | 0 |
| 619 | `APPROVE#5` | PASS | 0 |
| 620 | `APPROVE#6` | PASS | 0 |
| 621 | `QUICK#8` | PASS | 10 |
| 622 | `QUICK#9` | PASS | 0 |
| 623 | `QUICK#10` | PASS | 0 |
| 624 | `QUICK#11` | PASS | 0 |
| 625 | `QUICK#12` | PASS | 10 |
| 626 | `QUICK#13` | PASS | 0 |
| 627 | `QUICK#14` | PASS | 0 |
| 628 | `QUICK#15` | PASS | 0 |
| 629 | `QUICK#16` | PASS | 10 |
| 630 | `PIPE#10` | PASS | 0 |
| 631 | `PIPE#11` | PASS | 0 |
| 632 | `SHARED#8` | PASS | 10 |
| 633 | `SHARED#9` | PASS | 0 |
| 634 | `SHARED#10` | PASS | 0 |
| 635 | `SHARED#11` | PASS | 0 |
| 636 | `SPEC#1` | PASS | 10 |
| 637 | `SPEC#2` | PASS | 0 |
| 638 | `SPEC#3` | PASS | 0 |
| 639 | `ADR#7` | PASS | 0 |
| 640 | `ADR#8` | PASS | 0 |
| 641 | `SLICE#1` | PASS | 10 |
| 642 | `SLICE#2` | PASS | 0 |
| 643 | `SLICE#3` | PASS | 0 |
| 644 | `LOG#2` | PASS | 0 |
| 645 | `LOG#3` | PASS | 20 |
| 646 | `LOG#4` | PASS | 0 |
| 647 | `LOG#5` | PASS | 0 |
| 648 | `LOG#6` | PASS | 0 |
| 649 | `LOG#7` | PASS | 0 |
| 650 | `LOG#8` | PASS | 10 |
| 651 | `LOG#9` | PASS | 0 |
| 652 | `LOG#10` | PASS | 0 |
| 653 | `LOG#11` | PASS | 0 |
| 654 | `LOG#12` | PASS | 0 |
| 655 | `LOG#13` | PASS | 0 |
| 656 | `LOG#14` | PASS | 10 |
| 657 | `LOG#15` | PASS | 0 |
| 658 | `LOG#16` | PASS | 0 |
| 659 | `LOG#17` | PASS | 0 |
| 660 | `LOG#18` | PASS | 0 |
| 661 | `LOG#19` | PASS | 0 |
| 662 | `LOG#20` | PASS | 0 |
| 663 | `LOG#21` | PASS | 10 |
| 664 | `LOG#22` | PASS | 0 |
| 665 | `LOG#23` | PASS | 0 |
| 666 | `LOG#24` | PASS | 0 |
| 667 | `LOG#25` | PASS | 0 |
| 668 | `LOG#26` | PASS | 0 |
| 669 | `LOG#27` | PASS | 0 |
| 670 | `TASKVAL#1` | PASS | 10 |
| 671 | `TASKVAL#2` | PASS | 0 |
| 672 | `TASKVAL#3` | PASS | 0 |
| 673 | `TASKVAL#4` | PASS | 0 |
| 674 | `SPECSYNC#1` | PASS | 10 |
| 675 | `SPECSYNC#2` | PASS | 0 |
| 676 | `SPECSYNC#3` | PASS | 0 |
| 677 | `SPECSYNC#4` | PASS | 0 |
| 678 | `ADRNEW#1` | PASS | 0 |
| 679 | `ADRNEW#2` | PASS | 0 |
| 680 | `ADRNEW#3` | PASS | 0 |
| 681 | `ADRNEW#4` | PASS | 0 |
| 682 | `CHAR#1` | PASS | 10 |
| 683 | `CHAR#2` | PASS | 0 |
| 684 | `CHAR#3` | PASS | 0 |
| 685 | `CHAR#4` | PASS | 0 |
| 686 | `CHAR#5` | PASS | 0 |
| 687 | `CHAR#6` | PASS | 0 |
| 688 | `CHAR#7` | PASS | 10 |
| 689 | `CHAR#8` | PASS | 0 |
| 690 | `CHAR#9` | PASS | 0 |
| 691 | `CHAR#10` | PASS | 0 |
| 692 | `CTXPACK#1` | PASS | 0 |
| 693 | `CTXPACK#2` | PASS | 10 |
| 694 | `CTXPACK#3` | PASS | 0 |
| 695 | `CTXPACK#4` | PASS | 0 |
| 696 | `BUGFIX#1` | PASS | 0 |
| 697 | `BUGFIX#2` | PASS | 0 |
| 698 | `BUGFIX#3` | PASS | 10 |
| 699 | `BUGFIX#4` | PASS | 0 |
| 700 | `BUGFIX#5` | PASS | 0 |
| 701 | `RECEIPTS#1` | PASS | 0 |
| 702 | `RECEIPTS#2` | PASS | 0 |
| 703 | `RECEIPTS#3` | PASS | 60 |
| 704 | `test_shell_paths_public_defaults_pass_syntax#1` | PASS | 30 |
| 705 | `test_shell_paths_relocated_checkout_preserves_overrides#1` | PASS | 1880 |
| 706 | `test_runtime_instructions_public_configuration_uses_orchestrail#1` | PASS | 20 |
| 707 | `test_public_examples_umbrella_uses_neutral_services#1` | PASS | 10 |
| 708 | `test_public_examples_quick_gate_preserves_fictional_outcomes#1` | PASS | 20 |
| 709 | `test_public_examples_scoped_documents_exclude_private_tokens#1` | SKIP | 0 |
| 710 | `test_public_hygiene_fixture_scans_fail_closed#1` | PASS | 800 |
| 711 | `test_public_hygiene_repository_preserves_context_and_local_ignores#1` | PASS | 10 |
| 712 | `test_run_log_contract_documents_effective_runtime_tables#1` | PASS | 110 |
| 713 | `test_run_log_contract_rejects_bidirectional_vocabulary_drift#1` | PASS | 11480 |
| 714 | `test_run_log_contract_checks_shared_definitions_and_prefix_boundary#1` | PASS | 480 |
| 715 | `LOGPRODUCER#1` | PASS | 2100 |
| 716 | `LOGPRODUCER#2` | PASS | 1810 |
| 717 | `LOGPRODUCER#3` | PASS | 710 |
| 718 | `LOGPRODUCER#4` | PASS | 590 |
| 719 | `LOGPRODUCER#5` | PASS | 410 |
| 720 | `LOGPRODUCER#6` | PASS | 5380 |
| 721 | `LOGPRODUCER#7` | PASS | 3730 |
| 722 | `LOGPRODUCER#8` | PASS | 750 |
| 723 | `LOGPRODUCER#9` | PASS | 590 |
| 724 | `LOGPRODUCER#10` | PASS | 200 |
| 725 | `LOGPRODUCER#11` | PASS | 4260 |
| 726 | `LOGPRODUCER#12` | PASS | 940 |
| 727 | `LOGPRODUCER#13` | PASS | 1090 |
| 728 | `LOGPRODUCER#14` | PASS | 1220 |
| 729 | `Run-log lint selects files and preserves storage#1` | PASS | 420 |
| 730 | `Run-log lint emits ordered redacted diagnostics#1` | PASS | 470 |
| 731 | `Run-log lint validates fields and shared vocabulary#1` | PASS | 1350 |
| 732 | `Run-log lint reports unavailable and partial checks#1` | PASS | 420 |
| 733 | `test_run_log_correlated_concurrent_runs_preserve_identity#1` | PASS | 510 |
| 734 | `test_run_log_correlated_duplicates_and_out_of_order_are_idempotent#1` | PASS | 390 |
| 735 | `test_run_log_correlated_invalid_fields_preserve_accepted_state#1` | PASS | 460 |
| 736 | `test_run_log_correlated_lint_accepts_legacy_and_rejects_invalid_spans#1` | PASS | 650 |
| 737 | `test_run_log_correlated_append_failure_allows_retry#1` | PASS | 730 |
| 738 | `test_run_log_correlated_metadata_failure_allows_retry#1` | PASS | 370 |
| 739 | `test_run_log_correlated_contract_detects_bidirectional_drift#1` | PASS | 340 |
| 740 | `test_run_log_correlated_clock_boundaries_preserve_milliseconds#1` | PASS | 360 |
| 741 | `test_run_log_correlated_clock_fraction_preserves_leading_zeros#1` | PASS | 420 |
| 742 | `test_run_log_correlated_waiting_and_parent_identity_are_explicit#1` | PASS | 680 |
| 743 | `test_run_log_private_cache_requires_canonical_positive_sequence#1` | PASS | 1090 |
| 744 | `test_run_log_private_metadata_stays_private_across_ordinary_writes#1` | PASS | 2390 |
| 745 | `test_run_log_correlated_new_acceptance_reports_step_name_advisory#1` | PASS | 1030 |
| 746 | `RETRO#1` | PASS | 960 |
| 747 | `RETRO#2` | PASS | 180 |
| 748 | `RETRO#3` | PASS | 440 |
| 749 | `RETRO#4` | PASS | 430 |
| 750 | `test_run_log_acceptance_harness_isolated_and_complete#1` | PASS | 50200 |
| 751 | `test_contract_version_root_has_exact_release_value#1` | PASS | 0 |
| 752 | `test_contract_version_analysis_stamps_state_and_accepts_legacy#1` | PASS | 0 |
| 753 | `test_contract_version_run_start_stamps_current_and_reads_legacy#1` | PASS | 960 |
| 754 | `test_contract_version_rule_history_warns_until_version_changes#1` | PASS | 90 |
| 755 | `test_public_package_overview_and_release_policy#1` | PASS | 20 |
| 756 | `test_public_ignore_rules_keep_local_data_ignored_and_knowledge_trackable#1` | PASS | 10 |
| 757 | `test_public_setup_guide_uses_orchestrail_release_instructions#1` | PASS | 40 |
| 758 | `test_public_identity_matches_exact_ledger_and_preserves_knowledge#1` | PASS | 8290 |
| 759 | `test_validator_runtime_identity#1` | PASS | 2190 |
| 760 | `test_usage_warning_acceptance#1` | PASS | 14070 |
| 761 | `test_usage_report_acceptance#1` | PASS | 28380 |
| 762 | `test_usage_resolution_acceptance#1` | PASS | 11180 |
| 763 | `test_usage_publication_acceptance#1` | PASS | 6030 |
| 764 | `test_usage_contract_export_acceptance#1` | PASS | 610 |
| 765 | `test_usage_current_snapshot_acceptance#1` | PASS | 120 |
| 766 | `test_usage_projection_acceptance#1` | PASS | 6580 |
| 767 | `test_usage_receipt_acceptance#1` | PASS | 60 |
| 768 | `test_usage_analysis_corpus_acceptance#1` | PASS | 70 |
| 769 | `test_usage_warning_policy_acceptance#1` | PASS | 60 |
| 770 | `test_usage_pricing_scenario_acceptance#1` | PASS | 60 |
| 771 | `test_usage_price_snapshot_acceptance#1` | PASS | 70 |
| 772 | `test_usage_diagnostic_registry_acceptance#1` | PASS | 50 |
| 773 | `test_usage_diagnostic_acceptance#1` | PASS | 60 |
| 774 | `test_usage_segment_acceptance#1` | PASS | 60 |
| 775 | `test_usage_attribution_acceptance#1` | PASS | 60 |
| 776 | `test_usage_inventory_acceptance#1` | PASS | 70 |
| 777 | `test_usage_bounded_source_reads_acceptance#1` | PASS | 80 |
| 778 | `test_usage_source_normalization_acceptance#1` | PASS | 1570 |
| 779 | `test_usage_selection_acceptance#1` | PASS | 60 |
| 780 | `test_usage_source_profiles_acceptance#1` | PASS | 70 |
| 781 | `test_usage_entity_acceptance#1` | PASS | 70 |
| 782 | `test_usage_envelope_acceptance#1` | PASS | 70 |
| 783 | `test_usage_schema_acceptance#1` | PASS | 40 |
| 784 | `test_usage_canonical_acceptance#1` | PASS | 80 |
| 785 | `test_model_catalog_acceptance#1` | PASS | 310 |
| 786 | `test_model_selection_acceptance#1` | PASS | 360 |
| 787 | `test_model_plan_acceptance#1` | PASS | 640 |
| 788 | `test_workflow_instruction_contracts#1` | PASS | 40 |
| 789 | `test_model_workflow_acceptance#1` | PASS | 1250 |
| 790 | `test_hook_shell_quality_acceptance#1` | PASS | 2920 |
| 791 | `test_native_hook_adapter_acceptance#1` | PASS | 40410 |
| 792 | `test_workflow_hook_coverage_acceptance#1` | PASS | 11060 |
| 793 | `test_hook_timing_acceptance#1` | PASS | 23770 |
| 794 | `test_git_rails_acceptance#1` | PASS | 243200 |
| 795 | `test_user_hook_installation_acceptance#1` | PASS | 23430 |
| 796 | `test_state_tool_acceptance#1` | PASS | 79670 |
| 797 | `test_public_hygiene_tracked_tree_excludes_private_tokens#1` | SKIP | 10 |
| 798 | `GIT-RAILS#1` | PASS | 0 |
| 799 | `GIT-RAILS#2` | PASS | 0 |
| 800 | `GIT-RAILS#3` | PASS | 0 |
| 801 | `GIT-RAILS#4` | PASS | 10 |
| 802 | `GIT-RAILS#5` | PASS | 10 |
| 803 | `GIT-RAILS#6` | PASS | 0 |
| 804 | `GIT-RAILS#7` | PASS | 0 |
| 805 | `GIT-RAILS#8` | PASS | 10 |
| 806 | `GIT-RAILS#9` | PASS | 0 |
| 807 | `GIT-RAILS#10` | PASS | 0 |
| 808 | `GIT-RAILS#11` | PASS | 0 |
| 809 | `GIT-RAILS#12` | PASS | 0 |
| 810 | `GIT-RAILS#13` | PASS | 10 |
| 811 | `GIT-RAILS#14` | PASS | 0 |
| 812 | `GIT-RAILS#15` | PASS | 60 |
| 813 | `GIT-RAILS#16` | PASS | 0 |
| 814 | `GIT-RAILS#17` | PASS | 0 |
| 815 | `GIT-RAILS#18` | PASS | 0 |
| 816 | `GIT-RAILS#19` | PASS | 10 |
| 817 | `GIT-RAILS#20` | PASS | 0 |
| 818 | `GIT-RAILS#21` | PASS | 0 |
| 819 | `GIT-RAILS#22` | PASS | 0 |
| 820 | `GIT-RAILS#23` | PASS | 0 |
| 821 | `GIT-RAILS#24` | PASS | 10 |
| 822 | `GIT-RAILS#25` | PASS | 0 |
| 823 | `GIT-RAILS#26` | PASS | 0 |
| 824 | `GIT-RAILS#27` | PASS | 0 |
| 825 | `GIT-RAILS#28` | PASS | 0 |
| 826 | `GIT-RAILS#29` | PASS | 10 |
| 827 | `GIT-RAILS#30` | PASS | 0 |
| 828 | `GIT-RAILS#31` | PASS | 0 |
| 829 | `GIT-RAILS#32` | PASS | 0 |
| 830 | `GIT-RAILS#33` | PASS | 20 |
| 831 | `GIT-RAILS#34` | PASS | 10 |
| 832 | `SAFETY#1` | PASS | 100 |
| 833 | `SAFETY#2` | PASS | 0 |
| 834 | `SAFETY#3` | PASS | 10 |
| 835 | `SAFETY#4` | PASS | 0 |
| 836 | `SAFETY#5` | PASS | 10 |
| 837 | `SAFETY#6` | PASS | 0 |
| 838 | `SAFETY#7` | PASS | 10 |
| 839 | `SAFETY#8` | PASS | 0 |
| 840 | `SAFETY#9` | PASS | 10 |
| 841 | `SAFETY#10` | PASS | 0 |
| 842 | `SAFETY#11` | PASS | 0 |
| 843 | `SAFETY#12` | PASS | 10 |
| 844 | `SAFETY#13` | PASS | 0 |
| 845 | `SAFETY#14` | PASS | 10 |
| 846 | `SAFETY#15` | PASS | 0 |
| 847 | `SAFETY#16` | PASS | 20 |
| 848 | `SAFETY#17` | PASS | 10 |
| 849 | `SAFETY#18` | PASS | 0 |
| 850 | `RESTACK#1` | PASS | 30 |
| 851 | `RESTACK#2` | PASS | 0 |
| 852 | `RESTACK#3` | PASS | 10 |
| 853 | `RESTACK#4` | PASS | 10 |
| 854 | `RESTACK#5` | PASS | 0 |
| 855 | `RESTACK#6` | PASS | 0 |
| 856 | `GIT-RAILS#35` | PASS | 10 |
| 857 | `GIT-RAILS#36` | PASS | 0 |
| 858 | `GIT-RAILS#37` | PASS | 0 |
| 859 | `GIT-RAILS#38` | PASS | 10 |
| 860 | `GIT-RAILS#39` | PASS | 0 |
| 861 | `GIT-RAILS#40` | PASS | 0 |
| 862 | `GIT-RAILS#41` | PASS | 10 |
| 863 | `GIT-RAILS#42` | PASS | 0 |
| 864 | `SAFETY#19` | PASS | 10 |
| 865 | `SAFETY#20` | PASS | 10 |
| 866 | `SAFETY#21` | PASS | 0 |
| 867 | `SAFETY#22` | PASS | 10 |
| 868 | `SAFETY#23` | PASS | 0 |
| 869 | `RESTACK#7` | PASS | 10 |
| 870 | `RESTACK#8` | PASS | 10 |
| 871 | `SAFETY#24` | PASS | 0 |
| 872 | `SAFETY#25` | PASS | 0 |
| 873 | `SAFETY#26` | PASS | 10 |
| 874 | `GIT-RAILS#43` | PASS | 10 |
| 875 | `GIT-RAILS#44` | PASS | 0 |
| 876 | `RESTACK#9` | PASS | 10 |
| 877 | `RESTACK#10` | PASS | 10 |
| 878 | `SAFETY#27` | PASS | 0 |
| 879 | `SAFETY#28` | PASS | 10 |
| 880 | `GIT-RAILS#45` | PASS | 0 |
| 881 | `SAFETY#29` | PASS | 10 |
| 882 | `SAFETY#30` | PASS | 10 |
| 883 | `GIT-RAILS#46` | PASS | 10 |
| 884 | `SAFETY#31` | PASS | 10 |
| 885 | `SAFETY#32` | PASS | 0 |
| 886 | `SAFETY#33` | PASS | 10 |
| 887 | `SAFETY#34` | PASS | 0 |
| 888 | `SAFETY#35` | PASS | 20 |
| 889 | `RESTACK#11` | PASS | 0 |
| 890 | `SAFETY#36` | PASS | 10 |
| 891 | `SAFETY#37` | PASS | 0 |
| 892 | `USAGE#4` | PASS | 10 |
| 893 | `SAFETY#38` | PASS | 0 |
| 894 | `test_nested_validator_source_guard#1` | PASS | 12790 |
| 895 | `test_validator_runtime_warning#1` | PASS | 1580 |
| 896 | `test_validator_runtime_characterization#1` | PASS | 1350 |
| 897 | `test_validator_runtime_oracle#1` | PASS | 36150 |

## Twenty slowest tests per unittest unit

Durations come from the per-test records of the unit bootstrap. Each table lists the
CPython 3.12.16 top 20 with the same test's CPython 3.14 duration, followed by any test that
is in the 3.14 top 20 only.

### `golden-runs`

| Rank | Test | 3.12.16 s | 3.14 s |
|---|---|---:|---:|
| 1 | `GoldenReferenceTests.test_review_dependency_independent_capture_checks_run_without_pytest` | 36.475 | 36.991 |
| 2 | `GoldenReferenceTests.test_semantics_rejects_negative_catalog_cases_by_their_named_checks` | 24.159 | 24.598 |
| 3 | `GoldenReferenceTests.test_each_reference_produces_identical_facts_and_projection_for_the_same_inputs` | 14.556 | 15.348 |
| 4 | `GoldenReferenceTests.test_catalog_run_logs_preserve_order_and_step_values` | 13.783 | 17.199 |
| 5 | `GoldenReferenceTests.test_projection_preserves_unique_aliases_for_each_reference` | 11.749 | 12.124 |
| 6 | `GoldenReferenceTests.test_semantics_accepts_every_reference_and_records_applicability` | 11.476 | 12.071 |
| 7 | `GoldenReferenceTests.test_check_captures_and_extracts_every_catalog_reference` | 11.476 | 12.139 |
| 8 | `GoldenReferenceTests.test_reference_checks_match_reviewed_expectations_without_an_adapter` | 11.466 | 11.970 |
| 9 | `GoldenReferenceTests.test_projection_has_the_reference_field_set_without_free_text` | 11.442 | 12.017 |
| 10 | `GoldenManifestTests.test_reference_checks_pass_in_an_unshared_network_namespace` | 11.183 | 11.633 |
| 11 | `GoldenReferenceTests.test_check_passes_all_hidden_checks_for_each_reference` | 10.591 | 12.142 |
| 12 | `GoldenReferenceTests.test_check_reads_explicit_legacy_and_absent_branch_models` | 9.166 | 10.982 |
| 13 | `GoldenReferenceTests.test_reference_artifacts_follow_applicable_workflow_contracts` | 8.629 | 8.766 |
| 14 | `GoldenReferenceTests.test_check_reports_invalid_and_ambiguous_task_sources` | 8.241 | 9.179 |
| 15 | `GoldenManifestTests.test_live_attempt_timeout_terminates_the_group_and_continues_to_the_next_unit` | 8.036 | 8.122 |
| 16 | `GoldenManifestTests.test_live_attempt_observed_exited_after_the_wall_limit_is_timed_out` | 7.784 | 8.227 |
| 17 | `GoldenReferenceTests.test_catalog_reference_workspaces_pass_all_open_and_hidden_tests` | 7.648 | 10.497 |
| 18 | `GoldenReferenceTests.test_semantics_applies_pinned_exempt_and_legacy_tdd_rules` | 7.244 | 7.928 |
| 19 | `GoldenReferenceTests.test_semantics_extraction_error_marks_dependent_assertions_incomplete` | 7.207 | 7.018 |
| 20 | `GoldenReferenceTests.test_catalog_artifacts_record_workflow_completion` | 7.086 | 8.851 |
| 3.14 #20 | `GoldenManifestTests.test_live_spend_limit_prioritizes_cap_then_unknown_cost_then_spend` | — | 7.292 |

### `context-tiering`

| Rank | Test | 3.12.16 s | 3.14 s |
|---|---|---:|---:|
| 1 | `SourceCheckTests.test_textual_load_verbs_and_supported_source_names_are_recognized` | 4.720 | 4.646 |
| 2 | `ComparisonRepairTests.test_negative_counts_are_malformed_while_zero_baseline_remains_a_valid_record` | 1.929 | 1.912 |
| 3 | `ReferenceDeploymentTests.test_removed_reference_preserves_and_reports_modified_owned_copy` | 1.276 | 1.250 |
| 4 | `ReferenceDeploymentTests.test_removed_reference_removes_byte_matching_existing_owned_copies` | 1.264 | 1.227 |
| 5 | `EvidenceReferenceTests.test_invalid_path_text_is_rejected_before_resolution` | 1.150 | 1.137 |
| 6 | `ReadOnlyCommandTests.test_every_command_is_byte_deterministic_and_preserves_all_fixture_metadata` | 1.121 | 1.103 |
| 7 | `ReferenceDeploymentTests.test_foreign_reference_conflict_is_reported_without_transaction_writes` | 0.999 | 0.976 |
| 8 | `SourceCheckTests.test_all_report_anchors_must_match_verbatim_in_their_sections` | 0.993 | 0.985 |
| 9 | `DeliveredInstructionLoadingTests.test_every_delivered_workflow_declares_loading_and_cites_runtime_resolution` | 0.987 | 0.796 |
| 10 | `ObligationInputBoundaryTests.test_missing_required_row_fields_are_all_reported_without_tracebacks` | 0.971 | 0.934 |
| 11 | `DeliveredReportContractTests.test_delivered_boundaries_and_coordinator_mandatorily_load_assigned_sections` | 0.961 | 0.972 |
| 12 | `EvidenceReferenceTests.test_malformed_hashes_formats_and_reference_lines_are_rejected` | 0.932 | 0.916 |
| 13 | `LauncherInvocationTests.test_invalid_invocations_return_two` | 0.829 | 0.781 |
| 14 | `EvidenceFailureAuditTests.test_failure_outputs_are_deterministic_and_do_not_modify_any_input` | 0.693 | 0.690 |
| 15 | `NonInstructionInventoryTests.test_non_markdown_external_file_links_are_ignored_in_each_instruction_directory` | 0.684 | 0.654 |
| 16 | `SourceCheckTests.test_each_boundary_requires_both_form_and_consuming_regions` | 0.668 | 0.657 |
| 17 | `ReferenceDeploymentTests.test_sync_copies_reference_bytes_and_records_both_harness_owners` | 0.631 | 0.635 |
| 18 | `EvidenceReferenceTests.test_invalid_utf8_and_nul_scope_bytes_are_unavailable` | 0.544 | 0.538 |
| 19 | `EvidenceReferenceTests.test_reference_base_is_explicit_and_work_does_not_substitute_for_task` | 0.537 | 0.547 |
| 20 | `EvidenceReferenceTests.test_evidence_command_lifecycle_rejects_missing_operands_and_unknown_options` | 0.536 | 0.530 |
| 3.14 #20 | `EvidenceReferenceTests.test_missing_files_and_sections_are_unavailable_on_make_and_verify` | — | 0.537 |

### `lint-instructions-suite`

| Rank | Test | 3.12.16 s | 3.14 s |
|---|---|---:|---:|
| 1 | `RuleSourceMigration.test_current_rule_readers_and_frozen_inventory_are_coherent` | 24.486 | 23.885 |
| 2 | `CanonicalWorkflowMigration.test_strict_checker_accepts_the_complete_migration` | 10.849 | 10.428 |
| 3 | `InstructionMetadataTests.test_accepts_current_always_on_source_references` | 10.777 | 10.319 |
| 4 | `InstructionMetadataTests.test_delivered_active_documents_record_legacy_integrations_as_removed` | 10.496 | 14.523 |
| 5 | `InstructionMetadataTests.test_delivered_source_tree_has_only_recorded_migration_findings` | 10.450 | 10.232 |
| 6 | `RuleMigrationRepairTests.test_export_checks_preserved_sections_without_git_metadata` | 1.523 | 1.378 |
| 7 | `CanonicalWorkflowMigration.test_finalization_retains_journal_authority_and_uses_the_new_log_name` | 1.172 | 1.257 |
| 8 | `MigrationEvidenceContract.test_migrated_sections_name_current_readers_and_evidence` | 1.056 | 0.904 |
| 9 | `InstructionMetadataTests.test_frozen_rule_load_checks_follow_front_matter_scalar_grammar` | 0.817 | 0.792 |
| 10 | `InstructionMetadataTests.test_capability_behaviour_table_requires_behaviours_workflows_and_fallbacks` | 0.672 | 0.651 |
| 11 | `RuleSourceMigration.test_protected_body_and_status_stop_lines_survive_rule_migration` | 0.670 | 0.566 |
| 12 | `InstructionMetadataTests.test_bootstrap_table_requires_exact_phases_and_existing_skills` | 0.558 | 0.538 |
| 13 | `InstructionMetadataTests.test_rejects_invalid_name_maps_without_hiding_metadata_errors` | 0.541 | 0.584 |
| 14 | `InstructionMetadataTests.test_rule_resolution_requires_one_canonical_anchor_in_the_scan_set` | 0.503 | 0.492 |
| 15 | `InstructionMetadataTests.test_checks_capability_records_for_each_adapter` | 0.477 | 0.510 |
| 16 | `InstructionMetadataTests.test_rejects_invalid_deploy_env_as_data` | 0.430 | 0.458 |
| 17 | `InstructionMetadataTests.test_delivered_capabilities_preserve_prior_text_and_validate` | 0.428 | 0.419 |
| 18 | `InstructionMetadataTests.test_phase_tables_continue_after_a_pipe_less_body_row` | 0.286 | 0.272 |
| 19 | `InstructionMetadataTests.test_reference_namespace_requires_exact_nested_heading_path` | 0.282 | 0.305 |
| 20 | `InstructionMetadataTests.test_capability_behaviour_extension_requires_a_record_in_every_harness` | 0.222 | 0.217 |
| 3.14 #20 | `InstructionMetadataTests.test_phase_table_delimiter_accepts_single_dashes` | — | 0.219 |

### `context-pack`

| Rank | Test | 3.12.16 s | 3.14 s |
|---|---|---:|---:|
| 1 | `StablePackTests.test_invalid_manifests_have_precise_verdicts` | 1.843 | 1.746 |
| 2 | `RolePacketTests.test_target_files_grammar_and_exclusions_are_exact` | 0.692 | 0.676 |
| 3 | `RolePacketTests.test_invalid_packet_inputs_return_precise_errors_without_writes` | 0.679 | 0.638 |
| 4 | `RolePacketTests.test_role_manifest_rejects_extra_fields_and_inexact_declared_bytes` | 0.627 | 0.626 |
| 5 | `StablePackTests.test_disabled_commands_read_no_sources_and_write_nothing` | 0.622 | 0.613 |
| 6 | `RolePacketTests.test_scoped_source_byte_count_is_null_until_all_sources_are_read` | 0.512 | 0.511 |
| 7 | `RolePacketTests.test_unresolved_plan_and_parent_items_refuse_publication` | 0.485 | 0.450 |
| 8 | `RolePacketTests.test_working_directory_mismatch_is_contract_only_and_publishes_nothing` | 0.458 | 0.452 |
| 9 | `RolePacketTests.test_git_state_changes_and_failures_are_confined_to_view` | 0.457 | 0.443 |
| 10 | `StablePackTests.test_legacy_metadata_has_precedence_and_rebuilds` | 0.452 | 0.432 |
| 11 | `RolePacketTests.test_basis_current_changed_unrecorded_and_malformed_are_distinct` | 0.448 | 0.443 |
| 12 | `StablePackTests.test_verify_rejects_null_duplicate_and_unknown_parts` | 0.427 | 0.425 |
| 13 | `RolePacketTests.test_git_calls_use_only_documented_argv_and_environment` | 0.373 | 0.367 |
| 14 | `RoleBoundaryRegressionTests.test_recorded_spec_containment_is_scoped_and_accepts_real_path_aliases` | 0.370 | 0.365 |
| 15 | `RolePacketTests.test_specification_requires_knowledge_or_explicit_allowed_root` | 0.367 | 0.354 |
| 16 | `StablePackTests.test_source_outside_roots_is_rejected_until_explicitly_allowed` | 0.366 | 0.361 |
| 17 | `StablePackTests.test_section_resolution_ignores_front_matter_and_fence_decoys` | 0.359 | 0.352 |
| 18 | `RolePacketTests.test_packet_basis_and_verification_write_only_the_packet_store` | 0.321 | 0.302 |
| 19 | `RolePacketTests.test_stable_prefix_survives_leaf_and_progress_changes` | 0.312 | 0.308 |
| 20 | `RolePacketTests.test_target_presence_is_snapshot_only_and_does_not_invalidate_view` | 0.310 | 0.300 |
| 3.14 #19 | `RolePacketTests.test_validator_packet_records_revision_and_rename_as_delete_add` | — | 0.302 |

### `controller-step`

| Rank | Test | 3.12.16 s | 3.14 s |
|---|---|---:|---:|
| 1 | `ControllerRecoveryTests.test_reconcile_nine_interruptions_resume_to_exact_uninterrupted_bytes` | 8.912 | 9.256 |
| 2 | `ControllerCompositionRepairTests.test_packet_fields_require_the_complete_manifest_schema` | 4.466 | 4.501 |
| 3 | `ControllerRecoveryTests.test_complete_ordinary_pinned_exempt_and_legacy_ledger_has_ten_events` | 3.789 | 3.868 |
| 4 | `ControllerRecoveryTests.test_reconcile_invalid_event_keeps_independent_neighbor_facts` | 3.333 | 3.436 |
| 5 | `ControllerRecoveryTests.test_summary_counts_only_journal_records_and_preserves_exact_measurement_scope` | 3.213 | 3.265 |
| 6 | `ControllerRenderingRepairTests.test_review_requires_explicit_valid_verdict_before_authorizing_any_operation` | 2.949 | 3.050 |
| 7 | `ControllerRenderingRepairTests.test_saved_proposals_require_every_mandatory_field_even_with_valid_self_digest` | 2.588 | 2.665 |
| 8 | `ControllerRecoveryTests.test_receipt_commit_predicate_rejects_extra_wrong_missing_and_nonhead_effects` | 2.244 | 2.327 |
| 9 | `ControllerCompositionRepairTests.test_report_list_scalars_require_canonical_empty_reasons` | 2.043 | 2.055 |
| 10 | `ControllerCompositionRepairTests.test_report_and_delta_lines_preserve_inline_unicode_separators` | 1.982 | 2.024 |
| 11 | `ControllerRecoveryTests.test_receipt_accepts_tracked_ignored_nested_and_deleted_product_paths` | 1.854 | 1.946 |
| 12 | `ControllerRenderingTests.test_render_patch_applies_to_tracked_ignored_and_nested_work_directories` | 1.764 | 1.815 |
| 13 | `ControllerRecoveryTests.test_reconcile_conflicts_precede_receiptless_progress_and_requests_are_not_applied_effects` | 1.756 | 1.838 |
| 14 | `ControllerRecoveryTests.test_recovery_commands_are_repeatable_and_execute_only_readonly_git` | 1.533 | 1.495 |
| 15 | `ControllerRecoveryTests.test_reconcile_receipts_use_recorded_branch_and_survive_reviewed_replay` | 1.510 | 1.545 |
| 16 | `ControllerRecoveryTests.test_reconcile_ordered_due_events_omit_exempt_and_receipted_test_boundaries` | 1.361 | 1.381 |
| 17 | `ControllerRenderingRepairTests.test_blocker_whitespace_is_exact_and_replays_without_conflict` | 1.313 | 1.371 |
| 18 | `ControllerCompositionRepairTests.test_unrelated_untracked_symlinks_hash_raw_targets_without_dereference` | 1.293 | 1.342 |
| 19 | `ControllerRenderingTests.test_render_checkpoint_policy_rejects_red_pinned_and_wrong_verdict_transitions` | 1.211 | 1.236 |
| 20 | `ControllerRenderingTests.test_render_section_append_cannot_inject_unrelated_top_level_sections` | 1.195 | 1.215 |

### `inventory-amendment`

| Rank | Test | 3.12.16 s | 3.14 s |
|---|---|---:|---:|
| 1 | `AmendmentContract.test_schema_upgrade_preserves_existing_inventory` | 47.550 | 45.042 |
| 2 | `AmendmentContract.test_contract_replacements_are_bounded_and_exact` | 14.308 | 14.511 |
| 3 | `AmendmentContract.test_name_equivalent_changes_reconstruct_frozen_inventory` | 13.920 | 14.057 |
| 4 | `AmendmentContract.test_synthetic_validator_restores_reviewed_replacements` | 0.188 | 0.179 |

### `knowledge-inventory`

| Rank | Test | 3.12.16 s | 3.14 s |
|---|---|---:|---:|
| 1 | `KnowledgeInventoryTests.test_source_checkout_matches_public_identity_ledger` | 8.209 | 7.957 |
| 2 | `KnowledgeInventoryTests.test_rejects_missing_ambiguous_and_untracked_paths` | 0.379 | 0.337 |
| 3 | `KnowledgeInventoryTests.test_accepts_exact_recorded_relocations_and_existing_fallbacks` | 0.205 | 0.239 |

### `repo-set`

| Rank | Test | 3.12.16 s | 3.14 s |
|---|---|---:|---:|
| 1 | `ReadOnlyTests.test_every_command_leaves_repositories_and_project_files_unchanged` | 0.180 | 0.197 |
| 2 | `PreflightTests.test_nested_or_escaping_repository_names_are_refused` | 0.121 | 0.136 |
| 3 | `PreflightTests.test_planned_branch_collision_stops_unless_recorded_for_that_repository` | 0.121 | 0.125 |
| 4 | `RealisticLayoutTests.test_shared_specification_outside_both_repositories_reaches_discovery` | 0.101 | 0.109 |
| 5 | `PreflightTests.test_recorded_repository_set_is_reused_and_a_different_one_stops` | 0.101 | 0.108 |
| 6 | `RouteTests.test_dependency_not_reviewed_keeps_the_dependent_leaf_waiting` | 0.087 | 0.095 |
| 7 | `RouteTests.test_dependency_on_a_composite_waits_for_its_integration_review` | 0.085 | 0.095 |
| 8 | `ReconcileTests.test_base_commit_that_is_not_an_ancestor_stops` | 0.079 | 0.077 |
| 9 | `ReconcileTests.test_unexpected_tip_stops` | 0.074 | 0.079 |
| 10 | `PublicationTests.test_allow_pr_checks_origin_and_authentication_in_every_repository` | 0.071 | 0.074 |
| 11 | `PublicationTests.test_without_allow_pr_no_gh_and_no_network_git_command_runs` | 0.071 | 0.073 |
| 12 | `ReconcileTests.test_recorded_checkpoints_that_match_their_repository_are_consistent` | 0.069 | 0.071 |
| 13 | `ReconcileTests.test_checkpoint_without_a_recorded_repository_is_ambiguous` | 0.068 | 0.065 |
| 14 | `PreflightTests.test_two_clean_repositories_pass_and_undeclared_repositories_are_excluded` | 0.068 | 0.071 |
| 15 | `ReconcileTests.test_branch_recorded_in_the_other_repository_is_not_found_there` | 0.066 | 0.067 |
| 16 | `PreflightTests.test_unfinished_git_operation_stops` | 0.065 | 0.066 |
| 17 | `PreflightTests.test_dirty_tracked_file_in_one_repository_stops_naming_repository_and_path` | 0.064 | 0.065 |
| 18 | `ReconcileTests.test_missing_branch_needs_explicit_resolution_and_is_never_read_as_merged` | 0.063 | 0.068 |
| 19 | `PreflightTests.test_missing_base_branch_stops` | 0.063 | 0.067 |
| 20 | `RouteTests.test_resume_selects_the_earliest_unfinished_leaf_on_its_own_stack` | 0.061 | 0.066 |

### `audit-instructions-suite`

| Rank | Test | 3.12.16 s | 3.14 s |
|---|---|---:|---:|
| 1 | `DiagnosticCompletenessTests.test_every_diagnostic_code_has_a_producing_case_and_the_valid_fixture_is_silent` | 7.720 | 8.225 |
| 2 | `VerifyStatementUnitTests.test_units_start_at_list_items_table_rows_fences_and_paragraphs` | 3.713 | 3.921 |
| 3 | `VerifyMapShapeTests.test_decision_target_shapes_are_map_invalid` | 3.411 | 3.598 |
| 4 | `VerifyReportTests.test_layout_faults_are_report_layout` | 3.023 | 3.165 |
| 5 | `VerifyFindingTests.test_finding_value_rules_each_raise_finding_invalid` | 2.848 | 3.029 |
| 6 | `VerifyFileFrameTests.test_schema_types_and_enum_values_are_assessment_invalid` | 2.784 | 2.982 |
| 7 | `VerifyAmendmentTests.test_amendment_field_faults_are_amendment_invalid` | 2.083 | 2.201 |
| 8 | `VerifyAmendmentTests.test_amendment_target_absent_from_the_migration_specification_is_target_unknown` | 1.839 | 1.941 |
| 9 | `VerifyEvidenceResolutionTests.test_line_evidence_that_names_no_inventory_path_or_a_line_outside_it_is_unresolved` | 1.818 | 1.943 |
| 10 | `VerifyGroupTests.test_group_owner_finding_rationale_and_locations_follow_the_group_rules` | 1.813 | 1.929 |
| 11 | `VerifyAmendmentTests.test_amendment_schema_violations_are_assessment_invalid` | 1.800 | 1.907 |
| 12 | `StatementUnitSeparatorTests.test_separator_row_with_empty_or_colon_only_cells_starts_no_statement_unit` | 1.763 | 1.877 |
| 13 | `VerifyAmendmentTests.test_amendment_target_forms_present_in_the_migration_specification_are_accepted` | 1.589 | 1.666 |
| 14 | `VerifyStatementCoverageTests.test_statements_must_be_one_per_unit_of_the_two_sections` | 1.573 | 1.662 |
| 15 | `RepeatLoadTests.test_only_a_call_verb_without_earlier_negation_or_stop_marker_makes_a_call` | 1.567 | 1.645 |
| 16 | `VerifyMapShapeTests.test_map_schema_violations_are_assessment_invalid` | 1.564 | 1.620 |
| 17 | `VerifyAsciiDigitTests.test_identifiers_with_other_digits_break_their_forms` | 1.555 | 1.662 |
| 18 | `VerifyReportTests.test_report_in_the_documented_layout_is_silent_and_an_absent_report_is_missing` | 1.411 | 1.481 |
| 19 | `VerifyPinnedBehaviourTests.test_finding_evidence_must_be_a_path_a_path_line_or_an_amendment_id` | 1.319 | 1.377 |
| 20 | `VerifyAmendmentFormTests.test_self_dependency_and_dependency_cycles_are_amendment_invalid` | 1.314 | 1.381 |
| 3.14 #19 | `VerifyEvidenceResolutionTests.test_range_evidence_resolves_only_within_the_line_count_of_its_entry` | — | 1.393 |
| 3.14 #20 | `VerifyEvidenceLineDigitsTests.test_line_with_more_digits_than_the_line_count_is_outside_its_entry` | — | 1.385 |

### `deploy-skills`

| Rank | Test | 3.12.16 s | 3.14 s |
|---|---|---:|---:|
| 1 | `DeploymentEntrypointTests.test_sync_installer_failure_and_absence_record_exact_fallback` | 0.931 | 0.951 |
| 2 | `DeploymentEntrypointTests.test_sync_requires_every_finalization_preflight_before_deployment` | 0.744 | 0.806 |
| 3 | `RegisteredProjectTests.test_rejects_invalid_registry_before_global_or_project_writes` | 0.742 | 0.793 |
| 4 | `DeploymentEntrypointTests.test_sync_refuses_to_replace_the_held_project_registration_lock` | 0.740 | 0.758 |
| 5 | `DeploymentLeftoverTests.test_refuses_malformed_name_map_before_writes` | 0.676 | 0.703 |
| 6 | `DeploymentEntrypointTests.test_stage_renders_only_declared_adapters_without_live_writes` | 0.553 | 0.550 |
| 7 | `DeploymentEntrypointTests.test_sync_reports_global_and_registered_legacy_without_changes` | 0.500 | 0.486 |
| 8 | `DeploymentEntrypointTests.test_normal_sync_uses_selected_source_and_installs_every_adapter` | 0.493 | 0.502 |
| 9 | `DeploymentTransactionTests.test_deploy_with_invalid_journal_exits_without_writes` | 0.349 | 0.360 |
| 10 | `DeploymentEntrypointTests.test_stage_rejects_existing_nonempty_overlapping_and_symlink_destinations` | 0.336 | 0.371 |
| 11 | `ActiveConsumerFreezeTests.test_force_refreshes_active_projects_and_preserves_preflight_refusals` | 0.287 | 0.300 |
| 12 | `DeploymentSourceRevisionTests.test_manifest_revision_clears_when_source_provenance_is_unavailable` | 0.233 | 0.251 |
| 13 | `DeploymentEntrypointTests.test_umbrella_setup_reports_legacy_and_omits_it_in_fresh_services` | 0.230 | 0.258 |
| 14 | `DeploymentTransactionTests.test_deploy_rejects_reserved_path_collisions_before_writing` | 0.211 | 0.229 |
| 15 | `DeploymentPlanningTests.test_rejects_invalid_manifests` | 0.195 | 0.178 |
| 16 | `DeploymentLeftoverTests.test_reports_only_mapped_old_directories_on_every_deploy` | 0.193 | 0.198 |
| 17 | `RegisteredProjectTests.test_deployment_refreshes_each_root_and_changes_only_owned_links_and_ignore` | 0.190 | 0.189 |
| 18 | `DeploymentSourceRevisionTests.test_revision_change_rewrites_only_manifests_then_becomes_noop` | 0.180 | 0.189 |
| 19 | `DeploymentPlanningTests.test_rejects_unsafe_target_types` | 0.179 | 0.170 |
| 20 | `ActiveConsumerFreezeTests.test_unsafe_pending_replacement_is_refused_before_active_consumer_deferral` | 0.176 | 0.185 |

### `finalization-coordinator`

| Rank | Test | 3.12.16 s | 3.14 s |
|---|---|---:|---:|
| 1 | `ArchivedRelocationChecks.test_every_mutating_command_refuses_archived_selectors` | 2.328 | 2.632 |
| 2 | `FinalizationChecks.test_phase_history_verifies_the_later_archive_without_mutating_under_either_selector` | 2.310 | 2.453 |
| 3 | `FinalizationChecks.test_phase_history_refuses_changed_requirements_metadata_and_bindings` | 1.522 | 1.671 |
| 4 | `FinalizationChecks.test_old_task_path_resumes_after_archive_and_repeated_finish` | 1.180 | 1.198 |
| 5 | `ArchivedRelocationChecks.test_invalid_evidence_never_falls_back` | 1.166 | 1.341 |
| 6 | `FinalizationChecks.test_archive_keeps_ignored_checkpoint_tree_byte_exact_and_private` | 1.144 | 1.080 |
| 7 | `FinalizationChecks.test_phase_history_preserves_earlier_evidence_across_active_completion` | 1.113 | 1.243 |
| 8 | `FinalizationChecks.test_phase_history_refuses_unfinished_later_plan_despite_validation_marker` | 1.078 | 1.247 |
| 9 | `FinalizationChecks.test_tracked_task_archive_resumes_without_allowing_unrelated_edits` | 1.063 | 1.044 |
| 10 | `ArchivedRelocationChecks.test_successful_inspection_never_authorizes_mutation` | 1.058 | 1.212 |
| 11 | `FinalizationChecks.test_interrupted_archive_rechecks_new_active_spec_reference_before_spec_move` | 1.003 | 1.025 |
| 12 | `FinalizationChecks.test_archive_updates_only_the_exact_current_identity_ledger_locator` | 0.983 | 0.952 |
| 13 | `FinalizationChecks.test_archive_leaves_unaffected_links_of_a_spec_kept_in_place_byte_exact` | 0.969 | 1.054 |
| 14 | `FinalizationChecks.test_remote_cleanup_requires_and_records_both_actual_deletions` | 0.957 | 0.965 |
| 15 | `FinalizationChecks.test_interrupted_task_archive_resumes_from_old_path` | 0.946 | 1.027 |
| 16 | `FinalizationChecks.test_archive_preserves_manifest_audit_and_relocates_current_links` | 0.939 | 0.912 |
| 17 | `FinalizationChecks.test_required_deployment_without_dated_revision_environment_evidence_blocks_finish` | 0.923 | 0.945 |
| 18 | `FinalizationChecks.test_archive_rebases_moved_relative_links_and_current_spec_index` | 0.921 | 0.954 |
| 19 | `FinalizationChecks.test_archive_rewrites_task_links_of_a_spec_kept_in_place` | 0.898 | 0.924 |
| 20 | `FinalizationChecks.test_resume_refuses_changed_journal_authorization_without_writes` | 0.886 | 0.905 |
| 3.14 #18 | `FinalizationChecks.test_after_replace_interruption_requires_new_actual_revision` | — | 0.935 |
| 3.14 #20 | `FinalizationChecks.test_archive_finds_current_identity_ledger_at_its_renumbered_task` | — | 0.923 |

### `finalization-safety`

| Rank | Test | 3.12.16 s | 3.14 s |
|---|---|---:|---:|
| 1 | `StagingChecks.test_project_setup_and_refresh_lists_include_finalization_context` | 1.058 | 1.095 |
| 2 | `SafetyChecks.test_remote_rejection_after_local_cleanup_remains_recoverable_and_incomplete` | 0.885 | 0.961 |
| 3 | `SafetyChecks.test_changed_origin_destination_does_not_inherit_remote_deletion_scope` | 0.734 | 0.677 |
| 4 | `SafetyChecks.test_checkout_plan_uses_safe_switch_and_configured_upstream_only` | 0.684 | 0.708 |
| 5 | `SafetyChecks.test_bound_normal_local_deletion_is_allowed_and_entrypoint_agrees` | 0.673 | 0.616 |
| 6 | `SafetyChecks.test_bound_explicit_empty_source_remote_deletion_is_allowed` | 0.670 | 0.687 |
| 7 | `SafetyChecks.test_remote_receipt_never_authorizes_update_force_or_implicit_lease` | 0.653 | 0.642 |
| 8 | `SafetyChecks.test_changed_pushurl_does_not_inherit_remote_deletion_scope` | 0.632 | 0.618 |
| 9 | `SafetyChecks.test_journal_scope_and_authorization_are_checked_after_hash_binding` | 0.628 | 0.620 |
| 10 | `SafetyChecks.test_current_protection_and_prior_same_command_write_block` | 0.620 | 0.599 |
| 11 | `SafetyChecks.test_url_rewrites_cannot_retarget_the_original_remote_scope` | 0.611 | 0.592 |
| 12 | `SafetyChecks.test_receipts_never_authorize_broader_mutations` | 0.610 | 0.621 |
| 13 | `SafetyChecks.test_changed_local_tip_integration_tip_and_worktrees_block` | 0.606 | 0.621 |
| 14 | `SafetyChecks.test_real_remote_lease_rejects_changed_tip_and_exact_lease_deletes` | 0.560 | 0.437 |
| 15 | `SafetyChecks.test_missing_stale_and_unbound_receipts_cannot_authorize_deletion` | 0.558 | 0.500 |
| 16 | `SafetyChecks.test_pack_change_missing_or_symlink_blocks_otherwise_valid_receipt` | 0.543 | 0.521 |
| 17 | `SafetyChecks.test_resume_preserves_original_remote_identity_instead_of_rebinding` | 0.527 | 0.603 |
| 18 | `StagingChecks.test_staging_generates_every_provider_without_live_writes_or_hook_install` | 0.512 | 0.523 |
| 19 | `StagingChecks.test_missing_or_failing_mandatory_preflight_blocks_all_output` | 0.508 | 0.564 |
| 20 | `SafetyChecks.test_prepared_repository_binds_actual_observed_remote_transport_identity` | 0.494 | 0.458 |

### `finalization-workflow`

| Rank | Test | 3.12.16 s | 3.14 s |
|---|---|---:|---:|
| 1 | `WorkflowBehavior.test_recorded_rebinding_is_revalidated_offline` | 8.005 | 8.169 |
| 2 | `WorkflowBehavior.test_archive_interruptions_preserve_old_path_resolution_and_audit` | 7.565 | 7.756 |
| 3 | `WorkflowBehavior.test_completed_receipts_do_not_veto_unique_current_task_generation` | 4.457 | 4.612 |
| 4 | `WorkflowBehavior.test_delivery_readiness_keeps_shared_fixes_and_metadata_through_finalization` | 4.141 | 4.290 |
| 5 | `WorkflowBehavior.test_failed_attested_checks_invalidate_matching_older_evidence` | 3.426 | 3.439 |
| 6 | `WorkflowBehavior.test_legacy_empty_deferred_scope_archives_only_without_required_entries` | 3.235 | 3.164 |
| 7 | `WorkflowBehavior.test_ignored_accepted_knowledge_drift_blocks_later_lifecycle_operations` | 2.884 | 2.950 |
| 8 | `WorkflowBehavior.test_every_spec_phase_needs_unambiguous_positive_completion_evidence` | 2.339 | 2.379 |
| 9 | `WorkflowBehavior.test_index_reconciliation_rejects_unmerged_unowned_and_rewound_generations` | 2.329 | 2.376 |
| 10 | `WorkflowBehavior.test_pr_receipts_resolve_under_the_verified_new_name` | 2.299 | 2.465 |
| 11 | `WorkflowBehavior.test_rename_to_another_host_or_form_refuses_before_hosting_reads` | 2.297 | 2.347 |
| 12 | `WorkflowBehavior.test_umbrella_untracked_state_remains_local_after_closure` | 2.082 | 2.151 |
| 13 | `WorkflowBehavior.test_recorded_later_rebinding_keeps_the_original_repository_id` | 1.852 | 1.887 |
| 14 | `WorkflowBehavior.test_existing_tracked_roadmap_and_named_delivery_notes_reconcile_exactly` | 1.654 | 1.793 |
| 15 | `WorkflowBehavior.test_outstanding_scope_in_any_completed_phase_keeps_whole_spec_active` | 1.622 | 1.586 |
| 16 | `WorkflowBehavior.test_clean_owner_knowledge_commit_reconciles_only_fresh_verified_source_binding` | 1.526 | 1.534 |
| 17 | `WorkflowBehavior.test_newer_independent_knowledge_delta_rebinds_exact_bytes_and_preserves_history` | 1.504 | 1.449 |
| 18 | `WorkflowBehavior.test_later_rebinding_keeps_the_original_repository_id` | 1.485 | 1.497 |
| 19 | `WorkflowBehavior.test_clean_owner_source_advance_refreshes_index_generation_and_requires_fresh_evidence` | 1.346 | 1.408 |
| 20 | `WorkflowBehavior.test_tracked_current_knowledge_uses_bound_before_after_changes_without_staging` | 1.286 | 1.264 |
| 3.14 #20 | `WorkflowBehavior.test_inventoried_current_links_allow_only_exact_journaled_archive_relocation` | — | 1.311 |

### `run-tests-suite`

| Rank | Test | 3.12.16 s | 3.14 s |
|---|---|---:|---:|
| 1 | `ConditionTest.test_a_condition_running_longer_than_ten_seconds_is_unknown_and_stopped` | 10.524 | 10.514 |
| 2 | `InterruptAndTimeoutTest.test_sigint_and_sigterm_stop_owned_processes_and_write_the_report` | 5.239 | 5.201 |
| 3 | `ValidatorTimingAndResultsTest.test_a_timings_value_other_than_one_adds_no_line` | 4.462 | 4.499 |
| 4 | `ForeignSuiteProcessTest.test_suite_processes_started_by_units_leave_the_host_quiet` | 4.457 | 4.539 |
| 5 | `TreeMemoryTest.test_the_peak_tree_memory_sums_the_units_processes` | 3.569 | 3.526 |
| 6 | `CeilingRunTest.test_the_wall_time_decides_the_verdict_line_and_exit_code_on_quiet_and_busy_hosts` | 3.338 | 3.301 |
| 7 | `ValidatorTimingAndResultsTest.test_an_unusable_results_path_writes_nothing_and_changes_nothing` | 3.197 | 3.192 |
| 8 | `ProcessOwnershipTest.test_a_leaked_child_that_ignores_term_is_killed_before_the_next_unit` | 2.630 | 2.619 |
| 9 | `OwnedProcessStopTest.test_a_stop_signal_stops_the_unit_and_every_other_owned_process_in_one_wave` | 2.629 | 2.627 |
| 10 | `ForeignSuiteProcessTest.test_a_foreign_suite_appearing_mid_run_makes_the_host_busy` | 2.573 | 2.508 |
| 11 | `InterruptAndTimeoutTest.test_a_unit_over_its_timeout_is_stopped_and_the_next_unit_runs` | 2.557 | 2.519 |
| 12 | `CeilingReasonTest.test_the_sequential_fallback_banner_precedes_the_first_unit_and_follows_the_summary` | 2.543 | 2.472 |
| 13 | `WriteBaselineTest.test_each_refusal_exits_2_and_writes_nothing` | 2.333 | 2.358 |
| 14 | `CeilingReasonTest.test_each_reason_leaves_the_exit_code_to_the_units` | 2.272 | 2.285 |
| 15 | `IsolationTest.test_the_hygiene_pattern_path_is_resolved_from_the_caller` | 2.183 | 2.160 |
| 16 | `AutomaticComparisonTest.test_a_full_run_compares_with_the_committed_baseline_and_a_partial_run_does_not` | 2.015 | 1.978 |
| 17 | `PreviousBaselineTest.test_a_regenerated_baseline_keeps_every_test_and_pass_unless_a_change_approves_it` | 1.846 | 1.853 |
| 18 | `DefinitionValidationTest.test_each_schema_violation_names_its_json_path_and_rule` | 1.713 | 1.985 |
| 19 | `ValidatorFocusedFlagTest.test_focused_flags_ignore_timing_and_results` | 1.496 | 1.488 |
| 20 | `SequentialRunTest.test_units_run_one_at_a_time_in_test_set_order` | 1.441 | 1.366 |
| 3.14 #20 | `ApprovedChangeTest.test_a_wrong_approver_or_an_invalid_value_exits_2_naming_its_index` | — | 1.398 |

### `capture-output`

| Rank | Test | 3.12.16 s | 3.14 s |
|---|---|---:|---:|
| 1 | `CaptureRunTests.test_sweep_ascii_lines_on_both_streams` | 7.768 | 8.115 |
| 2 | `CaptureRunTests.test_sweep_multibyte_text` | 6.288 | 6.702 |
| 3 | `CaptureRunTests.test_sweep_single_long_line_without_newline` | 6.154 | 6.629 |
| 4 | `TimeoutAndSignalTests.test_timeout_kills_child_and_grandchild_group` | 6.098 | 6.094 |
| 5 | `DiagnosticsTests.test_records_sweep_matches_oracle_at_every_limit` | 5.874 | 6.295 |
| 6 | `CaptureRunTests.test_sweep_malformed_text_and_controls` | 5.631 | 6.075 |
| 7 | `CaptureRunTests.test_sweep_empty_output` | 5.361 | 5.788 |
| 8 | `CaptureRunTests.test_sweep_all_byte_values` | 5.150 | 5.611 |
| 9 | `RetrievalMemoryTests.test_parsing_many_short_records_stays_below_memory_bound` | 3.856 | 3.682 |
| 10 | `TimeoutAndSignalTests.test_interruption_takes_precedence_over_later_timeout` | 3.098 | 3.112 |
| 11 | `RetrievalTests.test_strict_manifest_schema_violations_are_corrupt` | 2.383 | 2.680 |
| 12 | `TimeoutAndSignalTests.test_timeout_fires_on_pending_drain_after_child_exit` | 2.080 | 2.088 |
| 13 | `DrainLoopFailureTests.test_second_signal_kills_the_group_after_the_drain_loop_fails` | 2.065 | 2.053 |
| 14 | `DrainLoopFailureTests.test_timeout_is_enforced_after_the_drain_loop_fails` | 2.061 | 2.051 |
| 15 | `TimeoutAndSignalTests.test_interrupt_and_hangup_signals_map_to_their_exit` | 2.037 | 2.059 |
| 16 | `TimeoutAndSignalTests.test_second_signal_kills_process_group` | 2.032 | 2.037 |
| 17 | `RetrievalTests.test_unsafe_artifact_entries_are_missing_or_corrupt` | 1.742 | 1.922 |
| 18 | `ReadLogTests.test_read_waits_for_a_held_log_lock` | 1.646 | 1.657 |
| 19 | `RetrievalTests.test_changed_missing_and_corrupt_artifacts_print_nothing` | 1.239 | 1.345 |
| 20 | `EarlierCriteriaRetrievalTests.test_concurrent_worktree_references_verify_and_read_across_worktrees` | 1.190 | 1.312 |

## Resource inventory

A line-pattern scan of each unit source and of every file an acceptance group runs
(`derivation/resource_inventory.py`; the hits with their locations are in `resources.json`)
counts: HOME/XDG use (environment keys set or read, `Path.home()`), fixed paths (literal
`/tmp`, `/run`, `~/.claude` and similar), ports (sockets, binds, loopback addresses), locks
(`flock`, `lockf`, `.lock` files), real-time assertions (sleeps and elapsed-time comparisons)
and source writes (writes relative to the repository root). The hits were then read:

- HOME/XDG: the suites that set them set private directories under their own temporary
  fixture root; none writes the caller's home. The validator's hygiene results read the
  caller's configuration directory for the private pattern file (read only).
- Fixed paths: every hit is fixture or expectation text (for example `~/.claude/CLAUDE.md` as
  a documented path); no test opens a fixed system path other than `/dev/null` and `/dev/full`.
- Ports: only the golden suite opens sockets, bound to `127.0.0.1` port 0 (an ephemeral port).
- Locks: every lock file lives in a temporary fixture tree (deploy lock, state tool lock,
  journal locks, capture store locks, the test runner's own lock in fixture checkouts).
- Source writes: no unit or group changes a tracked file (`git status` stayed empty after
  both runs). One golden test writes into the checkout's ignored output directory:
  `GoldenReferenceTests.test_check_prints_default_output_and_records_an_absent_log_store`
  (`tests/golden-runs.py:1395`) runs `check --update` against the real source tree and
  leaves `output/golden/candidates/quick/pipeline/<digest>/` (observed with a modification
  time inside the golden suite's run). Later runs and parallel shards can see it; it is a
  candidate for isolation before the golden suite is sharded.
- Real-time assertions: the capture helper suite (elapsed-time bounds), the runner suite
  (watchdogs and handshake waits), git-rails (timed-out reads and escaped children), the
  state tool (lock waits) and the model workflow fixtures sleep or compare elapsed time;
  they are the units and groups most sensitive to CPU contention.

| Scope | HOME/XDG | Fixed paths | Ports | Locks | Real time | Source writes (pattern) |
|---|---|---:|---:|---:|---|---|
| `unit golden-runs` | 19 | 3 | 8 | 17 | 5 | 0 |
| `unit context-tiering` | 17 | 0 | 0 | 1 | 0 | 0 |
| `unit lint-instructions-suite` | 5 | 1 | 0 | 0 | 2 | 0 |
| `unit context-pack` | 3 | 0 | 0 | 0 | 0 | 0 |
| `unit controller-step` | 4 | 0 | 0 | 0 | 0 | 0 |
| `unit inventory-amendment` | 1 | 0 | 0 | 0 | 0 | 0 |
| `unit knowledge-inventory` | 2 | 0 | 0 | 0 | 0 | 0 |
| `unit repo-set` | 2 | 0 | 0 | 0 | 0 | 0 |
| `unit audit-instructions-suite` | 2 | 3 | 0 | 0 | 0 | 0 |
| `unit deploy-skills` | 16 | 0 | 0 | 8 | 0 | 0 |
| `unit finalization-coordinator` | 2 | 0 | 0 | 3 | 0 | 0 |
| `unit finalization-safety` | 3 | 0 | 0 | 0 | 0 | 0 |
| `unit finalization-workflow` | 8 | 0 | 0 | 2 | 0 | 0 |
| `unit spec-draft-contract` | 0 | 0 | 0 | 0 | 0 | 0 |
| `unit lint-instructions` | 0 | 0 | 0 | 0 | 0 | 0 |
| `unit measure-context` | 0 | 0 | 0 | 0 | 0 | 0 |
| `unit run-tests-suite` | 10 | 0 | 0 | 1 | 17 | 0 |
| `unit capture-output` | 1 | 0 | 0 | 4 | 18 | 0 |
| `group test_usage_warning_acceptance` | 0 | 0 | 0 | 3 | 0 | 0 |
| `group test_usage_report_acceptance` | 0 | 1 | 0 | 0 | 0 | 0 |
| `group test_usage_resolution_acceptance` | 0 | 0 | 0 | 0 | 0 | 0 |
| `group test_usage_publication_acceptance` | 0 | 0 | 0 | 1 | 1 | 0 |
| `group test_usage_contract_export_acceptance` | 0 | 0 | 0 | 1 | 0 | 0 |
| `group test_usage_current_snapshot_acceptance` | 0 | 0 | 0 | 0 | 0 | 0 |
| `group test_usage_projection_acceptance` | 0 | 0 | 0 | 0 | 0 | 0 |
| `group test_usage_receipt_acceptance` | 0 | 0 | 0 | 0 | 0 | 0 |
| `group test_usage_analysis_corpus_acceptance` | 0 | 0 | 0 | 0 | 0 | 0 |
| `group test_usage_warning_policy_acceptance` | 0 | 0 | 0 | 0 | 0 | 0 |
| `group test_usage_pricing_scenario_acceptance` | 0 | 0 | 0 | 0 | 0 | 0 |
| `group test_usage_price_snapshot_acceptance` | 0 | 0 | 0 | 0 | 0 | 0 |
| `group test_usage_diagnostic_registry_acceptance` | 0 | 0 | 0 | 0 | 0 | 0 |
| `group test_usage_diagnostic_acceptance` | 0 | 0 | 0 | 0 | 0 | 0 |
| `group test_usage_segment_acceptance` | 0 | 0 | 0 | 0 | 0 | 0 |
| `group test_usage_attribution_acceptance` | 0 | 0 | 0 | 0 | 0 | 0 |
| `group test_usage_inventory_acceptance` | 0 | 0 | 0 | 0 | 0 | 0 |
| `group test_usage_bounded_source_reads_acceptance` | 0 | 0 | 0 | 0 | 0 | 0 |
| `group test_usage_source_normalization_acceptance` | 0 | 0 | 0 | 0 | 0 | 0 |
| `group test_usage_selection_acceptance` | 0 | 0 | 0 | 0 | 0 | 0 |
| `group test_usage_source_profiles_acceptance` | 0 | 0 | 0 | 0 | 0 | 0 |
| `group test_usage_entity_acceptance` | 0 | 0 | 0 | 0 | 0 | 0 |
| `group test_usage_envelope_acceptance` | 0 | 0 | 0 | 0 | 0 | 0 |
| `group test_usage_schema_acceptance` | 0 | 0 | 0 | 0 | 0 | 0 |
| `group test_usage_canonical_acceptance` | 0 | 0 | 0 | 0 | 0 | 0 |
| `group test_model_catalog_acceptance` | 2 | 0 | 0 | 0 | 1 | 0 |
| `group test_model_selection_acceptance` | 1 | 0 | 0 | 0 | 0 | 0 |
| `group test_model_plan_acceptance` | 2 | 0 | 0 | 0 | 0 | 0 |
| `group test_workflow_instruction_contracts` | 0 | 0 | 0 | 0 | 0 | 0 |
| `group test_model_workflow_acceptance` | 8 | 0 | 0 | 0 | 2 | 0 |
| `group test_hook_shell_quality_acceptance` | 0 | 0 | 0 | 0 | 0 | 0 |
| `group test_native_hook_adapter_acceptance` | 2 | 0 | 0 | 0 | 0 | 0 |
| `group test_workflow_hook_coverage_acceptance` | 2 | 0 | 0 | 1 | 0 | 0 |
| `group test_hook_timing_acceptance` | 4 | 0 | 0 | 0 | 0 | 0 |
| `group test_git_rails_acceptance` | 9 | 0 | 0 | 0 | 15 | 0 |
| `group test_user_hook_installation_acceptance` | 2 | 0 | 0 | 2 | 0 | 0 |
| `group test_state_tool_acceptance` | 2 | 0 | 0 | 18 | 8 | 0 |

## Scale inventory

For each test in a twenty-slowest list and each validator result of at least 10,000 ms,
the numeric literals other than 0 and 1 that can determine its work: in the test method, in
the methods of its class it calls through `self` (one level), and the module constants they
name (`path:line`, name when a constant, value). A test with no entry takes its work from
fixture data or deeper helpers (catalog cases, the repository tree, table rows); such a
value is inventoried when a change touches it. Any reduction of a listed value needs a
reviewed reduced-scale change stating each boundary the original value crosses.

### `golden-runs`

- `GoldenManifestTests.test_live_attempt_observed_exited_after_the_wall_limit_is_timed_out`: `tests/golden-runs.py:5998` = 448, `tests/golden-runs.py:6051` = 45, `tests/golden-runs.py:8844` = 448, `tests/golden-runs.py:8945` = 3, `tests/golden-runs.py:8946` = 2, `tests/golden-runs.py:8950` = 384, `tests/golden-runs.py:8999` = 35, `tests/golden-runs.py:9006` = 6, `tests/golden-runs.py:9009` = 2, `tests/golden-runs.py:9012` = 2
- `GoldenManifestTests.test_live_attempt_timeout_terminates_the_group_and_continues_to_the_next_unit`: `tests/golden-runs.py:8682` = 2, `tests/golden-runs.py:8684` = 3, `tests/golden-runs.py:8702` = 20, `tests/golden-runs.py:8713` = 35, `tests/golden-runs.py:8721` = 10, `tests/golden-runs.py:8723` = 3, `tests/golden-runs.py:8743` = 2, `tests/golden-runs.py:8777` = 6
- `GoldenManifestTests.test_live_spend_limit_prioritizes_cap_then_unknown_cost_then_spend`: `tests/golden-runs.py:5998` = 448, `tests/golden-runs.py:6026` = 60, `tests/golden-runs.py:6051` = 45, `tests/golden-runs.py:7356` = 2, `tests/golden-runs.py:8315` = 6
- `GoldenManifestTests.test_reference_checks_pass_in_an_unshared_network_namespace`: `tests/golden-runs.py:11247` = 493, `tests/golden-runs.py:11267` = 3, `tests/golden-runs.py:11400` = 60
- `GoldenReferenceTests.test_catalog_artifacts_record_workflow_completion`: `tests/golden-runs.py:638` = 3, `tests/golden-runs.py:819` = 2, `tests/golden-runs.py:847` = 3, `tests/golden-runs.py:859` = 3, `tests/golden-runs.py:866` = 3, `tests/golden-runs.py:871` = 2
- `GoldenReferenceTests.test_catalog_reference_workspaces_pass_all_open_and_hidden_tests`: none in the method or its direct helpers
- `GoldenReferenceTests.test_catalog_run_logs_preserve_order_and_step_values`: `tests/golden-runs.py:638` = 3
- `GoldenReferenceTests.test_check_captures_and_extracts_every_catalog_reference`: `tests/golden-runs.py:638` = 3, `tests/golden-runs.py:1129` = 3
- `GoldenReferenceTests.test_check_passes_all_hidden_checks_for_each_reference`: `tests/golden-runs.py:1129` = 3
- `GoldenReferenceTests.test_check_reads_explicit_legacy_and_absent_branch_models`: `tests/golden-runs.py:1129` = 3, `tests/golden-runs.py:1140` = 8, `tests/golden-runs.py:1140` = 3
- `GoldenReferenceTests.test_check_reports_invalid_and_ambiguous_task_sources`: `tests/golden-runs.py:1140` = 8, `tests/golden-runs.py:1140` = 3
- `GoldenReferenceTests.test_each_reference_produces_identical_facts_and_projection_for_the_same_inputs`: none in the method or its direct helpers
- `GoldenReferenceTests.test_projection_has_the_reference_field_set_without_free_text`: none in the method or its direct helpers
- `GoldenReferenceTests.test_projection_preserves_unique_aliases_for_each_reference`: none in the method or its direct helpers
- `GoldenReferenceTests.test_reference_artifacts_follow_applicable_workflow_contracts`: `tests/golden-runs.py:638` = 3, `tests/golden-runs.py:1034` = 2, `tests/golden-runs.py:1041` = 2
- `GoldenReferenceTests.test_reference_checks_match_reviewed_expectations_without_an_adapter`: none in the method or its direct helpers
- `GoldenReferenceTests.test_review_dependency_independent_capture_checks_run_without_pytest`: `tests/golden-runs.py:1482` = 3
- `GoldenReferenceTests.test_semantics_accepts_every_reference_and_records_applicability`: `tests/golden-runs.py:2588` = 3, `tests/golden-runs.py:2588` = 8, `tests/golden-runs.py:2623` = 16
- `GoldenReferenceTests.test_semantics_applies_pinned_exempt_and_legacy_tdd_rules`: `tests/golden-runs.py:2588` = 3, `tests/golden-runs.py:2588` = 8
- `GoldenReferenceTests.test_semantics_extraction_error_marks_dependent_assertions_incomplete`: `tests/golden-runs.py:2588` = 3, `tests/golden-runs.py:2588` = 8, `tests/golden-runs.py:2660` = 8, `tests/golden-runs.py:2660` = 3
- `GoldenReferenceTests.test_semantics_rejects_negative_catalog_cases_by_their_named_checks`: `tests/golden-runs.py:2588` = 3, `tests/golden-runs.py:2588` = 8

### `context-tiering`

- `ComparisonRepairTests.test_negative_counts_are_malformed_while_zero_baseline_remains_a_valid_record`: `scripts/check-context-tiering.py:416` = 10, `scripts/check-context-tiering.py:419` = 127, `scripts/check-context-tiering.py:1403` = 500, `scripts/check-context-tiering.py:1409` = 500, `scripts/check-context-tiering.py:1415` = 2
- `DeliveredInstructionLoadingTests.test_every_delivered_workflow_declares_loading_and_cites_runtime_resolution`: `scripts/check-context-tiering.py:2541` = 30
- `DeliveredReportContractTests.test_delivered_boundaries_and_coordinator_mandatorily_load_assigned_sections`: none in the method or its direct helpers
- `EvidenceFailureAuditTests.test_failure_outputs_are_deterministic_and_do_not_modify_any_input`: `scripts/check-context-tiering.py:416` = 10, `scripts/check-context-tiering.py:419` = 127, `scripts/check-context-tiering.py:2353` = 64, `scripts/check-context-tiering.py:2355` = 2, `scripts/check-context-tiering.py:2356` = 2, `scripts/check-context-tiering.py:2365` = 2
- `EvidenceReferenceTests.test_evidence_command_lifecycle_rejects_missing_operands_and_unknown_options`: `scripts/check-context-tiering.py:416` = 10, `scripts/check-context-tiering.py:419` = 127, `scripts/check-context-tiering.py:1817` = 2
- `EvidenceReferenceTests.test_invalid_path_text_is_rejected_before_resolution`: `scripts/check-context-tiering.py:1725` = 2, `scripts/check-context-tiering.py:1726` = 2
- `EvidenceReferenceTests.test_invalid_utf8_and_nul_scope_bytes_are_unavailable`: none in the method or its direct helpers
- `EvidenceReferenceTests.test_malformed_hashes_formats_and_reference_lines_are_rejected`: `scripts/check-context-tiering.py:1756` = 64, `scripts/check-context-tiering.py:1762` = 2
- `EvidenceReferenceTests.test_missing_files_and_sections_are_unavailable_on_make_and_verify`: none in the method or its direct helpers
- `EvidenceReferenceTests.test_reference_base_is_explicit_and_work_does_not_substitute_for_task`: `scripts/check-context-tiering.py:1715` = 2, `scripts/check-context-tiering.py:1716` = 2, `scripts/check-context-tiering.py:1717` = 2, `scripts/check-context-tiering.py:1718` = 2
- `LauncherInvocationTests.test_invalid_invocations_return_two`: `scripts/check-context-tiering.py:416` = 10, `scripts/check-context-tiering.py:419` = 127, `scripts/check-context-tiering.py:1017` = 2
- `NonInstructionInventoryTests.test_non_markdown_external_file_links_are_ignored_in_each_instruction_directory`: none in the method or its direct helpers
- `ObligationInputBoundaryTests.test_missing_required_row_fields_are_all_reported_without_tracebacks`: `scripts/check-context-tiering.py:1855` = 5, `scripts/check-context-tiering.py:2302` = 2
- `ReadOnlyCommandTests.test_every_command_is_byte_deterministic_and_preserves_all_fixture_metadata`: `scripts/check-context-tiering.py:2219` = 40, `scripts/check-context-tiering.py:2222` = 500, `scripts/check-context-tiering.py:2233` = 288, `scripts/check-context-tiering.py:2244` = 2, `scripts/check-context-tiering.py:2246` = 2, `scripts/check-context-tiering.py:2248` = 10
- `ReferenceDeploymentTests.test_foreign_reference_conflict_is_reported_without_transaction_writes`: `scripts/check-context-tiering.py:416` = 10, `scripts/check-context-tiering.py:419` = 127, `scripts/check-context-tiering.py:3202` = 30
- `ReferenceDeploymentTests.test_removed_reference_preserves_and_reports_modified_owned_copy`: `scripts/check-context-tiering.py:416` = 10, `scripts/check-context-tiering.py:419` = 127, `scripts/check-context-tiering.py:3195` = 30
- `ReferenceDeploymentTests.test_removed_reference_removes_byte_matching_existing_owned_copies`: `scripts/check-context-tiering.py:416` = 10, `scripts/check-context-tiering.py:419` = 127, `scripts/check-context-tiering.py:3195` = 30
- `ReferenceDeploymentTests.test_sync_copies_reference_bytes_and_records_both_harness_owners`: `scripts/check-context-tiering.py:416` = 10, `scripts/check-context-tiering.py:419` = 127, `scripts/check-context-tiering.py:3195` = 30
- `SourceCheckTests.test_all_report_anchors_must_match_verbatim_in_their_sections`: none in the method or its direct helpers
- `SourceCheckTests.test_each_boundary_requires_both_form_and_consuming_regions`: none in the method or its direct helpers
- `SourceCheckTests.test_textual_load_verbs_and_supported_source_names_are_recognized`: none in the method or its direct helpers

### `lint-instructions-suite`

- `CanonicalWorkflowMigration.test_finalization_retains_journal_authority_and_uses_the_new_log_name`: `scripts/check-lint-instructions.py:2218` = 2, `scripts/check-lint-instructions.py:2247` = 10, `scripts/check-lint-instructions.py:2263` = 3, `scripts/check-lint-instructions.py:2266` = 3
- `CanonicalWorkflowMigration.test_strict_checker_accepts_the_complete_migration`: `scripts/check-lint-instructions.py:2176` = 30
- `InstructionMetadataTests.test_accepts_current_always_on_source_references`: `scripts/check-lint-instructions.py:23` CHECKER_TIMEOUT = 120, `scripts/check-lint-instructions.py:1033` = 2
- `InstructionMetadataTests.test_bootstrap_table_requires_exact_phases_and_existing_skills`: `scripts/check-lint-instructions.py:23` CHECKER_TIMEOUT = 120, `scripts/check-lint-instructions.py:356` = 30
- `InstructionMetadataTests.test_capability_behaviour_extension_requires_a_record_in_every_harness`: `scripts/check-lint-instructions.py:23` CHECKER_TIMEOUT = 120, `scripts/check-lint-instructions.py:356` = 30
- `InstructionMetadataTests.test_capability_behaviour_table_requires_behaviours_workflows_and_fallbacks`: `scripts/check-lint-instructions.py:23` CHECKER_TIMEOUT = 120, `scripts/check-lint-instructions.py:356` = 30
- `InstructionMetadataTests.test_checks_capability_records_for_each_adapter`: `scripts/check-lint-instructions.py:23` CHECKER_TIMEOUT = 120
- `InstructionMetadataTests.test_delivered_active_documents_record_legacy_integrations_as_removed`: `scripts/check-lint-instructions.py:23` CHECKER_TIMEOUT = 120
- `InstructionMetadataTests.test_delivered_capabilities_preserve_prior_text_and_validate`: `scripts/check-lint-instructions.py:23` CHECKER_TIMEOUT = 120, `scripts/check-lint-instructions.py:938` = 100, `scripts/check-lint-instructions.py:944` = 11057, `scripts/check-lint-instructions.py:945` = 672, `scripts/check-lint-instructions.py:980` = 2
- `InstructionMetadataTests.test_delivered_source_tree_has_only_recorded_migration_findings`: `scripts/check-lint-instructions.py:23` CHECKER_TIMEOUT = 120
- `InstructionMetadataTests.test_frozen_rule_load_checks_follow_front_matter_scalar_grammar`: `scripts/check-lint-instructions.py:1375` = 2, `scripts/check-lint-instructions.py:1383` = 5
- `InstructionMetadataTests.test_phase_table_delimiter_accepts_single_dashes`: `scripts/check-lint-instructions.py:23` CHECKER_TIMEOUT = 120, `scripts/check-lint-instructions.py:356` = 30
- `InstructionMetadataTests.test_phase_tables_continue_after_a_pipe_less_body_row`: `scripts/check-lint-instructions.py:23` CHECKER_TIMEOUT = 120, `scripts/check-lint-instructions.py:356` = 30
- `InstructionMetadataTests.test_reference_namespace_requires_exact_nested_heading_path`: `scripts/check-lint-instructions.py:23` CHECKER_TIMEOUT = 120
- `InstructionMetadataTests.test_rejects_invalid_deploy_env_as_data`: `scripts/check-lint-instructions.py:23` CHECKER_TIMEOUT = 120, `scripts/check-lint-instructions.py:1287` = 3, `scripts/check-lint-instructions.py:1288` = 3, `scripts/check-lint-instructions.py:1290` = 3
- `InstructionMetadataTests.test_rejects_invalid_name_maps_without_hiding_metadata_errors`: `scripts/check-lint-instructions.py:23` CHECKER_TIMEOUT = 120
- `InstructionMetadataTests.test_rule_resolution_requires_one_canonical_anchor_in_the_scan_set`: `scripts/check-lint-instructions.py:23` CHECKER_TIMEOUT = 120, `scripts/check-lint-instructions.py:356` = 30
- `MigrationEvidenceContract.test_migrated_sections_name_current_readers_and_evidence`: `scripts/check-lint-instructions.py:2446` = 2, `scripts/check-lint-instructions.py:2449` = 2, `scripts/check-lint-instructions.py:2452` = 8, `scripts/check-lint-instructions.py:2453` = 2, `scripts/check-lint-instructions.py:2454` = 3, `scripts/check-lint-instructions.py:2479` = 2
- `RuleMigrationRepairTests.test_export_checks_preserved_sections_without_git_metadata`: `scripts/check-lint-instructions.py:1979` = 30, `scripts/check-lint-instructions.py:1985` = 30
- `RuleSourceMigration.test_current_rule_readers_and_frozen_inventory_are_coherent`: `scripts/check-lint-instructions.py:23` CHECKER_TIMEOUT = 120
- `RuleSourceMigration.test_protected_body_and_status_stop_lines_survive_rule_migration`: `scripts/check-lint-instructions.py:1885` = 5

### `context-pack`

- `RoleBoundaryRegressionTests.test_recorded_spec_containment_is_scoped_and_accepts_real_path_aliases`: `scripts/check-context-pack.py:221` = 20
- `RolePacketTests.test_basis_current_changed_unrecorded_and_malformed_are_distinct`: none in the method or its direct helpers
- `RolePacketTests.test_git_calls_use_only_documented_argv_and_environment`: `scripts/check-context-pack.py:1386` = 493, `scripts/check-context-pack.py:1401` = 2, `scripts/check-context-pack.py:1402` = 2
- `RolePacketTests.test_git_state_changes_and_failures_are_confined_to_view`: `scripts/check-context-pack.py:1516` = 493, `scripts/check-context-pack.py:1522` = 2
- `RolePacketTests.test_invalid_packet_inputs_return_precise_errors_without_writes`: `scripts/check-context-pack.py:221` = 20, `scripts/check-context-pack.py:1565` = 2, `scripts/check-context-pack.py:1567` = 2, `scripts/check-context-pack.py:1574` = 2
- `RolePacketTests.test_packet_basis_and_verification_write_only_the_packet_store`: `scripts/check-context-pack.py:1094` = 3
- `RolePacketTests.test_role_manifest_rejects_extra_fields_and_inexact_declared_bytes`: `scripts/check-context-pack.py:221` = 20
- `RolePacketTests.test_scoped_source_byte_count_is_null_until_all_sources_are_read`: none in the method or its direct helpers
- `RolePacketTests.test_specification_requires_knowledge_or_explicit_allowed_root`: none in the method or its direct helpers
- `RolePacketTests.test_stable_prefix_survives_leaf_and_progress_changes`: none in the method or its direct helpers
- `RolePacketTests.test_target_files_grammar_and_exclusions_are_exact`: none in the method or its direct helpers
- `RolePacketTests.test_target_presence_is_snapshot_only_and_does_not_invalidate_view`: none in the method or its direct helpers
- `RolePacketTests.test_unresolved_plan_and_parent_items_refuse_publication`: `scripts/check-context-pack.py:1774` = 20
- `RolePacketTests.test_validator_packet_records_revision_and_rename_as_delete_add`: `scripts/check-context-pack.py:1362` = 2, `scripts/check-context-pack.py:1363` = 2
- `RolePacketTests.test_working_directory_mismatch_is_contract_only_and_publishes_nothing`: `scripts/check-context-pack.py:1745` = 2
- `StablePackTests.test_disabled_commands_read_no_sources_and_write_nothing`: `scripts/check-context-pack.py:221` = 20, `scripts/check-context-pack.py:706` = 4
- `StablePackTests.test_invalid_manifests_have_precise_verdicts`: `scripts/check-context-pack.py:221` = 20, `scripts/check-context-pack.py:563` = 2, `scripts/check-context-pack.py:573` = 160
- `StablePackTests.test_legacy_metadata_has_precedence_and_rebuilds`: none in the method or its direct helpers
- `StablePackTests.test_section_resolution_ignores_front_matter_and_fence_decoys`: none in the method or its direct helpers
- `StablePackTests.test_source_outside_roots_is_rejected_until_explicitly_allowed`: none in the method or its direct helpers
- `StablePackTests.test_verify_rejects_null_duplicate_and_unknown_parts`: `scripts/check-context-pack.py:221` = 20, `scripts/check-context-pack.py:841` = 2

### `controller-step`

- `ControllerCompositionRepairTests.test_packet_fields_require_the_complete_manifest_schema`: `scripts/check-controller-step.py:1439` = 64, `scripts/check-controller-step.py:1440` = 7, `scripts/check-controller-step.py:1441` = 3
- `ControllerCompositionRepairTests.test_report_and_delta_lines_preserve_inline_unicode_separators`: none in the method or its direct helpers
- `ControllerCompositionRepairTests.test_report_list_scalars_require_canonical_empty_reasons`: none in the method or its direct helpers
- `ControllerCompositionRepairTests.test_unrelated_untracked_symlinks_hash_raw_targets_without_dereference`: `scripts/check-controller-step.py:1428` = 384
- `ControllerRecoveryTests.test_complete_ordinary_pinned_exempt_and_legacy_ledger_has_ten_events`: `scripts/check-controller-step.py:2770` = 64, `scripts/check-controller-step.py:2775` = 10, `scripts/check-controller-step.py:2779` = 20, `scripts/check-controller-step.py:2788` = 64, `scripts/check-controller-step.py:2793` = 64, `scripts/check-controller-step.py:2796` = 64, `scripts/check-controller-step.py:2798` = 64, `scripts/check-controller-step.py:2810` = 10, `scripts/check-controller-step.py:2811` = 10, `scripts/check-controller-step.py:2813` = 10, `scripts/check-controller-step.py:2814` = 11
- `ControllerRecoveryTests.test_receipt_accepts_tracked_ignored_nested_and_deleted_product_paths`: none in the method or its direct helpers
- `ControllerRecoveryTests.test_receipt_commit_predicate_rejects_extra_wrong_missing_and_nonhead_effects`: none in the method or its direct helpers
- `ControllerRecoveryTests.test_reconcile_conflicts_precede_receiptless_progress_and_requests_are_not_applied_effects`: `scripts/check-controller-step.py:2181` = 7, `scripts/check-controller-step.py:2181` = 19
- `ControllerRecoveryTests.test_reconcile_invalid_event_keeps_independent_neighbor_facts`: `scripts/check-controller-step.py:32` LIMIT = 1048576, `scripts/check-controller-step.py:2244` = 5, `scripts/check-controller-step.py:2707` = 64, `scripts/check-controller-step.py:2712` = 64
- `ControllerRecoveryTests.test_reconcile_nine_interruptions_resume_to_exact_uninterrupted_bytes`: `scripts/check-controller-step.py:2484` = 2, `scripts/check-controller-step.py:2494` = 2, `scripts/check-controller-step.py:2496` = 3, `scripts/check-controller-step.py:2498` = 4, `scripts/check-controller-step.py:2500` = 5, `scripts/check-controller-step.py:2503` = 6, `scripts/check-controller-step.py:2506` = 6, `scripts/check-controller-step.py:2508` = 8, `scripts/check-controller-step.py:2518` = 2, `scripts/check-controller-step.py:2520` = 3, `scripts/check-controller-step.py:2522` = 4, `scripts/check-controller-step.py:2524` = 5, `scripts/check-controller-step.py:2526` = 7, `scripts/check-controller-step.py:2528` = 8, `scripts/check-controller-step.py:2555` = 3
- `ControllerRecoveryTests.test_reconcile_ordered_due_events_omit_exempt_and_receipted_test_boundaries`: none in the method or its direct helpers
- `ControllerRecoveryTests.test_reconcile_receipts_use_recorded_branch_and_survive_reviewed_replay`: `scripts/check-controller-step.py:2244` = 5
- `ControllerRecoveryTests.test_recovery_commands_are_repeatable_and_execute_only_readonly_git`: `scripts/check-controller-step.py:2870` = 493
- `ControllerRecoveryTests.test_summary_counts_only_journal_records_and_preserves_exact_measurement_scope`: `scripts/check-controller-step.py:2770` = 64, `scripts/check-controller-step.py:2775` = 10, `scripts/check-controller-step.py:2779` = 20, `scripts/check-controller-step.py:2788` = 64, `scripts/check-controller-step.py:2793` = 64, `scripts/check-controller-step.py:2796` = 64, `scripts/check-controller-step.py:2798` = 64, `scripts/check-controller-step.py:2828` = 8, `scripts/check-controller-step.py:2828` = 10, `scripts/check-controller-step.py:2829` = 6, `scripts/check-controller-step.py:2829` = 10, `scripts/check-controller-step.py:2829` = 8, `scripts/check-controller-step.py:2844` = 9000, `scripts/check-controller-step.py:2844` = 22, `scripts/check-controller-step.py:2844` = 42
- `ControllerRenderingRepairTests.test_blocker_whitespace_is_exact_and_replays_without_conflict`: none in the method or its direct helpers
- `ControllerRenderingRepairTests.test_review_requires_explicit_valid_verdict_before_authorizing_any_operation`: none in the method or its direct helpers
- `ControllerRenderingRepairTests.test_saved_proposals_require_every_mandatory_field_even_with_valid_self_digest`: none in the method or its direct helpers
- `ControllerRenderingTests.test_render_checkpoint_policy_rejects_red_pinned_and_wrong_verdict_transitions`: none in the method or its direct helpers
- `ControllerRenderingTests.test_render_patch_applies_to_tracked_ignored_and_nested_work_directories`: `scripts/check-controller-step.py:1634` = 15, `scripts/check-controller-step.py:1718` = 2
- `ControllerRenderingTests.test_render_section_append_cannot_inject_unrelated_top_level_sections`: none in the method or its direct helpers

### `inventory-amendment`

- `AmendmentContract.test_contract_replacements_are_bounded_and_exact`: none in the method or its direct helpers
- `AmendmentContract.test_name_equivalent_changes_reconstruct_frozen_inventory`: `scripts/check-inventory-amendment.py:155` = 64
- `AmendmentContract.test_schema_upgrade_preserves_existing_inventory`: none in the method or its direct helpers
- `AmendmentContract.test_synthetic_validator_restores_reviewed_replacements`: none in the method or its direct helpers

### `knowledge-inventory`

- `KnowledgeInventoryTests.test_accepts_exact_recorded_relocations_and_existing_fallbacks`: `scripts/check-knowledge-inventory.py:62` = 8, `scripts/check-knowledge-inventory.py:90` = 15
- `KnowledgeInventoryTests.test_rejects_missing_ambiguous_and_untracked_paths`: `scripts/check-knowledge-inventory.py:62` = 8, `scripts/check-knowledge-inventory.py:90` = 15
- `KnowledgeInventoryTests.test_source_checkout_matches_public_identity_ledger`: `scripts/check-knowledge-inventory.py:90` = 15

### `repo-set`

- `PreflightTests.test_dirty_tracked_file_in_one_repository_stops_naming_repository_and_path`: none in the method or its direct helpers
- `PreflightTests.test_missing_base_branch_stops`: none in the method or its direct helpers
- `PreflightTests.test_nested_or_escaping_repository_names_are_refused`: `scripts/check-repo-set.py:320` = 2
- `PreflightTests.test_planned_branch_collision_stops_unless_recorded_for_that_repository`: none in the method or its direct helpers
- `PreflightTests.test_recorded_repository_set_is_reused_and_a_different_one_stops`: none in the method or its direct helpers
- `PreflightTests.test_two_clean_repositories_pass_and_undeclared_repositories_are_excluded`: none in the method or its direct helpers
- `PreflightTests.test_unfinished_git_operation_stops`: none in the method or its direct helpers
- `PublicationTests.test_allow_pr_checks_origin_and_authentication_in_every_repository`: `scripts/check-repo-set.py:360` = 493
- `PublicationTests.test_without_allow_pr_no_gh_and_no_network_git_command_runs`: `scripts/check-repo-set.py:360` = 493
- `ReadOnlyTests.test_every_command_leaves_repositories_and_project_files_unchanged`: none in the method or its direct helpers
- `RealisticLayoutTests.test_shared_specification_outside_both_repositories_reaches_discovery`: none in the method or its direct helpers
- `ReconcileTests.test_base_commit_that_is_not_an_ancestor_stops`: `scripts/check-repo-set.py:532` = 12, `scripts/check-repo-set.py:533` = 12
- `ReconcileTests.test_branch_recorded_in_the_other_repository_is_not_found_there`: `scripts/check-repo-set.py:532` = 12, `scripts/check-repo-set.py:533` = 12
- `ReconcileTests.test_checkpoint_without_a_recorded_repository_is_ambiguous`: `scripts/check-repo-set.py:532` = 12, `scripts/check-repo-set.py:533` = 12
- `ReconcileTests.test_missing_branch_needs_explicit_resolution_and_is_never_read_as_merged`: `scripts/check-repo-set.py:532` = 12, `scripts/check-repo-set.py:533` = 12
- `ReconcileTests.test_recorded_checkpoints_that_match_their_repository_are_consistent`: `scripts/check-repo-set.py:532` = 12, `scripts/check-repo-set.py:533` = 12
- `ReconcileTests.test_unexpected_tip_stops`: `scripts/check-repo-set.py:532` = 12, `scripts/check-repo-set.py:533` = 12
- `RouteTests.test_dependency_not_reviewed_keeps_the_dependent_leaf_waiting`: none in the method or its direct helpers
- `RouteTests.test_dependency_on_a_composite_waits_for_its_integration_review`: none in the method or its direct helpers
- `RouteTests.test_resume_selects_the_earliest_unfinished_leaf_on_its_own_stack`: none in the method or its direct helpers

### `audit-instructions-suite`

- `DiagnosticCompletenessTests.test_every_diagnostic_code_has_a_producing_case_and_the_valid_fixture_is_silent`: `scripts/check-audit-instructions.py:5316` = 64, `scripts/check-audit-instructions.py:5322` = 64, `scripts/check-audit-instructions.py:5336` = 64, `scripts/check-audit-instructions.py:5375` = 64
- `RepeatLoadTests.test_only_a_call_verb_without_earlier_negation_or_stop_marker_makes_a_call`: `scripts/check-audit-instructions.py:1688` = 2
- `StatementUnitSeparatorTests.test_separator_row_with_empty_or_colon_only_cells_starts_no_statement_unit`: `scripts/check-audit-instructions.py:7364` = 5, `scripts/check-audit-instructions.py:7364` = 7, `scripts/check-audit-instructions.py:7365` = 5, `scripts/check-audit-instructions.py:7365` = 7, `scripts/check-audit-instructions.py:7365` = 6
- `VerifyAmendmentFormTests.test_self_dependency_and_dependency_cycles_are_amendment_invalid`: none in the method or its direct helpers
- `VerifyAmendmentTests.test_amendment_field_faults_are_amendment_invalid`: none in the method or its direct helpers
- `VerifyAmendmentTests.test_amendment_schema_violations_are_assessment_invalid`: none in the method or its direct helpers
- `VerifyAmendmentTests.test_amendment_target_absent_from_the_migration_specification_is_target_unknown`: none in the method or its direct helpers
- `VerifyAmendmentTests.test_amendment_target_forms_present_in_the_migration_specification_are_accepted`: none in the method or its direct helpers
- `VerifyAsciiDigitTests.test_identifiers_with_other_digits_break_their_forms`: none in the method or its direct helpers
- `VerifyEvidenceLineDigitsTests.test_line_with_more_digits_than_the_line_count_is_outside_its_entry`: `scripts/check-audit-instructions.py:7025` = 10, `scripts/check-audit-instructions.py:7036` = 10
- `VerifyEvidenceResolutionTests.test_line_evidence_that_names_no_inventory_path_or_a_line_outside_it_is_unresolved`: `scripts/check-audit-instructions.py:5966` = 2
- `VerifyEvidenceResolutionTests.test_range_evidence_resolves_only_within_the_line_count_of_its_entry`: none in the method or its direct helpers
- `VerifyFileFrameTests.test_schema_types_and_enum_values_are_assessment_invalid`: `scripts/check-audit-instructions.py:2532` = 2
- `VerifyFindingTests.test_finding_value_rules_each_raise_finding_invalid`: `scripts/check-audit-instructions.py:2847` = 2, `scripts/check-audit-instructions.py:2857` = 8
- `VerifyGroupTests.test_group_owner_finding_rationale_and_locations_follow_the_group_rules`: `scripts/check-audit-instructions.py:2772` = 3, `scripts/check-audit-instructions.py:2773` = 3, `scripts/check-audit-instructions.py:2776` = 3, `scripts/check-audit-instructions.py:2776` = 9
- `VerifyMapShapeTests.test_decision_target_shapes_are_map_invalid`: none in the method or its direct helpers
- `VerifyMapShapeTests.test_map_schema_violations_are_assessment_invalid`: none in the method or its direct helpers
- `VerifyPinnedBehaviourTests.test_finding_evidence_must_be_a_path_a_path_line_or_an_amendment_id`: none in the method or its direct helpers
- `VerifyReportTests.test_layout_faults_are_report_layout`: `scripts/check-audit-instructions.py:5025` = 39
- `VerifyReportTests.test_report_in_the_documented_layout_is_silent_and_an_absent_report_is_missing`: none in the method or its direct helpers
- `VerifyStatementCoverageTests.test_statements_must_be_one_per_unit_of_the_two_sections`: `scripts/check-audit-instructions.py:3767` = 2, `scripts/check-audit-instructions.py:3769` = 17, `scripts/check-audit-instructions.py:3771` = 13, `scripts/check-audit-instructions.py:3772` = 10, `scripts/check-audit-instructions.py:3773` = 7, `scripts/check-audit-instructions.py:3775` = 7
- `VerifyStatementUnitTests.test_units_start_at_list_items_table_rows_fences_and_paragraphs`: `scripts/check-audit-instructions.py:3888` = 17, `scripts/check-audit-instructions.py:3893` = 8, `scripts/check-audit-instructions.py:3893` = 14, `scripts/check-audit-instructions.py:3893` = 18, `scripts/check-audit-instructions.py:3893` = 19, `scripts/check-audit-instructions.py:3893` = 23, `scripts/check-audit-instructions.py:3893` = 26, `scripts/check-audit-instructions.py:3893` = 27, `scripts/check-audit-instructions.py:3893` = 35

### `deploy-skills`

- `ActiveConsumerFreezeTests.test_force_refreshes_active_projects_and_preserves_preflight_refusals`: `scripts/check-deploy-skills.py:1337` = 15
- `ActiveConsumerFreezeTests.test_unsafe_pending_replacement_is_refused_before_active_consumer_deferral`: `scripts/check-deploy-skills.py:1337` = 15
- `DeploymentEntrypointTests.test_normal_sync_uses_selected_source_and_installs_every_adapter`: `scripts/check-deploy-skills.py:2049` = 10
- `DeploymentEntrypointTests.test_stage_rejects_existing_nonempty_overlapping_and_symlink_destinations`: none in the method or its direct helpers
- `DeploymentEntrypointTests.test_stage_renders_only_declared_adapters_without_live_writes`: none in the method or its direct helpers
- `DeploymentEntrypointTests.test_sync_installer_failure_and_absence_record_exact_fallback`: `scripts/check-deploy-skills.py:2006` = 4, `scripts/check-deploy-skills.py:2010` = 20, `scripts/check-deploy-skills.py:2188` = 5
- `DeploymentEntrypointTests.test_sync_refuses_to_replace_the_held_project_registration_lock`: none in the method or its direct helpers
- `DeploymentEntrypointTests.test_sync_reports_global_and_registered_legacy_without_changes`: `scripts/check-deploy-skills.py:2049` = 10
- `DeploymentEntrypointTests.test_sync_requires_every_finalization_preflight_before_deployment`: none in the method or its direct helpers
- `DeploymentEntrypointTests.test_umbrella_setup_reports_legacy_and_omits_it_in_fresh_services`: `scripts/check-deploy-skills.py:2006` = 4, `scripts/check-deploy-skills.py:2010` = 20, `scripts/check-deploy-skills.py:2049` = 10, `scripts/check-deploy-skills.py:2088` = 2
- `DeploymentLeftoverTests.test_refuses_malformed_name_map_before_writes`: `scripts/check-deploy-skills.py:1710` = 15
- `DeploymentLeftoverTests.test_reports_only_mapped_old_directories_on_every_deploy`: `scripts/check-deploy-skills.py:1710` = 15
- `DeploymentPlanningTests.test_rejects_invalid_manifests`: `scripts/check-deploy-skills.py:429` = 2
- `DeploymentPlanningTests.test_rejects_unsafe_target_types`: none in the method or its direct helpers
- `DeploymentSourceRevisionTests.test_manifest_revision_clears_when_source_provenance_is_unavailable`: `scripts/check-deploy-skills.py:1600` = 493, `scripts/check-deploy-skills.py:1612` = 15
- `DeploymentSourceRevisionTests.test_revision_change_rewrites_only_manifests_then_becomes_noop`: `scripts/check-deploy-skills.py:1600` = 493, `scripts/check-deploy-skills.py:1612` = 15
- `DeploymentTransactionTests.test_deploy_rejects_reserved_path_collisions_before_writing`: none in the method or its direct helpers
- `DeploymentTransactionTests.test_deploy_with_invalid_journal_exits_without_writes`: none in the method or its direct helpers
- `RegisteredProjectTests.test_deployment_refreshes_each_root_and_changes_only_owned_links_and_ignore`: `scripts/check-deploy-skills.py:1090` = 493
- `RegisteredProjectTests.test_rejects_invalid_registry_before_global_or_project_writes`: `scripts/check-deploy-skills.py:974` = 15

### `finalization-coordinator`

- `ArchivedRelocationChecks.test_every_mutating_command_refuses_archived_selectors`: `scripts/check-phase-finalize.py:1720` = 10
- `ArchivedRelocationChecks.test_invalid_evidence_never_falls_back`: `scripts/check-phase-finalize.py:1767` = 64, `scripts/check-phase-finalize.py:1777` = 1024
- `ArchivedRelocationChecks.test_successful_inspection_never_authorizes_mutation`: `scripts/check-phase-finalize.py:1720` = 10
- `FinalizationChecks.test_after_replace_interruption_requires_new_actual_revision`: none in the method or its direct helpers
- `FinalizationChecks.test_archive_finds_current_identity_ledger_at_its_renumbered_task`: none in the method or its direct helpers
- `FinalizationChecks.test_archive_keeps_ignored_checkpoint_tree_byte_exact_and_private`: none in the method or its direct helpers
- `FinalizationChecks.test_archive_leaves_unaffected_links_of_a_spec_kept_in_place_byte_exact`: none in the method or its direct helpers
- `FinalizationChecks.test_archive_preserves_manifest_audit_and_relocates_current_links`: none in the method or its direct helpers
- `FinalizationChecks.test_archive_rebases_moved_relative_links_and_current_spec_index`: none in the method or its direct helpers
- `FinalizationChecks.test_archive_rewrites_task_links_of_a_spec_kept_in_place`: none in the method or its direct helpers
- `FinalizationChecks.test_archive_updates_only_the_exact_current_identity_ledger_locator`: none in the method or its direct helpers
- `FinalizationChecks.test_interrupted_archive_rechecks_new_active_spec_reference_before_spec_move`: none in the method or its direct helpers
- `FinalizationChecks.test_interrupted_task_archive_resumes_from_old_path`: none in the method or its direct helpers
- `FinalizationChecks.test_old_task_path_resumes_after_archive_and_repeated_finish`: none in the method or its direct helpers
- `FinalizationChecks.test_phase_history_preserves_earlier_evidence_across_active_completion`: none in the method or its direct helpers
- `FinalizationChecks.test_phase_history_refuses_changed_requirements_metadata_and_bindings`: `scripts/check-phase-finalize.py:276` = 5
- `FinalizationChecks.test_phase_history_refuses_unfinished_later_plan_despite_validation_marker`: none in the method or its direct helpers
- `FinalizationChecks.test_phase_history_verifies_the_later_archive_without_mutating_under_either_selector`: none in the method or its direct helpers
- `FinalizationChecks.test_remote_cleanup_requires_and_records_both_actual_deletions`: none in the method or its direct helpers
- `FinalizationChecks.test_required_deployment_without_dated_revision_environment_evidence_blocks_finish`: none in the method or its direct helpers
- `FinalizationChecks.test_resume_refuses_changed_journal_authorization_without_writes`: `scripts/check-phase-finalize.py:579` = 2
- `FinalizationChecks.test_tracked_task_archive_resumes_without_allowing_unrelated_edits`: none in the method or its direct helpers

### `finalization-safety`

- `SafetyChecks.test_bound_explicit_empty_source_remote_deletion_is_allowed`: none in the method or its direct helpers
- `SafetyChecks.test_bound_normal_local_deletion_is_allowed_and_entrypoint_agrees`: `scripts/check-finalization-safety.py:113` = 10
- `SafetyChecks.test_changed_local_tip_integration_tip_and_worktrees_block`: none in the method or its direct helpers
- `SafetyChecks.test_changed_origin_destination_does_not_inherit_remote_deletion_scope`: none in the method or its direct helpers
- `SafetyChecks.test_changed_pushurl_does_not_inherit_remote_deletion_scope`: none in the method or its direct helpers
- `SafetyChecks.test_checkout_plan_uses_safe_switch_and_configured_upstream_only`: none in the method or its direct helpers
- `SafetyChecks.test_current_protection_and_prior_same_command_write_block`: none in the method or its direct helpers
- `SafetyChecks.test_journal_scope_and_authorization_are_checked_after_hash_binding`: none in the method or its direct helpers
- `SafetyChecks.test_missing_stale_and_unbound_receipts_cannot_authorize_deletion`: `scripts/check-finalization-safety.py:150` = 64, `scripts/check-finalization-safety.py:151` = 64
- `SafetyChecks.test_pack_change_missing_or_symlink_blocks_otherwise_valid_receipt`: none in the method or its direct helpers
- `SafetyChecks.test_prepared_repository_binds_actual_observed_remote_transport_identity`: none in the method or its direct helpers
- `SafetyChecks.test_real_remote_lease_rejects_changed_tip_and_exact_lease_deletes`: none in the method or its direct helpers
- `SafetyChecks.test_receipts_never_authorize_broader_mutations`: none in the method or its direct helpers
- `SafetyChecks.test_remote_receipt_never_authorizes_update_force_or_implicit_lease`: none in the method or its direct helpers
- `SafetyChecks.test_remote_rejection_after_local_cleanup_remains_recoverable_and_incomplete`: none in the method or its direct helpers
- `SafetyChecks.test_resume_preserves_original_remote_identity_instead_of_rebinding`: none in the method or its direct helpers
- `SafetyChecks.test_url_rewrites_cannot_retarget_the_original_remote_scope`: none in the method or its direct helpers
- `StagingChecks.test_missing_or_failing_mandatory_preflight_blocks_all_output`: `scripts/check-finalization-safety.py:361` = 30
- `StagingChecks.test_project_setup_and_refresh_lists_include_finalization_context`: `scripts/check-finalization-safety.py:418` = 30
- `StagingChecks.test_staging_generates_every_provider_without_live_writes_or_hook_install`: `scripts/check-finalization-safety.py:361` = 30

### `finalization-workflow`

- `WorkflowBehavior.test_archive_interruptions_preserve_old_path_resolution_and_audit`: none in the method or its direct helpers
- `WorkflowBehavior.test_clean_owner_knowledge_commit_reconciles_only_fresh_verified_source_binding`: `scripts/check-finalization-workflow.py:1477` = 40
- `WorkflowBehavior.test_clean_owner_source_advance_refreshes_index_generation_and_requires_fresh_evidence`: none in the method or its direct helpers
- `WorkflowBehavior.test_completed_receipts_do_not_veto_unique_current_task_generation`: `scripts/check-finalization-workflow.py:1272` = 10, `scripts/check-finalization-workflow.py:1277` = 64, `scripts/check-finalization-workflow.py:1280` = 10
- `WorkflowBehavior.test_delivery_readiness_keeps_shared_fixes_and_metadata_through_finalization`: `scripts/check-finalization-workflow.py:195` = 3
- `WorkflowBehavior.test_every_spec_phase_needs_unambiguous_positive_completion_evidence`: none in the method or its direct helpers
- `WorkflowBehavior.test_existing_tracked_roadmap_and_named_delivery_notes_reconcile_exactly`: none in the method or its direct helpers
- `WorkflowBehavior.test_failed_attested_checks_invalidate_matching_older_evidence`: `scripts/check-finalization-workflow.py:207` = 128
- `WorkflowBehavior.test_ignored_accepted_knowledge_drift_blocks_later_lifecycle_operations`: none in the method or its direct helpers
- `WorkflowBehavior.test_index_reconciliation_rejects_unmerged_unowned_and_rewound_generations`: `scripts/check-finalization-workflow.py:1564` = 40, `scripts/check-finalization-workflow.py:1566` = 2, `scripts/check-finalization-workflow.py:1566` = 3
- `WorkflowBehavior.test_inventoried_current_links_allow_only_exact_journaled_archive_relocation`: none in the method or its direct helpers
- `WorkflowBehavior.test_later_rebinding_keeps_the_original_repository_id`: `scripts/check-finalization-workflow.py:817` = 4242, `scripts/check-finalization-workflow.py:833` = 2, `scripts/check-finalization-workflow.py:897` = 4242, `scripts/check-finalization-workflow.py:897` = 5555, `scripts/check-finalization-workflow.py:910` = 4242
- `WorkflowBehavior.test_legacy_empty_deferred_scope_archives_only_without_required_entries`: none in the method or its direct helpers
- `WorkflowBehavior.test_newer_independent_knowledge_delta_rebinds_exact_bytes_and_preserves_history`: none in the method or its direct helpers
- `WorkflowBehavior.test_outstanding_scope_in_any_completed_phase_keeps_whole_spec_active`: none in the method or its direct helpers
- `WorkflowBehavior.test_pr_receipts_resolve_under_the_verified_new_name`: `scripts/check-finalization-workflow.py:967` = 2
- `WorkflowBehavior.test_recorded_later_rebinding_keeps_the_original_repository_id`: `scripts/check-finalization-workflow.py:817` = 4242, `scripts/check-finalization-workflow.py:833` = 2, `scripts/check-finalization-workflow.py:920` = 4242, `scripts/check-finalization-workflow.py:920` = 5555, `scripts/check-finalization-workflow.py:921` = 5555, `scripts/check-finalization-workflow.py:921` = 4242
- `WorkflowBehavior.test_recorded_rebinding_is_revalidated_offline`: `scripts/check-finalization-workflow.py:817` = 4242, `scripts/check-finalization-workflow.py:833` = 2, `scripts/check-finalization-workflow.py:856` = 4343, `scripts/check-finalization-workflow.py:857` = 4343
- `WorkflowBehavior.test_rename_to_another_host_or_form_refuses_before_hosting_reads`: none in the method or its direct helpers
- `WorkflowBehavior.test_tracked_current_knowledge_uses_bound_before_after_changes_without_staging`: none in the method or its direct helpers
- `WorkflowBehavior.test_umbrella_untracked_state_remains_local_after_closure`: none in the method or its direct helpers

### `run-tests-suite`

- `ApprovedChangeTest.test_a_wrong_approver_or_an_invalid_value_exits_2_naming_its_index`: `scripts/check-run-tests.py:5315` = 2
- `AutomaticComparisonTest.test_a_full_run_compares_with_the_committed_baseline_and_a_partial_run_does_not`: `scripts/check-run-tests.py:5807` = 6
- `CeilingReasonTest.test_each_reason_leaves_the_exit_code_to_the_units`: `scripts/check-run-tests.py:4215` = 4, `scripts/check-run-tests.py:4217` = 2000.0, `scripts/check-run-tests.py:4218` = 2000.0, `scripts/check-run-tests.py:4219` = 2002.0, `scripts/check-run-tests.py:4226` = 2000.0, `scripts/check-run-tests.py:4232` = 2000.0
- `CeilingReasonTest.test_the_sequential_fallback_banner_precedes_the_first_unit_and_follows_the_summary`: `scripts/check-run-tests.py:86` WATCHDOG_SECONDS = 120, `scripts/check-run-tests.py:4297` = 2
- `CeilingRunTest.test_the_wall_time_decides_the_verdict_line_and_exit_code_on_quiet_and_busy_hosts`: `scripts/check-run-tests.py:4180` = 900.001, `scripts/check-run-tests.py:4180` = 4, `scripts/check-run-tests.py:4181` = 900.0, `scripts/check-run-tests.py:4182` = 810.001, `scripts/check-run-tests.py:4183` = 810.0, `scripts/check-run-tests.py:4184` = 900.001, `scripts/check-run-tests.py:4185` = 900.001, `scripts/check-run-tests.py:4186` = 900.001, `scripts/check-run-tests.py:4187` = 900.0, `scripts/check-run-tests.py:4198` = 8
- `ConditionTest.test_a_condition_running_longer_than_ten_seconds_is_unknown_and_stopped`: `scripts/check-run-tests.py:4487` = 10.0
- `DefinitionValidationTest.test_each_schema_violation_names_its_json_path_and_rule`: `scripts/check-run-tests.py:338` = 2, `scripts/check-run-tests.py:405` = 2, `scripts/check-run-tests.py:424` = 2, `scripts/check-run-tests.py:430` = 49, `scripts/check-run-tests.py:434` = 300, `scripts/check-run-tests.py:434` = 599, `scripts/check-run-tests.py:436` = 2, `scripts/check-run-tests.py:438` = 2, `scripts/check-run-tests.py:441` = 65
- `ForeignSuiteProcessTest.test_a_foreign_suite_appearing_mid_run_makes_the_host_busy`: `scripts/check-run-tests.py:86` WATCHDOG_SECONDS = 120, `scripts/check-run-tests.py:4340` = 900.001
- `ForeignSuiteProcessTest.test_suite_processes_started_by_units_leave_the_host_quiet`: none in the method or its direct helpers
- `InterruptAndTimeoutTest.test_a_unit_over_its_timeout_is_stopped_and_the_next_unit_runs`: `scripts/check-run-tests.py:3530` = 2
- `InterruptAndTimeoutTest.test_sigint_and_sigterm_stop_owned_processes_and_write_the_report`: `scripts/check-run-tests.py:3049` INTERRUPT_SECONDS = 5.0, `scripts/check-run-tests.py:3477` = 130, `scripts/check-run-tests.py:3477` = 143
- `IsolationTest.test_the_hygiene_pattern_path_is_resolved_from_the_caller`: none in the method or its direct helpers
- `OwnedProcessStopTest.test_a_stop_signal_stops_the_unit_and_every_other_owned_process_in_one_wave`: `scripts/check-run-tests.py:3049` INTERRUPT_SECONDS = 5.0, `scripts/check-run-tests.py:3734` = 130
- `PreviousBaselineTest.test_a_regenerated_baseline_keeps_every_test_and_pass_unless_a_change_approves_it`: `scripts/check-run-tests.py:5908` = 2
- `ProcessOwnershipTest.test_a_leaked_child_that_ignores_term_is_killed_before_the_next_unit`: none in the method or its direct helpers
- `SequentialRunTest.test_units_run_one_at_a_time_in_test_set_order`: none in the method or its direct helpers
- `TreeMemoryTest.test_the_peak_tree_memory_sums_the_units_processes`: `scripts/check-run-tests.py:3602` = 200
- `ValidatorFocusedFlagTest.test_focused_flags_ignore_timing_and_results`: none in the method or its direct helpers
- `ValidatorTimingAndResultsTest.test_a_timings_value_other_than_one_adds_no_line`: none in the method or its direct helpers
- `ValidatorTimingAndResultsTest.test_an_unusable_results_path_writes_nothing_and_changes_nothing`: none in the method or its direct helpers
- `WriteBaselineTest.test_each_refusal_exits_2_and_writes_nothing`: `scripts/check-run-tests.py:5315` = 2, `scripts/check-run-tests.py:5712` = 2

### `capture-output`

- `CaptureRunTests.test_sweep_all_byte_values`: `scripts/check-capture-output.py:1113` = 512, `scripts/check-capture-output.py:1113` = 301, `scripts/check-capture-output.py:1123` = 1500, `scripts/check-capture-output.py:1126` = 8, `scripts/check-capture-output.py:1126` = 2, `scripts/check-capture-output.py:1128` = 3, `scripts/check-capture-output.py:1152` = 64, `scripts/check-capture-output.py:1152` = 256
- `CaptureRunTests.test_sweep_ascii_lines_on_both_streams`: `scripts/check-capture-output.py:1113` = 512, `scripts/check-capture-output.py:1113` = 301, `scripts/check-capture-output.py:1123` = 1500, `scripts/check-capture-output.py:1126` = 8, `scripts/check-capture-output.py:1126` = 2, `scripts/check-capture-output.py:1128` = 3, `scripts/check-capture-output.py:1139` = 15360, `scripts/check-capture-output.py:1140` = 2560, `scripts/check-capture-output.py:1141` = 300, `scripts/check-capture-output.py:1141` = 1024, `scripts/check-capture-output.py:1141` = 50
- `CaptureRunTests.test_sweep_empty_output`: `scripts/check-capture-output.py:1113` = 512, `scripts/check-capture-output.py:1113` = 301, `scripts/check-capture-output.py:1123` = 1500, `scripts/check-capture-output.py:1126` = 8, `scripts/check-capture-output.py:1126` = 2, `scripts/check-capture-output.py:1128` = 3
- `CaptureRunTests.test_sweep_malformed_text_and_controls`: `scripts/check-capture-output.py:1113` = 512, `scripts/check-capture-output.py:1113` = 301, `scripts/check-capture-output.py:1123` = 1500, `scripts/check-capture-output.py:1126` = 8, `scripts/check-capture-output.py:1126` = 2, `scripts/check-capture-output.py:1128` = 3, `scripts/check-capture-output.py:1155` = 40
- `CaptureRunTests.test_sweep_multibyte_text`: `scripts/check-capture-output.py:1113` = 512, `scripts/check-capture-output.py:1113` = 301, `scripts/check-capture-output.py:1123` = 1500, `scripts/check-capture-output.py:1126` = 8, `scripts/check-capture-output.py:1126` = 2, `scripts/check-capture-output.py:1128` = 3, `scripts/check-capture-output.py:1148` = 30, `scripts/check-capture-output.py:1149` = 20, `scripts/check-capture-output.py:1149` = 200
- `CaptureRunTests.test_sweep_single_long_line_without_newline`: `scripts/check-capture-output.py:1113` = 512, `scripts/check-capture-output.py:1113` = 301, `scripts/check-capture-output.py:1123` = 1500, `scripts/check-capture-output.py:1126` = 8, `scripts/check-capture-output.py:1126` = 2, `scripts/check-capture-output.py:1128` = 3, `scripts/check-capture-output.py:1145` = 20
- `DiagnosticsTests.test_records_sweep_matches_oracle_at_every_limit`: `scripts/check-capture-output.py:1113` = 512, `scripts/check-capture-output.py:1113` = 301, `scripts/check-capture-output.py:1123` = 1500, `scripts/check-capture-output.py:1126` = 8, `scripts/check-capture-output.py:1126` = 2, `scripts/check-capture-output.py:1128` = 3, `scripts/check-capture-output.py:2529` = 30, `scripts/check-capture-output.py:2532` = 300, `scripts/check-capture-output.py:2535` = 8, `scripts/check-capture-output.py:2536` = 100, `scripts/check-capture-output.py:2536` = 60, `scripts/check-capture-output.py:2538` = 60, `scripts/check-capture-output.py:2538` = 72, `scripts/check-capture-output.py:2539` = 12, `scripts/check-capture-output.py:2540` = 60, `scripts/check-capture-output.py:2542` = 1024, `scripts/check-capture-output.py:2542` = 2048, `scripts/check-capture-output.py:2542` = 4096, `scripts/check-capture-output.py:2542` = 16384
- `DrainLoopFailureTests.test_second_signal_kills_the_group_after_the_drain_loop_fails`: `scripts/check-capture-output.py:49` CASE_TIMEOUT = 120, `scripts/check-capture-output.py:50` DEFAULT_LIMIT = 8192, `scripts/check-capture-output.py:1881` = 2, `scripts/check-capture-output.py:1882` = 2, `scripts/check-capture-output.py:2166` = 2, `scripts/check-capture-output.py:2170` = 143, `scripts/check-capture-output.py:2171` = 8
- `DrainLoopFailureTests.test_timeout_is_enforced_after_the_drain_loop_fails`: `scripts/check-capture-output.py:50` DEFAULT_LIMIT = 8192, `scripts/check-capture-output.py:1881` = 2, `scripts/check-capture-output.py:1882` = 2, `scripts/check-capture-output.py:2138` = 8, `scripts/check-capture-output.py:2141` = 124, `scripts/check-capture-output.py:2142` = 6
- `EarlierCriteriaRetrievalTests.test_concurrent_worktree_references_verify_and_read_across_worktrees`: `scripts/check-capture-output.py:49` CASE_TIMEOUT = 120, `scripts/check-capture-output.py:50` DEFAULT_LIMIT = 8192, `scripts/check-capture-output.py:1043` = 2, `scripts/check-capture-output.py:1044` = 3, `scripts/check-capture-output.py:1045` = 4, `scripts/check-capture-output.py:3471` = 0.5, `scripts/check-capture-output.py:3472` = 4, `scripts/check-capture-output.py:3481` = 8
- `ReadLogTests.test_read_waits_for_a_held_log_lock`: `scripts/check-capture-output.py:49` CASE_TIMEOUT = 120, `scripts/check-capture-output.py:50` DEFAULT_LIMIT = 8192, `scripts/check-capture-output.py:949` = 600, `scripts/check-capture-output.py:950` = 400, `scripts/check-capture-output.py:2707` = 384, `scripts/check-capture-output.py:2711` = 80, `scripts/check-capture-output.py:3322` = 1.5, `scripts/check-capture-output.py:3332` = 80, `scripts/check-capture-output.py:3335` = 2
- `RetrievalMemoryTests.test_parsing_many_short_records_stays_below_memory_bound`: `scripts/check-capture-output.py:49` CASE_TIMEOUT = 120, `scripts/check-capture-output.py:1777` MIB = 1048576, `scripts/check-capture-output.py:3566` = 64, `scripts/check-capture-output.py:3566` = 1024, `scripts/check-capture-output.py:3568` = 64, `scripts/check-capture-output.py:3568` = 1024, `scripts/check-capture-output.py:3569` = 1024, `scripts/check-capture-output.py:3572` = 600, `scripts/check-capture-output.py:3578` = 64, `scripts/check-capture-output.py:3585` = 1024, `scripts/check-capture-output.py:3585` = 32
- `RetrievalTests.test_changed_missing_and_corrupt_artifacts_print_nothing`: `scripts/check-capture-output.py:50` DEFAULT_LIMIT = 8192, `scripts/check-capture-output.py:2756` = 2, `scripts/check-capture-output.py:2764` = 2
- `RetrievalTests.test_strict_manifest_schema_violations_are_corrupt`: `scripts/check-capture-output.py:50` DEFAULT_LIMIT = 8192, `scripts/check-capture-output.py:2928` = 2, `scripts/check-capture-output.py:2930` = 32, `scripts/check-capture-output.py:2932` = 1.5, `scripts/check-capture-output.py:2946` = 3000
- `RetrievalTests.test_unsafe_artifact_entries_are_missing_or_corrupt`: `scripts/check-capture-output.py:50` DEFAULT_LIMIT = 8192, `scripts/check-capture-output.py:2871` = 448, `scripts/check-capture-output.py:2885` = 416, `scripts/check-capture-output.py:2888` = 384, `scripts/check-capture-output.py:2894` = 488
- `TimeoutAndSignalTests.test_interrupt_and_hangup_signals_map_to_their_exit`: `scripts/check-capture-output.py:50` DEFAULT_LIMIT = 8192, `scripts/check-capture-output.py:949` = 600, `scripts/check-capture-output.py:950` = 400, `scripts/check-capture-output.py:1859` = 3, `scripts/check-capture-output.py:2085` = 30, `scripts/check-capture-output.py:2087` = 128
- `TimeoutAndSignalTests.test_interruption_takes_precedence_over_later_timeout`: `scripts/check-capture-output.py:50` DEFAULT_LIMIT = 8192, `scripts/check-capture-output.py:949` = 600, `scripts/check-capture-output.py:950` = 400, `scripts/check-capture-output.py:1859` = 3, `scripts/check-capture-output.py:2104` = 143, `scripts/check-capture-output.py:2105` = 2.5, `scripts/check-capture-output.py:2106` = 10, `scripts/check-capture-output.py:2107` = 3
- `TimeoutAndSignalTests.test_second_signal_kills_process_group`: `scripts/check-capture-output.py:50` DEFAULT_LIMIT = 8192, `scripts/check-capture-output.py:949` = 600, `scripts/check-capture-output.py:950` = 400, `scripts/check-capture-output.py:1859` = 3, `scripts/check-capture-output.py:2095` = 143, `scripts/check-capture-output.py:2096` = 10
- `TimeoutAndSignalTests.test_timeout_fires_on_pending_drain_after_child_exit`: `scripts/check-capture-output.py:49` CASE_TIMEOUT = 120, `scripts/check-capture-output.py:50` DEFAULT_LIMIT = 8192, `scripts/check-capture-output.py:949` = 600, `scripts/check-capture-output.py:950` = 400, `scripts/check-capture-output.py:1859` = 3, `scripts/check-capture-output.py:2035` = 30, `scripts/check-capture-output.py:2038` = 124, `scripts/check-capture-output.py:2039` = 10, `scripts/check-capture-output.py:2040` = 2
- `TimeoutAndSignalTests.test_timeout_kills_child_and_grandchild_group`: `scripts/check-capture-output.py:49` CASE_TIMEOUT = 120, `scripts/check-capture-output.py:50` DEFAULT_LIMIT = 8192, `scripts/check-capture-output.py:949` = 600, `scripts/check-capture-output.py:950` = 400, `scripts/check-capture-output.py:1859` = 3, `scripts/check-capture-output.py:2022` = 3, `scripts/check-capture-output.py:2023` = 30, `scripts/check-capture-output.py:2025` = 124, `scripts/check-capture-output.py:2026` = 10, `scripts/check-capture-output.py:2031` = 5

### Validator results of at least 10,000 ms

| Result | time_ms | Work-determining values |
|---|---:|---:|
| `test_run_log_contract_rejects_bidirectional_vocabulary_drift#1` | 11480 | no literal in `run_log_contract_smoke mutations` (`scripts/validate-contracts.sh:2800`); work is the mutation table of the run-log contract |
| `test_run_log_acceptance_harness_isolated_and_complete#1` | 50200 | `scripts/validate-contracts.sh:4735` required-check floor = 20; `:4757`, `:4770`, `:4776`, `:4784` subprocess timeout = 180 s; `:4775` injected exit = 99; `:4781` injected exit = 29 |
| `test_usage_warning_acceptance#1` | 14070 | acceptance group of 26 files and 141 tests; the validator records no per-test durations, so its literals are inventoried per test when a lever touches it |
| `test_usage_report_acceptance#1` | 28380 | acceptance group of 28 files and 175 tests; the validator records no per-test durations, so its literals are inventoried per test when a lever touches it |
| `test_usage_resolution_acceptance#1` | 11180 | acceptance group of 36 files and 243 tests; the validator records no per-test durations, so its literals are inventoried per test when a lever touches it |
| `test_native_hook_adapter_acceptance#1` | 40410 | acceptance group of 1 files and 38 tests; the validator records no per-test durations, so its literals are inventoried per test when a lever touches it |
| `test_workflow_hook_coverage_acceptance#1` | 11060 | acceptance group of 1 files and 5 tests; the validator records no per-test durations, so its literals are inventoried per test when a lever touches it |
| `test_hook_timing_acceptance#1` | 23770 | acceptance group of 1 files and 51 tests; the validator records no per-test durations, so its literals are inventoried per test when a lever touches it |
| `test_git_rails_acceptance#1` | 243200 | acceptance group of 1 files and 2336 tests; the validator records no per-test durations, so its literals are inventoried per test when a lever touches it |
| `test_user_hook_installation_acceptance#1` | 23430 | acceptance group of 1 files and 78 tests; the validator records no per-test durations, so its literals are inventoried per test when a lever touches it |
| `test_state_tool_acceptance#1` | 79670 | acceptance group of 1 files and 383 tests; the validator records no per-test durations, so its literals are inventoried per test when a lever touches it |
| `test_nested_validator_source_guard#1` | 12790 | no literal (`scripts/validate-contracts.sh:6289`); work is the source guard and its four suites |
| `test_validator_runtime_oracle#1` | 36150 | no literal (`scripts/validate-contracts.sh:6319`); work is the oracle suite |

## Skip-site inventory and test conditions

Every `skipTest`, `skipIf`, `skipUnless`, `skip` decorator and `skip:` result in the unit
sources and the files under `tests/` (fixtures excluded), with the host condition that
decides it and the number of tests it guards (generated cases counted one by one).
`scripts/test-conditions.json` defines one probe per host condition and lists every
guarded runtime identity, or the acceptance group with its count, as conditional. Sites
marked *fixed by the runner* cannot differ on a host the runner accepts (it requires Linux,
`/proc`, git, and pytest for the golden suite).

| Site | Condition | Tests guarded |
|---|---|---|
| `scripts/validate-contracts.sh:2561` | `hygiene-patterns-configured` | 1 result |
| `scripts/validate-contracts.sh:5710` | `hygiene-patterns-configured` | 1 result |
| `tests/git-rails.sh:237` | `effective-user-root` | 3 (git-rails group) |
| `tests/git-rails.sh:1197` | `effective-user-root` | 2 (git-rails group) |
| `tests/git-rails.sh:5214` | `effective-user-root` | 1 (git-rails group) |
| `tests/git-rails.sh:4685` | `temporary-path-git-word` | 70 (git-rails group) |
| `tests/git-rails.sh:5072` | `setsid-available` | 1 (git-rails group) |
| `tests/state-tool.py:1128` | `effective-user-root` | 1 (state tool group) |
| `tests/state-tool.py:4908` | `effective-user-root` | 1 (state tool group) |
| `tests/state-tool.py:6886` | `effective-user-root` | 2 (state tool group) |
| `tests/state-tool.py:6250` | non-blocking open flag — fixed by the runner (Linux) | 1 |
| `tests/usage-authority-permit.py:33` | `ed25519-verifier` | 6 (usage publication group) |
| `tests/usage-publication-run-race.py:21` | `ed25519-verifier` | 4 (usage publication group) |
| `tests/usage-publication-close-nonblocking.py:17` | `ed25519-verifier` | 2 (usage publication group) |
| `tests/usage-publication-late-import.py:25` | `ed25519-verifier` | 8 (usage publication group) |
| `tests/usage-analyze-cli-evidence.py:132` | `ed25519-verifier` | 1 (usage report group) |
| `tests/usage-legacy-recovery.py:119` | jq on PATH — not run by the test set (focused validator flag only) | 1 |
| `tests/usage-legacy-recovery.py:298` | `os.fork` — not run by the test set (focused validator flag only) | 1 |
| `tests/validator-runtime-characterization.py:207` | a UTF-8 locale — runs inside one validator result without inner counts, so a skip cannot change coverage | 1 |
| `tests/validator-runtime-characterization.py:274` | `code` — fixture text | 0 |
| `tests/golden-runs.py:56` | pytest importable — fixed by the runner (required for the unit) | 120 decorated tests |
| `tests/golden-runs.py:11387` | `unshare-user-network-namespace` | 1 |
| `tests/golden-runs.py:11391` | `unshare-user-network-namespace` | 1 (same test) |
| `scripts/check-repo-set.py:225` | git on PATH — fixed by the runner | 30 |
| `scripts/check-lint-instructions.py:713` | `temporary-filesystem-case-insensitive` | 1 |
| `scripts/check-context-pack.py:808` | `effective-user-root` | 1 |
| `scripts/check-context-pack.py:997` | `effective-user-root` (and Linux, fixed by the runner) | 1 |
| `scripts/check-context-pack.py:1010` | `search-only-directory-semantics` | 1 |
| `scripts/check-context-pack.py:1017` | `search-only-directory-semantics` | 1 (same test) |
| `scripts/check-capture-output.py:1465` | `effective-user-root` | 1 |
| `scripts/check-capture-output.py:1680` | Linux — fixed by the runner | 1 |
| `scripts/check-capture-output.py:1722` | `/proc/self/fd` — fixed by the runner | 1 |
| `scripts/check-capture-output.py:2192` | `code` — fixture program text | 0 |
| `scripts/check-capture-output.py:2544` | Linux — fixed by the runner | 1 |
| `scripts/check-capture-output.py:3046` | `unnamed-temporary-files` | 1 |
| `scripts/check-capture-output.py:3053` | unnamed-file open flag defined — fixed by the runner (Linux) | 1 |
| `scripts/check-capture-output.py:3066` | unnamed-file open flag defined — fixed by the runner (Linux) | 1 |
| `scripts/check-capture-output.py:3077` | unnamed-file open flag defined — fixed by the runner (Linux) | 1 |
| `scripts/check-capture-output.py:3090` | unnamed-file open flag defined — fixed by the runner (Linux) | 1 |
| `scripts/check-capture-output.py:3548` | Linux — fixed by the runner | 1 |
| `scripts/check-capture-output.py:3563` | Linux — fixed by the runner | 1 |
| `scripts/check-audit-instructions.py:146` | git on PATH — fixed by the runner | every test that builds a git fixture (25 call it directly) |
| `scripts/check-audit-instructions.py:688` | git on PATH — fixed by the runner | 4 |
| `scripts/check-audit-instructions.py:811` | `effective-user-root` | 3 |
| `scripts/check-audit-instructions.py:867` | git on PATH — fixed by the runner | 1 |
| `scripts/check-audit-instructions.py:3331` | `locale-c-utf8`, `locale-en-us-utf8` | 1 |
| `scripts/check-audit-instructions.py:3961` | `effective-user-root` | 1 |
| `scripts/check-audit-instructions.py:4828` | `locale-c-utf8`, `locale-en-us-utf8` | 1 |
| `scripts/check-audit-instructions.py:4944` | `effective-user-root` | 1 |
| `scripts/check-audit-instructions.py:5417` | git on PATH — fixed by the runner | 16 (callers of the version helper) |
| `scripts/check-audit-instructions.py:5419` | `git-2-41-or-later` (14), `git-2-45-or-later` (2) | 16 |
| `scripts/check-audit-instructions.py:5644` | git on PATH — fixed by the runner | 1 |
| `scripts/check-audit-instructions.py:6096` | `effective-user-root` | 1 |
| `scripts/check-audit-instructions.py:6139` | `effective-user-root` | 1 |
| `scripts/check-audit-instructions.py:6439` | `dev-null-character-device` | 1 |
| `scripts/check-audit-instructions.py:6583` | git on PATH — fixed by the runner | 1 |
| `scripts/check-audit-instructions.py:6673` | git on PATH — fixed by the runner | 2 |
| `scripts/check-audit-instructions.py:6675` | `git-before-2-41` (1), `git-before-2-31` (1) | 2 |
| `scripts/check-audit-instructions.py:6685` | git on PATH — fixed by the runner | 3 |
| `scripts/check-audit-instructions.py:6729` | `git-overlong-attribute-filter` | 1 |
| `scripts/check-audit-instructions.py:6749` | git on PATH — fixed by the runner | 1 |
| `scripts/check-audit-instructions.py:7186` | `dev-full-present` | 1 |
| `scripts/check-run-tests.py (15 sites: 878, 1673, 4570, 4577, 4586, 4626, 4720, 5040, 5383, 5616, 5802, 5830, 5916, 6114, 6295)` | `code` — fixture program text written into temporary fixture checkouts | 0 |
| `scripts/validate-contracts.sh:692` | not a site — renders `skip:` results | — |

The five skips in the baseline are the two hygiene results (no pattern file is configured
on this host) and the three audit residual tests that run only on an older git; the
usage groups' 21 inner skips are the Ed25519 authority tests (the verifier is not
installed in either environment).

`scripts/test-conditions.json`: 18 condition definitions and 47 conditional entries (identity entries count one test each; group entries carry the group's guarded count).

## Budget

Default jobs on this host is 8 (usable CPUs). The first plan assumed ideal processor sharing on
5 effective cores and predicted 586 s (CPython 3.12.16) and 593 s (3.14); the first full
parallel run took 955 s (below), so the plan is now calibrated on measured contention. The
prediction (`derivation/budget.py`, inputs in `budget-plan.json`, result in `budget.json`)
simulates the scheduler with each unit's contended wall: its sequential wall under the
interpreter, multiplied by its slowdown in the full CPython 3.12.16 parallel run (contended
wall ÷ sequential wall: 0.95 to 2.88 for the single-process units, median 1.91; 1.73 to 3.50
for the validator's groups). No further processor sharing is applied, since the slowdown
already contains it. A free slot starts the admissible waiting item with
the largest `expected_seconds`; the validator holds 4 slots and runs its prefix, then its
acceptance groups (git-rails and the state tool first, then the others in registration
order) on its slots, then its tail, each part with its own measured slowdown; the golden
suite's four shards take their measured contended walls (scaled to CPython 3.14 by the
ratio of the sequential walls); an exclusive unit starts only when nothing runs and runs
alone; a unit starts only while the running units' memory stays within 80 % of available
memory. The capture helper suite now runs beside other units, and its contended wall is
taken from its slowest run beside one busy loop per usable CPU (below), a harsher load
than the full run's. Because the slowdowns come from one run, every scenario is also
shown with all contended walls 10 % longer. Only the CPython 3.12.16 validator output is
kept, so the 3.14 validator time outside its groups is split into prefix and tail in the
3.12.16 proportion.

| Unit | Planned wall 3.12.16 s | Planned wall 3.14 s | Planned start 3.12.16 s | Slots | Shards | Exclusive | memory_mib MiB | expected_seconds s |
|---|---:|---:|---:|---:|---:|---|---:|---:|
| `contract-validator` | 735.6 | 728.0 | 0.0 | 4 | 1 | no | 576 | 669 |
| `golden-runs` | 371.7 | 395.0 | 0.0 | 1 | 4 | no | 384 | 372 |
| `context-tiering` | 103.9 | 101.8 | 581.3 | 1 | 1 | no | 192 | 104 |
| `lint-instructions-suite` | 153.3 | 157.5 | 574.2 | 1 | 1 | no | 192 | 154 |
| `context-pack` | 48.3 | 46.8 | 709.1 | 1 | 1 | no | 384 | 49 |
| `controller-step` | 159.5\* | 149.5\* | 464.0\* | 1 | 1 | no | 192 | 190 |
| `inventory-amendment` | 150.6 | 146.4 | 578.3 | 1 | 1 | no | 192 | 151 |
| `knowledge-inventory` | 8.4\* | 6.2\* | 709.2\* | 1 | 1 | no | 96 | 9 |
| `repo-set` | 3.9\* | 3.3\* | 712.4\* | 1 | 1 | no | 96 | 4 |
| `audit-instructions-suite` | 301.8 | 319.8 | 276.5 | 1 | 1 | no | 288 | 302 |
| `deploy-skills` | 22.4 | 23.0 | 728.9 | 1 | 1 | no | 192 | 23 |
| `finalization-coordinator` | 101.6 | 106.3 | 685.2 | 1 | 1 | no | 96 | 102 |
| `finalization-safety` | 18.1\* | 17.4\* | 691.1\* | 1 | 1 | no | 192 | 19 |
| `finalization-workflow` | 166.4\* | 159.3\* | 420.9\* | 1 | 1 | no | 192 | 167 |
| `spec-draft-contract` | 0.1\* | 0.1\* | 716.3\* | 1 | 1 | no | 96 | 1 |
| `lint-instructions` | 18.0 | 18.2 | 735.6 | 1 | 1 | no | 96 | 18 |
| `measure-context` | 0.4 | 0.4 | 735.8 | 1 | 1 | no | 96 | 1 |
| `run-tests-suite` | 342.5 | 348.0 | 177.0 | 1 | 1 | no | 576 | 343 |
| `capture-output` | 227.5\* | 237.0\* | 236.5\* | 1 | 1 | no | 576 | 237 |

Values marked \* are the second full parallel measurement's walls and 3.12.16 start (below):
there the measured wall differed from the plan by more than 20 % under at least one
interpreter. The other rows keep the plan. `memory_mib` and `expected_seconds` are the values
in `scripts/test-set.json` after that measurement; `budget-plan.json` and `budget.json` keep
the plan's inputs and prediction as they stood before it.

Predicted makespan at default jobs, the measured run first and then one lever added per row
(the last row is the plan):

| Scenario | 3.12.16 s | 3.14 s | 3.12.16, slowdowns +10 % s | 3.14, slowdowns +10 % s | 3.12.16 at 2700 MiB s | 3.14 at 2700 MiB s |
|---|---:|---:|---:|---:|---:|---:|
| as measured | 952.1 | 958.1 | 1047.3 | 1053.9 | 952.1 | 958.1 |
| start-first groups | 890.4 | 891.0 | 979.4 | 980.2 | 890.4 | 891.0 |
| start-first groups, capture helper shared | 772.3 | 804.1 | 849.6 | 884.5 | 772.3 | 804.1 |
| start-first groups, capture helper shared, recalibrated expected_seconds | 786.8 | 821.8 | 865.5 | 903.9 | 777.3 | 810.7 |

The model reproduces the measured run within 3 s (952.1 s against 955.0 s). The plan
predicts 786.8 s and 821.8 s: within the 900 s ceiling but above the 720 s planning target,
and for CPython 3.14 above the 810 s warning; with every contended wall 10 % longer the 3.14
prediction reaches 903.9 s. Starting git-rails first ends the validator at about 736 s
instead of 800 s (prefix 157.8 s, git-rails 502.8 s, tail 75.0 s), and running the capture
helper suite beside the others removes its 155 s at the end. What remains is the validator
itself and the other units' work on the four slots the validator leaves free: their
contended walls add up to about 3080 s, more than four slots finish in the validator's
736 s, so the last of them end after it. The validator holds its four slots also during its
single-process prefix and tail (233 s with three slots idle). Recalibrating
`expected_seconds` changes the start order and costs 14 to 18 s in this model against the
old values, within the model's error; the values follow the measured-wall rule. Memory
admission does not bind; with 2700 MiB available it delays a few small units and the
prediction falls by about 10 s.

`memory_mib` is the larger interpreter's peak rounded up to a multiple of 64 MiB plus 50 %,
and `expected_seconds` the larger measured wall rounded up. The validator's memory value comes
from its four-slot peak (below). Where the full parallel run's wall differs from a unit's
`expected_seconds` by more than 20 %, `expected_seconds` is that contended wall rounded up
(14 units; the validator's 798.2 s is 19 % above its 669 s and stays), the capture helper
suite's is its slowest loaded run rounded up (331 s), and `timeout_seconds` is raised to twice
`expected_seconds` where it was lower (audit instructions suite 604 s, runner suite 686 s,
capture helper suite 662 s). The golden suite's memory value is now measured where it runs:
its largest shard peak was 169.5 MiB in the first parallel run, which gave the same 288 MiB.
The capture helper suite's largest loaded peak, 359.0 MiB, gives its existing 576 MiB. The
second parallel measurement then changed seven values by the same rules (below).

### Four-slot validator measurement

Measured on 2026-12-04 at revision `69c8568c55b3fd78b75882d81e88d72f7ec01179` on the same host,
alone, with CPython 3.12.16 (`run-tests.sh --only contract-validator --jobs 4`; the validator
received `ORCHESTRAIL_TEST_JOBS=4` and ran its 37 acceptance groups four at a time):

| Run | Wall s | User s | System s | peak_tree_rss_mib MiB |
|---|---:|---:|---:|---:|
| Four slots, 3.12.16 | 459.0 | 533.5 | 180.5 | 332.8 |
| One slot, 3.12.16 (profile above) | 666.9 | 484.4 | 189.5 | 233.9 |

The four-slot wall is 4 % below the first plan's 478.3 s, so `expected_seconds` and that
prediction stood. The peak is 42 % above the sequential one, so `memory_mib` becomes
576 MiB (the peak rounded up to 384 MiB, plus 50 %) in this table and in `scripts/test-set.json`; the
3.14 four-slot peak was not measured. Memory admission still does not bind with the validator
running: any admissible set of eight slots that includes it holds at most 2016 MiB, within 80 % of
2700 MiB (2160 MiB). The host was not quiet (5509 MiB available, below the 6144 MiB
threshold; load 1.5; no other suite process). A sequential run of the same revision
(`ORCHESTRAIL_TEST_JOBS=1`, 637.6 s) printed the same output apart from `time_ms` lines and
wrote a byte-identical results file; both runs match the coverage baseline (897 of 897
identities, 37 of 37 groups, no group with fewer inner tests run or more skipped;
`test_workflow_instruction_contracts` prints nothing when it passes and has no inner counts, as
in the baseline).

### First full parallel measurement

Measured on 2026-12-04 at revision `be7bf35286a8dd779284e35efef65682851686dc` on the same host
with CPython 3.12.16 at the default 8 jobs, after every `__pycache__` directory had been removed
(cold start) and with no other suite running:
`/usr/bin/time -v bash scripts/run-tests.sh --report-dir <run directory>` with
`MISE_PYTHON_VERSION=3.12.16` and `ORCHESTRAIL_TEST_PYTHON` naming the 3.12.16 virtual
environment's interpreter. The host was not quiet (4278 MiB available at the start, below the
6144 MiB threshold; load 0.72). The report is `report-parallel-3.12.16.json` (original sha256
`11b5cb1aced2ccf9…`; the virtual environment and run directory prefix replaced by
`<scratchpad>`), the validator's output `validator-parallel-3.12.16.stdout` and the complete
`/usr/bin/time -v` output `time-parallel-3.12.16.txt`. Captured output:
`OUTPUT a7f3d172bc01e5240afdaed064918ac8 | sha256:c7192321a6220d70de940af0c1c486be77812c36792841681b5f407c24dedf5b | exit:0 | capture:complete`.

The run took 955.011 s (time -v 15:56.87; user 3302.79 s, system 1019.09 s, 451 % CPU), above
the 900 s ceiling; the verdict was `exceeded-busy` because the host was not quiet, so the
runner exited 0. All 19 units passed, the coverage comparison with the baseline found no
violation, and the runner stopped no leaked process.

| Unit | Start s | Wall s | Sequential wall s | Slowdown |
|---|---:|---:|---:|---:|
| `golden-runs` (4 shards) | 2.0 | 371.6 | 644.5 (unsharded) | 0.58 |
| `contract-validator` (4 slots) | 2.1 | 798.2 | 666.9 (1 slot) | 1.20 |
| `audit-instructions-suite` | 179.0 | 301.7 | 135.3 | 2.23 |
| `run-tests-suite` | 262.5 | 342.5 | 118.8 | 2.88 |
| `finalization-workflow` | 278.5 | 209.6 | 93.2 | 2.25 |
| `controller-step` | 373.7 | 189.7 | 87.3 | 2.17 |
| `lint-instructions-suite` | 480.7 | 153.3 | 80.3 | 1.91 |
| `inventory-amendment` | 488.1 | 150.7 | 76.1 | 1.98 |
| `finalization-coordinator` | 563.4 | 101.5 | 52.9 | 1.92 |
| `context-tiering` | 605.1 | 104.0 | 54.3 | 1.92 |
| `context-pack` | 634.0 | 48.2 | 23.7 | 2.04 |
| `finalization-safety` | 638.8 | 23.7 | 13.1 | 1.81 |
| `deploy-skills` | 662.5 | 22.4 | 11.5 | 1.94 |
| `lint-instructions` | 664.9 | 18.0 | 10.8 | 1.66 |
| `knowledge-inventory` | 682.3 | 8.4 | 8.9 | 0.95 |
| `repo-set` | 682.9 | 4.0 | 2.2 | 1.78 |
| `spec-draft-contract` | 684.9 | 0.1 | 0.1 | 1.33 |
| `measure-context` | 685.0 | 0.4 | 0.2 | 1.52 |
| `capture-output` (exclusive) | 800.2 | 154.8 | 107.7 | 1.44 |

The critical path was the validator (798.2 s from 2.1 s) followed by the exclusive capture
helper suite, which started at 800.2 s, when every other unit had ended, and ran alone for
154.8 s (43 % above its sequential wall although nothing else ran). Inside the validator the
prefix took 157.8 s, the acceptance groups about 565 s and the tail 75.0 s; git-rails, the
largest group, took 502.8 s (243.2 s alone); registered 35th of the 37 groups, it
started only after the 34 groups before it had started, and ended last. The group times sum to 1065.8 s against 496.7 s in the
sequential run (2.1 times), and the units' processor time to 4228 s against 2365 s (+79 %):
the host's four cores are saturated, so every unit runs about twice as long as alone. The
first plan's ideal sharing on 5 cores predicted 586 s; the measurement contradicts it by more
than 20 % for 18 of 19 units, so the plan above replaces it. Two levers came out of this run:
the validator starts git-rails and the state tool first among its groups, and the capture
helper suite runs beside other units after the loaded runs below.

### Capture helper suite under load

The capture helper suite started exclusive because its runbook entry says to run it alone
and it asserts real elapsed times. To run it beside other units it had to pass ten
consecutive runs while one CPU-bound process per usable CPU ran. On 2026-12-04, at revision
`ccf5d75bbe109f19d4caa367d052bde9076d059b` with CPython 3.14.4 (`ORCHESTRAIL_TEST_PYTHON` naming
the 3.14 virtual environment's interpreter), a driver started eight busy loops
(`bash -c 'while :; do :; done'`, one per usable CPU), then ran
`bash scripts/run-tests.sh --only capture-output --report-dir <run directory>` ten times in a
row through the capture helper, with no retry and no other suite on the host, and stopped
every busy loop on exit; afterwards no busy loop process remained. The same rows, with the
revision, interpreter and failure counts, are in `capture-output-loaded-runs.tsv`.

| Run | Started (UTC) | Load at start | Available MiB | Unit wall s | User s | System s | Peak MiB | Tests ran | Result | Captured output |
|---|---|---:|---:|---:|---:|---:|---:|---:|---|---|
| 1 | 10:39:53 | 0.41 | 4256 | 312.4 | 382.6 | 75.4 | 358.0 | 187 | pass | `OUTPUT 7fb0851c81198a1e43d49cb87e15ddd9 \| sha256:e7706166a61a30071db67a983042f5fa0869a5fea36c29e37c5bc03f9d5b8742 \| exit:0 \| capture:complete` |
| 2 | 10:45:10 | 10.68 | 4213 | 325.6 | 404.0 | 79.2 | 289.6 | 187 | pass | `OUTPUT d90fe69e0ba7e6958e35da9284d32ab0 \| sha256:64b79d0fcaaa35720ba1dd440c73b2347dfc84d82987f224131643937efc725e \| exit:0 \| capture:complete` |
| 3 | 10:50:39 | 11.27 | 4162 | 326.9 | 407.0 | 80.1 | 273.4 | 187 | pass | `OUTPUT 3121837d2819576e6f5436acc7777472 \| sha256:36ce600fc20663b7523788c94efb98dbf96b1ed1a8af4644d8afe04a1aca6ec4 \| exit:0 \| capture:complete` |
| 4 | 10:56:11 | 10.94 | 4150 | 326.4 | 408.1 | 80.4 | 358.9 | 187 | pass | `OUTPUT 2458ca91ad69b1a8a88f6ea0db8155d2 \| sha256:fedd69f37c8d0ac4c085ab8df2bb3e058b0f5efd8a775b036090de5947055e68 \| exit:0 \| capture:complete` |
| 5 | 11:01:42 | 10.29 | 4149 | 329.3 | 409.5 | 80.7 | 359.0 | 187 | pass | `OUTPUT 32ed435900d465b82a12c2aab8bc9c78 \| sha256:1026c71e0e7114b25ec1074c9254a8ca2bfda78dd17220cf64757234c86cc905 \| exit:0 \| capture:complete` |
| 6 | 11:07:15 | 10.98 | 4499 | 328.4 | 410.2 | 80.5 | 322.2 | 187 | pass | `OUTPUT 1b173967a2c4955805546fc559723b6b \| sha256:3f759de9f7eff27b1c810983a5c872832d50bf152bcb0629199bc963783bc4b0 \| exit:0 \| capture:complete` |
| 7 | 11:12:48 | 12.05 | 4500 | 329.0 | 410.7 | 79.9 | 357.4 | 187 | pass | `OUTPUT 3ed522fbd62493d754ca62cacb70f4e6 \| sha256:08bc6857ce549703c11fc07082d5f2e9d59f16cb65d7875f786d13a81216b5e6 \| exit:0 \| capture:complete` |
| 8 | 11:18:21 | 10.94 | 4372 | 330.1 | 410.4 | 80.9 | 358.6 | 187 | pass | `OUTPUT 6e27307b6060c06ef4c0455b137660c0 \| sha256:f5359c5ced123eef5b18dea85b4311a3353c9888bc4e27802e3c8f76353a51a6 \| exit:0 \| capture:complete` |
| 9 | 11:23:56 | 10.75 | 4439 | 330.4 | 410.4 | 80.6 | 356.2 | 187 | pass | `OUTPUT 4706853dd5880e6b81b8d2b637b84e04 \| sha256:f205b5c9aea491840fb821be309814836cf38e8c99759cce1dc49ba91e9ab8b6 \| exit:0 \| capture:complete` |
| 10 | 11:29:30 | 11.09 | 4557 | 329.2 | 410.0 | 80.9 | 357.8 | 187 | pass | `OUTPUT 2987e6a2a11376a5ef7a8f4205ac2c64 \| sha256:b8488ae53f347865c17d404f3803f63daf14eaaacf1e14e04966a0116850c37d \| exit:0 \| capture:complete` |

All ten runs passed (187 tests ran, none skipped, failed or errored; the runner stopped no
leaked process), so the suite is no longer exclusive. Its unit walls were 312.4 to 330.4 s
(mean 326.8 s) against 113.4 s alone under CPython 3.14 (2.9 times), harsher than the full
parallel run, where the four cores carried about 4.4 busy processes on average. The load at
the start of run 1 is low because the busy loops had just started and the one-minute load
average lags; it was 10.3 to 12.1 at the later starts. The host was not quiet (4149 to
4557 MiB available). No shared resource was found: every lock, store and home directory the
suite uses lives in its own temporary fixture tree (see the resource inventory), so it gets
no resource token. Its elapsed-time assertions held under this load; its `expected_seconds`
was set to its slowest loaded run rounded up (331 s) and its `timeout_seconds` to twice that
(662 s); the second parallel measurement lowered `expected_seconds` to 237 s.

### Second full parallel measurement

Measured on 2026-12-04 at revision `b00a4369dc835703f182594d1beae73433a56fec`, which carries the
start-first acceptance groups and the shared capture helper suite, on the same host at the
default 8 jobs. Each run started after every `__pycache__` directory had been removed (cold
start), alone, with no other suite on the host, and used the first parallel run's invocation:
`/usr/bin/time -v bash scripts/run-tests.sh --report-dir <run directory>` through the capture
helper. The CPython 3.12.16 run set `MISE_PYTHON_VERSION=3.12.16` and `ORCHESTRAIL_TEST_PYTHON`
to the 3.12.16 virtual environment's interpreter; the CPython 3.14 run left
`MISE_PYTHON_VERSION` unset and set `ORCHESTRAIL_TEST_PYTHON` to the 3.14 virtual environment's
interpreter, as in the baseline's 3.14 report. The 3.14 run started once the one-minute load
average was below 1.0. Neither host state was quiet (available memory below 6144 MiB).

| Interpreter | Started (UTC) | Load at start | Available MiB | Runner wall s | time -v elapsed | time -v user s | time -v system s | CPU | Verdict | Exit | Original report sha256 | Captured output |
|---|---|---:|---:|---:|---|---:|---:|---:|---|---|---|---|
| 3.12.16 | 2026-12-04T11:45:16Z | 0.67 | 4504 | 760.853 | 12:42.22 | 3070.31 | 885.78 | 519 % | `within` | 0 | `0692d02fcaff2558…` | `OUTPUT 074e91234ef422082383c14b9de94527 \| sha256:04c94a7277ef1e0b49eb3f120fd89de9be4c1ce7d5073e1b0bbbcdbee36e0290 \| exit:0 \| capture:complete` |
| 3.14 | 2026-12-04T11:59:45Z | 0.93 | 4689 | 732.699 | 12:14.09 | 3121.37 | 891.19 | 546 % | `within` | 0 | `7e83fb9f5af640eb…` | `OUTPUT 9e2483616e3f348f5c85fd4d368a6a6f \| sha256:147288ba7513954783e4b75f0888e9aa62ae2d844d03cee9a10c36d57490f6d8 \| exit:0 \| capture:complete` |

Both runs finished within the 900 s ceiling and below the 810 s warning. All 19 units passed
in both, the coverage comparison with the baseline found no violation and no relaxed
condition, the validator printed no failed result, and the runner stopped no leaked process.
The reports are `report-parallel-2-3.12.16.json` and `report-parallel-2-3.14.json` (virtual
environment and run directory prefix replaced by `<scratchpad>`), the validator outputs
`validator-parallel-2-3.12.16.stdout` and `validator-parallel-2-3.14.stdout`, and the complete
`/usr/bin/time -v` outputs `time-parallel-2-3.12.16.txt` and `time-parallel-2-3.14.txt`.

| Unit | Start 3.12.16 s | Wall 3.12.16 s | Start 3.14 s | Wall 3.14 s |
|---|---:|---:|---:|---:|
| `contract-validator` | 1.0 | 759.8 | 1.0 | 731.7 |
| `golden-runs` (4 shards) | 1.0 | 419.9 | 1.0 | 440.9 |
| `run-tests-suite` | 160.7 | 392.1 | 166.9 | 391.4 |
| `capture-output` | 236.5 | 227.5 | 249.8 | 237.0 |
| `audit-instructions-suite` | 254.5 | 305.3 | 276.3 | 308.1 |
| `finalization-workflow` | 420.9 | 166.4 | 441.9 | 159.3 |
| `controller-step` | 464.0 | 159.5 | 486.8 | 149.5 |
| `lint-instructions-suite` | 552.8 | 139.5 | 558.3 | 126.8 |
| `inventory-amendment` | 559.8 | 131.4 | 584.4 | 119.9 |
| `context-tiering` | 587.3 | 95.8 | 601.2 | 89.5 |
| `finalization-coordinator` | 623.5 | 83.3 | 636.3 | 89.5 |
| `context-pack` | 683.2 | 39.5 | 685.2 | 40.0 |
| `finalization-safety` | 691.1 | 18.1 | 690.7 | 17.4 |
| `deploy-skills` | 692.3 | 20.0 | 704.3 | 20.7 |
| `lint-instructions` | 706.8 | 15.6 | 708.1 | 16.6 |
| `knowledge-inventory` | 709.2 | 8.4 | 724.7 | 6.2 |
| `repo-set` | 712.4 | 3.9 | 725.0 | 3.3 |
| `spec-draft-contract` | 716.3 | 0.1 | 725.2 | 0.1 |
| `measure-context` | 716.4 | 0.4 | 725.3 | 0.4 |

The validator was the critical path in both runs and every other unit had ended before it
(the last at 722.7 s and 730.9 s). Its prefix took 131.1 s and 145.2 s; git-rails then started
first among the groups, at 132.2 s and 146.2 s from the run's start (estimated from its group
log's modification time less its time), ran 565.2 s and 511.9 s (2336 inner tests, none
skipped; it passed without a retry), and ended at 697.4 s and 658.1 s; the state tool started
beside it and took 232.6 s and 243.7 s; the tail took 63.3 s and 74.4 s. The other 36 groups
finished on the remaining three validator slots by 398.9 s and 428.4 s, long before git-rails. The capture helper suite
started when the second golden shard ended, at 236.5 s and 249.8 s, ran beside the validator
and three other units for 227.5 s and 237.0 s (28 to 31 % below its slowest loaded run) and ended at 464.0 s and 486.8 s, about 300 s before the validator. The golden
suite's shards took 159.7 to 419.9 s and 165.9 to 440.9 s.

Peaks: the validator's whole tree reached 297.8 MiB under CPython 3.12.16 and 344.8 MiB under
3.14 at four slots in a full run (the 3.14 four-slot peak had not been measured before); both
give the existing 576 MiB. The golden suite's largest shard peak was 194.2 MiB under 3.14,
the context pack suite's peak 226.0 MiB and the audit instructions suite's 130.3 MiB, so their
`memory_mib` become 384, 384 and 288 MiB by the rule; every other unit's peak gives its
existing value. Memory admission still does not bind at the measured availability: the
largest admissible set of eight slots now holds 2496 MiB, within 80 % of 4504 MiB.

Against the plan (786.8 s and 821.8 s) the runs took 3 % and 11 % less. The plan assumed the
other units' work would end after the validator; it ended before it, because most of those units ran
8 to 26 % faster than their slowdowns from the first run predicted (the golden shards and the
runner suite ran 12 to 14 % slower) and the capture helper suite ran 27 % and 28 % below the
loaded wall the plan used. Seven units' walls differ from the
plan by more than 20 % under at least one interpreter; their rows above now hold the measured
walls. `expected_seconds` follows the larger measured wall where it differed from the
previous value by more than 20 %: the capture helper suite 237 s, the finalization workflow
suite 167 s, the finalization safety suite 19 s and the repository set suite 4 s (timeouts
stay, all at least twice the new values). The validator (760 s against 669 s, +14 %) and the
golden suite (441 s against 372 s, +19 %) stay.

### Planned levers

Used by the prediction, none needing the owner's approval:

- Unit-level parallelism at the default 8 jobs.
- Contract validator acceptance groups run four at a time.
- The golden suite in four shards.
- The validator starts git-rails, then the state tool, before its other acceptance groups
  (added after the first parallel measurement).
- The capture helper suite runs beside other units (added after its ten loaded runs).

Held in reserve for margin (also without owner approval), to be planned when a later
measurement contradicts this table by more than 20 %:

- Injected clocks with a retained real-time test for the git-rails waits (git-rails alone
  sets the validator's length: 502.8 s of its 736 s planned).
- Shared read-only fixture setup in the inventory amendment suite (4 tests, about 75 s).
- Single-pass replacements for any of the slow validator results above that start one
  process per scanned line or file (to be confirmed per result before planning).
- Isolating the golden suite's candidate write from the checkout before sharding relies on it.

## Proposed parallel classification of acceptance groups

From the resource inventory, no acceptance group writes a tracked file, uses a fixed port,
holds a lock outside its own temporary tree or uses the caller's home for writes. All 37
groups are proposed as able to run concurrently with each other:

`test_usage_warning_acceptance`, `test_usage_report_acceptance`, `test_usage_resolution_acceptance`, `test_usage_publication_acceptance`, `test_usage_contract_export_acceptance`, `test_usage_current_snapshot_acceptance`, `test_usage_projection_acceptance`, `test_usage_receipt_acceptance`, `test_usage_analysis_corpus_acceptance`, `test_usage_warning_policy_acceptance`, `test_usage_pricing_scenario_acceptance`, `test_usage_price_snapshot_acceptance`, `test_usage_diagnostic_registry_acceptance`, `test_usage_diagnostic_acceptance`, `test_usage_segment_acceptance`, `test_usage_attribution_acceptance`, `test_usage_inventory_acceptance`, `test_usage_bounded_source_reads_acceptance`, `test_usage_source_normalization_acceptance`, `test_usage_selection_acceptance`, `test_usage_source_profiles_acceptance`, `test_usage_entity_acceptance`, `test_usage_envelope_acceptance`, `test_usage_schema_acceptance`, `test_usage_canonical_acceptance`, `test_model_catalog_acceptance`, `test_model_selection_acceptance`, `test_model_plan_acceptance`, `test_workflow_instruction_contracts`, `test_model_workflow_acceptance`, `test_hook_shell_quality_acceptance`, `test_native_hook_adapter_acceptance`, `test_workflow_hook_coverage_acceptance`, `test_hook_timing_acceptance`, `test_git_rails_acceptance`, `test_user_hook_installation_acceptance`, `test_state_tool_acceptance`.

Groups with real-time waits or assertions (git-rails, the state tool, the model workflow
fixtures and the usage publication fixtures) are the ones to watch for contention when the
concurrent validator is first measured; a group that fails under contention leaves the
parallel table rather than gaining a retry.

Added on 2026-12-25: `test_codegraph_navigation_acceptance`, registered after this record. Its
fixtures use temporary directories with their own home, configuration, cache and state roots,
reject socket access, and already run beside other units in `scripts/test-set.json`. All 53
tests passed on a 10-core macOS host during other test runs (load average 161 when they
ended). Running alone, the group added 59 s after every other group.

## Decision point

The first plan predicted at most 720 s under each reference interpreter using only
parallelism, sharding and validator group concurrency. The first parallel measurement took
955 s, above the 900 s ceiling, and the optimization continued with the reserve levers
(starting git-rails first, running the capture helper suite beside other units) and this
recalibrated plan. The plan predicts 786.8 s (CPython 3.12.16) and 821.8 s (3.14): within the
ceiling, above the 720 s target. The second full parallel measurement, on the revision that
carries these levers, took 760.9 s (CPython 3.12.16) and 732.7 s (3.14): within the 900 s
ceiling and below the 810 s warning, so the test set meets the ceiling without an owner
decision. The remaining margin is set by the git-rails acceptance group (512 to 565 s of the
validator's 732 to 760 s); the reserve levers above stay available. No test was removed,
skipped or reduced.

## Coverage baseline

`scripts/test-coverage-baseline.json` was written by `run-tests.sh --write-baseline` from the
CPython 3.12.16 report of revision `8d9b7d8ee0191aad5a8b1a5da4783c030c4e98c8` (sequential, full, every unit passed, every
condition true or false). It holds 19 units, 2884 runtime records (2879 pass, 5 skip),
37 validator groups, 3826 static identities equal to `run-tests.sh --static-inventory` of that
revision, the 18 condition values and no approved changes. `run-tests.sh --compare-coverage`
against it exits 0 for both reports.
