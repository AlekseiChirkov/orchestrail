spec_path: .ai/specs/019-local-repair-and-escalation.md
contract_version: 0.9.0
flow: full
branch_model: per-composite

## Phases
- discovery: complete
- execution: complete
- validation: in-progress

## Task Analysis
→ archived to state-archive.md

### Assumptions
- flow: full — gate: 1fail 2fail 3fail 4pass. More than three files, a durable attempt limit and a changed sequential stop. No schema migration.
- Use main, the sole available integration branch. No prior task, phases or pending quick work. Parent verified draft a48884edb3ba6ec3f133c15b9f6379be25323e435bcf1b561e6c277a9abd6861.
- Owner authorized checksum maintenance, extended on 2026-12-24 to eight digest substitutions in two guard files. All checks and classifications stay intact.
- Use the manual checkpoint route because ORCHESTRAIL_HOME is unset. No parallel scheduling or remote model experiments.

## Open Questions (batch)
None.

## Decomposition
- decomposition: complete
- subtasks: T-01, T-02, T-03, T-04, T-05

## Subtask Progress

T-01 | Episode eligibility | atomic-tests: green | atomic-execution: complete | atomic-validation: complete
  last_action: All 17 tests passed. Independent recheck resolved repeated notes and exact fix directory ownership. No proposals.
  target_files: scripts/repair-episode.py, scripts/check-repair-episode.py
  blocker: none
  branch: feat/repair-eligibility
  base_branch: main
  base_commit: e6330db5a228887d943a9ae8e587d4c3338d1164
  commits: 002603df5f93136a5f8c6734c268d1126ac64ccf, 1c8a2f2ea006b502815a3721dd38a4ccb1196514, 5b056dc1b1beb02435bb103ab6340ec777131ca5, f4bca531f508b608a4235934ca4b36a5fe7214b8, f77d526552ee4242dfd14c64cc7ba15641a23f3c, 2a84da303271d2183a180e998785daf7d68141ca, 179cccc1bb45795368dd20a76b407e9f33c90a2e
  pr: https://github.com/AlekseiChirkov/orchestrail/pull/437
  notes: context-packet: implementer none — unavailable
         tdd: contract, integration — AC coverage 2/2
         tdd: red digest — AC-08 → test_review_binding, AC-09 → test_reopen, AC-10 → test_draft, AC-11 → test_overrides, AC-12 → test_obligations and test_reproduction, AC-13 → test_close, AC-29 → test_ledger_integrity, AC-38 → test_history, AC-39 → test_frozen_paths, AC-42 → test_locations, interface:eligibility → test_policy and test_registry
         tdd: red output — 13 assertions failed on absent helper, no collection failures.
         context-packet: implementer successor none — no-packet
         tdd: green — 13 cases passed twice. Shell syntax passed. ShellCheck unavailable.
         context-packet: validator none — unavailable
         verification: review T-01 check none — unavailable
         AC-08, AC-11 incomplete. Repeated notes reject the final marker. Exact-ID fix descriptions bypass cross-leaf checks.
         2026-12-23: Owner approved corrective test-first cycles throughout this task. Preserve every earlier test and verdict. Recheck independently after corrections. Original test commit 1c8a2f2ea006b502815a3721dd38a4ccb1196514.
         tdd: red digest — AC-08/12 → test_repeated_notes, AC-11/39 → test_cross_leaf_fix_directory, test_own_fix_directory, test_fix_prefix_is_not_parent. Four new cases failed on leaf-state or missing cross-leaf override.
         tdd: green — All 17 focused cases passed. Original tests preserved.
         verification: review T-01 check none — unavailable
         Full independent review passed. All 17 tests passed. Independent recheck resolved repeated notes and exact fix directory ownership. No proposals.
         Draft publication intent for feat/repair-eligibility at 2a84da303271d2183a180e998785daf7d68141ca against main.

T-02 | Attempt reservation | atomic-tests: green | atomic-execution: complete | atomic-validation: complete
  last_action: All 33 tests passed. Recheck resolved new-file staging, placeholder checks and malformed receipts. No proposals.
  target_files: scripts/repair-episode.py, scripts/check-repair-episode.py
  blocker: none
  branch: feat/repair-reservation
  base_branch: feat/repair-eligibility
  base_commit: ed77b809a6593183490ae42a9d29ebacb7e7064e
  commits: 412c6a51b37f54503085490db0575db4cd766a47, 21438261748022bf7d2d1efa52524f1e46f737ae, 61113fe80dbd75a1cbc7e17905ce9d51ddb3d321, 974841b1e83fa1f73d10b6ba2083654812bdbfc8, d4951d4df10a719694514caaf408e87f30302f7a, a9d20f600bd8d69ec54640b0528432c1b1b583b1
  pr: https://github.com/AlekseiChirkov/orchestrail/pull/438
  notes: context-packet: implementer none — unavailable
         tdd: contract, integration — AC coverage 2/2
         tdd: red digest — AC-02 → test_contract_stages, test_evidence; AC-03/40/54 → test_slots, test_escalated_first; AC-04/45 → test_policy_binding; AC-14 → test_context; AC-16 → test_save_conflict; AC-17 → test_cancellation, test_dispatch, test_denied; AC-19/20 → test_stage_drift; AC-36/40 → test_effort, test_models
         tdd: red output — 13 new failures, 17 prior passes. Missing attempt transitions, evidence, resolution and stage checks.
         context-packet: implementer successor none — no-packet
         tdd: green — All 30 tests and Bash syntax passed. Frozen reservation suite unchanged.
         context-packet: validator none — unavailable
         verification: review T-02 check none — unavailable
         AC-02 failed. GREEN admitted intent-to-add, required checks counted placeholders and malformed evidence retained direct mode.
         Retain the original frozen tests and findings for independent recheck.
         tdd: red digest — AC-02 → test_intent_to_add, test_required_check_placeholders, test_malformed_receipts. Six failures across three tests including four malformed receipts.
         tdd: green — All 33 tests passed including direct and captured receipts and six regression cases.
         verification: review T-02 check none — unavailable
         Full independent review passed. All 33 tests passed. Recheck resolved new-file staging, placeholder checks and malformed receipts. No proposals.
         Draft publication intent for feat/repair-reservation at d4951d4df10a719694514caaf408e87f30302f7a against feat/repair-eligibility.

T-03 | Reviewed outcomes | atomic-tests: green | atomic-execution: complete | atomic-validation: complete
  last_action: All 51 tests passed. Recheck confirmed merge scope, frozen tests and check sequence binding. No proposals.
  target_files: scripts/repair-episode.py, scripts/check-repair-episode.py
  blocker: none
  branch: feat/repair-outcomes
  base_branch: feat/repair-reservation
  base_commit: 4e8fa07a105648d8cad3f3cfb90f7896b69cb509
  commits: bf66fc75b1145a17cdc5055bc812cabe142a0ac8, 9e8097e93e288bdf8af9bbca4cfb5d109691b0ad, 8a064677bba7a9973bd74d149ea8d01fb3137a55, 833210fd1148fc93099a3fdc324372cdcc48ff12, fa11db5067a1610c51a9857e0e9831556370e08b, 53770ce51f913c9f3f4fd90117523b47490b7deb
  pr: https://github.com/AlekseiChirkov/orchestrail/pull/439
  notes: context-packet: implementer none — unavailable
         tdd: contract, integration — AC coverage 2/2
         tdd: red digest — AC-22 → test_review_required, test_unchanged; AC-23 → test_foreign; AC-24 → test_progress, test_read_only_replay; AC-25 → test_unchanged, test_rejection; AC-26 → test_stops, test_recheck_stops, test_violations; AC-27 → test_accepted; AC-28 → test_resume, test_outside; AC-46 → test_candidate; AC-51 → test_receipt
         tdd: red output — 14 tests reproduced 39 failures including refusal instead of review-required and missing RED recovery. Size and runtime preservation witness passed.
         context-packet: implementer successor none — no-packet
         tdd: green — 48 tests and shell syntax passed. Checked escalation through exhaustion and stale candidate refusal.
         context-packet: validator none — unavailable
         verification: review T-03 check none — unavailable
         AC-23/27 critical: merge hides an out-of-scope change. AC-46/51 important: check sequence 9 accepted without earlier dispatch history.
         Retain the original frozen tests and findings for independent recheck.
         tdd: red digest — AC-23/27 → test_merge_scope and test_merge_freeze. AC-46/51 → test_check_sequence_gap. All three failed on hidden paths or missing sequence history.
         tdd: green — All 51 tests passed including three regressions and separate root and merge probes.
         verification: review T-03 check none — unavailable
         Full independent review passed. All 51 tests passed. Recheck confirmed merge scope, frozen tests and check sequence binding. No proposals.
         Draft publication intent for feat/repair-outcomes at fa11db5067a1610c51a9857e0e9831556370e08b against feat/repair-reservation.

