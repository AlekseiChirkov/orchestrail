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
  notes: tdd: integration, four focused tests with 18 intended failures; frozen test file SHA-256 f70e5f97dfef9bff3aa8b8a1cc81fbd75abddd610a4e4250b61d3509df7d2931. Initial host interpreter lacked waitid; recovered with Python 3.13.18. The four frozen methods and decorators match the RED bytes and passed. Independent review confirmed no actual coverage reduction after restoring same-case workflow discrimination. Focused Linux workspace isolation, filtered-critical, and loopback checks passed. An equipped isolated replay failed 18 intended subcases across four tests at c8038f69 and passed all four at 63d9f14a. An initial host dependency skip was recovered.
  branch: feat/retire-historical-golden-dispatch
  base_branch: main
  base_commit: 62e40e28a460d0a6e46d05ab1c340b660774f241
  commits: 25ecc15580bcfb7f10d571e283afb87cb3af6f5d, c8038f69292adbce344caef6c7cadfcf88474d75, 4fcf40dea9498a8470d984cb7b392e09829d60d0, 63d9f14aaadd0bc0d24ec65ec59c778713019cc3, a8d522472ce608ec35492857b205745298761d62, c209ad229ea7f7c002072563a0b54b16fbadae0b
  pr: https://github.com/AlekseiChirkov/orchestrail/pull/317

T-02 | Retire managed legacy skill files and project links | atomic-tests: green | atomic-execution: complete | atomic-validation: complete
  last_action: Independently verified exact diagnostics and companion preservation
  target_files: scripts/check-deploy-skills.py, scripts/deploy-skills.py, scripts/link-skills.sh
  blocker: none
  notes: tdd: integration, six original tests reached RED with 15 intended failures and no errors, then passed unchanged. Independent review found exact-path, unsafe-companion, and owned-companion omissions. Two corrective tests observed three intended RED failures; all eight focused tests then passed unchanged. Full deployment checker 77/77 under physical TMPDIR with isolated homes. The case-insensitive alias and physical TMPDIR failures were recovered. Independent recheck passed. The isolated replay reproduced 15 original and three companion RED failures. All eight tests passed on 6dcfcf10.
  branch: fix/retire-owned-skill-installations
  base_branch: feat/retire-historical-golden-dispatch
  base_commit: c209ad229ea7f7c002072563a0b54b16fbadae0b
  commits: 085195f9a378d3bf14f90e2570ca412468da686c, b4c61815ab7f7b73a1d52d0fe6c2ca2f9a44e0af, b534ca422ba9c11bf2fcae96b22ccfd6c61658a6, 6dcfcf104f6f12da133d027c805a4bf55c375d63, 46f6a9e658fce790081bede11df31751cbbaed9c, ecd81d039e036d47529c1381d72df63c37d9d330
  pr: https://github.com/AlekseiChirkov/orchestrail/pull/316

T-03 | Preserve guarded standalone recovery | atomic-tests: green | atomic-execution: complete | atomic-validation: complete
  last_action: Independently verified capability diagnostics and ordered handoff preflight
  target_files: workflows/spec-run.md, scripts/check-lint-instructions.py, scripts/check-context-pack.py
  blocker: none
  notes: tdd: smoke, three initial and two corrective tests failed for the expected reason, then passed unchanged. Independent review required applying held tracked cleanliness and validating present optional Finalization markers. Both corrections passed focused recheck and existing context fingerprint checks. Related retired-name lint references remain for the source removal leaf. The isolated replay reproduced two initial and two corrective quick handoff failures. All four passed on 1321a11b.
  branch: fix/guard-standalone-phase-recovery
  base_branch: fix/retire-owned-skill-installations
  base_commit: ecd81d039e036d47529c1381d72df63c37d9d330
  commits: 04f8ad345a4c83b3bd444e49d9dc98bf2d2b8eb1, be825fc719e55bba66d137f319943c2c01719b18, 216a9c5aad37008fdabd711a077faf264aef6dca, 1321a11b8952321d8e6172494cf1b1058cc00348, 98077f45d14500983ea54a5269a2f3de662ae5f2, 30e234dfa1b2227be1d3cc69ca221e2ac9ae6fa7
  pr: https://github.com/AlekseiChirkov/orchestrail/pull/319

