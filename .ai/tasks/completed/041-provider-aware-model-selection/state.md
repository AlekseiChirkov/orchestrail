spec_path: .ai/specs/completed/041-provider-aware-model-selection.md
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
- flow: full — gate: 1fail 2fail 3fail 4pass. More than three files, new provider and recovery invariants and changed shipped selection behavior. No required database migration. The verified delivery child requires full Discovery.
- Integrate into main because origin advertises main as its default and no dev branch exists (source: GitHub repository and Git remote preflight).
- A temporary OpenAI fallback of gpt-6.3-astra with medium effort applies to this delivery only (source: user). Preserve permanent provider settings.
- Preserve legacy catalogs on read and bind provenance in version 2 per the reviewed Data Model. Unknown quality never becomes verified evidence (source: ADR-0015 and AC-20).
- Use offline fixture inputs for network cases and keep independent execution checks (source: Non-Functional Requirements and P7).

## Open Questions (batch)
None.

## Decomposition
- decomposition: complete
- subtasks: T-01, T-02, T-03, T-04, T-05, T-06, T-07, T-08

## Subtask Progress

T-01 | Catalog provenance | atomic-tests: green | atomic-execution: complete | atomic-validation: complete
  last_action: Both criteria met. 21 catalog tests passed twice and three frozen methods remain intact.
  target_files: tests/model-catalog.py, scripts/model-catalog.py
  blocker: none
  branch: feat/catalog-provenance
  base_branch: main
  base_commit: 702c3eeabac0a6b35fe5230527b7055d3ed0be8e
  commits: f4f00423f75e011244e48276081328490a0449df, ebf6f87811832cfea321a559f0653aaccb32a285, 6da663399e8f8f64abacea954aa50ca8a1f78d51
  pr: https://github.com/AlekseiChirkov/orchestrail/pull/395
  notes: context-packet: implementer none — unavailable
         tdd: smoke, contract — 3 tests, AC coverage 2/2
         tdd: red digest — AC-1 → test_versions_preserve_table_and_evidence. AC-2 → test_refresh_retains_provider_sources_without_quality_or_price, test_invalid_provider_source_preserves_catalog.
         tdd: red output — --model-catalog-only ran 21 tests, 10 failures and 1 error because version 2 was rejected before source validation.
         context-packet: implementer successor none — no-packet
         tdd: green — All 21 catalog tests passed, including three frozen cases.
         context-packet: validator none — unavailable
         verification: review T-01 check none — unavailable
         Independent full review PASS. Both criteria met. 21 catalog tests passed twice and three frozen methods remain intact.
T-02 | Offline catalog initialization | atomic-tests: green | atomic-execution: complete | atomic-validation: complete
  last_action: Both criteria met. 25 catalog tests passed twice and four frozen methods remain intact.
  target_files: tests/model-catalog.py, scripts/model-catalog.py, scripts/sync.sh, docs/model-catalog-seed.md
  blocker: none
  branch: feat/offline-catalog-seed
  base_branch: feat/catalog-provenance
  base_commit: 6da663399e8f8f64abacea954aa50ca8a1f78d51
  commits: 8f0ecfd6d1307f3aa270f0612d81b15e022427c7, ada02482ea748169b38a9b9d9be7471538f68bc7
  pr: https://github.com/AlekseiChirkov/orchestrail/pull/396
  notes: context-packet: implementer none — unavailable
         tdd: integration, contract — 4 tests, AC coverage 2/2
         tdd: red digest — AC-1 → test_seed_concurrent_first_use, test_seed_racing_owner. AC-2 → test_seed_preserves_owner, test_seed_failures.
         tdd: red output — --model-catalog-only -k test_seed ran 4 failures for missing initialize_catalog and --initialize.
         context-packet: implementer successor none — no-packet
         tdd: green — 25 catalog tests and sync shell syntax passed. Four frozen tests intact.
         context-packet: validator none — unavailable
         verification: review T-02 check none — unavailable
         Independent full review PASS. Both criteria met. 25 catalog tests passed twice and four frozen methods remain intact.
