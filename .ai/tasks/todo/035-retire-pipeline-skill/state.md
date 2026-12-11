spec_path: .ai/specs/035-retire-pipeline-skill.md
flow: full
base_branch: main

## Phases
- discovery: complete
- execution: complete
- validation: complete

## Task Analysis

→ archived to state-archive.md

### Assumptions

- Coverage retirement → the owner explicitly approved removing the 16 validator identities listed in the specification on 2026-12-11. The specification records the exact scope and authority.
- flow: full — gate: 1fail 2fail 3fail 4pass. The change touches multiple code and test files, makes retired plans incapable of dispatch, changes shipped eligibility, and needs no database migration. The verified delivery child uses full Discovery before any inline contract.

## Open Questions (batch)

None.

## Decomposition
- decomposition: complete
- subtasks: T-01, T-02, T-03, T-04

## Model Selection
- selection: owner-exception
- authority: On 2026-12-11 the owner explicitly authorized session-default Codex workers without catalog selection for this delivery only.
- provider: openai
- requested: none
- resolved: session default
- actual: unknown
- evidence: delivery decision session-model-approval. The local catalog remains unavailable. The plan intentionally has no model-specific request.

## Solution Design

### Variants

→ archived to state-archive.md

### Decision

Apply retirement at the existing boundaries. Match exact names and workflow entry identities. Keep historical provider evidence and offline fixtures, and verify retired executable behavior is absent from current workflows.

### Autonomous Decision

| Variant | Simplicity | Reversibility | Codebase fit | Testability | Blast radius | Total |
|---|---|---|---|---|---|---|
| Local retirement | 5 | 4 | 5 | 5 | 4 | 23 |
| Common dispatcher | 2 | 3 | 2 | 3 | 2 | 12 |

**Winner:** Local retirement reuses the existing selection, link, and source checks without adding a callable endpoint.
**Anti-overengineering check:** passed. No new dispatch layer.
**Evidence:** Specification contracts, deployment ownership implementation, golden stored-plan validation, and the pinned validator inventory.

### Scope

Retire the two installed names, related runtime-only behavior, and exact owner-approved obsolete assertions. Verify the existing supported routes and live dispatch protection for historical golden cases.

### Off-limits

- Preserve delivery eligibility, integration policy, checkpoint formats, and Finalization gates.
- Preserve historical fixture bytes, foreign installation content, and unapproved test coverage.
- Verify deployment in disposable or staged roots and leave live rollout to separately evidenced work.

### Invariants

- Retain both legacy identities for offline golden and historical telemetry readers.
- Preserve exact ownership and link-target boundaries for managed installation cleanup.
- Retain supported phase guards, TDD order, and independent review before integration.

### Acceptance Criteria