T-04 | Remove the retired workflow from active instructions | atomic-tests: green | atomic-execution: complete | atomic-validation: complete
  last_action: Passed independent source review and staged verification for both harnesses
  target_files: .ai/adr/0046-retire-legacy-pipeline-skill.md, .ai/adr/index.md, .ai/memory/architecture.md, .ai/principles/architecture.md, .ai/principles/domain.md, .ai/specs/019-local-repair-and-escalation.md, docs/GOLDEN-RUNS.md, docs/PIPELINE.md, docs/README.md, docs/USAGE.md, docs/analysis/2026-12-11-legacy-workflow-retirement.md, rules/contract-execution-control.md, rules/contract-finalization-state.md, rules/contract-loads.md, rules/contract-phase-control.md, rules/contract-phases.md, rules/contract-run-log-routing.md, rules/contract-run-log.md, rules/contract-tdd-lifecycle.md, rules/protocol-autonomous-decision.md, scripts/check-context-tiering.py, scripts/check-finalization-workflow.py, scripts/check-inventory-amendment.py, scripts/check-lint-instructions.py, scripts/deploy-skills.py, scripts/link-skills.sh, scripts/lint-instructions.py, scripts/retired-workflows.txt, scripts/test-coverage-baseline.json, scripts/validate-contracts.sh, tests/fixtures/validator-runtime/source_guard.py, tests/fixtures/validator-runtime/source_guard_exceptions.json, tests/fixtures/validator-runtime/workflow-retirement-amendment.json, tests/golden-runs.py, tests/hook-workflow-contract.sh, tests/validator-runtime-oracle.py, tests/workflow-instructions.py, workflows/atomic-execution-tests.md, workflows/composite-validation.md, workflows/discovery.md, workflows/execution-finalize.md, workflows/execution.md, workflows/pipeline.md, workflows/validation-finalize.md, workflows/validation-issues.md, workflows/validation.md
  blocker: none
  notes: tdd: smoke, stale entry, active condition, obsolete producer, and isolated linter failures observed before implementation. Frozen retirement and historical filtering checks passed unchanged. Compared 70 retained validator checks on both revisions and verified exactly the 16 owner-approved retirements. The initial stage run exposed an omitted relocation fixture dependency and sandbox process permissions. The host run exposed missing native sha256sum PATH, worktree deletion before staging, an exact version-warning pin, and an unrelated hook fixture watchdog timeout. Fixture and pin fixes passed independently. The isolated Linux stage at 1c89ee3f passed the full validator with 910 passed, 0 failed, and 2 skipped, then generated and verified both harness inventories. The Linux full runner now verifies the complete baseline. The replay reproduced two lint failures and four scoped source contract mismatches on 719a0032. The scoped contract passed on f2f70abb after preserving the new base's Finalization and coverage inventory.
  branch: refactor/remove-obsolete-pipeline-command
  base_branch: fix/guard-standalone-phase-recovery
  base_commit: 30e234dfa1b2227be1d3cc69ca221e2ac9ae6fa7
  commits: 719a00321ec6baf52d0d403a8d249a55d7fdc585, f2f70abb187ca01034adbd0cd8eb11b8205c0a52, e1966360b6772d41c2c70436b24bce62097d6483, b0ed2bebb8d3c29713286b1617c695c19a7d8512
  pr: https://github.com/AlekseiChirkov/orchestrail/pull/315

T-05-fix-retired-skill-path-spelling | Protect case-distinct legacy skill paths | atomic-tests: green | atomic-execution: complete | atomic-validation: complete
  last_action: Independently verified exact spelling and held-directory identity before removal
  target_files: scripts/deploy-skills.py, scripts/check-deploy-skills.py
  blocker: none
  notes: tdd: integration, three initial tests observed six intended failures and one corrective race test reproduced deletion after directory replacement. Production and supplemental correction independently passed. The full deployment checker passed 81/81. The selected-source fixture copies required retirement metadata without modifying original test assertions. The replay reproduced six path failures and one held-directory failure. All four targeted tests passed on b0fc8a08.
  branch: fix/retain-case-distinct-skill-paths
  base_branch: refactor/remove-obsolete-pipeline-command
  base_commit: b0ed2bebb8d3c29713286b1617c695c19a7d8512
  commits: e8b206847b28c706f73028995c6d66599d9f87b9, 8757f5f3e36bfeccdb02e8c436b7d8f85282ff10, 3c21ca3043a418351cf3b86e4096d72feb7400af, b0fc8a086895b22710cf2a69971aa4df7ececc3e, c6b48b971bbeccb0bdaf63d0ef7a3629e719e370
  pr: https://github.com/AlekseiChirkov/orchestrail/pull/318