T-04 | Dispatch recovery | atomic-tests: green | atomic-execution: complete | atomic-validation: complete
  last_action: All 81 tests passed. Three independent routes reached FINALIZED with one recheck each. Tracked worker, interruption and composite findings resolved. No proposals.
  target_files: scripts/repair-episode.py, scripts/check-repair-episode.py
  blocker: none
  branch: feat/repair-recovery
  base_branch: feat/repair-outcomes
  base_commit: 68c4cf6c4a62eac490c947bbe64d499bd4e41c5e
  commits: 91b07ab9e60c893f232f0799367fc3ff1fb0fda5, ed1c9c8205bc6c46befeaa0afdfd63eefedd0f81, 09b9b9d869194c57c71645bdb03012cc2f2350ba, 6432ab3d9bde086d79965920f79d264eba587992, bdd587c049477305e509ed204c19bc295e80deb7, 06fa6092a680d52e533f22ab39a634702ff1e5f6, 5d02d694a70a2206995774889fd100abbc84ab47, d279e49bdde4d53f7e1a3fb8fe9fc5191ffaa520, b17d74b4e7991428aad40cc087df3b758cd2366c, c6c6b1a6e492ac1c80296cfeb05f262fcfa4f3f4, 1942e7852dfb3016eed0d621e527a97815a00812, 383f47452d02c00d53bb1fa9de3a67bc2ca422b5, 27c135623b357bd7f0ba2cb8af11a88bab8a3ab1, 318fa78204d28855b84e818a2c263dfa3559b5e8, a7ff9beef8fb4b48fe3e0e7d56ee7ce2ff47f7cf, 5470685e1eefda65d552c5ac6f9bd78caf4cafed, dfe2ccf75f5e1bd22054fb175fd59c34e3e829e2
  pr: https://github.com/AlekseiChirkov/orchestrail/pull/440
  notes: context-packet: implementer none — unavailable
         tdd: contract, integration — AC coverage 2/2
         tdd: red digest — AC-43/53 → test_permission, test_dispatch_recovery. AC-44/48/50/55/58 → test_ownership, test_red, test_outside_location, test_finalization_fence. AC-49 → test_inactive. AC-56 → driver audit. AC-59/60 → test_effort_binding. AC-57/61/62 → test_tracked_close, test_repository_boundary, test_opening, test_retired, test_preflight.
         tdd: red output — 14 failures from missing next-action and pending behavior including invalid event diagnostics.
         context-packet: implementer successor none — no-packet
         tdd: test amended — test_effort_binding — the fixture used check_output for a policy stop that exits 1. Check exit 0 initially and 1 on refusal explicitly, retaining the refusal assertions.
         tdd: green — 65 tests passed in 221.159s, shell syntax and Python parse passed. Parent plan and description effects need independent assessment.
         context-packet: validator none — unavailable
         verification: review T-04 check none — unavailable
         AC-57/61/62 failed. Reconcile successful composite release, full parent plan, state and description membership effects, historical retired initial checks and later dispatch, blocked verdict and missing tracked initialization. Original 65 tests passed.
         Retain the original frozen tests and findings for independent recheck.
         tdd: red digest — AC-57/61 → test_regression_composite_approved and composite_ready, AC-61/62 → dispatch_preflight, AC-62 → initial_blocked, retired_history and retired_rerun. Six regressions failed with eight assertions. Suite SHA-256 f6ed6e93889988ec9ea9e71b7e3933345853acdf9accac9200704e2de30e4496.
         Fixture correction approved within the owner-authorized retry. Retain the invalid EOF append after Integration Issues as a negative case and insert FINALIZED inside the ledger for the positive case. SHA-256 1f642700cbec181b397997c14abda94baefa5fd78126cd25b46a765bf37f76d7. Ledger insertion edits were in progress before the amended fixture commit.
         tdd: green — All 71 tests passed in 286.077s, including the six regression cases. Shell syntax and Python parsing passed.
         verification: review T-04 check none — unavailable
         Independent recheck passed original findings and all 71 cases. AC-55/61 already tracked coverage-only GREEN, AC-57/61 historical assignment after sibling starts, AC-62 multiline notes append require corrections.
         Retain the original frozen tests and findings for independent recheck.
         tdd: red digest — AC-55/61 → test_recheck_tracked_coverage, AC-57/61 → test_recheck_active_sibling, AC-62 → test_recheck_multiline_notes. Three tests failed with four assertions on staged and unstaged coverage, sibling progress and notes. SHA-256 fc25344569010128534cb3dcf5364c931f2b54dd5fc0d568747ea3ec53f81400.
         tdd: green — All 74 tests passed in 344.179s, plus interruption probes against unrelated sibling edits. Shell syntax and Python parsing passed.
         verification: review T-04 check none — unavailable
         74 tests passed and all three prior regressions cleared. AC-55/58/61 require canonical tracked RED and GREEN worker deltas, and mode checks before RED continuation. REQ-40 includes allowed bookkeeping in test and fix commits.
         Retain the original frozen tests and findings for independent recheck.
         tdd: red digest — AC-55/58/61 → test_worker_coverage, test_worker_direct_fix and test_worker_new_test_then_fix fail tree-changed. AC-61 → test_worker_mode accepts a changed mode at recovery and continuation. Four tests, five failures. SHA-256 3fef62350b54ec6d28976895862e556c2ea0c8861b7445ab77d45c0b2c11c8ce.
         tdd: green — All 78 tests passed in 393.672s. Tracked coverage and direct or test-first fixes verified. Shell syntax and Python parsing passed.
         verification: review T-04 check none — unavailable
         78 tests and three end-to-end FINALIZED probes passed. AC-55/58/61 additional regressions for tests outside tests/, committed mode drift, and missing worker-green intent at prepare-check.
         Retain the original frozen tests and findings for independent recheck.
         tdd: red digest — AC-55/58/61 → test_boundary_colocated_test, test_boundary_committed_mode, test_boundary_missing_report. Seven failures across three cases. No-report control passed. SHA-256 c405c812511102c00d6c8eb349a3053d94017bfa40ef7791297d31d10ebbc108.
         tdd: green — All 81 tests passed in 358.056s. Shell syntax and Python parsing passed.
         verification: review T-04 check none — unavailable
         Full independent review passed. All 81 tests passed. Three independent routes reached FINALIZED with one recheck each. Tracked worker, interruption and composite findings resolved. No proposals.
         Draft publication intent for feat/repair-recovery at 5470685e1eefda65d552c5ac6f9bd78caf4cafed against feat/repair-outcomes.
         tdd: test amended — test_regression_composite_approved — the original fixture put FINALIZED outside the ledger. Preserve that invalid append as a negative control and use the actual ledger boundary for success.

