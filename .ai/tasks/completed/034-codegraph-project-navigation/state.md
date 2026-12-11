spec_path: .ai/specs/completed/034-codegraph-project-navigation.md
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

Use the pinned CodeGraph context and files JSON for easier source binding. A real v1.6.7 probe returned exact file paths, line ranges, source text and a calls edge. Verify the expected file inventory and per-file parse-error status before publication. Checkpoint and convert only the staged SQLite database to rollback journaling under the writer lease. On all four pinned runtime pairs, this preserved the two-file call path and left the fixture index files byte-identical during read-only status and query operations.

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
- Both staged and isolated live deployments resolve the managed helper from a fresh project. Deployment makes zero provider calls and the shipped instructions defer preparation until project work.
- The managed release and cache are verified, scoped to one physical root, and stay outside consumer worktrees except for existing Git writer-lease metadata.
- The helper returns the specified bounded protocol and no stale, denied or unsafe source evidence after failure.
- The paired search and four real platform runs meet the specified local evidence criteria.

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

- The first development attempt was based on f3ea19fbde1b3f346473d7f69e58faffee349932. Its original test commit 3e331307acfd5f2a23521a5ad82744eef3906807 and implementation commit 06dd84254e7ab06ec26f8dc0986bcc05e387bae4 were retained in the original isolated checkout at that checkpoint.
- The independent release review required rework on archive verification at extraction, deadline enforcement at publication and deterministic timing fixtures. The ten existing acceptance test cases and their scope are retained. The successor run explicitly establishes new failing evidence for the repaired base.
- The owner merged the independently published archive repair in PR #294. The new delivery starts at verified main 341b25fe739bd227446ba6cb04fd19b997cba303. The reviewed specification and its thirteen cited local sources have unchanged bytes.
- The first source-scope candidate at 880544adf9ddea55dcc6a9a8618e266b3b68a5e8 passed the complete runbook suite on a clean Linux arm64 clone with 926 passes and two optional hygiene skips. Independent semantic review still required four repairs. OUTPUT eabd6f2dd549ec7ab948bdaf8cb38789 | sha256:7051fe8adcb61667fa17de1981f66fc65e004b571eea49958cfe0fd11a1b9e42 | exit:0 | capture:complete

- The first private index candidate at 571011d8c7a9c2055bb549f15c548889bad86b89 passed the complete runbook suite on a clean Linux arm64 clone with 926 passes and two optional hygiene skips. Independent semantic review still required repairs to physical aliases and recovery. OUTPUT 535824e83da4b561cf7614143ddb30ba | sha256:eec2d53292441eed126bd2f811dbd4b9f8fb9145faffa08fd592c8f493ae6264 | exit:0 | capture:complete

- Four pinned real-runtime fixtures resolved the caller and definition as original relative source paths. The macOS arm64 and Linux arm64 reports are sha256:44210f8990d70bbf59019337a8e9a6e877258e7b97cd4e3e05b3f342dbd7470f and sha256:51824106a0f4bd65697fb74f8d2e3898fb9719b7e3eba079e222afb6d06c114e. macOS x64 used Rosetta and x64 Python, sha256:46b008ce0933977f1232ab17dbd18c09f6ebdb21fcdc412d4fc3ab1faf75c558. Linux x64 used QEMU 11.0.5 with an instruction-counted guest clock; the functional report is sha256:271fbf0a781354dbe945d958ca97c96853eee536d40adeb93611c618b74b190e. The wall-clock emulation experiments exceeded the query deadline. Search timing is measured on native macOS arm64. Full cold preparation and incremental refresh passed on native arm64 and Rosetta macOS; the x64 guest functional trace covers readiness, the warm call path, and unchanged warm-read bytes.
- A real macOS arm64 pilot compared fixed paired call-path, dependency, and exact-text tasks with the same expected facts. Discovery calls were 2 to 1, 1 to 2, and 1 to 1. Report sha256:eb80f7ebcef70359de830e3bf2af4304ea35250002215bcc116f5ad9e8332630. A separate registered Git root used the deployed helper, preserved checkout and Git configuration/index bytes, and reused its generation. Report sha256:129bc832e05c1e5a36974321fe69d09880088bb59d9be9598f9813978f82029a. Authenticated harness-session evidence requires the separate deployed-profile matrix.

### Description Amendments

- [2026-12-11] Independent review found that the release fixtures needed project test registration. The accepted additive inventory amendment preserves the release contract, frozen tests, prior validator cases, and runbook command.
- Original: The release leaf owns the release module and two offline fixture scripts.
- Amended: The release leaf also registers both fixtures in the repository test runner and one offline acceptance group in the existing validator.
- [2026-12-11] The private index repair adds shared source-root canonicalization. The cache leaf originally listed its own module and fixtures. It also supplies physical spelling in the existing source module so both operations share one root identity.

- [2026-12-11] Independent review and the pinned macOS x64 probe identified integration gaps in bounded publication, canonical root spelling, and the Darwin child observer.
- Original: The navigation leaf owns the command, provider bridge and navigation fixtures.
- Amended: It also applies bounded changes to the shared scope and index APIs, and exercises the Darwin observer in the existing cache fixtures. The approved requirements and earlier tests remain in force.

- [2026-12-11] The global policy leaf also performs read-only helper source validation in the existing sync entrypoint. Live sync calls its hook installer before the deployment transaction. Validate before those profile effects and validate again in the existing transaction. Accepted helper, profile and scope behavior is unchanged.

- [2026-12-11] The global policy leaf also declares the navigation rule in Discovery codebase inspection. Both adapters require it when project work starts. Keep the existing unconditional context ceiling and preserve project-free behavior.

- [2026-12-11] The repository owner directed closure using local verification because fresh authenticated profiles could not be created.
- Original: Require paired search runs, all real platform runs and authenticated fresh-session traces for this delivery.
- Amended: Require paired search and four real platform runs. Local checks cover implemented bootstrap, routing, fallback and retry behavior. Record the authenticated AC-01 observations and the authenticated-session portions of AC-02 through AC-05 as unverified. The specification's requirements and trace criteria remain recorded for future verification.

