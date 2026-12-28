spec_path: .ai/specs/completed/049-stacked-merge-followup.md
contract_version: 0.9.0
flow: full
branch_model: per-composite

## Phases
- discovery: complete
- execution: complete
- validation: complete
- finalization: complete

## Task Analysis
The prior review left failure-path and evidence-order checks to manual probes.
Replace those probes with tests in the existing disposable Git fixtures.
Read hooks/git_rails.py to verify the independent check order and Git timeout.
Read scripts/phase-finalize.py to verify the recovery guarantee.
Read scripts/finalization_evidence.py to verify refusal reasons and binding reuse.
Read scripts/check-finalization-safety.py, scripts/check-finalization-workflow.py
and scripts/check-phase-finalize.py to verify fixture boundaries and controls.

### Assumptions
- Full delivery. The quick gate fails on four affected files, including three test files. Existing invariants and runtime behavior stay unchanged. No schema change or migration.
- Retain the optional Git flag and document compatibility under ADR-0045. Do not change the accepted policy.
- Draft e1bb97ed7670b9b7c3acdc1440a954530fb502624e4d899091cbe0eb97c5cb8b reviewed independently. Scores 93 and 100. The handoff and attribution findings are resolved.

## Open Questions (batch)
None

## Solution Design
### Decision
Use the existing public helper and hook fixtures. A single leaf covers the shared
stack graph and policy text, avoiding separate changes to the same safety suite.
A second fixture framework would duplicate journal and recovery setup.
No architectural change. Use the current session without model or effort overrides.

### Off-limits
- No runtime policy changes, archive publication, real cleanup during tests, installation or deployment.

### Invariants
- Keep independent hook checks, original recovery tips, remote-first evidence and existing read limits.

### Acceptance Criteria
- AC-01 (REQ-01) Given a valid journal and matching command, when each lease is tested separately, then the hook guards a merge bringing in no other candidate, a merge bringing in a candidate plus an unrecorded single-parent commit, and an otherwise valid merge outside integration. Isolate each failed check and allow the valid control.
- AC-02 (REQ-02) Given verified merged receipts, when the head is absent locally or a chain merge brings in no other candidate, then tests require `pr-head-mismatch` and respectively `head object is unavailable` or `merge <full sha> brings in no other recorded branch` with the fixture SHA.
- AC-03 (REQ-03) Given a rebound lease on a single-parent descendant, when recording cleanup, then tests require `remote-tip-changed` with `head is not a merge-only first-parent descendant of the recorded tip`.
- AC-04 (REQ-04) Given a kept journal binding and unchanged remote lease, when integration loses the merge but retains original tips, then tests require `remote-tip-changed` with `has unrelated work; head is not reachable from integration`.
- AC-05 (REQ-05) Given a verified receipt and remote reporting one advanced head, when assessed, then tests require the remote entry followed by the pull request entry with matching SHA and distinct references.
- AC-06 (REQ-06) Given the coordinator header, when the recovery sentence is absent, then the safety text check fails for loss of the original-tip guarantee for expected_tip, recovery_command, recovery packs and local deletion.
- AC-07 (REQ-07) Given the hook documentation, when reviewed, then it explains why unsupported `--end-of-options` fails closed even for validated SHAs and why the Git timeout does not bound the volume of per-merge `rev-list` output.
- AC-08 (REQ-08) Given the original specification and deferred items, when the handoff is checked, then the recorded SHA-256 matches the original file, each finding and proposal has a disposition, and the plan identifies affected links, retained historical evidence and the portfolio coordinator as owner of publication under `.ai/specs/completed/` after integration.

## Subtask Progress
T-01 | Stacked merge regression coverage | atomic-tests: green | atomic-execution: complete | atomic-validation: complete
  last_action: Passed 4 safety, 2 workflow and 2 coordinator checks. Verified archive references and unchanged executable hook AST.
  target_files: scripts/check-finalization-safety.py, scripts/check-finalization-workflow.py, scripts/check-phase-finalize.py, hooks/git_rails.py
  blocker: none
  notes: tdd: smoke — python3 -B scripts/check-finalization-safety.py test_stack_merge_hook_documents_git_read_limits failed on all six missing documentation phrases before implementation. GREEN uses a test subject because regression coverage is the deliverable.
         verification: review T-01 check none — full review, ORCHESTRAIL_HOME unavailable
  branch: chore/stacked-merge-regressions
  base_branch: main
  base_commit: 0cb2e87b19cc1f50d8858c19989f7f6f6b697e9c
  commits: d40b30db921598d1c7454b1b716dffe533950af9, 68b1bb8e96a38a5bc0b03c8882486b9797af5f77, 44699ffdd341ccfc9f3ca858816188652654accb, 7dce289a462d22ecc7f6d6e54d31595e31b5bbfd
  pr: https://github.com/AlekseiChirkov/orchestrail/pull/473

