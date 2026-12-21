spec_path: .ai/specs/completed/024-composite-branch-model.md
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
- flow: full — gate: 1fail 2fail 3fail 4pass. Seven components change more than three files, introduce permanent ownership and modify publication without database migrations. Fresh delivery requires full Discovery.
- Use main because dev is absent. No active task, earlier quick run or testing override applies.
- Keep local-only history and live hosted integration separate. Use disposable repositories for refusal cases.

## Open Questions (batch)
None.

## Decomposition
- decomposition: complete
- subtasks: T-01, T-02, T-03, T-04, T-05, T-06, T-07

## Subtask Progress

T-01 | Permanent stack order | atomic-tests: green | atomic-execution: complete | atomic-validation: complete
  last_action: All 15 contract checks and nine Python tests passed, including stable started positions, conflicting dependencies and legacy compatibility.
  target_files: scripts/composite_stack.py, scripts/check-composite-run.py, scripts/check-composite-branch-model.sh, rules/contract-state-layout.md, rules/contract-state-progress.md, rules/contract-state-files.md, workflows/spec-run.md
  blocker: none
  branch: feat/delivery-units
  base_branch: main
  base_commit: b30a3e6e12100f9bcf9e13ebce1a2c1da557bd53
  commits: 9d0a8fc0a3fa0d5aee1e5a79aa7a33e02ec50f92, 29535216c69a5f8602ce63dc482e1a707645e4bc, 1bcb86057ed97329a8a9d5d5d5ca7c16a12b2a16, 58e7ff9f5f2cd7248f32b5178e9bc5109c2b88cf, 2854fd7e71db9442871660c2635ae118db9e9fbd, e0e591e395480cf339bead032aa3fd79eed1d72f
  pr: https://github.com/AlekseiChirkov/orchestrail/pull/421
  notes: context-packet: implementer none — unavailable
         tdd: contract, integration — AC coverage 1/1
         tdd: red digest — AC-1 → membership validation, projected and internal order, cycle fallback, legacy selection and protected progress fields
         tdd: red output — 15 missing contract assertions and four missing resolver failures. LegacyReader passed for both original modes before implementation.
         context-packet: implementer successor none — no-packet
         tdd: green — 15 contract checks, five Python tests and instruction lint passed.
         context-packet: validator none — unavailable
         verification: review T-01 check none — unavailable
         NEEDS WORK. Started units were re-ranked despite recorded predecessor links.
         Previous green evidence retained. Add failing coverage before repair and repeat independent review.
         tdd: contract, integration — additive regression
         tdd: red digest — AC-1 → pin started branch and child order
         tdd: red output — Four failures in test_started for reversed ranks and new dependencies.
         tdd: green — 15 contract checks and nine Python tests passed including four order regressions.
         context-packet: validator none — unavailable
         verification: review T-01 check none — unavailable
         Full independent review passed. All 15 contract checks and nine Python tests passed, including stable started positions, conflicting dependencies and legacy compatibility.
         Draft publication intent for feat/delivery-units at 2854fd7e71db9442871660c2635ae118db9e9fbd against main.

T-02 | Child journal recovery | atomic-tests: green | atomic-execution: complete | atomic-validation: complete
  last_action: 23 Python tests and 70 contract checks passed, including clearance, ancestry, interrupted acceptance and filter isolation.
  target_files: scripts/composite_run.py, scripts/check-composite-run.py, scripts/check-composite-branch-model.sh, workflows/spec-run.md, rules/contract-git-branches.md
  blocker: none
  branch: feat/child-journal
  base_branch: feat/delivery-units
  base_commit: e0e591e395480cf339bead032aa3fd79eed1d72f
  commits: 9e4d87eeae64d326ddf62d502ea2667a7fabf695, 7d7e43bf74161a806acd7dc4c9fbbc10510747e0, 4c5667593465110f2cf14c0474598ccccd47260c, 9029818f8096e71517b4be3db4a9672830a99d18, 8d76d51c8bc32baf435a95dcdbf1af4e895ade46
  pr: https://github.com/AlekseiChirkov/orchestrail/pull/422
  notes: context-packet: implementer none — unavailable
         tdd: contract, integration — AC coverage 1/1
         tdd: red digest — AC-1 → post-merge commands, strict journal schema, recovery after worker failure, merge conflicts and interrupted commits
         tdd: red output — 10 Journal tests failed on missing CLI and 55 shell assertions failed on absent recovery contracts.
         context-packet: implementer successor none — no-packet
         tdd: green — 19 Python tests and 70 shell checks passed, including interrupted recovery.
         context-packet: validator none — unavailable
         verification: review T-02 check none — unavailable
         NEEDS WORK. Review reproduced stale conflict clearance, hidden composite drift, rejected empty merge placeholders and a Git clean filter side effect.
         Previous green evidence retained. Add failing coverage before repair and repeat independent review.
         tdd: contract, integration — additive regression
         tdd: red digest — AC-1 → cover interrupted acceptance and read-only recovery
         tdd: red output — Four new resume scenarios failed six assertions on missing proofs and checkout side effects.
         tdd: green — 23 Python tests and 70 shell assertions passed, including four additional recovery tests.
         context-packet: validator none — unavailable
         verification: review T-02 check none — unavailable
         Full independent review passed. 23 Python tests and 70 contract checks passed, including clearance, ancestry, interrupted acceptance and filter isolation.
         Draft publication intent for feat/child-journal at 9029818f8096e71517b4be3db4a9672830a99d18 against feat/delivery-units.

T-03 | Verified child cleanup | atomic-tests: green | atomic-execution: complete | atomic-validation: complete
  last_action: Seven focused checks passed, including independent merge proof and nonblocking retention on refusal without retries.
  target_files: hooks/git_rails.py, tests/git-rails.sh, scripts/check-composite-run.py, rules/contract-git-flow.md, rules/contract-git-enforcement.md, rules/contract-git-finalization.md, scripts/validate-contracts.sh, scripts/check-context-tiering.py, scripts/check-finalization-safety.py, tests/validator-runtime-oracle.py, tests/fixtures/validator-runtime/inventory-amendment.json, workflows/spec-run.md, tests/fixtures/validator-runtime/source_guard.py, tests/fixtures/validator-runtime/source_guard_exceptions.json
  blocker: none
  branch: feat/verified-child-cleanup
  base_branch: feat/child-journal
  base_commit: 8d76d51c8bc32baf435a95dcdbf1af4e895ade46
  commits: 6c68e1e5a09efc13edb208ecc361aeafc78efca0, b309cbfce6f23c9fb5ec0e7e127c7135727ff100, ab868d3a9a9add4e1fac21691ea23e053812c17f, 2cbd6bb14789e01212630fe726ef6325627000e1, 9c912a77bde3dc79772ab26f5abf48c6c07d58e7
  pr: https://github.com/AlekseiChirkov/orchestrail/pull/423
  notes: context-packet: implementer none — unavailable
         tdd: contract, integration — AC coverage 1/1
         tdd: red digest — AC-1 → verified child cleanup, policy vocabulary, hook refusals and workflow outcomes
         tdd: red output — 21 Journal failures plus three failing companion checks on stub verifier, vocabulary and missing cleanup guidance.
         context-packet: implementer successor none — no-packet
         tdd: green — All five focused tests, 42 guard regressions and 27 inventory checks passed.
         context-packet: validator none — unavailable
         verification: review T-03 check none — unavailable
         NEEDS WORK. Cleanup guidance lacked standalone command and continuation after refusal, unavailable approval or Git failure.
         Previous green evidence retained. Add failing coverage before repair and repeat independent review.
         tdd: contract, integration — additive regression
         tdd: red digest — AC-1 → check nonblocking cleanup refusals
         tdd: red output — Three assertions failed on missing standalone command, continuation and retry ban.
         tdd: green — All three new checks, 70 contract checks and source guard passed.
         context-packet: validator none — unavailable
         verification: review T-03 check none — unavailable
         Full independent review passed. Seven focused checks passed, including independent merge proof and nonblocking retention on refusal without retries.
         Draft publication intent for feat/verified-child-cleanup at 2cbd6bb14789e01212630fe726ef6325627000e1 against feat/child-journal.
         tdd: test amended — companion contract pins — Update companion safety vocabulary and authorized inventory entries for the exact verified child exception.