## Subtask Progress
T-01 | Verify and provision CodeGraph releases | atomic-tests: green | atomic-execution: complete | atomic-validation: complete
  last_action: DoD met — release provisioning and frozen fixtures independently verified
  target_files: scripts/codegraph_release.py, scripts/check-codegraph-release.py, scripts/check-codegraph-release-safety.py, scripts/check-run-tests.py, scripts/test-set.json, scripts/validate-contracts.sh, tests/codegraph-navigation.py, tests/fixtures/validator-runtime/inventory-amendment.json, tests/fixtures/validator-runtime/oracle.py, tests/fixtures/validator-runtime/source_guard.py, tests/fixtures/validator-runtime/source_guard_exceptions.json, tests/validator-runtime-oracle.py
  blocker: none
  notes: context-packet: implementer sha256:a36ad795f674350d53e5dbd8eaae2e2d659017eb0f90880d325aa8e09227ab02 | requested: openai/gpt-6.2-astra high | actual: unknown | tdd: integration — 13 fixture methods, all three criteria | tdd: red digest — AC-1 → test_official_identity, test_private_install_and_offline_reuse, test_malformed_bundle_members, test_inventory_authenticates_its_single_input_stream; AC-2 → test_private_install_and_offline_reuse, test_digest_and_installed_runtime_integrity, test_compressed_and_expanded_size_bounds, test_unsupported_denied_and_offline, test_foreign_cache_and_denied_write, test_inventory_authenticates_its_single_input_stream; AC-3 → test_deadline_before_and_during_download, test_contended_writer_and_waiter_reuse, test_interrupted_writer_can_retry, test_expiry_at_generation_reservation_prevents_publication, test_expiry_at_end_of_reuse_verification_returns_timeout | tdd: red output — OUTPUT ad1605aa90d80f5391789e1dd214d0d5 | sha256:fb4dd2ec912057ac0060b1f3e1cd185bf559a3ef9c8c5fc0ffc6743ab7cad1ff | exit:1 | capture:complete | tdd: red output — OUTPUT 4827dfb3a90245dd28a09b4be6ff5568 | sha256:371975efc2b58a018fc7ac3d5010a34db3d4dcc5ef5f31f73740ecc3855f7668 | exit:1 | capture:complete | tdd: green — 13/13 frozen integration and safety tests passed | tdd: green output — OUTPUT 7b0b16246829bb9cbb09867c1cc35622 | sha256:03f9e5bf5046e48000da56f12577a80bd7c68e47cec2da9fbfe1a231821d1135 | exit:0 | capture:complete | tdd: green output — OUTPUT 0d44773703fda1eef309f93731234e89 | sha256:58b6af71f2e7025157cbfc3f2e3996dd5bc3c01af01041f5f85f2c6335932a93 | exit:0 | capture:complete | tdd: supplemental checks — 13/13 frozen fixtures passed after lock-exit deadline correction | live smoke: the checksum-verified macOS arm64 release executed codegraph --version as 1.6.7 and supported verified offline reuse in disposable private storage | context-packet: validator sha256:3547c9654af187f7f47f7c623fa9018352032a54d3159062fcc76321343448c6 | Registered-group RED at frozen commit e4796f34d9b678e54f2935fcfdf9744c43f8b456 failed at the expected missing API assertions with output sha256:b5c46a0efaea86aa7acfccba7ec7359c56791746b9a95a103a9c585d39d99f0d | Independent full review at 3247d9c4a4814bcd741c5fd45c50608f1bbde856. The test used the exact runbook command from this worktree. Git status around launch and after completion reported only the existing task plan and state edits. The material tree was 8e954514a12456b0ccdda9c68f1de55473a16423. | OUTPUT de01f3eb9b8e6eb278a885fbc03c3ce9 | sha256:da39b8e025d8935fdc39b092abfb644fcd8dd86192e304af15cc960143f19e98 | exit:0 | capture:complete | 926 passed, zero failed, two optional hygiene skips | OUTPUT 824d816ae12c677e1afa6e61a6c1c419 | sha256:0e0ed28d597d57505fb7cf248af4515bc2c2c142dad765eb5e80c7750479c879 | exit:0 | capture:complete | Independent GREEN 13/13 with zero skips | OUTPUT ceb86937199327d8a1aacd08fbe0db4a | sha256:a0a25f87f71f741a620dc52dd7a9a711018189777dbef5db5bc632d8eb06eda5 | exit:0 | capture:complete | Shell lint passed with Bash 5.3. The preliminary invocation selected an unsupported Bash and failed on unchanged syntax. ShellCheck is optional and unavailable. No standalone typecheck is defined. | No critical or important findings remained. Pav-propose completed in batch. See the optional rename-boundary fixture proposal.; verification: review T-01 check none — disabled
  branch: feat/codegraph-release-integration
  base_branch: main
  base_commit: 62e40e28a460d0a6e46d05ab1c340b660774f241
  commits: 77dcfb7a2dd83133fbbc67234047f9ea3aa22065, 6ac0cd942fc2ac9e74f127759efea9fef66c0c95, 3f90deaf6497d196af2e6e2b6aa575df756f7b7d, f65eea2f7329029945b79f8c45b8a462103ca802, 6737d62164d9755131d5263965bac7e1a0c65029, 6447293287b519e89d1f3cb0eb2cd76b3ab6e248, 5849ade62ec7e6b76fd9902c4e3e7e40202ed8a4
  pr: https://github.com/AlekseiChirkov/orchestrail/pull/309