## Archive handoff
The portfolio coordinator owns publication after integration. Move
`.ai/specs/032-finalization-after-stacked-merges.md` under `.ai/specs/completed/`.
The verified original SHA-256 is `14e4321c6a8bf7b1a5e75fc3cb2476f27a68b88ee3551400f8c9dacc6e894909`.
Refresh the roadmap at .ai/specs/README.md, the current spec_path in
.ai/tasks/completed/032-finalization-after-stacked-merges/state.md and the
deferred index in .ai/memory/state.md. Preserve the audit history in that
state, T-01's description, ADR-0045 and fix-02-finalization-stacked-merge-heads.
The historical timing was measured without an enforced ceiling. ADR-0045 and
the recorded commit normalization were already settled at validation.
The remaining items map to AC-01 (hook), AC-02 (receipts), AC-03 and AC-04
(journal), AC-05 (ordering), AC-06 (recovery) and AC-07 (both Git read notes).

## Model Selection
selection-openai: {"decisions":{"T-01":{"confidence":"preliminary","description_sha256":"759e09fcbdb57b64bcb74da37e75825b7a1af4c0520396ecf2859b62f8b7a86c","effort":null,"evidence":["Codex session with authorized inherited worker, messaging and shell","Active worker inherits parent configuration without overrides"],"kind":"session-default","model":null,"observation_date":"2026-12-28","observed_default":null,"provider":"openai","reasons":["No verified candidate with current support and requested effort","Observed permitted session route"],"route_observation":"Active worker inherits parent configuration without overrides","row_sha256":"e0dd7c15317e0daee45e50688fc953f34bae6e2fc56ed023a865120f17cfb085","status":"selected","unknowns":["verified-effort-support-unconfirmed","inherited-effort","quality-unknown","default-identity-unknown"]}},"provider":"openai","selection":"complete"}

## Execution Report

Cover invalid stack leases, failure reasons and remote-before-pull-request ordering. Document the Git read timeout and output limits. Runtime policy is unchanged.

Four safety checks, two workflow checks and two coordinator checks passed. Independent reruns confirmed the original-tip recovery checks, failure reasons and ordering.

The complete offline Linux contract rerun passed 1,010 checks with zero failures. Two optional private hygiene checks were skipped. The first run hit installation timeouts and lacked a local main branch for the historical audit. The successful rerun used memory-backed temporary files and restored the verified local main reference in the disposable clone, without changing tests or timeouts.

Full review used the native commands because the scoped launcher was unavailable. The optional run log was unavailable. The inherited execution route did not set model or effort overrides. No deployment or release.

## Contract Check
contract-format: exact

### Invariants
| Invariant | Status |
|---|---|
| Keep independent hook checks, original recovery tips, remote-first evidence and existing read limits. | PASS: The independent review inspected each invalid graph, positive control, receipt and coordinator assertion. Refusal checks preserve the original status assertion and now verify the reason as well. The hook AST without the new docstring is unchanged. |

