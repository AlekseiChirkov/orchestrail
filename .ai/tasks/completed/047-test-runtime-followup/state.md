spec_path: .ai/specs/completed/047-test-runtime-followup.md
contract_version: 0.9.0
flow: full
base_branch: main
branch_model: per-composite

## Phases
- discovery: complete
- execution: complete
- validation: complete
- finalization: complete

## Task Analysis

### Goal
Share read-only inventory setup, preserve coverage and clarify runner guidance.

### Affected Parts
Read scripts/check-inventory-amendment.py to verify validator reconstruction
and independent mutable inputs. Read scripts/check-run-tests.py for documentation
and signal checks, scripts/run-tests.py for precedence, docs/USAGE.md and
scripts/README.md for the two exit tables. Read ADR-0040 for the planning limit.

### Assumptions
- Full flow required by the delivery binding. Quick checks fail on file count
  and a new reconstruction invariant. Runner behavior and schema stay unchanged.
- Discovery context includes architecture, state, principles and decision index.
  Preserve P4 single-writer ownership, P7 test-first delivery and P9 measured evidence.
- The historical acceptance series remains pinned. Current macOS is not a reference
  host. The portfolio owner publishes the original archive after verification.
- Review round 1 scored 92. Round 2 scored 100 after clarifying comparison
  precedence and citing both tables. Independent critic found no remaining issues.
  Readiness checks pass for goal, scope, requirements, traceability, binary
  criteria, timing, interfaces, boundary cases, ambiguity resolution, absence
  of blockers, source locations, language, leaf count and independent review.

## Open Questions (batch)
None

## Decomposition
- decomposition: complete
- subtasks: T-01

## Solution Design

### Autonomous Decision
| Variant | Simplicity | Reversibility | Codebase fit | Testability | Blast radius | Total |
|---|---|---|---|---|---|---|
| Class-scoped immutable validator | 5 | 5 | 5 | 5 | 5 | 25 |
| Persistent cross-run cache | 2 | 3 | 2 | 3 | 2 | 12 |

Share immutable text for one class. A persistent cache adds invalidation and
concurrency risks without an identified need. ADR-0040 names shared setup as
a reserve lever. Test mutation isolation and retain every existing check.

### Off-limits
- No test removals, waiver changes, scheduling changes or historical receipt edits.

### Invariants
- Keep independent files, nested mutable inputs, original coverage and signal limits.

### Acceptance Criteria
- AC-1 (REQ-1, invariant). Instrument the real fixture. Verify one reconstruction across multiple cases, distinct writable roots and independent amendments. All original inventory tests and mutation checks pass unchanged.
- AC-2 (REQ-2, invariant). Both exit tables distinguish no comparison for a missing baseline from exit 2 on comparison error after all units pass, overriding exit 0 or 4. Keep interruption, failed units and violations separate.
- AC-3 (REQ-3, invariant). Verify setup instructions for both reference interpreters, including the external pip prerequisite and install target.
- AC-4 (REQ-4, invariant). Report before and after reconstruction counts and focused timing on one host. Compare against the 720 s planning target and 900 s ceiling only with eligible evidence. Preserve scheduling, unit membership, skips, signal deadline and coverage baseline.
- AC-5 (REQ-5, invariant). Trace deferred rows and proposal dispositions, including the conditional signal investigation. Preserve original history and identify the source specification for coordinated archive publication.