T-04 | Sequential integration | atomic-tests: green | atomic-execution: complete | atomic-validation: complete
  last_action: 33 composite tests and 99 contract checks passed, including real controller fallback and unfinished integration after the last child closes.
  target_files: workflows/spec-run.md, workflows/atomic-validation-close.md, workflows/atomic-execution-tests.md, workflows/composite-validation.md, rules/contract-git-publication.md, rules/contract-git-commits.md, rules/contract-orchestration-roles.md, rules/contract-orchestration-state.md, scripts/check-composite-run.py, scripts/check-composite-branch-model.sh, scripts/composite_review.py, rules/contract-git-branches.md, rules/contract-state-layout.md, rules/contract-state-progress.md, scripts/check-context-pack.py, tests/fixtures/validator-runtime/source_guard.py, tests/fixtures/validator-runtime/source_guard_exceptions.json
  blocker: none
  branch: feat/child-integration
  base_branch: feat/verified-child-cleanup
  base_commit: 9c912a77bde3dc79772ab26f5abf48c6c07d58e7
  commits: 4e050c5fa901758ec343f5509818ac9af3935d8b, 5072518d0532579e5df7e60c0f9b87320152a4c7, e13ce5418b2efe513ae267a70c7faefccbff58a1, 08c4705f06a6bc740458a10c23e85153d8f71437, a05a1a3530d78e25a25a07489dcb017f2abc25a6
  pr: https://github.com/AlekseiChirkov/orchestrail/pull/424
  notes: context-packet: implementer none — unavailable
         tdd: contract, integration — AC coverage 1/1
         tdd: red digest — AC-1 → tracked child commits, conflicts, stopped independent review and publication boundaries
         tdd: red output — 28 new shell checks and six Python tests failed before integration wiring. Three related rules exceed the word limit.
         context-packet: implementer successor none — no-packet
         tdd: green — 31 Python, 99 contract and 26 context checks passed with instruction budgets and reviewed source pins.
         context-packet: validator none — unavailable
         verification: review T-04 check none — unavailable
         NEEDS WORK. A separate reviewer cannot use leaf-only controller transactions. All-reviewed shortcut skipped pending integrations after interruption.
         Previous green evidence retained. Add failing coverage before repair and repeat independent review.
         tdd: contract, integration — additive regression
         tdd: red digest — AC-1 → exercise real controller fallback and unfinished work
         tdd: red output — Three failures for separate review recovery and all-reviewed shortcut.
         tdd: green — 33 composite, 99 contract, 27 controller and 26 context checks passed with guard and budget checks.
         context-packet: validator none — unavailable
         verification: review T-04 check none — unavailable
         Full independent review passed. 33 composite tests and 99 contract checks passed, including real controller fallback and unfinished integration after the last child closes.
         Draft publication intent for feat/child-integration at 08c4705f06a6bc740458a10c23e85153d8f71437 against feat/verified-child-cleanup.
         tdd: test amended — companion contract pins — Bind protected context sections and dependency hashes to reviewed resume and reporting additions. Step 5 unchanged.

T-05 | Permanent delivery evidence | atomic-tests: green | atomic-execution: complete | atomic-validation: complete
  last_action: Verified original merge ancestry, testing membership and cleanup after temporary branch removal. Three-PR regression and eight ordering checks passed.
  target_files: scripts/check-composite-run.py, scripts/finalization_evidence.py, scripts/testing_candidate.py, tests/fixtures/validator-runtime/inventory-amendment.json, tests/fixtures/validator-runtime/source_guard.py, tests/fixtures/validator-runtime/source_guard_exceptions.json, tests/validator-runtime-oracle.py, workflows/finalization.md, workflows/spec-run.md
  blocker: none
  branch: feat/permanent-delivery
  base_branch: feat/child-integration
  base_commit: a05a1a3530d78e25a25a07489dcb017f2abc25a6
  commits: 4e45623bae5646ade22329714ef340ab633fbb95, 6df49403351ba70a8307903238e2489aec7f486d, 56d3d626ab62cabad7be260972cff5d78885680b, 2ed652a346383a7cbe4b4bdb2bb0449a70175a7a, 93e7161fa314def61b643b3306cea229c79fc418
  pr: https://github.com/AlekseiChirkov/orchestrail/pull/425
  notes: context-packet: implementer none — unavailable
         tdd: contract, integration — AC coverage 1/1
         tdd: red digest — AC-1 → permanent readiness and cleanup, predecessor metadata and testing membership
         tdd: red output — PermanentDelivery failed on absent child PR and missing task membership. LegacyReader passed.
         context-packet: implementer successor none — no-packet
         tdd: green — Permanent and legacy delivery, testing, shared fixes, source guard and 57 regression and inventory checks passed.
         context-packet: validator none — unavailable
         verification: review T-05 check none — unavailable
         NEEDS WORK. A top-level leaf after a composite could branch from the temporary child instead of its permanent predecessor.
         Previous green evidence retained. Add failing coverage before repair and repeat independent review.
         tdd: contract, integration — additive regression
         tdd: red digest — AC-1 → check the next permanent branch after a composite
         tdd: red output — Three-PR fixture passed, but both workflow assertions failed.
         tdd: green — Three-PR regression and 13 delivery and ordering checks passed. Eight isolated context assertions require newer system Python than 3.9.6. Direct context checks passed.
         context-packet: validator none — unavailable
         verification: review T-05 check none — unavailable
         Full independent review passed. Verified original merge ancestry, testing membership and cleanup after temporary branch removal. Three-PR regression and eight ordering checks passed.
         Draft publication intent for feat/permanent-delivery at 2ed652a346383a7cbe4b4bdb2bb0449a70175a7a against feat/child-integration.
         tdd: test amended — companion contract pins — Include both transitive projection dependencies and reviewed workflow digests in existing inventory.

T-06 | Replay generation verification | atomic-tests: green | atomic-execution: complete | atomic-validation: complete
  last_action: Independent checks verified both partial and full pruning, stale evidence refusals and interrupted publication recovery.
  target_files: workflows/restack.md, workflows/spec-run.md, workflows/composite-validation.md, scripts/finalization_evidence.py, scripts/check-composite-run.py, scripts/check-composite-branch-model.sh, scripts/check-context-pack.py, tests/fixtures/validator-runtime/inventory-amendment.json, tests/fixtures/validator-runtime/source_guard.py, tests/fixtures/validator-runtime/source_guard_exceptions.json, tests/validator-runtime-oracle.py
  blocker: none
  branch: feat/verified-replay
  base_branch: feat/permanent-delivery
  base_commit: 93e7161fa314def61b643b3306cea229c79fc418
  commits: 5aea6afcf9338b10bf8a7006758b174780fff576, 01cc58ff639e2300c14386c4e7850aa9375495a4, 445aa48aa9db49ff7576c90f3a9f66ce2b52f2f2, c2a966c627741224711319635f984ae238983633, 29b89464680741cc1917f1491855096028aae029, 5069b370ded767c42988625476020bb6c901fe4b, 653fdf5f5fc932dc73107b30f8514f6864044198, 224919b7e75d55df91d62e83787dc90ad6763464, 41962269c6c134c11d2ce94e01bad10628d1319a
  pr: https://github.com/AlekseiChirkov/orchestrail/pull/426
  notes: context-packet: implementer none — unavailable
         tdd: contract, integration — AC coverage 1/1
         tdd: red digest — AC-1 → replay eligibility, interrupted publication, local receipt and historical object removal
         tdd: red output — 14 missing workflow checks and four replay scenarios failed on unsupported evidence.
         context-packet: implementer successor none — no-packet
         tdd: green — 113 shell checks, nine delivery tests, 13 context checks, guard regressions, inventory and instruction lint passed.
         context-packet: validator none — unavailable
         verification: review T-06 check none — unavailable
         NEEDS WORK. Replay could miss live PRs or accept drifted bases, reject metadata-only heads, accept contradictory markers and apply state too early.
         Previous green evidence retained. Add failing coverage before repair and repeat independent review.
         tdd: test amended — companion contract pins — Preserve full context and inventory checks with reviewed replay instruction and dependency digests.
         tdd: contract, integration — additive regression
         tdd: red digest — AC-1 → reject stale replay observations and defer tracked writes
         tdd: red output — Seven replay assertions and one review-before-deltas check failed.
         tdd: green — 12 delivery tests, 114 shell, 30 guard regression and 19 inventory checks passed.
         context-packet: validator none — unavailable
         verification: review T-06 check none — unavailable
         NEEDS WORK. A verified historical metadata successor could not be recovered after pruning.
         Previous green evidence retained. Add failing coverage before repair and repeat independent review.
         tdd: contract, integration — additive regression
         tdd: red digest — AC-1 → recover reviewed metadata successors after pruning
         tdd: red output — The same binding passed before pruning and failed afterward with Unverified previous tip.
         tdd: green — Six replay tests, source guard, 30 guard regressions and 19 inventory checks passed.
         context-packet: validator none — unavailable
         verification: review T-06 check none — unavailable
         NEEDS WORK. A remote-tracking reference retained the historical merge while only its metadata successor disappeared.
         Previous green evidence retained. Add failing coverage before repair and repeat independent review.
         tdd: contract, integration — additive regression
         tdd: red digest — AC-1 → retain the original merge during metadata pruning
         tdd: red output — Unverified previous tip when only the metadata successor disappears.
         tdd: green — Both partial and full pruning passed with contradictory history refusals and guard checks.
         context-packet: validator none — unavailable
         verification: review T-06 check none — unavailable
         Full independent review passed. Independent checks verified both partial and full pruning, stale evidence refusals and interrupted publication recovery.
         Draft publication intent for feat/verified-replay at 224919b7e75d55df91d62e83787dc90ad6763464 against feat/permanent-delivery.