### Acceptance Criteria
| Criterion | Status |
|---|---|
| AC-01 (REQ-01) Given a valid journal and matching command, when each lease is tested separately, then the hook guards a merge bringing in no other candidate, a merge bringing in a candidate plus an unrecorded single-parent commit, and an otherwise valid merge outside integration. Isolate each failed check and allow the valid control. | PASS: Three separate graph failures and the valid control exercise the independent hook. |
| AC-02 (REQ-02) Given verified merged receipts, when the head is absent locally or a chain merge brings in no other candidate, then tests require `pr-head-mismatch` and respectively `head object is unavailable` or `merge <full sha> brings in no other recorded branch` with the fixture SHA. | PASS: Verified receipts cover absent objects and an unrelated second parent with exact reasons. |
| AC-03 (REQ-03) Given a rebound lease on a single-parent descendant, when recording cleanup, then tests require `remote-tip-changed` with `head is not a merge-only first-parent descendant of the recorded tip`. | PASS: The substituted single-parent lease is rejected with the expected diagnostic. |
| AC-04 (REQ-04) Given a kept journal binding and unchanged remote lease, when integration loses the merge but retains original tips, then tests require `remote-tip-changed` with `has unrelated work; head is not reachable from integration`. | PASS: The retained lease loses integration ancestry and is refused without changing the original tips. |
| AC-05 (REQ-05) Given a verified receipt and remote reporting one advanced head, when assessed, then tests require the remote entry followed by the pull request entry with matching SHA and distinct references. | PASS: The combined receipt lists the remote before the pull request with one head and distinct references. |
| AC-06 (REQ-06) Given the coordinator header, when the recovery sentence is absent, then the safety text check fails for loss of the original-tip guarantee for expected_tip, recovery_command, recovery packs and local deletion. | PASS: The recovery test checks all four original-tip obligations. |
| AC-07 (REQ-07) Given the hook documentation, when reviewed, then it explains why unsupported `--end-of-options` fails closed even for validated SHAs and why the Git timeout does not bound the volume of per-merge `rev-list` output. | PASS: The helper now explains the validated full SHA, older Git refusal and the per-merge timeout and output limits. |
| AC-08 (REQ-08) Given the original specification and deferred items, when the handoff is checked, then the recorded SHA-256 matches the original file, each finding and proposal has a disposition, and the plan identifies affected links, retained historical evidence and the portfolio coordinator as owner of publication under `.ai/specs/completed/` after integration. | PASS: The original digest, scope and preserved records are listed in the handoff. |

### Off-limits
| Constraint | Status |
|---|---|
| No runtime policy changes, archive publication, real cleanup during tests, installation or deployment. | PASS: Independent review of the complete product diff against 0cb2e87b confirmed scope. |

## Code Review

### Findings
None

### Summary
The independent review inspected each invalid graph, positive control, receipt and coordinator assertion. Refusal checks preserve the original status assertion and now verify the reason as well. The hook AST without the new docstring is unchanged.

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
verification-record: {"observed_at":"2026-12-28T02:46:36Z","source_tips":{".":"7dce289a462d22ecc7f6d6e54d31595e31b5bbfd"},"provenance":"Independent review and exact committed delta verification","coverage":"The independently repeated Git read-limit and original-tip guidance tests passed on the reviewed tip. Verified the complete delivery diff and rendered task history against current memory. The only change after the product tests was the task-local history file. Full product checks and limitations are recorded separately.","commands":[{"argv":["git","diff","--check","0cb2e87b","HEAD"],"exit_code":0,"stdout":"","stderr":""},{"argv":["python3","-IB","-c","from pathlib import Path\nimport sys\nsys.path.insert(0,\"scripts\")\nfrom delivery_knowledge import STATE,PROGRESS,parse_deltas,render\ndelta=parse_deltas(Path(sys.argv[1]).read_bytes())\nassert len(delta)==2\nfiles={STATE:Path(STATE).read_bytes(),PROGRESS:Path(PROGRESS).read_bytes()}\npreview=render(files,delta)\nassert not preview.conflicts and all(files[item.path]!=preview.files[item.path] and item.after.encode() in preview.files[item.path] for item in delta)\nassert preview.files[PROGRESS].startswith(files[PROGRESS])\nprint(\"Verified task history and append-only progress.\")",".ai/tasks/todo/049-stacked-merge-followup/knowledge-deltas.json"],"exit_code":0,"stdout":"Verified task history and append-only progress.\n","stderr":""},{"argv":["python3","-IB","scripts/check-finalization-safety.py","test_stack_merge_hook_documents_git_read_limits","test_policy_and_helper_header_document_stack_merge_heads_and_original_tip_recovery"],"exit_code":0,"stdout":"","stderr":"test_policy_and_helper_header_document_stack_merge_heads_and_original_tip_recovery (__main__.SafetyChecks.test_policy_and_helper_header_document_stack_merge_heads_and_original_tip_recovery) ... ok\ntest_stack_merge_hook_documents_git_read_limits (__main__.SafetyChecks.test_stack_merge_hook_documents_git_read_limits) ... ok\n\n----------------------------------------------------------------------\nRan 2 tests in 1.427s\n\nOK\n"}]}

## Reconciliation
No architectural change or revised requirements. The task-local deltas update memory and progress after integration. Shared roadmap and original archive publication belong to the portfolio owner.

## Spec Sync
sync: complete
synced_at: 2026-12-28T03:57:54+00:00
deltas: 0 (implemented-differently: 0, not-implemented: 0, implemented-beyond: 0)
spec: .ai/specs/completed/049-stacked-merge-followup.md