T-02 | Build confined source snapshots | atomic-tests: green | atomic-execution: complete | atomic-validation: complete
  last_action: DoD met — confined source snapshots and frozen regressions independently verified
  target_files: scripts/codegraph_scope.py, scripts/check-codegraph-scope.py, tests/codegraph-scope-regressions.py, scripts/check-run-tests.py, scripts/test-set.json, tests/codegraph-navigation.py, tests/validator-runtime-oracle.py, tests/fixtures/validator-runtime/inventory-amendment.json, tests/fixtures/validator-runtime/source_guard.py, tests/fixtures/validator-runtime/source_guard_exceptions.json
  blocker: none
  notes: context-packet: implementer sha256:11bdba4fa1e07fe681a2bd23bea6b32dacc2e72a6fd20aacf3363ffa9f003816 | requested: openai/gpt-6.2-astra high | actual: unknown | context-receipt: implementer packet sha256:11bdba4fa1e07fe681a2bd23bea6b32dacc2e72a6fd20aacf3363ffa9f003816 fresh epoch 1 | context-expansion: implementer .ai/specs/034-codegraph-project-navigation.md → Source input boundary and Contracts & Interfaces — interface | context-expansion: implementer tests/fixtures/validator-runtime/README.md — interface | tdd: integration and contract — ten failing methods, three criteria, executable public operation assertions, zero collection errors | tdd: red digest — AC-1 → test_git_selection_uses_current_bytes_and_intersects_exclusions, test_non_git_ignore_rules_and_whole_component_prefixes, test_malformed_or_missing_scope_prevents_source_reads, test_root_kind_empty_selection_and_encoding; AC-2 → test_local_policy_refusals_occur_before_source_reads, test_os_denial_cannot_be_overridden_by_a_scope_declaration, test_external_git_excludes_require_individual_authority, test_linked_common_exclude_refused_before_git_reads_it; AC-3 → test_physical_identities_linked_worktree_and_root_alias, test_snapshot_tracks_changes_and_detects_root_replacement | tdd: red output — OUTPUT e00350f034925e30b9978c926f5193f0 | sha256:5873b0379bb979b3d6a603090ea8f29afc99066e04b8ad78930b0ad8cc5d1700 | exit:1 | capture:complete | tdd: default offline group output — OUTPUT 4c25705c821ecc8c254ded8b20dd1266 | sha256:1ec98d4e9cac698680042eab202c672bd4d3efda39011371704b48699ffeed9e | exit:1 | capture:complete | context-expansion: implementer CodeGraph v1.6.7 extraction grammar, default skips, directory binding and file limit — interface | tdd: runbook RED on a clean Linux clone of the frozen commit — 925 passed, one expected offline group failure, two optional hygiene skips. OUTPUT cab3afb1e7768dc0c9ccd7fdedbc2957 | sha256:a09bfbddeab986b2f3bb32d1059693578b3d0a8efe28fa05aa444145a56665ee | exit:1 | capture:complete | tdd: green — 10/10 source-scope tests and 23/23 offline navigation tests passed, zero skips | OUTPUT 5df65e6e7aa4c7186986246533de6efc | sha256:a6438b7d279cd80b840c99f7d7be87938497a861ee5a0cd04fa0971603d70569 | exit:0 | capture:complete | OUTPUT dcebbce02cfbc89107c096c3daaae947 | sha256:24a088cc1710754295dfe47492849989ab6eec6056323e3bb473576dc37f4383 | exit:0 | capture:complete | The source snapshot API admits optional projection and digest-only verification with identical source eligibility. The cache layer will bind persistent generation continuity. The caller layer must verify the actual system Git configuration path or use an already established no-system policy before requesting the snapshot. | context-packet: validator sha256:bc75f4d6401f29ed94355c3710c346d876bf81eff2320517ebc4895eac83516a | Independent review at 880544adf9ddea55dcc6a9a8618e266b3b68a5e8 found four important issues. Source discovery excludes regular replacements of tracked symlinks and loses tracked case-only aliases on case-insensitive filesystems. The final candidate set must exclude every discovered control inode before source opens. Root preflight must account for the longest documented empty response. The capability and scope decisions are unchanged. The focused repair stays on this branch and retains every frozen original test. | Independent focused GREEN OUTPUT c05ee7c122d3ae9581e098f0b0278f45 | sha256:6514a03a6c35090d36126e064e819b82c693fd5f1aa9b65aee120f4ca22d605d | exit:0 | capture:complete | Independent lint OUTPUT 81901b63b00f0bdedac9839d1f040f09 | sha256:4fbbe05cfb4d24d17e9b24d9dee28242950f53b8cd5db4b28700a69d3605ee1a | exit:0 | capture:complete; verification: review T-02 check none — disabled | tdd: repair RED — four independent review cases failed at the exact original scope implementation. All 23 prior tests passed. The test-only commit retained the original scope fixture and added a dedicated regression suite to the existing validator group. | OUTPUT 6ef852a8580fe3b72b458c83d1fee53b | sha256:d29f46e60295317b0e854d41f947cc396f430ea545c821871196f53bf2656830 | exit:1 | capture:complete | OUTPUT 579a1b0cd8801e27522d2ff988b6426e | sha256:ea88ea1e653452f1b880866b7c4b258f4ece778e0785915df08f208435801f03 | exit:1 | capture:complete | tdd: repair GREEN — all 10 original scope tests, all four regressions, and all 27 offline navigation tests passed with no skips | OUTPUT 93268fd5303e0c23b2698fdde07d0cd3 | sha256:df7a79d08c4568a91f07738b867e6f3ab1f78498818c94698fce7590f1537c46 | exit:0 | capture:complete | OUTPUT bb399309ba78396dab09de554b2b8f44 | sha256:3c617f64c680ce092b62c4707e46d20fd1553d2809f34f24f5e92d78bb6e306f | exit:0 | capture:complete | context-packet: validator sha256:e8e0a697e2cdfa2ddb16646f1d67f76f96144e6e37eae7985bd904b3e31116d4 | Independent recheck at ca0c9378723712fcb5127ed6a197bc50cc0f9807 resolved all four findings. The runbook check on a clean Linux arm64 clone passed 926 checks with zero failures and two optional hygiene skips. | OUTPUT fea8377399e80c741c4a2bc635727d1f | sha256:f0128c6b9ff22c9a9984ec5dc6b8d93e2901cc8e3cbf3ac52151bb6f84497ae6 | exit:0 | capture:complete | Independent GREEN passed 27/27 without skips. OUTPUT f3248cd7bb32aee7bab9fe1c1504d482 | sha256:ba39f42f3d0499324a3c1f299477f289e1b8377451e39d0db111463abde58ae6 | exit:0 | capture:complete | Bash 5.3 lint passed. OUTPUT 442b582329fbbec0fb720025b9897a18 | sha256:daf94071875157e4b58b2fe76804c4ae6b433df09f075b72eb2cbebfe520fc3b | exit:0 | capture:complete | Batch review returned zero proposals.; verification: review T-02 check none — disabled
  branch: feat/codegraph-source-scope-integration
  base_branch: feat/codegraph-release-integration
  base_commit: 5849ade62ec7e6b76fd9902c4e3e7e40202ed8a4
  commits: 8c57715c5e84d02d1e6390d73d3ffc1204d62589, 8247e8d3d131fd88d3ffee90db5887d46379f3fb, 6979931dbd7654485076d04bb9fe07ae8a4cb9dd, 7572a7bfc179e4e04de15a27b2928822e43330c4, 360368c81c00839d4eed9246cef7961a62e42941, 06836c65dbd05e0dadd7a1f133aa7afca6ee7bd4
  pr: https://github.com/AlekseiChirkov/orchestrail/pull/310