T-07 | Composite reference history | atomic-tests: green | atomic-execution: complete | atomic-validation: complete
  last_action: Verified first-parent continuity and both golden histories. Six example tests and 114 branch contract checks passed.
  target_files: scripts/golden_semantics.py, scripts/check-composite-run.py, scripts/README.md, docs/USAGE.md, docs/SPEC-RUN-QUICKSTART.md, docs/PIPELINE.md, .ai/principles/domain.md, tests/fixtures/validator-runtime/source_guard_exceptions.json, tests/expected/composite/spec-run/tracked/projection.json, tests/expected/composite/spec-run/tracked/review.json, tests/golden/cases/composite/reference/spec-run/tracked/case.json, tests/golden/cases/composite/reference/spec-run/tracked/history.json, tests/golden/cases/composite/reference/spec-run/tracked/state.md, tests/fixtures/validator-runtime/source_guard.py
  blocker: none
  branch: feat/composite-examples
  base_branch: feat/verified-replay
  base_commit: 41962269c6c134c11d2ce94e01bad10628d1319a
  commits: 776ec47e8e5852566e4e4bbd0c7dfc93ccf7bc83, 87150eec7ed2cf0d8ee672b96afc432cb28d3dc3, 7135fafdf9eee264a5655cc08845d1276c36f834, 40c84aa9423b32a1653300b3d2bab35898db430f, ef0e75734bd598ae9a59a758fe952294c5d3f2b7, cb67a0adb13359edd1637dfd251fdcf615c0a017
  pr: https://github.com/AlekseiChirkov/orchestrail/pull/427
  notes: context-packet: implementer none — unavailable
         tdd: contract, integration — AC coverage 1/1
         tdd: red digest — AC-1 → tracked sibling bases, reviewed reference histories, merge proof and guidance
         tdd: red output — Four CompositeExamples tests produced 12 failures for tracked ancestry, invalid history, missing projections and guides.
         context-packet: implementer successor none — no-packet
         tdd: green — 50 composite tests, 114 contract and 63 guard and inventory tests passed. Both offline golden comparisons matched.
         context-packet: validator none — unavailable
         verification: review T-07 check none — unavailable
         NEEDS WORK. A permanent leaf predecessor reachable only through the second parent passed golden checks.
         Previous green evidence retained. Add failing coverage before repair and repeat independent review.
         tdd: contract, integration — additive regression
         tdd: red digest — AC-1 → cover permanent first-parent continuity and replay limits
         tdd: red output — Second-parent and omitted commit cases passed incorrectly and quickstart lacked local publication warning.
         tdd: green — Six example tests, both golden comparisons, 114 branch and 63 guard and inventory checks passed.
         context-packet: validator none — unavailable
         tdd: test amended — golden semantics pins — bind existing fixtures to the reviewed first-parent checks.
         verification: review T-07 check none — unavailable
         Full independent review passed. Verified first-parent continuity and both golden histories. Six example tests and 114 branch contract checks passed.
         Draft publication intent for feat/composite-examples at 40c84aa9423b32a1653300b3d2bab35898db430f against feat/verified-replay.

T-08-fix-cleanup-contract | Cleanup contract compatibility | atomic-tests: green | atomic-execution: complete | atomic-validation: complete
  last_action: All 28 safety checks and the independent compatibility test passed, including missing authorization and unchanged lease enforcement.
  target_files: scripts/check-finalization-safety.py, scripts/check-composite-run.py
  blocker: none
  branch: fix/cleanup-contract
  base_branch: feat/composite-examples
  base_commit: cb67a0adb13359edd1637dfd251fdcf615c0a017
  commits: 0e079d43c24e941bc9c4ba1a398aa2e27db86f9b, 0fa2f0ce446f4d1b38f0f9e6fbe65ffbc42e9c2a, fa260cba5a3eed62c4e4a4a9232c90361ed208f2
  pr: https://github.com/AlekseiChirkov/orchestrail/pull/428
  notes: context-packet: implementer none — unavailable
         tdd: contract, integration — AC coverage 1/1
         tdd: red digest — AC-1 → cleanup compatibility with the real Finalization safety suite
         tdd: red output — The installed handler differed from the obsolete no-exception stub in SafetyChecks.
         context-packet: implementer successor none — no-packet
         tdd: green — Both focused checks and all 28 Finalization safety tests passed.
         context-packet: validator none — unavailable
         tdd: test amended — test_generic_verifier_interfaces_are_preserved — verify installed handler, lease identity and missing proof refusal.
         verification: review T-08-fix-cleanup-contract check none — unavailable
         Full independent review passed. All 28 safety checks and the independent compatibility test passed, including missing authorization and unchanged lease enforcement.
         Draft publication intent for fix/cleanup-contract at 0fa2f0ce446f4d1b38f0f9e6fbe65ffbc42e9c2a against feat/composite-examples.

## Execution Report

- T-01: reviewed — Permanent stack order. Resolve membership and inherited dependencies. Project stable order and diagnose cycles. Persist selection and protect state fields. Compare legacy selection and fallback fixtures.
- T-02: reviewed — Child journal recovery. Validate the complete journal schema. Reconcile attempts with sanitized Git reads. Expose read-only helper commands and action table. Exercise every crash window and manual fallback.
- T-03: reviewed — Verified child cleanup. Implement exact local deletion proof. Verify denial cases and independent cleanup paths. Align enforcement vocabulary and companion pins. Run hook and inventory regressions.
- T-04: reviewed — Sequential integration. Wire worker receipts and tracked commits. Integrate reviewed children and rerun merged commands. Reconcile stopped independent reviews and siblings. Publish only the verified unit.
- T-05: reviewed — Permanent delivery evidence. Use permanent candidates across readiness and cleanup. Verify original first-parent and metadata history. Map enabled testing obligations to candidate membership. Check missing refs and stale evidence.
- T-06: reviewed — Replay generation verification. Preflight replay eligibility and retain historical evidence. Verify active generation bindings and leased publication. Exercise interrupted publication and post-merge recovery.
- T-07: reviewed — Composite reference history. Check permanent ancestry and intervening task commits. Rebuild and compare reference fixtures for both models. Document verified sequential operations and recovery. Audit affected source guard dependencies.

- T-08-fix-cleanup-contract: reviewed — Verified the deletion interface and missing journal refusal. The selection checkpoint retains the short lookup key T-08 required by the paired writer.

All seven original assignments were reviewed. No deferred rows or outstanding proposals. Preserve the earlier failure and repair evidence in each progress block.

## Contract Check
contract-format: exact

### Invariants
| Invariant | Status |
|---|---|
| Ordered units have one permanent owner per leaf and retain explicit internal dependencies. | PASS: Dependency projection and cycle fallback |
| The task-bound journal ties each temporary ref to one attempt, expected tip, merge parents, tree and checked outcome. | PASS: Strict schema, current tip, parent and tree tests |
| The review binds the active child set, base and selected paths to a verified combined tip with metadata-only successors. | PASS: Verified subject and stale input refusals |
| Each permanent candidate binds a first-parent range and active member set to one canonical pull request. | PASS: Deleted refs and three-PR continuity tests |