T-03 | Refresh candidate construction | atomic-tests: green | atomic-execution: complete | atomic-validation: complete
  last_action: Both criteria met. All 31 catalog tests passed and malformed release groups reject inherited dates.
  target_files: tests/model-catalog.py, scripts/catalog_sources.json, scripts/catalog_sources.py
  blocker: none
  branch: feat/catalog-source-validation
  base_branch: feat/offline-catalog-seed
  base_commit: ada02482ea748169b38a9b9d9be7471538f68bc7
  commits: e892f539682fd7c49a0901ef86ec0ffa47560566, 20e41921198062fdc7fc9c234598c20b08a24fcd, 9f9c2b6c7f217e6c319cf5f74efd0afa4f444911, 0fe69eb6003039dbd9b83d9d4c58a4a015b5d25d, 9f21134be7316b0b9e7959c26ebb9b451a4afcf8
  pr: https://github.com/AlekseiChirkov/orchestrail/pull/397
  notes: context-packet: implementer none — unavailable
         tdd: unit, contract — 4 tests, AC coverage 2/2
         tdd: red digest — AC-1 → test_invalid_provider, test_failed_quality, test_temporal_validation. AC-2 → test_complete_candidate.
         tdd: red output — --model-catalog-only CandidateTests ran four failures for missing candidate builder.
         context-packet: implementer successor none — no-packet
         tdd: test amended — test_failed_quality now exercises a registered timeout and asserts the fetch occurred. The original override assertion remains in test_unregistered_quality_is_never_requested. It failed against the initial builder because the unregistered URL was fetched.
         tdd: green — 30 catalog tests passed. Live in-memory extraction matched six registered releases.
         context-packet: validator none — unavailable
         AC-1 incomplete — important: changed OpenAI date markup incorrectly reuses the preceding release date, masking malformed or future evidence. Reproduced with a future h4 and an invalid date variant. Both assigned March 17, 2026 to the next release. verification: review T-03 check none — unavailable
         Owner authorized repeat cycles after failed review for this delivery. Preserve all existing tests and history. Regression scope: require a verified date for each release group.
         tdd: contract regression — AC coverage 2/2 including retained test_complete_candidate
         tdd: red digest — test_release_cannot_inherit_another_date
         tdd: red output — CandidateTests ran 6, 5 failing subcases because missing and malformed release dates did not raise ValueError.
         context-packet: implementer successor none — no-packet
         tdd: green — All 31 catalog tests passed including missing and malformed dates. Six live records verified.
         context-packet: validator none — unavailable
         verification: review T-03 check none — unavailable
         Independent full review PASS. Both criteria met. All 31 catalog tests passed and malformed release groups reject inherited dates.
T-04 | Background refresh | atomic-tests: green | atomic-execution: complete | atomic-validation: complete
  last_action: Both acceptance criteria passed including interrupted marker retry. Verified 36 tests.
  target_files: tests/model-catalog.py, scripts/model-catalog.py, scripts/catalog_refresh.py
  blocker: none
  branch: feat/background-catalog-refresh
  base_branch: feat/catalog-source-validation
  base_commit: 9f21134be7316b0b9e7959c26ebb9b451a4afcf8
  commits: 4707418df96df9476ecf41fc0cea1dfa772a0311, 866081a4a8b42eb3ceae388fedc8c3e5106dcbaa, 4bce70bfb2ba78b7aa01a9d8c6f7d8905541248a, e22b6fb0325c1d9d4ce766fa534d67ef59c6f3a4
  pr: https://github.com/AlekseiChirkov/orchestrail/pull/398
  notes: context-packet: implementer none — unavailable
         tdd: integration, smoke, contract — 4 tests, AC coverage 2/2
         tdd: red digest — AC-1 → test_due_lookup. AC-2 → test_failed_worker_retry, test_owner_update, test_unusable_lookup.
         tdd: red output — --model-catalog-only ran 35 tests, 4 failures for unsupported --workflow-lookup and --allow-network.
         context-packet: implementer successor none — no-packet
         tdd: green — All 35 offline tests passed, including four frozen workflow cases.
         context-packet: validator none — unavailable
         Important finding: AC-15/19: interruption during pending marker creation can prevent all future refreshes. verification: review T-04 check none — unavailable
         Retain earlier tests and history. Owner approved defect correction and independent revalidation for this delivery.
         tdd: integration regression — AC-15 and AC-19
         tdd: red digest — test_interrupted_marker_allows_retry
         tdd: red output — retry failed instead of scheduled after SIGXFSZ with preserved catalog.
         context-packet: implementer successor none — no-packet
         tdd: green — Interrupted marker retry and all 36 tests passed twice.
         context-packet: validator none — unavailable
         verification: review T-04 check none — unavailable
         Independent full review PASS. Both acceptance criteria passed including interrupted marker retry. Verified 36 tests.
T-05 | Provider fallback policy | atomic-tests: green | atomic-execution: complete | atomic-validation: complete
  last_action: All three criteria met. Provider-bound fallback and session restrictions verified.
  target_files: tests/model-selection.py, scripts/model_selection.py, scripts/model-catalog.py
  blocker: none
  branch: feat/provider-fallback-policy
  base_branch: feat/background-catalog-refresh
  base_commit: e22b6fb0325c1d9d4ce766fa534d67ef59c6f3a4
  commits: cb446cb7a1fb491aab6eca7ea946009b8ca9a240, a67a7da79ecd062c93a0ccdf5fb51df980a5fdc4
  pr: https://github.com/AlekseiChirkov/orchestrail/pull/399
  notes: context-packet: implementer none — unavailable
         tdd: unit, CLI contract — 8 tests, AC coverage 3/3
         tdd: red digest — AC-1 → test_provider_precedence, test_legacy_default, test_invalid_configuration. AC-2 → test_route_restrictions, test_verified_priority, test_required_support. AC-3 → test_session_decision, test_seed_cli.
         tdd: red output — --model-selection-only failed 8 cases for missing automatic API and CLI options.
         context-packet: implementer successor none — no-packet
         tdd: green — Selection 32/32, catalog 36/36 and plan 26/26 passed. Eight frozen tests retained.
         context-packet: validator none — unavailable
         verification: review T-05 check none — unavailable
         Independent full review PASS. All three criteria met. Provider-bound fallback and session restrictions verified.
