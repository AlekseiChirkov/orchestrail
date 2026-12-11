spec_path: .ai/specs/034-codegraph-project-navigation.md
contract_version: 0.9.0
flow: full

## Phases
- discovery: complete
- execution: in-progress
- validation: not-started

## Task Analysis
→ archived to state-archive.md

### Assumptions
- Applicable source scope and external private cache placement follow the owner-confirmed specification.
- The real release matrix exercises a verified bundle for Linux and macOS, each on x64 and arm64. Provider assets for all four were observed in upstream release metadata.
- Existing user permissions remain in force for every invoked process.
- flow: full — gate: 1fail 2fail 3fail 4pass. More than three files, new worktree invariants, and changed shipped search and deployment behavior. Managed provider indexing needs no project database migration. Full route is required for this verified delivery.

## Open Questions (batch)
None.

## Decomposition
- decomposition: complete
- subtasks: T-01, T-02, T-03, T-04, T-05, T-06

## Solution Design

### Variants
→ archived to state-archive.md

### Decision
Use a private source projection, versioned official release records, and one bounded helper with scoped modules. Separate provider and caller I/O. Preserve the existing verified Git common-directory lease and use private external locks for our data. Give writing descendants a lifetime bound to lease ownership, including interrupted callers. The deployment transaction records or binds recovery-safe absolute helper provenance and exposes one canonical navigation contract to both harnesses.

### Autonomous Decision
| Variant | Simplicity | Reversibility | Codebase fit | Testability | Blast radius | Total |
| --- | --- | --- | --- | --- | --- | --- |
| Private projection | 4 | 5 | 5 | 5 | 4 | 23 |
| Native per-host confinement | 2 | 3 | 2 | 3 | 3 | 13 |

**Winner:** Private projection, with eligibility checks before each admitted source read and immutable publication of complete cache generations.
**Anti-overengineering check:** passed. The projection is needed for external storage and input confinement on both host types.
**Evidence:** Existing deployment ownership and verified-lock patterns, supported host baseline, official provider root and storage contracts, and the scoped source requirement.

### Scope
#### In
- Exact runtime verification, safe source admission, external caching, bounded graph operations, global policy, and end-to-end evidence.
#### Out
- Remote indexing, MCP or hook registration, bulk indexing, cross-root graphs, and changes to tracked consumer files.

### Rejected
→ archived to state-archive.md

### Off-limits
- Preserve existing tracked consumer project files and existing unmanaged CodeGraph data.
- Do not weaken runtime permissions, provider publication policy, or the existing writer lease and deferral rules.
- Exclude cross-root and out-of-scope source input and never include source, query or index content in telemetry.

### Invariants
- Every graph result belongs to the requested physical worktree and its verified current eligible source snapshot.
- Every managed writing process remains serialized under verified ownership through its last permitted write.
- Existing project work can proceed through direct scoped search when graph setup or evidence is unavailable.

### Acceptance Criteria
- Both staged and live harnesses bootstrapping fresh projects find the managed helper and defer provider calls until project work.
- The managed release and cache are verified, scoped to one physical root, and stay outside consumer worktrees except for existing Git writer-lease metadata.
- The helper returns the specified bounded protocol and no stale, denied or unsafe source evidence after failure.
- Paired search runs and all real platform and fresh-session traces satisfy the specification's evidence criteria.