## Subtask Progress
T-01 | Test runtime and operating guidance | atomic-tests: green | atomic-execution: complete | atomic-validation: complete
  last_action: Both RED scenarios pass. Reconstructed once in the paired setup.
  target_files: scripts/check-inventory-amendment.py, scripts/check-run-tests.py, docs/USAGE.md, scripts/README.md, scripts/run-tests.py
  blocker: none
  notes: tdd: red digest — AmendmentContract.test_cases_share_only_the_reconstructed_source failed once, OperatingDocumentationTest.test_automatic_comparison_errors_and_external_pip_are_documented failed three assertions, each command exited 1 under Python 3.13.18.
         verification: review T-01 check none — full review, ORCHESTRAIL_HOME unavailable
  branch: perf/share-validator-reconstruction
  base_branch: main
  base_commit: 0cb2e87b19cc1f50d8858c19989f7f6f6b697e9c
  commits: 7a7c3b26dbadf51d699b9338a17140362e62905e, b58f826ccf67c9f4efa1955d6296a1e0ad7bf65d, c390ea5a34cc836fb4cb6f736d3bfb01f39e8713, 5c6a07e8fd42745b5638b575f0a1b8c080edd8a9
  pr: https://github.com/AlekseiChirkov/orchestrail/pull/472

## Model Selection
selection-openai: {"decisions":{"T-01":{"confidence":"preliminary","description_sha256":"1e5cd3ae1c9287656f10c0b9acd4ea0a240a322834c3c1c9b0a43b003f598ddf","effort":null,"evidence":["Codex Work fresh worker and follow-up probes","Codex Work inherited worker probe 2026-12-28"],"kind":"session-default","model":null,"observation_date":"2026-12-28","observed_default":null,"provider":"openai","reasons":["No verified candidate with current support and requested effort","Observed permitted session route"],"route_observation":"Codex Work inherited worker probe 2026-12-28","row_sha256":"45a4d271239f8073e8e6df0984b2c528f5eb1e922eaf8c0df9ae5f63e8070a18","status":"selected","unknowns":["verified-effort-support-unconfirmed","inherited-effort","quality-unknown","default-identity-unknown"]}},"provider":"openai","selection":"complete"}

## Deferred work resolution

Source: the original test optimization state at 0cb2e87b, lines 1272–1278.
The original task and acceptance receipts remain unchanged.

1. Planning. ADR-0040 retains 720 s as a target and 900 s as the bound.
   The two historical forecasts (786.8 and 821.8 s) exceeded the target by
   66.8 and 101.8 s. At 10% longer durations the latter reaches 903.98 s.
   The six qualifying historical runs at 268f78e met the ceiling. Later
   662.6 and 675.1 s observations at 7711ddf were integration results, not
   a replacement acceptance series. ADR-0061 covers the Git checks. Use the
   other measured lever, sharing validator reconstruction. Leave scheduling
   intact because a non-reference profile does not establish a better order.
   On macOS arm64 with Python 3.13.18 the same two real cases (schema upgrade
   and contract replacements) took 0.5923 s in setup with two reconstruction
   calls and 0.3230 s with one. Instrumentation wrapped reconstruct_source.
   The 0.2693 s difference measures setup only. No new full-run forecast,
   reference-host pass or fresh 720 s claim follows from it.
2. Comparison errors. Both exit tables explain missing versus unreadable
   inputs. The post-run comparison error replaces only 0 or 4. A violation
   produces 6 after successful units. Failed units and signals prevail.
3. Signal bound. Retain the five-second regression check and one-wave stop
   requirement. The review reported no flake in this case and made change
   conditional on one. The unrelated historical temporary-directory cleanup
   failure supplies no evidence for relaxing the deadline.
4. Provisioning. Document the external pip environment for the 3.14 target.
   The diagnostic also covers interpreters without ensurepip.
5. Proposals. The original batch requested review. The decisions below
   cover each proposal group and preserve the earlier record.

### Proposal review