T-06 | Selection persistence | atomic-tests: green | atomic-execution: complete | atomic-validation: complete
  last_action: All three criteria met. 36 plan tests passed twice, 36 catalog tests passed, six frozen cases intact and four policy results round-tripped across sessions.
  target_files: scripts/model_plan.py, scripts/selection_checkpoint.py, scripts/delivery-session.py, tests/model-plan.py
  blocker: none
  branch: feat/selection-checkpoint-recovery
  base_branch: feat/provider-fallback-policy
  base_commit: a67a7da79ecd062c93a0ccdf5fb51df980a5fdc4
  commits: dfcc0defabbf04eca44680404d91d82126996c2f, 206910a76296620e99573b8ebef2ed6b59564fa0
  pr: https://github.com/AlekseiChirkov/orchestrail/pull/400
  notes: context-packet: implementer none — unavailable
         tdd: integration, smoke, contract — 6 tests, AC coverage 3/3
         tdd: red digest — AC-1 → test_recovery, test_divergence. AC-2 → test_writer, test_marker. AC-3 → test_restart, test_scope.
         tdd: red output — 6 failures in --model-plan-only CheckpointTests. Missing lease actions and reserved marker support.
         context-packet: implementer successor none — no-packet
         tdd: green — 36 plan, 36 catalog, 57 delivery state and two handoff tests passed. Six frozen cases intact, four added.
         context-packet: validator none — unavailable
         verification: review T-06 check none — unavailable
         Independent full review PASS. All three criteria met. 36 plan tests passed twice, 36 catalog tests passed, six frozen cases intact and four policy results round-tripped across sessions.
T-07 | Dispatch eligibility | atomic-tests: green | atomic-execution: complete | atomic-validation: complete
  last_action: All three criteria met. Dispatch rechecks current evidence, omits inherited overrides and prevents duplicate launches. 75 focused tests passed.
  target_files: scripts/delivery-session.py, scripts/model-catalog.py, scripts/model_plan.py, scripts/selection_checkpoint.py, tests/model-plan.py
  blocker: none
  branch: feat/provider-dispatch-eligibility
  base_branch: feat/selection-checkpoint-recovery
  base_commit: 206910a76296620e99573b8ebef2ed6b59564fa0
  commits: 6570b814bbda600ca5822ddedb152b60656e781a, 7acc584b795c08ceba209e7dd9eeff4f16b82059
  pr: https://github.com/AlekseiChirkov/orchestrail/pull/401
  notes: context-packet: implementer none — unavailable
         tdd: integration — 5 tests, AC coverage 3/3
         tdd: red digest — AC-1 → test_dispatch_drift, test_named_support. AC-2 → test_dispatch_receipt. AC-3 → test_interrupted_dispatch, test_marker_cli.
         tdd: red output — 5 failures in 41 plan tests. Missing session actions and legacy CLI accepted reserved marker.
         context-packet: implementer successor none — no-packet
         tdd: green — Plan 43 and selection 32 passed. Recheck current evidence and reserve one launch per leaf across providers.
         context-packet: validator none — unavailable
         tdd: test amended — CheckpointTests.setUp — use UTC for the stored observation because local dates can differ from the UTC dispatch fixture around midnight. Assertions unchanged.
         verification: review T-07 check none — unavailable
         Independent full review PASS. All three criteria met. Dispatch rechecks current evidence, omits inherited overrides and prevents duplicate launches. 75 focused tests passed.
T-08 | Workflow integration | atomic-tests: green | atomic-execution: complete | atomic-validation: complete
  last_action: All three criteria verified. Active-provider writes and independent dispatch evidence passed 145 focused tests. Full validation passed 920 checks with two local hygiene skips.
  target_files: tests/model-workflow.py, docs/MODEL-CATALOG.md, rules/contract-model-reasoning.md, rules/contract-model-selection.md, workflows/atomic-execution.md, workflows/discovery-finalize.md, workflows/execution-execute.md, workflows/spec-run.md, tests/fixtures/validator-runtime/inventory-amendment.json, tests/fixtures/validator-runtime/source_guard.py, tests/fixtures/validator-runtime/source_guard_exceptions.json, tests/validator-runtime-oracle.py, workflows/discovery-select-model.md
  blocker: none
  branch: feat/provider-selection-workflows
  base_branch: feat/provider-dispatch-eligibility
  base_commit: 7acc584b795c08ceba209e7dd9eeff4f16b82059
  commits: 2e52b936ad50350b02601c237d8838e1dc09c277, 448a34d61fd1f6c9e2cd659e2465f440a94b2388, 97f56e5820b04d46c3958fbbd08ba3eeedd88375, a1a3e882dd8e5f4381863b15f837ed695fe5e924, 94bff795cc398bf40bafcbb5b8f72d3941af353b
  pr: https://github.com/AlekseiChirkov/orchestrail/pull/402
  notes: context-packet: implementer none — unavailable
         tdd: smoke, contract — AC coverage 3/3
         tdd: red digest — AC-1 → test_provider_checkpoint_completion. AC-2 → test_offline_provider_workflow. AC-3 → test_provider_dispatch_readers and existing validation gates.
         tdd: red output — All three failed for missing @session-default, --workflow-lookup and selection-dispatch. Reproduced with python3 tests/model-workflow.py -k provider.
         context-packet: implementer successor none — no-packet
         tdd: green — 144 offline tests, instruction checks, lint and context budgets passed. Guard and oracle showed stale dependencies before reviewed updates to 13 calls and 58 resource groups. 25 guard, 5 external and 27 oracle checks passed.
         context-packet: validator none — unavailable
         The standalone tiering suite forces system Python 3.9.6 here. Four deployment cases also fail against the original base. An isolated copy with Python 3.13 and physical TMPDIR passed 288 cases, then the two missing /usr/bin/bash fixture paths passed with /bin/bash. No tracked fixture path changes.
         tdd: test amended — validator inventory and nested source guard — additions to model suites changed fixture resources and source fingerprints. Reviewed 13 new calls and 58 resource groups. Frozen model scenarios, expressions and outcome checks unchanged.
         Important finding: AC3 failed. The full validator on 448a34d6 found no explicit provider column mapping and bulk write guarantee (scripts/validate-contracts.sh:1935). Keep the assertion intact. verification: review T-08 check none — unavailable
         Retain earlier tests and history. Owner approved defect correction and independent revalidation for this delivery.
         tdd: contract regression — AC-3
         tdd: red digest — test_bulk_writes_active_provider_column supplements the original bulk validator.
         tdd: red output — python3 tests/model-workflow.py -k bulk_writes_active_provider_column failed with 0 != 1. Missing provider mapping.
         context-packet: implementer successor none — no-packet
         tdd: green — 145 offline cases, workflow instructions, context, original bulk assertion, guard and all 57 guard and oracle regression checks passed.
         context-packet: validator none — unavailable
         tdd: test amended — refresh changed resource and selector digests after the new mapping regression. No new exceptions. Full run started on 448a34d6 is failed evidence only because checks continued during repairs.
         Independent AST comparison preserved prior tests. The original bulk validation expression matches and 145 focused cases passed independently. Pending full rerun.
         verification: review T-08 check none — unavailable
         Independent full review PASS. All three criteria verified. Active-provider writes and independent dispatch evidence passed 145 focused tests. Full validation passed 920 checks with two local hygiene skips.

