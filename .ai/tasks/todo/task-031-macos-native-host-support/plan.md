# Plan — macOS native host support

## Subtasks

| ID | Name | Key Steps (summary) | Depends On | Status | Model (Claude) | Model (Codex) |
|----|------|---------------------|------------|--------| --- | --- |
| T-01 | Physical temporary directory at entry points | failing entry-point checks → canonicalize and refuse at entry → sync stage dir → re-pin | — | reviewed | claude-opus-5-5 |  |
| T-02 | Portable transcript size in the hook | failing stock-tool hook case → portable size source → hook suites → re-pin | T-01 | reviewed | claude-opus-5-5 |  |
| T-03 | Portability guard for shipped shell code | failing scanner and check cases → scanner → validator check → re-pin | T-02 | reviewed | claude-opus-5-5 |  |
| T-04 | Validator fixtures without GNU tools | failing helper and locale cases → timeout helper → replace call sites and mode reads → re-pin | T-03 | reviewed | claude-opus-5-5 |  |
| T-05 | Acceptance cleanup without /proc | failing ps-path ownership cases → ps table and marker → recorded groups → warning → re-pin | T-04 | reviewed | claude-opus-5-5 |  |
| T-06 | Duration clock without /proc/uptime | failing timing cases → EPOCHREALTIME fallback → re-pin | T-05 | reviewed | claude-opus-5-5 |  |
| T-07 | macOS host documentation | USAGE host text → environment host → runbook note → ledger check | T-06 | reviewed | claude-opus-5-5 |  |
| T-08-fix-run-tests-fixtures | Run-tests fixtures carry the TMPDIR helper | reproduce → copy helper in fixtures → "$BASH" helper call | T-07 | reviewed | claude-opus-5-5 |  |
| T-09-fix-reference-deployment-fixture | Reference deployment fixture carries the TMPDIR helper | reproduce → copy helper with sync.sh | T-08-fix-run-tests-fixtures | reviewed | claude-opus-5-5 |  |
| T-10-fix-portable-test-runner | Runner reports Linux requirement instead of crashing | failing missing-boot-clock case → tolerant start clock → macOS exit 3 | T-09-fix-reference-deployment-fixture | reviewed | claude-opus-5-5 |  |
| T-11-fix-fixture-interpreter-path | Fixture PATH finds the prerequisite Python | withdrawn (runner stays Linux-only) | T-10-fix-portable-test-runner | not-started | claude-opus-5-5 |  |
| T-12-fix-inventory-counts | Delivered host documentation and inventory counts | failing inventory tests → correct counts → Linux-only runner text | T-10-fix-portable-test-runner | reviewed | claude-opus-5-5 |  |
| T-13-fix-git-rails-budget-margin | Git-rails wall-clock budget margin | latency RED → shorter reads → five runs → re-pin | T-12-fix-inventory-counts | reviewed | claude-opus-5-5 |  |
| T-14-fix-scanner-arithmetic-shift | Scanner ignores arithmetic shifts as here-documents | failing scenario → arithmetic context → re-pin | T-13-fix-git-rails-budget-margin | reviewed | claude-opus-5-5 |  |
| T-15-fix-expiry-zombie-liveness | Expiry scenario treats a zombie as ended | subreaper reproduction → zombie-aware liveness → re-pin | T-14-fix-scanner-arithmetic-shift | reviewed | claude-opus-5-5 |  |
| T-16-fix-linux-baseline-evidence | Linux baseline evidence and Linux-only runner memory | history-bearing Linux runs → architecture memory statement | T-15-fix-expiry-zombie-liveness | not-started | claude-opus-5-5 |  |

## Execution Strategy

Strictly sequential stack in table order under `/spec-run`; each leaf branches from the previous
reviewed tip. Every leaf that changes `scripts/validate-contracts.sh` or any shell/Python file under
`tests/` re-pins the source guard manifest, its digest in `source_guard.py`, and the runtime oracle
amendment in the same leaf, following `tests/fixtures/validator-runtime/README.md`, because the
inventory fingerprint binds all of them (shared-file constraint: these pinned files change in
almost every leaf; the stack order serializes them). `scripts/test-coverage-baseline.json` is
re-pinned only when `scripts/run-tests.sh` reports a coverage difference. T-02 precedes T-03
because the guard cannot pass on the repository while the hook still uses `stat -c`. Task-level
Validation runs the full macOS acceptance under the stock macOS PATH (AC-04, AC-05, AC-13, AC-16,
AC-20) and the Linux regression in a local container (AC-15).

## Decomposition Decisions