## Model Selection
- selection: complete
- provider: openai
- catalog: /private/tmp/orchestrail-codegraph-resume-5vi3vtt9/model-config/orchestrail/model-catalog.md
- refreshed: 2026-12-11
- fallback: openai/gpt-6.2-sol, high, confirmed by the owner for this delivery.
- support observation: Current Codex worker tool model and reasoning declarations, bundled Codex 0.173.0-alpha.4.1 catalog context and shell support, and session shell and apply-patch permissions observed on 2026-12-11.
- T-01 | recommendation: openai/gpt-6.2-astra | confidence: verified | quality floor: 5 | reasoning: high (High demand and security or system invariants, currently supported) | requested: none | actual: unknown | description: sha256:2db7b8f4323478362a6ac8baf98900f6d570afc1b59ba6a461d7afd20294ea84 | row: sha256:44d27797a174c8f09bbefc4e6133d0dbe7fb011118473559c3e0a33dbcbc8c56 | evidence: Current Codex worker tool model and reasoning declarations, bundled Codex 0.173.0-alpha.4.1 catalog context and shell support, and session shell and apply-patch permissions observed on 2026-12-11. | https://artificialanalysis.ai/agents/coding-agents/comparisons/codex-vs-copilot-cli#models
- T-02 | recommendation: openai/gpt-6.2-astra | confidence: verified | quality floor: 5 | reasoning: high (High demand and security or system invariants, currently supported) | requested: none | actual: unknown | description: sha256:f2eb94e00280e86d85ec27e25094c64390dc287e1228cd50286129ebcc3fbc9e | row: sha256:5c0720be483ca28e9681710bf0147da8827214ef402d28aa018a9ae3a910d27c | evidence: Current Codex worker tool model and reasoning declarations, bundled Codex 0.173.0-alpha.4.1 catalog context and shell support, and session shell and apply-patch permissions observed on 2026-12-11. | https://artificialanalysis.ai/agents/coding-agents/comparisons/codex-vs-copilot-cli#models
- T-03 | recommendation: openai/gpt-6.2-astra | confidence: verified | quality floor: 5 | reasoning: high (High demand and security or system invariants, currently supported) | requested: none | actual: unknown | description: sha256:51059ee19325ba6c32b87f72fb36be5ba5d98267d6cd21182a50c0dd4381d752 | row: sha256:d7d7b84ad1b3873cc9ba7b66714a5e1122b07f602ec8d4b14adb7b53bdc234b3 | evidence: Current Codex worker tool model and reasoning declarations, bundled Codex 0.173.0-alpha.4.1 catalog context and shell support, and session shell and apply-patch permissions observed on 2026-12-11. | https://artificialanalysis.ai/agents/coding-agents/comparisons/codex-vs-copilot-cli#models
- T-04 | recommendation: openai/gpt-6.2-astra | confidence: verified | quality floor: 5 | reasoning: high (High demand and security or system invariants, currently supported) | requested: none | actual: unknown | description: sha256:8a257a031f235908c1f24d2f6c2c98157ed33dbdb6ebb160bdd0106506368090 | row: sha256:bcd8e182220e41bc37af77a8650869b03af3541920d57ff8148425d0406928a6 | evidence: Current Codex worker tool model and reasoning declarations, bundled Codex 0.173.0-alpha.4.1 catalog context and shell support, and session shell and apply-patch permissions observed on 2026-12-11. | https://artificialanalysis.ai/agents/coding-agents/comparisons/codex-vs-copilot-cli#models
- T-05 | recommendation: openai/gpt-6.2-astra | confidence: verified | quality floor: 5 | reasoning: high (High demand and security or system invariants, currently supported) | requested: none | actual: unknown | description: sha256:73f666015288aa37154b44206a2a3002f9a8acb907e3554bf88e38b88c8c38cc | row: sha256:d4d03f9132b33b179535b1fe5f8fa7204b90da9bf543c95b2a1f7c562d83a03f | evidence: Current Codex worker tool model and reasoning declarations, bundled Codex 0.173.0-alpha.4.1 catalog context and shell support, and session shell and apply-patch permissions observed on 2026-12-11. | https://artificialanalysis.ai/agents/coding-agents/comparisons/codex-vs-copilot-cli#models
- T-06 | recommendation: openai/gpt-6.2-sol | confidence: verified | quality floor: 3 | reasoning: high (Cross-module acceptance with independently runnable checks, currently supported) | requested: none | actual: unknown | description: sha256:ac51857fb9dff519de3fbd2084f9cfbd26964ae3fa30a437c0b0046b91efdea4 | row: sha256:74d0f5f515b7c7c70b23a86a62380ec98101072addfdbfa7cdce2ef54a377636 | evidence: Current Codex worker tool model and reasoning declarations, bundled Codex 0.173.0-alpha.4.1 catalog context and shell support, and session shell and apply-patch permissions observed on 2026-12-11. | https://artificialanalysis.ai/agents/coding-agents/comparisons/codex-vs-copilot-cli#models