## Execution Report
- T-01: reviewed — Catalog provenance. Both criteria met. 21 catalog tests passed twice and three frozen methods remain intact.
- T-02: reviewed — Offline catalog initialization. Both criteria met. 25 catalog tests passed twice and four frozen methods remain intact.
- T-03: reviewed — Refresh candidate construction. Both criteria met. All 31 catalog tests passed and malformed release groups reject inherited dates.
- T-04: reviewed — Background refresh. Both acceptance criteria passed including interrupted marker retry. Verified 36 tests.
- T-05: reviewed — Provider fallback policy. All three criteria met. Provider-bound fallback and session restrictions verified.
- T-06: reviewed — Selection persistence. All three criteria met. 36 plan tests passed twice, 36 catalog tests passed, six frozen cases intact and four policy results round-tripped across sessions.
- T-07: reviewed — Dispatch eligibility. All three criteria met. Dispatch rechecks current evidence, omits inherited overrides and prevents duplicate launches. 75 focused tests passed.
- T-08: reviewed — Workflow integration. All three criteria verified. Active-provider writes and independent dispatch evidence passed 145 focused tests. Full validation passed 920 checks with two local hygiene skips.

No blocked, deferred or skipped work. Three independent reviews required additive fixes for source dates, interruption recovery and bulk mapping. Earlier evidence is retained above.
spec-run: proposals retained for post-delivery review. No proposals to apply.