- AC-01. Given an implementation checkout and a fresh staged export, when active sources, invocation references, capability tables, and all harness skill inventories are checked, then neither retired name is an Orchestrail entry or recommendation and `deliver-spec` is present with its existing signature.
- AC-02. Given verified and blocked isolated delivery fixtures, when existing delivery checks run, then the eligible fixture reaches closure only after independent draft review, validated stack, verified integration, and completed Finalization. Blocked fixtures keep their current stops. Standalone stack fixtures retain the local-only default and the ready-PR endpoint with `--allow-pr`.
- AC-03. Given each missing, absent, or unpermitted required capability, when standalone `/spec-run` is requested, then it identifies the first unusable key in the existing order, its exact declaration (`yes`, `no`, `unknown`, or `absent`), and session tool availability or permissions. It shows capability restoration or conditional standalone guidance before any write, branch, worker, or log start.
- AC-04. Given equivalent fresh and resumed quick states with completed Discovery, when `/spec-run` routes them, then it preserves evidence, creates zero leaves or branches, and gives the same resolved task path. It recommends Execution or Validation as appropriate, reports already-completed Validation, and gives no phase recommendation for a blocked question or an out-of-order phase marker.
- AC-05. Given legacy-created full and quick task records with valid checkpoints, when the advised standalone phase is used, then it continues its recorded first incomplete step and stops at the phase boundary, keeping completed predecessors complete. Given malformed or missing prerequisites already covered by a standalone phase guard, the same guard still stops.
- AC-06. Given pending proposals and test or validation fixtures, when standalone and stack paths are checked, then standalone has its three explicit choices, the stack retains pending proposals, and no legacy automatic marker is emitted. The test `--batch` suppresses only duplicate display, and proposal `--batch` records without prompting or applying. The stack approves critical and important findings and defers optional ones in both relevant review flows. Failed Invariants or Off-limits stop. The context check accepts `none` and `spec-run` and rejects `pipeline` as an active orchestrator.
- AC-07. Given an isolated prior manifest-owned install, when upgraded and synced again, then owned retired files and ownership entries are absent in both harnesses, the same retry makes no further retirement change, and supported installed skills remain available.
- AC-08. Given exact retired links and foreign or repointed links, in both resolving and dangling cases, when sync refreshes an eligible project or setup runs in an eligible existing project, then only the exact retired links disappear. Fresh setup and the manual link helper create neither retired link. Foreign links and companion objects remain, with diagnostics for surviving retired-name links. A deferred project follows the existing active-task policy and succeeds on a later eligible refresh.
- AC-09. Given modified and manifest-free legacy skill files, top-level symlink or regular-file objects, and unsafe `SKILL.md` entries, when sync runs, then those objects and any targets remain and diagnostics identify their exact paths for review or an existing unsafe-target stop. A nonempty directory with a verified managed skill loses only that skill and keeps its companion files.
- AC-10. Given historical run labels and legacy task and golden evidence, when historical reporting and offline fixture checks run, then the original labels and digests compare equal and both raw labels can be filtered. Current supported producers retain logging behavior, with zero new production run starts or override events emitted by either retired command.
- AC-11. Given historical flat and quick references, when offline checks and a matching authorized recorded-only import are run, then the projections and recorded input remain usable without invoking an adapter. Given an otherwise eligible live selection resolving to a retired entry, including a prefixed workflow name, live, dry-run, resume and retry paths return the retirement diagnostic before adapter arguments or experiment effects.
- AC-12. Given the pre-change checkout and reviewed implementation, when the retirement regression and full validator are run, then the regression has observed RED on the old checkout and passes on the implementation. The pinned oracle accounts for exact retired checks, surviving checks retain their assertions, and the source guard and coverage ledger verify with required owner evidence for actual reductions and independent evidence for passing replacements.
- AC-13. Given a new mixed plan filtered to a supported live unit, when it runs, then only that supported unit launches, and every retired unit has null arguments. Given an existing mixed plan with non-null retired arguments, an ordinary run reopening an initialized experiment, resume, retry, and additional import refuse with a retired-plan diagnostic and leave its plan, ledger and artifacts byte-identical and readable offline.

### Rejected

→ archived to state-archive.md

## Subtask Progress

T-01 | Retire live dispatch of historical golden workflows | atomic-tests: green | atomic-execution: complete | atomic-validation: complete
  last_action: Independently reviewed the retirement and same-case selection coverage
  target_files: scripts/golden_cases.py, scripts/golden_runner.py, tests/golden-runs.py
  blocker: none
  notes: tdd: integration, four focused tests with 18 intended failures; frozen test file SHA-256 f70e5f97dfef9bff3aa8b8a1cc81fbd75abddd610a4e4250b61d3509df7d2931. Initial host interpreter lacked waitid; recovered with Python 3.13.18. The four frozen methods and decorators match the RED bytes and passed. Independent review confirmed no actual coverage reduction after restoring same-case workflow discrimination. Focused Linux workspace isolation, filtered-critical, and loopback checks passed.
  branch: feat/retire-golden-workflow-dispatch
  base_branch: main
  base_commit: 341b25fe739bd227446ba6cb04fd19b997cba303
  commits: 338cdd309172ffa6346ed43429feb9d9d435bffc, a75f9489d5e3f0fe4e471c82cddbf29e18cfc756, e4c2df37afee5b536a0dee5ab0a5498133326ade, e3c64de67ccdf247154f2a6e8d1d9186f9434def, cf3b1017af4158d919e0d7e15058bf7c95332390
  pr: https://github.com/AlekseiChirkov/orchestrail/pull/298