| Original group | Disposition and reason |
|---|---|
| T-01a | Keep definition diagnostics and operand grammar stable. Extra invalid-input permutations add work outside the measured setup. Reject broader interpreter-flag grammar, reference traversal, duplicate-key paths, exclusion and Git diagnostic changes without evidence of a current manifest error. |
| T-01b, T-05a | Keep the existing relative source and repository working directory used by the bootstrap. Reject changing globals, custom result handling and encoding for hypothetical callers. No current unit demonstrates those requirements. Avoid unrelated import-only edits. |
| T-01c | Bytecode suppression around bootstrap import, lock and report error paths and missing validator records are implemented in run-tests.py. Keep result ordering rather than matching repeated descriptions by text. The launcher delegates detailed status to the engine. |
| T-01d | The smoke suite already exercises concurrent one-wave stopping. Additional timeout, late-handler and subreaper policies change ownership guarantees. Keep the proven limits without an observed failure. |
| T-01e | Keep quiet-host detection conservative, including concurrent suites. Changing rounding, import-time accounting, injected host fallbacks or sample boundaries would affect comparability. No measurement supports changing them here. |
| T-02a | Keep the documented static scan and independent runtime identities. Current check-example.py uses TestCase as an assertion object, not an inherited test class. Broader alias, dynamic method, duplicate, conditional class and shell parsing proposals would change the identity set without an identified omitted current test. The provisioning constant spacing is fixed. |
| T-02b | Preserve strict checks on all baseline history and passing replacements. Neither corrupt history nor missing coverage should pass by fallback. Do not relax validator removal or refactor approval paths for this fixture optimization. |
| T-03 | Keep append semantics for a reused results path. The runner owns fresh output locations. Decline optional wrapper, streaming and comment changes unrelated to the comparison failure. |
| T-04a, T-04b, T-09c | Keep existing annotation and watchdog checks. Do not alter historical interpreter notes, timeout policies, static literal checks or ADR lookup without a reproduced failure. Preserve the prior amendment evidence. |
| T-04c, T-09d | The packet test already rounds the three trailing lines and one newline to whole chunks without a spare chunk. Retain it and avoid cosmetic edits to the old analysis. |
| T-05, T-05b | Keep the original budget record. Never recreate absent inputs as historical observations. The optional hook parser spelling change would add no coverage. |
| T-06 | The digit-length guard and 5,000-digit regression already protect both jobs inputs. Keep exclusive work admission and timeout handling unchanged. Extra RSS sampling fixtures and a new warning for missing memory figures do not reduce the measured bottleneck. |
| T-08 | The accepted series supersedes earlier loaded trials. Preserve the quiet-memory requirement. Approximate end margins from earlier planning runs do not determine acceptance. |
| T-09a | Explain external pip and preserve per-document responsibilities. Keep approval enforcement in the engine. Do not duplicate the full approval matrix in prose tests or rewrite earlier test digests. Acceptance succeeded, so no conditional ADR reversal applies. |
| T-09b | Historical headings were corrected. A new capture cannot authenticate a prior run and a new sanitization tool would not recover absent evidence. |
| T-10-fix-planned-makespan-bound | Record the exact target gaps and sensitivity above. Retain the original decision, checklist and issue wording as historical records. |

## Archive handoff

The portfolio owner will relocate .ai/specs/029-test-suite-optimization.md
to .ai/specs/completed/029-test-suite-optimization.md after integration.
Source SHA-256 at 0cb2e87b is
21ff917a6398b9abb9255f0ccf55d229b807210df85ce0efc516210bf260eb01.
Destination absent at review. Check live links in the roadmap, memory
architecture and progress, ADR index, ADR-0018, ADR-0040 and completed
specifications 035 and 046. Rebase internal links in the moved source.
Preserve historical receipt identities and reconcile the current task pointer.

## Execution Report

The amendment cases repeatedly reconstructed an identical validator. Reuse immutable text once per test class and keep separate writable roots and mutable inputs. Document comparison errors and how to install pytest into an interpreter without pip.

The five inventory cases and fourteen documentation tests passed. Two concurrent inventory reruns hit the existing subprocess timeout at high host load. The full reference timing series was not repeated.

The complete offline Linux contract rerun passed 1,010 checks with zero failures. Two optional private hygiene checks were skipped. The first run hit installation timeouts and lacked a local main branch for the historical audit. The successful rerun used memory-backed temporary files and restored the verified local main reference in the disposable clone, without changing tests or timeouts.