## Model Selection
selection: complete
execution_override: On 2026-12-19 the owner explicitly withdrew named intent for all eight leaves of this task and authorized normal session workers with no model or effort override. Blank active cells are intentional under this task-only exception. The original recommendations and scores below are historical only. No named model is authorized by this record. Actual identity and effort remain unknown.
provider: openai
catalog: isolated XDG_CONFIG_HOME/orchestrail/model-catalog.md (absent, refresh date unknown)
support: list_agent_models on 2026-12-19 exposed gpt-6.3-astra and medium effort. Context and tool availability for the model remain unknown. Owner authorized this temporary recommendation only. No independent quality, trait, cost or optimality evidence. No verified eligible candidates. Recommendation precedes design. All rows require fresh execution resolution. Requested, resolved and actual execution identities and actual effort remain unknown.
scores: C,A,V,R,Ver,Crit,RW in order. All rows use core-invariant floor 5 and heavy-reasoning. Medium is the supported owner preference for this fallback, independent of the quality score.
- T-01 | model: openai/gpt-6.3-astra | confidence: preliminary | effort: medium (owner preference, observed supported) | scores: 4,2,3,4,3,4,3 | unknown: catalog, quality, traits, context, tools, cost | description_sha256: b7713518b649e0793d90a485ea56fccaaa2eb52e1d61efb25a000988680889a3 | row_sha256: 2bcfbeccb73440e3bfd92dc9a967bde9f631b0dcfe17347639aa29ac7c22b8b8
- T-02 | model: openai/gpt-6.3-astra | confidence: preliminary | effort: medium (owner preference, observed supported) | scores: 4,2,3,5,3,4,4 | unknown: catalog, quality, traits, context, tools, cost | description_sha256: aed6f36b64e1696d9dbcf9a7586073fd96a853fca812f13b6b1af4d0d7910d2b | row_sha256: dc9b0663c8d29bd924e0c0124920a9439d4024c830b6a4b0b2dd0f01f68bc7f7
- T-03 | model: openai/gpt-6.3-astra | confidence: preliminary | effort: medium (owner preference, observed supported) | scores: 4,3,5,5,3,5,4 | unknown: catalog, quality, traits, context, tools, cost | description_sha256: b43e16070f376ddf524242a18e66978095679a44b9fb5bfb783ee3967f237aa1 | row_sha256: a6375cd1e34d14429948f40aaf7b7d43e44077ea27997605264c512a50b7a7e6
- T-04 | model: openai/gpt-6.3-astra | confidence: preliminary | effort: medium (owner preference, observed supported) | scores: 4,3,4,5,3,5,5 | unknown: catalog, quality, traits, context, tools, cost | description_sha256: 879a5c3d45bbc9a86666bbc0030ef886989c79337ed1e323e6bc320cf5a600c4 | row_sha256: f800adf2d86969940b5cc8754cf3eed77a034495c8ec187891c642750fbc99f9
- T-05 | model: openai/gpt-6.3-astra | confidence: preliminary | effort: medium (owner preference, observed supported) | scores: 4,2,3,4,3,5,4 | unknown: catalog, quality, traits, context, tools, cost | description_sha256: 92bd32b055512904267c503a63fb4a6c4a01b62eb6ff4eb4169cf5ad253cc20c | row_sha256: 1bb6ec37aec78e16c8d28cc2b2f5a3ea19997c5ea9b300eba1c02bc2bb974cb9
- T-06 | model: openai/gpt-6.3-astra | confidence: preliminary | effort: medium (owner preference, observed supported) | scores: 4,3,4,5,3,5,5 | unknown: catalog, quality, traits, context, tools, cost | description_sha256: e981544a830f4686ddec8b54d4db59351986da494324a7380cea94cdbedd6d6e | row_sha256: ce20bf3bbd03ec453a6e639edb80f990f151b1a2f0173212d6f4a3da7afbdba4
- T-07 | model: openai/gpt-6.3-astra | confidence: preliminary | effort: medium (owner preference, observed supported) | scores: 4,3,4,5,3,5,5 | unknown: catalog, quality, traits, context, tools, cost | description_sha256: 303b25476694a557a4d5950d26a3b1a126f5d37951706653b7c2a9f085282188 | row_sha256: 1eb2f38057ccd073b92675f339ba7e22e29abc0ee4b8e993cd354076ded1e177
- T-08 | model: openai/gpt-6.3-astra | confidence: preliminary | effort: medium (owner preference, observed supported) | scores: 4,3,4,4,3,5,4 | unknown: catalog, quality, traits, context, tools, cost | description_sha256: af3fc900366a17a8564842ba7afae8006853d873a76bd1d3ecb49c2cbac2144a | row_sha256: 1307f9f0bc85f2581a9bc335cd5b64e807fd9ebdf1a39b75787bdb3a9da846c1

## Contract Check
contract-format: exact

### Invariants
| Invariant | Status |
|---|---|
| Every selected route belongs to the observed live provider and respects owner restrictions. | PASS: test_provider_precedence, test_route_restrictions and test_dispatch_drift |
| Unverified catalog data cannot authorize execution. | PASS: test_verified_priority, test_required_support and test_named_support |
| A partial update or unknown dispatch outcome prevents a new dispatch. | PASS: test_divergence and test_interrupted_dispatch |
| Unrelated provider fields and legacy named IDs remain intact. | PASS: test_marker and test_marker_cli |

