spec_path: .ai/specs/completed/013-context-tiering.md
contract_version: 0.9.0
flow: full

## Phases
- discovery: complete
- execution: complete
- validation: complete

- finalization: complete
## Task Analysis

→ archived to state-archive.md

### Assumptions

- The numbered task is the tracked instruction-tiering specification at the clean `main` revision `27a8ae50b1e2644441a938883bb448ceab465833` (source: requested number, current Git reference and specification title).
- The instruction migration and offline golden suite are present in the selected base (source: `scripts/lint-instructions.py`, the schema-2 amendment, `scripts/deploy-skills.py` and `tests/golden-runs.py`).
- Use the specification's default for rule load modes and preserve all exact frozen documentation assertions (source: A-44, Q-08 and Contracts and Interfaces).
- Use one full-flow task, with the measured baseline as a frozen commit inside the stack (source: the split boundary is a hint and the source has no phase manifest).
- Preserve the audited 325-word bootstrap reading at delivery. The original load declaration temporarily adds seven counted words to the baseline. Baseline isolated sync does not run the standalone instruction linter, and the delivered lint criterion applies after a behavior-preserving preamble compression (source: specification A-43 and AC-28, scripts/sync.sh and scripts/lint-instructions.py).
- Retain always-on canonical Git flow, orchestration, TDD and run-log anchors where existing frozen contract-change entries require them (source: schema-2 amendment and scripts/validate-contracts.sh).
- flow: full — gate: 1fail 2fail 3fail 4fail.

## Open Questions (batch)

None.

## Decomposition
- decomposition: complete
- subtasks: T-01, T-02, T-03, T-04, T-05, T-06, T-07, T-08

## Subtask Progress

T-01 | Validate instruction load metadata | atomic-tests: green | atomic-execution: complete | atomic-validation: complete
  last_action: pav-close reviewed — declaration grammar, reference resolution, and runtime anchors independently verified.
  target_files: rules/contract-loads.md, scripts/check-context-tiering.py, scripts/check-lint-instructions.py, scripts/lint-instructions.py, scripts/measure-context.py
  blocker: none
  notes: tdd: unit and integration — declaration grammar, runtime contract, lint and reference recognition; tdd: red digest — 48 context checks and 6 lint checks failed as expected, no errors. Digests: 65f77da8740a5a013c61edeec14dff062e9c4b7241c908892cff7e41be856e82, a8918e0cffbba63bee56785bdd55c1f63eae111040d163ac1585ed8368c5dd26.
  notes: tdd: test amended — additive historical inventory and two exact protected anchors for the new loading rule. The original six new lint methods and all 48 context checks are unchanged. Lint suite digest d08760e7a69c26cd579a93d780068c9648f282e3f68d84a7e93ace60040df34c.
  notes: GREEN — 48 context checks and all 83 standalone instruction checks pass. Direct lint and source-guard checks pass. Independent validation pending.
  notes: independent NEEDS WORK at c7ce0b73f35c53739a282deb5d0a4262f6b58b8a — 48 context and 83 lint checks pass, but three new boundary defects are reproduced. Exact RED bytes and existing behavior checks verified. No pull request published.
  notes: tdd: red digest — five independent repair checks observed failing as expected without fixture errors. Context tests sha256 5829d7d75fbcc224b625aa39e5950a51de4e3b509b752347683710aa9df304c3 and lint tests sha256 8c062c5f321c56f7054825fb3455e04116f51f3acfe4ac91e4244a6b418a11cd. Original test methods and reviewed production bytes unchanged.
  notes: repair GREEN — all 49 context checks and 87 standalone lint checks pass, including five focused repair scenarios. Original and repair test bytes frozen. Direct lint, source guard and in-root vocabulary link checks pass. Independent recheck pending.
  notes: independent recheck at 4a67652 — original three defects fixed. A lexical rule alias can still reference a status anchor under another namespace within the root, and an in-namespace alias counts its owner twice. Both are covered by the direct uniqueness contract.
  notes: tdd: red digest — two new registry tests with four expected assertion failures, no errors. Context suite sha256 d97696cb714b692b689760e2b02a6abdfaf5153b476613f25a488cbdf22dd949. Existing test methods are unchanged.
  notes: registry GREEN — 51 context tests and 87 standalone lint tests pass. Frozen test bytes verified. Canonical status and runtime sources stay inside the top-level rule namespace, aliases do not duplicate owners.
  notes: independent DONE at d28852bc — 51 context and 87 lint checks, direct lint, nested source guard and diff check passed. Four registry RED assertions replayed. Registry and runtime resolve only in the rule tier, and aliases count an owner once. Proposals: none.
  branch: feat/instruction-load-declarations
  base_branch: main
  base_commit: 27a8ae50b1e2644441a938883bb448ceab465833
  commits: ab14214984642842eaf9f9c466967f0ab9c8aefa, c54a32c9142442cf1c0330a4efacaa3fdc8611d9, c7ce0b73f35c53739a282deb5d0a4262f6b58b8a, b591ddc6cf707761fef16af0bc7fcff6667331ec, 4a67652e3672a0b3b1fea1663c06ce904bfc5b7b, 13962ef412a4848ae492e00cc47f4cc6415f056f, d28852bc2320ff64f52526ed0c4162431d570b03
  pr: https://github.com/AlekseiChirkov/orchestrail/pull/199