Full review used the native commands because the scoped launcher was unavailable. The optional run log was unavailable. The inherited execution route did not set model or effort overrides. No deployment or release.

## Contract Check
contract-format: exact

### Invariants
| Invariant | Status |
|---|---|
| Keep independent files, nested mutable inputs, original coverage and signal limits. | PASS: Independent review confirmed class-scoped text, fresh deserialization and writable directories, exit precedence and external pip targeting. No scheduler, registration, skip or approval changes. Two additional inventory reruns on an overloaded host timed out in 30-second oracle subprocesses. Preserve the successful five-case run separately. A second independent setup probe observed 2 calls in 1.421 s before and 1 call in 0.652 s after. |

### Acceptance Criteria
| Criterion | Status |
|---|---|
| AC-1 (REQ-1, invariant). Instrument the real fixture. Verify one reconstruction across multiple cases, distinct writable roots and independent amendments. All original inventory tests and mutation checks pass unchanged. | PASS: The amendment suite passed all five cases. A separate paired setup probe observed one reconstruction and separate mutable data. |
| AC-2 (REQ-2, invariant). Both exit tables distinguish no comparison for a missing baseline from exit 2 on comparison error after all units pass, overriding exit 0 or 4. Keep interruption, failed units and violations separate. | PASS: The documentation tests check both exit tables. Source review confirmed that comparison failure replaces only 0 or 4 and that an absent baseline skips comparison. |
| AC-3 (REQ-3, invariant). Verify setup instructions for both reference interpreters, including the external pip prerequisite and install target. | PASS: OperatingDocumentationTest covers both interpreter commands. The missing-pytest diagnostic also passed a Linux precondition check. |
| AC-4 (REQ-4, invariant). Report before and after reconstruction counts and focused timing on one host. Compare against the 720 s planning target and 900 s ceiling only with eligible evidence. Preserve scheduling, unit membership, skips, signal deadline and coverage baseline. | PASS: The paired probe and the independent rerun both halved reconstruction count. See the dated measurements and their host limitations. |
| AC-5 (REQ-5, invariant). Trace deferred rows and proposal dispositions, including the conditional signal investigation. Preserve original history and identify the source specification for coordinated archive publication. | PASS: The original ledger and all proposal groups are covered by the archive handoff and disposition table. |

### Off-limits
| Constraint | Status |
|---|---|
| No test removals, waiver changes, scheduling changes or historical receipt edits. | PASS: Independent review of the complete product diff against 0cb2e87b confirmed scope. |

## Code Review

### Findings
None

### Summary
Independent review confirmed class-scoped text, fresh deserialization and writable directories, exit precedence and external pip targeting. No scheduler, registration, skip or approval changes. Two additional inventory reruns on an overloaded host timed out in 30-second oracle subprocesses. Preserve the successful five-case run separately. A second independent setup probe observed 2 calls in 1.421 s before and 1 call in 0.652 s after.

## Issue List

### Approved
None

### Deferred
None

## Fix-Tasks
fixes-created: complete
fixes-count: 0
Created: none

## Deferred
(none)