T-05 | Sequential repair workflow | atomic-tests: green | atomic-execution: complete | atomic-validation: complete
  last_action: DoD verified — tracked repair and ordinary plan recovery passed independent recheck
  target_files: .ai/adr/0056-task-019-bounded-repair.md, rules/contract-repair-attempt.md, rules/contract-repair-classification.md, rules/contract-repair-ledger.md, rules/contract-repair-loop.md, rules/contract-repair-stop-classes.md, rules/contract-repair.md, workflows/atomic-execution-repair.md, .ai/adr/index.md, .ai/context/runbook.md, .ai/memory/architecture.md, .ai/principles/domain.md, .gitignore, docs/PIPELINE.md, docs/SPEC-RUN-QUICKSTART.md, docs/USAGE.md, rules/contract-orchestration-roles.md, rules/contract-orchestration-state.md, rules/contract-phase-control.md, rules/contract-state-files.md, rules/contract-state-progress.md, rules/contract-tdd-lifecycle.md, rules/protocol-orchestration-escalation.md, scripts/README.md, scripts/repair-episode.py, scripts/setup-new-project.sh, workflows/atomic-validation-check.md, workflows/atomic-validation-close.md, workflows/atomic-validation-propose.md, workflows/composite-validation.md, workflows/spec-run.md, tests/fixtures/validator-runtime/source_guard.py, tests/fixtures/validator-runtime/source_guard_exceptions.json, scripts/check-repair-episode.py, scripts/check-lint-instructions.py
  blocker: none
  branch: feat/repair-workflow
  base_branch: feat/repair-recovery
  base_commit: 1259dcabd2b4dc04ab9c2f8e465cb8b4ccc3a421
  commits: 143097d2bd03a8474fb41c8c4097c85cdfbbaf1b, fd14a838d09c20147bc073f22ba6724769c49849, 9760d63a665ba1ed0291ba5390101c061c2c08c5, 7612856e29deac5d64151a37ed1e042e9d1c1587, 504e91307629dd4dcd6a39aa19827cb68ce62889, 07a19de822447eaf08778556949b0c40e37395c3, d64dbad737b08422ae0f21fed93d4a6d6b5fa31b, fdb4a2bac5e8e6ef4a5d5bacb3ba1124796f45c4, 4bd26d1fec27c4f1834b776fccd924d00549fd2d, 3ec2caa2818f6bed765ee0ae31eb237627e6c89a, 9fb393654dd2e0d279e6390dea2d92f5dffcd476, f5c194d44dab26c2dc058f461d590969f823e37b, 3498bea13d74b566eea1797e905657cd76a3533d, 0a07369c75db61625d943e95f183bb638039b8ca, 1864b6991f3b09d6e49e604f38a6c40ae0a651e2, 7985ece481ac05da163b786850b96e3143fc1843, 5addae9a7364eca6af8049dd0e27fad99a0af385, 7ebe00b2df2980d1beed7640d9faf1a3090e60ce, bfaa93158ea656ec6cf7013ae1032c5b6176f668
  pr: https://github.com/AlekseiChirkov/orchestrail/pull/441
  notes: context-packet: implementer none — unavailable
         tdd: contract, integration — AC coverage 2/2
         tdd: red digest — WorkflowTests → AC-01/05–07/13/15–18/21/26/30–31/33–35/37/41/47. Instruction suite → AC-32/52. Verify ADR and vocabulary separately. SHA-256 9e21076c4a8ecff616d382026d8c8f0e13a5102f23174981656970f6c42c43a0 and c45e2373ef41a6c076eafcc6c234d59bb5f2af138f8917b27f48173f573184fb.
         tdd: red output — 18 missing workflow assertions and six missing protection and inventory assertions failed as expected.
         context-packet: implementer successor none — no-packet
         Compatibility amendment after lint. Preserve exact persisted marker values and use the public attempt heading to comply with the safety check. Eight workflow tests passed. SHA-256 477b5d517069a6cc508ea5a07a4ac3fb38dfba055fcee064a29c7f817ea09392.
         Instruction suite reconciliation. Clean parent failed 10 tests. Pin previous rule, protected-line and reader deltas, historical audit digest and exact supersession. Six targeted cases passed. Four mutation probes refused. No audit or baseline changes.
         All 89 repair cases passed, 130 instruction checks passed with one filesystem skip, 88 deployment cases passed. Assembly found three additional workflow dependency hashes in the guard. Await owner scope decision. Initial golden run lacked pytest, used a symlinked temporary root and lacked host permissions. A duplicate manual link on main was corrected and its test passed.
         Initial stage on 504e9130 passed 960 checks with 3 failures and 2 private pattern skips. The setup message failure was corrected in 07a19de8 and all 12 setup and 8 workflow cases passed. Isolated source guard with original workflow passed and rejected altered setup at all four sites.
         Linux offline golden suite on 504e9130 passed 321 of 323 with one skip. Only source guard failed. Native macOS fixtures selected system Bash 3.2 via os.defpath, causing 74 failures. The source guard and runtime oracle both report tests/model-workflow.py:133,159 and tests/golden-runs.py:6048. No extra digest changes applied. No quality, token, cost or time effect measured. Comparison belongs to spec 012.
         tdd: green — The source guard passed and rejected all three altered workflow dependencies. Exactly eight approved hash substitutions against main. Full assembly running separately.
         context-packet: validator none — unavailable
         tdd: test amended — test_loop_order_and_permissions — use the public attempt heading because the original expected a planning number prohibited by the validator. Persisted marker fixtures retain identical bytes through constants.
         tdd: test amended — InstructionMetadataTests, RuleSourceMigration and MigrationEvidenceContract — the base predates shipped effort, decomposition and composite extensions. Pin the exact additions and historical audit digest. Negative probes reject missing, extra and undeclared entries.
         AC-01, 15, 31 and recovery incomplete. Reconcile packet and findings notes, initial DONE phase order, proposal replay and blocked plan rows. 89 tests passed before the additional probes.
         verification: review T-05 check none — unavailable
         tdd: red digest — AC-01, AC-15, AC-31 and recovery. Three missing handoff instructions, two blocked plan transitions and one proposal replay failed. SHA-256 9daf9e21d88a38032266004d6cb6e7637fd44c24886925fda0798b90a8653774.
         tdd: test amended — test_tracked_close — parameterize the existing empty proposal routes unchanged and add nonempty proposals whose final ledger entry precedes the new section.
         tdd: test amended — blocked plan recheck — use the fixture's persisted CHECK_NEEDS_WORK value. Replacing an absent marker left the initial last action unchanged.
         Six tracked handoff cases passed after 3498bea1. Additional RED for AC-59/60/61. Substituted request admitted and valid decision refused. Plan carry passed. Suite SHA-256 19d4818559cca7a53662f15a7c73c71d0ed6ce6b7b6e5b1305719529f5c6f21c.
         tdd: green — 98 tests passed in 460 seconds. Raw lint, context budgets, shell syntax and diff checks passed.
         Independent recheck at 1864b699 confirmed the earlier fixes but found ordinary plans without Type blocked at dispatch and transition. Retain explicit composite typing.
         verification: review T-05 check none — unavailable
         tdd: red digest — Five failures at 5addae9a. Both ordinary plan layouts refused dispatch and recovery, and the composite row was admitted. Duplicate and malformed header refusals still passed.
         tdd: green — 101 tests passed on 7ebe00b2 in 549.358 seconds. Ordinary tracked plan dispatch and exact replay passed, explicit composite refused. Instruction and deployment suites and context check passed.
         Independent recheck verified tracked audit deferral, exact verdict markers, initial DONE retirement, proposal replay, both blocked plan transitions, keyed effort recovery and untyped ordinary plans. Five focused tests passed on 7ebe00b2. Parent confirmed 101 of 101 repair cases. No proposals.
         Publish feat/repair-workflow as draft against feat/repair-recovery at 1259dcabd2b4dc04ab9c2f8e465cb8b4ccc3a421.
         verification: review T-05 check none — unavailable