T-02 | Retire managed legacy skill files and project links | atomic-tests: green | atomic-execution: complete | atomic-validation: complete
  last_action: Independently verified exact diagnostics and companion preservation
  target_files: scripts/check-deploy-skills.py, scripts/deploy-skills.py, scripts/link-skills.sh
  blocker: none
  notes: tdd: integration, six original tests reached RED with 15 intended failures and no errors, then passed unchanged. Independent review found exact-path, unsafe-companion, and owned-companion omissions. Two corrective tests observed three intended RED failures; all eight focused tests then passed unchanged. Full deployment checker 77/77 under physical TMPDIR with isolated homes. The case-insensitive alias and physical TMPDIR failures were recovered. Independent recheck passed.
  branch: fix/retire-managed-skill-links
  base_branch: feat/retire-golden-workflow-dispatch
  base_commit: cf3b1017af4158d919e0d7e15058bf7c95332390
  commits: 0ae523983acd21d92f2dc4c42f42f8c552ad4722, b30f361cf3a12e9f82ad24fac5e75d43ef0b9caa, 8b02316c8353722f26276702c99fd477da6c8cd3, d43de6cc91b7c55701fdf37662e8e0cb2a33d523, ea112ba5580b4f32303b45af857e352e48b13f34, 7bd8c650298b2a1d1b81df4fdc619b735ff60f2e
  pr: https://github.com/AlekseiChirkov/orchestrail/pull/299

T-03 | Preserve guarded standalone recovery | atomic-tests: green | atomic-execution: complete | atomic-validation: complete
  last_action: Independently verified capability diagnostics and ordered handoff preflight
  target_files: workflows/spec-run.md, scripts/check-lint-instructions.py, scripts/check-context-pack.py
  blocker: none
  notes: tdd: smoke, three initial and two corrective tests failed for the expected reason, then passed unchanged. Independent review required applying held tracked cleanliness and validating present optional Finalization markers. Both corrections passed focused recheck and existing context fingerprint checks. Related retired-name lint references remain for the source removal leaf.
  branch: fix/preserve-standalone-recovery
  base_branch: fix/retire-managed-skill-links
  base_commit: 7bd8c650298b2a1d1b81df4fdc619b735ff60f2e
  commits: 377b1623bbf5d852a999f461daa606ff4a684bf2, de09c4be40ed93df661d2f0c89954b3d18a2ffb0, c164fa7dc8d84e1b768517b8123017dc086ee0b4, aa4755a08170daedb2e4cce5cb98d3cd523c2379, 5971cccf099b9de49ff9a9a4ac0c847bae50a1a8, 86d5c74bd275aeb5f949b61cf63237fe44dbe9ad
  pr: https://github.com/AlekseiChirkov/orchestrail/pull/301