| Subtask | Decision | Signals | Rationale |
|---------|----------|---------|-----------|
| T-01 | leaf | S1=7, S2=1, S3=1, S4=false, S5=1 | One entry-point canonicalization component verified through the three entry points (AC-01..AC-03) |
| T-02 | leaf | S1=4, S2=1, S3=1, S4=false, S5=1 | Single hook function with one criterion cluster (AC-06) |
| T-02 (amendment 2026-12-09) | leaf, scope extended | S1=4, S2=1, S3=1, S4=false, S5=1 | RED found a second stock-macOS hook defect: `hooks/log-step-hook.sh` dispatch names its lock with `mktemp` Xs before a `.lock` suffix, which BSD `mktemp` leaves literal, so the second dispatch fails `state-unavailable` (reproduced). Same file, test suite and defect class (REQ-04, AC-04); added to this leaf with its own failing test before the RED commit instead of a new branch. Alternatives: new leaf (extra branch for one line), defer to the guard (leaves AC-04 failing). Delivery decision `hook-checkpoint-lock-template`. |
| T-03 | leaf | S1=7, S2=1, S3=1, S4=false, S5=1 | Scanner and its validator check form one guard component (AC-07, AC-08) |
| T-04 | leaf | S1=5, S2=1, S3=1, S4=false, S5=1 | Validator fixture portability; helper, call sites, mode reads and locale all verified by fixtures running without GNU tools (AC-09, AC-17) |
| T-04 (amendment 2026-12-09) | leaf, Off-limits narrowed | unchanged | REQ-07 puts both `tr` and `grep -a` of the identity scan under `LC_ALL=C`; that makes the scan count tokens next to invalid bytes in UTF-8 locales, which `tests/validator-runtime-identity.py test_success_matches_original_loop` (equality with the reference loop in each locale) contradicted. Spec text wins over the Discovery-derived "no change to what an existing fixture asserts" line for this one fixture: it now compares the scan in every locale against the reference loop run under `LC_ALL=C` (locale-independent, stricter). Alternatives: `tr` only (REQ-07 unmet); stop for the owner (no intent gap — the spec is explicit). Delivery decision `identity-scan-c-locale`. |
| T-05 | leaf | S1=7, S2=1, S3=1, S4=false, S5=1 | Cleanup helper plus the scheduler's worker records it consumes; one ownership criteria cluster (AC-10, AC-11, AC-18) |
| T-06 | leaf | S1=4, S2=1, S3=1, S4=false, S5=1 | One clock function and its callers (AC-19) |
| T-06 (amendment 2026-12-09) | leaf, scope extended | unchanged | The run-log `clock_format` fixture in `scripts/validate-contracts.sh` shims `date` with GNU `--date @<epoch>`, which BSD `date` rejects, so `test_run_log_correlated_clock_fraction_preserves_leading_zeros` fails under the stock macOS PATH (AC-04). Product code is unaffected: macOS 26 `date` prints `%s%N` (verified). Same clock domain and file; added to this unstarted leaf with its own failing case. Alternatives: new leaf (extra branch for one fixture), task Validation fix-task (leaves the stack failing AC-04 until then). Delivery decision `clock-fixture-gnu-date`. |
| T-07 | leaf | S1=4, S2=1, S3=1, S4=false, S5=1 | Host documentation, one reading criterion (AC-14) |

Alternatives considered (Autonomous Decision Protocol, size and boundaries):

| Variant | Simplicity | Reversibility | Codebase fit | Testability | Blast radius | Total |
|---|---|---|---|---|---|---|
| A: 7 leaves as above | 4 | 4 | 4 | 5 | 4 | 21 |
| B: 5 leaves (merge T-02 into T-03, T-06 into T-05) | 4 | 4 | 3 | 3 | 4 | 18 |
| C: 9 leaves (split T-04 into helper, mode reads, locale) | 3 | 4 | 4 | 4 | 3 | 18 |

Winner: A — each leaf is one testable component with one criteria cluster; B mixes a shipped hook
with test tooling and two scheduler concerns; C creates leaves under three steps.
Anti-overengineering check: passed (no new abstraction beyond the spec's two named helpers).
Evidence: `contract-subtask-decomposition → ## Decomposition Rules`; spec Readiness check 13
("plausibly 6").

Spec criteria verified at task level, not by a leaf: AC-04, AC-05, AC-13, AC-15, AC-16, AC-20
(full-host runs), and AC-12 (already met on main, spec A-13).
| T-10-fix-portable-test-runner (amendment 2026-12-09) | leaf, scope narrowed | unchanged | Owner decision `run-tests-linux-only`: the runner stays Linux-only; the fix only turns the macOS AttributeError into the designed exit 3 `ERROR: Linux is required`. T-11 withdrawn (its only purpose was AC-16 on macOS); T-12 also carries the Linux-only runner text. |