## Execution Report

- T-01: reviewed — Episode eligibility. Build isolated CLI, registry, policy parsing and disposable R1 fixtures. Verify append-only ledger grammar and saved evidence. Bind open and classify to actual review, obligations, notes and committed frozen paths. Exercise refusal, reopen, conservative overrides and mixed history.
- T-02: reviewed — Attempt reservation. Resolve slots, constraints and escalation evidence. Bind contracts to frozen paths, context, policy and model reports. Check dispatch, cancellation, stage boundaries and status. Prove limits and no substitution across refusals.
- T-03: reviewed — Reviewed outcomes. Verify attempt changes and independent recheck receipts. Compute progress, violations and remaining eligibility. Derive close, status and continuation decisions. Reject unauthenticated or missing review evidence.
- T-04: reviewed — Dispatch recovery. Implement pending, recovery-only, next-action and durable finalization. Verify worker lifecycle, RED and tracked bookkeeping transactions. Simulate interruption around every boundary. Audit subprocess use and denied actions.
- T-05: reviewed — Sequential repair workflow. Define on-demand repair rules, stop contracts and attempt workflow. Wire guarded caller and validator handoffs with protected state. Check exact added inventory and deployment boundaries. Document entry points, install private ignore rule and review the eight approved digests.

All five leaves independently reviewed. Corrections retained prior tests. No outstanding proposals.
AC-12 fixture only: tdd: none — the negative case models a leaf without a test level to verify rejection of a new test. All five delivered leaves have green tests.

## Solution Design

### Variants
→ archived to state-archive.md

### Decision
adr: .ai/adr/0056-task-019-bounded-repair.md (Accepted)

Use an offline, read-only CLI. Preserve write-once evidence and a single orchestrator for mutations. Bind all transitions to the actual candidate.

### Scope
#### In
Opt-in local and explicit escalated attempts for sequential leaves.
#### Out
Scheduling, economic forecasts, implicit escalation and changes to existing review semantics.

### Rejected
→ archived to state-archive.md

### Autonomous Decision
- 2026-12-24 — The owner directed resolution of the remaining workflow hash conflict. REQ-68 and AC-32 supersede the five-substitution limit in the original plan and descriptions. Preserve the original selection inputs. Add only the three exact workflow dependency hashes for the existing reference builder and model guidance fixtures. Their commands and arguments did not change.
Simplicity, reversibility, fit, testability and blast radius score 4/5/5/5/4 for pure decisions and 2/2/2/3/2 for a second writer. Keep the existing owner of state.

### Off-limits
- Preserve all frozen tests, tracked history and validator checks. Only the eight approved digest replacements are allowed under tests/.
- No worker launch from the helper, parallel scheduling, new logging vocabulary or economic claims.

### Invariants
- Bind eligibility to independent review and actual frozen commits.
- Reserve at most one local and one authorized escalated attempt without substitution.
- Only a verified independent recheck can accept a repair.
- Preserve pending evidence across interruption and reject ambiguous effects.
- Default and disabled behavior retain the sequential stop.