T-03 | Coordinate private index generations | atomic-tests: green | atomic-execution: complete | atomic-validation: complete
  last_action: DoD met — physical cache identity, recovery, and writer ownership independently verified
  target_files: scripts/codegraph_cache.py, scripts/codegraph_scope.py, scripts/check-codegraph-cache.py, tests/codegraph-cache-regressions.py, scripts/check-run-tests.py, scripts/test-set.json, tests/codegraph-navigation.py, tests/validator-runtime-oracle.py, tests/fixtures/validator-runtime/inventory-amendment.json, tests/fixtures/validator-runtime/source_guard.py, tests/fixtures/validator-runtime/source_guard_exceptions.json
  blocker: none
  notes: context-packet: implementer sha256:0e264b848917dd406cede4e1e4b5074f1c95c1a263493108984b3e32bdbb00ca | requested: openai/gpt-6.2-astra high | actual: unknown | context-receipt: implementer packet sha256:0e264b848917dd406cede4e1e4b5074f1c95c1a263493108984b3e32bdbb00ca fresh epoch 1 | tdd: integration — seven expected missing operation failures and all 27 previous tests passed | tdd: red digest — AC-1 → test_same_root_contenders_share_one_publication, test_git_lease_blocks_writes_and_allows_its_verified_child; AC-2 → test_root_replacement_with_identical_sources_gets_new_projection, test_collision_preserves_foreign_entry_and_sibling, test_release_scope_and_source_changes_invalidate_reuse; AC-3 → test_cancelled_wrapper_preserves_writer_ownership_until_recovery, test_read_only_reuse_does_not_write_or_take_git_lease | tdd: red output — OUTPUT d101757e02a733979ff3859aef78e439 | sha256:59a39f1dbd4eeea763c72e600d4a2c0d5bb077afb0df8cb95282be10e90563b2 | exit:1 | capture:complete | tdd: default group — OUTPUT d0c7af4784e8a104d0f63ca7d4018b6c | sha256:60b78b97e2a766f110f3558087a8b3a85bcd8e186337a9feab048b1f86e60bdb | exit:1 | capture:complete | tdd: green — seven frozen index tests and all 34 offline navigation tests passed | OUTPUT f4f17e551c21fc34b304f51f386a6c09 | sha256:7ea577f5bc664df20bb89e2a5939e6c350404894dead32430bb7a4cd5f9a9a26 | exit:0 | capture:complete | OUTPUT 86af436a0220e8c1b4a3d802745da506 | sha256:c1806c57e0a1562bbfab6c79917902d1be55bec948ac0549f50783e6082c4ddc | exit:0 | capture:complete | Supplemental controlled provider exceeded its output budget and stopped before its timeout response. Retry passed. OUTPUT 056c6a6634d2de425582246e83fccb9b | sha256:cd9b49825c162f99e79a09d7ee2d4dd1c3c3060e11f9c89dd12b650a9691a65d | exit:0 | capture:complete | context-packet: validator sha256:9af4f07727e78970b8ab2aa2f41462f056e9194a6fb09980c786402b6ea1a32a | Independent review at 571011d8c7a9c2055bb549f15c548889bad86b89 found two important cases. Alternate spelling on case-insensitive filesystems must use the same physical entry and must never allow a cache inside the source. A missing owned generation or damaged database must allow controlled rebuild. A different directory identity remains an unknown collision. | Independent focused GREEN OUTPUT d56d42d7ea70a137ffd9f12fece1ad59 | sha256:666e4d11d236753d7653f9faaf9da151557f23d3678303e2bc37407af7f9dc68 | exit:0 | capture:complete | Independent group GREEN OUTPUT 9a16c43cb160270f3eadfbc5572aad0b | sha256:e373623027b883c577f023ecba8bd3d439251fe382c4f3a74472ec05d473cdd2 | exit:0 | capture:complete | Lint OUTPUT 6fe8569fb0863cd8058f38ab7e6d170f | sha256:a32462f33ce694b54133a5fe6f0284e5c1950f2f228b1cd3e1ca9f7482f2300c | exit:0 | capture:complete; verification: review T-03 check none — disabled | tdd: repair RED — five expected failures and all 34 original group tests passed. The repair suite checks physical aliases, read-only cache location, missing known generations, and missing or damaged databases. | OUTPUT b2e439f9526078f4a9bbe82e1dcc51b1 | sha256:e3ded839850f8b93e101ee74c7c50c02e91b7f1c4de67f762da79977c2edb46a | exit:1 | capture:complete | OUTPUT 99563dfebb699b74200e59d8c9792681 | sha256:8e2afcbc16b45909651a568cbc285f176870b9a898b1b5f28be92de0977b2a06 | exit:1 | capture:complete | Repair GREEN verified physical cache paths and ownership-preserving recovery. The shared source module supplies physical path spelling from verified directory descriptors. | OUTPUT 09d2ddcdf7631f1d26f6d83f49866057 | sha256:bc831e6eb38a256f780979db23c42cd51bb1dab03acbc05b7f5c87137eeafd43 | exit:0 | capture:complete | All 39 offline cases passed. OUTPUT 807a14ed3662b4bf1314b43592b10a92 | sha256:2fd00ac9a48cf1ec147c270939c87364c5e255b87fe7d75d59527ae5ae3c94b2 | exit:0 | capture:complete | context-packet: validator sha256:813d3231542bc98095d5c7dd1dae6fa484fd2ce529ce833307cb78de148b8bcb | Independent recheck at c080bbfa2e2d5eb16eeb3333669db30cde1cc49b resolved both findings. The clean Linux arm64 runbook check passed 926 with zero failures and two optional hygiene skips. | OUTPUT 445c85c22a332fc2b491ef28b93169ed | sha256:d35e531fe0703540cd6b5d312e2d3b386bbf68d525d07dd229cd339a791c6197 | exit:0 | capture:complete | Independent offline group passed all 39 with zero skips. OUTPUT 7e3f8afd26d9bc27545c28741b18c629 | sha256:28af66a3d7b0821f7f594bddcc118dcd91b67d876e71711ffd25d830bdcc629d | exit:0 | capture:complete | Bash 5.3 lint passed. OUTPUT 6fde496ce9d729c60a922dc13458e666 | sha256:7fc862a978af8a644b8a7f8b86cd1f6020633dfc813bfc8540c95e46756e5e29 | exit:0 | capture:complete | Batch review returned zero proposals. Real provider process behavior remains part of navigation acceptance.; verification: review T-03 check none — disabled
  branch: feat/codegraph-index-cache-integration
  base_branch: feat/codegraph-source-scope-integration
  base_commit: 06836c65dbd05e0dadd7a1f133aa7afca6ee7bd4
  commits: db088ba1ffccf47aa9cb8a06705291c58e4db4b7, bbdb26ff80a61a69da65f7dc5dd2fcb74d3503c5, 32a3294e42fd6b0adfde782981709679f6b45bcf, 49666d7784632227c438b7896570cd502ac393e3, 22dace015fb0c69b3873f3239bf2868e24b75def, fe53deb673c84a32f5ded0ce7c5d174edb4e448e
  pr: https://github.com/AlekseiChirkov/orchestrail/pull/311