## Prior verification

- The first development attempt was based on f3ea19fbde1b3f346473d7f69e58faffee349932. Its original test commit 3e331307acfd5f2a23521a5ad82744eef3906807 and implementation commit 06dd84254e7ab06ec26f8dc0986bcc05e387bae4 remain unchanged in the isolated original checkout.
- The independent release review required rework on archive verification at extraction, deadline enforcement at publication and deterministic timing fixtures. The ten existing acceptance test cases and their scope are retained. The successor run explicitly establishes new failing evidence for the repaired base.
- The owner merged the independently published archive repair in PR #294. The new delivery starts at verified main 341b25fe739bd227446ba6cb04fd19b997cba303. The reviewed specification and its thirteen cited local sources have unchanged bytes.
- The first source-scope candidate at 880544adf9ddea55dcc6a9a8618e266b3b68a5e8 passed the complete runbook suite on a clean Linux arm64 clone with 926 passes and two optional hygiene skips. Independent semantic review still required four repairs. OUTPUT eabd6f2dd549ec7ab948bdaf8cb38789 | sha256:7051fe8adcb61667fa17de1981f66fc65e004b571eea49958cfe0fd11a1b9e42 | exit:0 | capture:complete

### Description Amendments

- [2026-12-11] Independent review found that the release fixtures needed project test registration. The accepted additive inventory amendment preserves the release contract, frozen tests, prior validator cases, and runbook command.
- Original: The release leaf owns the release module and two offline fixture scripts.
- Amended: The release leaf also registers both fixtures in the repository test runner and one offline acceptance group in the existing validator.