T-02 | Measure and validate the instruction graph | atomic-tests: green | atomic-execution: complete | atomic-validation: complete
  last_action: pav-close reviewed — independent instruction graph, comparison and read-only source checks passed.
  target_files: scripts/check-context-tiering.py, scripts/measure-context.py, scripts/measure-context.sh
  blocker: none
  notes: tdd: integration — public launcher, disposable instruction trees and strict comparison records; tdd: red digest — 77 methods produced 201 expected missing-launcher assertion failures with zero errors or skips. All 51 existing tests pass and their bytes survive. Suite sha256 5c63fdabb4f5bd92b0eabfcf6250a8ef49d75a8b5d53bd9bb2524f19c35be7c3.
  notes: AC-09 fixture normalization — 30 words cannot hold the closed grammar, all required declarations and the citation. The valid independent fixture pins the full workflow at 70 words, always-on at 245, mandatory at 405, upper bound at 430 and additional conditional at 25. Overlap, deduplication, conditional selection, byte-count and exact-schema assertions are unchanged.
  notes: GREEN — 128 context and 87 instruction lint acceptance checks pass. Direct lint, source guard and shell/Python syntax pass. Frozen test bytes verified. Full current-tree check remains red until declarations and rule migration. Independent validation pending.
  notes: independent NEEDS WORK at 8c44e15 — scoped fixture, standalone lint, source guard and recorded RED replay pass. Adversarial fixture findings require canonical alias identity, conditional always-on reachability, cycle deduplication, workflow-local report checks, precise reference and registry diagnostics, aggregate declaration findings, zero-harness selected graph validation, nonnegative comparison counts and isolated read-only Git/snapshot proof. No later branch or PR started.
  notes: tdd: red digest — all 22 new methods failed, 45 expected assertion failures, no errors or skips. Earlier 128 tests pass unchanged. New suite sha256 1080846bb546bd3912074e73cceff31d49a1ec792a3f9325041139937d50d846. Invalid Git influence tested with inert fixtures only.
  notes: repair GREEN — 150 context checks and 87 standalone instruction checks pass, including source identity, conditional traversal, syntax/reach diagnostics, strict record counts and inert Git provenance. Frozen repair suite digest unchanged; direct lint, source guard and shell/Python syntax pass. Independent recheck pending.
  notes: independent recheck at a09850f — previous scoped repairs pass. Three remaining source edges reproduce: bad file hides sibling workflows, invalid visible alias names are hidden by canonicalization, and runtime file replacement can mismatch the engine digest. One concurrent lint test timeout resolved in isolation.
  notes: tdd: red digest — three additional scan and engine boundary tests yielded four expected assertion failures, no errors. Prior 150 tests preserved. Suite sha256 132237d4482804c4bb6a2cd2f6030e2297b992a81540cb065717836f93ec320b.
  notes: source-boundary GREEN — all 153 context checks, all 87 standalone instruction checks, direct lint, source guard and shell/Python syntax pass. Frozen tests intact. Exact committed recheck pending.
  notes: independent recheck at 2cb9408 — all three prior boundary defects fixed. One residual source-scope issue: unrelated non-Markdown links emit false source findings.
  notes: tdd: red digest — one non-instruction inventory case reproduces eight assertion failures across both commands and all four source roots. Existing 153 tests preserved. Suite sha256 2152b9464bf9ac537444ab1d84cf660e82ee2ed6eb4ac69235974318e860dedd.
  notes: inventory GREEN — 154 context tests, direct lint and shell/Python syntax pass. Frozen tests intact. Standalone lint evidence is retained from the preceding run because its interface and parser did not change. Independent recheck pending.
  notes: independent DONE at b5cdab1 — 13 focused scanner checks, shell syntax, source guard and full leaf diff check pass. Exact RED replay produced eight expected failures. All frozen suites preserved. Prior independent broad evidence and 154 full context checks retained. Proposals: none.
  branch: feat/instruction-context-measurement
  base_branch: feat/instruction-load-declarations
  base_commit: d28852bc2320ff64f52526ed0c4162431d570b03
  commits: ca72b35f6a64022b4d00867de955657bf97e02aa, 8c44e15ebf93a13f777b26047dc772088cb6b5be, 515ae1e4403502a13c7306e72be30e16ea90e1b6, a09850f50be025f3777c90a6214346f20ed26e72, 625813b71c8b1efe1bf5982a12230e40e87d48d0, 2cb9408d920c1fc6bcafb02a073744f7d97fe760, 674524640eea69370a69106e8b63611dea959e2f, b5cdab1fa783348150efd6cd5f1a5b4b10daa084
  pr: https://github.com/AlekseiChirkov/orchestrail/pull/200

T-03 | Verify exact report evidence and obligation maps | atomic-tests: green | atomic-execution: complete | atomic-validation: complete
  last_action: pav-close reviewed — lexical coverage, exact conditional branches and run-log exclusion independently verified.
  target_files: scripts/check-context-tiering.py, scripts/measure-context.py
  blocker: none
  notes: tdd: integration — exact evidence bytes, section dispositions, conditional reachability and read-only CLI audit; tdd: red digest — all 89 new methods fail with 93 expected unimplemented-command assertions. All 154 earlier tests pass, no errors or skips. Suite sha256 96397c3c77301d334ab841388f71f49ea72d4eed9130cd44724a7305b9029e5b.
  notes: DM-6 preamble identity — rewritten same-path preamble uses a destination without a heading and requires whole-file reach per DM-6. The specification remains unchanged.
  notes: tdd: test amended — the check-only unrelated textual-load example must also exist in the before fixture to avoid accidentally changing the workflow preamble. Two input lines added, no assertions or identities changed; preceding RED evidence retained. Corrected test passes. Suite sha256 4dfbd2d6484d70d1896b156244992d4e705c154d5300b4763f2369d697867bb3.
  notes: GREEN — all 243 context checks pass, with read-only setup and exact evidence bytes. Direct instruction lint, source guard, Bash syntax and Python compilation pass. Preserved the amended suite. Independent validation pending.
  notes: independent NEEDS WORK at e64f6f3 — 243 context tests, claimed RED, direct lint, nested source guard and diff pass. Three public CLI false passes reproduce: lexical baseline aliases disappear without rows, one branch can erroneously pool sections from nested conditional branches, and human-readable run logs can be accepted as digest evidence. Repair remains in this branch.
  notes: tdd: red digest — seven focused additions reproduce 11 false passes with zero errors or skips. Prior 243 test bytes and initial production intact. Repair suite sha256 1bca3810e3224f8d171f3db71fc624bbf9a56e3e38648ff223dbec52ed48fc82.
  notes: repair GREEN — all 250 context checks pass, with frozen tests intact. Direct lint, nested source guard and shell/Python syntax pass. Separate lexical obligations, exact branch closure and generated log rejection verified. Independent recheck pending.
  notes: independent DONE at 0788ded — 88 targeted regression, exact coverage, evidence and read-only checks pass. Exact RED gives 11 expected failures in seven tests; test bytes preserved. Direct lint, source guard, Bash syntax and committed diff pass. Proposals: none.
  branch: feat/instruction-evidence
  base_branch: feat/instruction-context-measurement
  base_commit: b5cdab1fa783348150efd6cd5f1a5b4b10daa084
  commits: 25e089c29dbdee965904d31dd5f08d612bc61e2e, da9383b4f341f628a3ce652a28a46377d7b79601, e64f6f385472e0363db428dcd223b22bc1707be6, f12ac44fecec52542d4e56ba1e76418ccecbe657, 0788ded80f102efe64868519e641a9e14a17bc97
  pr: https://github.com/AlekseiChirkov/orchestrail/pull/201

T-04 | Capture the baseline instruction closure | atomic-tests: green | atomic-execution: complete | atomic-validation: complete
  last_action: pav-close reviewed — original instruction closure and both isolated deployment manifests independently verified.
  target_files: harness/claude/always-on.md, harness/codex/always-on.md, rules/bootstrap-atomic-execution.md, rules/bootstrap-atomic-validation.md, rules/bootstrap-discovery.md, rules/bootstrap-finalization.md, rules/contract-state-files.md, scripts/check-context-tiering.py, tests/fixtures/validator-runtime/source_guard.py, tests/fixtures/validator-runtime/source_guard_exceptions.json, workflows/adr-new.md, workflows/atomic-execution-finalize.md, workflows/atomic-execution-implement.md, workflows/atomic-execution-tests.md, workflows/atomic-execution.md, workflows/atomic-validation-check.md, workflows/atomic-validation-close.md, workflows/atomic-validation-propose.md, workflows/atomic-validation.md, workflows/bugfix.md, workflows/composite-validation.md, workflows/compress-state.md, workflows/context-pack.md, workflows/discovery-analyze.md, workflows/discovery-archive.md, workflows/discovery-decompose.md, workflows/discovery-design.md, workflows/discovery-finalize.md, workflows/discovery-select-model.md, workflows/discovery.md, workflows/execution-execute.md, workflows/execution-finalize.md, workflows/execution.md, workflows/finalization.md, workflows/onboard-legacy-project.md, workflows/pipeline.md, workflows/restack.md, workflows/retro.md, workflows/spec-draft.md, workflows/spec-run.md, workflows/spec-sync.md, workflows/suggest-commit-message.md, workflows/suggest-commit-pr.md, workflows/suggest-pr-description.md, workflows/validation-classify-fixes.md, workflows/validation-contract.md, workflows/validation-create-fixes.md, workflows/validation-execute-fixes.md, workflows/validation-finalize.md, workflows/validation-issues.md, workflows/validation-review.md, workflows/validation.md
  blocker: none
  notes: tdd: contract and integration — exact live instruction inventory and both atomic measurements; tdd: red digest — four focused documented assertions fail for absent declarations, citations and reach. Earlier 250 tests retained byte-for-byte. Suite sha256 990628424a9b674dbd686cf09403de89ee2e596790ed210f2f817290a5e666c2.
  notes: baseline candidate c7c7c8b144cb6912fce3241a1bd0ab0cb3606042 — all 254 tests pass and exact original instruction bytes reconstruct after removing only the authorized additions. All 14 measured mandatory load reasons are backed. Three existing nested classifications refreshed in eleven dependency values. Source guard and its seven focused suites (66 tests) pass.
  notes: baseline standalone lint has two known bootstrap-only deferrals: atomic execution 332 versus audited 325, finalization 321 versus 300. The symbolic source, anchors and original prose are preserved at baseline; equivalent reductions are planned in delivered rule edits. Both atomic measurements complete, while current check still reports intended future budget/report work.
  notes: ordinary isolated sync succeeded against c7c7c8b (742 passed, zero failures, two optional hygiene skips) with clean source and declared environment. Claude manifest sha256 0bdcac7a74f4d43555f965711ea4718b6a5c475857b9d081b36cacade13717f7; Codex manifest sha256 7eefc2041ec4d3be3604164dcd58e5f2a75be1c16e853fc039fabc18e9a7727c. Both bind that exact revision.
  notes: independent DONE at c7c7c8b — reconstructed original bytes, exact RED preserved, 14 backed mandatory reasons, 69 installed objects verified per harness and four clean manifest-bound measurements independently reproduced. Proposals: none. Baseline source and manifests retained under the isolated deployment root for final-engine regeneration.
  branch: docs/instruction-baseline
  base_branch: feat/instruction-evidence
  base_commit: 0788ded80f102efe64868519e641a9e14a17bc97
  commits: 3b587d1d2a80230d582a1f9ed643cf3b85d0a0a9, c7c7c8b144cb6912fce3241a1bd0ab0cb3606042
  pr: https://github.com/AlekseiChirkov/orchestrail/pull/202