T-06-fix-historical-golden-attempts | Protect historical golden experiment writes | atomic-tests: green | atomic-execution: complete | atomic-validation: complete
  last_action: Independently verified retirement before writes to existing attempts
  target_files: scripts/golden_runner.py, scripts/golden_evaluation.py, tests/golden-runs.py
  blocker: none
  notes: tdd: integration, one new test observed four intended assertion failures and passed unchanged. Five retirement and fourteen prior tests passed. Independent review confirmed approval before compatibility check, refusal before any attempt or ledger write, preserved compatible and offline paths, and no catalog dependency for stored data. The equipped replay failed four intended write-rejection assertions on a78e1eaf and passed on 120b2e18. Recovered host prerequisites were isolated pytest and a modern Bash.
  branch: fix/retain-historical-experiment-attempts
  base_branch: fix/retain-case-distinct-skill-paths
  base_commit: c6b48b971bbeccb0bdaf63d0ef7a3629e719e370
  commits: a78e1eafc7fe9cad12913520ce261cb6c4957618, 120b2e189854f9664f58c71309526f515310079c, 66f9789c11bd207aa66d0502068b0e76438515c9
  pr: https://github.com/AlekseiChirkov/orchestrail/pull/320

T-07-fix-retirement-verification-fixtures | Reconcile retained retirement verification fixtures | atomic-tests: green | atomic-execution: complete | atomic-validation: complete
  last_action: Independently verified retained active and historical assertions
  target_files: scripts/check-context-tiering.py, scripts/check-lint-instructions.py, docs/audits/workflow-retirement-source.txt, tests/fixtures/validator-runtime/source_guard.py, tests/fixtures/validator-runtime/source_guard_exceptions.json
  blocker: none
  notes: tdd: integration, reproduced the incomplete disposable source and the retired-path historical lookups before correction. All original test method identities and approved result removals are preserved. The affected Linux suites passed 290/290 and 97/97, and independent review verified the exact historical bytes and guard pin scope. The exact replacement release runner passed its full baseline. The replay failed for missing retirement metadata on 3c1b2b17 and passed the same fixture on 4a27c2ef.
  branch: fix/reconcile-retired-workflow-fixtures
  base_branch: fix/retain-historical-experiment-attempts
  base_commit: 66f9789c11bd207aa66d0502068b0e76438515c9
  commits: 3c1b2b17a854a9f48f5581313368e042e7c0ffc7, 4a27c2eff165a630cd94a6fb4b881e23fc7d9a23, 6e2a7d84873340b9df84d230419f88bec00ee7ea
  pr: https://github.com/AlekseiChirkov/orchestrail/pull/321

T-08-fix-replaced-retired-skill-files | Preserve a replacement retired skill file | atomic-tests: green | atomic-execution: complete | atomic-validation: complete
  last_action: Independently verified replacement preservation and actual file diagnostics
  target_files: scripts/deploy-skills.py, scripts/check-deploy-skills.py, tests/fixtures/validator-runtime/source_guard.py, tests/fixtures/validator-runtime/source_guard_exceptions.json
  blocker: none
  notes: tdd: integration, two tests observed three intended failures before implementation. Both cases and five retained cases passed independently. Full isolated deployment ran 83/83, source guard and all 27 inventory oracle cases passed. Only four existing dependency hashes and the manifest hash changed in guard evidence, with the inventory unchanged. The replay reproduced three intended file identity and spelling assertions on e40e0698. Both tests passed on 837f301a.
  branch: fix/guard-retired-skill-file-identity
  base_branch: fix/reconcile-retired-workflow-fixtures
  base_commit: 6e2a7d84873340b9df84d230419f88bec00ee7ea
  commits: e40e06986e6e8bec43e8931923e8017d5eb3f30f, 8fa4951926363657863cbbea269af6cacf74be4d, 6e34a45ef4ace75a7b4a88850f4e48e57096bf3d, 837f301ac8a5931a30cc40a58ae4551d1eaf3115
  pr: https://github.com/AlekseiChirkov/orchestrail/pull/322

T-09-fix-migration-audit-uniqueness | Read the canonical migration audit entry once | atomic-tests: green | atomic-execution: complete | atomic-validation: complete
  last_action: Independently verified exact audit receipt counting on the replacement base
  target_files: scripts/check-lint-instructions.py
  blocker: none
  notes: tdd: contract. The first replacement Linux run showed one duplicate pair in the existing lint suite. The separate RED commit preserved the method and observed an exact two-versus-one count. The correction consumes the canonical audit verbatim. All five audit tests passed independently, with no changes to the audit file, coverage baseline or source inventory.
  branch: fix/retain-unique-migration-audit
  base_branch: fix/guard-retired-skill-file-identity
  base_commit: 837f301ac8a5931a30cc40a58ae4551d1eaf3115
  commits: 30ea40cd619ce510871ab7479fa9fd2bbe264eb8, febe496ffc5e3edad773b3b2c37bfc38b0252af6, d070170b0d89a09e86a462daf0dfc7386151d7ff
  pr: https://github.com/AlekseiChirkov/orchestrail/pull/323