T-04 | Serve bounded graph navigation | atomic-tests: green | atomic-execution: complete | atomic-validation: complete
  last_action: DoD met — bounded navigation, cancellation, and platform repairs independently verified
  target_files: scripts/codegraph-navigation.py, scripts/codegraph_provider.py, scripts/check-codegraph-navigation.py, scripts/codegraph_cache.py, scripts/codegraph_scope.py, scripts/check-codegraph-cache.py, scripts/check-run-tests.py, scripts/test-set.json, tests/codegraph-navigation.py, tests/validator-runtime-oracle.py, tests/fixtures/validator-runtime/inventory-amendment.json, tests/fixtures/validator-runtime/source_guard.py, tests/fixtures/validator-runtime/source_guard_exceptions.json
  blocker: none
  notes: context-packet: implementer sha256:5c3b975ba91a17c4dd70b5d3210fc63634e0814f08a645fe848f35da2eaf6077 | requested: openai/gpt-6.2-astra high | actual: unknown | context-receipt: implementer packet sha256:5c3b975ba91a17c4dd70b5d3210fc63634e0814f08a645fe848f35da2eaf6077 fresh epoch 1 | tdd: integration and CLI contract — ten expected missing-entry failures and all 39 prior cases passed | tdd: red digest — AC-1 → test_cli_syntax_and_internal_errors_use_bounded_private_diagnostics, test_invalid_root_and_missing_or_empty_scope_precede_provisioning, test_missing_denied_and_rejected_release_and_incomplete_index_recover, test_provider_deadline_leaves_no_late_write_or_published_generation, test_multibyte_evidence_and_escaped_json_are_limited_as_complete_records; AC-2 → test_alias_scoped_matches_use_numbered_original_lines_and_repeat_queries, test_branch_switch_add_rename_remove_and_unstaged_edit_refresh_exact_evidence, test_parse_errors_never_publish_partial_answers_and_correction_recovers, test_unverified_context_and_source_changes_yield_no_evidence; AC-3 → test_provider_disables_ambient_telemetry_and_treats_excerpt_as_data, test_cli_syntax_and_internal_errors_use_bounded_private_diagnostics | tdd: red output — OUTPUT ec93290a46ee93b4ffb12ba04c7f3c70 | sha256:0d78d5e75f512f6ac2c708e2493dc272e61c2fc88052e7e3bb0cc0b4b3e36434 | exit:1 | capture:complete | tdd: default group — OUTPUT 5104731e143eb7780617c8ed4ca2acdd | sha256:884e62f996bf7ad1d73297a0240dce2ca3c726d9737107f311fac8ff57f43297 | exit:1 | capture:complete | tdd: test amended — APFS returned EPERM when the fixture attempted to create raw byte paths before invoking the helper. The invalid-root operand is unchanged and requires no existing path. Only Darwin EPERM can bypass file creation in the alias fixture. The alias and projection assertions remain active, and Linux exercises the real raw source filename. | OUTPUT ae739e26785c13875db471564936d8c1 | sha256:d60e237412866160335f0e9acbd2faff4b0a8be0427bf48fc9250c8d3be58fd6 | exit:1 | capture:complete | tdd: test amended — new Darwin fixture executables took 0.41–0.46 seconds to start. The test's fixed budget changes from 500 to 900 milliseconds and keeps a 2-second provider delay, 1.6-second total bound, mandatory init observation, recovery, and no late write assertions. | OUTPUT 27bee48bbb9c90f226b7720cfa9557b7 | sha256:8096b8054a11f9261f512b8a6b8d7d2b5b067ebb929875244486fffe38c3c600 | exit:1 | capture:complete | tdd: green — the full offline navigation group passed 49/49, including all 10 command fixtures | OUTPUT bcab8f7564db113cf6f6fe3e8e5f3872 | sha256:149ba31d522fc1ce2d330c64da20e60de434c7d349061b1e9100e930efe65c6b | exit:0 | capture:complete | Verified macOS arm64 pinned release against the product CLI modules. Ensure reached ready, warm explore returned both original paths, and an unstaged edit refreshed the evidence. The warm read left fixture, private cache and profile files byte-identical. Evidence sha256:9f62d52ae9c35fb31eeeec12f9b3fa5ccd677f507f58b5e52b372c071d18fbe8. The sealed provider settings leave the Node compile cache disabled. | context-packet: validator sha256:19d6300c4ae0003641a4c29929aafebf54b88bc4b95a4979cec0e11b3cd12ff9 | Initial independent review needs work. The runbook passed on clean Linux arm64 at 11d232b1da049fd175c526edd0c1f0a41abf0152 (926 passed, two optional skips). OUTPUT 8423183c69967591e40d4ea36c29c4bd | sha256:c85fd6e21706af509375495c7d013ae3d3de8b2b028918e8429ce7e7d1e3c853 | exit:0 | capture:complete | tdd: regression RED — cold and refreshed explore published before the provider query timed out; both commands returned caller casing on absent or malformed scope. OUTPUT d5b1e992b3d92ecadf9ea6f0ce84ff7c | sha256:cb094e6e968d421aa58bad5f0ada265ae8a24570fd50b650cf5a014683801973 | exit:1 | capture:complete | tdd: test amended — independent runs e69d78e35b24fdd29e994252f808146a and d1cad9b71b93734ae9db5c2675761929 exhausted the old fixture budget before provider entry. The new fixture uses 2.4 seconds, a 3.4-second response ceiling, a 6-second provider delay, and a 9.5-second late-write observation. It preserves the required provider entry, timeout streams, no late writes, and recovery checks. | tdd: Darwin runtime RED — the verified x64 Python 3.12.16 omits os.waitid. The real pinned release failed to initialize through the helper, and the offline fixture reproduces the missing stdlib observation boundary. OUTPUT 335352677f61df1a8a746194bf9cd1ab | sha256:b9c8dd9c3f24a1297adba53c1a76f9a1870a024ce2030e3545d9e80015d1d22a | exit:1 | capture:complete | tdd: repaired GREEN — offline group 53 passed with no skips on native macOS arm64. OUTPUT 925019b6fa7e961d4270e7c8c5433158 | sha256:5ce3a031b4f7350461cefb7aa03ae1a8fe56ba130cdc6d4eb478ae5e9d861d76 | exit:0 | capture:complete | Real x64 macOS through Rosetta with verified x64 Python 3.12.16 reached ready, resolved both original lines, preserved profile, cache and fixture bytes on the warm read, and observed the unstaged edit. Fixture evidence sha256:46b008ce0933977f1232ab17dbd18c09f6ebdb21fcdc412d4fc3ab1faf75c558. | context-packet: validator successor sha256:e1d1e2b0bea2b64817aab795563eb85fa3d78ccc50c62b9f8d599979f65f5230 — reviewed repair checkpoint | Independent repair review group passed 53/53. OUTPUT 14ec1218667b47c2462f13f487160e19 | sha256:e967f9aa91473767ce66069e3e1e719585d5ad51636d7a62370e68068f5d9f7e | exit:0 | capture:complete | The independent runbook inventory review detected stale test-resource and source-classification fingerprints. Only the two changed fixture paths in the existing CodeGraph resource were refreshed, followed by the 190 existing inventory digests; all 402 source classifications and unrelated resources were preserved. The three inventory checks passed OUTPUT 49a9103789bc20e1327bd6ce9905a158 | sha256:2df84f0421dc6feb1b041c9c1c38126907a28652d97dea388d18f5d103555e6d | exit:0 | capture:complete. Independent source guard passed OUTPUT f33895935f14ccd2e30380832a16ad6c | sha256:5468e745be7fbb992ca6497f039c8387887a5623e495142ea2da639a05859832 | exit:0 | capture:complete. | Real final arm64 fixture evidence recaptured for macOS sha256:44210f8990d70bbf59019337a8e9a6e877258e7b97cd4e3e05b3f342dbd7470f and Linux sha256:51824106a0f4bd65697fb74f8d2e3898fb9719b7e3eba079e222afb6d06c114e. | Independent DONE at d08e600557e8c1c4ea20919b7bdc8b255596d401. Cold and refreshed query timeouts preserve published state and quiesce before return. Both commands return physical spelling on unverified scope. Darwin fallback preserves nonreaping observation. Three criteria met, original ten cases preserved with recorded amendments and four regressions added. Native macOS oracle passed 26/26. OUTPUT c03fdfb5c98a1188249f7edbd05c360d | sha256:567756157d316295a901d6aac6f3030151b899c0005f119455c32249c9018766 | exit:0 | capture:complete | Exact clean Linux runbook passed 926 checks, zero failed, two optional hygiene skips. OUTPUT 653c9f23f71fa065919f9b803f037c40 | sha256:710d6faeded76eb58d80c26d9f163262a395cd8d3eba2a86f1519da6b440ff75 | exit:0 | capture:complete | Bash 5.3 syntax passed; optional ShellCheck unavailable locally; no typecheck configured. No critical or important findings remained. Batch proposals were empty. | verification: review T-04 check none — disabled
  branch: feat/codegraph-navigation-integration
  base_branch: feat/codegraph-index-cache-integration
  base_commit: fe53deb673c84a32f5ded0ce7c5d174edb4e448e
  commits: d1fe2c20f59036cf0e020acfb10faace1861109c, ca484fcc4618ca9ab6823a0b9c17d52d96f11e00, cede371a348e4100689324a2378ed9e063d85eca, 7435f1cb7e755910fc1c7e32d0c7a123e1ba1fab, bbe2d9c0a844d39954f336a1d9c06c8ab03cbfbb, 8db69c91e28fb70f33bfb2aeba3a5a16c3adb113, 8110c79a2235413c5cafc03c223d023072594869, 9db399d68c236d58a09930aedcc64afde9bf34b5, 138e8e2e236e8d8d9e9ee668554a036a5215efb5, cbfd99fc7334d7a38b83a89202882e5e5ca5e99b
  pr: https://github.com/AlekseiChirkov/orchestrail/pull/312