T-05 | Require concise atomic reports with exact evidence | atomic-tests: green | atomic-execution: complete | atomic-validation: complete
  last_action: pav-close reviewed — canonical report forms, evidence checks and no-test handoff independently verified.
  target_files: docs/audits/2026-11-25-rule-migration-map.md, rules/contract-reports.md, scripts/check-context-tiering.py, scripts/check-lint-instructions.py, tests/fixtures/validator-runtime/source_guard.py, tests/fixtures/validator-runtime/source_guard_exceptions.json, workflows/atomic-execution-implement.md, workflows/atomic-execution-tests.md, workflows/atomic-validation-check.md, workflows/atomic-validation-close.md, workflows/spec-run.md
  blocker: none
  notes: tdd: contract — exact four report forms, mandatory consumers, existing status markers and reject-before-applying ordering; tdd: red digest — five methods produce 18 expected assertions without errors. All prior 254 tests pass unchanged. New suite sha256 d4b3647f6fba0d1eceeb62ef1f7d52a4ce302736111571c92242319cc301f124.
  notes: GREEN — all 259 context tests pass with exact frozen RED bytes. Two historical inventory assertions cover the additional on-demand report rule and pass. Direct lint reports only the two known baseline bootstrap size findings. Source guard, 42 guard fixture checks, 23 oracle tests, Python syntax and diff checks pass.
  notes: independent NEEDS WORK at 553f8eb — the justified no-test route suppresses the visible RED form. Preserve that form with non-applicable fields, and preserve the absence of a RED checkpoint, marker, timing row and test commit. Independent RED replay, 259 context, 38 repository-set, five hook-workflow, two inventory checks, source guard and syntax pass.
  notes: tdd: red digest — three new report tests produce six expected failures, no errors. Earlier methods remain byte-identical. Suite sha256 e8bdd3b757b004961ec8743ec80b9dc9439803425ee5f1fb617a2542334218ad.
  notes: repair GREEN — all 262 context checks, five native hook checks, source guard and diff check pass. The 11 historical standalone lint assertions were independently reproduced at the baseline. Direct lint still reports only the two known bootstrap sizes.
  notes: independent DONE at 22970a5 — eight focused checks and source guard on the exact final commit; six RED assertions independently replayed and 259 original methods unchanged. Five hook and 38 repo-set checks pass at the preceding tip. Coordinator surfaces the rendered form without requiring a second rendering scope. No proposals.
  branch: feat/atomic-evidence-reports
  base_branch: docs/instruction-baseline
  base_commit: c7c7c8b144cb6912fce3241a1bd0ab0cb3606042
  commits: 10b620bf0bd6fbd55e05e174ca3f4da7bb5c6d70, b71a4b2b709fe1ec7cba168d05a70902e095b8af, 553f8ebd8c68d80a14f5a686d5ecc243e7f1c50b, 41af2886a9d9dbd9bfc75c8fa7482776723c5e8b, b9f514f67cd5b210dc614d8881c7aa94fa97edc7, 22970a50d1b1cf0f8dbd6c6318c92e5d5ed32333
  pr: https://github.com/AlekseiChirkov/orchestrail/pull/203