## Final Verification
verification-record: {"observed_at":"2026-12-28T02:46:30Z","source_tips":{".":"5c6a07e8fd42745b5638b575f0a1b8c080edd8a9"},"provenance":"Independent review and exact committed delta verification","coverage":"The operating documentation suite passed on the reviewed tip. Verified the complete delivery diff and rendered task history against current memory. The only change after the product tests was the task-local history file. Full product checks and limitations are recorded separately.","commands":[{"argv":["git","diff","--check","0cb2e87b","HEAD"],"exit_code":0,"stdout":"","stderr":""},{"argv":["python3","-IB","-c","from pathlib import Path\nimport sys\nsys.path.insert(0,\"scripts\")\nfrom delivery_knowledge import STATE,PROGRESS,parse_deltas,render\ndelta=parse_deltas(Path(sys.argv[1]).read_bytes())\nassert len(delta)==2\nfiles={STATE:Path(STATE).read_bytes(),PROGRESS:Path(PROGRESS).read_bytes()}\npreview=render(files,delta)\nassert not preview.conflicts and all(files[item.path]!=preview.files[item.path] and item.after.encode() in preview.files[item.path] for item in delta)\nassert preview.files[PROGRESS].startswith(files[PROGRESS])\nprint(\"Verified task history and append-only progress.\")",".ai/tasks/todo/047-test-runtime-followup/knowledge-deltas.json"],"exit_code":0,"stdout":"Verified task history and append-only progress.\n","stderr":""},{"argv":["python3","-IB","scripts/check-run-tests.py","OperatingDocumentationTest"],"exit_code":0,"stdout":"","stderr":"test_an_effective_job_count_of_one_selects_the_sequential_fallback (__main__.OperatingDocumentationTest.test_an_effective_job_count_of_one_selects_the_sequential_fallback) ... ok\ntest_automatic_comparison_errors_and_external_pip_are_documented (__main__.OperatingDocumentationTest.test_automatic_comparison_errors_and_external_pip_are_documented) ... ok\ntest_each_document_names_the_all_tests_command (__main__.OperatingDocumentationTest.test_each_document_names_the_all_tests_command) ... ok\ntest_every_runner_option_and_exit_code_is_documented (__main__.OperatingDocumentationTest.test_every_runner_option_and_exit_code_is_documented) ... ok\ntest_no_document_claims_the_former_runtime (__main__.OperatingDocumentationTest.test_no_document_claims_the_former_runtime) ... ok\ntest_the_ceiling_and_every_verdict_with_the_busy_host_warning_are_stated (__main__.OperatingDocumentationTest.test_the_ceiling_and_every_verdict_with_the_busy_host_warning_are_stated) ... ok\ntest_the_coverage_baseline_approved_changes_and_review_obligation_are_stated (__main__.OperatingDocumentationTest.test_the_coverage_baseline_approved_changes_and_review_obligation_are_stated) ... ok\ntest_the_golden_manual_provisions_pytest_for_both_interpreters_and_places_the_suite (__main__.OperatingDocumentationTest.test_the_golden_manual_provisions_pytest_for_both_interpreters_and_places_the_suite) ... ok\ntest_the_measurement_procedure_is_stated (__main__.OperatingDocumentationTest.test_the_measurement_procedure_is_stated) ... ok\ntest_the_reference_host_and_both_reference_interpreters_are_named (__main__.OperatingDocumentationTest.test_the_reference_host_and_both_reference_interpreters_are_named) ... ok\ntest_the_runbook_states_measured_times_and_keeps_its_command_keys (__main__.OperatingDocumentationTest.test_the_runbook_states_measured_times_and_keeps_its_command_keys) ... ok\ntest_the_runner_sections_carry_no_planning_identifiers (__main__.OperatingDocumentationTest.test_the_runner_sections_carry_no_planning_identifiers) ... ok\ntest_the_sequential_fallback_is_stated (__main__.OperatingDocumentationTest.test_the_sequential_fallback_is_stated) ... ok\ntest_the_two_previously_undocumented_suites_are_named (__main__.OperatingDocumentationTest.test_the_two_previously_undocumented_suites_are_named) ... ok\n\n----------------------------------------------------------------------\nRan 14 tests in 0.275s\n\nOK\n"}]}

## Reconciliation
No architectural change or revised requirements. The task-local deltas update memory and progress after integration. Shared roadmap and original archive publication belong to the portfolio owner.

## Spec Sync
sync: complete
synced_at: 2026-12-28T03:57:54+00:00
deltas: 0 (implemented-differently: 0, not-implemented: 0, implemented-beyond: 0)
spec: .ai/specs/completed/047-test-runtime-followup.md