T-05 | Deploy graph navigation to both harnesses | atomic-tests: green | atomic-execution: complete | atomic-validation: complete
  last_action: DoD met — verified staged and live deployment, project bootstrap, and scoped direct fallback
  target_files: harness/claude/always-on.md, harness/codex/always-on.md, rules/contract-codegraph-navigation.md, scripts/deploy-skills.py, scripts/sync.sh, scripts/check-deploy-skills.py, workflows/discovery-analyze.md, tests/fixtures/validator-runtime/source_guard.py, tests/fixtures/validator-runtime/source_guard_exceptions.json, tests/fixtures/validator-runtime/inventory-amendment.json, tests/validator-runtime-oracle.py, tests/hook-install.sh, .ai/context/environment.md, .ai/context/runbook.md, docs/USAGE.md
  blocker: none
  notes: context-packet: implementer sha256:98f4a3805e3e3bdc9b2215c8f2f2f0aacdebf486114732613dcb50cbcb7b5b40 | requested: openai/gpt-6.2-astra high | actual: unknown | context-receipt: implementer packet sha256:98f4a3805e3e3bdc9b2215c8f2f2f0aacdebf486114732613dcb50cbcb7b5b40 fresh epoch 1 | context-expansion: implementer spec:034-codegraph-project-navigation.md → Contracts & Interfaces — interface | tdd: integration and contract — four methods, nine expected assertion failures and zero errors | tdd: red digest — AC-1 → test_live_navigation_helper_resolves_from_unregistered_project, test_staged_navigation_helper_resolves_from_unregistered_project, test_navigation_sync_refuses_missing_or_symlinked_helper_before_publication; AC-2 → test_navigation_policy_bootstraps_each_root_and_routes_each_question | tdd: red output — OUTPUT f339679852e2becfb71570ff1ca3fb48 | sha256:c22de724d2c1542d00dd5a72b38c184f2354958ff4e9084e3741305c86f79d4b | exit:1 | capture:complete | tdd: green — four frozen staged/live/routing tests passed. OUTPUT f06080f45e02e6189c10c42741a6eba7 | sha256:0c19e4b3cfb2af59c46dda6ee913a8003fddc084b31c163042ae2432a8f85e1b | exit:0 | capture:complete | Full isolated macOS deploy suite with physical TMPDIR=/private/tmp passed 73 tests. OUTPUT aa8759c4fa5d394178ddcbab22ba7ef2 | sha256:7ac945613d90506a85b235a5390881101c2453744a71b9b8947e50cb48a8b976 | exit:0 | capture:complete | The initial macOS direct invocation with an aliased TMPDIR led to six generic fixture path failures; the physical temp path matches normal sync behavior. | Context meter passed with the existing cap. OUTPUT bd7e4d44858ebb2378c97c63b2da8344 | sha256:5381427151d5c001ebd5b20c0804597fa9ddfaa654523047f1766ca4f525780b | exit:0 | capture:complete | Isolated order probe proved the missing helper stops before hook installation. OUTPUT 14062e8b5890ad5a794b3efd7494bac5 | sha256:a637814e2ba178078296cb529539acf2310fadc17eadd2b0a761ddb0e1a8fc06 | exit:0 | capture:complete | The source guard preserves all classifications and refreshes only seven existing dependency fingerprints for the changed sync and deployment sources. | context-packet: validator sha256:a38c8a8c2b17368dcbef36521b30070d1520341cac028372391adb600468b8c0 | Independent review found a missing root diagnosis before falling back on insufficient evidence. The existing four cases are frozen; the fifth independently failed on the incomplete branch and passed the unavailable branch. OUTPUT 89cb1cb5f7e1fdc381f9eadfd253078a | sha256:286f6f6baf3bf5c724da6a9452a858f0f4c715b688e72bceba1af61531e914dc | exit:1 | capture:complete | tdd: repaired GREEN — all five focused navigation checks passed. OUTPUT 932f4017ee4ebb2018c89c19746b25be | sha256:915e310e7bec28f8475cda673a40388cbf06369d4a39793f4fe9a558994ed232 | exit:0 | capture:complete | The repair also reports the known root when helper provenance cannot be verified and documents stable source ownership and deferred setup in project deployment references. | context-packet: validator successor sha256:1b4f1d7b4e6234a8fc44fb229fbe6f96ebea6ed38ef7fd0ba76135285d324062 — reviewed fallback repair checkpoint | tdd: existing fixture amended — initial clean Linux run exposed the raw template-prefix assumption in the existing hook sync case. OUTPUT 9cfd8f29c6716942198366f19553eaf3 | sha256:02da3ab47d75187c28d1ce8c8ce52a6878b5ce279f249352855c37bdd071372f | exit:1 | capture:complete. Exact case reproduced on the policy repair: OUTPUT 976a97cf25279cf87b039b51ced5391e | sha256:a0919483364a45beaa0986935c7ba2ad66cf80214c99bd233f5eeff26b5c06fb | exit:1 | capture:complete. The test now compares the exact prefix after expanding only the helper address. Capability, status, idempotency, all skill byte and registry assertions still apply. Refreshed the one hook resource row, the existing inventory digests and six exact heredoc context digests without changing the classified statements. Complete macOS hook tests passed 78/78. OUTPUT 9e3879cea46b1216129bcec642db00dc | sha256:15d44b2f1fbbbe3d4390318987d21e532bcff88ad62816c3e56c2b47257b404d | exit:0 | capture:complete. No product bytes changed after the policy repair. | Independent DONE at c4ef25b82f175d5cfef48fcf66e2e9dd6633d91b. Two criteria met. The exact clean Linux runbook passed 929 checks, zero failures and two optional hygiene skips. OUTPUT 1ccec935e3557febddf55293dc60de13 | sha256:a81911ccd772d3ae343774ec763fbcee354f05b16e736569d86518a6b4f4d42c | exit:0 | capture:complete. Independent macOS passed all 74 deployment cases, focused navigation, revised hook sync, frozen oracle, direct source guard, context meter, instruction lint and Bash syntax. Optional ShellCheck unavailable locally. No standalone typecheck configured. No findings or improvement proposals remained. | verification: review T-05 check none — disabled
  branch: feat/codegraph-global-policy-integration
  base_branch: feat/codegraph-navigation-integration
  base_commit: cbfd99fc7334d7a38b83a89202882e5e5ca5e99b
  commits: f0855e64486ca5bb1a655b57a978c77c8a967800, f8556f754e264171501f65abf6144d9f0778062b, d2106cf85611287cf3ba5cb49a490422600ae879, e177fdebb3776ad2c9921327525390342c821a2a, e3f4860882a516babdb3206e47ef250d99249bfe, 31a08f26c96418021189734c7891af95aa85e10c, fef00d23d4f8ca76c24e24dfe148d1d33da994e0
  pr: https://github.com/AlekseiChirkov/orchestrail/pull/313