## Replacement Provenance

The original reviewed stack used 341b25fe739bd227446ba6cb04fd19b997cba303. The owner authorized rebuilding on 62e40e28a460d0a6e46d05ab1c340b660774f241 after a concurrent integration changed shared paths. Independent review compared all 65 product and delivery paths: 59 have identical mode and blob. Six shared paths preserve both independently reviewed changes. Eleven replayed RED boundaries retain exact original test blobs. The original branches and pull requests remain available for historical review. A separately reviewed ninth change repairs the duplicate audit count first observed on the new base.

- [Original PR 298](https://github.com/AlekseiChirkov/orchestrail/pull/298) at `cf3b1017af4158d919e0d7e15058bf7c95332390` maps to [PR 317](https://github.com/AlekseiChirkov/orchestrail/pull/317).
- [Original PR 299](https://github.com/AlekseiChirkov/orchestrail/pull/299) at `7bd8c650298b2a1d1b81df4fdc619b735ff60f2e` maps to [PR 316](https://github.com/AlekseiChirkov/orchestrail/pull/316).
- [Original PR 301](https://github.com/AlekseiChirkov/orchestrail/pull/301) at `86d5c74bd275aeb5f949b61cf63237fe44dbe9ad` maps to [PR 319](https://github.com/AlekseiChirkov/orchestrail/pull/319).
- [Original PR 303](https://github.com/AlekseiChirkov/orchestrail/pull/303) at `7a4e6b5a44defc36fd2e94060c0465af30e45872` maps to [PR 315](https://github.com/AlekseiChirkov/orchestrail/pull/315).
- [Original PR 304](https://github.com/AlekseiChirkov/orchestrail/pull/304) at `af35bd73dff64371b0447324797de870a90fa5e8` maps to [PR 318](https://github.com/AlekseiChirkov/orchestrail/pull/318).
- [Original PR 305](https://github.com/AlekseiChirkov/orchestrail/pull/305) at `4ed148b2151ae3a09665afe1e3d31c69eda41d96` maps to [PR 320](https://github.com/AlekseiChirkov/orchestrail/pull/320).
- [Original PR 307](https://github.com/AlekseiChirkov/orchestrail/pull/307) at `36bfcce93bd97f3cd4c010115f27c7268437eae3` maps to [PR 321](https://github.com/AlekseiChirkov/orchestrail/pull/321).
- [Original PR 308](https://github.com/AlekseiChirkov/orchestrail/pull/308) at `9ff48a9ee4864e1392dc0ce09d40f1be0f933122` maps to [PR 322](https://github.com/AlekseiChirkov/orchestrail/pull/322).

## Execution Report

The four implementation leaves and five approved fixes preserved their failing test commits and passed independent review. The full release runner passed all 27 units with zero coverage violations. The last product fix passed the deployment suite and the isolated staged validator for both harnesses. No execution proposals required application.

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
5. The migration audit checker counts a task naming receipt twice on the current base

### Summary

Independent task-level review found required repairs before promotion. Retirement must preserve case-distinct objects even when a manifest path aliases their bytes and report preserved link targets. Old incompatible experiments refuse evaluation and usage attachment before writes. Retained Linux test inputs and architecture counts have been reconciled. Deployment verifies the file and directory identity at the removal boundary and reports observed paths and targets. The audit checker uses only authoritative rows on the new base. Independent reviews passed all five scoped repairs.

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
5. The migration audit checker counts a task naming receipt twice on the current base
    Reason: Automatically approved as important. Preserve the original task naming receipt and every exact check identity.

### Deferred

None

## Fix-Tasks

fixes-created: complete
fixes-count: 5
Created: T-05-fix-retired-skill-path-spelling, T-06-fix-historical-golden-attempts, T-07-fix-retirement-verification-fixtures, T-08-fix-replaced-retired-skill-files, T-09-fix-migration-audit-uniqueness

### Fix Classification

| Issue | Severity | Gate 1 | Gate 2 | Gate 3 | Gate 4 | Grouping | Branch |
|---|---|---|---|---|---|---|---|
| #1 Exact path ownership and diagnostics during retired skill cleanup | critical | pass | pass | fail | pass | dedicated | T-05-fix-retired-skill-path-spelling |
| #2 Historical experiment updates bypassing the retired-plan guard | important | pass | pass | fail | pass | dedicated | T-06-fix-historical-golden-attempts |
| #3 Retained verification fixtures omit retirement dependencies and expect the retired source | important | fail | pass | pass | pass | dedicated | T-07-fix-retirement-verification-fixtures |
| #4 The verified file can be replaced in the held directory before unlink | critical | pass | pass | fail | pass | dedicated | T-08-fix-replaced-retired-skill-files |
| #5 The migration audit checker counts a task naming receipt twice on the current base | important | pass | pass | pass | pass | shared | T-09-fix-migration-audit-uniqueness |

## Deferred

None

## Spec Sync

sync: complete
synced_at: 2026-12-11T21:14:26+06:00
deltas: 0 (implemented-differently: 0, not-implemented: 0, implemented-beyond: 0)
spec: .ai/specs/035-retire-pipeline-skill.md

## Final Verification

verification-record: {"observed_at": "2026-12-11T21:14:26+06:00", "provenance": "Independent reviewer and Linux verifier observed the exact replacement release suite, both staged harness inventories, the source-identical deployment inputs, and scoped native checks.", "coverage": "Exact Linux full runner passed 27 of 27 units with zero coverage violations in 728.430 seconds (report SHA-256 e3af97cccaeda158df68c60ed3a3129573d2915dc531a18e274dd4db2e988ee2). The contract validator passed 910 checks with zero failures and two skips. The previous staged sync at 837f301ac8a5931a30cc40a58ae4551d1eaf3115 passed every required contract and verified Claude and Codex inventories (sync log SHA-256 331f5334c4ba612104b8d8131ddbe2c4897bf83597c34ff131e2d4c636109841, read-back SHA-256 8919b4b05b1627b3eb583761c10d4089dbc31ce812d3530d7e66dee20fad3005). The exact candidate differs only in the standalone test's duplicate audit check and the subtask description. Deployable source, installation inputs and staged sync checks are exact. Earlier isolated watchdog failures were recovered with Linux tmpfs, and the duplicate audit fixture was repaired and independently retested. The ceiling was not measured with an explicit jobs override. The verification scope is isolated staging.", "source_tips": {".": "d070170b0d89a09e86a462daf0dfc7386151d7ff"}, "commands": [{"argv": ["/private/tmp/orchestrail-retirement-delivery/verify-python/bin/python", "-I", "-B", "tests/fixtures/validator-runtime/source_guard.py", "--root", "/private/tmp/orchestrail-retirement-delivery/local-work"], "exit_code": 0, "stdout": "nested validator source guard: pass\n", "stderr": ""}, {"argv": ["bash", "scripts/validate-contracts.sh", "--retired-workflow-only"], "exit_code": 0, "stdout": "", "stderr": ""}, {"argv": ["/private/tmp/orchestrail-retirement-delivery/verify-python/bin/python", "-B", "scripts/check-lint-instructions.py", "MigrationEvidenceContract"], "exit_code": 0, "stdout": "", "stderr": "test_audit_index_phase_one_evidence_and_supersession_receipts (__main__.MigrationEvidenceContract.test_audit_index_phase_one_evidence_and_supersession_receipts) ... ok\ntest_live_guidance_uses_canonical_workflow_families (__main__.MigrationEvidenceContract.test_live_guidance_uses_canonical_workflow_families) ... ok\ntest_migrated_sections_name_current_readers_and_evidence (__main__.MigrationEvidenceContract.test_migrated_sections_name_current_readers_and_evidence) ... ok\ntest_recorded_reference_repairs_are_exactly_present_in_canonical_sources (__main__.MigrationEvidenceContract.test_recorded_reference_repairs_are_exactly_present_in_canonical_sources) ... ok\ntest_retained_names_record_exact_current_source_lines (__main__.MigrationEvidenceContract.test_retained_names_record_exact_current_source_lines) ... ok\n\n----------------------------------------------------------------------\nRan 5 tests in 1.968s\n\nOK\n"}, {"argv": ["git", "diff", "--exit-code", "62e40e28", "HEAD", "--", ".ai/specs/032-finalization-after-stacked-merges.md", ".ai/tasks/todo/032-finalization-after-stacked-merges", ".ai/adr/0045-task-032-stack-merge-finalization.md", "docs/audits/2026-11-25-rule-migration-map.md"], "exit_code": 0, "stdout": "", "stderr": ""}, {"argv": ["git", "diff", "--name-only", "837f301ac8a5931a30cc40a58ae4551d1eaf3115", "d070170b0d89a09e86a462daf0dfc7386151d7ff"], "exit_code": 0, "stdout": ".ai/tasks/todo/035-retire-pipeline-skill/T-09-fix-migration-audit-uniqueness/description.md\nscripts/check-lint-instructions.py\n", "stderr": ""}]}