T-04 | Remove the retired workflow from active instructions | atomic-tests: green | atomic-execution: complete | atomic-validation: complete
  last_action: Passed independent source review and staged verification for both harnesses
  target_files: .ai/adr/0046-retire-legacy-pipeline-skill.md, .ai/adr/index.md, .ai/memory/architecture.md, .ai/principles/architecture.md, .ai/principles/domain.md, .ai/specs/019-local-repair-and-escalation.md, docs/GOLDEN-RUNS.md, docs/PIPELINE.md, docs/README.md, docs/USAGE.md, docs/analysis/2026-12-11-legacy-workflow-retirement.md, rules/contract-execution-control.md, rules/contract-finalization-state.md, rules/contract-loads.md, rules/contract-phase-control.md, rules/contract-phases.md, rules/contract-run-log-routing.md, rules/contract-run-log.md, rules/contract-tdd-lifecycle.md, rules/protocol-autonomous-decision.md, scripts/check-context-tiering.py, scripts/check-finalization-workflow.py, scripts/check-inventory-amendment.py, scripts/check-lint-instructions.py, scripts/deploy-skills.py, scripts/link-skills.sh, scripts/lint-instructions.py, scripts/retired-workflows.txt, scripts/test-coverage-baseline.json, scripts/validate-contracts.sh, tests/fixtures/validator-runtime/source_guard.py, tests/fixtures/validator-runtime/source_guard_exceptions.json, tests/fixtures/validator-runtime/workflow-retirement-amendment.json, tests/golden-runs.py, tests/hook-workflow-contract.sh, tests/validator-runtime-oracle.py, tests/workflow-instructions.py, workflows/atomic-execution-tests.md, workflows/composite-validation.md, workflows/discovery.md, workflows/execution-finalize.md, workflows/execution.md, workflows/pipeline.md, workflows/validation-finalize.md, workflows/validation-issues.md, workflows/validation.md
  blocker: none
  notes: tdd: smoke, stale entry, active condition, obsolete producer, and isolated linter failures observed before implementation. Frozen retirement and historical filtering checks passed unchanged. Compared 70 retained validator checks on both revisions and verified exactly the 16 owner-approved retirements. The initial stage run exposed an omitted relocation fixture dependency and sandbox process permissions. The host run exposed missing native sha256sum PATH, worktree deletion before staging, an exact version-warning pin, and an unrelated hook fixture watchdog timeout. Fixture and pin fixes passed independently. The isolated Linux stage at 1c89ee3f passed the full validator with 910 passed, 0 failed, and 2 skipped, then generated and verified both harness inventories. The Linux full runner now verifies the complete baseline.
  branch: refactor/retire-legacy-pipeline-skill
  base_branch: fix/preserve-standalone-recovery
  base_commit: 86d5c74bd275aeb5f949b61cf63237fe44dbe9ad
  commits: 060750bc7d193dcd6e4543e9261ea4887c21bdff, 02fbc5a1943a9905a6cb18b92691cca3ad0a047f, 1c89ee3f6e289b61d0763ddbb25cc3d6db893779, 7a4e6b5a44defc36fd2e94060c0465af30e45872
  pr: https://github.com/AlekseiChirkov/orchestrail/pull/303

T-05-fix-retired-skill-path-spelling | Protect case-distinct legacy skill paths | atomic-tests: green | atomic-execution: complete | atomic-validation: complete
  last_action: Independently verified exact spelling and held-directory identity before removal
  target_files: scripts/deploy-skills.py, scripts/check-deploy-skills.py
  blocker: none
  notes: tdd: integration, three initial tests observed six intended failures and one corrective race test reproduced deletion after directory replacement. Production and supplemental correction independently passed. The full deployment checker passed 81/81. The selected-source fixture copies required retirement metadata without modifying original test assertions.
  branch: fix/protect-retired-skill-path-spelling
  base_branch: refactor/retire-legacy-pipeline-skill
  base_commit: 7a4e6b5a44defc36fd2e94060c0465af30e45872
  commits: 9180268a85d86cc85689742706ebd38532e278bd, 6081b50acfbff089646e68ac12a67e1c01e7cbed, dd424ff75cba42ff928de3e8581977cbbc58b9f8, dfc927e93ac7f016825235ad4052ba8895ba3c85, af35bd73dff64371b0447324797de870a90fa5e8
  pr: https://github.com/AlekseiChirkov/orchestrail/pull/304