### Acceptance Criteria
- AC-01 (REQ-01, REQ-02, REQ-11, REQ-12) — Given `workflows/spec-run.md`, then 4.3 still contains the current stop paragraph verbatim (`workflows/spec-run.md:1119-1121`), its added sentence conditions ordinary non-child repair on an active policy, an eligible composite child enters the loop exactly once via the existing sequential handoff with its dispatched attempt and episode ID preserved, merged, accepted and cleaned children never enter, and C-5 step 1's Validator instruction is given only with an active policy; given R1 and `ORCHESTRAIL_REPAIR_POLICY=off` (and separately `=yes`), every subcommand except `version`, `check-policy` and the two read-only recovery routes exits 4 `disabled` and writes nothing. With the switch empty or `on`, `status` does not exit 4. Given an absent helper or nonzero `version` and no pending repair work, the ordinary stop occurs with no classification request or ledger write.
- AC-02 (REQ-03, REQ-07, REQ-40, REQ-41) — Given R1 after `open`, a valid draft, `classify` (which reports `eligible: true` although one location is the frozen `tests/test_a.py`) and `reserve --slot local`, then the contract has every DM-8 field, `allowed_paths` is `["src/a.py"]`, `frozen_tests` is `[tests/test_a.py with its digest]`, `report_forms` is `["GREEN"]`; given a new untracked `tests/test_b.py`, `check --stage red` gives `stage_paths: ["tests/test_b.py"]`; given an edit to `src/b.py`, `check --stage green` reports `scope-exceeded`; given a clean tree, `nothing-to-stage`.
- AC-03 (REQ-04, REQ-08, REQ-62) — Given an episode with a non-cancelled local attempt, then a second `reserve --slot local` exits 1 `slot-exhausted`; after an escalated attempt, `reserve --slot local` exits 1 `slot-order`; given a contract file for `A3` without a line, the next `next_attempt_id` is `A4`; given the ledger copied to a fresh clone without `repairs/` and every episode closed, `status` still counts the slots from the lines.
- AC-04 (REQ-05, REQ-06) — Given a policy with `start: escalated` and an entry for `claude`, then `status` reports `reserve-escalated` first; given no policy file, `reserve-local`; and the helper's records contain no key named `probability`, `cost`, `saving` or `duration`.
- AC-05 (REQ-09, REQ-56) — Given `contract-repair → ## Repair loop`, then it holds both C-5 step 14 report line forms and the C-5 `End:` verbatim line, each exactly once.
- AC-06 (REQ-10, REQ-13, REQ-14) — Given `workflows/spec-run.md`, then its Guard names `repair-policy-unknown` and Step 0 cites the repair loop step 0; the rule names `check-policy` and `repair-policy-invalid` and holds the C-5 `Dry run:` verbatim line; given a policy file with an unknown key, `check-policy` exits 1.
- AC-07 (REQ-15) — Given the rule, then it holds the C-5 `Scope:` verbatim line exactly once, and the composite workflow adds only its C-7 repair-handoff delta route while all existing invocation paths retain the current D8 behavior.
- AC-08 (REQ-16, REQ-17) — Given R1, `open` exits 0 with an `OPENED` line naming `#1` and the record digest; given the DM-8 entry replaced by `verification: review T-01 check none — unavailable`, `open` exits 1 `review-unavailable`; given one byte of the record changed, exit 1 `review-invalid`.
- AC-09 (REQ-18, REQ-19) — Given an open episode, `open` exits 1 `episode-open`; given a closed `exhausted` episode with the same contract digest, `open` exits 1 `reopen-required`, and after a DM-4 `repair-reopen: T-01.E1 — owner fixed the test data (source: user)` line it exits 0 with `prior T-01.E1`; given a record with a different contract digest, it exits 0 without a decision.
- AC-10 (REQ-20, REQ-21) — Given a valid draft, `classify` prints `eligible: true`, a `CLASSIFIED` line with `eligible yes`; given no draft, a draft naming `#2`, or a draft omitting `T-01/F1`, `eligible: false` with reason `draft-invalid` and exit 0.
- AC-11 (REQ-22) — Given the finding with severity `critical`, or obligation `INV-1`, or an obligation with risk `security`, the effective class is `hard-stop`; with risk `uncertain`, or a location `src/b.py`, it is `contract-divergence`; each with `eligible: false`, `class-ineligible` and the override code listed.
- AC-12 (REQ-23, REQ-24, REQ-25) — Given `AC-2` changed to `unverified`, reason `unlinked-obligation`; given a second finding with status `owner-decision`, `owner-decision-pending`; given `atomic-tests: n-a` and `new-test`, or a `tdd: characterize — ` note and `new-test`, or `frozen-test` naming `tests/test_z.py::test_x` (a path outside the frozen set), `reproduction-invalid`.
- AC-13 (REQ-26, REQ-28) — Given an ineligible classification, `classify` prints `close_line` `- T-01.E1 | closed | ineligible | <first reason>`; given the rule, it holds the C-5 `Class B:` verbatim line; and `close --terminal ineligible --detail intent-unresolved` exits 0.
- AC-14 (REQ-27) — Given a `missing-context` finding, `reserve` without `--context-answers` exits 1 `context-answer-missing`; with an answer whose `source` is empty, the same; with a cited answer, the contract's `context_answer` equals it.
- AC-15 (REQ-04, REQ-07, REQ-29, REQ-30, REQ-35, REQ-36) — Given the rule's repair loop, then the numbered steps titled Resolve, Pre-dispatch and packet, Reserve, Plan row and spec 015 record, Spawn, RED and GREEN appear in that order; the packet step names `--predecessor`; Spawn names `description path`, `WORK_DIR`, `branch`, `contract path` and `packet path`; the reserve-refusal table names `escalation-unauthorized`, `escalation-identical`, `model-unresolved`, `effort-not-applied`, `tree-changed`, `context-answer-missing`, `policy-invalid`, `slot-exhausted`, `slot-order`, `attempt-pending`, `leaf-state`, `ledger-invalid` and `commits-invalid`; the resume table names `none`, `open`, `classify`, `reserve-local`, `reserve-escalated`, `cancel`, `dispatched-pending`, `red-checkpoint`, `recheck`, `finalize`, `outcome`, `close` and `stop`; given R1 with a dirty `src/a.py`, `reserve` exits 1 `tree-changed`; given a second `reserve` after a `RESERVED` line without follow-up, exit 1 `attempt-pending`.
- AC-16 (REQ-31) — Given the save function of spec 015 run on a contract whose final file exists with other bytes, the result is `conflict`; and the rule holds the C-5 `Saving:` verbatim line.
- AC-17 (REQ-32, REQ-33, REQ-34) — Given a `RESERVED` line without a follow-up, `status` reports `stop`/`dispatch-unknown`; with a DM-4 `repair-cancel: T-01.E1.A1 — not dispatched (source: user)` line, `status` reports `cancel` and `cancel --reason owner-confirmed-undispatched` exits 0 with a `CANCELLED` line; without that line the same `cancel` exits 1 `cancel-unauthorized`; given two `spawn-refused` cancellations in the local slot, `status` reports `close` and `close` prints `- T-01.E1 | closed | stopped | dispatch-refused`; and the rule's step 9 appends the `dispatched` line immediately after an affirmative worker-start acknowledgement and, for an effort refusal, states the DM-5 rejection line and `session.parameter: "absent"`.
- AC-18 (REQ-07, REQ-37, REQ-38, REQ-39, REQ-44, REQ-45) — Given `workflows/atomic-execution-repair.md`, then its Guard names `contract-mismatch` and the three REQ-37 conditions, its `Reproduce` heading precedes its `Fix` heading, it holds the four C-6 verbatim lines, and every code of the `Repair blockers:` line appears in it.
- AC-19 (REQ-42) — Given a reserved attempt and a changed byte in `tests/test_a.py`, `check --stage green` reports `frozen-tests-changed`; given an attempt whose `test:` commit added `tests/test_b.py` and a later edit to it, `outcome` reports `frozen-tests-changed` with terminal `violation`.
- AC-20 (REQ-43) — Given an edited description after reservation, `check` reports `contract-changed`; given a recheck record with another `contract_digest`, `outcome` reports outcome `contract-changed`.
- AC-21 (REQ-46) — Given `workflows/atomic-execution-repair.md`, then it contains the literal prefixes `tdd: repair red — ` and `tdd: repair green — ` and the C-6 `Status fields:` verbatim line.
- AC-22 (REQ-47, REQ-48, REQ-50) — Given a dispatched attempt with a `fix:` commit and no newer record, `outcome` exits 1 `review-required`; given no commit, a clean tree and `--worker lost`, it reports `worker-lost` with `verdict_source: unchanged-tree`.
- AC-23 (REQ-49) — Given a commit after the start head that is not in `commits:`, `outcome` reports `foreign-change`; given a `feat:` commit of the attempt, the same.
- AC-24 (REQ-51, NFR-01, NFR-02, NFR-05) — Given a recheck record resolving `T-01/F1` and adding `T-01/F2` (`important`, no `same_as`), progress is `regression`; with `T-01/F2` `same_as: T-01/F1` and `remains` for F1, `no-progress` with `repeats: ["T-01/F2"]`; with F1 resolved and nothing new but verdict NEEDS WORK, `progress`; running every subcommand twice gives byte-identical stdout, the fixture tree's bytes, modes and mtimes and `.git` are unchanged, no module of `socket`, `http`, `urllib`, `ssl` is imported, and stderr lines contain no finding title.
- AC-25 (REQ-52, NFR-03, NFR-04) — Given a `rejected` local attempt and a policy authorizing escalation, `next_action` is `classify`; with `no-change`, `reserve-escalated`; without a policy file, `close_line` ends `exhausted | local`; given a 1,048,577-byte draft, exit 2 `input-too-large`; given Python 3.10 (version guard imported by path), exit 3.
- AC-26 (REQ-53, REQ-54, REQ-57) — Given a `rejected` escalated attempt, `exhausted | escalated` with `next_action: stop`; given `--worker blocked --blocker repair-scope`, `stopped | worker-blocked-repair-scope`; given `--worker provider-stopped`, `stopped | provider-stopped`; given a lost worker and a dirty tree, `stopped | worker-lost-dirty`; given an attempt commit, the leaf note `verification: review T-01 check none — blocked` after the answered entry and `blocker: verification check test could not complete — x`, outcome `recheck-blocked`; given a `none — helper-error` entry instead, `recheck-unrecorded`; given a `provider-limit` cancellation, `close` prints `- T-01.E1 | closed | stopped | provider-stopped`; and the rule holds the C-5 `Provider:` verbatim line.
- AC-27 (REQ-55) — Given the exact DONE recheck and its matching DM-20 result receipt, `outcome` reports `accepted`, progress `resolved` and `close_line` `- T-01.E1 | closed | accepted | recheck-done`.
- AC-28 (REQ-58, REQ-59, REQ-60) — Given an open episode with every dispatched outcome recorded and matching DM-4 outside resolution and canonical close evidence, `status` reports `close`/`resolved-outside`; a bare status change does not; given instead a dispatched attempt with a `fix:` commit, no `OUTCOME` and a newer DONE record, `status` reports `outcome`; given a dispatched attempt without commits, `dispatched-pending`; with `ORCHESTRAIL_REPAIR_POLICY=off`, `status` exits 4 and the state file is unchanged, and after unsetting it `status` reports the same slots as before; the rule's step 0 names Step 0 items 1–4, and the resume table maps confirmed-ended `dispatched-pending` to `outcome --worker lost` and stops if ownership is unknown.
- AC-29 (REQ-61) — Given a ledger line with an extra field, two `## Repair Episodes` headings, a `DISPATCHED` line before its `RESERVED`, or a contract file whose SHA-256 differs from its line, every subcommand except `version` and `check-policy` exits 1 `ledger-invalid`.
- AC-30 (REQ-63, REQ-67, NFR-05) — Given `rules/contract-repair.md`, then the front matter, the five sections and the C-4 anchored lines exist exactly once; given `.gitignore`, it contains `/.ai/tasks/*/*/repairs/`; `scripts/setup-new-project.sh` and `docs/USAGE.md` contain `.ai/tasks/*/*/repairs/`.
- AC-31 (REQ-64, REQ-65, REQ-66) — Given the delivered files, each C-7 sentence is present verbatim, `## Repair Episodes` appears in the Protected Sections Contract, `atomic-execution-repair` appears in `docs/USAGE.md` and the pipeline reference, every phrase listed in C-7's constraints is unchanged. With the spec 021 extension registered, the front matter holds `reads`, `writes` and `called_by` naming `spec-run`. Without it, only the four keys including `loads` are emitted. In both modes the `Called by:` line begins with the backticked `/spec-run`.
- AC-32 (REQ-68, REQ-69, REQ-71) — Given the delivered tree, `bash scripts/validate-contracts.sh` and `python3 -I tests/golden-runs.py` finish with zero failures, no file under `tests/` except the eight exact digest substitutions of REQ-68 and no byte of the validator differs from the parent revision, and a staged deployment discovers `rule-contract-repair` and `atomic-execution-repair` through the canonical source inventory. The existing instruction-lint and deployment suites finish with exit 0.
- AC-33 (REQ-70) — Given `scripts/validate-contracts.sh` and `scripts/sync.sh`, neither contains `check-repair-episode`, and `python3 -I scripts/check-repair-episode.py` exits 0 on the delivered tree.
- AC-34 (REQ-72, REQ-73, REQ-74) — Given `.ai/adr/index.md`, a new Accepted entry names the repair policy; the ADR names the stop change, ledger, slots, classification, escalation and opt-in; `.ai/principles/domain.md` defines the five REQ-73 terms, including `Repair escalation`; `docs/USAGE.md` and the ADR state that no effect has been measured and that comparison belongs to spec 012.
- AC-35 (REQ-63, NFR-06) — Given the rule and `version`, each anchored registry equals the corresponding `version` registry; given a temporary copy with one value changed, the suite fails naming that line; where spec 013's meter exists, it reports no `rule-size-exceeded` for the rule or its split files.
- AC-36 (REQ-06, C-8) — Given a policy whose `claude` entry has only `effort: high` and a synthetic spec 018 decision with `outcome: not-requested` and reasons containing `capability-unknown` and `escalation-unverifiable`, `reserve --slot escalated` exits 1 `effort-not-applied`, and `close --terminal escalation-unavailable --detail effort-not-applied` then exits 0; given a policy declaring a model and a spec 005 report with status `fallback` for it, exit 1 `model-unresolved`; given a declared model whose resolved identity equals the `--local-model` identity and no effort, exit 1 `escalation-identical`.
- AC-37 (REQ-08) — Given the rule, then it holds the C-5 `Dependents:` verbatim line, and `workflows/spec-run.md` still contains "Never start N+1 before N is `reviewed`".
- AC-38 (REQ-42, REQ-49) — Given R1 with the `commits:` value `<C1> test: f returns two, three and four, <C2> feat: f returns two` (a summary with commas) and abbreviated 12-character shas, the frozen set is `[tests/test_a.py]`; given a piece `zz test: x` as the first piece, `reserve` exits 1 `commits-invalid`. Full bare C1 and C2 IDs and mixed bare and legacy entries freeze the same paths. A legacy `feat` label hiding C1 fails with `commits-invalid`.
- AC-39 (REQ-41, REQ-42, REQ-25) — Given an R1 variant whose C2 also edits `tests/test_a.py`, the frozen set contains `tests/test_a.py` and `allowed_paths` does not; given a variant whose C1 also adds the stub `src/c.py` that C2 implements and a finding located only in `src/c.py`, the frozen set contains `src/c.py` and `classify` reports `eligible: false` with `frozen-location`.
- AC-40 (REQ-04, REQ-06, REQ-33, C-8) — Given a `spawn-refused` cancellation of the escalated attempt `A2`, `reserve --slot escalated` exits 0 with `A3`; given a policy whose `claude` entry has only `effort: high` and an effort decision with both DM-7 `escalation_check` booleans true, `outcome: requested` and `source: recommendation` (no raise) and a model equal to the local resolution, `reserve --slot escalated` exits 1 `escalation-identical`; given the same with `source: escalation`, exit 0.
- AC-41 (REQ-75, REQ-48) — Given the rule, then C-9 has the `repair-state` row and the rule holds the C-5 `Unlisted:` verbatim line and states the second-`review-required` stop in step 12; given a `--review` record with one changed byte, `outcome` exits 1 `review-invalid`.
- AC-42 (REQ-25, REQ-20) — Given R1 with `T-01/F1` reclassified `test-missing` with a `coverage` reproduction and located only at `tests/test_a.py`, `classify` reports `eligible: true`; given a `local-defect` finding with an empty `locations` list, `eligible: true`; given a `local-defect` finding located only at `tests/test_a.py`, `eligible: false` with `frozen-location`.
- AC-43 (REQ-32, REQ-33, REQ-76) — Given simulated sequential repair at reservation, RED continuation and recheck dispatch, when the current action is denied, THEN the workflow reports `repair-permission-unavailable` and issues zero unauthorized calls. Given a confirmed permission refusal during the reserved spawn call, THEN it records one cancellation and `closed | stopped | permission-denied`, with no retry. Given a call with ambiguous dispatch, THEN it appends neither `DISPATCHED` nor `CANCELLED` and stops `repair-dispatch-unknown`.
- AC-44 (REQ-58, REQ-77) — Given a dispatched attempt and current harness evidence of the original worker, WHEN a new session resumes, THEN a live worker is awaited, an unproven state stops with `repair-worker-unknown`, and a confirmed-ended worker with no commits reaches `outcome --worker lost`. With a live or unidentified prior Validator, there is no replacement Validator. In each stop case the saved attempt and tree are intact.
- AC-45 (REQ-78) — Given an opened episode, WHEN `status`, `reserve` or `outcome` receives a different valid file digest or the opposite file presence, THEN the command exits 1 `policy-changed` with no new ledger line; restoring the recorded file or its absence reinstates the same episode and slot counts.
- AC-46 (REQ-47, REQ-55, REQ-79) — Given a valid, newly published DONE recheck from the durable check handoff of a repaired candidate with the answered review as its prior, WHEN `outcome` runs, THEN it emits `accepted`. Change only the recheck's head, sequence or prior and recompute its record and notes digests, THEN `outcome` refuses `review-invalid` and emits no accepted terminal.
- AC-47 (REQ-15, REQ-80) — Given concurrent scheduling and the opt-in flag, WHEN the scheduler returns NEEDS WORK, THEN no repair classification or episode is requested, and C-10 routes to the spec 027 REQ-16 stop. The sequential fixture with its active policy enters C-5 on the same verdict.
- AC-48 (REQ-47, REQ-55, REQ-77, REQ-81, REQ-82) — Given a saved check intent, when the process stops before a dispatch acknowledgement, THEN no second Validator is sent without positive evidence that none started. On a confirmed-ended check with DONE and matching evidence, THEN proposal and close remain undispatched until both accepted ledger lines exist, and 4.4 is barred until canonical close. A resume from accepted outcome without atomic close reports `finalize`. A confirmed-ended check without a review reports `recheck-unrecorded`; stale candidate evidence forbids both acceptance and close.
- AC-49 (REQ-01, REQ-60, REQ-83) — Given inactive policy on a legacy task with no repair evidence, WHEN the leaf returns NEEDS WORK, THEN the old stop applies without a repair helper call. With an existing open episode or an accepted but incompletely closed episode, repeat with flag absent, switch off and helper unavailable. THEN the available recovery-only probe writes zero bytes, and every case issues no worker action and stops `repair-recovery-required`.
- AC-50 (REQ-07, REQ-77, REQ-84) — Given a live RED worker and committed test files, WHEN an interruption occurs before or after continuation acknowledgement, THEN a sent receipt forbids resend and an unacknowledged intent stops unless the original harness confirms non-delivery to that same worker. An ended worker is never contacted.
- AC-51 (REQ-55, REQ-79, REQ-82, REQ-85) — Given two valid same-head review records with an equal prior, WHEN only one matches the durable receipt of the dispatched Validator, THEN only that one may be accepted. Given atomic state complete but the original shared return missing, THEN status does not allow step 4.4 until the bound original terminal response is recovered and its exact shared effects are reconciled. If that response is permanently unavailable, there is no release. Given a known-ended partial close with a canonical retry marker, THEN the replacement is journaled under the next close sequence, with prior dispatch files intact.
- AC-52 (REQ-68, REQ-71, REQ-86) — Given the delivered tree, WHEN the standalone instruction suite runs, THEN the exact additive C-12 fixtures pass, and removing an old protected marker, adding an undeclared one or introducing an unlisted deployed skill still fails that suite. The audit and baseline fixture hashes match their parent revision.
- AC-53 (REQ-32, REQ-34, REQ-77, REQ-87) — Given a reserved Implementer and a stop after spawn but before `DISPATCHED`, WHEN the fake harness returns a positive matching launch acknowledgement, THEN the next action records one `DISPATCHED` line and makes zero new spawns. A different identity or absent acknowledgement stops.
- AC-54 (REQ-04, REQ-05, REQ-06) — Given an authorized escalation with `start: local`, an initial direct escalated reservation refuses `slot-order`; with `start: escalated` an initial local reservation does likewise. An existing pending attempt takes precedence as `attempt-pending`; an already used slot refuses `slot-exhausted`.
- AC-55 (REQ-07, REQ-38, REQ-47, REQ-59, REQ-82) — Given a coverage-only finding with a new test that passes, THEN RED produces one test commit, GREEN reports no fix change and an independent check follows. Given a bare `atomic-validation: complete` marker outside the loop, THEN no outside terminal is emitted. With valid DM-4 evidence and complete ownership reconciliation the helper reports `resolved-outside`. An accepted outcome lacking its `CLOSED` line is completed before finalization, and a pending close receipt never duplicates composite work.
- AC-56 (REQ-87, NFR-02) — Given the C-11 instrumented helper cases and fake harness across all eligibility, permission, dispatch, recovery and finalization scenarios except the instrumentation assertion itself, THEN the allowed next actions produce the named trace and every additional process event is limited to a listed read-only Git invocation.
- AC-57 (REQ-08, REQ-58, REQ-81, REQ-82, REQ-83) — Given the first leaf marked reviewed while its accepted close result has an unapplied composite return, WHEN the task resumes with or without opt-in, THEN `pending` selects that earlier leaf before a later one can dispatch. An active resume applies the saved effects once and writes FINALIZED before dependent release. An inactive resume stops without calls or writes. If the recorded effect is a composite stop, that stop remains after re-entry; the composite check is never dispatched again here.
- AC-58 (REQ-59, REQ-77, REQ-84) — Given a clean committed RED checkpoint and the matching live original worker awaiting continuation, WHEN the process resumes before intent creation, THEN it saves one intent and sends one message, without starting a Validator. Given an opened episode with no reservation, the owner's outside resolution is valid on the recorded opening branch and worktree only; a different location refuses it.
- AC-59 (REQ-06, REQ-29, REQ-30, REQ-76, REQ-87) — Given an eligible candidate without the next reservation or phase intent, the appropriate preparation permits only saving that checkpoint. The armed dispatch refuses until that exact checkpoint is present. With an eligible effort decision and matching key, request and envelope, reservation succeeds. Change the request to name a different attempt, harness, role, model, leaf or declared effort, or refer to another valid key, THEN no reservation or tool call is permitted.
- AC-60 (REQ-33, REQ-76) — Given an explicit pre-worker refusal of the effort field or value, THEN the dispatcher records one keyed rejection and, where allowed, prepares one omitted-effort retry with the full spec 018 C-4 step 7 fields. With a distinct prior `baseline_resolved` token the retry request carries the exact `retry_floor`; if omission would lower it, or a refused policy or escalation value lacks its audit suffix, there is no new worker call.
- AC-61 (REQ-58, REQ-82, REQ-86, REQ-88) — Given tracked R1 task files and a validated repair candidate, inject interruptions after each intent save and after the tracked writes for `OUTCOME`, `CLOSED`, the proposal marker, canonical leaf close, recognized composite deltas and `FINALIZED`. On active resume the proof accepts only matching bytes and replays only incomplete effects. THEN the exact reviewed HEAD, prior test/fix history and task state are preserved, the canonical close response is used once, and no metadata commit, stash or reset occurs. Repeat with a changed tracked product path, changed task bytes, staged task bytes, different branch or missing intent; each stops before any write or worker call. In a separate supported multi-repository fixture, place shared task bookkeeping outside both participating repositories. A dirty tracked application path in either declared repository still triggers its ordinary preflight stop; the shared task state cannot override that check.
- AC-62 (REQ-16, REQ-17, REQ-58, REQ-88) — Given an ordinary 4.3 Validator dispatch with active repair in a single repository with tracked task state, start before the guard. THEN its exact initialization is journaled and applied before any checks launch, including `last_action: verification check pending` on a rerun and only the permitted blocker reset. Simulate interruption both before and after that initialization write. Resume at the same HEAD with no duplicate launch. Once the same Validator returns NEEDS WORK and publishes a valid review, interrupt after saving the opening intent and before changing the ledger. THEN the task-wide scan chooses that leaf and exact resume applies the failure/notes and OPENED together once. An interruption immediately after replacement is recognized from the postimage and creates no duplicate OPENED. HEAD remains the same in both cases. With only the verified ordinary implementation `commits:` append the proof still passes; unrelated dirty task bytes, source substitution, an unmatched review marker or a different HEAD stops. On a persisted `in-progress` block, normal `open` and `reserve` refuse `leaf-state`, while `open --initial-verdict` with the verified failed projection can produce OPENED. An unavailable initial record applies the failed state and exact no-record marker, retires that prospective check and takes the default stop with no opening intent. Resume then reports no pending repair checkpoint and neither dispatches that check again nor creates an episode.