## Subtask Progress
T-01 | Verify and provision CodeGraph releases | atomic-tests: green | atomic-execution: complete | atomic-validation: complete
  last_action: DoD met — release provisioning and frozen fixtures independently verified
  target_files: scripts/codegraph_release.py, scripts/check-codegraph-release.py, scripts/check-codegraph-release-safety.py, scripts/check-run-tests.py, scripts/test-set.json, scripts/validate-contracts.sh, tests/codegraph-navigation.py, tests/fixtures/validator-runtime/inventory-amendment.json, tests/fixtures/validator-runtime/oracle.py, tests/fixtures/validator-runtime/source_guard.py, tests/fixtures/validator-runtime/source_guard_exceptions.json, tests/validator-runtime-oracle.py
  blocker: none
  notes: context-packet: implementer sha256:a36ad795f674350d53e5dbd8eaae2e2d659017eb0f90880d325aa8e09227ab02 | requested: openai/gpt-6.2-astra high | actual: unknown | tdd: integration — 13 fixture methods, all three criteria | tdd: red digest — AC-1 → test_official_identity, test_private_install_and_offline_reuse, test_malformed_bundle_members, test_inventory_authenticates_its_single_input_stream; AC-2 → test_private_install_and_offline_reuse, test_digest_and_installed_runtime_integrity, test_compressed_and_expanded_size_bounds, test_unsupported_denied_and_offline, test_foreign_cache_and_denied_write, test_inventory_authenticates_its_single_input_stream; AC-3 → test_deadline_before_and_during_download, test_contended_writer_and_waiter_reuse, test_interrupted_writer_can_retry, test_expiry_at_generation_reservation_prevents_publication, test_expiry_at_end_of_reuse_verification_returns_timeout | tdd: red output — OUTPUT ad1605aa90d80f5391789e1dd214d0d5 | sha256:fb4dd2ec912057ac0060b1f3e1cd185bf559a3ef9c8c5fc0ffc6743ab7cad1ff | exit:1 | capture:complete | tdd: red output — OUTPUT 4827dfb3a90245dd28a09b4be6ff5568 | sha256:371975efc2b58a018fc7ac3d5010a34db3d4dcc5ef5f31f73740ecc3855f7668 | exit:1 | capture:complete | tdd: green — 13/13 frozen integration and safety tests passed | tdd: green output — OUTPUT 7b0b16246829bb9cbb09867c1cc35622 | sha256:03f9e5bf5046e48000da56f12577a80bd7c68e47cec2da9fbfe1a231821d1135 | exit:0 | capture:complete | tdd: green output — OUTPUT 0d44773703fda1eef309f93731234e89 | sha256:58b6af71f2e7025157cbfc3f2e3996dd5bc3c01af01041f5f85f2c6335932a93 | exit:0 | capture:complete | tdd: supplemental checks — 13/13 frozen fixtures passed after lock-exit deadline correction | live smoke: the checksum-verified macOS arm64 release executed codegraph --version as 1.6.7 and supported verified offline reuse in disposable private storage | context-packet: validator sha256:3547c9654af187f7f47f7c623fa9018352032a54d3159062fcc76321343448c6 | Registered-group RED at frozen commit e4796f34d9b678e54f2935fcfdf9744c43f8b456 failed at the expected missing API assertions with output sha256:b5c46a0efaea86aa7acfccba7ec7359c56791746b9a95a103a9c585d39d99f0d | Independent full review at 3247d9c4a4814bcd741c5fd45c50608f1bbde856. The test used the exact runbook command from this worktree. Git status around launch and after completion reported only the existing task plan and state edits. The material tree was 8e954514a12456b0ccdda9c68f1de55473a16423. | OUTPUT de01f3eb9b8e6eb278a885fbc03c3ce9 | sha256:da39b8e025d8935fdc39b092abfb644fcd8dd86192e304af15cc960143f19e98 | exit:0 | capture:complete | 926 passed, zero failed, two optional hygiene skips | OUTPUT 824d816ae12c677e1afa6e61a6c1c419 | sha256:0e0ed28d597d57505fb7cf248af4515bc2c2c142dad765eb5e80c7750479c879 | exit:0 | capture:complete | Independent GREEN 13/13 with zero skips | OUTPUT ceb86937199327d8a1aacd08fbe0db4a | sha256:a0a25f87f71f741a620dc52dd7a9a711018189777dbef5db5bc632d8eb06eda5 | exit:0 | capture:complete | Shell lint passed with Bash 5.3. The preliminary invocation selected an unsupported Bash and failed on unchanged syntax. ShellCheck is optional and unavailable. No standalone typecheck is defined. | No critical or important findings remained. Pav-propose completed in batch. See the optional rename-boundary fixture proposal.; verification: review T-01 check none — disabled
  branch: feat/codegraph-release
  base_branch: main
  base_commit: 341b25fe739bd227446ba6cb04fd19b997cba303
  commits: 1851edaf3cc570ec9ffbd4ac4656566ad51f7822, e4796f34d9b678e54f2935fcfdf9744c43f8b456, dd10c91671a30d4748bf341003302fe5cf72189b, 5281d6d7681ed6c414151294588b55da4e23305f, 3247d9c4a4814bcd741c5fd45c50608f1bbde856, 315d9284780a60deae512e5bd88edd6afd345f7f
  pr: https://github.com/AlekseiChirkov/orchestrail/pull/295