T-06-fix-historical-golden-attempts | Protect historical golden experiment writes | atomic-tests: green | atomic-execution: complete | atomic-validation: complete
  last_action: Independently verified retirement before writes to existing attempts
  target_files: scripts/golden_runner.py, scripts/golden_evaluation.py, tests/golden-runs.py
  blocker: none
  notes: tdd: integration, one new test observed four intended assertion failures and passed unchanged. Five retirement and fourteen prior tests passed. Independent review confirmed approval before compatibility check, refusal before any attempt or ledger write, preserved compatible and offline paths, and no catalog dependency for stored data.
  branch: fix/protect-historical-golden-attempts
  base_branch: fix/protect-retired-skill-path-spelling
  base_commit: af35bd73dff64371b0447324797de870a90fa5e8
  commits: 30768277ab5390736afa910cb8dfd1e24604099a, 8dedea31fdc5f80cb8f214b9db8fdc5018fe6b53, 4ed148b2151ae3a09665afe1e3d31c69eda41d96
  pr: https://github.com/AlekseiChirkov/orchestrail/pull/305

T-07-fix-retirement-verification-fixtures | Reconcile retained retirement verification fixtures | atomic-tests: green | atomic-execution: complete | atomic-validation: complete
  last_action: Independently verified retained active and historical assertions
  target_files: scripts/check-context-tiering.py, scripts/check-lint-instructions.py, docs/audits/workflow-retirement-source.txt, tests/fixtures/validator-runtime/source_guard.py, tests/fixtures/validator-runtime/source_guard_exceptions.json
  blocker: none
  notes: tdd: integration, reproduced the incomplete disposable source and the retired-path historical lookups before correction. All original test method identities and approved result removals are preserved. The affected Linux suites passed 290/290 and 97/97, and independent review verified the exact historical bytes and guard pin scope. Whole-stack validation checks remain in progress.
  branch: fix/align-retirement-verification-fixtures
  base_branch: fix/protect-historical-golden-attempts
  base_commit: 4ed148b2151ae3a09665afe1e3d31c69eda41d96
  commits: 982601d9e6c967df4dffb06c85fbf3493feb5cc6, 7a4b9168a157c6c15d11c48a8437ee7ef957060a, 36bfcce93bd97f3cd4c010115f27c7268437eae3
  pr: https://github.com/AlekseiChirkov/orchestrail/pull/307

T-08-fix-replaced-retired-skill-files | Preserve a replacement retired skill file | atomic-tests: green | atomic-execution: complete | atomic-validation: complete
  last_action: Independently verified replacement preservation and actual file diagnostics
  target_files: scripts/deploy-skills.py, scripts/check-deploy-skills.py, tests/fixtures/validator-runtime/source_guard.py, tests/fixtures/validator-runtime/source_guard_exceptions.json
  blocker: none
  notes: tdd: integration, two tests observed three intended failures before implementation. Both cases and five retained cases passed independently. Full isolated deployment ran 83/83, source guard and all 27 inventory oracle cases passed. Only four existing dependency hashes and the manifest hash changed in guard evidence, with the inventory unchanged.
  branch: fix/protect-replaced-retired-skill-files
  base_branch: fix/align-retirement-verification-fixtures
  base_commit: 36bfcce93bd97f3cd4c010115f27c7268437eae3
  commits: e0c10935969f27e59a0d4d83b2ae6971b76c1995, 6a4d04a341b3b14999c79f87502d4e2c1cfc7964, 8887a7ac842d3f1afd80bdba6684f67b4c3f6ad4, 2d2ce1d7c29141602b6f4b2555c59906fdddeea3
  pr: https://github.com/AlekseiChirkov/orchestrail/pull/308

## Execution Report

The four implementation leaves and four approved fixes preserved their failing test commits and passed independent review. The full release runner passed all 27 units with zero coverage violations. The last product fix passed the deployment suite and the isolated staged validator for both harnesses. No execution proposals required application.

Final verification: PASS

## Contract Check

contract-format: exact

### Invariants