T-06 | Split Git, logging, and state instruction contracts | atomic-tests: green | atomic-execution: complete | atomic-validation: complete
  last_action: pav-close reviewed — compact rule splits, approval ordering and scoped authorities independently verified.
  target_files: .ai/memory/architecture.md, .ai/principles/architecture.md, docs/MODEL-CATALOG.md, docs/PIPELINE.md, docs/USAGE.md, docs/audits/2026-11-25-rule-migration-map.md, docs/name-map.json, harness/claude/always-on.md, harness/codex/always-on.md, rules/contract-execution-control.md, rules/contract-finalization-state.md, rules/contract-flow-tiers.md, rules/contract-git-branches.md, rules/contract-git-commits.md, rules/contract-git-enforcement.md, rules/contract-git-finalization.md, rules/contract-git-flow.md, rules/contract-git-publication.md, rules/contract-git-repositories.md, rules/contract-hook-evidence.md, rules/contract-hook-ownership.md, rules/contract-model-guidance.md, rules/contract-model-reasoning.md, rules/contract-model-selection.md, rules/contract-orchestration.md, rules/contract-phase-control.md, rules/contract-phases.md, rules/contract-project-files.md, rules/contract-project-state.md, rules/contract-quick-flow.md, rules/contract-run-log-intervals.md, rules/contract-run-log-routing.md, rules/contract-run-log-values.md, rules/contract-run-log-writes.md, rules/contract-run-log.md, rules/contract-spec-phases.md, rules/contract-state-files.md, rules/contract-state-fixes.md, rules/contract-state-layout.md, rules/contract-state-progress.md, rules/contract-state-receipts.md, rules/contract-task-description.md, rules/contract-task-plan.md, rules/contract-workflow-context.md, rules/procedure-run-log-lint.md, rules/procedure-run-log.md, rules/protocol-finalization-conduct.md, scripts/check-context-tiering.py, scripts/check-finalization-safety.py, scripts/check-finalization-workflow.py, scripts/check-lint-instructions.py, scripts/check-repo-set.py, scripts/validate-contracts.sh, templates/.ai/memory/state.md, tests/fixtures/validator-runtime/inventory-amendment.json, tests/fixtures/validator-runtime/source_guard.py, tests/fixtures/validator-runtime/source_guard_exceptions.json, tests/hook-workflow-contract.sh, tests/model-workflow.py, tests/validator-runtime-oracle.py, tests/workflow-instructions.py, workflows/adr-new.md, workflows/atomic-execution-finalize.md, workflows/atomic-execution-implement.md, workflows/atomic-execution-tests.md, workflows/atomic-execution.md, workflows/atomic-validation-check.md, workflows/atomic-validation-close.md, workflows/atomic-validation-propose.md, workflows/atomic-validation.md, workflows/bugfix.md, workflows/composite-validation.md, workflows/compress-state.md, workflows/context-pack.md, workflows/discovery-analyze.md, workflows/discovery-archive.md, workflows/discovery-decompose.md, workflows/discovery-design.md, workflows/discovery-finalize.md, workflows/discovery-select-model.md, workflows/discovery.md, workflows/execution-execute.md, workflows/execution-finalize.md, workflows/execution.md, workflows/finalization.md, workflows/onboard-legacy-project.md, workflows/pipeline.md, workflows/restack.md, workflows/retro.md, workflows/spec-draft.md, workflows/spec-run.md, workflows/spec-sync.md, workflows/suggest-commit-message.md, workflows/suggest-commit-pr.md, workflows/suggest-pr-description.md, workflows/validation-classify-fixes.md, workflows/validation-contract.md, workflows/validation-create-fixes.md, workflows/validation-execute-fixes.md, workflows/validation-finalize.md, workflows/validation-issues.md, workflows/validation-review.md, workflows/validation.md
  blocker: none
  notes: tdd: contract — exact Git safety, run-log vocabulary, protected sections/model guidance and canonical status/receipt anchors; tdd: red digest — all four tests fail only on the 700-word budget, 262 original methods pass unchanged, no errors. Suite sha256 e7ef542ffd37eb2a2ecbd7c31f749cbca405303b2d3f89e5835394dfa03f6be2.
  notes: GREEN at ab67e9d — 266 context, 383 state, 69 exact Git rules, 30 model, 38 repository, five native hook, 23 finalization safety, 83 finalization workflow and 23 frozen oracle tests pass. All 31 added rules fit 700 words. Cores: Git 700, run log 557, state files 646, phases 697. Both adapter capability declarations retain their original SHA-256.
  notes: 35 exact physical check-path updates, one auxiliary spec-policy reader path and three approved test-resource digests reproduce the entire source inventory. No contract-change entries or assertions altered. Guard passes with two updated hook context digests, 13 existing dependency hashes and exact fingerprint refresh. Historical suite passes 83 of 87 tests; four remaining assertions all identify the two pre-existing bootstrap sizes scheduled for the next slice.
  notes: final load handoff at 4a68a32 — both atomic closure workflows declare the relocated status translation authority. All 16 delivered checks and the active historical readers test pass. Section crosswalk captures 46 original sections, affected consumers and exact region bytes.
  notes: independent NEEDS WORK at 4a68a32 — all 150 rerun checks, exact frozen RED, source guard and oracle pass. The state core misstates phase loading and ownership, Git owner approval omits explanation before the command and reporting a rejection, and the phase override policy points at the previous Trust-mechanism location. Repair stays in this branch.
  notes: tdd: red digest — four recovery checks reproduce the three independently rejected rule statements; all 266 previous tests pass unchanged. 270 total, four expected failures and no errors. Suite sha256 ce99e573010a3b37d6649d8ddecbf33fec38c2fc0cfa99f55d2f131235ac80e6.
  notes: repair GREEN at c72cf4e — all four focused recovery tests, 69 exact Git rules and the three historical ownership/protection/reader checks pass. The original rule contexts and frozen test bytes remain intact. The Git core still fits exactly 700 words.
  notes: independent DONE at c72cf4e — four exact RED failures replayed, frozen recovery SHA verified, eight focused compact/recovery checks, 69 Git assertions, three historical audit checks and reference scan pass. Full 270 context suite passes. No proposals.
  branch: refactor/git-logging-and-state-rules
  base_branch: feat/atomic-evidence-reports
  base_commit: 22970a50d1b1cf0f8dbd6c6318c92e5d5ed32333
  commits: 70b7cc94808b66a6f89b8f29e813fd7a5b309d31, ab67e9d303dc7a863d303792f03c7bf0a1f23285, 4a68a327bf8921430e281e50663e5d8b7865171b, d4ef2ced198b16051dc7d590f66bbba3668cfe1d, c72cf4ea51d3d1b56ae1698979c4a5c5d21716a5
  pr: https://github.com/AlekseiChirkov/orchestrail/pull/204

T-07 | Apply the instruction tiers and preserve atomic obligations | atomic-tests: green | atomic-execution: complete | atomic-validation: complete
  last_action: pav-close DONE — independent revalidation passed, no batch proposals.
  target_files: docs/PIPELINE.md, docs/README.md, docs/USAGE.md, docs/analysis/2026-12-02-context-tiering-measurement.md, docs/analysis/2026-12-02-context-tiering-obligations.json, docs/audits/2026-11-25-rule-migration-map.md, docs/name-map.json, harness/claude/always-on.md, harness/codex/always-on.md, rules/bootstrap-atomic-execution.md, rules/bootstrap-discovery.md, rules/bootstrap-finalization.md, rules/contract-execution-control.md, rules/contract-flow-tiers.md, rules/contract-orchestration-roles.md, rules/contract-orchestration-state.md, rules/contract-orchestration.md, rules/contract-phase-control.md, rules/contract-quick-execution.md, rules/contract-quick-flow.md, rules/contract-subtask-decomposition.md, rules/contract-tdd-characterization.md, rules/contract-tdd-green.md, rules/contract-tdd-lifecycle.md, rules/contract-tdd-tests.md, rules/contract-tdd.md, rules/procedure-quick-flow.md, rules/procedure-subtask-promotion.md, rules/protocol-orchestration-escalation.md, rules/protocol-quick-flow-gate.md, rules/protocol-subtask-classifier.md, rules/reference/quick-flow-rationale.md, rules/reference/test-first-rationale.md, scripts/check-context-tiering.py, scripts/check-lint-instructions.py, scripts/validate-contracts.sh, tests/fixtures/validator-runtime/inventory-amendment.json, tests/fixtures/validator-runtime/source_guard.py, tests/fixtures/validator-runtime/source_guard_exceptions.json, tests/validator-runtime-oracle.py, workflows/adr-new.md, workflows/atomic-execution-finalize.md, workflows/atomic-execution-implement.md, workflows/atomic-execution-tests.md, workflows/atomic-execution.md, workflows/atomic-validation-check.md, workflows/atomic-validation-close.md, workflows/atomic-validation-propose.md, workflows/atomic-validation.md, workflows/bugfix.md, workflows/composite-validation.md, workflows/discovery-analyze.md, workflows/discovery-archive.md, workflows/discovery-decompose.md, workflows/discovery-design.md, workflows/discovery-finalize.md, workflows/discovery-select-model.md, workflows/discovery.md, workflows/execution-finalize.md, workflows/execution.md, workflows/finalization.md, workflows/pipeline.md, workflows/spec-run.md, workflows/spec-sync.md, workflows/validation-classify-fixes.md, workflows/validation-contract.md, workflows/validation-create-fixes.md, workflows/validation-finalize.md, workflows/validation-review.md, workflows/validation.md
  blocker: none
  notes: tdd: contract and integration — actual rule/harness budgets, complete check, reviewed-mapping destinations and 19 audit dispositions; tdd: red digest — 275 total, 270 previous pass unchanged, five expected assertions and no errors. Suite sha256 a2e069da19d487f99c74b10df282d67fc75d6b41453133c5c1f1062f9dc90fe2.
  notes: GREEN at be398ed — all 275 context and 87 standalone lint tests pass, strict source check has zero findings, all rules fit 700 words and bootstrap sizes are 325 and 299. Always-on: Claude 5789, Codex 3649. Provisional mandatory RED 11540/9400 and implementation 13226/11086 fit all four half-boundaries; final clean manifest proof remains on the delivery leaf.
  notes: The exact pinned c7c7c8b baseline validates 175 map rows for 137 changed sections, including 65 scope disclosures. All 19 audit dispositions recorded. Preserved 16 result assertions with physical-path substitutions and three supplementary reads; oracle23, guard, model30, repository38, hook5, run-log and workflow reference checks pass.
  notes: independent NEEDS WORK at be398ed — exact source check, frozen RED/GREEN, standalone lint and path oracle pass; 175 rows, 137 changed sections and 65 narrowing disclosures checked. Known GREEN state skipped historical characterization instructions. Reusing the validation finalizer report also omitted an explicit final status. Repair remains on the same branch.
  notes: tdd: red digest — three recovery tests reproduce missing GREEN route/load, historical audit and final status, six expected assertion records, no errors. Prior 275 methods and runnable evidence are unchanged. Suite sha256 79a1fc53ccdc065ff4d57831053c21c8c71d191744dfeb43fbbe78acaa9487fd.
  notes: GREEN at e4cab0f — 278 context tests pass, including all three recovery assertions; frozen suite digest unchanged. Instruction check and reader audit pass. Baseline-obligation check accepts 178 rows for 137 changed sections and the documentation identifies all 66 narrowings.
  notes: independent DONE at e4cab0f — exact frozen RED replay and scoped GREEN pass, both issues resolved. Strict check and all 178 obligation rows pass, with all 66 scope disclosures and 19 audit dispositions verified. Provisional bounds independently confirmed unchanged.
  branch: refactor/instruction-tiers
  base_branch: refactor/git-logging-and-state-rules
  base_commit: c72cf4ea51d3d1b56ae1698979c4a5c5d21716a5
  commits: 4bc813db93db76a15b9d99dafcf6429741dd1f1c, be398edc8ec9865afeba9d6313a5c6141932057b, 5ff5690ba6e77742a6355b72a6212953b0ed5b34, e4cab0fc6c09c55b82a76587a0ecf056a13417ff
  pr: https://github.com/AlekseiChirkov/orchestrail/pull/205