T-02 | Build confined source snapshots | atomic-tests: green | atomic-execution: complete | atomic-validation: complete
  last_action: DoD met — confined source snapshots and frozen regressions independently verified
  target_files: scripts/codegraph_scope.py, scripts/check-codegraph-scope.py, tests/codegraph-scope-regressions.py, scripts/check-run-tests.py, scripts/test-set.json, tests/codegraph-navigation.py, tests/validator-runtime-oracle.py, tests/fixtures/validator-runtime/inventory-amendment.json, tests/fixtures/validator-runtime/source_guard.py, tests/fixtures/validator-runtime/source_guard_exceptions.json
  blocker: none
  notes: context-packet: implementer sha256:11bdba4fa1e07fe681a2bd23bea6b32dacc2e72a6fd20aacf3363ffa9f003816 | requested: openai/gpt-6.2-astra high | actual: unknown | context-receipt: implementer packet sha256:11bdba4fa1e07fe681a2bd23bea6b32dacc2e72a6fd20aacf3363ffa9f003816 fresh epoch 1 | context-expansion: implementer .ai/specs/034-codegraph-project-navigation.md → Source input boundary and Contracts & Interfaces — interface | context-expansion: implementer tests/fixtures/validator-runtime/README.md — interface | tdd: integration and contract — ten failing methods, three criteria, executable public operation assertions, zero collection errors | tdd: red digest — AC-1 → test_git_selection_uses_current_bytes_and_intersects_exclusions, test_non_git_ignore_rules_and_whole_component_prefixes, test_malformed_or_missing_scope_prevents_source_reads, test_root_kind_empty_selection_and_encoding; AC-2 → test_local_policy_refusals_occur_before_source_reads, test_os_denial_cannot_be_overridden_by_a_scope_declaration, test_external_git_excludes_require_individual_authority, test_linked_common_exclude_refused_before_git_reads_it; AC-3 → test_physical_identities_linked_worktree_and_root_alias, test_snapshot_tracks_changes_and_detects_root_replacement | tdd: red output — OUTPUT e00350f034925e30b9978c926f5193f0 | sha256:5873b0379bb979b3d6a603090ea8f29afc99066e04b8ad78930b0ad8cc5d1700 | exit:1 | capture:complete | tdd: default offline group output — OUTPUT 4c25705c821ecc8c254ded8b20dd1266 | sha256:1ec98d4e9cac698680042eab202c672bd4d3efda39011371704b48699ffeed9e | exit:1 | capture:complete | context-expansion: implementer CodeGraph v1.6.7 extraction grammar, default skips, directory binding and file limit — interface | tdd: runbook RED on a clean Linux clone of the frozen commit — 925 passed, one expected offline group failure, two optional hygiene skips. OUTPUT cab3afb1e7768dc0c9ccd7fdedbc2957 | sha256:a09bfbddeab986b2f3bb32d1059693578b3d0a8efe28fa05aa444145a56665ee | exit:1 | capture:complete | tdd: green — 10/10 source-scope tests and 23/23 offline navigation tests passed, zero skips | OUTPUT 5df65e6e7aa4c7186986246533de6efc | sha256:a6438b7d279cd80b840c99f7d7be87938497a861ee5a0cd04fa0971603d70569 | exit:0 | capture:complete | OUTPUT dcebbce02cfbc89107c096c3daaae947 | sha256:24a088cc1710754295dfe47492849989ab6eec6056323e3bb473576dc37f4383 | exit:0 | capture:complete | The source snapshot API admits optional projection and digest-only verification with identical source eligibility. The cache layer will bind persistent generation continuity. The caller layer must verify the actual system Git configuration path or use an already established no-system policy before requesting the snapshot. | context-packet: validator sha256:bc75f4d6401f29ed94355c3710c346d876bf81eff2320517ebc4895eac83516a | Independent review at 880544adf9ddea55dcc6a9a8618e266b3b68a5e8 found four important issues. Source discovery excludes regular replacements of tracked symlinks and loses tracked case-only aliases on case-insensitive filesystems. The final candidate set must exclude every discovered control inode before source opens. Root preflight must account for the longest documented empty response. The capability and scope decisions are unchanged. The focused repair stays on this branch and retains every frozen original test. | Independent focused GREEN OUTPUT c05ee7c122d3ae9581e098f0b0278f45 | sha256:6514a03a6c35090d36126e064e819b82c693fd5f1aa9b65aee120f4ca22d605d | exit:0 | capture:complete | Independent lint OUTPUT 81901b63b00f0bdedac9839d1f040f09 | sha256:4fbbe05cfb4d24d17e9b24d9dee28242950f53b8cd5db4b28700a69d3605ee1a | exit:0 | capture:complete; verification: review T-02 check none — disabled | tdd: repair RED — four independent review cases failed at the exact original scope implementation. All 23 prior tests passed. The test-only commit retained the original scope fixture and added a dedicated regression suite to the existing validator group. | OUTPUT 6ef852a8580fe3b72b458c83d1fee53b | sha256:d29f46e60295317b0e854d41f947cc396f430ea545c821871196f53bf2656830 | exit:1 | capture:complete | OUTPUT 579a1b0cd8801e27522d2ff988b6426e | sha256:ea88ea1e653452f1b880866b7c4b258f4ece778e0785915df08f208435801f03 | exit:1 | capture:complete | tdd: repair GREEN — all 10 original scope tests, all four regressions, and all 27 offline navigation tests passed with no skips | OUTPUT 93268fd5303e0c23b2698fdde07d0cd3 | sha256:df7a79d08c4568a91f07738b867e6f3ab1f78498818c94698fce7590f1537c46 | exit:0 | capture:complete | OUTPUT bb399309ba78396dab09de554b2b8f44 | sha256:3c617f64c680ce092b62c4707e46d20fd1553d2809f34f24f5e92d78bb6e306f | exit:0 | capture:complete | context-packet: validator sha256:e8e0a697e2cdfa2ddb16646f1d67f76f96144e6e37eae7985bd904b3e31116d4 | Independent recheck at ca0c9378723712fcb5127ed6a197bc50cc0f9807 resolved all four findings. The runbook check on a clean Linux arm64 clone passed 926 checks with zero failures and two optional hygiene skips. | OUTPUT fea8377399e80c741c4a2bc635727d1f | sha256:f0128c6b9ff22c9a9984ec5dc6b8d93e2901cc8e3cbf3ac52151bb6f84497ae6 | exit:0 | capture:complete | Independent GREEN passed 27/27 without skips. OUTPUT f3248cd7bb32aee7bab9fe1c1504d482 | sha256:ba39f42f3d0499324a3c1f299477f289e1b8377451e39d0db111463abde58ae6 | exit:0 | capture:complete | Bash 5.3 lint passed. OUTPUT 442b582329fbbec0fb720025b9897a18 | sha256:daf94071875157e4b58b2fe76804c4ae6b433df09f075b72eb2cbebfe520fc3b | exit:0 | capture:complete | Batch review returned zero proposals.; verification: review T-02 check none — disabled
  branch: feat/codegraph-source-scope
  base_branch: feat/codegraph-release
  base_commit: e5d77a06366fc4330b4250fff1f7a373ebe8a6dc
  commits: 76b170cd474a749ec7a41a595130d0007664fc8a, 880544adf9ddea55dcc6a9a8618e266b3b68a5e8, 85ea4bd0112c0ac12ad43af256b7633f43c96b4e, ca0c9378723712fcb5127ed6a197bc50cc0f9807, ac98aacdd7e2b6aa54abaabec87eb9e7bdc57ab6
  pr: https://github.com/AlekseiChirkov/orchestrail/pull/297