### Acceptance Criteria
| Criterion | Status |
|---|---|
| AC-01 (REQ-01, REQ-02): Given both provider configurations, when each harness selects the same complexity in separate runs, then it chooses only its own profile or provider default. | PASS: test_provider_precedence, test_offline_provider_workflow |
| AC-02 (REQ-03, REQ-11): Given legacy fallback and a mixed-provider plan, when the other provider selects, then legacy settings and unrelated provider values remain unchanged. | PASS: test_legacy_default, test_marker |
| AC-03 (REQ-04, REQ-08): Given an initially missing catalog, after a valid seed with no eligible candidate is installed, and a permitted active-provider fallback, when bulk selection runs, then every leaf records a preliminary fallback and its missing evidence without asking the owner. | PASS: test_seed_cli, test_offline_provider_workflow |
| AC-04 (REQ-05, REQ-06, REQ-07, REQ-08): Given no usable catalog or active-provider fallback and an observed permitted session-default route, when bulk selection and execution run, then all leaves persist explicit preliminary session-default decisions, execution uses that provider's default without a model override, and actual model remains unknown until observed. | PASS: test_session_decision, test_dispatch_receipt |
| AC-05 (REQ-09, REQ-10): Given an unknown or prohibited session-default route and no eligible named model, when selection runs, then it blocks with the specific missing or contradictory fact and never chooses another provider's model. | PASS: test_route_restrictions, test_session_decision |
| AC-06 (REQ-10): Given a known-incompatible configured model and a permitted session default, when selection runs, then it skips the incompatible model and chooses the default without prompting. | PASS: test_required_support |
| AC-07 (REQ-11, REQ-12): Given a crash before or after selection persistence, when the workflow resumes, then it preserves unrelated plan fields, produces one valid decision per leaf and does not duplicate execution. | PASS: test_restart, test_recovery, test_interrupted_dispatch |
| AC-09 (REQ-05, REQ-09): Given a model-specific allowlist or exclusion and an unobserved default identity, when selection is attempted, then it blocks; with an observed permitted identity and route, it selects the default. | PASS: test_route_restrictions |
| AC-10 (REQ-03, REQ-05, REQ-11, REQ-12): Given a legacy profile for another provider and a same-provider legacy default, when selection runs, then it chooses that default; given a crash between plan and checkpoint writes or an active concurrent writer, then no partial state is dispatched and recovery reconciles both artifacts; an unknown prior dispatch outcome blocks a second dispatch. | PASS: test_legacy_default, test_writer, test_recovery, test_interrupted_dispatch |
| AC-11 (REQ-06, REQ-11): Given an existing plan cell containing the valid explicit model ID `session-default`, when the updated reader resolves it, then it retains that explicit ID; `@session-default` alone denotes the new route. | PASS: test_marker_cli |
| AC-12 (REQ-04, REQ-09): Given an eligible configured named fallback and unknown session-default support, when selection runs, then it selects the named fallback without requiring session-default evidence. | PASS: test_required_support, test_provider_precedence |
| AC-13 (REQ-13, REQ-17): Given no catalog and a writable configuration directory, when the first workflow starts offline, then a validated bundled seed containing both providers is installed and no catalog entry alone authorizes execution. | PASS: test_seed_concurrent_first_use, test_offline_provider_workflow |
| AC-14 (REQ-14, REQ-15): Given a valid catalog at least 14 days old, when a workflow starts and refresh produces a fully valid candidate with dated sources, then selection continues without waiting and the candidate atomically replaces the cache after validation. | PASS: test_due_lookup, test_complete_candidate |
| AC-15 (REQ-15, REQ-16): Given an existing valid catalog, when refresh encounters an outage, malformed or future-dated evidence, concurrent lock, process interruption or failed replacement, then the original bytes remain usable, selection continues and the failure is reported or recorded for the next invocation. | PASS: test_failed_worker_retry, test_interrupted_marker_allows_retry, test_owner_update |
| AC-16 (REQ-13, REQ-16): Given a missing catalog and an unwritable directory or unavailable seed, when selection runs, then initialization reports its failure, creates no partial catalog and uses an otherwise permitted fallback or session default. | PASS: test_seed_failures, test_unusable_lookup, test_offline_provider_workflow |
| AC-17 (REQ-13, REQ-15, REQ-16): Given an existing valid owner catalog, when Orchestrail is installed or starts offline, then the seed does not overwrite it; a corrupt existing catalog is preserved and reported. | PASS: test_seed_preserves_owner |
| AC-18 (REQ-13, REQ-15): Given simultaneous initialization, refresh or owner creation, when competing operations run, then the shared lock and no-replace initialization expose only a complete validated catalog, and initialization never overwrites an owner-created catalog; a later valid refresh may replace it. | PASS: test_seed_racing_owner, test_seed_concurrent_first_use, test_owner_update |
| AC-19 (REQ-14, REQ-15, REQ-16): Given a seed whose catalog refresh date is 14 or more days old, when a workflow starts, then refresh is scheduled; when replacement is interrupted, the catalog and its embedded refresh timestamp remain a matching old or new version. Invalid or future dates cause fallback with preserved bytes. | PASS: test_due_lookup, test_failed_worker_retry |
| AC-20 (REQ-15, REQ-17): Given registered provider sources and no independent quality source, when refresh constructs a schema-valid candidate with both providers and null quality, then installation succeeds but those entries cannot qualify as verified recommendations without independent quality and current runtime evidence. | PASS: test_complete_candidate, test_verified_priority |
| AC-21 (REQ-15, REQ-16): Given a candidate dated today with no future source evidence and an installed catalog no newer than today, when refresh validates it, then the temporal check passes; a candidate dated before today or with future source evidence is rejected without replacing the installed bytes. | PASS: test_temporal_validation, test_release_cannot_inherit_another_date |
| AC-08 (REQ-02, REQ-03): Given both legacy and provider-specific settings, when the same provider has both, then its provider-specific profile or default is selected and legacy settings remain usable by their own provider. | PASS: test_provider_precedence |
| AC-22 (REQ-02, REQ-04, REQ-05, REQ-10): Given a profile with unknown required tool support and an eligible provider default, select the provider default. With missing required execution evidence for both and null seed quality, select a permitted session default. An explicit owner request never silently changes to that route. | PASS: test_required_support, test_named_support |
| AC-23 (REQ-07, REQ-09, REQ-12): Given provider drift, revoked permission or a restart between selection and execution with two different individually permitted observed defaults or a missing observed_default field, execution stops for reselection without dispatching a worker. | PASS: test_dispatch_drift, test_interrupted_dispatch |
| AC-24 (REQ-02, REQ-03, REQ-11): Given provider-only settings and an invalid inactive section, retain the valid active default and report the error. Reject an active ID of `@session-default` or an unknown provider key without modifying the file. | PASS: test_invalid_configuration |
| AC-25 (REQ-06, REQ-07): Given configurable effort and a complete permitted session-default checkpoint, full Discovery accepts null effort and dispatch omits both model and effort overrides. | PASS: test_provider_checkpoint_completion, test_dispatch_receipt |
| AC-26 (REQ-13, REQ-15, REQ-16): With null price and quality, the installed seed and refresh retain validated per-model source URLs, dates and IDs. A mismatched ID or failure of a configured independent source leaves existing bytes unchanged. | PASS: test_failed_quality, test_invalid_provider, test_complete_candidate |