| Invariant | Status |
|---|---|
| Retain both legacy identities for offline golden and historical telemetry readers. | PASS: Both raw run labels are retained by the independent historical filter and offline golden suites. |
| Preserve exact ownership and link-target boundaries for managed installation cleanup. | PASS: The Linux deployment suite passed 83 exact ownership, target identity, retry and replacement tests. |
| Retain supported phase guards, TDD order, and independent review before integration. | PASS: Every leaf retains observed RED, independent GREEN and a reviewed plan status. The delivery and phase handoff suites passed. |

### Acceptance Criteria

| Criterion | Status |
|---|---|
| AC-01. Given an implementation checkout and a fresh staged export, when active sources, invocation references, capability tables, and all harness skill inventories are checked, then neither retired name is an Orchestrail entry or recommendation and `deliver-spec` is present with its existing signature. | PASS: The retired-workflow guard and staged export passed. Claude and Codex both contain deliver-spec and contain neither retired entry or alias. Instructions and capability inventory passed the contract validator. |
| AC-02. Given verified and blocked isolated delivery fixtures, when existing delivery checks run, then the eligible fixture reaches closure only after independent draft review, validated stack, verified integration, and completed Finalization. Blocked fixtures keep their current stops. Standalone stack fixtures retain the local-only default and the ready-PR endpoint with `--allow-pr`. | PASS: The Linux full runner passed the existing delivery-handoff, protected publication, Finalization and local or ready standalone stack cases. |
| AC-03. Given each missing, absent, or unpermitted required capability, when standalone `/spec-run` is requested, then it identifies the first unusable key in the existing order, its exact declaration (`yes`, `no`, `unknown`, or `absent`), and session tool availability or permissions. It shows capability restoration or conditional standalone guidance before any write, branch, worker, or log start. | PASS: The independent handoff review and the capability projection regression passed for the unavailable capability and permission cases in declaration order. |
| AC-04. Given equivalent fresh and resumed quick states with completed Discovery, when `/spec-run` routes them, then it preserves evidence, creates zero leaves or branches, and gives the same resolved task path. It recommends Execution or Validation as appropriate, reports already-completed Validation, and gives no phase recommendation for a blocked question or an out-of-order phase marker. | PASS: The independent handoff review passed fresh and resumed quick states, invalid optional Finalization markers, blocked questions and tracked-status preflight. |
| AC-05. Given legacy-created full and quick task records with valid checkpoints, when the advised standalone phase is used, then it continues its recorded first incomplete step and stops at the phase boundary, keeping completed predecessors complete. Given malformed or missing prerequisites already covered by a standalone phase guard, the same guard still stops. | PASS: Standalone guard and continuation fixtures were independently reviewed with the full workflow and context inventory runs passing in Linux. |
| AC-06. Given pending proposals and test or validation fixtures, when standalone and stack paths are checked, then standalone has its three explicit choices, the stack retains pending proposals, and no legacy automatic marker is emitted. The test `--batch` suppresses only duplicate display, and proposal `--batch` records without prompting or applying. The stack approves critical and important findings and defers optional ones in both relevant review flows. Failed Invariants or Off-limits stop. The context check accepts `none` and `spec-run` and rejects `pipeline` as an active orchestrator. | PASS: The staged contract validator verified standalone and stack choices, both batch paths, critical gates and the allowed orchestrator vocabulary. |
| AC-07. Given an isolated prior manifest-owned install, when upgraded and synced again, then owned retired files and ownership entries are absent in both harnesses, the same retry makes no further retirement change, and supported installed skills remain available. | PASS: The final 83-case deployment suite verified both owned installations, repeated upgrade and retained supported skills. |
| AC-08. Given exact retired links and foreign or repointed links, in both resolving and dangling cases, when sync refreshes an eligible project or setup runs in an eligible existing project, then only the exact retired links disappear. Fresh setup and the manual link helper create neither retired link. Foreign links and companion objects remain, with diagnostics for surviving retired-name links. A deferred project follows the existing active-task policy and succeeds on a later eligible refresh. | PASS: Deployment, setup and manual link fixtures passed exact retired links, aliases, preserved foreign and dangling objects, and the later eligible refresh. |
| AC-09. Given modified and manifest-free legacy skill files, top-level symlink or regular-file objects, and unsafe `SKILL.md` entries, when sync runs, then those objects and any targets remain and diagnostics identify their exact paths for review or an existing unsafe-target stop. A nonempty directory with a verified managed skill loses only that skill and keeps its companion files. | PASS: Final deployment tests preserved modified, unowned, unsafe, case-distinct and replacement objects and checked actual diagnostic filenames and companion files. |
| AC-10. Given historical run labels and legacy task and golden evidence, when historical reporting and offline fixture checks run, then the original labels and digests compare equal and both raw labels can be filtered. Current supported producers retain logging behavior, with zero new production run starts or override events emitted by either retired command. | PASS: The historical fixture digests and both raw filter labels passed. Source guards excluded both old command producers from the active inventory. |
| AC-11. Given historical flat and quick references, when offline checks and a matching authorized recorded-only import are run, then the projections and recorded input remain usable without invoking an adapter. Given an otherwise eligible live selection resolving to a retired entry, including a prefixed workflow name, live, dry-run, resume and retry paths return the retirement diagnostic before adapter arguments or experiment effects. | PASS: Historical projections and recorded-only imports passed alongside denial before adapter effects, including prefixed workflow names. |
| AC-12. Given the pre-change checkout and reviewed implementation, when the retirement regression and full validator are run, then the regression has observed RED on the old checkout and passes on the implementation. The pinned oracle accounts for exact retired checks, surviving checks retain their assertions, and the source guard and coverage ledger verify with required owner evidence for actual reductions and independent evidence for passing replacements. | PASS: All RED commits precede their implementation. The recorded owner-authorized comparative oracle accounts for exactly 16 retired identities and 70 retained comparative checks. The release coverage ledger and exact candidate source guard passed. |
| AC-13. Given a new mixed plan filtered to a supported live unit, when it runs, then only that supported unit launches, and every retired unit has null arguments. Given an existing mixed plan with non-null retired arguments, an ordinary run reopening an initialized experiment, resume, retry, and additional import refuse with a retired-plan diagnostic and leave its plan, ledger and artifacts byte-identical and readable offline. | PASS: Mixed plan tests passed supported-only launches and null retired arguments. Incompatible stored plans refused reopen, resume, retry, import, evaluation and usage attachment without a byte change. |