## Model Selection
selection-openai: {"decisions":{"T-01":{"confidence":"preliminary","description_sha256":"c9a70279027debf0d3886c5f34ed9779939c68c44c62a7efa170db73daeca8c0","effort":null,"evidence":["Codex Work capability probe","Fresh dispatch and followup verified"],"kind":"session-default","model":null,"observation_date":"2026-12-23","observed_default":null,"provider":"openai","reasons":["No verified candidate with current support and requested effort","Observed permitted session route"],"route_observation":"Fresh dispatch and followup verified","row_sha256":"ceba9c10c673f6a0ae819e87499ee73408de0df438af3d83fd3dd794d2ab1bcf","status":"selected","unknowns":["verified-effort-support-unconfirmed","inherited-effort","quality-unknown","default-identity-unknown"]},"T-02":{"confidence":"preliminary","description_sha256":"0134da11e884e2144d0bf97296bd7f4025a30000c088a19e6a476bbdee3909d6","effort":null,"evidence":["Codex Work capability probe","Fresh dispatch and followup verified"],"kind":"session-default","model":null,"observation_date":"2026-12-23","observed_default":null,"provider":"openai","reasons":["No verified candidate with current support and requested effort","Observed permitted session route"],"route_observation":"Fresh dispatch and followup verified","row_sha256":"96150a1b35f1cd6e6885226b05cfd8a786f9a6b1a592a527329044e0a39c47b8","status":"selected","unknowns":["verified-effort-support-unconfirmed","inherited-effort","quality-unknown","default-identity-unknown"]},"T-03":{"confidence":"preliminary","description_sha256":"d7f566941546d956090fc9378bb12d75aa476d263cd359dff23dd4abd6333a7d","effort":null,"evidence":["Codex Work capability probe","Fresh dispatch and followup verified"],"kind":"session-default","model":null,"observation_date":"2026-12-23","observed_default":null,"provider":"openai","reasons":["No verified candidate with current support and requested effort","Observed permitted session route"],"route_observation":"Fresh dispatch and followup verified","row_sha256":"b019630618f8802c6108eb8eec0f7827416587e7d8cb5eb74093b8a3b2cf3fe1","status":"selected","unknowns":["verified-effort-support-unconfirmed","inherited-effort","quality-unknown","default-identity-unknown"]},"T-04":{"confidence":"preliminary","description_sha256":"9745d2b67d43df0c23dd4f7297df19e931bda5b4953fb51d55e5399051c09ea4","effort":null,"evidence":["Codex Work capability probe","Fresh dispatch and followup verified"],"kind":"session-default","model":null,"observation_date":"2026-12-23","observed_default":null,"provider":"openai","reasons":["No verified candidate with current support and requested effort","Observed permitted session route"],"route_observation":"Fresh dispatch and followup verified","row_sha256":"925a8aa8b3a3cfc99741e5e00f941ee5959659c915572e3ec25457c873da81f8","status":"selected","unknowns":["verified-effort-support-unconfirmed","inherited-effort","quality-unknown","default-identity-unknown"]},"T-05":{"confidence":"preliminary","description_sha256":"e6aefd1fecc44db3665cef901099e889ff7a305b335713b7fa35b6ed588644f9","effort":null,"evidence":["Codex Work capability probe","Fresh dispatch and followup verified"],"kind":"session-default","model":null,"observation_date":"2026-12-23","observed_default":null,"provider":"openai","reasons":["No verified candidate with current support and requested effort","Observed permitted session route"],"route_observation":"Fresh dispatch and followup verified","row_sha256":"b3f826be1fc44af1872fffeef823135af630bfa8b60f65e755f0fe524bc89ac5","status":"selected","unknowns":["verified-effort-support-unconfirmed","inherited-effort","quality-unknown","default-identity-unknown"]}},"provider":"openai","selection":"complete"}