### Off-limits
| Constraint | Status |
|---|---|
| Do not overwrite owner configuration or a corrupt catalog during initialization. | PASS: test_seed_preserves_owner and test_seed_racing_owner |
| Do not bypass explicit request eligibility or use paid comparisons. | PASS: test_unsupported_request_stops_visibly_without_undeclared_or_unauthorized_fallback and test_named_support. Public release sources only. |
| Do not weaken existing acceptance assertions or rewrite historical decisions. | PASS: Reviewed original assertions and additive regressions against the starting revision. Historical decisions retained. |

### Check Findings
The original full run started at 448a34d6 failed the existing explicit-column check (919 passed, one failed, two skipped). The working tree changed during correction. The independent replacement run on a1a3e882 passed the same check unchanged and all required checks. No open failures.
verification: review task contract none — unavailable

## Code Review

### Findings
(none)

### Summary
Independent review covered the complete stack, all leaf histories and tests. No critical, important or optional findings remain. Manual inspection followed unavailable scoped navigation. The isolated tiering suite uses a Linux interpreter layout. The parent reproduced the baseline problem and verified the cases with temporary macOS interpreter paths. Two private hygiene checks require an absent local pattern file. Version publication is outside this delivery.
verification: review task review none — unavailable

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

## Final Verification
verification-record: {"observed_at":"2026-12-20T00:53:25+06:00","provenance":"Parent executed the native full validator on the committed product tip following independent atomic reviews. A separate reviewer repeated the focused checks. Repeated the full native suite after the decision and knowledge commit.","coverage":"Full product stack on macOS with Python 3.13.18, including catalog, refresh, fallback, lease, dispatch, workflow and validator inventories. Private hygiene pattern file unavailable. No Linux runner or live paid evaluation.","source_tips":{".":"94bff795cc398bf40bafcbb5b8f72d3941af353b"},"commands":[{"argv":["bash","scripts/validate-contracts.sh"],"exit_code":0,"stdout":"Passed: 920 Failed: 0 Skipped: 2. All required contracts valid.","stderr":"[WARN] Rules changed after VERSION; update the contract version before release."}]}

## Spec Sync
sync: complete
synced_at: 2026-12-20T00:53:44.866425+06:00
deltas: 0 (implemented-differently: 0, not-implemented: 0, implemented-beyond: 0)
spec: .ai/specs/041-provider-aware-model-selection.md

All 17 requirements and 26 criteria matched. Retained the approved wording and added only the completion header.

## Solution Design

### Variants

→ archived to state-archive.md

### Decision
Keep the CLI and its sibling modules as the single decision boundary. Validate legacy reads separately from version 2 publication. Use a shared catalog lock for offline no-replace initialization and a detached, permission-aware refresh worker for due lookups. Validate registered HTTPS sources and atomically replace the complete catalog with its timestamp. Keep the last usable snapshot on failure. Resolve named and inherited routes with the same provider evidence. Use an explicit reserved marker and recover both files by exact hashes under the existing Git lease. Recheck authorization and the previous dispatch result before execution.
adr: ADR-0051 (Accepted) — .ai/adr/0051-task-041-provider-aware-selection.md

### Autonomous Decision
| Variant | Simplicity | Reversibility | Codebase fit | Testability | Blast radius | Total |
|---|---|---|---|---|---|---|
| Offline helpers and detached refresh | 4 | 5 | 5 | 5 | 4 | 23 |
| Persistent routing service | 1 | 2 | 1 | 3 | 1 | 8 |

**Winner:** Offline helpers and detached refresh preserve offline operation and isolate network failures.
**Anti-overengineering check:** passed. Background execution and recoverable publication solve explicit requirements.
**Evidence:** P2, P3, P4, P6, ADR-0015 and the reviewed catalog and checkpoint contracts.

### Scope
#### In
Seed installation, verified source registry, nonblocking refresh, provider-specific fallback and eligibility, plan readers, recoverable checkpoints, tests and operating guidance.
#### Out
Paid comparisons, provisioning, live credential collection and relaxing owner or provider constraints.

### Rejected

→ archived to state-archive.md

### Off-limits
- Do not overwrite owner configuration or a corrupt catalog during initialization.
- Do not bypass explicit request eligibility or use paid comparisons.
- Do not weaken existing acceptance assertions or rewrite historical decisions.

### Invariants
- Every selected route belongs to the observed live provider and respects owner restrictions.
- Unverified catalog data cannot authorize execution.
- A partial update or unknown dispatch outcome prevents a new dispatch.
- Unrelated provider fields and legacy named IDs remain intact.

