spec_path: .ai/specs/completed/031-macos-native-host-support.md
contract_version: 0.9.0
flow: full

## Phases
- discovery: complete
- execution: complete
- validation: complete

- finalization: complete
## Task Analysis

### Goal
→ archived to state-archive.md

### Affected Parts
→ archived to state-archive.md

### Codebase Analysis
→ archived to state-archive.md

### Open Questions
→ archived to state-archive.md

### Assumptions
- REQ-11 and AC-12 are already met on main → no leaf implements them; AC-13 is verified by the
  macOS acceptance runs in Validation (source: spec A-13; `tests/git-rails.sh:144-147`, `:840-853`).
- Acceptance tests for validator behavior live in `scripts/validate-contracts.sh` as `check`
  entries or in a standalone suite under `tests/` reached from it, as existing checks do
  (source: `.ai/principles/coding.md → ### Shell scripts`; runbook `test:`).
- Every leaf that edits the validator or `tests/` re-pins the source guard, its manifest digest
  and the runtime oracle in the same leaf, following the fixture README procedure
  (source: `tests/fixtures/validator-runtime/README.md`; ADR-0018 as amended by ADR-0040; commit 307abc9e).
- macOS-only acceptance criteria (AC-04, AC-05, AC-10, AC-13, AC-16, AC-18 macOS clauses, AC-19,
  AC-20) are verified on the maintainer's macOS 26 host under the stock macOS PATH; Linux
  regression (AC-15) is verified with the full validator before and after the change in a local
  Linux container (Docker, linux/aarch64, available on this host) (source: spec Risks row 2;
  environment.md → ## Host).
- flow: full — gate: 1fail 2fail 3fail 4pass (about 15 files; new portability invariant;
  changes the shipped hook, validator, runner and sync behavior). Route reason: fresh owned
  task under verified delivery; full Discovery required (source: contract-delivery → ## Child handoffs).
- AC-16 / REQ-14 (run-tests.sh passing on stock macOS) → amended: the test runner stays Linux-only and exits 3 with `ERROR: Linux is required` on other hosts; documentation states it (source: user, 2026-12-09, decision run-tests-linux-only; the runner's platform refusal is designed and asserted, and Linux-only runner tests could pass on macOS only through a new test condition, which the spec puts off-limits)

## Open Questions (batch)
None.

## Decomposition
- decomposition: complete
- subtasks: T-01, T-02, T-03, T-04, T-05, T-06, T-07

## Subtask Progress

T-01 | Physical temporary directory at entry points | atomic-tests: green | atomic-execution: complete | atomic-validation: complete
  last_action: pav-close done — DONE: AC-01..AC-03 verified independently (workaround and stock session PATH, raw default TMPDIR), full validator Failed: 0 at ae465236, tests frozen since dd3a426f, guard/oracle re-pinned; 0 critical/important findings
  target_files: scripts/physical-tmpdir.sh, scripts/validate-contracts.sh, scripts/run-tests.sh, scripts/sync.sh, tests/physical-tmpdir.py, tests/log-step.sh, tests/validator-runtime-warning.py, tests/validator-runtime-warning-guard.py, tests/validator-runtime-characterization.py, tests/validator-runtime-oracle.py, tests/fixtures/validator-runtime/source_guard.py, tests/fixtures/validator-runtime/source_guard_exceptions.json, tests/fixtures/validator-runtime/inventory-amendment.json
  blocker: none
  notes: context-packet: implementer none — unavailable
         tdd: integration — 4 tests, AC coverage 3/3 (the fourth criterion, full validator Failed: 0 with the guard re-pinned, is verified at GREEN)
         tdd: red digest — AC-01 → test_physical_tmpdir_validator_fixture_is_physical; AC-02 → test_physical_tmpdir_unset_stage_uses_resolved_tmp; AC-03 → test_physical_tmpdir_unusable_directory_is_refused; edge (trailing/doubled slash, spaces, symlink for run-tests.sh and sync.sh; empty TMPDIR) → test_physical_tmpdir_children_see_normalized_path, test_physical_tmpdir_unset_stage_uses_resolved_tmp
         tdd: red output — 4 [FAIL] of 4 new checks (targeted run, 6.6 s); nested source guard fails as expected until re-pinned at GREEN
         tdd: root — the mode-0555 run is not asserted when the effective user is root (permission bits restrict nothing; no condition added)
         tdd: green output — full validator (workaround PATH) Passed: 906, Failed: 0, Skipped: 2 (hygiene pattern file absent), 1585 s; 4/4 frozen checks pass, also without the GNU coreutils directory on PATH; frozen test file unchanged since RED
         repin: inventory now binds the helper; validator copies in fixtures (hygiene runner, relocated checkout, run-log contract and harness, version-warning prefix, characterization and warning suites) copy scripts/physical-tmpdir.sh; warning prefix digest and approved warning block digest updated; four results registered as named oracle additions
         lint: bash -n clean on scripts/hooks/tests shell files; shellcheck not installed on this host
         architecture: helper row and run-tests.sh/sync.sh rows applied by the orchestrator; plan T-01 → done applied; the in-flight section note is deferred to the documentation leaf
         context-packet: implementer successor none — no-packet
         validation: independent — 4/4 physical-tmpdir scenarios pass under workaround PATH and under the stock session PATH with raw default TMPDIR; source guard (main + 5 suites), warning (6 suites), characterization and oracle pass; test file blob b14c7c3b unchanged dd3a426f→ae465236; bash -n clean; shellcheck unavailable (gap)
         proposals: Do Later — shellcheck run when available; Linux rerun of the four checks under AC-15. Optional — run-tests.sh --help/--list exit 3 on unusable TMPDIR; visible note for root-skipped mode-0555 case
         verification: review T-01 check none — unavailable
  branch: feat/physical-temporary-directory
  base_branch: main
  base_commit: 0bc77b970411737b52b98ba8520ef686f5d321d4
  commits: affe3befc349e5e566b5596963a66e90db781a09, dd3a426f421682fa6f08457e88fe8db13dd6e702, ae4652369a7503d182037e753d7ea47accc9284c, 0d79cfa90d5ec23ae1be6c7e7cc1387aece2072e
  pr: https://github.com/AlekseiChirkov/orchestrail/pull/273

T-02 | Portable transcript size in the hook | atomic-tests: green | atomic-execution: complete | atomic-validation: complete
  last_action: pav-close done — DONE: AC-06, unchanged GNU-PATH behaviour, no stat -c with one size process, and BSD-mktemp dispatch lock verified independently (41/41 hook tests under workaround and stock-tool PATH, hook-timing 51/51, guard and oracle pass); full validator Failed: 0 accepted at cf95a7d4 (target files byte-identical); tests frozen apart from the recorded structure-only amendment; 0 critical/important findings
  target_files: hooks/log-step-hook.sh, tests/log-step-hook.sh, tests/fixtures/validator-runtime/source_guard_exceptions.json, tests/fixtures/validator-runtime/source_guard.py, tests/fixtures/validator-runtime/inventory-amendment.json, tests/validator-runtime-oracle.py
  blocker: none
  notes: context-packet: implementer none — unavailable
         tdd: integration — 3 tests, AC coverage 3/4 (the fourth criterion, full validator Failed: 0 with guard and oracle re-pinned, is verified at GREEN)
         tdd: test plan amended — dispatch lock name portable to BSD mktemp (scope amendment 2026-12-09)
         tdd: red digest — AC-06 → test_hook_transcript_evidence_independent_of_stat_flavor (stat rejecting -c first on PATH); unchanged behavior → test_hook_transcript_evidence_independent_of_stat_flavor (inherited PATH); source check (no stat -c, one process for the size) → test_hook_transcript_size_uses_one_portable_process; dispatch lock name (scope amendment) → test_hook_repeated_dispatch_with_trailing_only_mktemp; edge (file name with spaces, transcript above the 16 MiB bound, empty transcript, unreadable file) → test_hook_transcript_evidence_independent_of_stat_flavor
         tdd: red output — workaround PATH: Ran 41, FAILED (failures=3), 62 s: stat-shim subtest fails on transcript-evidence in stderr; source check fails on stat -c present; trailing-only mktemp shim: first dispatch creates the literal checkpoint-XXXXXXXXXXXX, second fails with state-unavailable; 38 existing tests pass. Nested source guard fails as expected until re-pinned at GREEN
         tdd: root — the unreadable-file case is not asserted when the effective user is root
         tdd: test amended — test_hook_transcript_evidence_independent_of_stat_flavor / assert_transcript_recorded — split to meet the repository's Python function limits; assertions unchanged
         finding: BSD mktemp replaces only trailing Xs, so the dispatch template checkpoint-XXXXXXXXXXXX.lock fails on the second dispatch per state directory under the stock macOS PATH; scope extended to this leaf by the orchestrator (amendment 2026-12-09)
         tdd: green output — full validator (workaround PATH) Passed: 906, Failed: 0, Skipped: 2 (hygiene pattern file absent), 1511 s; tests/log-step-hook.sh 41/41 under workaround PATH and under the stock-tool PATH (system stat, mktemp, wc, ln); tests/hook-timing.sh 51/51; amended tests still fail against the previous hook for the original reasons
         tdd: frozen set — 3 test names unchanged; file c8a11214 (RED commit) → c3fd8e62 by the recorded structure-only amendment
         repin: source guard inventory fingerprint → 2e4c66ba (174 records, no new diagnostics), manifest digest efb7f4ff; amendment: native hook adapter resource after-lists regenerated for tests/log-step-hook.sh (6 new source writes, 1 runtime bound, all in the test's temporary root), AMENDMENT_SHA256 908a0ce6
         lint: bash -n clean on hooks/log-step-hook.sh and tests/log-step-hook.sh; shellcheck not installed on this host
         observation: the hook-timing fixture prints a non-failing /proc FileNotFoundError traceback on macOS (owned by the /proc-free cleanup leaf)
         architecture: no module or interface change (hook inputs, outputs, exit codes and private state layout unchanged) — no delta
         finalize: plan T-02 → done and state compression returned as deltas to the orchestrator
         context-packet: implementer successor none — no-packet
         validation: independent — tests/log-step-hook.sh 41/41 under workaround PATH and stock-tool PATH (system stat, mktemp, wc, ln); tests/hook-timing.sh 51/51; source guard pass; oracle 26/26; bash -n clean; shellcheck unavailable (gap); RED test file c8a11214 vs HEAD c3fd8e62 differs only by moving the edge cases into helper methods (assertions, cases and expected values unchanged); BSD mktemp suffix-template defect reproduced; ln exclusivity confirmed; no other reader of checkpoint-* or the state directory
         proposals: Do Later — shellcheck on the hook when available; Linux rerun of tests/log-step-hook.sh under AC-15. Optional — noclobber redirect instead of ln + rm for the dispatch lock; retry once when ln collides with an existing lock; document the leftover reserved file after an interrupted dispatch
         verification: review T-02 check none — unavailable
  branch: fix/portable-transcript-size
  base_branch: feat/physical-temporary-directory
  base_commit: 0d79cfa90d5ec23ae1be6c7e7cc1387aece2072e
  commits: 8068c6a7ce80415d635088ac4daa392116466350, 57e506edda6bf1a2a4cb965c602bb6ffc906a9fd, 3423128fdbf751f784d7f99296d154bb238fa80a, cf95a7d4a0a5276a15303be8ef1ec360b7e5c316, 1ba5ac132cfde025d624a83f1f856f0995efec4f
  pr: https://github.com/AlekseiChirkov/orchestrail/pull/274

T-03 | Portability guard for shipped shell code | atomic-tests: green | atomic-execution: complete | atomic-validation: complete
  last_action: pav-close done — DONE: AC-07, AC-08 (fixture roots and repository exit 0, named check passes) and usage exit 2 verified independently; full validator Failed: 0 accepted at 73e95c84 (target files byte-identical); tests frozen since fd81346c; guard, append-only amendment and oracle re-pin verified; 0 critical/important findings
  target_files: scripts/portability-scan.py, scripts/validate-contracts.sh, tests/portability-guard.py, tests/fixtures/validator-runtime/source_guard_exceptions.json, tests/fixtures/validator-runtime/source_guard.py, tests/fixtures/validator-runtime/inventory-amendment.json, tests/validator-runtime-oracle.py
  blocker: none
  notes: context-packet: implementer none — unavailable
         tdd: unit — 5 tests, AC coverage 3/4 (the fourth criterion, full validator Failed: 0 with guard and oracle re-pinned, is verified at GREEN)
         tdd: red digest — AC-07 → test_portability_scan_reports_each_banned_form; AC-08 → test_portability_scan_accepts_quoted_commented_and_marked_lines, PORTABILITY: no GNU-only command in shipped shell code; usage → test_portability_scan_rejects_unusable_root; edge (here documents incl. <<- and quoted delimiter, multi-line single quotes, nested $( and backquotes, env/nice/nohup/xargs/command/exec wrappers with options and assignments, !, if/then keywords, multiple forms per line, CRLF, empty file, out-of-scope files) → test_portability_scan_tracks_quotes_here_documents_and_wrappers
         tdd: red output — targeted run (tests/portability-guard.py banned|allowed|edges|usage and the named check command): 5 of 5 fail; scanner absent (python3: can't open file scripts/portability-scan.py, exit 2 where 1 or 0 expected, no usage message); nested source guard fails as expected (stale classified references) until re-pinned at GREEN
         tdd: form labels — reported forms are stat -c, stat --format, timeout, setsid, nproc, find -printf, sed -i, sed --in-place, date -d; forms on one line are reported in order of occurrence; files in path order
         finding: the spec's banned-form list does not cover mktemp templates whose Xs are followed by a suffix (BSD mktemp replaces only trailing Xs); no such template exists in shipped code today; not added as a rule
         context-packet: implementer successor none — no-packet
         tdd: green output — full validator (workaround PATH) Passed: 911, Failed: 0, Skipped: 2 (hygiene pattern file absent), 1379 s; 5/5 frozen checks pass; frozen files unchanged since RED (tests/portability-guard.py 5f5e9bc1, scripts/validate-contracts.sh 28b98b1b)
         tdd: frozen set — 5 test identities unchanged; no amendment
         repin: source guard inventory fingerprint → 2a485026 (174 records, no reason changed); two new reviewed records for tests/portability-guard.py (scanner run with -I, pinned to scripts/portability-scan.py 8809f9e7; validator path written as an out-of-scope fixture file, never executed); manifest digest 0f0857f6; amendment: five named results appended after test_physical_tmpdir_unusable_directory_is_refused, original key order and ASCII escaping preserved (53-line diff), AMENDMENT_SHA256 25172ba2, ADDED_ANCHORS_SHA256 630c629b; oracle 26/26 under workaround PATH
         observation: under the stock tool PATH the oracle's identity-scan subtest fails with tr: Illegal byte sequence (owned by the validator-fixtures leaf, AC-09); passes under the workaround PATH
         scanner: lexer ends every in-scope repository file at top level with no pending here-document; an appended timeout line is detected in each; on the validator (out of scope) it finds nproc at 746 and timeout at 3402, 3440, 3487, 3682 (validator-fixtures leaf)
         design: command -v/-V is a lookup, not execution, so it ends wrapper skipping; a single-quoted command word is not matched; env -S is not modelled
         lint: bash -n clean on scripts/hooks/tests shell files; shellcheck not installed on this host
         architecture: new scripts/portability-scan.py row proposed as a delta (not applied)
         finalize: plan T-03 → done and architecture row returned as deltas to the orchestrator
         context-packet: validator none — unavailable
         validation: independent — portability-guard.py banned/allowed/edges/usage 4/4 pass and repository scan exit 0 (workaround PATH); missing root, no arguments, unreadable root and unreadable in-scope file exit 2 with stderr only; source guard pass; oracle 26/26; tests/portability-guard.py blob d89732ba and scripts/validate-contracts.sh blob 00e75cad identical in RED fd81346c and HEAD 73e95c84; inventory-amendment.json diff append-only (+50/-0); full validator log Passed: 911, Failed: 0 accepted (7 target files byte-identical to HEAD, last modified 09:32:55, before the 09:35 run start); bash -n clean; shellcheck unavailable (gap)
         validation: adversarial — optional findings: (( x << 2 )) read as a here-document hides the rest of the file; partly quoted delimiter <<E"OF" hides the rest of the file; case pattern ) inside $( ) and nested escaped backquotes missed; stat -Lc not reported; date --date and /usr/bin/timeout outside the spec list; function definition timeout() reported; none present in in-scope files today
         proposals: Do Now — arithmetic (( )) shift not read as a here-document (batch, recorded for /execution-finalize review). Do Later — shellcheck when available; Linux rerun of the five portability checks under AC-15; spec decision on clustered stat options, date --date and path-qualified commands; exact partial-quote delimiter and case-in-substitution lexing. Optional — skip function definitions named like banned forms; nested escaped backquotes; require the space in the allow marker; split the 122-character line in open_dollar
         verification: review T-03 check none — unavailable
  branch: feat/shell-portability-guard
  base_branch: fix/portable-transcript-size
  base_commit: 1ba5ac132cfde025d624a83f1f856f0995efec4f
  commits: c873715b673a1d8e46c022239e52b919ee1e9fdc, fd81346cee4624060bc56d37482d2593fbb18217, 73e95c841b657511f6b965a17b5a221d2a3584b8, 9f160e2693930c067ad220dd779e2d91c4cc89ed
  pr: https://github.com/AlekseiChirkov/orchestrail/pull/275

T-04 | Validator fixtures without GNU tools | atomic-tests: green | atomic-execution: complete | atomic-validation: complete
  last_action: pav-close done — DONE: AC-17, AC-09 and the source-form criterion verified independently under workaround and stock-tool PATH (5/5 scenarios, identity 11/11, hook-timing snapshot, guard pass, oracle 26/26); full validator Failed: 0 accepted at 2253f362 (target files unchanged since before the run); both test amendments audited as non-weakening; 0 critical/important findings
  target_files: scripts/run-with-timeout.py, scripts/validate-contracts.sh, tests/hook-timing.sh, tests/log-step.sh, tests/validator-fixture-portability.py, tests/validator-runtime-identity.py, tests/validator-runtime-oracle.py, tests/fixtures/validator-runtime/source_guard.py, tests/fixtures/validator-runtime/source_guard_exceptions.json, tests/fixtures/validator-runtime/inventory-amendment.json
  blocker: none
  notes: context-packet: implementer none — unavailable
         tdd: integration — 5 checks, AC coverage 3/4 (the fourth criterion, full validator Failed: 0 with guard and oracle re-pinned, is verified at GREEN)
         tdd: red digest — AC-17 → test_bounded_run_expiry_kills_the_process_group, test_bounded_run_returns_the_child_status, test_bounded_run_rejects_malformed_bounds; AC-09 → test_identity_scan_reads_bytes_under_a_utf8_locale; source check (no bare timeout, no GNU stat format option in the validator and tests/hook-timing.sh) → test_validator_fixtures_avoid_gnu_only_forms; edge (fractional bound 0.5, negative and 0.0 bounds, child ignoring TERM, grandchild in the group, stdin and stream passthrough, TERM and KILL signalled children) → the three bounded-run checks
         tdd: red output — direct scenario runs and the five registered check lines under workaround PATH and stock-tool PATH: 5 [FAIL] of 5; helper absent (python3: can't open file scripts/run-with-timeout.py, exit 2 where 124/7/0/143/137/3 expected; usage scenario reports the missing helper rather than passing on exit 2); identity scan under en_US.UTF-8 with system tools prints Identity scan failed (tr: Illegal byte sequence); source scan reports timeout at validator 3414, 3452, 3499, 3694 and stat format at validator 4818 and tests/hook-timing.sh:614. The validator has no focused-run mode; the full run happens at GREEN. Nested source guard fails as expected (stale classified references) until re-pinned at GREEN
         tdd: linux — the identity check passes before the change on hosts whose system tr is GNU; RED is observed on macOS; a host without any UTF-8 locale skips it with a stderr note, as the existing identity suite does
         context-packet: implementer successor none — no-packet
         tdd: test amended — tests/validator-runtime-identity.py test_success_matches_original_loop compares against the reference loop under LC_ALL=C per REQ-07 (delivery decision identity-scan-c-locale); no assertion removed (blob 661b6523 → de2593d2: the reference loop runs once under C, the candidate in every available locale)
         tdd: test amended — tests/validator-fixture-portability.py test_identity_scan_reads_bytes_under_a_utf8_locale — the expected output line is assembled from split parts ("agentic" + "-workflows") because the literal former name violated the repository identity ledger (full validator: test_public_identity_matches_exact_ledger_and_preserves_knowledge reported line 184); asserted value unchanged (649c884d → 40b13a81)
         tdd: green output — full validator (workaround PATH) Passed: 916, Failed: 0, Skipped: 2 (hygiene pattern file absent), 1396 s; files byte-identical before and after the run; first full run Failed: 2 (identity ledger line above; run-log acceptance harness lacked the helper in its copied checkout) fixed before the second run
         tdd: frozen set — 5 test identities unchanged; validator check lines unchanged since RED
         stock-PATH: five new checks pass; tests/validator-runtime-identity.py 11/11, oracle 26/26, source guard pass, hook-timing snapshot test OK; tests/log-step.sh passes the three bounded-call checks, then stops at test_run_log_correlated_clock_fraction_preserves_leading_zeros (scripts/log-step.sh uses date -u +%s%N, which BSD date lacks; pre-existing, outside this leaf)
         repin: inventory fingerprint → 4d7efc0b (392 records: 4 new for tests/validator-fixture-portability.py — helper run pinned to scripts/run-with-timeout.py 3aa1f2b7, locale listing, extracted identity loop, source-form text read; 4 bounded log-step records now name the helper and pin it; context refreshes for changed run-log, private-producer, hook-timing and run-log harness contexts; two copy statements gained the helper); manifest digest 3f082bcc; amendment: five named results appended after the shipped shell code check, hook-timing after-lists regenerated in place (line shift and new sha), AMENDMENT_SHA256 bd328b7e, ADDED_ANCHORS_SHA256 ccaef474
         fixture copies: tests/log-step.sh and the run-log acceptance harness copy scripts/run-with-timeout.py beside the copied validator
         finding: test_bounded_run_returns_the_child_status — the 0.5 s bound with true can expire on a cold first exec: fresh unsigned copies of the coreutils true took 0.27–0.38 s end to end (about 0.06 s warm), leaving about 0.15 s margin; one unexplained [FAIL] was seen once, not reproduced in about 50 runs or 200 direct runs
         lint: bash -n clean on scripts/validate-contracts.sh, tests/hook-timing.sh; function limits met in the new helper and test file; shellcheck not installed on this host
         architecture: scripts/run-with-timeout.py row proposed as a delta (not applied)
         finalize: plan T-04 → done, architecture row and compression returned as deltas to the orchestrator
         context-packet: validator none — unavailable
         validation: independent — tests/validator-fixture-portability.py timeout-expiry/timeout-status/timeout-usage/identity-locale/source-forms exit 0 under workaround PATH and stock-tool PATH; tests/validator-runtime-identity.py 11/11, hook-timing snapshot test OK, source guard pass and oracle 26/26 under both; portability scan exit 0; bash -n clean; shellcheck unavailable (gap); helper probes: 124 in 1.1 s for sleep 5 bound 1, 7, 2 for 0/x/-1/0.0/./1e1/" 1"/inf/nan/missing argv, 127 not found, 126 not executable, 143/130/129 on TERM/INT/HUP with child and grandchild gone; Python mode read equals GNU stat %a for 0, 600, 700, 755, 644, 4711, 1777 and a directory; mutations (LC_ALL=C removed from tr, grep or both; killpg → kill; signed status; bound >= 0) each caught; --run-log-contract-only copies need no helper (early return before the call sites); full2.log Passed 916, Failed 0 accepted
         validation: amendments — identity reference under LC_ALL=C is stricter (one locale-independent reference, candidate in every locale), recorded per REQ-07; split token value unchanged; no test removed, skipped or weakened
         validation: flake — 0.5 s true case: 0/100 idle, 0/100 under 10 busy loops, 1/20 with freshly copied unsigned coreutils true (cold exec 0.28–0.39 s)
         proposals: Do Now — widen the fractional-bound true case margin (batch, recorded for /execution-finalize review). Do Later — shellcheck when available; Linux rerun of the five checks under AC-15. Optional — signal-handler reentrancy and pre-handler window in the helper; broader bare-timeout and stat --format source pattern
         verification: review T-04 check none — unavailable
  branch: fix/portable-validator-fixtures
  base_branch: feat/shell-portability-guard
  base_commit: 9f160e2693930c067ad220dd779e2d91c4cc89ed
  commits: 02d101ff04dc2c400e15b3786f55fe0682943ffe, 95837feb27c46070879da2533b8af2f1a8bfe9e7, bb6aa7a9a369250fcb1637c3efffa1bedebd83f9, 2253f36240a6f950e830b9e45a5f7c43b172dcb7, 65231b28e7babd1704d28c5b1fcc6a94f115757d
  pr: https://github.com/AlekseiChirkov/orchestrail/pull/276

T-05 | Acceptance cleanup without /proc | atomic-tests: green | atomic-execution: complete | atomic-validation: complete
  last_action: pav-close DONE — AC-10, AC-11, AC-18 and full validator Failed: 0 verified independently (macOS workaround and stock-tool PATH, Linux container); no critical or important finding; proposals recorded in batch
  target_files: scripts/validate-contracts.sh, tests/acceptance-cleanup.py, tests/validator-runtime-oracle.py, tests/fixtures/validator-runtime/source_guard.py, tests/fixtures/validator-runtime/source_guard_exceptions.json, tests/fixtures/validator-runtime/inventory-amendment.json
  blocker: none
  notes: context-packet: implementer none — unavailable
         tdd: integration — 5 checks, AC coverage 3/4 (the fourth criterion, full validator Failed: 0 with guard and oracle re-pinned, is verified at GREEN)
         tdd: red digest — AC-10 → test_acceptance_cleanup_stops_worker_descendants_without_proc; AC-18 → test_acceptance_cleanup_final_sweep_stops_session_children, test_acceptance_cleanup_interrupt_sweep_stops_recorded_groups, test_acceptance_cleanup_owns_groups_only_with_the_recorded_leader; AC-11 → test_acceptance_cleanup_warns_once_without_a_process_table; edge (marker with spaces, exact token vs longer index, other run directory, bare group, leader exited with member remaining, own ancestors never signalled, zombie-only group without KILL escalation, failing ps) → the session-child, recorded-groups and unavailable scenarios
         tdd: red output — tests/acceptance-cleanup.py scenarios under workaround PATH and stock-tool PATH: 5 of 5 exit 1; every failure from the helper's FileNotFoundError on the process directory (traceback in stderr): probe sees the child outlive its worker, descendants/setsid child/interrupted group members alive 10 s later, exact and sweep markers own nothing, recorded <group>:<identity> and bare groups not owned, no WARNING line and a Traceback; interrupted region exits 130. Usage error exits 2. Nested source guard fails as expected until re-pinned at GREEN
         tdd: seam — the test forces the ps table where /proc exists by replacing the literal text /proc in the copied scheduler with a nonexistent path; the implementation must reach the process filesystem only through that literal. The marker scenario runs in the host's own mode only (procps on Linux has no ps -E); on Linux it passes before the change, RED is observed on macOS
         tdd: identity form — direct calls pass the ps lstart whitespace-normalized (single spaces, no trailing space) and the /proc starttime as a decimal string
         tdd: green output — full validator (workaround PATH) Passed: 921, Failed: 0, Skipped: 2, exit 0; the five acceptance cleanup checks [PASS]; no Traceback and no /proc text in the log; target files byte-identical before and after the run
         tdd: frozen set — tests/acceptance-cleanup.py unchanged since RED (50c47aaa); the five check lines unchanged; no amendment
         stock-PATH: five scenarios exit 0; source guard pass; oracle 26/26
         linux: python:3.12-slim container (bash 5.2, procps without ps -E): five scenarios exit 0 in native and forced-ps modes; the check-run-tests.py scheduler classes could not run because the Docker daemon stopped starting containers (left for the task-level Linux run)
         mutations: identity check removed → recorded-groups fails; exact-token rule weakened to prefix → session-child fails; zombie counted live → recorded-groups fails (7.06 s); protecting the helper's own ps children is not observable by the frozen set (without it a call owning its caller's group times out after 7 s and still returns)
         hook-timing: the FileNotFoundError '/proc' traceback came from this cleanup helper's stderr; it is absent from the full run log and --hook-timing-only is clean (51 tests OK)
         repin: inventory fingerprint → 55aa7ee2 (399 records: 179 refreshed, the removed /proc listing record of the cleanup helper dropped, 8 new reviewed records for tests/acceptance-cleanup.py); manifest digest c0f9ca8e; amendment: scheduler after-text replaced in place, five named results appended after the fixture source-form result, AMENDMENT_SHA256 fcf7d3a0, ADDED_ANCHORS_SHA256 09fb7071; oracle ADDED_NAMES and NAMED_RESULTS extended
         lint: bash -n clean on scripts/*.sh hooks/*.sh tests/*.sh; portability scan exit 0; test functions within limits; shellcheck not installed
         decision: an interrupted worker without a record yet keeps its running pid as a bare group in the interrupt sweep (no leader check, as before); the per-worker stop uses the recorded entry, else the bare pid as before
         finalize: plan T-05 → done and compression returned as deltas to the orchestrator; architecture: no change (the cleanup argument form is internal to the validator scheduler; .ai/memory/architecture.md already lists the /proc-free cleanup in the macOS host summary)
         context-packet: implementer successor none — no-packet
         context-packet: validator none — unavailable
         validation: independent — tests/acceptance-cleanup.py five scenarios exit 0 under workaround PATH and stock-tool PATH; source guard pass and oracle 26/26 under both; python:3.12-slim container five scenarios exit 0 (procps rejects ps -E: unsupported SysV option); bash -n clean; portability scan exit 0; shellcheck unavailable (gap); test file sha256 50c47aaa equals the frozen value; full.log Passed 921, Failed 0 accepted
         validation: mutations — identity check removed, exact token weakened to prefix, ancestor protection removed, per-worker stop removed, interrupt sweep without recorded groups: each caught by its scenario
         validation: probes — macOS zombie keeps its lstart (leader identity still matches while unreaped); ps lstart follows the locale (ru_RU.UTF-8 differs, ISO8859-5 emits non-UTF-8 bytes), consistent between recorder and helper under one environment
         validation: repin — the dropped record (os.listdir("/proc") in acceptance_stop_owned) no longer exists in the source; genuinely stale
         validation: gap — scripts/check-run-tests.py scheduler classes cannot run at this stack tip: validator fixture checkouts lack scripts/physical-tmpdir.sh (every fixture exits 2, macOS and Linux), and on macOS fixture_processes reads /proc directly; outside this leaf (introduced with the physical temporary directory helper), raised for task-level Validation
         proposals: Do Now — run ps under LC_ALL=C in the cleanup helper and the group recorder (batch, recorded for /execution-finalize review). Do Later — repair check-run-tests.py validator fixtures and rerun the scheduler classes on Linux; shellcheck when available; Linux rerun of the five checks under AC-15. Optional — do not cache marker results when ps -E fails; observable test for the helper's own ps children; recorder read of /proc stat beyond the first line
         verification: review T-05 check none — unavailable
  branch: fix/portable-acceptance-cleanup
  base_branch: fix/portable-validator-fixtures
  base_commit: 65231b28e7babd1704d28c5b1fcc6a94f115757d
  commits: b6e9082b5cf1dcdbbe6534183546ccb260cc2428, 0a827ea809108a01eba4daf64915347cf8601271, 89f52cccc4d81f8953434c18d5557ee6cf6dd0b3, a8096f87fbe294fe229731a61215960eed714521
  pr: https://github.com/AlekseiChirkov/orchestrail/pull/277

T-06 | Duration clock without /proc/uptime | atomic-tests: green | atomic-execution: complete | atomic-validation: complete
  last_action: pav-close — DONE: AC-19, disabled timing and full validator Failed: 0 met; frozen set intact (two recorded amendments only); 0 critical, 0 important, 1 optional
  target_files: scripts/validate-contracts.sh, tests/result-timing.py, tests/validator-runtime-oracle.py, tests/fixtures/validator-runtime/source_guard.py, tests/fixtures/validator-runtime/source_guard_exceptions.json, tests/fixtures/validator-runtime/inventory-amendment.json
  blocker: none
  notes: context-packet: implementer none — unavailable
         tdd: integration — 4 new checks (3 RED, 1 pin) plus 1 existing check (amendment), AC coverage 2/3 (the third criterion, full validator Failed: 0 with guard and oracle re-pinned, is verified at GREEN)
         tdd: red digest — AC-19 → test_result_timing_check_duration_without_uptime_source, test_result_timing_worker_duration_without_uptime_source; disabled timing → test_result_timing_stays_disabled_unless_requested (pin); edge (decimal comma under de_DE.UTF-8 with the real clock and a fixed value, fraction shorter than 6 digits, leading zeros, malformed and empty clock) → test_result_timing_fallback_clock_reads_comma_and_short_fractions, test_result_timing_check_duration_without_uptime_source; clock read failing → test_result_timing_stays_disabled_unless_requested; amendment → test_run_log_correlated_clock_fraction_preserves_leading_zeros
         tdd: red output — targeted run of the 4 new check lines under workaround PATH and stock-tool PATH: 3 [FAIL] (no time_ms line after the 1 s check and the 1 s worker group in fallback mode; every fixed fallback clock value reads as unavailable), 1 [PASS] pin; tests/log-step.sh under stock-tool PATH: 29 [PASS], 1 [FAIL] test_run_log_correlated_clock_fraction_preserves_leading_zeros (stamps ['', '', ''] — BSD date rejects the shim's GNU --date option), exit 1
         tdd: test plan amended — clock_format fixture portable to BSD date (scope amendment 2026-12-09)
         tdd: pin — test_result_timing_stays_disabled_unless_requested passes before the change (no clock is readable on macOS); it guards against enabling timings when ORCHESTRAIL_TEST_TIMINGS is not 1 once the fallback exists
         tdd: seam — the checks force the fallback where /proc/uptime exists by replacing the literal text /proc/uptime in the copied result helpers; the implementation must reach the uptime source only through that literal
         tdd: fixture correction — the clock_format date shim is corrected at GREEN (the test is host-dependent, not the product); its assertion stamps == [1700000000006]*3 stays unchanged
         context-packet: implementer successor none — no-packet
         tdd: test amended — clock_format date shim host-independent; assertion unchanged (the shim answers -u +%s%N, -u +%s and -u +%Y-%m-%dT%H:%M:%SZ with fixed values for 1700000000.006500000 and passes other arguments to the real date; stamps == [1700000000006]*3 byte-identical)
         tdd: test amended — test_result_timing_check_duration_without_uptime_source — scenario argument check-duration renamed result-duration and its failure text reworded ("a result that follows 1 s of sleep ..."): the oracle rejects any new non-check line containing the word check; test identity, assertions and thresholds unchanged
         tdd: green output — full validator (workaround PATH) Passed: 925, Failed: 0, Skipped: 2 (hygiene pattern file absent), exit 0, 1616 s; the 4 result timing checks and the clock fraction check [PASS]; target files byte-identical before and after the run
         stock-PATH: 4 result-timing scenarios exit 0; tests/log-step.sh 38 [PASS], 0 [FAIL], exit 0 (also 38/0 under workaround PATH)
         linux: python:3.12-slim container (bash 5.2, /proc/uptime present): 4 scenarios exit 0 in native and fallback modes; /proc/uptime path and output format unchanged
         mutations: timing enabled for any value → disabled pin fails; comma normalization removed → result-duration (de_DE.UTF-8) and clock-values fail; empty-clock guard removed → clock-values and disabled fail
         repin: inventory fingerprint → 8f870e52 (401 records: 187 inventory-bound refreshed; 2 run_correlated_event_smoke records re-contexted after review — only the clock_format shim lines changed; 2 new reviewed records for tests/result-timing.py bash version probe and harness run); manifest digest 7fde0ce5; amendment: 4 named results appended in place after the acceptance cleanup results, AMENDMENT_SHA256 650dfe59, ADDED_ANCHORS_SHA256 b3f9202e; oracle ADDED_NAMES and NAMED_RESULTS extended; guard suites (5), warning suites (6), characterization and oracle 26/26 pass
         lint: bash -n clean on scripts/*.sh hooks/*.sh tests/*.sh; test functions within limits and annotated; shellcheck not installed
         finalize: architecture: no change (the macOS section already lists the /proc-free timing clock; no interface change); plan T-06 → done and compression returned as deltas to the orchestrator
         context-packet: validator none — unavailable
         validation: independent — tests/result-timing.py result-duration, group-duration, clock-values, disabled exit 0 under workaround PATH and stock-tool PATH; tests/log-step.sh 38 [PASS] 0 [FAIL] under both; source guard pass and oracle 26/26 under both; bash -n clean; portability scan exit 0; shellcheck unavailable (gap); target files byte-identical to HEAD; full.log Passed 925, Failed 0 accepted
         validation: frozen set — test changes since RED 1441ab7f are exactly the recorded amendments (scenario key check-duration → result-duration with reworded check-line text, required by the oracle check-line rule; clock_format shim with unchanged assertion); no test removed, skipped or weakened
         validation: mutations — fallback removed → result-duration, group-duration, clock-values fail; fraction dropped in fallback → clock-values fails
         validation: shim — covers every date call of scripts/log-step.sh (-u +%s%N, -u +%s, -u +%Y-%m-%dT%H:%M:%SZ); the %N trim still yields 1700000000006; a %3N regression falls through to the real date and fails
         validation: optional — the clock source is chosen per call; /proc/uptime becoming unreadable mid-run mixes clocks; outside REQ-17's WHERE condition, opt-in output only
         proposals: Do Now — none. Do Later — shellcheck on read_result_uptime_ms when available; Linux container rerun of the four result-timing checks during task-level AC-15. Optional — fix the clock source for the run when timing is enabled
         verification: review T-06 check none — unavailable
  branch: fix/portable-duration-clock
  base_branch: fix/portable-acceptance-cleanup
  base_commit: a8096f87fbe294fe229731a61215960eed714521
  commits: 23377fd1f08ee5c0aeb7f1885cba619f9adc8789, 1441ab7f2d65a5b861b1f8d76086eedf2b5cefd2, 2417c8376d54e8133aa2abca3a2b19f6b5761deb, e4849b5b044f3bce218a00bdb93b8b5c0a8e2c9e
  pr: https://github.com/AlekseiChirkov/orchestrail/pull/278

T-07 | macOS host documentation | atomic-tests: n-a | atomic-execution: complete | atomic-validation: complete
  last_action: pav-close — DONE; AC-14 met in docs/USAGE.md and .ai/context/environment.md, runbook workaround note replaced, full validator Failed: 0 accepted; reviewed
  target_files: docs/USAGE.md, .ai/context/environment.md, .ai/context/runbook.md
  blocker: none
  notes: context-packet: implementer none — unavailable
         tdd: none — unit: no logic changed; integration: no boundary crossed; contract: no interface produced or consumed; smoke: no validating tool asserts the prose, and the existing identity-ledger and link checks already run in the full validator (justification: T-07 description.md → ## Test Plan)
         green: full validator Passed 925, Failed 0, Skipped 2 (exit 0; run under the physical TMPDIR and pixi coreutils PATH as instructed); identity ledger unchanged — the pinned docs/USAGE.md:256 line is above the edit and the edit keeps the line count
         verify: AC-14 read — both documents name macOS 26 or later, the five prerequisites, the harness PATH requirement, and require neither GNU coreutils nor a manual TMPDIR; runbook no longer instructs either
         gap: the stock-PATH validator run (AC-04) still depends on the scripts/check-run-tests.py fixture repair owned by task Validation; the documents describe the delivered baseline, not that repair
         architecture: in-flight section rewrite returned as a delta (not applied); plan T-07 → done returned as a delta
         context-packet: validator none — unavailable
         validation: independent — every AC-14 fact present in docs/USAGE.md:263-276 and .ai/context/environment.md:75-84; runbook:14-16 instructs neither GNU coreutils nor a manual TMPDIR; claims match the delivered scripts and hook; host 26.3.2/Darwin 25.3.0 matches; no pipeline identifiers added to docs/USAGE.md; ledger pin docs/USAGE.md:256 intact; links resolve; t07-validator.log Passed 925 Failed 0 accepted
         validation: tdd n-a justification names unit, integration, contract and smoke — valid
         validation: optional — green note says the edit keeps the line count; the hunk adds one line (260,18 → 260,19), harmless since pinned line 256 is above it
         proposals: Do Now — none. Do Later — recheck the "GNU coreutils not required" text after task-level stock-PATH AC-04. Optional — correct the green note's line-count wording
         verification: review T-07 check none — unavailable
  branch: docs/macos-host-baseline
  base_branch: fix/portable-duration-clock
  base_commit: e4849b5b044f3bce218a00bdb93b8b5c0a8e2c9e
  commits: 963c6a1b75c83358f146c06216bfde91b965d724, 023efd13e92ffa72695f56711372ff1d2b8b69ac, 408c7da4ca439bb740ba419289bd880ab549c99f, 1376c712e6ca2d22522a631f5c0aff0e65e80da2
  pr: https://github.com/AlekseiChirkov/orchestrail/pull/279


T-08-fix-run-tests-fixtures | Run-tests fixtures carry the TMPDIR helper | atomic-tests: green | atomic-execution: complete | atomic-validation: complete
  last_action: pav-close — DONE; reviewed
  target_files: scripts/check-run-tests.py, scripts/run-tests.sh, scripts/sync.sh, tests/fixtures/validator-runtime/source_guard.py, tests/fixtures/validator-runtime/source_guard_exceptions.json
  blocker: none
  notes: fix-task for Issue List #1
         context-packet: implementer none — unavailable
         tdd: RED existing tests — Validator*/ExitCodeTest FAILED (failures=73, errors=63) with "physical-tmpdir.sh: No such file" (t08/red.log); after helper copies, two launcher tests failed with "run-tests.sh: line 10: bash: command not found" (t08/out2/three.log)
         amendments: ps fallback withdrawn (owner decision run-tests-linux-only); scope extended to "$BASH" helper invocation in run-tests.sh and sync.sh; validator line 12 kept on bash (frozen version-warning prefix digest)
         green: Linux clean copy whole scripts/check-run-tests.py 259 OK (skipped=1 systemd-run); macOS full validator Passed 925 Failed 0 Skipped 2
         context-packet: validator none — unavailable
         validation: independent pass — all four AC met; manifest digest and 3 sync.sh dependency digests recomputed and match; all fixture copy paths carry the helper; no planning identifiers
         proposals: Do Now — none. Do Later — switch validate-contracts.sh:12 to "$BASH" when its version-warning prefix digest is next re-pinned. Optional — reword copy_tmpdir_helper docstring
         verification: review T-08-fix-run-tests-fixtures check none — unavailable
  branch: fix/run-tests-fixture-helper
  base_branch: docs/macos-host-baseline
  base_commit: 1376c712e6ca2d22522a631f5c0aff0e65e80da2
  commits: 91c5b0973d436bb814f1dff5380d27d95aad6402, df4bf0ffdfd9ecd734d9bf80485507b06286e3a3, 604fee94915d78439747cfdaad0d1cdcbe14f338
  pr: https://github.com/AlekseiChirkov/orchestrail/pull/280

T-09-fix-reference-deployment-fixture | Reference deployment fixture carries the TMPDIR helper | atomic-tests: green | atomic-execution: complete | atomic-validation: complete
  last_action: pav-close — DONE; reviewed
  target_files: scripts/check-context-tiering.py
  blocker: none
  notes: fix-task for Issue List #2
         context-packet: implementer none — unavailable
         tdd: RED existing tests — Linux container ReferenceDeploymentTests FAILED (failures=4) with "physical-tmpdir.sh: No such file"; whole file 288 failures=12 (t09/red2.log)
         green: Linux ReferenceDeploymentTests 5/5 OK; whole scripts/check-context-tiering.py 288 OK (t09/green2.log). macOS: helper error gone; the 5 tests still fail on the fixture PATH pin to system Python 3.9, out of scope (runner suites are Linux-only by owner decision run-tests-linux-only) — not recorded as green
         context-packet: validator none — unavailable
         validation: independent pass — both AC met on Linux; sweep found no other fixture running an entry point without the helper
         proposals: Do Now — none (macOS log labelling recorded above). Do Later — none. Optional — none
         verification: review T-09-fix-reference-deployment-fixture check none — unavailable
  branch: fix/reference-deployment-helper
  base_branch: fix/run-tests-fixture-helper
  base_commit: 604fee94915d78439747cfdaad0d1cdcbe14f338
  commits: 03509170d6c8ebf0c8d102b43609d861b30b1db7, f13877a3a454ce1b02b4f4a00e2f7df06022ed90, 997764fa6334e1459bede3b0c6c4019fbbbd8d46
  pr: https://github.com/AlekseiChirkov/orchestrail/pull/281

T-10-fix-portable-test-runner | Runner reports Linux requirement instead of crashing | atomic-tests: green | atomic-execution: complete | atomic-validation: complete
  last_action: pav-close — DONE; reviewed
  target_files: scripts/run-tests.py, scripts/check-run-tests.py
  blocker: none
  notes: fix-task for Issue List #3 (scope narrowed 2026-12-09, owner decision run-tests-linux-only)
         context-packet: implementer none — unavailable
         tdd: RED PreconditionTest.test_a_host_without_a_boot_clock_still_reports_the_platform — AttributeError time.CLOCK_BOOTTIME from read_clocks via main; test file frozen at sha256 f2c2c278…e045
         green: macOS stock PATH bash scripts/run-tests.sh exit 3, stderr exactly "ERROR: Linux is required"; Linux container whole scripts/check-run-tests.py Ran 260 OK (skipped=1). On macOS PreconditionTest bodies pass; the Linux-only /proc teardown reports its expected error
         context-packet: validator none — unavailable
         validation: independent pass — test removes the attribute from the shared time module and restores it; fallback never reaches an interval (platform check returns before the end-of-run clock read); Linux clock calls unchanged
         proposals: Do Now — none. Do Later — none. Optional — rename run_in_process patches parameter to contexts
         verification: review T-10-fix-portable-test-runner check none — unavailable
  branch: fix/runner-platform-report
  base_branch: fix/reference-deployment-helper
  base_commit: 997764fa6334e1459bede3b0c6c4019fbbbd8d46
  commits: 28ac6432902f1c7337b0fc125e7031c019be6d69, a5aec7ee61bced60463b4892496e0b5b0187ae87, 950b3faee5d30ce2bd77c5fe1a8aa67fb81d3ce9, a705702e724493ed8969686bd581698adc489130
  pr: https://github.com/AlekseiChirkov/orchestrail/pull/282

T-11-fix-fixture-interpreter-path | Fixture PATH finds the prerequisite Python | atomic-tests: not-started | atomic-execution: not-started | atomic-validation: not-started
  last_action: not-started
  target_files:
  blocker: none
  notes: verification: withdrawn T-11-fix-fixture-interpreter-path sha256:93117d48624c6b87c1ee2354591fb5fe906cd008a727a5806cd267310eb569c9

T-12-fix-inventory-counts | Delivered host documentation and inventory counts | atomic-tests: green | atomic-execution: complete | atomic-validation: complete
  last_action: pav-close — DONE; reviewed
  target_files: .ai/memory/architecture.md, docs/USAGE.md, .ai/context/environment.md, .ai/context/runbook.md
  blocker: none
  notes: fix-task for Issue List #5 and #9
         context-packet: implementer none — unavailable
         tdd: RED existing inventory tests — three tests expected (…, 18, 94), got (…, 17, 92); host text: Level none for prose (contract inventory tests cover the counts)
         green: three inventory tests OK; full macOS validator Passed 925 Failed 0 Skipped 2 (t12/validator.log)
         context-packet: validator none — unavailable
         validation: independent pass — counts recomputed (18/94 top level, 19 recursive); Linux requirement stated in docs/USAGE.md:268-271, environment.md:83-85, runbook.md:16-17; exit 3 matches run-tests.py; USAGE.md:256 untouched; no planning identifiers
         proposals: Do Now — none. Do Later — none. Optional — a smoke check keeping the Linux requirement sentence in USAGE §4 and environment ## Host
         verification: review T-12-fix-inventory-counts check none — unavailable
  branch: docs/linux-only-test-runner
  base_branch: fix/runner-platform-report
  base_commit: a705702e724493ed8969686bd581698adc489130
  commits: 7f2470f448301cc4c4f7461bcf14afc1effc8353, 5edcad7a8950aaaf2402db4bef5001d0a27a7c6e, 54b72edddde62a535b3e81d26c8da201728e680b
  pr: https://github.com/AlekseiChirkov/orchestrail/pull/283

T-13-fix-git-rails-budget-margin | Git-rails wall-clock budget margin | atomic-tests: green | atomic-execution: complete | atomic-validation: complete
  last_action: pav-close — DONE; reviewed
  target_files: tests/git-rails.sh, tests/fixtures/validator-runtime/inventory-amendment.json, tests/fixtures/validator-runtime/source_guard.py, tests/fixtures/validator-runtime/source_guard_exceptions.json, tests/validator-runtime-oracle.py
  blocker: none
  notes: fix-task for Issue List #6
         context-packet: implementer none — unavailable
         tdd: test correction (the test itself was wrong: its fake-read latency left no margin under the 2.0 s per-read limit). RED — scratch copy with 2.1 s reads fails `2.114 not greater than or equal to 4.5` (per-read timeout fires before the 5 s budget); assertions unchanged
         green: fake reads 1.0 s with eight `git add` commands; 5 consecutive full tests/git-rails.sh runs on stock macOS PATH, 2338 tests OK (skipped=1), budget test ok each run; +0.5 s latency margin 10/10 pass; full macOS validator Passed 925 Failed 0 Skipped 2 (t13/validator.log); re-pins: inventory-amendment, AMENDMENT_SHA256, source_guard_exceptions, manifest digest
         context-packet: validator none — unavailable
         validation: independent pass — assertions unchanged (git-rails.sh:5094-5101); budget 5.0 s (git_rails.py:4139) ends the run, per-read limit 2.0 s (:61) not reached with 1.0 s reads; all re-pin digests recomputed and matching; exceptions manifest changes are digest substitutions only; single test 5/5 on stock PATH (5.41–5.44 s); oracle 26 OK; source guard pass; per-read headroom about 0.9 s (was about 0.4 s)
         proposals: Do Now — none. Do Later — full-validator evidence for the fix head is t13/validator.log (Failed 0, same tree). Optional — record a deterministic RED sleep (about 1.9 s); comment that three of the eight reads are margin
         verification: review T-13-fix-git-rails-budget-margin check none — unavailable
  branch: fix/git-rails-budget-margin
  base_branch: docs/linux-only-test-runner
  base_commit: 54b72edddde62a535b3e81d26c8da201728e680b
  commits: 7577f71e0226b4904d65f38999e095983ca5e496, ae0668c538d4bd6add54b4c6e2571ec293eb742e, e16f18794d25bbe68553caf2df02f15457b97be8
  pr: https://github.com/AlekseiChirkov/orchestrail/pull/284

T-14-fix-scanner-arithmetic-shift | Scanner ignores arithmetic shifts as here-documents | atomic-tests: green | atomic-execution: complete | atomic-validation: complete
  last_action: pav-close — DONE; reviewed
  target_files: tests/portability-guard.py, scripts/portability-scan.py, tests/fixtures/validator-runtime/source_guard.py, tests/fixtures/validator-runtime/source_guard_exceptions.json
  blocker: none
  notes: fix-task for Issue List #7
         context-packet: implementer none — unavailable
         tdd: RED edges scenario — "arithmetic shift: exit 0, expected 1; stdout [], expected ['hooks/fixture.sh:3: nproc']" and "here document after arithmetic" (stdout []); tab-stripped here-document and here-string cases pass before the fix as characterization of the off-limits behaviour; test sha256 e850fcab…abe5 frozen
         green: `((` at command position opens the existing arithmetic frame (portability-scan.py:350-352); banned/allowed/edges/usage exit 0; repository scan exit 0, finding tuples identical on all 58 shell files; re-pins: scanner dependency digest, inventory_sha256 (189), manifest digest; full macOS validator Passed 925 Failed 0 Skipped 2 (t14/validator.log)
         context-packet: validator none — unavailable
         validation: independent pass — control() reached only for command operators in command frames; probes for (( )), for (( )), multi-line arithmetic, if/while (( )), quotes, case, arrays, real <<EOF, <<-, <<< all correct; RED reproduced against the pre-fix scanner; exceptions diff is digest substitutions only; source guard pass; oracle 26 OK
         proposals: Do Now — none. Do Later — `((cmd) )` nested subshells without a space are now read as arithmetic (minor false negative; not used in shipped shell code); unquoted `let y=x<<2` still opens a here-document (existing gap). Optional — docstring note that << inside (( )) and $(( )) is a shift; test comment wording "outside arithmetic"
         verification: review T-14-fix-scanner-arithmetic-shift check none — unavailable
  branch: fix/scanner-arithmetic-shift
  base_branch: fix/git-rails-budget-margin
  base_commit: e16f18794d25bbe68553caf2df02f15457b97be8
  commits: 8e18d0326ff902dafa928df49c97fe43593d855b, 288e18a81a672f7b70d9f397a9885f903ac6fc06, 4c7cf3c10dc80223a9332cd892ba2422c53b8a2f, fff663b5bb262a38b85290183988fd41b4ffbe92
  pr: https://github.com/AlekseiChirkov/orchestrail/pull/285

T-15-fix-expiry-zombie-liveness | Expiry scenario treats a zombie as ended | atomic-tests: green | atomic-execution: complete | atomic-validation: complete
  last_action: pav-close — DONE; reviewed
  target_files: tests/validator-fixture-portability.py, tests/fixtures/validator-runtime/source_guard_exceptions.json, tests/fixtures/validator-runtime/source_guard.py
  blocker: none
  notes: fix-task for Issue List #13 (found by the task-level recheck)
         context-packet: implementer none — unavailable
         tdd: test correction (the liveness check was wrong: os.kill(pid, 0) succeeds for a zombie). RED — Linux, non-reaping PR_SET_CHILD_SUBREAPER parent: timeout-expiry "grandchild in group: processes from the run still alive after expiry: [1822]" exit 1; normal parent exit 0 (t15/red-linux.txt); assertions unchanged
         green: alive() reads ps stat and treats Z or an empty state as ended (tests/validator-fixture-portability.py:64-74); subreaper and normal parents exit 0; all five scenarios exit 0 on macOS stock PATH and Linux; a running process is still reported; source guard gains one exact classified entry for the new ps call (same reason as the acceptance-cleanup entry) plus inventory and manifest digests; oracle 26 OK; full macOS validator Passed 925 Failed 0 Skipped 2 (t15/validator.log)
         context-packet: validator none — unavailable
         validation: independent pass — alive() matches tests/acceptance-cleanup.py:94-104; running/zombie/reaped probe correct on macOS; no assertion changed; manifest 401→402 entries, one exact added entry, context hash recomputed, guard keys on path/statement/container/context/count; digests match; reproduction faithful to the runner's subreaper
         proposals: Do Now — none. Do Later — none. Optional — add inventory_sha256 to the new guard entry for symmetry; a short dedicated ps timeout and a returncode check in both liveness helpers
         verification: review T-15-fix-expiry-zombie-liveness check none — unavailable
  branch: fix/expiry-zombie-liveness
  base_branch: fix/scanner-arithmetic-shift
  base_commit: fff663b5bb262a38b85290183988fd41b4ffbe92
  commits: b1bacd82e69e293a0b944b44af4b4301f8e3c30f, e0f340f0ca517bf12f2061df0dba2c5dcc6e4016, 945e90a4233bfeb1e7ba53951d06a84d54c7cfbb
  pr: https://github.com/AlekseiChirkov/orchestrail/pull/286

T-16-fix-linux-baseline-evidence | Linux baseline evidence and Linux-only runner memory | atomic-tests: n-a | atomic-execution: complete | atomic-validation: complete
  last_action: pav-close — DONE; reviewed
  target_files: .ai/memory/architecture.md
  blocker: none
  notes: fix-task for Issue List #8 and #14 (shared)
         context-packet: implementer none — unavailable
         tdd: none — Level none for the memory text (knowledge record; readers covered by lint and inventory tests); smoke evidence for #8 — Linux ubuntu:24.04 history-bearing clones: validator main 0bc77b97 902/0 (linux-main/validator.log), tip fff663b5 925/0 (linux-hist/validator.log), main [PASS] subset of tip (0 lost, 23 added); run-tests main (rt-main) vs tip e0f340f0 (rt-tip3) identical units (26 pass, golden-runs fails on both) and identical 12 coverage lines
         green: .ai/memory/architecture.md states the Linux-only runner and validated status; lint-instructions exit 0
         context-packet: validator none — unavailable
         validation: independent pass — stale paragraph removed; Linux-only statement matches scripts/run-tests.py:1613-1614, :2852-2855, :158 and the docs; inventory sentence unchanged; architecture readers in check-context-pack (15), check-capture-output (11), check-scoped-verification (3) OK; raw Linux logs re-checked (subset, Failed 0, identical runner units and coverage); e0f340f0 tree covered by the runner's contract-validator unit
         proposals: Do Now — commit the ADR Accepted status with the knowledge records (applied in the validation completion commit). Do Later — the golden-runs failure on Linux exists on main too. Optional — evidence log paths recorded here
         verification: review T-16-fix-linux-baseline-evidence check none — unavailable
  branch: docs/linux-baseline-record
  base_branch: fix/expiry-zombie-liveness
  base_commit: 945e90a4233bfeb1e7ba53951d06a84d54c7cfbb
  commits: 1c6f5c9d0bbb0c4cbfb308fef52526be90f17682, ed1eabc9fecddcf602c14e2b24652d552c489f0c, b7428b065000e50c593f1a8e75d68917aa3c8b0e, 30292fe57210df73547e0a4d42b1825a36f1507d, b77a465fa36f497f1851837d0a1e1352098ef96e
  pr: https://github.com/AlekseiChirkov/orchestrail/pull/287

## Execution Report
Executed by /spec-run as a stack of seven reviewed leaves, one branch and draft pull request each (base main @ 0bc77b97).
- T-01 | reviewed | feat/physical-temporary-directory | PR #273 | physical TMPDIR helper at the validator, run-tests.sh and sync.sh entry points
- T-02 | reviewed | fix/portable-transcript-size | PR #274 | hook transcript size via wc -c; dispatch lock template with trailing Xs (scope amendment)
- T-03 | reviewed | feat/shell-portability-guard | PR #275 | scripts/portability-scan.py and its validator check
- T-04 | reviewed | fix/portable-validator-fixtures | PR #276 | scripts/run-with-timeout.py, portable mode reads, identity scan under LC_ALL=C (scope amendment)
- T-05 | reviewed | fix/portable-acceptance-cleanup | PR #277 | ps-based acceptance cleanup with recorded group identities
- T-06 | reviewed | fix/portable-duration-clock | PR #278 | EPOCHREALTIME timing fallback; portable run-log clock fixture (scope amendment)
- T-07 | reviewed | docs/macos-host-baseline | PR #279 | macOS host baseline documentation
Completed: 7. Blocked: 0. Deferred: 0. Not reached: 0.
Known open defect for Validation: scripts/check-run-tests.py validator fixture checkouts lack scripts/physical-tmpdir.sh, and fixture_processes reads /proc directly (raised by the T-05 review; affects scripts/run-tests.sh and stock-PATH AC-04/AC-16).
Proposals: spec-run: proposals retained for post-delivery review; no application. Do Now pending: 4 (T-03 arithmetic shift read as here-document; T-04 fractional bound margin; T-05 ps under LC_ALL=C; none for T-01, T-02, T-06, T-07). Do Later and Optional items retained in each Improvement Proposals section.
Artifact validator: unavailable (ORCHESTRAIL_HOME unset); manual consistency checks: every plan row reviewed and matches its progress block.

## Solution Design

### Variants
→ archived to state-archive.md

### Decision
V1. One canonical definition of the physical temporary directory (spec D-02, principle P6),
invoked like the existing sibling scripts; every other component uses the interface the spec's
Contracts table fixes, so no further variant choice is open.
adr: triggered — macOS 26 host baseline replacing the GNU coreutils prerequisite (spec D-01), the
portability guard for shipped shell code, and physical `TMPDIR` canonicalization at entry; provisional
ADR written by `/adr-new --provisional`.
adr: [ADR-0043](../../../adr/0043-task-031-macos-host-baseline.md) — Accepted 2026-12-10 (Decision 5 adds the Linux-only test runner)

### Autonomous Decision
| Variant | Simplicity | Reversibility | Codebase fit | Testability | Blast radius | Total |
|---|---|---|---|---|---|---|
| V1 | 4 | 5 | 5 | 5 | 4 | 23 |
| V2 | 4 | 4 | 3 | 4 | 4 | 19 |
| V3 | 3 | 4 | 2 | 5 | 4 | 18 |

**Winner:** V1 — single canonical helper using the repository's sibling-script pattern.
**Anti-overengineering check:** passed (the helper solves the concrete three-entry-point problem in spec D-02).
**Evidence:** `.ai/principles/architecture.md → P6`; `scripts/sync.sh:62` and `:66-69` invoke sibling scripts
with `bash`/`python3`; no `source`/`.` of shell helpers exists in `scripts/*.sh` or `hooks/*.sh`.

### Scope
#### In
- Physical `TMPDIR` at the validator, `scripts/run-tests.sh` and `scripts/sync.sh` entry, with the REQ-02 refusal; sync stage state under it.
- Portable transcript size in `hooks/log-step-hook.sh`.
- `scripts/portability-scan.py` and the validator check `PORTABILITY: no GNU-only command in shipped shell code`.
- `scripts/run-with-timeout.py`, portable mode reads and the identity-scan locale in validator fixtures.
- `/proc`-free acceptance cleanup with recorded worker groups and the REQ-10 warning.
- `$EPOCHREALTIME` fallback for the validator's timing clock.
- macOS host documentation and the host-baseline ADR.
#### Out
- Git-rails maintenance settings (already on main), `flock`/`jq` replacement, `scripts/deploy-skills.py`'s registry check,
  tests skipped by existing conditions, new test conditions, CI or hosted macOS runners, the Linux container Dockerfile.

### Rejected
→ archived to state-archive.md

### Off-limits
- Changing `scripts/deploy-skills.py`'s canonical registry check.
- Changing any Linux check result, run-log value or hook output (REQ-13).
- Adding conditions or `max_extra_skips` to `scripts/test-conditions.json`.
- Requiring GNU coreutils, GNU `timeout`, `gawk` or GNU `sed` anywhere in the shipped runtime or validator.
- Signalling a process whose recorded group leader has a different start identity.
- Pipeline identifiers in product code, tests, commits, branches or pull request text.

### Invariants
- Every fixture and child of the three entry points sees one physical `TMPDIR` without trailing or doubled slashes.
- Shipped shell code in `hooks/*.sh` and `scripts/*.sh` (except the validator) contains no banned form without an allow marker.
- The validator source guard, its manifest digest and the runtime oracle match the committed source at every branch tip.
- The run-log schema and hook inputs, outputs and exit codes are unchanged on both hosts.

### Acceptance Criteria
- AC-01: under macOS default `TMPDIR`, a validator fixture registry line begins with `/private/var/` and contains no `//`.
- AC-02: with `TMPDIR` unset, children of `scripts/sync.sh --stage <empty dir>` see the resolved `/tmp`, and the staged `XDG_CONFIG_HOME` begins with it.
- AC-03: with `TMPDIR=/nonexistent` or a mode-0555 directory, each entry point prints the REQ-02 line, no `[PASS]`/`[FAIL]` line, and exits 2, 3 and 1.
- AC-04: under the stock macOS PATH, `bash scripts/validate-contracts.sh` reports `Failed: 0` on macOS 26.
- AC-05: under the stock macOS PATH, `bash scripts/sync.sh --stage <empty dir>` exits 0 on macOS 26.
- AC-06: under the stock macOS PATH, the hook records the fixture's skill and stderr lacks `transcript-evidence`.
- AC-07: the portability scanner exits 1 with one `<file>:<line>: <form>` per banned-form fixture line.
- AC-08: the portability scanner exits 0 on the allowed fixture root and the repository, and the validator check passes.
- AC-09: the identity scan under `LC_ALL=en_US.UTF-8` over a `0xFF` file does not print `Identity scan failed`.
- AC-10: on macOS, a worker's sleeping child and grandchild are not alive within 10 s after the scheduler ends the worker.
- AC-11: with no `/proc` and no `ps`, cleanup prints exactly one `WARNING: acceptance cleanup unavailable:` line and no `Traceback`.
- AC-12: fixture Git reports `maintenance.auto=false` and `gc.auto=0` (already met on main).
- AC-13: on macOS with Git ≥ 2.47, `test_git_rails_acceptance` passes 5 consecutive runs.
- AC-14: `docs/USAGE.md` and `.ai/context/environment.md` state the macOS 26 baseline, the five prerequisites, the harness PATH requirement, and no GNU coreutils or manual `TMPDIR`.
- AC-15: on Linux, the `[PASS]` set after the change is a superset of the set before, with `Failed: 0` after.
- AC-16: under the stock macOS PATH, `bash scripts/run-tests.sh` exits 0 with a passing coverage verdict and `scripts/test-conditions.json` unchanged.
- AC-17: `scripts/run-with-timeout.py` exits 124 within 3 s for `sleep 5` bound 1 with no `sleep` left, 7 for `sh -c 'exit 7'` bound 5, and 2 for bounds `0` or `x`.
- AC-18: on macOS a `setsid` child is gone within 10 s after the final sweep, the interrupt sweep clears recorded groups, and a mismatched leader identity is not signalled.
- AC-19: on macOS with `ORCHESTRAIL_TEST_TIMINGS=1`, a 1 s group records at least 900 ms and a 1 s check reports `time_ms` of at least 900.
- AC-20: under the stock macOS PATH with isolated `HOME`/`XDG_*`, `scripts/setup-new-project.sh` exits 0 and the project's rule skill links resolve.

## Model Selection
selection: complete
provider: anthropic (Claude Code session; workers spawned through the sub-agent tool)
catalog: absent (`~/.config/orchestrail/model-catalog.md`); no refresh authorized
fallback: owner configuration `~/.config/orchestrail/model-fallback.json` created 2026-12-09 on the owner's explicit instruction: default `anthropic/claude-opus-5-5`, effort `high`
support: unknown — on 2026-12-09 the sub-agent tool exposes only the aliases sonnet, opus, haiku and fable; exact identities, context windows and tool bounds not observed
economics: no qualified comparable-task cost evidence; `cost_comparisons` empty
actual execution identity and effort: unobserved
reselection: 2026-12-09 after design reconciled T-01 Scope/Steps; helper rerun gave the same preliminary fallback for T-01; digest refreshed
note: no model override is requested at spawn unless eligibility is independently established; workers run as session-default role workers, reported visibly
- T-01 | model: `claude-opus-5-5` | confidence: preliminary | floor 3, no hard category | scores C3 A2 V3 R3 Ver4 Crit3 RW2 | reasoning: `high` (owner-configured fallback effort; support unverified) | actual: unknown
  description_sha256: bea8570bc9379d61003e991ba4b4caa0481b1f88867e4d0b49caea003d019bb7
  plan_row_sha256: 3edbbcde361a2a4adcdb8b3a5e388495d73e7f770a750fab82736e82443eb200
- T-02 | model: `claude-opus-5-5` | confidence: preliminary | floor 2, no hard category | scores C2 A1 V1 R2 Ver4 Crit3 RW2 | reasoning: `high` (owner-configured fallback effort; support unverified) | actual: unknown
  description_sha256: 508e521d6476d8e5215ca6c168b6d92535fbae30f45210a6565d39660cc619c9
  plan_row_sha256: f2aacd5887777400c770c7cbf733e6c1f826c454bd5496caaf4254855c1b8fd6
- T-03 | model: `claude-opus-5-5` | confidence: preliminary | floor 2, no hard category | scores C3 A2 V2 R3 Ver4 Crit2 RW2 | reasoning: `high` (owner-configured fallback effort; support unverified) | actual: unknown
  description_sha256: bf700d57691f459a8fe7e4d60c5d2793b9ddb9dd0753f7b0cf18ac3b8b92f141
  plan_row_sha256: e76d5a56e2c7fbee6c5752d591a018f731a621747a3f5ecb787b8905343e3dd2
- T-04 | model: `claude-opus-5-5` | confidence: preliminary | floor 2, no hard category | scores C2 A1 V2 R3 Ver4 Crit2 RW2 | reasoning: `high` (owner-configured fallback effort; support unverified) | actual: unknown
  description_sha256: 6739f35158dde4728821780b5cb67ea64444bbbbc265f657fa5ad40672e3ec89
  plan_row_sha256: f195247f733049c6374b377b6fd6f25d734927fb4b9c87162223cf4dee9b48a6
- T-05 | model: `claude-opus-5-5` | confidence: preliminary | floor 3, no hard category | scores C4 A2 V3 R4 Ver3 Crit3 RW3 | reasoning: `high` (owner-configured fallback effort; support unverified) | actual: unknown
  description_sha256: 08cef09603d74bfe6925825425bc253a1bc1a71e63d92c56a93b5a84671267ea
  plan_row_sha256: eda8e8dda360dbd7e8695097900478f100815dd5e32d3fd5c54bc5b88c1905d0
- T-06 | model: `claude-opus-5-5` | confidence: preliminary | floor 2, no hard category | scores C2 A1 V1 R2 Ver4 Crit2 RW1 | reasoning: `high` (owner-configured fallback effort; support unverified) | actual: unknown
  description_sha256: b351ed7c55ed791498403a3e895a219e82e2ede4e5551a3c60778130b4ca82a2
  plan_row_sha256: 5c8ca0dddac381c5a52466e4b04813a661ccf11af69776f0d1785fa514d8e579
- T-07 | model: `claude-opus-5-5` | confidence: preliminary | floor 1, no hard category | scores C1 A1 V2 R1 Ver3 Crit1 RW1 | reasoning: `high` (owner-configured fallback effort; support unverified) | actual: unknown
  description_sha256: 597b85977e344d59adba9736007259abd1d0ea9b5cba23b1e1290b0938288d5c
  plan_row_sha256: 4c371bae8919ad6a595522675c50893560545753f72c74c8285ed830cd3ebb3b

## Improvement Proposals (T-01)
### Do Now
None
### Do Later
- Run shellcheck -S warning on scripts/physical-tmpdir.sh, scripts/run-tests.sh and scripts/sync.sh once shellcheck is available (not installed on this host).
- Rerun the four test_physical_tmpdir_* checks in the Linux container during the task-level AC-15 regression.
### Optional
- scripts/run-tests.sh --help/--list exit 3 when TMPDIR is unusable, before usage handling; consider resolving only for real runs or documenting the order.
- tests/physical-tmpdir.py silently drops the mode-0555 case for root; a diagnostic line would make the narrowing visible. The [ -d ] test in the helper is redundant after cd -P.

## Improvement Proposals (T-02)
### Do Now
None
### Do Later
- Run shellcheck -S warning on hooks/log-step-hook.sh once shellcheck is available (not installed on this host).
- Rerun tests/log-step-hook.sh in the Linux container during the task-level AC-15 regression.
### Optional
- hooks/log-step-hook.sh dispatch publishes its lock with ln and rm after mktemp (two more processes per dispatch call); a noclobber redirect (set -C) onto the reserved name plus .lock would publish the lock exclusively without starting a process.
- When ln finds an existing checkpoint-<id>.lock (id reused after an earlier reserved file was removed), dispatch warns state-unavailable instead of retrying; one retry with a fresh reservation would remove that failure, which already fails safe and is negligibly rare.
- An interrupt between mktemp and rm leaves an empty file with no extension in the private hook state directory; nothing scans the directory, but a comment would make the leftover explicit.

## Improvement Proposals (T-03)
### Do Now
- scripts/portability-scan.py: inside a bare arithmetic command `(( … ))`, do not read `<<` as a here-document operator. Today `(( y = x << 2 ))` sets a pending here-document with delimiter `2`, so the rest of the file is never scanned (silent guard bypass; reproduced with a following `nproc` line). Add a failing edge line first (`(( y = x << 2 ))` followed by `nproc` → `nproc` reported), then track `((` at command position as an arithmetic frame. Recorded in batch mode for /execution-finalize review; not applied.
### Do Later
- Run shellcheck -S warning on any shell file touched by the portability work once shellcheck is available (not installed on this host).
- Rerun the five portability checks in the Linux container during the task-level AC-15 regression.
- Spec decision on extending the banned-form list: clustered stat options (`stat -Lc`), `date --date`, and path-qualified commands (`/usr/bin/timeout`), which the exact list in the spec does not cover today.
- Lex partly quoted here-document delimiters (`<<E"OF"` → delimiter `EOF`) and `case` patterns inside `$( … )` (the pattern's `)` currently closes the substitution), both of which can hide later commands.
### Optional
- Do not report a function definition whose name is a banned word (`timeout() { …; }` is reported as `timeout`); its call sites are still reported.
- Handle nested escaped backquotes (echo `echo \`nproc\``), currently not scanned.
- The allow marker regex accepts `#portability: allow x` without the space the spec shows; tighten or document.
- Split the 122-character name expression in `open_dollar` for readability.

## Improvement Proposals (T-04)
### Do Now
- tests/validator-fixture-portability.py scenario_status: the "fractional bound" case runs `true` under a 0.5 s bound, and a cold first exec of an unsigned coreutils `true` takes 0.28–0.39 s (1 expiry in 20 fresh-copy runs). Keep a fractional bound but widen the margin, e.g. `2.5`, recorded as a test amendment that blames the test's timing margin (asserted status unchanged). Recorded in batch mode for /execution-finalize review; not applied.
### Do Later
- Run shellcheck -S warning on scripts/validate-contracts.sh and tests/hook-timing.sh changes once shellcheck is available (not installed on this host).
- Rerun the five bounded-run, identity-locale and source-form checks in the Linux container during the task-level AC-15 regression.
### Optional
- scripts/run-with-timeout.py: make the signal handler avoid Popen.wait() (e.g. set a flag or use os.killpg plus os.waitpid directly) so a HUP/INT/TERM arriving while the main thread holds Popen's waitpid lock cannot deadlock; block the forwarded signals around Popen (signal.pthread_sigmask) so a signal before install_forwarding cannot orphan the group.
- tests/validator-fixture-portability.py BARE_TIMEOUT: also match `timeout` followed by a quoted or variable bound, `--`, or an option with a separate argument (`-s KILL`), and report `stat --format`; neither form is present today.

## Improvement Proposals (T-05)
### Do Now
- scripts/validate-contracts.sh acceptance_stop_owned and acceptance_record_group: run every `ps` call with `LC_ALL=C` (both the table/marker listing in the helper and the `ps -o lstart=` recorder). `lstart` follows LC_TIME (ru_RU.UTF-8 prints a localized date; ISO8859-5 prints non-UTF-8 bytes). In a non-UTF-8 locale the helper's `.decode()` raises, the row is dropped, a recorded leader then reads as absent (group owned despite a different identity) and the ancestor chain can break. Test first: a recorded-groups case under a non-UTF-8 locale where a live leader with another identity must not be signalled. Recorded in batch mode for /execution-finalize review; not applied.
### Do Later
- scripts/check-run-tests.py: validator fixture checkouts must copy scripts/physical-tmpdir.sh (every scheduler/job-count fixture exits 2 today, on macOS and Linux), and fixture_processes must not require /proc; then rerun the scheduler classes on Linux for AC-15 (regression introduced with the physical temporary directory helper; affects run-tests.sh coverage).
- Run shellcheck -S warning on the changed validator regions once shellcheck is available.
- Rerun the five acceptance cleanup checks in the Linux container during the task-level AC-15 regression.
### Optional
- environment_marks: when `ps -E` fails, return "unknown" and do not cache False in `marks` for the rest of the call; consider one stderr note when marker reading is unavailable (procps without /proc).
- Add an observable check that the helper never signals its own `ps` children (the current frozen set cannot see that protection; the mutation only shows as a 7 s timeout).
- acceptance_record_group reads only the first line of /proc/<pid>/stat; a comm with a newline would give a wrong identity. Read the whole file, as the Python helper does.

## Improvement Proposals (T-06)
### Do Now
None
### Do Later
- Run shellcheck -S warning on read_result_uptime_ms in scripts/validate-contracts.sh once shellcheck is available.
- Rerun the four result-timing checks (native and fallback modes) in the Linux container during the task-level AC-15 regression run.
### Optional
- scripts/validate-contracts.sh read_result_uptime_ms: fix the clock source (/proc/uptime or EPOCHREALTIME) for the run when timing is enabled, so a mid-run failure to read /proc/uptime omits the time_ms line instead of mixing the uptime and epoch clocks. Test first: a harness whose uptime file disappears between two results must print no wrong time_ms.

## Improvement Proposals (T-07)
### Do Now
None
### Do Later
- After task-level AC-04 runs under the stock macOS PATH, recheck the "GNU coreutils are not required" statements in docs/USAGE.md and .ai/context/environment.md and the in-flight note in .ai/memory/architecture.md; correct them if the scripts/check-run-tests.py fixture repair changes the prerequisites.
### Optional
- Correct the T-07 `green:` note "the edit keeps the line count" to "adds one line below the pinned line 256" (hunk 260,18 → 260,19).

## Contract Check
contract-format: exact

### Invariants
| Invariant | Status |
|-----------|--------|
| Every fixture and child of the three entry points sees one physical `TMPDIR` without trailing or doubled slashes. | PASS: recheck 2026-12-10 — tests/physical-tmpdir.py scenarios exit 0 under the stock macOS PATH; scripts/check-run-tests.py fixtures now copy scripts/physical-tmpdir.sh (RUNNER_FILES :109-110, copy_tmpdir_helper :6450-6454 used at :6468, :6494, :7759) and scripts/check-context-tiering.py:3159-3160; Linux run-tests-suite and context-tiering units pass |
| Shipped shell code in `hooks/*.sh` and `scripts/*.sh` (except the validator) contains no banned form without an allow marker. | PASS: recheck — repository scan exit 0 with the arithmetic-command fix (scripts/portability-scan.py:350-352); finding tuples identical to the previous scanner on all 58 shell files; PORTABILITY [PASS] on macOS and Linux |
| The validator source guard, its manifest digest and the runtime oracle match the committed source at every branch tip. | PASS: recheck — every fix branch tip re-pinned and verified by its reviewer (guard pass, oracle 26 OK); final tip e0f340f0 guard pass, oracle 26 OK, macOS validator 925/0/2, Linux validator 925/0/2 |
| The run-log schema and hook inputs, outputs and exit codes are unchanged on both hosts. | PASS: hook diff limited to wc -c sizing and mktemp+ln lock reservation with the same checkpoint name; tests/log-step-hook.sh 41/41 with physical TMPDIR under stock PATH; hook, run-log and timing checks keep [PASS] on Linux (no main [PASS] name lost) and pass on macOS |

### Acceptance Criteria
| Criterion | Status |
|-----------|--------|
| AC-01: under macOS default `TMPDIR`, a validator fixture registry line begins with `/private/var/` and contains no `//`. | PASS: tests/physical-tmpdir.py validator-fixture exit 0 under stock PATH, raw default TMPDIR; validator check [PASS] |
| AC-02: with `TMPDIR` unset, children of `scripts/sync.sh --stage <empty dir>` see the resolved `/tmp`, and the staged `XDG_CONFIG_HOME` begins with it. | PASS: tests/physical-tmpdir.py unset-stage exit 0 under stock PATH |
| AC-03: with `TMPDIR=/nonexistent` or a mode-0555 directory, each entry point prints the REQ-02 line, no `[PASS]`/`[FAIL]` line, and exits 2, 3 and 1. | PASS: tests/physical-tmpdir.py unusable exit 0 under stock PATH |
| AC-04: under the stock macOS PATH, `bash scripts/validate-contracts.sh` reports `Failed: 0` on macOS 26. | PASS: recheck — final tip on macOS 26.3, stock PATH, physical TMPDIR: Passed 925, Failed 0, Skipped 2, exit 0 (t15/validator.log); same result at every fix tip |
| AC-05: under the stock macOS PATH, `bash scripts/sync.sh --stage <empty dir>` exits 0 on macOS 26. | PASS: exit 0, preflight 925/0/2, staged .claude and .codex outputs |
| AC-06: under the stock macOS PATH, the hook records the fixture's skill and stderr lacks `transcript-evidence`. | PASS: test_native_hook_adapter_acceptance [PASS]; tests/log-step-hook.sh 41/41 with physical TMPDIR. Standalone runs with the raw /var/folders TMPDIR fail 2 tests identically on main (existed before the task) |
| AC-07: the portability scanner exits 1 with one `<file>:<line>: <form>` per banned-form fixture line. | PASS: tests/portability-guard.py banned exit 0 under stock PATH |
| AC-08: the portability scanner exits 0 on the allowed fixture root and the repository, and the validator check passes. | PASS: allowed scenario exit 0, repository scan exit 0, PORTABILITY check [PASS] on macOS and Linux |
| AC-09: the identity scan under `LC_ALL=en_US.UTF-8` over a `0xFF` file does not print `Identity scan failed`. | PASS: tests/validator-fixture-portability.py identity-locale exit 0 under stock PATH |
| AC-10: on macOS, a worker's sleeping child and grandchild are not alive within 10 s after the scheduler ends the worker. | PASS: tests/acceptance-cleanup.py worker-descendants exit 0 under stock PATH |
| AC-11: with no `/proc` and no `ps`, cleanup prints exactly one `WARNING: acceptance cleanup unavailable:` line and no `Traceback`. | PASS: tests/acceptance-cleanup.py unavailable exit 0 under stock PATH |
| AC-12: fixture Git reports `maintenance.auto=false` and `gc.auto=0` (already met on main). | PASS: test_fixture_git_disables_automatic_maintenance ok in all five tests/git-rails.sh runs (Apple Git 2.50.1) |
| AC-13: on macOS with Git ≥ 2.47, `test_git_rails_acceptance` passes 5 consecutive runs. | PASS: recheck — after the budget fixture margin fix, 5 consecutive tests/git-rails.sh runs under the stock macOS PATH with Git 2.50.1, 2338 tests OK each (t13/run-1..5.log); per-read headroom about 0.9 s |
| AC-14: `docs/USAGE.md` and `.ai/context/environment.md` state the macOS 26 baseline, the five prerequisites, the harness PATH requirement, and no GNU coreutils or manual `TMPDIR`. | PASS: docs/USAGE.md:263-276 and .ai/context/environment.md:75-84 state each fact; no coreutils prerequisite or TMPDIR export remains |
| AC-15: on Linux, the `[PASS]` set after the change is a superset of the set before, with `Failed: 0` after. | PASS: recheck — Linux ubuntu:24.04 containers on history-bearing clones: main 0bc77b97 Passed 902 Failed 0; tip fff663b5 Passed 925 Failed 0; main [PASS] set is a subset of the tip set (0 lost, 23 added) |
| AC-16: under the stock macOS PATH, `bash scripts/run-tests.sh` exits 0 with a passing coverage verdict and `scripts/test-conditions.json` unchanged. | PASS: as amended by owner decision run-tests-linux-only (REQ-14/AC-16) — under the stock macOS PATH `bash scripts/run-tests.sh` exits 3 with `ERROR: Linux is required` (T-10 test test_a_host_without_a_boot_clock_still_reports_the_platform; recheck observed exit 3 in 0.13 s); docs state the Linux requirement; scripts/test-conditions.json unchanged |
| AC-17: `scripts/run-with-timeout.py` exits 124 within 3 s for `sleep 5` bound 1 with no `sleep` left, 7 for `sh -c 'exit 7'` bound 5, and 2 for bounds `0` or `x`. | PASS: 124 in 1.04 s with 0 sleep left, 7, 2, 2 under stock PATH; timeout-expiry/status/usage scenarios exit 0 |
| AC-18: on macOS a `setsid` child is gone within 10 s after the final sweep, the interrupt sweep clears recorded groups, and a mismatched leader identity is not signalled. | PASS: tests/acceptance-cleanup.py session-child, interrupt-sweep, recorded-groups exit 0 under stock PATH |
| AC-19: on macOS with `ORCHESTRAIL_TEST_TIMINGS=1`, a 1 s group records at least 900 ms and a 1 s check reports `time_ms` of at least 900. | PASS: tests/result-timing.py group-duration, result-duration, clock-values, disabled exit 0 under stock PATH |
| AC-20: under the stock macOS PATH with isolated `HOME`/`XDG_*`, `scripts/setup-new-project.sh` exits 0 and the project's rule skill links resolve. | PASS: exit 0 on a new Git project; 124 skill links, 0 broken, 75 rule-* links with SKILL.md; HOME seeded with the staged deployment |

### Off-limits
| Constraint | Status |
|------------|--------|
| Changing `scripts/deploy-skills.py`'s canonical registry check. | PASS: scripts/deploy-skills.py byte-identical to main |
| Changing any Linux check result, run-log value or hook output (REQ-13). | PASS: recheck — Linux history-bearing clones, scripts/run-tests.sh: main 26 passed / 1 not passed (golden-runs) / 12 coverage violations; final tip e0f340f0 identical units and the identical 12 coverage violations (0 new, 0 removed); validator [PASS] superset (AC-15). An intermediate tip failed the contract-validator unit under the runner's subreaper (zombie counted as alive) — fixed as issue #13 |
| Adding conditions or `max_extra_skips` to `scripts/test-conditions.json`. | PASS: scripts/test-conditions.json byte-identical to main (sha256 8158ded1…) |
| Requiring GNU coreutils, GNU `timeout`, `gawk` or GNU `sed` anywhere in the shipped runtime or validator. | PASS: stock PATH resolves no timeout/gawk/gsed; full validator, sync --stage and all focused scenarios pass on it; portability scan exit 0 |
| Signalling a process whose recorded group leader has a different start identity. | PASS: recorded-groups scenario exit 0 under stock PATH; ownership requires the recorded identity (scripts/validate-contracts.sh acceptance_stop_owned) |
| Pipeline identifiers in product code, tests, commits, branches or pull request text. | PASS: no T-NN, task-0NN, ADR-NNNN, REQ/AC ids or attribution in added product and test lines; branch names carry none; commit and pull request text written by the orchestrator under the same rule |

### Check Findings
- critical (Off-limits REQ-13) — scripts/check-run-tests.py on Linux and macOS: ValidatorFixture.copy (:6456-6458) and RUNNER_FILES (:108) omit scripts/physical-tmpdir.sh, so validator fixtures exit 2 and runner fixtures exit 3; Linux main OK (36) vs HEAD failures=70, errors=1; run-tests coverage +161 run-tests-suite violations.
- important — scripts/run-tests.sh (stock macOS PATH): exit 1; scripts/run-tests.py:2018 uses time.CLOCK_BOOTTIME (Linux-only), AttributeError before any test; engine also reads /proc (:178, :1808-1957, :2104).
- important — scripts/check-run-tests.py:3110-3114 fixture_processes lists /proc; FileNotFoundError on macOS.
- important — .ai/memory/architecture.md "Current inventory" sentence says 17 shell and 92 Python files; tree has 18 and 94; check-capture-output.py, check-context-pack.py and check-scoped-verification.py inventory tests fail.
- important — tests/git-rails.sh (stock macOS PATH): run 3 of 5 exit 1, test_wall_clock_budget_is_limit_exceeded 2.104 s < 4.5; timing margin from before this task (1.5 s fake read vs 2.0 s GIT_READ_SECONDS).
- important — Linux full validator at HEAD: Failed 1 (identity ledger baseline commit unavailable in a history-less copy; same at main); `Failed: 0` unproven without a history-bearing checkout.
- optional — tests/log-step-hook.sh run standalone with the raw macOS TMPDIR fails 2 tests; identical on main; passes with a physical TMPDIR.
Evidence logs: session scratch directory vc/ (not durable).

Recheck 2026-12-10 (after fixes T-08..T-15): every finding above is resolved — critical REQ-13 (#1, #2, #13), run-tests macOS (#3 amended to exit 3), /proc reads in fixtures (withdrawn with the Linux-only runner), architecture counts (#5), git-rails margin (#6), Linux baseline on history (#8). The optional hook-suite finding stays deferred (#12). No unresolved critical or important contract finding.

### Critical Failures Decision: continue-marked
source: delegated delivery decision — the code review already ran; the critical Off-limits failure is carried into the issue list as critical and must be fixed and rechecked before validation completes.
verification: review task contract none — unavailable

## Code Review

### Findings
1. critical — scripts/check-run-tests.py:108 (`RUNNER_FILES`), :6456-6458 (`ValidatorFixture.copy`), :6423-6434 (`assemble_validator`): fixture checkouts copy scripts/run-tests.sh or scripts/validate-contracts.sh without scripts/physical-tmpdir.sh, which both entry points now run first, so every launcher fixture exits 3 and every validator fixture exits 2 on Linux and macOS (reproduced: ExitCodeTest 2 failures; ValidatorFocusedFlagTest passes vacuously). `fixture_processes`/`process_table` (:3103-3126) also read /proc unconditionally and fail on macOS. Breaks AC-16 and the Linux run-tests baseline. Severity raised from the T-05 Do Later entry.
2. critical — scripts/check-context-tiering.py:3159-3162 (`ReferenceDeploymentFixture.setUp`): copies sync.sh and siblings into a fixture source without scripts/physical-tmpdir.sh, so sync.sh exits 1 before deployment (reproduced 4/5 ReferenceDeploymentTests). Not recorded by any leaf; Linux run-tests regression.
3. important — scripts/check-context-tiering.py:406 (also scripts/check-controller-step.py and scripts/check-context-pack.py): fixture subprocesses pin PATH=/usr/bin:/bin; on macOS 26 /usr/bin/python3 is 3.9.6, so measure-context.sh exits 3 and ReferenceDeploymentTests fail 5/5. Pre-existing, but AC-16 requires scripts/run-tests.sh to exit 0 under the stock macOS PATH and no leaf owns these units.
4. important — .ai/context/environment.md:75-83, .ai/context/runbook.md:15-16, docs/USAGE.md:263-268 call the host verified without GNU coreutils while scripts/run-tests.sh fails on it and AC-04/AC-16 have no recorded pass. Severity raised from the T-07 Do Later entry; recheck after the fix-tasks.
5. important — scripts/portability-scan.py: `(( y = x << 2 ))` followed by `nproc` reports nothing (rest of file read as a here-document body). Independent reproduction of the T-03 Do Now; severity unchanged.
6. optional — scripts/validate-contracts.sh:1003-1019 and the acceptance_run_workers end path: an unrecorded worker group (identity unreadable at record time) is stopped as a bare PGID after `wait -n` reaped the worker; a narrow PID-reuse window remains. Consider skipping the per-worker stop for unrecorded groups and relying on the environment marker.
7. optional — scripts/run-with-timeout.py:5-8,60: the docstring says stdin passes through unchanged, but the child runs in a new session, so terminal reads get EIO/SIGTTIN; state the limitation.

### Summary
2 critical, 3 important, 2 optional. The physical-TMPDIR helper, portable hook, acceptance cleanup and timing changes are consistent with ADR-0043 and principle P6, and the signalling guard holds for recorded groups. The blocking problem is cross-leaf: two test-suite fixtures copy an entry point without scripts/physical-tmpdir.sh and break scripts/run-tests.sh on both hosts; a pre-existing /usr/bin:/bin PATH pin keeps AC-16 out of reach on macOS, so the documentation's "verified" claims are premature until the fixes land. Runbook check `test` was not executed by the reviewer (concurrent contract run supplies it).
verification: review task review none — unavailable

### Recheck
2026-12-10, independent reviewer on 0bc77b97..fff663b5 plus the expiry liveness fix review:
- 1 critical — resolved (scripts/check-run-tests.py:109-110, :6450-6454, :6468, :6494, :7759); the /proc part withdrawn with the Linux-only runner.
- 2 critical — resolved (scripts/check-context-tiering.py:3159-3160).
- 3 important — withdrawn, consistent with the owner decision (PATH-pinned suites run only under the Linux runner).
- 4 important — resolved for docs/USAGE.md:263-272, .ai/context/environment.md:75-87, .ai/context/runbook.md:14-17; new finding A (stale run-tests claim in .ai/memory/architecture.md) → issue #14.
- 5 important — resolved (scripts/portability-scan.py:350-352); related rarer forms → issue #15 (deferred).
- 6, 7 optional — deferred (#10, #11).
- New: Linux runner regression in the expiry scenario (zombie counted as alive) → issue #13, fixed and reviewed; test cleanup SIGKILL without identity check → issue #16 (deferred).
Result: no unresolved critical finding; the one important finding (#14) is resolved by the validation-finalize knowledge update.

## Issue List
split: automatic — /spec-run override under /deliver-spec (critical and important approved, optional deferred)

### Approved
1. Restore the run-tests validator and runner fixtures — copy the physical TMPDIR helper and read processes portably
    Reason: critical (Off-limits REQ-13, review 1): scripts/check-run-tests.py RUNNER_FILES :108, ValidatorFixture.copy :6456-6458 and assemble_validator :6423-6434 omit scripts/physical-tmpdir.sh (Linux main OK (36) vs HEAD failures=70, errors=1; +161 run-tests-suite coverage violations); fixture_processes/process_table :3103-3126 list /proc (FileNotFoundError on macOS). Solution: copy the helper into every fixture checkout of an entry point; read the process table through a portable source.
    Resolved: T-08 (PR #280) — helper copied into every fixture checkout; Linux run-tests-suite unit passes at the tip.
2. Restore the reference deployment fixture — copy the physical TMPDIR helper with sync
    Reason: critical (review 2): scripts/check-context-tiering.py:3159-3162 copies sync.sh without scripts/physical-tmpdir.sh, so sync.sh exits 1 (4/5 ReferenceDeploymentTests). Solution: copy the helper into the fixture source.
    Resolved: T-09 (PR #281) — context-tiering unit passes on Linux at the tip.
3. Make the test runner engine portable to macOS — clocks and process reads
    Amended 2026-12-09 (owner decision run-tests-linux-only): the runner stays Linux-only; the fix makes run-tests.sh exit 3 with ERROR: Linux is required on macOS instead of an AttributeError. REQ-14/AC-16 amended accordingly (spec sync records it).
    Reason: important (AC-16): scripts/run-tests.py:2018 time.CLOCK_BOOTTIME raises AttributeError on macOS before any test (exit 1 under stock PATH); /proc reads at :178, :1808-1957, :2104. Solution: use a portable clock fallback and a ps-based process source where /proc is absent, keeping Linux values unchanged.
    Resolved (as amended): T-10 (PR #282) — run-tests.sh exits 3 with ERROR: Linux is required on macOS.
5. Update the architecture inventory counts for the three new scripts
    Reason: important (Off-limits REQ-13 contributor): .ai/memory/architecture.md "Current inventory" states 17 shell and 92 Python files; the tree holds 18 and 94; three inventory tests fail on any host. Solution: correct the sentence (orchestrator knowledge delta).
    Resolved: T-12 (PR #283) — 18 shell / 94 Python; inventory tests pass.
6. Widen the git-rails wall-clock budget fixture margin
    Reason: important (AC-13): tests/git-rails.sh run 3 of 5 failed test_wall_clock_budget_is_limit_exceeded (2.104 s < 4.5): the fake git sleeps 1.5 s (tests/git-rails.sh:5095-5100) against GIT_READ_SECONDS 2.0 (hooks/git_rails.py:61), so slow process start trips the per-read timeout. Solution: make the fixture deterministic against the per-read bound without changing the hook.
    Resolved: T-13 (PR #284) — 5/5 consecutive tests/git-rails.sh runs pass on macOS.
7. Close the portability scanner arithmetic-shift bypass
    Reason: important (review 5; T-03 Do Now): `(( y = x << 2 ))` makes scripts/portability-scan.py treat the rest of the file as a here-document body, hiding a later banned form. Solution: do not start a here-document inside arithmetic contexts.
    Resolved: T-14 (PR #285).
8. Prove the Linux validator baseline on a history-bearing checkout
    Reason: important (AC-15): HEAD 924/1/2 in a history-less copy (identity ledger baseline commit unavailable, same at main). Solution: rerun main and the final tip from git clones with history; recheck after fixes 1–7.
    Resolved: T-16 — main 902/0, tip 925/0 on history-bearing Linux clones; [PASS] superset; recorded and reviewed.
9. Recheck the macOS host documentation claims after the fixes
    Assigned 2026-12-09: the Linux-only runner statement is written by T-12; the remaining claims are rechecked after the fixes.
    Reason: important (review 4): docs/USAGE.md:263-268, .ai/context/environment.md:75-83 and .ai/context/runbook.md:15-16 call the host verified while AC-13/AC-16 fail. Solution: keep the claims only once AC-04, AC-13 and AC-16 pass; otherwise narrow them.
    Resolved: T-12 (PR #283) plus recheck; architecture memory claim tracked as #14.
13. Treat a zombie as ended in the bounded-run expiry scenario
    Reason: critical (Off-limits REQ-13; task review recheck, Linux runner comparison 2026-12-10): Linux history-bearing clone, scripts/run-tests.sh unit contract-validator fails twice at the tip (test_bounded_run_expiry_kills_the_process_group: grandchild in group: processes from the run still alive after expiry) and passes on main; scripts/run-tests.py:2005 makes the runner a child subreaper, so the killed grandchild stays a zombie and tests/validator-fixture-portability.py:64-71 alive() counts it. Solution: exclude zombies as tests/acceptance-cleanup.py:94-104 does.
    Resolved: T-15 (PR #286) — Linux run-tests at the tip matches main.
14. Replace the stale macOS run-tests claim in the architecture memory
    Reason: important (task review recheck finding A): .ai/memory/architecture.md "macOS native host support" section says the fixtures still need repair before scripts/run-tests.sh passes under the stock macOS PATH, contradicting the Linux-only runner decision and the repaired fixtures. Solution: state the Linux-only runner and the validated status (fix T-16).

### Deferred
4. Stop pinning fixture PATH to the system directories only
    Status: withdrawn
    Reason: withdrawn 2026-12-09 by owner decision run-tests-linux-only — these suites run only under the Linux runner, where the pin resolves a supported Python; fix T-11 never started. Original: important (AC-16, review 3): scripts/check-context-tiering.py:406, scripts/check-controller-step.py and scripts/check-context-pack.py pin PATH=/usr/bin:/bin, which yields Python 3.9 on macOS 26, so measure-context.sh exits 3. Solution: build the fixture PATH from the resolved prerequisite interpreters ahead of the system directories.
10. Avoid stopping an unrecorded acceptance worker group by bare PGID
    Status: deferred
    Reason: optional (review 6): narrow PID-reuse window after `wait -n`; the environment marker sweep still applies. Deferred by the automatic split.
11. Document the run-with-timeout terminal stdin limitation
    Status: deferred
    Reason: optional (review 7): docstring wording only. Deferred by the automatic split.
12. Make the standalone hook suite pass with the raw macOS TMPDIR
    Status: deferred
    Reason: optional (contract check): two tests fail identically on main; the three entry points normalise TMPDIR. Deferred by the automatic split.
15. Read shifts in array subscripts and $[ ] as arithmetic in the portability scan
    Status: deferred
    Reason: optional (scanner review F1 and recheck B): `a[x<<2]=1`, `y=$[ x << 2 ]` still open a here-document and `((cmd) )` is now read as arithmetic; none appear in shipped shell code. Unquoted `let y=x<<2` existed before. Deferred by the automatic split.
16. Check identity before the test cleanup SIGKILL
    Status: deferred
    Reason: optional (recheck C): tests/validator-fixture-portability.py and tests/acceptance-cleanup.py SIGKILL surviving recorded PIDs without a start-identity check; reached only when a test already fails. Deferred by the automatic split.

## Final Verification
verification-record: {"observed_at":"2026-12-09T23:15:00+00:00","provenance":"orchestrator-run commands with independent reviewer re-checks of the raw logs (task review recheck; per-fix validators; Linux baseline reviewer)","coverage":"full stack 0bc77b97..b7428b06 (product tree identical to e0f340f0; later commits change only knowledge records) (all product and test changes, fixes for issues 1-3, 5-7, 13); later commits change only knowledge records. macOS 26.3 stock PATH full validator; Linux ubuntu:24.04 history-bearing clones: full validator on main and fff663b5, run-tests on main and e0f340f0 (its contract-validator unit runs the full validator on the e0f340f0 tree). run-tests exits 1 on Linux at both main and the tip because golden-runs fails identically on both (pre-existing); on macOS it exits 3 with ERROR: Linux is required as amended (D-05). Limits: one macOS host; Linux in containers.","source_tips":{".":"b7428b065000e50c593f1a8e75d68917aa3c8b0e"},"commands":[{"argv":["bash","scripts/validate-contracts.sh"],"exit_code":0,"stdout":"macOS 26.3 stock PATH, physical TMPDIR, clean clone at b7428b06: Passed: 925, Failed: 0, Skipped: 2; All required contracts valid.","stderr":""},{"argv":["bash","scripts/validate-contracts.sh"],"exit_code":0,"stdout":"macOS 26.3 stock PATH, physical TMPDIR, tree e0f340f0: Passed: 925, Failed: 0, Skipped: 2; All required contracts valid.","stderr":""},{"argv":["bash","scripts/validate-contracts.sh"],"exit_code":0,"stdout":"Linux history clone fff663b5: Passed: 925, Failed: 0, Skipped: 2","stderr":""},{"argv":["bash","scripts/validate-contracts.sh"],"exit_code":0,"stdout":"Linux history clone main 0bc77b97: Passed: 902, Failed: 0, Skipped: 2","stderr":""},{"argv":["comm","-23","/private/tmp/claude-502/s/795621702916/scratchpad/pass-main.txt","/private/tmp/claude-502/s/795621702916/scratchpad/pass-tip.txt"],"exit_code":0,"stdout":"","stderr":""},{"argv":["diff","/private/tmp/claude-502/s/795621702916/scratchpad/units-main.txt","/private/tmp/claude-502/s/795621702916/scratchpad/units-tip3.txt"],"exit_code":0,"stdout":"","stderr":""},{"argv":["diff","/private/tmp/claude-502/s/795621702916/scratchpad/cov-main.txt","/private/tmp/claude-502/s/795621702916/scratchpad/cov-tip3.txt"],"exit_code":0,"stdout":"","stderr":""},{"argv":["bash","tests/git-rails.sh"],"exit_code":0,"stdout":"macOS stock PATH at ae0668c5, 5 consecutive runs: Ran 2338 tests, OK (skipped=1) each","stderr":""}]}
earlier-attempts: Linux run-tests at fff663b5 failed the contract-validator unit twice (expiry scenario counted a zombie under the runner's subreaper) — fixed by issue #13; Linux run-tests first attempt at fff663b5 exited 3 for a missing pytest in the container (environment, rerun with pytest).

## Deferred
- #10 Avoid stopping an unrecorded acceptance worker group by bare PGID — optional [source: issues]
- #11 Document the run-with-timeout terminal stdin limitation — optional [source: issues]
- #12 Make the standalone hook suite pass with the raw macOS TMPDIR — optional [source: issues]
- #15 Read shifts in array subscripts and $[ ] as arithmetic in the portability scan — optional [source: issues]
- #16 Check identity before the test cleanup SIGKILL — optional [source: issues]
- #4 Stop pinning fixture PATH to the system directories only — withdrawn by owner decision run-tests-linux-only; its fix T-11 never started; not outstanding scope [source: issues]

## Spec Sync
sync: complete
synced_at: 2026-12-09T22:30:00+00:00
deltas: 1 (implemented-differently: 1, not-implemented: 0, implemented-beyond: 0)
spec: .ai/specs/031-macos-native-host-support.md
authority: orchestrated /validation-finalize under /spec-run (delivery child) after the contract and review recheck found no unresolved critical finding; auto-mode applied the owner decision run-tests-linux-only (S-01, REQ-14/AC-16); every other criterion spec-was-right

## Fix-Tasks
fixes-created: complete
fixes-count: 9
Created: T-08-fix-run-tests-fixtures, T-09-fix-reference-deployment-fixture, T-10-fix-portable-test-runner, T-11-fix-fixture-interpreter-path, T-12-fix-inventory-counts, T-13-fix-git-rails-budget-margin, T-14-fix-scanner-arithmetic-shift, T-15-fix-expiry-zombie-liveness, T-16-fix-linux-baseline-evidence

### Fix Classification

| Issue | Severity | Gate 1 | Gate 2 | Gate 3 | Gate 4 | Grouping | Branch |
|-------|----------|--------|--------|--------|--------|----------|--------|
| #1 Restore the run-tests validator and runner fixtures — copy the physical TMPDIR helper and read processes portably | critical | pass (1 file) | pass | pass (test code) | pass | dedicated | T-08-fix-run-tests-fixtures |
| #2 Restore the reference deployment fixture — copy the physical TMPDIR helper with sync | critical | pass (1 file) | pass | pass (test code) | pass | dedicated | T-09-fix-reference-deployment-fixture |
| #3 Make the test runner engine portable to macOS — clocks and process reads | important | pass (2 files) | pass | fail (runner behaviour on macOS) | pass | dedicated | T-10-fix-portable-test-runner |
| #4 Stop pinning fixture PATH to the system directories only | important | pass (3 files) | pass | pass (test code) | pass | shared | T-11-fix-fixture-interpreter-path |
| #5 Update the architecture inventory counts for the three new scripts | important | pass (1 file) | pass | pass | pass | shared | T-12-fix-inventory-counts |
| #6 Widen the git-rails wall-clock budget fixture margin | important | fail (test plus 4 re-pinned inventory files) | pass | pass | pass | dedicated | T-13-fix-git-rails-budget-margin |
| #7 Close the portability scanner arithmetic-shift bypass | important | fail (scanner, test plus re-pinned inventory files) | pass | pass | pass | dedicated | T-14-fix-scanner-arithmetic-shift |
| #8 Prove the Linux validator baseline on a history-bearing checkout | important | pass (no source file) | pass | pass | pass | shared | T-16-fix-linux-baseline-evidence |
| #9 Recheck the macOS host documentation claims after the fixes | important | pass (3 files) | pass | pass | pass | shared | T-12-fix-inventory-counts |
| #13 Treat a zombie as ended in the bounded-run expiry scenario | critical | fail (test plus re-pinned inventory files) | pass | pass | pass | dedicated | T-15-fix-expiry-zombie-liveness |
| #14 Replace the stale macOS run-tests claim in the architecture memory | important | pass (1 file) | pass | pass | pass | shared | T-16-fix-linux-baseline-evidence |

Shared groups #4 and #5 are separate one-issue groups: different components and criteria sets.
Issue #4's fix T-11 is withdrawn (owner decision run-tests-linux-only; #4 moved to Deferred). #8 and #14 share T-16: the Linux baseline evidence and the architecture memory statement of the Linux-only runner, both knowledge records.