### Off-limits

| Constraint | Status |
|---|---|
| Preserve delivery eligibility, integration policy, checkpoint formats, and Finalization gates. | PASS: The full release included existing eligibility, checkpoint, ordered integration and Finalization suites. Their authored gates are outside the product delta. |
| Preserve historical fixture bytes, foreign installation content, and unapproved test coverage. | PASS: Preserved source quotation and fixture bytes were independently reviewed. Deployment preserved foreign content and recorded only the exact authorized validator retirements. |
| Verify deployment in disposable or staged roots and leave live rollout to separately evidenced work. | PASS: Both harnesses were verified in an isolated staged export. The delivery uses no live deployment criterion. |

## Code Review

### Findings

1. Exact path ownership and diagnostics during retired skill cleanup
2. Historical experiment updates bypassing the retired-plan guard
3. Retained verification fixtures omit retirement dependencies and expect the retired source
4. The verified file can be replaced in the held directory before unlink

### Summary

Independent task-level review found required repairs before promotion. Retirement must preserve case-distinct objects even when a manifest path aliases their bytes and report preserved link targets. Old incompatible experiments refuse evaluation and usage attachment before writes. Retained Linux test inputs and architecture counts have been reconciled. Deployment verifies the file and directory identity at the removal boundary and reports observed paths and targets. Independent reviews passed all four scoped repairs.

