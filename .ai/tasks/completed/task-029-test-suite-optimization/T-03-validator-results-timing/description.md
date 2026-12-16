## Goal
On a default run, the contract validator optionally writes one DM-5 record per result (`ORCHESTRAIL_TEST_RESULTS`), each acceptance group's complete combined output to `<path>.groups/<NN>.log`, and one `  time_ms=<integer>` line after each result block (`ORCHESTRAIL_TEST_TIMINGS=1`), without changing stdout, stderr, results or exit status otherwise; focused flags ignore both variables.

## Context
- Dependencies: T-01a (the suite `scripts/check-run-tests.py` that holds validator criteria per the spec's Acceptance Criteria preamble).
- Constraints: no byte before the warning call at `scripts/validate-contracts.sh:583` changes (pinned prefix digest at `:4769`); timing read from `/proc/uptime` with the `read` builtin and no DEBUG trap (D-02, A-18): time since the previous result line or, for the first result, since the warning call; any value other than `1` or unset adds no output; the line `# <<< result helpers` follows the end of `check` (C-5) so fixtures can assemble the prefix; every changed group expression or wrapper is recorded in `tests/fixtures/validator-runtime/inventory-amendment.json` (schema 2: before, after, requirement, reason), the source guard is re-pinned by the fixture README procedure, and moved identity-ledger rows are refreshed (REQ-44); characterization and run-log consumers of two-line `check` shapes and wrapper excerpts stay byte-identical (C-5).
- Reason: one component (validator observability) with one criteria cluster (AC-39 plus REQ-42's clause for these variables); it precedes the profile, which needs `time_ms`, inner counts and DM-5 identities, and precedes the prerequisite repairs, whose review records need DM-5 records.

Off-limits: acceptance-group concurrency, worker processes and `ORCHESTRAIL_TEST_JOBS` (T-07); changing any result's name, description, order or pass condition; the summary block and exit rule; `scripts/sync.sh`; inherited task Off-limits.

## Scope
- **In scope:** REQ-43, REQ-43a, REQ-42 for `ORCHESTRAIL_TEST_TIMINGS` and `ORCHESTRAIL_TEST_RESULTS`, REQ-44 for this change; the `# <<< result helpers` marker; capture of group output that wrappers discard today into the group log only when the results path is set; the REQ-20 review evidence (DM-5 records and stdout before and after, equal apart from added results).
- **Out of scope:** worker durations for groups run by workers (T-07a extends timing); the real runner's parsing of DM-5 (done in T-01c).
- **Target files:** `scripts/validate-contracts.sh`, `tests/fixtures/validator-runtime/inventory-amendment.json`, `tests/fixtures/validator-runtime/source_guard.py`, `tests/fixtures/validator-runtime/source_guard_exceptions.json`, `.ai/tasks/completed/task-002-git-source-of-truth/state.md` (identity-ledger rows, only if pinned lines move), `scripts/check-run-tests.py`, `docs/analysis/<date>-test-suite-prerequisite-results/` (DM-5 and stdout evidence).

## Steps
1. Capture "before" evidence: one complete default validator run of the parent revision, alone on the host, with its stdout saved under the evidence directory.
2. In `scripts/check-run-tests.py`, add an assembler that extracts the validator prefix through `# <<< result helpers` and appends stub groups (fails now because the marker is absent); add AC-39 cases (each result block followed by exactly one `  time_ms=<integer>` line; stdout without those lines equals the run without the variables; one DM-5 record per result line in order; each stub group's discarded output in its `.groups/<NN>.log`; `ORCHESTRAIL_TEST_TIMINGS=yes` adds no line) and REQ-42 cases (a focused flag with valid and invalid values of both variables behaves exactly as without them).
3. Run and record RED for the expected reason.
4. Implement, after the warning call, the opt-in state: results path validation (writable, else no records and unchanged behaviour as REQ-43a states for an unwritable path — record the chosen handling in the amendment reason), group-log directory, uptime reads and per-result timing; extend `check` to append DM-5 records and print `time_ms` lines; add the marker line.
5. Route each acceptance group's discarded output to its two-digit group log when the results path is set, leaving `/dev/null` and tail behaviour unchanged otherwise.
6. Record every changed expression or wrapper as a schema-2 amendment; re-pin the source guard (inventory digest, manifest digest) by the README procedure; refresh moved identity-ledger rows.
7. Run `scripts/check-run-tests.py`, `scripts/check-inventory-amendment.py`, the guard, warning, characterization and oracle suites; then one complete default validator run with both variables set, alone on the host, saving DM-5 records, group logs and stdout as "after" evidence.
8. Compare: stdout without `time_ms` lines equals the "before" stdout apart from result count changes the amendment declares (none expected); DM-5 descriptions and statuses equal the "before" result lines; every acceptance group log yields inner counts; record the comparison for the independent review.

## Acceptance Criteria
- AC-39: on an assembled script with `ORCHESTRAIL_TEST_TIMINGS=1` and `ORCHESTRAIL_TEST_RESULTS=<file>`, each result block is followed by exactly one `  time_ms=<non-negative integer>` line, stdout without those lines equals the run without the variables, the results file holds one DM-5 record per result line in order, and each stub group's discarded output is in its `.groups/<NN>.log`; with `ORCHESTRAIL_TEST_TIMINGS=yes` no `time_ms` line appears.
- REQ-42 (these variables): every focused flag tested with valid and invalid values of both variables produces output and exit status identical to its run without them.
- On the real tree, the complete default run with both variables set exits 0, its stdout without `time_ms` lines is byte-identical to the parent revision's stdout, its DM-5 records match the parent's result lines one to one, every acceptance group log yields `Ran`-derived inner counts or is recorded as having none, and the pinned prefix digest test, `test_validator_runtime_oracle`, `test_validator_runtime_characterization`, `test_validator_runtime_warning`, `test_nested_validator_source_guard` and the identity-ledger check pass.

## Test Plan
- **Level:** integration (assembled validator scripts run under Bash in temporary directories) and smoke (one complete validator run compared with the parent's output).
- **Scenarios:**
  - AC-39 → exact `time_ms` count and format; stdout equality after removing them; DM-5 order; group logs present.
  - REQ-42 → focused flags unchanged with each value.
  - Real tree → byte-identical stdout minus `time_ms`, DM-5 to stdout correspondence, pinned fixtures pass.
- **Edge cases:** results path unwritable or a directory; description containing `: `, tabs or newlines (DM-5 framing); `SKIP` results; a group whose wrapper prints a failure excerpt; uptime with fractional centiseconds; `ORCHESTRAIL_TEST_TIMINGS` empty string.