### Acceptance Criteria
- AC-01 (REQ-01, REQ-02): Given both provider configurations, when each harness selects the same complexity in separate runs, then it chooses only its own profile or provider default.
- AC-02 (REQ-03, REQ-11): Given legacy fallback and a mixed-provider plan, when the other provider selects, then legacy settings and unrelated provider values remain unchanged.
- AC-03 (REQ-04, REQ-08): Given an initially missing catalog, after a valid seed with no eligible candidate is installed, and a permitted active-provider fallback, when bulk selection runs, then every leaf records a preliminary fallback and its missing evidence without asking the owner.
- AC-04 (REQ-05, REQ-06, REQ-07, REQ-08): Given no usable catalog or active-provider fallback and an observed permitted session-default route, when bulk selection and execution run, then all leaves persist explicit preliminary session-default decisions, execution uses that provider's default without a model override, and actual model remains unknown until observed.
- AC-05 (REQ-09, REQ-10): Given an unknown or prohibited session-default route and no eligible named model, when selection runs, then it blocks with the specific missing or contradictory fact and never chooses another provider's model.
- AC-06 (REQ-10): Given a known-incompatible configured model and a permitted session default, when selection runs, then it skips the incompatible model and chooses the default without prompting.
- AC-07 (REQ-11, REQ-12): Given a crash before or after selection persistence, when the workflow resumes, then it preserves unrelated plan fields, produces one valid decision per leaf and does not duplicate execution.
- AC-09 (REQ-05, REQ-09): Given a model-specific allowlist or exclusion and an unobserved default identity, when selection is attempted, then it blocks; with an observed permitted identity and route, it selects the default.
- AC-10 (REQ-03, REQ-05, REQ-11, REQ-12): Given a legacy profile for another provider and a same-provider legacy default, when selection runs, then it chooses that default; given a crash between plan and checkpoint writes or an active concurrent writer, then no partial state is dispatched and recovery reconciles both artifacts; an unknown prior dispatch outcome blocks a second dispatch.
- AC-11 (REQ-06, REQ-11): Given an existing plan cell containing the valid explicit model ID `session-default`, when the updated reader resolves it, then it retains that explicit ID; `@session-default` alone denotes the new route.
- AC-12 (REQ-04, REQ-09): Given an eligible configured named fallback and unknown session-default support, when selection runs, then it selects the named fallback without requiring session-default evidence.
- AC-13 (REQ-13, REQ-17): Given no catalog and a writable configuration directory, when the first workflow starts offline, then a validated bundled seed containing both providers is installed and no catalog entry alone authorizes execution.
- AC-14 (REQ-14, REQ-15): Given a valid catalog at least 14 days old, when a workflow starts and refresh produces a fully valid candidate with dated sources, then selection continues without waiting and the candidate atomically replaces the cache after validation.
- AC-15 (REQ-15, REQ-16): Given an existing valid catalog, when refresh encounters an outage, malformed or future-dated evidence, concurrent lock, process interruption or failed replacement, then the original bytes remain usable, selection continues and the failure is reported or recorded for the next invocation.
- AC-16 (REQ-13, REQ-16): Given a missing catalog and an unwritable directory or unavailable seed, when selection runs, then initialization reports its failure, creates no partial catalog and uses an otherwise permitted fallback or session default.
- AC-17 (REQ-13, REQ-15, REQ-16): Given an existing valid owner catalog, when Orchestrail is installed or starts offline, then the seed does not overwrite it; a corrupt existing catalog is preserved and reported.
- AC-18 (REQ-13, REQ-15): Given simultaneous initialization, refresh or owner creation, when competing operations run, then the shared lock and no-replace initialization expose only a complete validated catalog, and initialization never overwrites an owner-created catalog; a later valid refresh may replace it.
- AC-19 (REQ-14, REQ-15, REQ-16): Given a seed whose catalog refresh date is 14 or more days old, when a workflow starts, then refresh is scheduled; when replacement is interrupted, the catalog and its embedded refresh timestamp remain a matching old or new version. Invalid or future dates cause fallback with preserved bytes.
- AC-20 (REQ-15, REQ-17): Given registered provider sources and no independent quality source, when refresh constructs a schema-valid candidate with both providers and null quality, then installation succeeds but those entries cannot qualify as verified recommendations without independent quality and current runtime evidence.
- AC-21 (REQ-15, REQ-16): Given a candidate dated today with no future source evidence and an installed catalog no newer than today, when refresh validates it, then the temporal check passes; a candidate dated before today or with future source evidence is rejected without replacing the installed bytes.
- AC-08 (REQ-02, REQ-03): Given both legacy and provider-specific settings, when the same provider has both, then its provider-specific profile or default is selected and legacy settings remain usable by their own provider.
- AC-22 (REQ-02, REQ-04, REQ-05, REQ-10): Given a profile with unknown required tool support and an eligible provider default, select the provider default. With missing required execution evidence for both and null seed quality, select a permitted session default. An explicit owner request never silently changes to that route.
- AC-23 (REQ-07, REQ-09, REQ-12): Given provider drift, revoked permission or a restart between selection and execution with two different individually permitted observed defaults or a missing observed_default field, execution stops for reselection without dispatching a worker.
- AC-24 (REQ-02, REQ-03, REQ-11): Given provider-only settings and an invalid inactive section, retain the valid active default and report the error. Reject an active ID of `@session-default` or an unknown provider key without modifying the file.
- AC-25 (REQ-06, REQ-07): Given configurable effort and a complete permitted session-default checkpoint, full Discovery accepts null effort and dispatch omits both model and effort overrides.
- AC-26 (REQ-13, REQ-15, REQ-16): With null price and quality, the installed seed and refresh retain validated per-model source URLs, dates and IDs. A mismatched ID or failure of a configured independent source leaves existing bytes unchanged.