## Issue List

### Approved

1. Exact path ownership and diagnostics during retired skill cleanup
    Reason: Automatically approved as critical under stack validation. Preserve exact registered spelling and report the observed foreign link target.
2. Historical experiment updates bypassing the retired-plan guard
    Reason: Automatically approved as important under stack validation. Refuse writes into historical attempt evidence and the experiment ledger while keeping offline readers and derived reports supported.
3. Retained verification fixtures omit retirement dependencies and expect the retired source
    Reason: Automatically approved as important. Existing method identities and meaningful assertions stay covered.
4. The verified file can be replaced in the held directory before unlink
    Reason: Automatically approved as critical after an independent exact reproduction. Include the literal diagnostic for an unowned case alias.

### Deferred

None

## Fix-Tasks

fixes-created: complete
fixes-count: 4
Created: T-05-fix-retired-skill-path-spelling, T-06-fix-historical-golden-attempts, T-07-fix-retirement-verification-fixtures, T-08-fix-replaced-retired-skill-files

### Fix Classification

| Issue | Severity | Gate 1 | Gate 2 | Gate 3 | Gate 4 | Grouping | Branch |
|---|---|---|---|---|---|---|---|
| #1 Exact path ownership and diagnostics during retired skill cleanup | critical | pass | pass | fail | pass | dedicated | T-05-fix-retired-skill-path-spelling |
| #2 Historical experiment updates bypassing the retired-plan guard | important | pass | pass | fail | pass | dedicated | T-06-fix-historical-golden-attempts |
| #3 Retained verification fixtures omit retirement dependencies and expect the retired source | important | fail | pass | pass | pass | dedicated | T-07-fix-retirement-verification-fixtures |
| #4 The verified file can be replaced in the held directory before unlink | critical | pass | pass | fail | pass | dedicated | T-08-fix-replaced-retired-skill-files |

## Deferred

None

## Spec Sync

sync: complete
synced_at: 2026-12-11T20:13:00+06:00
deltas: 0 (implemented-differently: 0, not-implemented: 0, implemented-beyond: 0)
spec: .ai/specs/035-retire-pipeline-skill.md

## Final Verification

verification-record: {"observed_at":"2026-12-11T20:13:00+06:00","provenance":"Independent leaf and task reviews, sealed Linux release report and export, and native scoped checks on the recorded source tip.","coverage":"Full Linux release runner passed 27 of 27 units with zero coverage violations on 7a4b9168a157c6c15d11c48a8437ee7ef957060a (report SHA-256 38527e77457658e46d01565db245735ffe797963b0f11b3711fc63fc24914dd0, ceiling not applicable with explicit jobs). On 8887a7ac842d3f1afd80bdba6684f67b4c3f6ad4, the isolated release verifier passed 83 deployment, 10 context deployment, and 27 inventory cases, with source guard (focused log SHA-256 eda6e3dc92abdb4fded9b1fee924b7ba4156c84d879a52a1df4453c97db28782). The exact same candidate passed the staged sync's validator (910 passed, zero failures, two skips) and both generated inventories (staged log SHA-256 7782230a307772bb0129e4b068bdb76b381b5fcfa99998e5e34ce933d47d3cd0). The recorded tip adds only the reviewed subtask description and the two scoped checks passed on that history. No live installation was performed.","source_tips":{".":"2d2ce1d7c29141602b6f4b2555c59906fdddeea3"},"commands":[{"argv":["bash","scripts/validate-contracts.sh","--retired-workflow-only"],"exit_code":0,"stdout":"","stderr":""},{"argv":["/private/tmp/orchestrail-035-python313/bin/python","-I","-B","tests/fixtures/validator-runtime/source_guard.py","--root","/private/tmp/orchestrail-035-worktree"],"exit_code":0,"stdout":"nested validator source guard: pass\n","stderr":""}]}