T-03 | Coordinate private index generations | atomic-tests: not-started | atomic-execution: not-started | atomic-validation: not-started
  last_action: Discovery decomposition recorded
  target_files: scripts/codegraph_cache.py, scripts/check-codegraph-cache.py
  blocker: none
  notes: none

T-04 | Serve bounded graph navigation | atomic-tests: not-started | atomic-execution: not-started | atomic-validation: not-started
  last_action: Discovery decomposition recorded
  target_files: scripts/codegraph-navigation.py, scripts/codegraph_provider.py, scripts/check-codegraph-navigation.py
  blocker: none
  notes: none

T-05 | Deploy graph navigation to both harnesses | atomic-tests: not-started | atomic-execution: not-started | atomic-validation: not-started
  last_action: Discovery decomposition recorded
  target_files: harness/claude/always-on.md, harness/codex/always-on.md, rules/contract-codegraph-navigation.md, scripts/deploy-skills.py, scripts/check-deploy-skills.py, docs/name-map.json
  blocker: none
  notes: none

T-06 | Verify release and discovery evidence | atomic-tests: not-started | atomic-execution: not-started | atomic-validation: not-started
  last_action: Discovery decomposition recorded
  target_files: scripts/check-codegraph-acceptance.py, docs/CODEGRAPH.md
  blocker: none
  notes: none

## Improvement Proposals (T-01)

### Do Now

None.

### Do Later

None.

### Optional

Add a controlled-clock case that expires during the final rename and verifies the timeout response and persistence of the complete generation.