T-08 | Deploy reference skills and verify the measured reduction | atomic-tests: green | atomic-execution: complete | atomic-validation: complete
  last_action: Independent validation complete; deployment and measured reduction verified. No batch proposals.
  target_files: scripts/deploy-skills.py, scripts/check-deploy-skills.py, scripts/check-lint-instructions.py, scripts/check-finalization-workflow.py, scripts/sync.sh, scripts/validate-contracts.sh, scripts/check-context-tiering.py, rules/contract-orchestration.md, rules/contract-run-log.md, tests/log-step.sh, tests/log-step-hook.sh, tests/fixtures/validator-runtime/*, tests/validator-runtime-oracle.py, docs/analysis/*, docs/README.md, scripts/README.md, docs/USAGE.md, .ai/principles/architecture.md
  blocker: none
  notes: Model request resolved against the current worker override schema and observed context bounds on 2026-12-03. Actual execution identity and effort remain unobserved.
  notes: tdd: contract and integration — exact reference installation and manifest, ownership preservation, cross-prefix collision, failure before writes and missing launcher for both deployment modes. tdd: red digest — 10 methods, 21 expected failure records across seven methods, zero errors, three existing behavior checks pass. The 278 earlier tests are preserved byte-for-byte. Suite sha256 588f06a8203e5cea271c3060457e0955e704ad3d89ffb83df0c64d82f9ba02da, RED log sha256 6e7381ccbc4e926b3eaf9c35e46b4b3b35a5b74055ce26cc20f785bc42936d33.
  notes: tdd: test amended — preserve the existing path-bearing ownership diagnostic and exact empty transaction lock plus its two parent directories; all other writes remain forbidden in the collision fixture. Original RED commit retained. Independent-source replay of the amended ten methods finds the same 21 expected assertion failures and no errors. Amended suite sha256 c8519be56c2ccb09590e725af50d0b3252f2141a4d2e2bb391e07355059dde29, RED replay sha256 dbebf0bbd760c05c0b5b0e5d6a6898eb722545131a35aa06909a89b562b6228b.
  notes: GREEN at 74f1a6099c458086dac137dece942f6a5602206a — all 288 context, 69 deployment and 23 inventory-oracle tests pass, including all ten new focused tests; source guard and syntax pass. Seven existing guard dependency pins and one manifest digest changed, without adding exceptions or changing assertion bodies. Clean source check reports zero findings across 66 rules in 0.233 seconds; strict obligation check accepts 178 rows for 137 changed sections.
  notes: Clean historical instruction test run found one exact installation inventory fixture listing only the previous three source namespaces. Both harness subtests report the two additional required reference skills. Preserve its equality and byte assertions and extend the expected source inventory to the fourth namespace.
  notes: tdd: test amended — the exported installation fixture adds the `rules/reference` source mapping. Both pre-deployment harness subtests fail with precisely the two expected missing reference skills; the new installer passes both. All prior exact set and byte assertions are unchanged. Fixture sha256 5ade30fb89d2272e19eae8a2d5dcc7b2c3bcd3ca34cbafb22eefb85f0900bf01.
  notes: First clean release attempt at 74f1a60 recorded 869 passing, five failing and two skipped default checks. The exact stale readers concern the sequential phrase, the protected Slice column, logging writes and lint sections, and native hook evidence and ownership tokens. Standalone preflight also identified the old finalization owner path. The 318 offline golden tests, 105 finalization helper tests, 23 finalization safety tests and native hook-install acceptance passed independently. Run-log and hook-adapter repairs preserve the original assertions at their relocated sources. A clean repeat is required before the final measured record.
  notes: tdd: test amended — the recovery points frozen assertion readers at live owners. The sequential rule changes only line wrapping. The exact Slice result replaces one physical path. Logging and hook readers retain their table, token, isolation and failure assertions. Keep the existing 37 classified runtime groups and verify the isolated run-log fixture with a separate source-bound receipt. All 24 oracle tests, 38 run-log checks, 38 native-hook tests, outer isolation, exact finalization reader, guard and syntax pass; all original assertion lines remain available. Clean source check at cf9b9ef passed in 0.183 seconds and the exact baseline obligation map still accepts all 178 rows for 137 changed sections.
  notes: Clean cf9b9ef ordinary sync passes all 874 validator checks, with two optional private-hygiene skips, and standalone preflights 105, 23 and 83. The same clean source passes 318 offline golden, 87 standalone instruction, 288 context and 69 deployment tests. The 514 static check descriptions remain in order and the 52 changed expressions match exact path amendments. Both harnesses verify all 115 deployed objects. The single c7c7c8b baseline verifies 69 objects per harness. Four engine records committed in 9c94925; exact mandatory comparisons pass at 11540/23113, 9400/20973, 13226/27207, 11086/25067. All four instruction trees match the measured revision.
  notes: The existing architecture principle now points reference material to its delivered tier at 4e2f646. No measured or executable trees changed in that commit.
  notes: Independent validation at 4e2f646 verifies the comparison and strict checks but rejects the extra top-level inventory receipt field. The inherited schema has eight closed keys and the isolated logging fixture is outside the fixed 37 classified groups. Restore its byte-exact source and keep references to the canonical scoped heading and example owners in the compact logging rule. Re-run deployment and official measurement at the corrected source. The prior green proof remains historical.
  notes: Recovery GREEN at 7974d03 preserves the eight schema keys and 37 classified groups. The original isolated runner is byte-identical to the baseline. Direct citations retain one owner per heading and example. All 38 original run-log checks, the outer isolation harness, 23 original oracle tests, guard, lint and strict obligation check pass. The guard retains 377 classified contexts; existing digest references reflect the closed amendment. Source-only measurements are provisional at 11546/23113, 9406/20973, 13232/27207 and 11092/25067. New clean source check passes in 0.209 seconds and the map still accepts 178 rows for 137 sections.
  notes: Independent scoped acceptance at 7974d03 confirms the corrected schema, source ownership, unchanged reader tests and comparison bounds. Full standalone historical lint reported four absent live reader entries. Update only the exact audit reader table at de8d634, preserving original evidence and measured trees. Targeted reader check passes; clean standalone repeat runs with that audit record.
  notes: Final ordinary deployment at 7974d03 passes 874 default checks, two optional private-hygiene skips and all 105, 23 and 83 standalone preflight tests. The same source passed 318 offline tests. Standalone 87, 288 and 69 are green at de8d634 with executable and measured trees byte-identical. Verified all 115 owned installed objects per provider. Final raw records at 63e3e95 preserve the only c7c7c8b baseline and meet the target at 11546/23113, 9406/20973, 13232/27207 and 11092/25067. Startup is 5795 Claude and 3655 Codex words. No open implementation issue remains; independent final validation is being repeated.
  notes: Independent DONE at 63e3e95. Exact four raw replays, both exact comparisons, all four provider manifests, both measured condition vocabularies, 15 focused scenarios, five reader checks, source guard and 178 obligation rows verified independently. Broad sealed logs and unchanged measured trees confirm complete delivery evidence. No remaining leaf blocker or proposals.
  branch: feat/reference-skill-deployment
  base_branch: refactor/instruction-tiers
  base_commit: e4cab0fc6c09c55b82a76587a0ecf056a13417ff
  commits: 3854af2a5c9d538577afd9fd7a871ed5490ac14a, 3b18f7a0e525e74de417fec49bd52f42b3a63ce5, 74f1a6099c458086dac137dece942f6a5602206a, 7a7398f56b5d6f74e7b3d00fe5d7cb177f1fbc25, cf9b9ef111b467c205ec2d3871016ea23ab0aff5, 9c94925dec8084a89208688487b674b817ed6b38, 4e2f6468f8ca2b6069a4594da21e25cee4f81388, 7974d037c52a137834189777e4df47c54c9545b6, de8d63423333a3416c61bff5a2fe1fa5142b28b2, 63e3e95812c41cb266c1088647df6eebf1813e1a
  pr: https://github.com/AlekseiChirkov/orchestrail/pull/206


## Model Selection
selection: complete
provider: openai
catalog: ~/.config/orchestrail/model-catalog.md
catalog_refreshed: 2026-11-09 (dated notice retained)
support: worker model and effort schema with same-day Codex cache for context bounds (2026-12-02)
actual execution identity and effort: unobserved
- T-01: gpt-6-astra, verified, quality floor 3, reasoning recommendation high per observed worker levels and risk, no qualified cost comparison, description_sha256: a3184371bdd439df431dec1f5ac5d414eba2e12af9267b8df5dd9b4073aef6f6, row_sha256: f589b9841c039d328d0b6860794ae1f8070b7a285ed2a5ff9ce1c31810542ceb
- T-02: gpt-6-astra, verified, quality floor 5, reasoning recommendation xhigh per observed worker levels and risk, no qualified cost comparison, description_sha256: ca248563b406f97e190fcdeb381d841d55fee4808ebed012fe9f8ca88c3bd647, row_sha256: 55fb518329d686720e69ac3e762f40ef4147825ef0873e7005c61782037b39e0
- T-03: gpt-6-astra, verified, quality floor 5, reasoning recommendation xhigh per observed worker levels and risk, no qualified cost comparison, description_sha256: ffbe9f6ef8f699a767607d70afb23e454c02bebf4ab41ece26ff92f7ba1043f3, row_sha256: 16e66462f81e3efa1114f192054dbe8244054587745a9580f76bde3cfc74bdec
- T-04: gpt-6-astra, verified, quality floor 5, reasoning recommendation xhigh per observed worker levels and risk, no qualified cost comparison, description_sha256: ce3f1c94888e8452b04a711f9bd401f8e330425ed7342f72ec7a6e32f9484376, row_sha256: 4ced69cf439037df5e7a397d60df13433789bc7637456aa7cead85c66db6cd94
- T-05: gpt-6-astra, verified, quality floor 3, reasoning recommendation high per observed worker levels and risk, no qualified cost comparison, description_sha256: 194ad1cb40ce1d6133937fc26336280356a10353af8a5328a47bff8f9d7f6175, row_sha256: 2484ce74d72f48256849c2206e157ec5b5cb3d4fcc3c85bedb1fb7966dc4ebf0
- T-06: gpt-6-astra, verified, quality floor 5, reasoning recommendation xhigh per observed worker levels and risk, no qualified cost comparison, description_sha256: 9b352ff071098b6596a4c278b48a073bfeae86220f34e5c5234441ed2c60be32, row_sha256: 46234fc99eaadab4bb52b722c8202e4e87dfb8e4a726285fe40a378b75f65fe2
- T-07: gpt-6-astra, verified, quality floor 5, reasoning recommendation xhigh per observed worker levels and risk, no qualified cost comparison, description_sha256: f812e8abae5c3ae02a7002a497804c422a58d9106b3316d99ccdbc446a4889f4, row_sha256: 1234fc6e37b32cb061b2b5328612b7d38918a71170259983f319f5e28d8c5339
- T-08: gpt-6-astra, verified, quality floor 5, reasoning recommendation xhigh per observed worker levels and risk, no qualified cost comparison, description_sha256: 282db03b71023d7b6f7bbf6ef3d21627e7a2fdad98cd2baa8aa65df0fe4f4957, row_sha256: 5e351c995d473e7f35bb68850782b883eed8680b161b8abc3a20298b58704abc

## Solution Design

### Variants

→ archived to state-archive.md

### Decision

Use the shared parser and standalone measurement interface. Keep the static verification path optional outside synchronization, baseline the existing closure before moving policy, and continue using the current deploy manifest and frozen path-amendment policy.

adr: .ai/adr/0033-task-013-instruction-loading-and-evidence.md (Provisional)

### Autonomous Decision

| Variant | Fit | Simplicity | Consistency | Reversibility | Risk | Total |
|---|---|---|---|---|---|---|
| Shared parser and standalone measurement | 5 | 4 | 5 | 5 | 4 | 23 |
| Integrated linter and measurement engine | 3 | 3 | 3 | 4 | 3 | 16 |
| Duplicate parsing | 3 | 3 | 1 | 4 | 2 | 13 |

Winner: Shared parser and standalone measurement. Existing declaration and deployment contracts remain authoritative. A new mandatory runtime or duplicate grammar would add unrelated obligations and fail the simplicity check.

### Scope

#### In

Declaration validation, baseline and measurement proof, report evidence, rule splits, offline acceptance and staged/provider deployment integration.

#### Out

Future project-context packets, new tool-output capture, structured checkpoint envelopes, paid comparison runs and changes to harness capability declarations.

### Rejected

→ archived to state-archive.md

### Off-limits

- Preserve the immutable task specification, unrelated changes, original history, test-first order, owner stops and existing protected-state behavior.
- Preserve all existing validator assertion meanings, check descriptions, golden-run expectations and capability declaration bytes.
- Exclude paid runs, live consumer deployment and work in adjacent specification scopes.

### Invariants

- Exactly one recorded baseline with verified deployment manifest revisions. Both workflows use the same delivered engine for comparable before and after records.
- Preserve every earlier instruction obligation at its original reach unless an explicitly supported narrowing records proof.
- Keep the lossless test, validation and evidence markers and require separate independent validation.

### Acceptance Criteria

- The delivered measurement command and fixture suite satisfy the specification's exact schema, graph, bounds, comparison, obligation and evidence contracts.
- Every delivered instruction source satisfies applicable declarations, reference reachability and word counts while before-and-after measurements meet the 50 percent target for both workflows on each harness.
- Each atomic form and consuming workflow preserves complete evidence and deltas and enforces the canonical required field and anchor rules.
- The reference deployment is byte-preserving and ownership-aware, and the gate aborts before any provider or hook write in both modes.
- The original validator checks, standalone instruction and deployment coverage, and offline golden suite pass. The proof and 19 audit dispositions are recorded.

### Rule split checkpoints

- The current Git safety table consumes 696 words before its heading and front matter. Its enforcement vocabulary, protection rules, owner approval and grouped checks require a compact equivalent under the same canonical heading. Preserve every row's operation, policy and enforcement. Verify `scripts/validate-contracts.sh:5776–5845`, `scripts/check-finalization-safety.py:320–326` and `scripts/check-repo-set.py:654–665`.
- Keep the runtime and legacy vocabulary anchors in the canonical run-log file. The focused reader fixtures copy that rule by its existing path. Move independently verifiable procedures only after checking the existing runtime-value comparisons and hook workflow anchors.
- Preserve the unique fence-aware canonical status section and its four ordered vocabulary lines. The receipt definition and direct readers of the protected state and model guidance contracts require explicit path and fixture checks.
- Before accepting the split, run the focused run-log, hook, state, model, repository and finalization checks, the frozen inventory oracle and default validator, and the meter's complete reach and obligation checks against the frozen baseline.

## Execution Report

The eight leaves ran sequentially. Every reviewed leaf preserves its test-first
record, branch point, ordered commits and independent validation.

| Subtask | Status | Evidence |
| --- | --- | --- |
| T-01 | reviewed | Declaration grammar, executable references, runtime anchors and in-root registry behavior. |
| T-02 | reviewed | Exact graph, comparison, read-only repository provenance and source-bound diagnostics. |
| T-03 | reviewed | Exact file and section evidence, coverage and obligation-map validation. |
| T-04 | reviewed | Fixed baseline revision, two verified deployment manifests and preserved source policy text. |
| T-05 | reviewed | Four strict atomic report forms, canonical evidence and complete shared deltas. |
| T-06 | reviewed | Scoped Git, logging and protected-state rules, preserved original check predicates and exact path ledger. |
| T-07 | reviewed | Delivered load routes, 19 audit dispositions, 66 disclosed narrowings and independent recovered characterization checks. |
| T-08 | reviewed | Full clean sync, 874 default checks, standalone 87/288/69, offline 318, original 23 oracle checks, and both clean 115-object provider manifests. |

Outstanding execution scope: none.

## Contract Check

contract-format: exact

### Invariants

| Invariant | Status |
| --- | --- |
| Exactly one recorded baseline with verified deployment manifest revisions. Both workflows use the same delivered engine for comparable before and after records. | PASS: Four clean raw records, verified provider manifests, one pinned baseline, and one engine digest. |
| Preserve every earlier instruction obligation at its original reach unless an explicitly supported narrowing records proof. | PASS: The strict obligation check covers 178 rows, 137 changed sections and 66 explicit scope disclosures. |
| Keep the lossless test, validation and evidence markers and require separate independent validation. | PASS: Frozen tests and recorded recovery evidence precede implementation checkpoints. Independent review verifies scoped loads, forms and evidence. |

### Acceptance Criteria

| Criterion | Status |
| --- | --- |
| The delivered measurement command and fixture suite satisfy the specification's exact schema, graph, bounds, comparison, obligation and evidence contracts. | PASS: The 288-test context suite and strict before/after, obligation, graph and evidence checks pass. |
| Every delivered instruction source satisfies applicable declarations, reference reachability and word counts while before-and-after measurements meet the 50 percent target for both workflows on each harness. | PASS: All 66 rule budgets pass and both startup sets fit. Each clean workflow and harness comparison meets the half-baseline target. |
| Each atomic form and consuming workflow preserves complete evidence and deltas and enforces the canonical required field and anchor rules. | PASS: The atomic forms and their consumer checks retain exact required anchors, evidence and deltas. |
| The reference deployment is byte-preserving and ownership-aware, and the gate aborts before any provider or hook write in both modes. | PASS: Both provider manifests own byte-identical reference skills. Isolated normal and stage cases reject failing checks before writes and verify safe ownership handling. |
| The original validator checks, standalone instruction and deployment coverage, and offline golden suite pass. The proof and 19 audit dispositions are recorded. | PASS: The full default validator, inventory and standalone checks pass. The unchanged offline suite passes all 318 tests. All 19 audit outcomes are recorded. |

### Off-limits

| Constraint | Status |
| --- | --- |
| Preserve the immutable task specification, unrelated changes, original history, test-first order, owner stops and existing protected-state behavior. | PASS: Source scope, Git history, guard stops, RED commits and review evidence were preserved. The spec example is reconciled only at validation. |
| Preserve all existing validator assertion meanings, check descriptions, golden-run expectations and capability declaration bytes. | PASS: All 514 static check descriptions survive. The 52 expression edits are exact path replacements. Four capability/deploy files and all golden expectations match. |
| Exclude paid runs, live consumer deployment and work in adjacent specification scopes. | PASS: Verification uses isolated providers and offline runs within the instruction-tiering scope. |

## Code Review

### Findings

(none)

### Summary

Reviewed scoped load routing, canonical rule owners, atomic report handoffs,
read-only Git and evidence boundaries, and provider deployment order, ownership
and transaction behavior. The closed inventory and immutable baseline passed
independent recovery verification. The exact changed-code tree passed the full
default validator. Shell syntax and direct instruction lint passed on the
final proof revision. The original stop and protected-state contracts remain
applicable through their recorded load routes.

## Issue List

### Approved

(none)

### Deferred

(none)

## Fix-Tasks

fixes-created: complete
fixes-count: 0
Created: none

## Deferred

(none)

## Specification Traceability

| Criterion | Verification |
| --- | --- |
| AC-01 | Count independent fixture files at the inclusive rule and harness bounds. |
| AC-02 | Validate declaration syntax, schema, registered features, paths, selectors and diagnostics in isolated roots. |
| AC-03 | Compare the four raw records from the single baseline and clean delivery, using the same engine. Each workflow and harness is within half of baseline mandatory words. |
| AC-04 | Check the four atomic form fields and anchors, mandatory loading, evidence forms and consumer requirements. |
| AC-05 | Run the source gate, context suite, inventory oracle, default validator, unchanged offline golden suite and standalone deployment and preflight suites. |
| AC-06 | Exercise unmapped sections, reference prohibitions, inaccessible obligations, removed actions, exact conditions, malformed rows and invalid JSON. |
| AC-07 | Verify both harnesses' byte-identical owned references, matching removal, modified retention, foreign conflict and exact installed-name collision behavior. |
| AC-08 | Check all delivered rule and startup budgets, use-site declarations, reachability and citations. |
| AC-09 | Exercise repeated edges, whole-file counting, selectors, condition outcomes, exact schema, duplicate feature assignments and report byte counts with the complete 70-word fixture. |
| AC-10 | Check exact half versus one word above, and recognize each non-comparability reason independently. |
| AC-11 | Check reference reachability, rule/reference name ambiguity and rejection of prose loads that lack authority. |
| AC-12 | Check true, false and unknown feature branches with conditional reason records. |
| AC-13 | Check the diamond, self-cycle and multi-rule cycle deterministically. |
| AC-14 | Check undeclared prose loads at exact source lines, while honoring citations and identified project context. |
| AC-15 | Check the delivered before-Guard, after-Guard, missing-target, fallback and standalone-child rules. |
| AC-16 | Exercise exact file and heading evidence, byte digests, both allowed roots and failure handling. |
| AC-17 | Test deterministic, read-only command operation with isolated tools and inspect import and subprocess boundaries. |
| AC-18 | Resolve exact nested headings, apply coverage unions and reject ambiguous or missing sections. |
| AC-19 | Check reference paths, names, metadata, ambiguity and declared reachability. |
| AC-20 | Verify the six vocabulary entries, operability and rollback guidance, architecture and script documentation and the Accepted ADR. |
| AC-21 | Exercise the instruction linter's registered multi-line rule and workflow syntax and invalid version; reject a declaration on a principle. |
| AC-22 | Exercise missing adapters, invalid load fields, ambiguous sources, malformed bytes and invalid registry input. |
| AC-23 | Bind each clean record to its actual isolated deployment and engine. Compare every delivered instruction tree and measured feature value with its allowed provenance. |
| AC-24 | Check unnamed always-on rules and unreachable always-on load commands. |
| AC-25 | Require exact atomic and consuming workflow report citations. |
| AC-26 | Check complete reporting of baseline sections formerly loaded at startup. |
| AC-27 | Check explicit rationale for a narrower startup reach and verify all delivered disclosures. |
| AC-28 | Run the direct linter and its 87 contract checks, including exact reference headings. |

## Spec Sync

sync: complete
synced_at: 2026-12-03T01:43:30+06:00
deltas: 1 (implemented-differently: 1, not-implemented: 0, implemented-beyond: 0)
spec: .ai/specs/013-context-tiering.md

AC-09 uses the executable 70-word workflow fixture because the full required
declaration and citation exceed 30 words. The updated offsets preserve duplicate
handling, selected conditions, byte-count assertions, output format and the
original requirement and criterion IDs. No delivery requirement was removed.

## Final Verification

verification-record: {"observed_at":"2026-12-03T01:40:47+06:00","provenance":"Independent read-only checks in sealed checkout /tmp/orchestrail-tiering-closed-release.oFQTV9/proof-source. Measurement used the original engine path in the clean 7974d037c52a137834189777e4df47c54c9545b6 checkout and the only baseline c7c7c8b144cb6912fce3241a1bd0ab0cb3606042. Full sync and Golden Runs logs came from that measured checkout. The 87, 288 and 69 standalone results came from clean de8d63423333a3416c61bff5a2fe1fa5142b28b2 with identical executable and instruction bytes, and the audit matched the sealed tip.","coverage":"AC-03, AC-05(a–f), AC-07, AC-20 and AC-23. Independently reproduced both historical RED checkpoints and the exact-tip focused checks. Replayed all four raw records, both comparisons and the baseline obligation map. Verified both provider manifests for the baseline and delivery, all listed installed bytes, both measured feature/value closures, and matching instruction, executable and reader-audit trees. Checked recorded clean deployment and offline regressions and the closed inventory schema.","source_tips":{".":"63e3e95812c41cb266c1088647df6eebf1813e1a"},"commands":[{"argv":["git","rev-parse","HEAD"],"exit_code":0,"stdout":"63e3e95812c41cb266c1088647df6eebf1813e1a\n","stderr":""},{"argv":["git","status","--porcelain=v1","--untracked-files=all"],"exit_code":0,"stdout":"","stderr":""},{"argv":["git","diff","--exit-code","7974d037c52a137834189777e4df47c54c9545b6","63e3e95812c41cb266c1088647df6eebf1813e1a","--","rules","workflows","principles","harness","scripts","tests"],"exit_code":0,"stdout":"","stderr":""},{"argv":["git","diff","--exit-code","de8d63423333a3416c61bff5a2fe1fa5142b28b2","63e3e95812c41cb266c1088647df6eebf1813e1a","--","rules","workflows","principles","harness","scripts","tests","docs/audits"],"exit_code":0,"stdout":"","stderr":""},{"argv":["git","diff","--exit-code","c7c7c8b144cb6912fce3241a1bd0ab0cb3606042","63e3e95812c41cb266c1088647df6eebf1813e1a","--","tests/golden-runs.py","tests/fixtures/golden-runs"],"exit_code":0,"stdout":"","stderr":""},{"argv":["bash","scripts/measure-context.sh","check","--root","."],"exit_code":0,"stdout":"Instruction check: passed\n","stderr":"root: /tmp/orchestrail-tiering-closed-release.oFQTV9/proof-source\n"},{"argv":["bash","scripts/measure-context.sh","obligations","--root",".","--baseline","/tmp/orchestrail-tiering-baseline.cuubLn/source","--map","docs/analysis/2026-12-02-context-tiering-obligations.json","--format","json"],"exit_code":0,"stdout":"{\"changed_sections\":137,\"findings\":[],\"passed\":true,\"rows_checked\":178,\"schema_version\":1}\n","stderr":"root: /tmp/orchestrail-tiering-closed-release.oFQTV9/proof-source\n"},{"argv":["python3","-I","scripts/check-context-tiering.py","ReferenceDeploymentTests","ContextDeploymentGateTests","LegacyReferenceSourceTests","DeliveredInstructionTierTests","-q"],"exit_code":0,"stdout":"","stderr":"----------------------------------------------------------------------\nRan 15 tests in 6.311s\n\nOK\n"},{"argv":["python3","-I","scripts/check-lint-instructions.py","MigrationEvidenceContract","-q"],"exit_code":0,"stdout":"","stderr":"----------------------------------------------------------------------\nRan 5 tests in 0.927s\n\nOK\n"},{"argv":["python3","-I","tests/fixtures/validator-runtime/source_guard.py","--root","."],"exit_code":0,"stdout":"nested validator source guard: pass\n","stderr":""},{"argv":["bash","scripts/measure-context.sh","compare","--before","docs/analysis/2026-12-02-context-tiering-atomic-execution-tests-before.json","--after","docs/analysis/2026-12-02-context-tiering-atomic-execution-tests-after.json"],"exit_code":0,"stdout":"Comparison atomic-execution-tests: target_met=True\n  claude: ratio=11546/23113; target_met=True; reasons=\n  codex: ratio=9406/20973; target_met=True; reasons=\n","stderr":""},{"argv":["bash","scripts/measure-context.sh","compare","--before","docs/analysis/2026-12-02-context-tiering-atomic-execution-implement-before.json","--after","docs/analysis/2026-12-02-context-tiering-atomic-execution-implement-after.json"],"exit_code":0,"stdout":"Comparison atomic-execution-implement: target_met=True\n  claude: ratio=13232/27207; target_met=True; reasons=\n  codex: ratio=11092/25067; target_met=True; reasons=\n","stderr":""}]}