T-06 | Verify release and discovery evidence | atomic-tests: green | atomic-execution: complete | atomic-validation: complete
  last_action: Owner-approved local acceptance scope independently reviewed
  target_files: scripts/check-codegraph-acceptance.py, scripts/check-codegraph-acceptance-tests.py, docs/CODEGRAPH.md, scripts/check-run-tests.py, scripts/test-set.json, scripts/validate-contracts.sh
  blocker: none
  notes: tdd: contract and integration, RED observed for the initial and added native-evidence regression fixtures, final 11 passing fixtures. The restored original commits and replay preserve test-first order. Authenticated harness observations remain unverified under the owner-approved exception.
  branch: chore/codegraph-acceptance-integration
  base_branch: feat/codegraph-global-policy-integration
  base_commit: fef00d23d4f8ca76c24e24dfe148d1d33da994e0
  commits: 4f9e41072d147c8be65fceef70d6bf45b36a26fb, 67d0408bdeb7adfc7f14200660f2674931662b7c, ce3aad86a9b102df844d50eecd600ffd4f8f8f36, d3022803979c9b7cf2df5ac998011f0450c65927, 2e2ff20598bd12448968b037028969a1c95443fc, 116aaf3f6a7d72a930c3a4674be0e7074fb78a7a
  pr: https://github.com/AlekseiChirkov/orchestrail/pull/314

