# Contract validator results file, group logs and timing — before and after

Date: 2026-12-03. Interpreter: CPython 3.12.16 (`MISE_PYTHON_VERSION=3.12.16`). Each run
was the only test suite running on the host.

## What changed

A default contract validator run can now report on itself when a test runner asks for it.
Focused flags exit before this code and ignore both variables.

- `ORCHESTRAIL_TEST_TIMINGS=1` prints `  time_ms=<integer>` after each result block: the
  milliseconds since the previous result, or since the version warning for the first,
  read from `/proc/uptime` without a DEBUG trap. Any other value prints nothing.
- `ORCHESTRAIL_TEST_RESULTS=<file>` appends one NUL-terminated `<PASS|FAIL|SKIP><TAB>
  <description>` record per result. It also keeps each acceptance group's complete
  output, including output the group's wrapper discards, in `<file>.groups/<NN>.log`,
  indexed by `<file>.groups/index.tsv`. A path that is not a writable regular file (a
  directory, a missing parent directory, an empty value or a device) writes nothing and
  changes nothing.

Neither variable changes stdout (apart from the timing lines), stderr, any result or the
exit status. The changed acceptance group wrappers are recorded in the validator's
inventory amendment.

## Runs

| Run | Tree | Variables | Outcome | Output reference |
|---|---|---|---|---|
| Before | parent revision `04b28bf` | none | 895 passed, 0 failed, 2 skipped; exit 0 | `OUTPUT 15a1e36c3b10038f0f36032bc5e4614f \| sha256:cf726ece3bf236dcc83decfccbd774ae556f8aa53855883125d31d0d21b120bc \| exit:0 \| capture:complete` |
| After | this change | `ORCHESTRAIL_TEST_TIMINGS=1`, `ORCHESTRAIL_TEST_RESULTS` set | 895 passed, 0 failed, 2 skipped; exit 0 | `OUTPUT 2965f61c6518fd6e1cca20f63664997e \| sha256:e1f32fbc45758bbe9fe51383c9acf46cb51ed8ff4181751a53372e87e0b52da6 \| exit:0 \| capture:complete` |

## Files

| File | Content |
|---|---|
| `validator-before.stdout`, `validator-before.stderr` | Streams of the parent revision's default run |
| `validator-after.stdout`, `validator-after.stderr` | Streams of the run with both variables set |
| `validator-after-results.bin` | The run's results records, one per result |
| `validator-after-groups.tsv` | The run's acceptance group index |
| `validator-comparison.json` | The comparison below and each group's inner counts |

## Comparison

- Removing the 897 `time_ms` lines from the after stdout gives the before stdout byte for
  byte. Each timing line directly follows a complete result block.
- The stderr streams are equal once the durations in unittest `Ran N tests in X s` lines
  are normalized. Those durations differ between any two runs.
- The results file holds 897 complete records: 895 `PASS`, 0 `FAIL` and 2 `SKIP`. They
  match the before run's 897 result lines one to one, in order. Each `PASS` record equals
  its line; each `SKIP` record's description prefixes its line before `: `.
- The group index lists 37 acceptance groups with 37 logs. The logs total 3873 tests run
  and 21 skipped. One group, `test_workflow_instruction_contracts`, runs a checker that
  prints nothing when it passes. Its log is empty, so it has no inner counts.
- No result was added, removed or renamed, so the test counts before and after are equal.

## Inner counts per acceptance group

| Ordinal | Group | Ran | Skipped |
|---|---|---|---|
| 01 | `test_usage_warning_acceptance` | 141 | 0 |
| 02 | `test_usage_report_acceptance` | 175 | 1 |
| 03 | `test_usage_resolution_acceptance` | 243 | 0 |
| 04 | `test_usage_publication_acceptance` | 56 | 20 |
| 05 | `test_usage_contract_export_acceptance` | 7 | 0 |
| 06 | `test_usage_current_snapshot_acceptance` | 15 | 0 |
| 07 | `test_usage_projection_acceptance` | 51 | 0 |
| 08 | `test_usage_receipt_acceptance` | 9 | 0 |
| 09 | `test_usage_analysis_corpus_acceptance` | 8 | 0 |
| 10 | `test_usage_warning_policy_acceptance` | 6 | 0 |
| 11 | `test_usage_pricing_scenario_acceptance` | 8 | 0 |
| 12 | `test_usage_price_snapshot_acceptance` | 11 | 0 |
| 13 | `test_usage_diagnostic_registry_acceptance` | 6 | 0 |
| 14 | `test_usage_diagnostic_acceptance` | 7 | 0 |
| 15 | `test_usage_segment_acceptance` | 6 | 0 |
| 16 | `test_usage_attribution_acceptance` | 7 | 0 |
| 17 | `test_usage_inventory_acceptance` | 9 | 0 |
| 18 | `test_usage_bounded_source_reads_acceptance` | 14 | 0 |
| 19 | `test_usage_source_normalization_acceptance` | 28 | 0 |
| 20 | `test_usage_selection_acceptance` | 7 | 0 |
| 21 | `test_usage_source_profiles_acceptance` | 15 | 0 |
| 22 | `test_usage_entity_acceptance` | 8 | 0 |
| 23 | `test_usage_envelope_acceptance` | 21 | 0 |
| 24 | `test_usage_schema_acceptance` | 11 | 0 |
| 25 | `test_usage_canonical_acceptance` | 13 | 0 |
| 26 | `test_model_catalog_acceptance` | 18 | 0 |
| 27 | `test_model_selection_acceptance` | 24 | 0 |
| 28 | `test_model_plan_acceptance` | 26 | 0 |
| 29 | `test_workflow_instruction_contracts` | none | none |
| 30 | `test_model_workflow_acceptance` | 30 | 0 |
| 31 | `test_hook_shell_quality_acceptance` | 2 | 0 |
| 32 | `test_native_hook_adapter_acceptance` | 38 | 0 |
| 33 | `test_workflow_hook_coverage_acceptance` | 5 | 0 |
| 34 | `test_hook_timing_acceptance` | 51 | 0 |
| 35 | `test_git_rails_acceptance` | 2336 | 0 |
| 36 | `test_user_hook_installation_acceptance` | 78 | 0 |
| 37 | `test_state_tool_acceptance` | 383 | 0 |