### Acceptance Criteria
| Criterion | Status |
|---|---|
| AC-02 (REQ-03, REQ-35, REQ-45) [H][C] Given a fixture composite with children A and B `accepted` (commands `cmdA`, `cmdB`) and C `merged` (command `cmdC`), plus D with `n-a`, when `post-merge-commands --child C` runs, then it returns `cmdA`, `cmdB`, `cmdC` in row order and no entry for D; and [C] `workflows/spec-run.md` contains "A failing post-merge check keeps the merge commit, sets the attempt `check-failed`, writes the failing command and child to the composite `blocker:` and stops the run." and "On resume with `blocker: none`, rerun the post-merge commands on the composite tip; when every command exits 0, record `checks-passed` with the checked tip and tree before recording acceptance; otherwise stop again." Given a failed original merge tree and a passing owner-repaired descendant, the recorded `merge.tree` remains the original, `checked_tip` and `checked_tree` name the repaired version, and the C-4 verifier allows the deletion only with both sets of evidence consistent. Given a zero-exit command that modifies or stages a tracked file, the run stops without `checks-passed`, keeps those exact edits, and records the failed command. Clean owner reconciliation records the pending blocker before an owner-cleared restart. | PASS: Journal command list and repair fixtures |
| AC-04 (REQ-06, REQ-07, REQ-30, REQ-39) [H][C] Given a disposable repository driven through the C-2 command forms for one composite with two sequential children, when both integrations complete, then the composite branch starts at the previous tip, each child branch starts at the composite tip recorded as its `base_commit`, each merge commit has first parent = previous composite tip and second parent = child tip, every `test:` commit precedes its `feat:` commit in history, and `validate` accepts the journal whose child `merge.commit` values equal those merge commits; and [C] `workflows/spec-run.md` contains each C-2 command form of this spec verbatim and "Record `merge_commit:` and `merge_base:` in the child block and the merge in the composite block's `commits:`, and only then set the journal stage `accepted`." With a child tip already in composite history, the merge precheck leaves the branch in place and stops with `blocker: no-child-commit: <child id>`. | PASS: Sequential restart and tracked golden projection |
| AC-05 (REQ-08, REQ-33) [C] Given the changed files, then `rules/contract-git-publication.md` contains "Only composite branches and top-level leaf branches are pushed; child branches are never pushed." and "A composite gets one draft pull request whose base is the previous top-level stack branch." and a fenced composite PR-body example under `## Pull requests` with one stack-position line and one section per child naming its test level and `test:` commit, in which no `T-` is followed by a digit; and `workflows/spec-run.md` contains "Reuse the pull request recorded in the composite block's `pr:`." | PASS: Permanent publication wording and example |
| AC-08 (REQ-12, REQ-40) [C] Given the changed files, then `workflows/atomic-validation-close.md` contains "In a `per-composite` task, return `composite-ready: <composite id>` instead of invoking `/composite-validation`."; `workflows/spec-run.md` contains "On `composite-ready`, dispatch one fresh validation agent on the composite branch to run `/composite-validation` once for the composite tip."; and `workflows/composite-validation.md` contains "git diff --name-only <composite base_commit>..<composite tip> -- .". | PASS: Close signal, review paths and independent dispatch |
| AC-09 (REQ-13, REQ-39, REQ-42, REQ-65) [H][C] Given journals and repositories prepared at each interruption point (composite branch absent after the journal write, `branched` without branch, `dispatched` with one commit matching the journal intent past the recorded `tip`, `dispatched` with a new untracked, non-ignored file outside `.ai/` in the root worktree, `merge-intent` before the merge, `merge-intent` after the merge commit, `MERGE_HEAD` present, `merged` before checks, `checks-passed` with only the child `merge_commit:` field written, `check-failed` with its blocker not written, `accepted` with branch present, `accepted` with branch absent, composite tip advanced by a later commit matching its intent, recorded merge missing from the composite branch), when `reconcile` runs, then it returns `redo-composite-branch`, `redo-branch`, `record-tip`, `inspect-worker`, `redo-merge-precheck`, `record-merged`, `stop-merge-in-progress`, `run-post-merge-checks`, `record-accepted`, `record-failure`, `cleanup-pending`, `record-cleaned`, `record-composite-tip` and `stop-mismatch` respectively; given an interruption after a `record-tip` journal write, the new commits are in the attempt's `pending_commits` and the next record write lists them in `commits:`; given an absent journal it returns no attempts and `validate` exits 2 with `journal-missing`; a `<journal>.tmp` sibling is ignored by the verifier; the same valid journal passed with an expected path for a sibling task exits 2 `journal-invalid`; a point (a) record commit on a `validated` branch with matching intent returns `record-tip` and records the SHA only once; an unconfirmed nonmatching commit returns `stop-mismatch`. Resuming `checks-passed` completes partial matching state fields once without tests. A conflicting acceptance SHA stops. For acceptance resumed from `merge-intent` after the Git merge, applying `record-merged` advances the composite journal tip atomically. A successful check run then reconciles to `record-accepted` without `stop-mismatch`; the composite and child records contain the same merge exactly once and Git has one merge. Also, [C] `workflows/spec-run.md` contains "Write the journal stage that precedes a git operation before running that operation.", "After each commit on a child branch, record its SHA as the attempt `tip` in the journal before the next Git mutation.", "Add a record commit's SHA to `pending_commits` in the journal before the next Git mutation." and one root-action line per action of C-3 → Root actions, each naming the action. | PASS: Journal schema, intent and partial acceptance fixtures |
| AC-11 (REQ-16, REQ-68) [C][H] Given the changed `rules/contract-state-layout.md` and `workflows/spec-run.md`, then the first contains the anchored line `branch_model: per-leaf \| per-composite` and the sentence "A missing `branch_model:` reads as `per-leaf` when any block records `branch:`", and the second contains "Never change an existing `branch_model:` value." A legacy full-flow fixture with two leaf branches, the second a composite child under the legacy model, retains candidate order, open PR readiness and the integrated Finalization action plan for explicit `per-leaf` and absent `branch_model:`. Compare those outputs with the fixture's existing reader output before implementation. | PASS: Preserved LegacyReader outputs and model selection |
| AC-12 (REQ-41) [C] Given the changed `workflows/spec-run.md`, then it contains "On a child branch, commit `test:` before the implementation commit for `red` and `pinned`, make one implementation commit for `n-a`, and keep the `pre-TDD task, TDD step skipped` note for a legacy in-progress block." | PASS: Child test mode and commit instructions |
| AC-19 (REQ-12) [C] Given the changed workflows, then `workflows/spec-run.md` contains "Composite validation runs once per composite tip." and "A composite reaches `reviewed` only when every child's latest attempt is `accepted` or `cleaned` and composite validation passed on its tip.", and its `## Step 5` section is byte-identical to that section at the delivery's base commit on `main` (the commit the delivery's first branch is cut from). | PASS: Review dispatch contract |
| AC-23 (REQ-31, REQ-32) [H][G] Given a disposable registered project and a valid journal, when the hook evaluates `git update-ref -d refs/heads/<child> <tip>` for an `accepted`, merged, not-checked-out child, then it allows; each single violation of C-4 checks 1–8 (including `git branch -d` without a Finalization grant, extra flags, a symbolic ref, a wrong expected SHA, a duplicate attempt in a second journal, an unusable journal file, different merge parents, a protected branch or a checked-out branch) keeps the original ask/deny on R22/R23; the replaced default-verifier test passes; and `reconcile` returns `none` for an `accepted` attempt whose `cleanup.failure` is set; and [C] `workflows/spec-run.md` contains "Set the attempt `cleaned` when the child ref no longer exists after the deletion, also after an owner-approved ask; otherwise keep the branch and record the reason once." In a textual-only harness without owner approval, the ref stays present, `owner-approval-unavailable` is recorded and no deletion command runs. | PASS: Hook refusal cases and all 28 safety checks |
| AC-24 (REQ-34) [C] Given the changed `workflows/restack.md`, then it contains "In a `per-composite` task, skip child blocks; collect only composite blocks and top-level leaf blocks with `branch:`.", the note text `restack <date>: merge history linearized; child commit and merge hashes superseded`, and "Report that the composite's merge commits were linearized." [H] With an owner conflict-resolution merge containing content absent from both parents, or `rebase.rebaseMerges` or `rebase.forkPoint` enabled, restack's preflight reports the offending merge or setting, leaving refs and the replay journal byte-identical. | PASS: Replay instructions and three-SHA marker |
| AC-25 (REQ-36) [H] Given two child branches that conflict textually, when the C-2 merge, abort and journal update are applied, then the composite tip equals `merge.expected_target`, no `MERGE_HEAD` exists, the child branch tip is unchanged, and `validate` accepts the journal with stage `conflict` and the conflicting path; and [C] `workflows/spec-run.md` contains `blocker: conflict: <child id>: <first conflicting path>`, "After a merge conflict, run `git merge --abort`, keep the child branch and stop the run." and the C-2 `Integrate` and `Abort conflict` forms verbatim. | PASS: Conflict interruption and merge abort recovery |
| AC-26 (REQ-37) [H][C] Given a journal written after a promotion (a composite object whose `branch`, `base_branch`, `base_commit` equal the promoted leaf's and whose `tip` is its tip), `validate` accepts it and `reconcile` returns no `stop-mismatch`; and [C] `workflows/spec-run.md` contains "A leaf promoted to a composite keeps its `branch:`, `base_branch:`, `base_commit:` and `commits:` as the composite block's fields, and its children start from its current tip." and "Write the composite to the journal before its first child starts." | PASS: Promotion, absent ref and journal recovery |
| AC-27 (REQ-43) [C] Given the changed `rules/contract-git-commits.md`, then `## Commits` contains "Commit pending tracked task records as `chore: update task records` on the child branch before switching to its composite branch, and write no tracked task record until the merge commit exists.", "Commit them on the composite branch after recording an accepted integration and before cutting the next child branch or dispatching composite validation.", "Commit them on the composite branch after applying the composite validation deltas." and "The switch that cuts the next stack branch makes no record commit." | PASS: Four tracked record checkpoints |
| AC-28 (REQ-44) [C] Given the changed `workflows/spec-run.md`, then it contains the REQ-44 stop message verbatim before any branch creation step. | PASS: Membership refusal and projection cycle cases |
| AC-29 (REQ-46) [C] Given the changed files, then `workflows/atomic-execution-tests.md` contains "Report the exact command that observed the `red` or `pinned` result." and `workflows/spec-run.md` contains `tdd: command — <command>`. | PASS: Recorded test command contract |
| AC-30 (REQ-47) [H] Given a journal where every attempt is `cleaned`, `reconcile` returns `none` for all; and [C] Step 8 of `workflows/spec-run.md` contains "Delete the composite journal after the Step 8 report when Execution is complete and every attempt is `cleaned`, after a record write that empties every `pending_commits` list." | PASS: Cleanup outcome and journal retirement checks |
| AC-32 (REQ-50, REQ-51) [H][C] Given a journal whose child attempt is `failed` and a repository that matches it, `reconcile` returns `none`; given the same journal with one owner repair commit on the child branch, a cleared blocker and matching recovery evidence, `reconcile` returns `record-tip` and, after the tip is recorded, `none`; and [C] `workflows/spec-run.md` contains `blocker: <blocked_reason>: <one-line detail>`, "Restart a `failed` or `blocked` attempt only after the owner has set `blocker:` to `none`." and the resume rows for `needs-work`, `tests-failed`, `blocker` and `uncommitted-work` of the DM-3 resume table. | PASS: Failed child and blocked worker recovery |
| AC-34 (REQ-16, REQ-51, REQ-43) [C][H] Given the changed `workflows/spec-run.md`, then it contains "Run a composite's children one at a time in the stack order.", "Stop the run when a child's atomic validation returns NEEDS WORK, its `/atomic-execution-tests` reports `atomic-tests: failed`, or the child is blocked." and the four sentences of AC-27, and "The next stack branch starts from the composite tip that is pushed." [H] A plan with two ordinary composite children and an external prerequisite follows the projected topological order, preserving the Execution Strategy tie order. A leaf order `A1 → X → A2` with A1/A2 children of A yields `unsupported-stack-order` and selects `per-leaf` for a fresh run. The same projection cycle on a recorded `per-composite` stops without ref or journal writes. | PASS: Graph fallback, record commits and unchanged Step 5 |
| AC-36 (REQ-53) [C] Given the changed `workflows/spec-run.md`, then, in a passage conditioned on spec 014's `packet` command, it contains `--role implementer`, `--role validator`, `--base-commit` and "When `packet` exits non-zero, dispatch without a packet." | PASS: Role-specific packet arguments and unavailable fallback |
| AC-37 (REQ-54) [C] Given the changed `workflows/spec-run.md`, then it contains "Only when the repair policy is active, run the repair loop on a child's NEEDS WORK; never repair a `merged`, `accepted` or `cleaned` attempt; an accepted repair sets the attempt `validated`." and "Without the repair policy, NEEDS WORK stops the run." | PASS: Conditional repair fields |
| AC-47 (REQ-64) [H][C] Given a journal whose attempt is `conflict`, a composite block `blocker: none` committed by the owner on the composite branch, and a child branch with one owner commit that merges the composite tip, when `reconcile` runs with the relevant owner-cleared blocker and explicit recovery evidence, then it returns `record-tip`. After the child tip is recorded, the next call returns `record-composite-tip`. After the composite tip is recorded, the next call returns `none`; [C] `workflows/spec-run.md` contains "When the owner has cleared `blocker:` after a merge conflict, set the attempt `dispatched`, run atomic validation again on the current child tip, then merge again." | PASS: Verified conflict clearance and incorporation |
| AC-48 (REQ-43) [H] Given a disposable repository that tracks `.ai/` with a task `state.md`, when two children are driven through the C-2 forms and the REQ-43 record points (child records committed before each switch, composite records committed after each accepted integration), then no `git switch` or `git merge` is refused or conflicts, each merge changes `state.md` on one side only, and the final `state.md` lists each child's commits including its record commit and its `merge_commit:`; and given a merge conflict stop instead, the stop's `blocker:` is committed (point (d)), `git status --porcelain` is empty after the stop, and a switch to the child branch succeeds; and when the owner then commits the cleared `blocker:` on the composite branch and merges the composite tip into the child branch, the REQ-64 second merge succeeds without a conflict in `state.md`; and after a REQ-51 stop and a resume, the point (d) record commit's SHA is listed in the child block's `commits:` and the attempt's `pending_commits` is empty. Given an interruption after a tracked state delta but before its record commit, resume reports dirty paths and the journal checkpoint without changing them. After the owner restores the proven checkpoint or explicitly attests the exact metadata-only SHA and paths, resume records the intended data once. An unrelated dirty tracked file stops even alongside a task record. | PASS: Tracked sibling history with record interruption |
| AC-49 (REQ-66) [H][C] Given a `per-composite` task whose composite block records `branch:` and whose journal is absent, then `validate` exits 2 with `journal-missing`; and [C] `workflows/spec-run.md` contains the REQ-66 stop message verbatim and "Without a journal and with no composite started, or after Execution is complete, continue and delete no branch." | PASS: Missing journal refusal |
| AC-50 (REQ-67) [C] Given the changed workflows, then `workflows/spec-run.md` contains "A fix sibling runs as the next child; composite validation then runs again on the new composite tip." | PASS: Integration fix sibling routing |
| AC-51 (REQ-08, REQ-34, REQ-68) [H][C] Given a single repository with one top-level leaf and one reviewed composite with two accepted children, when Step 7 and the shared evidence reader resolve delivery, then the composite and leaf are the only candidates in stack order and only their canonical URLs can be promoted. Using the same state and Git history, the reader returns the same candidates when both child refs are absent, or when one child ref remains after cleanup failed. The composite's recorded first-parent list includes both merge commits and its test/implementation commits remain in child records. A correct PR base name paired with an unrelated branch-point SHA or with an older on-chain SHA that omits a reviewed predecessor product commit fails pre-review. If the only later predecessor commit is verified task metadata in `delivery_heads`, the captured base passes. A missing merge in the active composite list, a wrong second parent, a changed PR base/head or a temporary child in `delivery_heads` prevents ready promotion and Finalization cleanup planning. With authorized post-merge evidence, candidate cleanup contains permanent branches only. Given a squash-merged predecessor with matching canonical merged evidence and an OPEN composite PR retargeted to the integration branch after verified restack, pre-review checks the replayed first-parent chain, skips promoting the earlier merged unit and permits only the verified OPEN one once fresh composite and task verification exists. An old Validation verdict, unrelated product commit, mixed supersession record or bad merged receipt blocks promotion. Given completed local replay with the original composite journal absent and an already-ready remote PR, `/restack` refuses to push or retarget before current verification. Resumed `/spec-run` with owner confirmation reads historical child records, writes the separate replay receipts, and leaves completed phase records unchanged. Resumed `/restack --allow-pr` then publishes only the verified pending generation with the prior ready state when the verified base already matches the ready PR. Declined confirmation, failed review, or receipt tied to another base/tip leaves the old ready head and base intact. With a different planned base and any ready PR in the batch requiring retarget, `ready-pr-base-change` stops before any remote mutation. With a draft in the same case, interrupt after push and before retarget. The PR stays draft, and a retry with the remote ref already at the verified tip completes the retarget once without another push. A local-only replay that has completed and cleared its journal returns `replay-publication-not-authorized` if asked to publish using its local receipt alone, preserving remote heads and bases. Post-merge Finalization can verify the new integrated generation even after the historical merge objects disappear. An unfinished composite cannot be replayed. Given a remotely created matching draft whose URL was not recorded, resumption records that URL and opens no duplicate PR. | PASS: Three-PR chain, first parents, merged prefix and replay fixtures |
| AC-52 (REQ-12, REQ-13) [H] A tracked product path under `.ai/` and a net-reverted active target both enter review. Interrupt after child close and during a stopped composite check. Verify receipt reuse, no duplicate merge or child dispatch, and refusal on conflicting postimages on both checkpoint routes. | PASS: Real controller fallback and stopped review recovery |
| AC-53 (REQ-34, REQ-68) [H] After replay with a different base and deleted child refs, only the new binding passes pre-review and Finalization. Substitution of historical evidence or changed membership fails before cleanup. After local-only journal removal, recover from the marker and record a fresh local binding without remote writes. Refuse a mismatched marker. | PASS: Full and partial pruning, stale generation and local replay checks |
| AC-54 (REQ-68) [H] With testing enabled two hidden children share one PR position. Missing or duplicate members and stale prefix proof block publication. Disabled testing and legacy candidate selection remain unchanged. | PASS: Candidate membership and testing prefix checks |

### Off-limits
| Constraint | Status |
|---|---|
| No temporary publication or automatic migration of existing branches. | PASS: Legacy and permanent publication fixtures |
| No weakening of Git safety, test inventory, replay authorization or deployment evidence. | PASS: Guard, inventory and Finalization suites |

### Check Findings
Initial sandbox run failed four process cleanup checks because ps was unavailable. The unrestricted rerun passed. An additional isolated context fixture selected system Python 3.9.6, below its required 3.11. Direct checks passed with Python 3.13.18. Initial staging on cb67a0ad failed one obsolete identity expectation. The corrected suite passed on the reviewed tip. Both staged providers match 82 rule and 42 workflow sources each.
verification: review task contract none — unavailable

## Code Review
### Findings
1. Finalization interface check still expects the obsolete deletion stub
    Severity: important. Staging at cb67a0ad exited 1 after the full validator passed. SafetyChecks.test_generic_verifier_interfaces_are_preserved at scripts/check-finalization-safety.py line 240 rejected the approved verifier.
### Summary
Resolved by T-08-fix-cleanup-contract. Verified both default interfaces and missing authority refusals. Final review found no unresolved critical, important or optional issues.
verification: review task review none — unavailable

## Issue List
### Approved
1. Finalization interface check still expects the obsolete deletion stub
    Reason: Verify the authorized exception and retain refusal coverage in the mandatory suite.
### Deferred
(none)

## Fix-Tasks
fixes-created: complete
fixes-count: 1
Created: T-08-fix-cleanup-contract

### Fix Classification
| Issue | Severity | Gate 1 | Gate 2 | Gate 3 | Gate 4 | Grouping | Branch |
|---|---|---|---|---|---|---|---|
| #1 Finalization interface check still expects the obsolete deletion stub | important | pass | pass | pass | pass | shared | T-08-fix-cleanup-contract |

## Deferred
(none)

## Final Verification
Combined checks passed after the compatibility repair. Default worker selection was preliminary. Staging did not install any live artifacts.
verification-record: {"observed_at":"2026-12-21T12:08:20+00:00","provenance":"Direct parent verification after independent review of every leaf. Native excerpts, full logs retained outside the checkout.","coverage":"macOS arm64, Python 3.13.18. Isolated staging ran the complete validator and all three Finalization suites. 932 passed, two local private pattern skips. 53 composite tests and 114 shell assertions passed. Both offline golden histories checked. ShellCheck unavailable. No paid run.","source_tips":{".":"fa260cba5a3eed62c4e4a4a9232c90361ed208f2"},"commands":[{"argv":["python3","-IB","scripts/check-composite-run.py"],"exit_code":0,"stdout":"","stderr":"ject_reversed_prerequisite) ... ok\ntest_started_units_keep_recorded_predecessor_over_rank (__main__.StackOrder.test_started_units_keep_recorded_predecessor_over_rank) ... ok\ntest_started_units_reject_reversed_prerequisite (__main__.StackOrder.test_started_units_reject_reversed_prerequisite) ... ok\n\n----------------------------------------------------------------------\nRan 53 tests in 130.612s\n\nOK\n"},{"argv":["bash","scripts/check-composite-branch-model.sh"],"exit_code":0,"stdout":"task_validation\nPASS permanent_replay\nPASS historical_child_notes\nPASS replay_report\nPASS rebase.rebaseMerges\nPASS rebase.forkPoint\nPASS replay-verification-required\nPASS replay-publication-not-authorized\nPASS ready-pr-base-change\nPASS publication_stage\nPASS push-intent\nPASS integration_binding\nPASS separate_replay_receipt\nPASS local_review\nPASS historical_review\nPASS review_before_tracked_deltas\n","stderr":""},{"argv":["python3","-I","scripts/lint-instructions.py"],"exit_code":0,"stdout":"info reserved-names-absent claude\ninfo reserved-names-absent codex\n","stderr":""},{"argv":["bash","scripts/measure-context.sh","check","--root","/Users/alekseichirkov/Documents/Pet-Projects/orchestrail","--format","json"],"exit_code":0,"stdout":"oad\":\"on-demand\",\"path\":\"rules/protocol-finalization-conduct.md\",\"words\":104},{\"load\":\"on-demand\",\"path\":\"rules/protocol-orchestration-escalation.md\",\"words\":482},{\"load\":\"on-demand\",\"path\":\"rules/protocol-quick-flow-gate.md\",\"words\":316},{\"load\":\"on-demand\",\"path\":\"rules/protocol-subtask-classifier.md\",\"words\":579}],\"schema_version\":1,\"source_revision\":\"fa260cba5a3eed62c4e4a4a9232c90361ed208f2\"}\n","stderr":"root: /Users/alekseichirkov/Documents/Pet-Projects/orchestrail\n"},{"argv":["python3","tests/workflow-instructions.py"],"exit_code":0,"stdout":"","stderr":""},{"argv":["python3","-I","scripts/decomposition.py","verify","--task",".ai/tasks/todo/024-composite-branch-model"],"exit_code":0,"stdout":"\"AC-02\",\"AC-04\",\"AC-05\",\"AC-08\",\"AC-09\",\"AC-11\",\"AC-12\",\"AC-19\",\"AC-23\",\"AC-24\",\"AC-25\",\"AC-26\",\"AC-27\",\"AC-28\",\"AC-29\",\"AC-30\",\"AC-32\",\"AC-34\",\"AC-36\",\"AC-37\",\"AC-47\",\"AC-48\",\"AC-49\",\"AC-50\",\"AC-51\",\"AC-52\",\"AC-53\",\"AC-54\"],\"notes\":[],\"scope\":\"whole\",\"source\":\"spec-ids\"},\"kind\":\"decomposition_verification\",\"schema_version\":1,\"status\":\"pass\",\"subtasks\":{\"composites\":0,\"leaves\":8},\"violations\":[]}\n","stderr":""},{"argv":["bash","-c","for f in scripts/*.sh hooks/*.sh tests/*.sh; do bash -n \"$f\" || exit 1; done; command -v shellcheck >/dev/null && shellcheck -S warning scripts/*.sh hooks/*.sh tests/*.sh || true"],"exit_code":0,"stdout":"","stderr":""},{"argv":["bash","scripts/sync.sh","--from","/Users/alekseichirkov/Documents/Pet-Projects/orchestrail","--stage","/private/tmp/composite24.vrlJeW1Q/stage2"],"exit_code":0,"stdout":"=== Contract Validation ===\n  Passed: 932\n  Failed: 0\n  Skipped: 2\n\nAll required contracts valid.\nInstruction check: passed\ncre","stderr":"s_legacy_absent_and_canonical_finalization_states) ... ok\ntest_task_validator_rejects_invalid_or_duplicate_finalization_states (__main__.InstructionContracts.test_task_validator_rejects_invalid_or_duplicate_finalization_states) ... ok\n\n----------------------------------------------------------------------\nRan 101 tests in 697.258s\n\nOK\nroot: /Users/alekseichirkov/Documents/Pet-Projects/orchestrail\n"}]}

## Spec Sync
sync: complete
synced_at: 2026-12-21T12:08:20+00:00
deltas: 0 (implemented-differently: 0, not-implemented: 0, implemented-beyond: 0)
spec: .ai/specs/024-composite-branch-model.md
All 33 requirements and 28 active criteria reconciled. Compatibility assertions follow the approved verifier. No parallel scheduling or change to base merge authority.

## Solution Design

### Variants
→ archived to state-archive.md

### Decision
Use one shared permanent-unit projection and a read-only journal helper. Check deletion independently in the hook and keep equivalent manual recovery.

### Scope
#### In
Sequential single-repository composites, original and replayed evidence and compatibility.
#### Out
Parallel execution and automatic migration.

### Rejected
→ archived to state-archive.md

### Autonomous Decision
In simplicity, reversibility, fit, testability and blast radius order, shared projection scores 4/5/5/5/4 versus duplicated readers 3/4/3/3/3. Existing Git and workflow owners suffice. No additional state service or operation executor is needed.

### Off-limits
- No temporary publication or automatic migration of existing branches.
- No weakening of Git safety, test inventory, replay authorization or deployment evidence.

### Invariants
- Ordered units have one permanent owner per leaf and retain explicit internal dependencies.
- The task-bound journal ties each temporary ref to one attempt, expected tip, merge parents, tree and checked outcome.
- The review binds the active child set, base and selected paths to a verified combined tip with metadata-only successors.
- Each permanent candidate binds a first-parent range and active member set to one canonical pull request.

### Acceptance Criteria
- AC-02 (REQ-03, REQ-35, REQ-45) [H][C] Given a fixture composite with children A and B `accepted` (commands `cmdA`, `cmdB`) and C `merged` (command `cmdC`), plus D with `n-a`, when `post-merge-commands --child C` runs, then it returns `cmdA`, `cmdB`, `cmdC` in row order and no entry for D; and [C] `workflows/spec-run.md` contains "A failing post-merge check keeps the merge commit, sets the attempt `check-failed`, writes the failing command and child to the composite `blocker:` and stops the run." and "On resume with `blocker: none`, rerun the post-merge commands on the composite tip; when every command exits 0, record `checks-passed` with the checked tip and tree before recording acceptance; otherwise stop again." Given a failed original merge tree and a passing owner-repaired descendant, the recorded `merge.tree` remains the original, `checked_tip` and `checked_tree` name the repaired version, and the C-4 verifier allows the deletion only with both sets of evidence consistent. Given a zero-exit command that modifies or stages a tracked file, the run stops without `checks-passed`, keeps those exact edits, and records the failed command. Clean owner reconciliation records the pending blocker before an owner-cleared restart.
- AC-04 (REQ-06, REQ-07, REQ-30, REQ-39) [H][C] Given a disposable repository driven through the C-2 command forms for one composite with two sequential children, when both integrations complete, then the composite branch starts at the previous tip, each child branch starts at the composite tip recorded as its `base_commit`, each merge commit has first parent = previous composite tip and second parent = child tip, every `test:` commit precedes its `feat:` commit in history, and `validate` accepts the journal whose child `merge.commit` values equal those merge commits; and [C] `workflows/spec-run.md` contains each C-2 command form of this spec verbatim and "Record `merge_commit:` and `merge_base:` in the child block and the merge in the composite block's `commits:`, and only then set the journal stage `accepted`." With a child tip already in composite history, the merge precheck leaves the branch in place and stops with `blocker: no-child-commit: <child id>`.
- AC-05 (REQ-08, REQ-33) [C] Given the changed files, then `rules/contract-git-publication.md` contains "Only composite branches and top-level leaf branches are pushed; child branches are never pushed." and "A composite gets one draft pull request whose base is the previous top-level stack branch." and a fenced composite PR-body example under `## Pull requests` with one stack-position line and one section per child naming its test level and `test:` commit, in which no `T-` is followed by a digit; and `workflows/spec-run.md` contains "Reuse the pull request recorded in the composite block's `pr:`."
- AC-08 (REQ-12, REQ-40) [C] Given the changed files, then `workflows/atomic-validation-close.md` contains "In a `per-composite` task, return `composite-ready: <composite id>` instead of invoking `/composite-validation`."; `workflows/spec-run.md` contains "On `composite-ready`, dispatch one fresh validation agent on the composite branch to run `/composite-validation` once for the composite tip."; and `workflows/composite-validation.md` contains "git diff --name-only <composite base_commit>..<composite tip> -- .".
- AC-09 (REQ-13, REQ-39, REQ-42, REQ-65) [H][C] Given journals and repositories prepared at each interruption point (composite branch absent after the journal write, `branched` without branch, `dispatched` with one commit matching the journal intent past the recorded `tip`, `dispatched` with a new untracked, non-ignored file outside `.ai/` in the root worktree, `merge-intent` before the merge, `merge-intent` after the merge commit, `MERGE_HEAD` present, `merged` before checks, `checks-passed` with only the child `merge_commit:` field written, `check-failed` with its blocker not written, `accepted` with branch present, `accepted` with branch absent, composite tip advanced by a later commit matching its intent, recorded merge missing from the composite branch), when `reconcile` runs, then it returns `redo-composite-branch`, `redo-branch`, `record-tip`, `inspect-worker`, `redo-merge-precheck`, `record-merged`, `stop-merge-in-progress`, `run-post-merge-checks`, `record-accepted`, `record-failure`, `cleanup-pending`, `record-cleaned`, `record-composite-tip` and `stop-mismatch` respectively; given an interruption after a `record-tip` journal write, the new commits are in the attempt's `pending_commits` and the next record write lists them in `commits:`; given an absent journal it returns no attempts and `validate` exits 2 with `journal-missing`; a `<journal>.tmp` sibling is ignored by the verifier; the same valid journal passed with an expected path for a sibling task exits 2 `journal-invalid`; a point (a) record commit on a `validated` branch with matching intent returns `record-tip` and records the SHA only once; an unconfirmed nonmatching commit returns `stop-mismatch`. Resuming `checks-passed` completes partial matching state fields once without tests. A conflicting acceptance SHA stops. For acceptance resumed from `merge-intent` after the Git merge, applying `record-merged` advances the composite journal tip atomically. A successful check run then reconciles to `record-accepted` without `stop-mismatch`; the composite and child records contain the same merge exactly once and Git has one merge. Also, [C] `workflows/spec-run.md` contains "Write the journal stage that precedes a git operation before running that operation.", "After each commit on a child branch, record its SHA as the attempt `tip` in the journal before the next Git mutation.", "Add a record commit's SHA to `pending_commits` in the journal before the next Git mutation." and one root-action line per action of C-3 → Root actions, each naming the action.
- AC-11 (REQ-16, REQ-68) [C][H] Given the changed `rules/contract-state-layout.md` and `workflows/spec-run.md`, then the first contains the anchored line `branch_model: per-leaf | per-composite` and the sentence "A missing `branch_model:` reads as `per-leaf` when any block records `branch:`", and the second contains "Never change an existing `branch_model:` value." A legacy full-flow fixture with two leaf branches, the second a composite child under the legacy model, retains candidate order, open PR readiness and the integrated Finalization action plan for explicit `per-leaf` and absent `branch_model:`. Compare those outputs with the fixture's existing reader output before implementation.
- AC-12 (REQ-41) [C] Given the changed `workflows/spec-run.md`, then it contains "On a child branch, commit `test:` before the implementation commit for `red` and `pinned`, make one implementation commit for `n-a`, and keep the `pre-TDD task, TDD step skipped` note for a legacy in-progress block."
- AC-19 (REQ-12) [C] Given the changed workflows, then `workflows/spec-run.md` contains "Composite validation runs once per composite tip." and "A composite reaches `reviewed` only when every child's latest attempt is `accepted` or `cleaned` and composite validation passed on its tip.", and its `## Step 5` section is byte-identical to that section at the delivery's base commit on `main` (the commit the delivery's first branch is cut from).
- AC-23 (REQ-31, REQ-32) [H][G] Given a disposable registered project and a valid journal, when the hook evaluates `git update-ref -d refs/heads/<child> <tip>` for an `accepted`, merged, not-checked-out child, then it allows; each single violation of C-4 checks 1–8 (including `git branch -d` without a Finalization grant, extra flags, a symbolic ref, a wrong expected SHA, a duplicate attempt in a second journal, an unusable journal file, different merge parents, a protected branch or a checked-out branch) keeps the original ask/deny on R22/R23; the replaced default-verifier test passes; and `reconcile` returns `none` for an `accepted` attempt whose `cleanup.failure` is set; and [C] `workflows/spec-run.md` contains "Set the attempt `cleaned` when the child ref no longer exists after the deletion, also after an owner-approved ask; otherwise keep the branch and record the reason once." In a textual-only harness without owner approval, the ref stays present, `owner-approval-unavailable` is recorded and no deletion command runs.
- AC-24 (REQ-34) [C] Given the changed `workflows/restack.md`, then it contains "In a `per-composite` task, skip child blocks; collect only composite blocks and top-level leaf blocks with `branch:`.", the note text `restack <date>: merge history linearized; child commit and merge hashes superseded`, and "Report that the composite's merge commits were linearized." [H] With an owner conflict-resolution merge containing content absent from both parents, or `rebase.rebaseMerges` or `rebase.forkPoint` enabled, restack's preflight reports the offending merge or setting, leaving refs and the replay journal byte-identical.
- AC-25 (REQ-36) [H] Given two child branches that conflict textually, when the C-2 merge, abort and journal update are applied, then the composite tip equals `merge.expected_target`, no `MERGE_HEAD` exists, the child branch tip is unchanged, and `validate` accepts the journal with stage `conflict` and the conflicting path; and [C] `workflows/spec-run.md` contains `blocker: conflict: <child id>: <first conflicting path>`, "After a merge conflict, run `git merge --abort`, keep the child branch and stop the run." and the C-2 `Integrate` and `Abort conflict` forms verbatim.
- AC-26 (REQ-37) [H][C] Given a journal written after a promotion (a composite object whose `branch`, `base_branch`, `base_commit` equal the promoted leaf's and whose `tip` is its tip), `validate` accepts it and `reconcile` returns no `stop-mismatch`; and [C] `workflows/spec-run.md` contains "A leaf promoted to a composite keeps its `branch:`, `base_branch:`, `base_commit:` and `commits:` as the composite block's fields, and its children start from its current tip." and "Write the composite to the journal before its first child starts."
- AC-27 (REQ-43) [C] Given the changed `rules/contract-git-commits.md`, then `## Commits` contains "Commit pending tracked task records as `chore: update task records` on the child branch before switching to its composite branch, and write no tracked task record until the merge commit exists.", "Commit them on the composite branch after recording an accepted integration and before cutting the next child branch or dispatching composite validation.", "Commit them on the composite branch after applying the composite validation deltas." and "The switch that cuts the next stack branch makes no record commit."
- AC-28 (REQ-44) [C] Given the changed `workflows/spec-run.md`, then it contains the REQ-44 stop message verbatim before any branch creation step.
- AC-29 (REQ-46) [C] Given the changed files, then `workflows/atomic-execution-tests.md` contains "Report the exact command that observed the `red` or `pinned` result." and `workflows/spec-run.md` contains `tdd: command — <command>`.
- AC-30 (REQ-47) [H] Given a journal where every attempt is `cleaned`, `reconcile` returns `none` for all; and [C] Step 8 of `workflows/spec-run.md` contains "Delete the composite journal after the Step 8 report when Execution is complete and every attempt is `cleaned`, after a record write that empties every `pending_commits` list."
- AC-32 (REQ-50, REQ-51) [H][C] Given a journal whose child attempt is `failed` and a repository that matches it, `reconcile` returns `none`; given the same journal with one owner repair commit on the child branch, a cleared blocker and matching recovery evidence, `reconcile` returns `record-tip` and, after the tip is recorded, `none`; and [C] `workflows/spec-run.md` contains `blocker: <blocked_reason>: <one-line detail>`, "Restart a `failed` or `blocked` attempt only after the owner has set `blocker:` to `none`." and the resume rows for `needs-work`, `tests-failed`, `blocker` and `uncommitted-work` of the DM-3 resume table.
- AC-34 (REQ-16, REQ-51, REQ-43) [C][H] Given the changed `workflows/spec-run.md`, then it contains "Run a composite's children one at a time in the stack order.", "Stop the run when a child's atomic validation returns NEEDS WORK, its `/atomic-execution-tests` reports `atomic-tests: failed`, or the child is blocked." and the four sentences of AC-27, and "The next stack branch starts from the composite tip that is pushed." [H] A plan with two ordinary composite children and an external prerequisite follows the projected topological order, preserving the Execution Strategy tie order. A leaf order `A1 → X → A2` with A1/A2 children of A yields `unsupported-stack-order` and selects `per-leaf` for a fresh run. The same projection cycle on a recorded `per-composite` stops without ref or journal writes.
- AC-36 (REQ-53) [C] Given the changed `workflows/spec-run.md`, then, in a passage conditioned on spec 014's `packet` command, it contains `--role implementer`, `--role validator`, `--base-commit` and "When `packet` exits non-zero, dispatch without a packet."
- AC-37 (REQ-54) [C] Given the changed `workflows/spec-run.md`, then it contains "Only when the repair policy is active, run the repair loop on a child's NEEDS WORK; never repair a `merged`, `accepted` or `cleaned` attempt; an accepted repair sets the attempt `validated`." and "Without the repair policy, NEEDS WORK stops the run."
- AC-47 (REQ-64) [H][C] Given a journal whose attempt is `conflict`, a composite block `blocker: none` committed by the owner on the composite branch, and a child branch with one owner commit that merges the composite tip, when `reconcile` runs with the relevant owner-cleared blocker and explicit recovery evidence, then it returns `record-tip`. After the child tip is recorded, the next call returns `record-composite-tip`. After the composite tip is recorded, the next call returns `none`; [C] `workflows/spec-run.md` contains "When the owner has cleared `blocker:` after a merge conflict, set the attempt `dispatched`, run atomic validation again on the current child tip, then merge again."
- AC-48 (REQ-43) [H] Given a disposable repository that tracks `.ai/` with a task `state.md`, when two children are driven through the C-2 forms and the REQ-43 record points (child records committed before each switch, composite records committed after each accepted integration), then no `git switch` or `git merge` is refused or conflicts, each merge changes `state.md` on one side only, and the final `state.md` lists each child's commits including its record commit and its `merge_commit:`; and given a merge conflict stop instead, the stop's `blocker:` is committed (point (d)), `git status --porcelain` is empty after the stop, and a switch to the child branch succeeds; and when the owner then commits the cleared `blocker:` on the composite branch and merges the composite tip into the child branch, the REQ-64 second merge succeeds without a conflict in `state.md`; and after a REQ-51 stop and a resume, the point (d) record commit's SHA is listed in the child block's `commits:` and the attempt's `pending_commits` is empty. Given an interruption after a tracked state delta but before its record commit, resume reports dirty paths and the journal checkpoint without changing them. After the owner restores the proven checkpoint or explicitly attests the exact metadata-only SHA and paths, resume records the intended data once. An unrelated dirty tracked file stops even alongside a task record.
- AC-49 (REQ-66) [H][C] Given a `per-composite` task whose composite block records `branch:` and whose journal is absent, then `validate` exits 2 with `journal-missing`; and [C] `workflows/spec-run.md` contains the REQ-66 stop message verbatim and "Without a journal and with no composite started, or after Execution is complete, continue and delete no branch."
- AC-50 (REQ-67) [C] Given the changed workflows, then `workflows/spec-run.md` contains "A fix sibling runs as the next child; composite validation then runs again on the new composite tip."
- AC-51 (REQ-08, REQ-34, REQ-68) [H][C] Given a single repository with one top-level leaf and one reviewed composite with two accepted children, when Step 7 and the shared evidence reader resolve delivery, then the composite and leaf are the only candidates in stack order and only their canonical URLs can be promoted. Using the same state and Git history, the reader returns the same candidates when both child refs are absent, or when one child ref remains after cleanup failed. The composite's recorded first-parent list includes both merge commits and its test/implementation commits remain in child records. A correct PR base name paired with an unrelated branch-point SHA or with an older on-chain SHA that omits a reviewed predecessor product commit fails pre-review. If the only later predecessor commit is verified task metadata in `delivery_heads`, the captured base passes. A missing merge in the active composite list, a wrong second parent, a changed PR base/head or a temporary child in `delivery_heads` prevents ready promotion and Finalization cleanup planning. With authorized post-merge evidence, candidate cleanup contains permanent branches only. Given a squash-merged predecessor with matching canonical merged evidence and an OPEN composite PR retargeted to the integration branch after verified restack, pre-review checks the replayed first-parent chain, skips promoting the earlier merged unit and permits only the verified OPEN one once fresh composite and task verification exists. An old Validation verdict, unrelated product commit, mixed supersession record or bad merged receipt blocks promotion. Given completed local replay with the original composite journal absent and an already-ready remote PR, `/restack` refuses to push or retarget before current verification. Resumed `/spec-run` with owner confirmation reads historical child records, writes the separate replay receipts, and leaves completed phase records unchanged. Resumed `/restack --allow-pr` then publishes only the verified pending generation with the prior ready state when the verified base already matches the ready PR. Declined confirmation, failed review, or receipt tied to another base/tip leaves the old ready head and base intact. With a different planned base and any ready PR in the batch requiring retarget, `ready-pr-base-change` stops before any remote mutation. With a draft in the same case, interrupt after push and before retarget. The PR stays draft, and a retry with the remote ref already at the verified tip completes the retarget once without another push. A local-only replay that has completed and cleared its journal returns `replay-publication-not-authorized` if asked to publish using its local receipt alone, preserving remote heads and bases. Post-merge Finalization can verify the new integrated generation even after the historical merge objects disappear. An unfinished composite cannot be replayed. Given a remotely created matching draft whose URL was not recorded, resumption records that URL and opens no duplicate PR.
- AC-52 (REQ-12, REQ-13) [H] A tracked product path under `.ai/` and a net-reverted active target both enter review. Interrupt after child close and during a stopped composite check. Verify receipt reuse, no duplicate merge or child dispatch, and refusal on conflicting postimages on both checkpoint routes.
- AC-53 (REQ-34, REQ-68) [H] After replay with a different base and deleted child refs, only the new binding passes pre-review and Finalization. Substitution of historical evidence or changed membership fails before cleanup. After local-only journal removal, recover from the marker and record a fresh local binding without remote writes. Refuse a mismatched marker.
- AC-54 (REQ-68) [H] With testing enabled two hidden children share one PR position. Missing or duplicate members and stale prefix proof block publication. Disabled testing and legacy candidate selection remain unchanged.

## Model Selection
selection-openai: {"decisions":{"T-01":{"confidence":"preliminary","description_sha256":"d11d01ec69b44452a8367cc87b3c2f43490b7720dc12749c1d29a964ba1996c4","effort":null,"evidence":["Codex Work fresh worker capability","Fresh dispatch and followup in this session"],"kind":"session-default","model":null,"observation_date":"2026-12-21","observed_default":null,"provider":"openai","reasons":["No verified candidate with current support and requested effort","Observed permitted session route"],"route_observation":"Fresh dispatch and followup in this session","row_sha256":"f6072a5a458a026bee78b066725ec9b1acf5b831ab1af208551e0febaad08c94","status":"selected","unknowns":["verified-effort-support-unconfirmed","inherited-effort","quality-unknown","default-identity-unknown"]},"T-02":{"confidence":"preliminary","description_sha256":"3e3983d7dde51b6fc662443f89db5a4a4a5b244d425a2f0d9c15818dc7573bb0","effort":null,"evidence":["Codex Work fresh worker capability","Fresh dispatch and followup in this session"],"kind":"session-default","model":null,"observation_date":"2026-12-21","observed_default":null,"provider":"openai","reasons":["No verified candidate with current support and requested effort","Observed permitted session route"],"route_observation":"Fresh dispatch and followup in this session","row_sha256":"e7197ec232c8f458ffb741c2676db6c560fdd76b27a4493a5d744852d564ff08","status":"selected","unknowns":["verified-effort-support-unconfirmed","inherited-effort","quality-unknown","default-identity-unknown"]},"T-03":{"confidence":"preliminary","description_sha256":"a24e56fe8c647c1174b517ed50a6003edfc4158359690ce7ab2af5409d2c9801","effort":null,"evidence":["Codex Work fresh worker capability","Fresh dispatch and followup in this session"],"kind":"session-default","model":null,"observation_date":"2026-12-21","observed_default":null,"provider":"openai","reasons":["No verified candidate with current support and requested effort","Observed permitted session route"],"route_observation":"Fresh dispatch and followup in this session","row_sha256":"1875d5fe4ec1797f043e7b1a6af974b3ad25ab0bfd067fa835bad60e2d922d68","status":"selected","unknowns":["verified-effort-support-unconfirmed","inherited-effort","quality-unknown","default-identity-unknown"]},"T-04":{"confidence":"preliminary","description_sha256":"306defabc32c05b31afb4840beccaa86ae254a1bd3d9934729eeeb204d041053","effort":null,"evidence":["Codex Work fresh worker capability","Fresh dispatch and followup in this session"],"kind":"session-default","model":null,"observation_date":"2026-12-21","observed_default":null,"provider":"openai","reasons":["No verified candidate with current support and requested effort","Observed permitted session route"],"route_observation":"Fresh dispatch and followup in this session","row_sha256":"43d47fe6de3cd09fa9b4a80626c12e38bcdc3dcf4ae84a3ac82918abba1685b1","status":"selected","unknowns":["verified-effort-support-unconfirmed","inherited-effort","quality-unknown","default-identity-unknown"]},"T-05":{"confidence":"preliminary","description_sha256":"9595f7360fb1157153bddefed9099b4433996ae7bbdd358d55b864f95eaf2cc3","effort":null,"evidence":["Codex Work fresh worker capability","Fresh dispatch and followup in this session"],"kind":"session-default","model":null,"observation_date":"2026-12-21","observed_default":null,"provider":"openai","reasons":["No verified candidate with current support and requested effort","Observed permitted session route"],"route_observation":"Fresh dispatch and followup in this session","row_sha256":"38a8b3a8aeb3046d50d5838b0f896c9b3ab717fa3ca15b0403f23400247c30a9","status":"selected","unknowns":["verified-effort-support-unconfirmed","inherited-effort","quality-unknown","default-identity-unknown"]},"T-06":{"confidence":"preliminary","description_sha256":"fb54b793ba26bdd4841a404f995ec336430837eb0528603dde1dae7fa6b2bb1f","effort":null,"evidence":["Codex Work fresh worker capability","Fresh dispatch and followup in this session"],"kind":"session-default","model":null,"observation_date":"2026-12-21","observed_default":null,"provider":"openai","reasons":["No verified candidate with current support and requested effort","Observed permitted session route"],"route_observation":"Fresh dispatch and followup in this session","row_sha256":"c9d76a4751a4661e9ced01742c66d24736a3ea06c7ec1c97a3d823ef94cc9216","status":"selected","unknowns":["verified-effort-support-unconfirmed","inherited-effort","quality-unknown","default-identity-unknown"]},"T-07":{"confidence":"preliminary","description_sha256":"68289a5465e891eb31012531aeb1918c487b2fcdab6c6dae3fd979918757fcca","effort":null,"evidence":["Codex Work fresh worker capability","Fresh dispatch and followup in this session"],"kind":"session-default","model":null,"observation_date":"2026-12-21","observed_default":null,"provider":"openai","reasons":["No verified candidate with current support and requested effort","Observed permitted session route"],"route_observation":"Fresh dispatch and followup in this session","row_sha256":"aaa4646a4a67ba094e0e2909e2bf094a88b076f635780a716ec77f899dd3d930","status":"selected","unknowns":["verified-effort-support-unconfirmed","inherited-effort","quality-unknown","default-identity-unknown"]},"T-08":{"confidence":"preliminary","description_sha256":"a4e70202abcccf3acd6af4ab91f708de3b60ff9e3dc86095a061b7d09b9b8d9f","effort":null,"evidence":["Codex Work fresh worker capability","Fresh dispatch and followup in this session"],"kind":"session-default","model":null,"observation_date":"2026-12-21","observed_default":null,"provider":"openai","reasons":["No verified candidate with current support and requested effort","Observed permitted session route"],"route_observation":"Fresh dispatch and followup in this session","row_sha256":"a1627b36f5e286017187ecb80f065ad11d64c96b554008aaf22dfaf7465068e8","status":"selected","unknowns":["verified-effort-support-unconfirmed","inherited-effort","quality-unknown","default-identity-unknown"]}},"provider":"openai","selection":"complete"}