## Improvement Proposals (T-01)

### Do Now

None.

### Do Later

None.

### Optional

Add a controlled-clock case that expires during the final rename and verifies the timeout response and persistence of the complete generation.

## Contract Check

contract-format: exact

### Off-limits

| Constraint | Status |
| --- | --- |
| Preserve existing tracked consumer project files and existing unmanaged CodeGraph data. | PASS: Isolation, source snapshots, private cache and unmanaged-index fixtures preserve consumer data. |
| Do not weaken runtime permissions, provider publication policy, or the existing writer lease and deferral rules. | PASS: Deployment, release, cache and writer-lease fixtures preserve permissions and verified publication gating. |
| Exclude cross-root and out-of-scope source input and never include source, query or index content in telemetry. | PASS: Source-scope, navigation and telemetry fixtures enforce root, source and disclosure boundaries. |

### Invariants

| Invariant | Status |
| --- | --- |
| Every graph result belongs to the requested physical worktree and its verified current eligible source snapshot. | PASS: Physical-root, linked-worktree, freshness and denied-source fixtures constrain returned evidence. |
| Every managed writing process remains serialized under verified ownership through its last permitted write. | PASS: Install and cache race, cancellation and interrupted-writer fixtures preserve exclusive publication. |
| Existing project work can proceed through direct scoped search when graph setup or evidence is unavailable. | PASS: The deployed routing policy and helper failure fixtures preserve direct scoped search. |

### Acceptance Criteria

| Criterion | Status |
| --- | --- |
| Both staged and isolated live deployments resolve the managed helper from a fresh project. Deployment makes zero provider calls and the shipped instructions defer preparation until project work. | PASS: Isolated staged and live sync fixtures resolve both helper references with no sync-time provider calls. Native session ordering remains explicitly unverified. |
| The managed release and cache are verified, scoped to one physical root, and stay outside consumer worktrees except for existing Git writer-lease metadata. | PASS: Release integrity, cache, root identity and CLI probes passed on the verified local evidence scope. |
| The helper returns the specified bounded protocol and no stale, denied or unsafe source evidence after failure. | PASS: Frozen navigation and failure-injection tests cover bounded output, denial, stale evidence and timeout. |
| The paired search and four real platform runs meet the specified local evidence criteria. | PASS: Historical Linux/macOS arm64 and x64 functional observations and the measured paired workloads met the local evidence scope. |

## Code Review

### Findings

None.

### Summary

The first combined Linux run found one failing oracle check. Main alone passed.
The repair updates one graph-navigation resource row for the integrated helper,
then refreshes the existing exact guards. All 26 oracle cases and the source guard passed independent review on the corrected tree.

Independent review compared the replayed product files with the original reviewed
tree, checked the two conflict resolutions and ran targeted host tests. The full
Linux contract run validated the combined tree with a non-root account in a UTF-8
locale. The owner-authorized verification exception is recorded separately.

## Issue List

### Approved

None.

### Deferred

None.

## Fix-Tasks

fixes-created: complete
fixes-count: 0
Created: none

## Verification Exceptions

The owner authorized this closure with local evidence on 2026-12-11. Authenticated
Claude Code and Codex observations for AC-01 and the session-only portions of AC-02
through AC-05 remain unverified. No product behavior was removed from scope. The
specification and navigation runbook retain instructions for collecting those traces.

## Final Verification

verification-record: {"observed_at":"2026-12-11T15:07:01+00:00","provenance":"Clean Linux arm64 container, run locally without network as non-root with UTF-8. Exact replay independently reviewed.","coverage":"Full contract validator plus its CodeGraph release, scope, cache, navigation, deployment and acceptance checks. Authenticated session traces are outside this delivery's approved verification scope.","source_tips":{".":"116aaf3f6a7d72a930c3a4674be0e7074fb78a7a"},"commands":[{"argv":["bash","scripts/validate-contracts.sh"],"exit_code":0,"stdout":"[PASS] test_validator_runtime_characterization\n[PASS] test_validator_runtime_oracle\n\n=== Contract Validation ===\n  Passed: 929\n  Failed: 0\n  Skipped: 2\n\nAll required contracts valid.\n","stderr":"[WARN] Rules changed after VERSION; update the contract version before release.\n......\n----------------------------------------------------------------------\nRan 6 tests in 0.223s\n\nOK\n.........................\n----------------------------------------------------------------------\nRan 25 tests in 6.282s\n\nOK\n..\n----------------------------------------------------------------------\nRan 2 tests in 0.005s\n\nOK\n....\n----------------------------------------------------------------------\nRan 4 tests in 0.009s\n\nOK\n.....\n----------------------------------------------------------------------\nRan 5 tests in 5.547s\n\nOK\n...\n----------------------------------------------------------------------\nRan 3 tests in 0.935s\n\nOK\n..\n----------------------------------------------------------------------\nRan 2 tests in 0.243s\n\nOK\n..\n----------------------------------------------------------------------\nRan 2 tests in 0.478s\n\nOK\n.\n----------------------------------------------------------------------\nRan 1 test in 0.186s\n\nOK\n..\n----------------------------------------------------------------------\nRan 2 tests in 0.319s\n\nOK\n..\n----------------------------------------------------------------------\nRan 2 tests in 0.464s\n\nOK"}]}

Raw validator stdout SHA-256: d90e93c81b374e4538917f8c2281519df7f2ba80c2a13a7e3e6d2a1a9bb89334.

## Spec Sync

sync: complete
synced_at: 2026-12-11T21:07:35+06:00
deltas: 0 (implemented-differently: 0, not-implemented: 0, implemented-beyond: 0)
spec: .ai/specs/034-codegraph-project-navigation.md
note: The verified product requirements and criterion text remain as specified. Delivery Verification records the owner's local-only evidence exception and the unauthenticated observations still pending. The local relationship benchmark and all four pinned platform functional checks are recorded.
