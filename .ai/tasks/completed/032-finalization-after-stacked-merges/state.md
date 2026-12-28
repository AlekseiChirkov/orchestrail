spec_path: .ai/specs/completed/032-finalization-after-stacked-merges.md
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
- Task directory name → `032-finalization-after-stacked-merges`, the default `NNN-<slug>` of the
  source discovery contract (no `## Task directory naming` section in `.ai/README.md`) (source:
  `workflows/discovery.md` Step 0 item 3; spec 033).
- Test location for pull request head criteria needing a Final Verification record → the
  Implementer may place them in `scripts/check-finalization-workflow.py` or move the fixture
  helpers to the shared fixture (source: spec Notes H-4).
- flow: full — gate: 1fail 2fail 3fail 4pass (more than 3 files; new acceptance invariant; shipped
  finalization and hook behaviour change; no schema migration — DM-1 is additive). Verified
  delivery child: full flow is the delegated route (source: `contract-delivery → ## Child handoffs`).

## Open Questions (batch)
None

## Decomposition
- decomposition: complete
- subtasks: T-01, T-02, T-03, T-04

## Model Selection
selection: complete
provider: anthropic (Claude Code session; workers spawned through the sub-agent tool)
catalog: absent (`~/.config/orchestrail/model-catalog.md`); no refresh authorized
fallback: owner configuration `~/.config/orchestrail/model-fallback.json` (created 2026-12-09 on the owner's instruction): default `anthropic/claude-opus-5-5`, effort `high`
support: unknown — on 2026-12-10 the sub-agent tool exposes only the aliases sonnet, opus, haiku and fable; exact identities, context windows and tool bounds not observed
economics: no qualified comparable-task cost evidence; `cost_comparisons` empty
actual execution identity and effort: unobserved
note: helper `scripts/model-catalog.py --select` run per leaf on 2026-12-10 (status selected, confidence preliminary); workers run as session-default role workers without a model override unless eligibility is independently established
- T-01 | model: `claude-opus-5-5` | confidence: preliminary | floor 5, core-invariant | scores C4 A2 V3 R4 Ver4 Crit4 RW3 | reasoning: `high` (owner-configured fallback effort; support unverified) | actual: unknown
  description_sha256: 598900f19ecaf1efaf06d5e4398fe36af7a79001afb9c6de08fb0ba19320b3f4
  plan_row_sha256: 675a9555a31be268501ee20b45b99c0739a186f7b60dd7cf3adba077ca66b053
- T-02 | model: `claude-opus-5-5` | confidence: preliminary | floor 5, core-invariant | scores C4 A2 V3 R4 Ver4 Crit4 RW3 | reasoning: `high` (owner-configured fallback effort; support unverified) | actual: unknown
  description_sha256: a22efdfc0642db141428ad4603e4a42a7fc22e6a5189fb4a3b5cdfc530ec3b06
  plan_row_sha256: 4765eda283357eda280d757a597178da2fd0a31a42333e9b9a9e2ce2a1fd5f44
- T-03 | model: `claude-opus-5-5` | confidence: preliminary | floor 5, security and core-invariant | scores C4 A2 V3 R5 Ver4 Crit5 RW3 | reasoning: `high` (owner-configured fallback effort; support unverified) | actual: unknown
  description_sha256: 704d6d603c57340a2ede95839f48961aa4eebc1766abc81902e67875b241ccff
  plan_row_sha256: 2a5a02faac4d2ea9b41e1a82fcf07683d3528e9cff4f4166e09abc441f063520
- T-04 | model: `claude-opus-5-5` | confidence: preliminary | floor 2, no hard category | scores C2 A1 V2 R2 Ver4 Crit2 RW2 | reasoning: `high` (owner-configured fallback effort; support unverified) | actual: unknown
  description_sha256: 67ea75781994ac5e9e8f99af80b65c87c29f4d898e63a334dcf0e902b824c3e3
  plan_row_sha256: 413fb03d1eb73e71e49b313564dec3055a1bec63c617401aee1cfec8ec291fcd

## Subtask Progress

T-01 | Stack-merge pull request heads | atomic-tests: green | atomic-execution: complete | atomic-validation: complete
  branch: feat/stack-merge-pull-request-heads
  base_branch: main
  base_commit: 573b14a6edf58d4ce09b8987291f071a2d3508ca
  commits: 5d0979ab9d3b7304ab47a2eefc6446b832c728a8, 7a7a5089036799f5956e83d12b7456c2347e5d33, b61b8801f1a2d647640c35e79b54cbba24e56ecb, 4826a0559a4f71a0cfde5aa7e35cc8b294166bd8, aa912b0390f289d3957f55b645bec782bcc0e36e, b018a24fd86d978bf341597834bb98e294028896
  pr: https://github.com/AlekseiChirkov/orchestrail/pull/290
  last_action: atomic validation complete — DONE on recheck at 4826a055: all nine criteria met, source-guard re-pin verified (two digests), validator clean-clone 925 passed 0 failed
  target_files: scripts/finalization_evidence.py, scripts/check-finalization-workflow.py, scripts/check-phase-finalize.py
  blocker: none
  notes: context-packet: implementer sha256:fbb7a424cebc34bcbd5037dc0d46914a056c915dca7ce30468dab48e5c4444ee
         context-receipt: implementer packet sha256:fbb7a424cebc34bcbd5037dc0d46914a056c915dca7ce30468dab48e5c4444ee fresh epoch 1
         tdd: integration — 10 tests (9 RED, 1 guard), AC coverage 9/9; all in scripts/check-finalization-workflow.py (WorkflowBehavior, beside record_verification and final_verification_receipt); suites need a physical TMPDIR on macOS
         tdd: red digest — AC-01 → test_verified_stack_merge_heads_are_accepted_and_reported; AC-03 → test_stack_merge_head_with_unrecorded_commit_is_refused_naming_it; AC-05 → test_octopus_head_is_refused_as_not_merge_only; AC-07 → test_stack_merge_head_outside_integration_is_refused; AC-08 → test_closed_pull_request_with_stack_merge_head_is_refused; AC-09 → test_mixed_stack_reports_only_the_advanced_head; AC-14 (guard, passes) → test_pre_review_keeps_refusing_an_advanced_open_head; AC-15 → test_unverified_stack_leaves_heads_unchecked_and_reports_none; AC-19 → test_metadata_commit_without_delivery_head_is_unrecorded_for_lower_leaves, test_metadata_commit_bound_as_delivery_head_is_recorded_history
         tdd: red output — 10 run, 9 FAIL (pr-head-mismatch where ready expected ×3: AC-01, AC-09, AC-19b; pr-head-mismatch without the C-2 phrase ×5: AC-03, AC-05, AC-07, AC-08, AC-19a; stack_merge_heads absent ×1: AC-15), 1 ok (AC-14 guard)
         tdd: green output — frozen set 10/10 ok; full suites with physical TMPDIR: check-finalization-workflow 93 OK (652 s), check-phase-finalize 114 OK (343 s), check-finalization-safety 23 OK (74 s); test files byte-identical to the test commit 7a7a5089
         impl: scripts/finalization_evidence.py — stack_merge_head (conditions 1–6, first-failure phrase; state=None skips condition 1 for remote tips) and merged_pr_head (wraps the unchanged check_pr_head, appends `; <phrase>`); assess sets stack_merge_heads=[] per candidate and appends pull-request entries in pr_receipts order; pre_review untouched
         architecture: no update — architecture.md describes finalization_evidence.py only at module level (read-only Git/PR checks), which still holds; the stack-merge snapshot line is owned by the policy and baseline subtask; plan row and compression returned as deltas
         fix: source-guard re-pin — tests/fixtures/validator-runtime/source_guard_exceptions.json dependency digest of scripts/finalization_evidence.py c08959f1…845fbf → 8af2e3f4…59574d (one line, entry for the state-tool helper call site); manifest digest in tests/fixtures/validator-runtime/source_guard.py e680884c…dd790b → beeb2003…149838; inventory_sha256 untouched (inventory covers tests/ and the validator only); no oracle or inventory-amendment file needed
         fix: evidence — source_guard.py --root exit 0; validator-runtime-guard, -regressions, -production, -dynamic, -external-source-guard and validator-runtime-oracle all exit 0; full validate-contracts.sh 924 passed, 1 failed, 2 skipped — the single failure is test_public_identity_matches_exact_ledger_and_preserves_knowledge from untracked .ai/context/finalization/ (known unrelated); test_nested_validator_source_guard and test_validator_runtime_oracle PASS
         context-packet: validator sha256:d1c4d02debe9d00f9438d7477410093839db8f247a3f40fed6f240a19499a18b
         context-receipt: validator packet sha256:d1c4d02debe9d00f9438d7477410093839db8f247a3f40fed6f240a19499a18b stale epoch 1 — task:state.md source-changed; expanded by direct reads of the spec, task state, description and code
         validation: NEEDS WORK — all criteria met (AC-01, AC-03 pull request clause, AC-05, AC-07, AC-08, AC-09, AC-14, AC-15, AC-19); TDD audit clean (test files unchanged since 7a7a5089; 10/10 red-digest tests pass); finalization suites 93/114/23 OK with physical TMPDIR
         validation: important — bash scripts/validate-contracts.sh fails: test_nested_validator_source_guard and test_validator_runtime_oracle, because b61b8801 changed scripts/finalization_evidence.py, pinned as a dependency of the tests/state-tool.py:5104 entry in tests/fixtures/validator-runtime/source_guard_exceptions.json; resolution: re-pin (decision source-guard-repin, Off-limits planning error corrected 2026-12-10)
         validation: optional — condition 2 and 4 phrases untested on the pull request path in this leaf (covered by later remote criteria); identity-ledger validator failure caused by untracked local finalization state of task 031, not this leaf
         verification: review T-01 check none — helper-error
         context-packet: validator sha256:2f875a9d34e177e30ded573a5a27504d875508129bcd9d91ea69113de3bc4c20
         validation: recheck DONE — F1 resolved by 4826a055: source_guard_exceptions.json dependency digest of scripts/finalization_evidence.py = 8af2e3f4dbeac7adbad3cffd0c76c39ecaeec1f540b20f192767a4b28259574d (SHA-256 of the file at HEAD), manifest digest in source_guard.py = beeb20033f3cf9da675025e93ab7dc3085ebfe2652ad03e1952741a46c149838 (SHA-256 of the manifest), no other fixture line changed; finalization test files unchanged since 7a7a5089
         validation: recheck evidence — source_guard.py --root exit 0; validator-runtime-oracle 26 OK; frozen set 10/10 OK (physical TMPDIR); bash -n lint pass; full validate-contracts.sh reused from the clean clone at 4826a055: 925 passed, 0 failed, 2 skipped (identity-ledger test passes there; it fails only in the working tree because of untracked .ai/context/finalization/)
         validation: optional — condition 2 and 4 phrases untested on the pull request path in this leaf (carried; remote criteria of the next subtask cover them)
         verification: review T-01 check none — unavailable

T-02 | Stack-merge remote tips and deletion lease | atomic-tests: green | atomic-execution: complete | atomic-validation: complete
  branch: feat/stack-merge-remote-leases
  base_branch: feat/stack-merge-pull-request-heads
  base_commit: aa912b0390f289d3957f55b645bec782bcc0e36e
  commits: 16f96ac9ad7e6db9bc6a1dbc32895d7b2950ff80, 5a1061f4e33c13e110f18812e0ea393751c0a4f1, 7ea24d65417afae9c5b4a56f40999245045f490e, d35c33bd438547b4226adffd1ffb933e0ac5d317, f4b203e37b102f50f691712d203ae14ca9e75878, 17fcdc780779104c6186f9e73e81923e27a0afbb
  pr: https://github.com/AlekseiChirkov/orchestrail/pull/291
  last_action: atomic validation complete — DONE at d35c33bd: all eight criteria met (AC-02, AC-03 remote, AC-04, AC-06, AC-10, AC-13, AC-20, AC-21), source-guard re-pin verified (two digests), validator clean-clone 925 passed 0 failed
  target_files: scripts/finalization_evidence.py, scripts/check-phase-finalize.py, scripts/check-finalization-workflow.py, tests/fixtures/validator-runtime/source_guard_exceptions.json, tests/fixtures/validator-runtime/source_guard.py
  blocker: none
  notes: context-packet: implementer sha256:21962bd7d88526c172eaeb5e30ca9e3682d67767c2d671b417f8336b93082d4e
         context-receipt: implementer packet sha256:21962bd7d88526c172eaeb5e30ca9e3682d67767c2d671b417f8336b93082d4e expanded by direct reads of the task state, description, spec and code (packet built before a task-state bookkeeping commit)
         tdd: integration — 10 tests (9 RED, 1 guard), AC coverage 8/8; all in scripts/check-phase-finalize.py FinalizationChecks; the generic stack fixture helpers (STACK_PULL_REQUESTS, NOT_MERGE_ONLY, stack_branches, detached_merge, integrate, write_stack_state, stack_receipt, stack_merge_heads) moved unchanged from WorkflowBehavior to FinalizationChecks so both suites share them; no workflow-suite test changed
         tdd: red digest — AC-02 → test_remote_stack_merge_tips_are_leased_while_recovery_keeps_original_tips; AC-03 remote → test_remote_tip_with_unrecorded_commit_is_unrelated_work_naming_it; AC-04 → test_remote_tip_merging_a_non_candidate_branch_names_the_merge; AC-06 → test_squashed_remote_tip_is_not_merge_only, test_fast_forwarded_remote_tip_is_not_merge_only; AC-10 → test_foreign_repository_tip_brought_into_a_remote_tip_is_not_a_recorded_branch; AC-13 (guard, passes) → test_journal_bound_original_tip_refuses_a_later_stack_merge_tip; AC-20 → test_remote_tip_object_missing_locally_is_unavailable; AC-21 (a)(b) → test_journal_bound_stack_merge_tip_stays_reported_until_and_after_remote_deletion; AC-21 (c) → test_journal_rebound_to_a_non_stack_remote_lease_is_refused (prepare and expected_remote_tip m2 are the RED clause, the refusal after rebinding to t2 is the guard)
         tdd: red output — 10 run, 9 FAIL (prepare blocked with remote-tip-changed `Remote refs/heads/feat/delivery has unrelated work` where prepared expected ×3: AC-02, AC-21 a/b, AC-21 c; remote-tip-changed without the C-2 phrase ×6: AC-03, AC-04, AC-06 squash, AC-06 fast-forward, AC-10, AC-20), 1 ok (AC-13 guard); workflow-suite stack tests 10/10 OK after the helper move
         tdd: green output — frozen set 10/10 OK (34 s); test files byte-identical to the test commit 5a1061f4; full suites with physical TMPDIR: check-phase-finalize 124 OK (477 s), check-finalization-safety 23 OK (82 s), check-finalization-workflow 93 OK (734 s)
         impl: scripts/finalization_evidence.py assess — other recorded tips computed once per candidate before the remote check; a first-observed or journal-bound expected_remote_tip differing from the original tip is evaluated by stack_merge_head(state=None) and refused as `Remote <ref> has unrelated work; <phrase>` or added as the `remote` entry ahead of pull request entries; the live-tip mismatch refusal is unchanged and runs first; remote deletion action formula unchanged (leases expected_remote_tip); recovery plan, expected_tip, local deletion and recovery_command untouched
         fix: source-guard re-pin — tests/fixtures/validator-runtime/source_guard_exceptions.json dependency digest of scripts/finalization_evidence.py 8af2e3f4…59574d → 9604d954f9835d56a79fe6877cebb77b131fe5d67343d7effa1bfc2119b73999; manifest digest in tests/fixtures/validator-runtime/source_guard.py beeb2003…149838 → 3c34f9966973f674dfe7e51aba7073e230ad640e41df57a965efccf05b38c40e; nothing else in either file
         fix: evidence — source_guard.py --root exit 0 (nested validator source guard: pass); bash scripts/validate-contracts.sh 924 passed, 1 failed — only test_public_identity_matches_exact_ledger_and_preserves_knowledge (untracked .ai/context/finalization/, known unrelated); test_nested_validator_source_guard and test_validator_runtime_oracle PASS
         architecture: no update — architecture.md describes finalization_evidence.py only at module level (read-only Git/PR checks), which still holds; the stack-merge snapshot line is owned by the policy and baseline subtask; plan row and compression returned as deltas
         context-packet: validator sha256:8c84511dd5b7c42c8d726dee53f1dbb91218f051360eb4481b30948a134b4eff
         validation: DONE — all criteria met; TDD audit clean: test files unchanged since 5a1061f4, check-phase-finalize.py test count 114 → 124 (ten added, none removed), workflow-suite change deletion-only and every deleted helper line present contiguously and identically in check-phase-finalize.py; frozen set 10/10 OK (46.9 s, physical TMPDIR); check-finalization-safety 23 OK
         validation: contract — remote path matches REQ-07, REQ-08, REQ-09, REQ-21 (conditions 2–6 via state=None), REQ-02 (same-repository other tips), DM-1 (remote entry first, follows bound expected_remote_tip after deletion), REQ-10/REQ-23/REQ-11 unchanged formulas; pre_review, finalization_recovery.py, phase-finalize.py, validate-contracts.sh, hooks untouched; no new git subcommand or refusal code
         validation: re-pin — source_guard_exceptions.json dependency digest = SHA-256 of scripts/finalization_evidence.py at d35c33bd (9604d954…b73999), source_guard.py manifest digest = SHA-256 of the manifest (3c34f996…b38c40e), one line each; source_guard.py --root exit 0; validator-runtime-oracle 26 OK; clean-clone validate-contracts.sh at d35c33bd 925 passed, 0 failed, 2 skipped
         validation: probes — AC-21(c) reason is the REQ-08 reason with the condition 3 phrase; journal-bound stack-merge tip later unreachable from integration refused with `has unrelated work; head is not reachable from integration`; remote absent without journal ready with no remote action and []; remote and pull request at the same head give [remote, pull-request]; journal at original tip with remote deleted recorded with []
         validation: optional — AC-21(c) test asserts the code only, not the reason; no test pins the condition 6 failure of a kept journal binding or the remote-before-pull-request order for the same head (both verified by probe)
         verification: review T-02 check none — unavailable

T-03 | Hook verification of stack-merge leases | atomic-tests: green | atomic-execution: complete | atomic-validation: complete
  branch: feat/hook-stack-merge-leases
  base_branch: feat/stack-merge-remote-leases
  base_commit: f4b203e37b102f50f691712d203ae14ca9e75878
  commits: 3d16e42619791679c4dc3a3e3d7b1e99e78086fe, 40dc918b717f1887e8f8744f3dbe743d391deb22, 9f1e3a57a9884f1e084c17197b92dae6a1be95e7, 045cf17deb2c4ea9d590d1ef8c1e44f57983015d, 81085ea7de0e82cc8723feec22db86c95185d8df
  pr: https://github.com/AlekseiChirkov/orchestrail/pull/292
  last_action: atomic validation complete — DONE at 9f1e3a57: AC-11, AC-12, AC-22, AC-23 met; C-1 conditions 2–6 evaluated only for the matched planned remote deletion in 4 + N reads; safety suite 27 OK
  target_files: hooks/git_rails.py, scripts/check-finalization-safety.py
  blocker: none
  notes: context-packet: implementer sha256:4d4d8cf03abda9b8878cf4c822400850217881ba856b8a9917e98d845b6b3a9d
         context-receipt: implementer packet sha256:4d4d8cf03abda9b8878cf4c822400850217881ba856b8a9917e98d845b6b3a9d expanded by direct reads of the task state, description, spec and code (packet built before a task-state bookkeeping commit)
         tdd: integration — 4 tests, AC coverage 4/4; all in scripts/check-finalization-safety.py SafetyChecks (in-process CORE.decide through the read-only decision helper); F-1 with remote built from the shared merged_remote_stack(published=False) plus a push of main and the three merge tips to the suite's existing origin; guard clauses run first, the RED clause last in each test
         tdd: red digest — AC-11 → test_verified_stack_merge_leases_are_allowed_beside_unchanged_original_tip_decisions (guards: feat/third t3 lease allow, feat/delivery local deletion allow, t1 lease ask/deny; RED: m2 and m3 leases allow); AC-12 → test_forged_classification_never_verifies_a_lease_and_its_absence_changes_nothing ((a) guard t2 lease with forged stack_merge_heads ask/deny; (b) RED stack_merge_heads removed, m2 lease allow); AC-22 → test_lease_on_an_object_absent_locally_gets_no_exception (guard absent full SHA ask/deny; RED clause restored m2 lease allow); AC-23 → test_stack_merge_lease_adds_at_most_two_bounded_evaluations_of_git_reads (counted read_git; RED m2 decision allow, then delta ≤ 10)
         tdd: red output — OUTPUT 1c77956cec621be844a20618aaf56eea | sha256:cd6186a63cbf89c67215e714c752d3e776dc2658c0a7590417c4f5824672bedb | exit:1 | capture:complete — 4 run, 4 FAIL, each `'allow' != 'ask'` on the feat/delivery m2 lease (lines 379, 398, 411, 419) after every preceding guard passed
         tdd: green output — OUTPUT 5569212adc7abd0cd600d5c0a05c43fe | sha256:167634b8287e88d9c1ba685f1aa7862281f8c9e37490e76f90f34de9a80ff04a | exit:0 | capture:complete — frozen set 4/4 OK; scripts/check-finalization-safety.py byte-identical to the test commit 40dc918b
         impl: hooks/git_rails.py — finalization_bound remote branch accepts any full-SHA expected_remote_tip for argument building; after the invocation equals the planned command, a lease differing from the original tip must pass finalization_stack_merge (rev-parse --verify existence; rev-list --first-parent --parents O..H with two-parent chain ending at O; per chain merge rev-list M^2 --not M^1 intersecting other candidates' original tips; rev-list --topo-order --parents H --not O <others> with only two-parent rows; merge-base --is-ancestor H integration.tip), all through finalization_git/finalization_ancestor; the planned row's expected_tip must equal the lease (original tip for local deletions, unchanged); stack_merge_heads never read; failed read → no exception, timeout propagates as today
         verify: read probe on the fixture — feat/third t3 53 reads, feat/delivery m2 63, feat/next m3 63 (delta 10 = 2 × (4 + 1)), local deletion 28
         verify: suites with physical TMPDIR — check-finalization-safety 27 OK (OUTPUT a0945a07…, 106 s), check-phase-finalize 124 OK (OUTPUT fb3056a8…, 371 s), check-finalization-workflow 93 OK (OUTPUT 675c631c…, 594 s); tests/git-rails.sh 2338 run OK, 1 skipped (OUTPUT 95b29af5…, 1078 s)
         verify: validate-contracts.sh run 1 — 923 passed, 2 failed (identity ledger, known; test_native_hook_adapter_acceptance: tests/log-step-hook.sh subprocess TimeoutExpired after 12 s under parallel acceptance load; standalone rerun 41 OK in 69.9 s); run 2 — 924 passed, 1 failed (identity ledger only), 2 skipped (OUTPUT 85423b3c…); test_git_rails_acceptance, test_nested_validator_source_guard and test_validator_runtime_oracle PASS; no pin covers hooks/git_rails.py or the safety suite, no re-pin needed
         architecture: no update — the hook's finalization paragraph and stack-merge snapshot line are owned by the policy and baseline subtask
         context-packet: validator sha256:658e08fe95838f83044b8b8f781c70a9f3d7751288274e683b268e7544d9807b
         validation: DONE — all four criteria met; TDD audit clean: scripts/check-finalization-safety.py byte-identical between 40dc918b and HEAD (git diff --exit-code), additions only against f4b203e3; RED reproduced independently on a git archive of 40dc918b: 4 run, 4 FAIL `'allow' != 'ask'` at lines 379, 398, 411, 419 after their guards; GREEN check-finalization-safety 27 OK (224.3 s, physical TMPDIR)
         validation: contract — finalization_stack_merge runs only when the invocation equals the candidate's planned command and the lease differs from the original tip (REQ-28); others are the bound repository's other candidates' original tips and the integration tip is journal integration.tip (REQ-14); planned row expected_tip must equal the lease; local deletions and original-tip remote leases keep leased = original with no added read (REQ-17); no stack_merge_heads, receipt or classification read (REQ-16); failed read refuses, timeout keeps limit-exceeded (REQ-15); receipt field set and journal checks unchanged (C-4)
         validation: probes — direct finalization_stack_merge on a crafted repository with counted read_git: valid m2 (N = 1) True in 5 reads; condition 2 absent object False after 1; condition 3 single-parent tip and lease = original False after 2; condition 4 unrelated merge False after 3; condition 5 unrecorded single-parent commit False after 4; condition 6 not integrated False after 5
         validation: optional — hook tests pin only conditions 2 (AC-22) and 3 (AC-12 a); conditions 4–6 verified by probe only; --end-of-options in the condition 2 read is redundant and fails closed on older Git
         verification: review T-03 check none — unavailable
         validation: clean clone of feat/hook-stack-merge-leases at 9f1e3a57 — validate-contracts.sh 925 passed, 0 failed, 2 skipped, exit 0

T-04 | Stack-merge policy, decision record and baseline | atomic-tests: green | atomic-execution: complete | atomic-validation: complete
  branch: feat/stack-merge-policy-records
  base_branch: feat/hook-stack-merge-leases
  base_commit: 045cf17deb2c4ea9d590d1ef8c1e44f57983015d
  commits: 91e5e9ca477445128626f9db6bbcf1e9f0b7a667, a8fa18eac6b10e4f8291a34bdd7cf5a403e29791, a4503bf0de32adad651f3b32021d477a386dbaa8, c347fd9536fefd78c2013e43b62a4e78c2c40e61, a71cd5597a2383c6ab03487bf0b631f0280dd2c3, 0cb79b2e8275d08f30b003e5ef11ce9ef1e67139, 1f5e3bcb0a30b44f0fc35158bb369398b3639acb, 7d664ce0c22f1988fd248edf080d10c3719ee68a, 98575197b9de744b9a2fc3230b89f8aa507391c3, d2f4b42c9f13195d77042fb693ef0c926015d6e8, af2f7fc6b2d109b4f796e776463cef8dfbb8b320, d3ae2072389d4f2a82cebf70df1aabd4278b9d05, 15ece8549c29aa69e087ace01466022efb59665a
  pr: https://github.com/AlekseiChirkov/orchestrail/pull/296
  last_action: atomic validation complete — DONE at 1f5e3bcb: AC-17, AC-18 and the AC-16 baseline contribution met; safety suite 28 OK; baseline keeps every previous identity
  target_files: scripts/check-finalization-safety.py, rules/contract-git-finalization.md, scripts/phase-finalize.py, .ai/memory/architecture.md, scripts/test-coverage-baseline.json
  blocker: none
  notes: context-packet: implementer sha256:bf46266875f9ddba15b204a09ed1ab291a799ec033ffa55928a5e808991c6ba0
         context-receipt: implementer packet sha256:bf46266875f9ddba15b204a09ed1ab291a799ec033ffa55928a5e808991c6ba0 fresh
         tdd: unit — 1 test, AC coverage 1/1 (AC-17); AC-18 review, AC-16 smoke (baseline comparison) per Test Plan
         tdd: red digest — AC-17 → test_policy_and_helper_header_document_stack_merge_heads_and_original_tip_recovery (scripts/check-finalization-safety.py, SafetyChecks, after the existing policy test)
         tdd: red output — OUTPUT eef4258c9eed62e9c163fa079c71af8c | sha256:34881e29a8c63ae235e358ffe424b91215b50814563f3a0c77ff6cb362234fca | exit:1 | capture:complete (1 FAIL: 'stack-merge' not found in the policy section; existing policy test ok; docstring terms independently confirmed absent)
         tdd: green output — OUTPUT 9f38f8444fd864cdbecb8cb4f8b9a8d7 | sha256:c724731720c5f5d9bb3089fa9151a5b8dda52078a71a6782b5c0059dde68e7da | exit:0 | capture:complete; test file byte-identical to test commit a8fa18ea
         checks: finalization suites with physical TMPDIR — check-finalization-safety 28 OK, check-phase-finalize 124 OK, check-finalization-workflow 93 OK; validate-contracts.sh 924 passed, 1 failed (identity ledger, untracked .ai/context/finalization/ only), 2 skipped
         source-guard: no re-pin needed — phase-finalize.py and the other changed files are not pinned; source_guard.py --root pass
         adr: ADR-0045 matches delivered behaviour (helper C-1 order and phrases, hook conditions 2–6 at 4 + N reads, original-tip recovery); only promotion-time fields returned as a delta
         baseline: run 1 (run directory on the macOS bind mount) invalid — case-insensitive, no O_TMPFILE temporary files; run 2 (container-local run directory) at a4503bf0: 25/27 units pass, 1827 s sequential, 7 coverage violations (6 lint not-pass, 1 newly-skipped cgroup quota test without a systemd user manager); --write-baseline refused (units did not pass)
         baseline: run 3 in a systemd container with delegated cpu controller, a4503bf0 plus the two proposed migration-map edits uncommitted: 27/27 units pass, 1955 s, 0 coverage violations against the committed baseline, no relaxed condition; --write-baseline refused only for the dirty tree
         baseline: final run in the systemd container at a71cd559 (clean clone): 27/27 units pass, 2085.1 s sequential, coverage 0 violations; --write-baseline --previous exit 0; --compare-coverage of the new baseline and of the previous baseline against the report both exit 0 with no relaxed condition; new baseline revision a71cd559, units 27, runtime 3243 → 3296 (+53, none lost), static 4182 → 4217 (+35, none lost), validator groups 37, approved changes unchanged; baseline_history_violations empty; sha256 a05019721c7b078f3e698b91123cf01074d815b141d8730d719ad1fc0b80ff60
         architecture: applied — finalization paragraph of .ai/memory/architecture.md names stack-merge heads and ADR-0045 (committed a4503bf0); no new module or interface
         validation: DONE — TDD audit clean: scripts/check-finalization-safety.py byte-identical between a8fa18ea and HEAD (git diff --exit-code); RED reproduced on a git archive of a8fa18ea: 1 FAIL `'stack-merge' not found` in the policy section; GREEN check-finalization-safety 28 OK (121.1 s, physical TMPDIR)
         validation: text — policy section has stack-merge and original tips; phase-finalize.py docstring has stack_merge_heads, stack-merge head and the six phrases with literal <full sha>, in the order and wording of stack_merge_head; remote-first then pr_receipts order, pre-review without the field, hook 4 + N reads only for the matched planned remote deletion with same-repository candidates, recovery on original tips all match the code; no planning identifiers in added rules/, docstring or test lines
         validation: AC-18 — index row 0045 and the record's Summary state it amends ADR-0025 for stack-merge heads; architecture finalization paragraph contains stack-merge and cites ADR-0045
         validation: baseline — committed file byte-identical to the container run output (sha256 a05019721c7b…0ff60); against 045cf17d: runtime 0 missing, 0 changed, +53; static 0 missing, 0 skip increases, +35; units equal; approved_changes equal; --compare-coverage new and previous vs report exit 0; baseline_history_violations []
         validation: migration map — lint-instructions.py clean; MigrationEvidenceContract 5 OK at HEAD, 1 FAIL at 045cf17d (missing superseded row for the -p<N> naming check), so a71cd559 repairs an existing gap
         validation: optional — ADR-0045 Status Provisional and Verification "Not yet verified" remain for promotion at task Validation
         verification: review T-04 check none — unavailable
         validation: clean clone of feat/stack-merge-policy-records at 1f5e3bcb — validate-contracts.sh 925 passed, 0 failed, 2 skipped, exit 0

## Solution Design

### Variants
→ archived to state-archive.md

### Decision
V1 — independent helper and hook implementations of C-1, each through its component's existing read wrappers, with the hook limited to conditions 2–6 for the exact planned remote deletion of one candidate.
adr: triggered — validation/authorization strategy and a lasting constraint (independent hook verification, original tips alone define recovery); provisional record created by `/adr-new --provisional` and promoted at task Validation.
adr: [ADR-0045](../../../adr/0045-task-032-stack-merge-finalization.md) — Accepted 2026-12-11 (promoted at task validation)
design-basis: v1 local:adr/index.md=e06963050fc4eb5a2b3d4b45e8a221fdfd9b677162be31332c4955ed6ece44a8; local:principles/architecture.md=0d3c81b3aa7c0a3bae451ddfbb9701e8e8c5bf261f5c1197b255e95118a783c8; local:principles/coding.md=b5cf4c24c7b142ec9226198cb663dfc2692881c76d2deb90fb41a29019215d93; local:principles/domain.md=3b1b094f02edb166aa2ed8ac90f6641caf14a2cb4be83ded4f6cac842656ca28; spec:032-finalization-after-stacked-merges.md=14e4321c6a8bf7b1a5e75fc3cb2476f27a68b88ee3551400f8c9dacc6e894909

### Scope
#### In
- C-1 stack-merge rule and C-2 phrases in the finalization helper, applied to post-merge pull request heads and to remote tips (first observation and journal-bound), with `stack_merge_heads` on every post-merge candidate.
- Remote deletion lease on a verified stack-merge tip; recovery, local deletion and candidate `expected_tip` unchanged.
- Independent hook verification of a stack-merge lease within 4 + N added reads per evaluation.
- Policy rule text, helper docstring, decision record, architecture snapshot, regenerated coverage baseline.
#### Out
- Squash, rebase, fast-forward and octopus integration; merge-content verification; pre-review changes; local branches moved to merges; new refusal codes, CLI options, hosted reads or hook network reads; `scripts/validate-contracts.sh` inventory; running the finalization of task 029.

### Rejected
→ archived to state-archive.md

### Off-limits
- Recorded `commits:`, `base_commit:`, `pr:` and `delivery_heads` data are never written or supplemented.
- Pre-review keeps requiring an `OPEN` pull request at the exact original tip and a remote branch at the original tip.
- `scripts/finalization_recovery.py`, recovery pack contents, recovery commands and `workflows/finalization.md` stay unchanged.
- The frozen inventory of `scripts/validate-contracts.sh` (its check list) stays unchanged; re-pinning the source-guard dependency digests and manifest digest after a pinned dependency such as `scripts/finalization_evidence.py` changes is required maintenance, not an inventory change (amended 2026-12-10, see Decomposition Decisions in plan.md).
- The hook reads no `stack_merge_heads`, pull request receipt or other journal classification as evidence, and makes no network read.
- No new refusal code, CLI subcommand or option, and no new hosted-service read.

### Invariants
- Recovery plans and verified recovery packs contain only the candidates' original tips.
- A candidate's `expected_tip`, local deletion action and `recovery_command` name its original tip.
- A journal-bound `expected_remote_tip` is never rebound; a live remote that differs from it is refused with `remote-tip-changed`.
- Every refusal outside the stack-merge acceptance keeps its existing code and existing reason text, with only `; <C-2 phrase>` appended where the spec requires it.
- The hook decision leaves every project file and Git object unchanged and adds at most 4 + N Git reads per evaluation.
- Every existing test of the three finalization suites passes unmodified.

### Acceptance Criteria
- AC-01 to AC-23 of `.ai/specs/032-finalization-after-stacked-merges.md` hold as written there, distributed as T-01 (AC-01, AC-03 pull request clause, AC-05, AC-07, AC-08, AC-09, AC-14, AC-15, AC-19), T-02 (AC-02, AC-03 remote clause, AC-04, AC-06, AC-10, AC-13, AC-20, AC-21), T-03 (AC-11, AC-12, AC-22, AC-23), T-04 (AC-17, AC-18 and the baseline part of AC-16); AC-16's full-runner gate runs at task Validation on Linux.

### Autonomous Decision

| Lens | V1 | V2 | V3 |
|---|---|---|---|
| Spec fit (REQ-14, REQ-16, REQ-28) | 5 | 3 | 1 |
| Safety / trust boundary | 5 | 3 | 1 |
| Simplicity (anti-overengineering) | 4 | 3 | 5 |
| Consistency with existing patterns (`finalization_git`, helper allowlist) | 5 | 2 | 3 |
| Reversibility | 4 | 3 | 4 |
| Total | 23 | 14 | 14 |

Winner: V1. Anti-overengineering check: no new module, no new limit, no cache; each side adds one function in an existing file. Evidence: spec C-1, REQ-14..REQ-16, REQ-28, Notes H-1..H-3; `hooks/git_rails.py:3231-3238`, `:3406-3417`; `scripts/finalization_evidence.py:55-68`, `:1713-1715`, `:1732-1734`.

## Execution Report

- T-01: reviewed — stack-merge pull request heads in the finalization helper | PR #290
- T-02: reviewed — stack-merge remote tips, journal binding and deletion lease | PR #291
- T-03: reviewed — hook verification of stack-merge leases | PR #292
- T-04: reviewed — policy text, helper header, architecture paragraph, migration map rows and coverage baseline | PR #296
- Blocked: none. Deferred: none. Not reached: none.
- Improvement proposals: Do Now none in any leaf; Optional items retained in the per-leaf sections for post-delivery review (spec-run: proposals retained for post-delivery review; no application).

## Contract Check
contract-format: exact

### Invariants
| Invariant | Status |
|-----------|--------|
| Recovery plans and verified recovery packs contain only the candidates' original tips. | PASS: `assess` changes only the remote-lease classification and adds `stack_merge_heads`; recovery construction is untouched (no diff in `scripts/finalization_recovery.py`). AC-02 test `test_remote_stack_merge_tips_are_leased_while_recovery_keeps_original_tips` asserts `recovery_actions[0].tips == [t1, t2, t3]`; the hook still binds `finalization_pack` to original tips. |
| A candidate's `expected_tip`, local deletion action and `recovery_command` name its original tip. | PASS: the hook still requires `candidate['expected_tip'] == original` and `recovery_command` on the original tip; local deletion sets `leased = original`. AC-02 asserts `expected_tip` and `recovery_command` on original tips; AC-11 has a local deletion allow guard. |
| A journal-bound `expected_remote_tip` is never rebound; a live remote that differs from it is refused with `remote-tip-changed`. | PASS: the journal-bound `expected_remote` and its equality requirement are unchanged and run before stack-merge evaluation. Covered by AC-13 `test_journal_bound_original_tip_refuses_a_later_stack_merge_tip` and AC-21(c). |
| Every refusal outside the stack-merge acceptance keeps its existing code and existing reason text, with only `; <C-2 phrase>` appended where the spec requires it. | PASS: remote path raises `remote-tip-changed` with `has unrelated work; <phrase>`; `merged_pr_head` re-raises the original `pr-head-mismatch` unchanged on head_ref mismatch, otherwise appends `; <phrase>`. No new code. AC-03 to AC-08, AC-10, AC-19(a) and AC-20 assert the phrases. |
| The hook decision leaves every project file and Git object unchanged and adds at most 4 + N Git reads per evaluation. | PASS: `finalization_stack_merge` issues rev-parse, a first-parent rev-list, N per-merge rev-lists, one topo rev-list and one merge-base through `finalization_git`/`finalization_ancestor` (read-only, no-replace, no lazy fetch), only for the matched planned command whose lease differs from the original tip. The safety-suite `decision` helper asserts unchanged bytes; AC-23 asserts delta ≤ 2 × (4 + 1); safety suite 28 OK. |
| Every existing test of the three finalization suites passes unmodified. | PASS: `git diff -U0 573b14a6..HEAD` on the three suites removes no line; macOS 28/124/93 OK; container units finalization-safety, finalization-coordinator and finalization-workflow PASS. |

### Acceptance Criteria
| Criterion | Status |
|-----------|--------|
| AC-01 to AC-23 of `.ai/specs/032-finalization-after-stacked-merges.md` hold as written there, distributed as T-01 (AC-01, AC-03 pull request clause, AC-05, AC-07, AC-08, AC-09, AC-14, AC-15, AC-19), T-02 (AC-02, AC-03 remote clause, AC-04, AC-06, AC-10, AC-13, AC-20, AC-21), T-03 (AC-11, AC-12, AC-22, AC-23), T-04 (AC-17, AC-18 and the baseline part of AC-16); AC-16's full-runner gate runs at task Validation on Linux. | PASS: every criterion maps to a named test present and passing at HEAD 98575197 (macOS 28/124/93 OK; container units PASS). AC-18: index row 0045 and the record's Summary state it amends ADR-0025 for stack-merge heads; the architecture finalization paragraph contains `stack-merge`. AC-16: fresh history-bearing clone of HEAD in an ubuntu:24.04 systemd container — sequential run 27/27 units, 0 coverage violations, 2065.0 s, `--write-baseline --previous` reproduces the committed baseline except `revision`; parallel default run (10 jobs) 27/27 units, 0 coverage violations, 562.088 s, ceiling verdict `not-applicable (host-below-reference)` (7934 MiB < 14336 MiB), so 900 s is met by measurement. |

### Off-limits
| Constraint | Status |
|------------|--------|
| Recorded `commits:`, `base_commit:`, `pr:` and `delivery_heads` data are never written or supplemented. | PASS: the helper only adds the journal field `stack_merge_heads`; AC-15 asserts task `state.md` bytes unchanged and `original_tip` equal to the last recorded commit. |
| Pre-review keeps requiring an `OPEN` pull request at the exact original tip and a remote branch at the original tip. | PASS: `pre_review` is not in the diff; AC-14 guard `test_pre_review_keeps_refusing_an_advanced_open_head` passes. |
| `scripts/finalization_recovery.py`, recovery pack contents, recovery commands and `workflows/finalization.md` stay unchanged. | PASS: none is in `git diff --stat 573b14a6..HEAD`; recovery commands remain on original tips. |
| The frozen inventory of `scripts/validate-contracts.sh` (its check list) stays unchanged; re-pinning the source-guard dependency digests and manifest digest after a pinned dependency such as `scripts/finalization_evidence.py` changes is required maintenance, not an inventory change (amended 2026-12-10, see Decomposition Decisions in plan.md). | PASS: `scripts/validate-contracts.sh` is not in the diff; the only fixture changes are the `finalization_evidence.py` dependency digest and the `source_guard.py` manifest digest; the contract-validator unit passed at HEAD in the container. |
| The hook reads no `stack_merge_heads`, pull request receipt or other journal classification as evidence, and makes no network read. | PASS: `stack_merge_heads` appears nowhere in `hooks/git_rails.py`; AC-12(a) forged classification → ask/deny; AC-12(b) field removed → allow. |
| No new refusal code, CLI subcommand or option, and no new hosted-service read. | PASS: only `pr-head-mismatch`/`remote-tip-changed` are raised; no argparse or `gh` call added; the Git allowlist is unchanged. |

### Check Findings
None. `bash scripts/validate-contracts.sh` on a clean clone at 1f5e3bcb: 925 passed, 0 failed, 2 skipped (later commits 7d664ce0 and 98575197 touch only task state; the contract-validator unit also passed at HEAD in both container runs). Lint: `bash -n` clean at HEAD (shellcheck absent, tolerated). Typecheck: none configured.
verification: review task contract none — unavailable

## Code Review

### Findings
1. AC-16 evidence — the parallel ceiling verdict is `not-applicable (host-below-reference)` on the available Linux host (7934 MiB < 14336 MiB); the measured 562.088 s is within 900 s. Record it as measured, not enforced, evidence when promoting the decision record. — optional
2. `hooks/git_rails.py` `finalization_stack_merge` — hook-level tests pin only C-1 conditions 2 (AC-22) and 3 (AC-12 a); conditions 4 to 6 are verified by validator probe only. — optional (carried from T-03)
3. `hooks/git_rails.py` `finalization_stack_merge` — `--end-of-options` in the condition 2 `rev-parse` is redundant after the full-SHA check and fails closed on an older Git, undocumented. — optional (carried from T-03)
4. `hooks/git_rails.py` `finalization_stack_merge` — the per-merge `rev-list <second> --not <first>` prints every commit brought in; on a very large merge it can reach `GIT_READ_SECONDS` and deny with `limit-exceeded` (fail-closed). A per-tip ancestry read would exceed the 4 + N budget; awareness only. — optional
5. `scripts/check-finalization-workflow.py` — the pull-request path has no test for the condition 2 and condition 4 phrases (covered on the remote path by AC-04, AC-10, AC-20). — optional (carried from T-01)
6. `scripts/check-phase-finalize.py` — `test_journal_rebound_to_a_non_stack_remote_lease_is_refused` asserts the code only; no test for a kept journal-bound stack-merge tip that later fails condition 6. — optional (carried from T-02)
7. ADR-0045 is still Provisional with Verification "Not yet verified"; promote it at validation finalize with this evidence. The T-04 `commits:` line mixes full and abbreviated SHAs. — optional

### Summary
0 critical, 0 important, 7 optional. The delivered stack meets every Acceptance Criterion, Invariant and Off-limits constraint; the implementation matches Decision V1, C-1 order and phrases match the helper header and policy text, no planning identifiers appear in product code, and tests drive the real CLI and in-process hook core without repository mocks.
verification: review task review none — unavailable

## Issue List

### Approved
None

### Deferred
1. Record the AC-16 ceiling as measured, not enforced, evidence
    Reason: optional; spec-run override defers optional findings; the evidence is recorded in the ADR Verification at promotion.
2. Add hook-level tests for C-1 conditions 4 to 6
    Reason: optional; spec-run override defers optional findings; behaviour verified by the T-03 validator probe.
3. Drop or document the redundant --end-of-options in the condition 2 read
    Reason: optional; spec-run override defers optional findings; fails closed.
4. Note the unbounded per-merge rev-list output under the read timeout
    Reason: optional; awareness only, fail-closed within REQ-28.
5. Add pull-request-path tests for the condition 2 and condition 4 phrases
    Reason: optional; spec-run override defers optional findings; shared function covered on the remote path.
6. Strengthen the rebound-journal test and cover a kept binding failing condition 6
    Reason: optional; spec-run override defers optional findings; verified by probe.
7. Promote ADR-0045 and normalize the T-04 commit SHAs
    Reason: resolved at validation finalize (ADR promotion and full SHAs recorded there).

## Fix-Tasks
fixes-created: complete
fixes-count: 0
Created: none

## Deferred
- Record the AC-16 ceiling as measured, not enforced, evidence [source: issues] — recorded in ADR-0045 Verification
- Add hook-level tests for C-1 conditions 4 to 6 [source: issues] — optional
- Drop or document the redundant --end-of-options in the condition 2 read [source: issues] — optional
- Note the unbounded per-merge rev-list output under the read timeout [source: issues] — optional, awareness only
- Add pull-request-path tests for the condition 2 and condition 4 phrases [source: issues] — optional
- Strengthen the rebound-journal test and cover a kept binding failing condition 6 [source: issues] — optional
- Promote ADR-0045 and normalize the T-04 commit SHAs [source: issues] — resolved at validation finalize

## Final Verification
verification-record: {"observed_at": "2026-12-11T21:35:53+06:00", "provenance": "independent task validator agent (contract check and code review), separate from the implementers; orchestrator-run clean-clone contract validator", "coverage": "whole delivered diff 573b14a6..15ece854 (helper, hook, coordinator docstring, policy rule, tests, migration map, coverage baseline); full runner on Linux and the three finalization suites on macOS ran at 98575197b9de744b9a2fc3230b89f8aa507391c3; 98575197..af2f7fc6 changes only knowledge records; af2f7fc6..15ece854 adds the integration-branch merges carrying main (specification 035, specs README, memory records) and one task-state commit, no product file; contract validator re-run on clean clones at af2f7fc6 and 15ece854; parallel ceiling verdict not-applicable (host-below-reference), 900 s met by measurement", "source_tips": {".": "15ece8549c29aa69e087ace01466022efb59665a"}, "commands": [{"argv": ["bash", "scripts/run-tests.sh", "--sequential"], "exit_code": 0, "stdout": "27 units passed, 0 not passed; coverage 0 violations; wall 2065.0 s; ceiling not-enforced (sequential-fallback) (at 98575197b9de744b9a2fc3230b89f8aa507391c3)", "stderr": ""}, {"argv": ["bash", "scripts/run-tests.sh"], "exit_code": 0, "stdout": "27 units passed, 0 not passed; coverage 0 violations; wall 562.088 s; ceiling not-applicable (host-below-reference) (at 98575197b9de744b9a2fc3230b89f8aa507391c3)", "stderr": ""}, {"argv": ["python3", "scripts/check-finalization-safety.py"], "exit_code": 0, "stdout": "Ran 28 tests OK (at 98575197b9de744b9a2fc3230b89f8aa507391c3)", "stderr": ""}, {"argv": ["python3", "scripts/check-phase-finalize.py"], "exit_code": 0, "stdout": "Ran 124 tests OK (at 98575197b9de744b9a2fc3230b89f8aa507391c3)", "stderr": ""}, {"argv": ["python3", "scripts/check-finalization-workflow.py"], "exit_code": 0, "stdout": "Ran 93 tests OK (at 98575197b9de744b9a2fc3230b89f8aa507391c3)", "stderr": ""}, {"argv": ["bash", "scripts/validate-contracts.sh"], "exit_code": 0, "stdout": "Passed: 925 Failed: 0 Skipped: 2 (clean clone at 1f5e3bcb0a30b44f0fc35158bb369398b3639acb)", "stderr": ""}, {"argv": ["git", "diff", "--stat", "98575197", "af2f7fc6"], "exit_code": 0, "stdout": "5 files changed: .ai/adr/0045-task-032-stack-merge-finalization.md, .ai/adr/index.md, .ai/memory/progress.md, .ai/memory/state.md, task state.md", "stderr": ""}, {"argv": ["bash", "scripts/validate-contracts.sh"], "exit_code": 0, "stdout": "Passed: 925 Failed: 0 Skipped: 2 (clean clone at af2f7fc6b2d109b4f796e776463cef8dfbb8b320)", "stderr": ""}, {"argv": ["bash", "scripts/validate-contracts.sh"], "exit_code": 0, "stdout": "Passed: 925 Failed: 0 Skipped: 2 (clean clone at 15ece8549c29aa69e087ace01466022efb59665a)", "stderr": ""}]}

## Spec Sync
sync: complete
synced_at: 2026-12-11T17:56:32+06:00
deltas: 0 (implemented-differently: 0, not-implemented: 0, implemented-beyond: 0)
spec: .ai/specs/032-finalization-after-stacked-merges.md
note: every requirement and criterion delivered as written (spec-was-right); the migration map rows and the superseded task-naming row are record maintenance outside the spec's requirements; no completion marker added, following the delivered specs 030 and 031 which carry none

## Improvement Proposals (T-01)
### Do Now
None

### Do Later
None

### Optional
- Add pull-request-path tests for the C-2 phrases of conditions 2 (head object is unavailable) and 4 (merge <sha> brings in no other recorded branch) in scripts/check-finalization-workflow.py; low effect because stack_merge_head is shared with the remote-tip path whose criteria cover both phrases.

## Improvement Proposals (T-02)
### Do Now
None

### Do Later
None

### Optional
- Strengthen test_journal_rebound_to_a_non_stack_remote_lease_is_refused in a later leaf by asserting the REQ-08 reason with the condition 3 phrase (observed by probe); low effect, behaviour already correct.
- Add tests for a kept journal-bound stack-merge tip that later fails condition 6 (refused `has unrelated work; head is not reachable from integration`) and for the DM-1 order when the remote and a pull request report the same head ([remote, pull-request]); low effect, both verified by probe.

## Improvement Proposals (T-03)
### Do Now
None

### Do Later
None

### Optional
- Add safety-suite hook decisions for stack-merge leases that fail C-1 conditions 4, 5 and 6 (merge of a non-candidate commit, unrecorded single-parent commit brought in by a chain merge, lease not an ancestor of integration.tip); today only conditions 2 and 3 are pinned at hook level and 4-6 were verified by validator probe only.
- Drop the redundant --end-of-options from the condition 2 rev-parse read (head is already a validated full SHA) or comment that an older Git without rev-parse support fails closed.

## Improvement Proposals (T-04)
### Do Now
None

### Do Later
None

### Optional
- Pin the docstring sentence that keeps expected_tip, recovery_command, recovery packs and local deletion on original tips in the policy-text test; low effect, AC-17 requires the phrase only in the policy section and the docstring already states it.