## Effort Inputs
provider: openai sha256 8228b7f3b070d38d09e53d477297d7851f0c49c6290bb3aee0e91438ca698d5a
effort-input: T-01 floor 5 hard core-invariant recommended none for session-default
effort-input: T-02 floor 5 hard core-invariant recommended none for session-default
effort-input: T-03 floor 5 hard core-invariant recommended none for session-default
effort-input: T-04 floor 5 hard core-invariant recommended none for session-default
effort-input: T-05 floor 5 hard core-invariant recommended none for session-default

## Effort Decisions
- task.arbiter.1 | codex | arbiter/context | model session-default | outcome not-requested | requested harness-default | resolved none | source baseline | policy none | reasons policy-absent,harness-default | audit none 54a936eb67f2e6b5432e127f027ef1a7545ba46b1b1393b985bbe5b3b58b096e c5ca0cae7d2f067a7d577413887294b2ac438ef8f0ce208bfb91edb33071c6c0 none none
- T-01.implementer.1 | codex | implementer/execution | model session-default | outcome not-requested | requested harness-default | resolved none | source baseline | policy none | reasons policy-absent,recommendation-unavailable,harness-default | audit none 54a936eb67f2e6b5432e127f027ef1a7545ba46b1b1393b985bbe5b3b58b096e c5ca0cae7d2f067a7d577413887294b2ac438ef8f0ce208bfb91edb33071c6c0 none none
- T-01.validator.1 | codex | validator/validation | model session-default | outcome not-requested | requested harness-default | resolved none | source baseline | policy none | reasons policy-absent,harness-default | audit none 54a936eb67f2e6b5432e127f027ef1a7545ba46b1b1393b985bbe5b3b58b096e c5ca0cae7d2f067a7d577413887294b2ac438ef8f0ce208bfb91edb33071c6c0 none none
- T-02.implementer.1 | codex | implementer/execution | model session-default | outcome not-requested | requested harness-default | resolved none | source baseline | policy none | reasons policy-absent,recommendation-unavailable,harness-default | audit none 54a936eb67f2e6b5432e127f027ef1a7545ba46b1b1393b985bbe5b3b58b096e c5ca0cae7d2f067a7d577413887294b2ac438ef8f0ce208bfb91edb33071c6c0 none none
- T-02.validator.1 | codex | validator/validation | model session-default | outcome not-requested | requested harness-default | resolved none | source baseline | policy none | reasons policy-absent,harness-default | audit none 54a936eb67f2e6b5432e127f027ef1a7545ba46b1b1393b985bbe5b3b58b096e c5ca0cae7d2f067a7d577413887294b2ac438ef8f0ce208bfb91edb33071c6c0 none none
- T-03.implementer.1 | codex | implementer/execution | model session-default | outcome not-requested | requested harness-default | resolved none | source baseline | policy none | reasons policy-absent,recommendation-unavailable,harness-default | audit none 54a936eb67f2e6b5432e127f027ef1a7545ba46b1b1393b985bbe5b3b58b096e c5ca0cae7d2f067a7d577413887294b2ac438ef8f0ce208bfb91edb33071c6c0 none none
- T-03.validator.1 | codex | validator/validation | model session-default | outcome not-requested | requested harness-default | resolved none | source baseline | policy none | reasons policy-absent,harness-default | audit none 54a936eb67f2e6b5432e127f027ef1a7545ba46b1b1393b985bbe5b3b58b096e c5ca0cae7d2f067a7d577413887294b2ac438ef8f0ce208bfb91edb33071c6c0 none none
- T-04.implementer.1 | codex | implementer/execution | model session-default | outcome not-requested | requested harness-default | resolved none | source baseline | policy none | reasons policy-absent,recommendation-unavailable,harness-default | audit none 54a936eb67f2e6b5432e127f027ef1a7545ba46b1b1393b985bbe5b3b58b096e c5ca0cae7d2f067a7d577413887294b2ac438ef8f0ce208bfb91edb33071c6c0 none none
- T-04.validator.1 | codex | validator/validation | model session-default | outcome not-requested | requested harness-default | resolved none | source baseline | policy none | reasons policy-absent,harness-default | audit none 54a936eb67f2e6b5432e127f027ef1a7545ba46b1b1393b985bbe5b3b58b096e c5ca0cae7d2f067a7d577413887294b2ac438ef8f0ce208bfb91edb33071c6c0 none none
- T-05.implementer.1 | codex | implementer/execution | model session-default | outcome not-requested | requested harness-default | resolved none | source baseline | policy none | reasons policy-absent,recommendation-unavailable,harness-default | audit none 54a936eb67f2e6b5432e127f027ef1a7545ba46b1b1393b985bbe5b3b58b096e c5ca0cae7d2f067a7d577413887294b2ac438ef8f0ce208bfb91edb33071c6c0 none none
- T-05.validator.1 | codex | validator/validation | model session-default | outcome not-requested | requested harness-default | resolved none | source baseline | policy none | reasons policy-not-used,harness-default | audit none 54a936eb67f2e6b5432e127f027ef1a7545ba46b1b1393b985bbe5b3b58b096e dcb641656578a42262526406b543975e4e62878a47784a63b9072b47458113ef none none

## Effort Bindings
grant: T-01.implementer.1 execution_id a79e643cb7ef45f587e15de67cc3f234
grant: T-02.implementer.1 execution_id 3e5deee6d1f3418c93538ee5f88785d1
grant: T-03.implementer.1 execution_id 547e79fa7374484fae852287ce1fdc63
grant: T-04.implementer.1 execution_id dbd792fe1ac44154b3b16946116f3c0d
grant: T-05.implementer.1 execution_id 69506f9b90ee4216922ac742bf3ce30d
