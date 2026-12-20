spec_path: .ai/specs/completed/038-testing-method-integration.md
contract_version: 0.9.0
flow: full

## Phases
- discovery: complete
- execution: complete
- validation: complete
- finalization: complete

## Task Analysis

The existing parent verifies Git trees and publication attempts but does not bind a project test policy or require proof for every applicable behavior on that tree. Preserve the original single writer and existing verification and TDD paths. Distinguish collection, assertion and infrastructure failures. Keep private references outside the candidate and run log. The comparison uses separate contexts and synthetic data on isolated copies.

### Assumptions
- flow: full — gate: 1fail 2fail 3fail 4pass. More than three files, new independent evidence requirements and changed publication behavior. No database migration. Fresh owned delivery requires full Discovery.
- Use main because it is the authoritative default branch and dev is absent.
- The parent repository has no active method declaration. This delivery retains the legacy execution path. Exercise new obligations on enabled fixture deliveries.
- The pilot evaluator freezes both tasks and native interfaces before enrollment. Use the local InvestAI revision and installed comparison sources. Missing token counts constrain conclusions under P9 and the measurement protocol.
- No live credentials, payments, faults in production or changes in the consumer checkout. No broader adoption decision.

## Open Questions (batch)
None.

## Decomposition
- decomposition: complete
- subtasks: T-01, T-02, T-03, T-04, T-05, T-06, T-07

## Subtask Progress

T-01 | Policy admission | atomic-tests: green | atomic-execution: complete | atomic-validation: complete
  last_action: Policy admission, generation renewal and strict Markdown declaration review passed with 10 focused tests.
  target_files: scripts/testing_policy.py, scripts/delivery_controller.py, scripts/delivery_state.py, scripts/delivery-session.py, scripts/check-testing-policy.py, docs/testing-methods-v1.md
  blocker: none
  branch: feat/testing-policy-binding
  base_branch: main
  base_commit: 3a351a6048ef97de0451dffce28ef54b7f1aa622
  commits: 0740c19a1cfdc1d089b0de74ba7836a224cd3c60, 5b5ff688c4c23a4cd00d8e49534aacec83e5c29f, f8b8e7e1d9a69f1e6d9a1739c35d8109a1b96409, ddfffe6f9b53373a20edb05bc2c0220a3bb6cbb4, 473fb2af47cdf656e13fe847f081d296cba8315e, 9e2c44a9dd3b0d4d3c72b92f496a74dd5f26c3ad, 37b3067000fe8615646b1e4663ee1d7e736b8a92, 3e6d7732c7888270e10bf3df0301b6f261bd8dbf, 7fa159b16a3c94aef1c7ccb817d9240f5aaa81c6
  pr: https://github.com/AlekseiChirkov/orchestrail/pull/404
  notes: context-packet: implementer none — unavailable
         tdd: integration, contract — 4 tests, AC coverage 2/2
         tdd: red digest — AC-1 → test_invalid, test_disabled. AC-2 → test_binding, test_drift.
         tdd: red output — python3 -B scripts/check-testing-policy.py failed 12 assertions. No policy binding, invalid admission and no drift checks.
         context-packet: implementer successor none — no-packet
         tdd: integration — AC-1 regression
         tdd: red digest — test_examples_do_not_enroll checked both fence types.
         tdd: red output — both fenced examples incorrectly activated testing in the first candidate.
         context-packet: implementer successor none — no-packet
         tdd: integration — AC-2 policy renewal
         tdd: red digest — test_owner_reconciliation exercises exact and stale approval through the session CLI.
         tdd: red output — CLI rejected --reconcile-testing-policy before returning the required proposal.
         context-packet: implementer successor none — no-packet
         tdd: green — Policy suite 6/6, delivery state 57/57 and handoff 2/2 passed including owner renewal and drift.
         context-packet: validator none — unavailable
         Independent review finding: A commented policy can activate without visible opt-in and an initial BOM hides enabled and unsupported declarations. verification: review T-01 check none — unavailable
         Preserve original tests and evidence. Add regression before correction under delegated delivery.
         tdd: integration — AC-1 and AC-2 declaration parsing
         tdd: red digest — test_hidden_declarations, test_markdown_boundaries and test_bom
         tdd: red output — 5 failures covering hidden opt-in, nested fence and comment content and both supported and invalid versions with a BOM.
         context-packet: implementer successor none — no-packet
         tdd: green — All 9 policy checks passed after the Markdown and UTF-8 correction. Closure 21/21, Git 19/19, host 12/12 passed in isolated Git fixtures.
         context-packet: validator none — unavailable
         Independent review finding: Visible trailing text following an inline or multiline comment can authorize a malformed declaration. verification: review T-01 check none — unavailable
         Preserve original tests and evidence. Add regression before correction under delegated delivery.
         tdd: integration — AC-1 strict policy
         tdd: red digest — test_comments_cannot_hide_invalid_declarations
         tdd: red output — all five malformed inputs were admitted including invalid version text, duplicate and split keys.
         context-packet: implementer successor none — no-packet
         tdd: green — 10/10 policy checks passed, including malformed suffixes and duplicate keys.
         context-packet: validator none — unavailable
         verification: review T-01 check none — unavailable
         Independent full review PASS. Policy admission, generation renewal and strict Markdown declaration review passed with 10 focused tests.
T-02 | Independent method selection | atomic-tests: green | atomic-execution: complete | atomic-validation: complete
  last_action: Reviewed risk triggers, blind assessments, omissions, workload thresholds and amendment history.
  target_files: scripts/testing_methods.py, scripts/delivery-session.py, scripts/check-testing-methods.py
  blocker: none
  branch: feat/risk-method-selection
  base_branch: feat/testing-policy-binding
  base_commit: 7fa159b16a3c94aef1c7ccb817d9240f5aaa81c6
  commits: 3d2ab662464dfefbbeab7f718bac54d29b2ba8e5, 59cc4b5c3116490604250c00650539f61898ae15, f6472b8184a75000bdd3b42c560f7b8e98af3a1f, 726b217f608545b399199aad18970bd265ed59d4
  pr: https://github.com/AlekseiChirkov/orchestrail/pull/405
  notes: context-packet: implementer none — unavailable
         tdd: integration, contract — 6 tests, AC coverage 3/3
         tdd: red digest — AC-1 → test_triggers, test_calibration, test_short. AC-2 → test_exposure, test_calibration, test_amendment. AC-3 → test_full_plan.
         tdd: red output — python3 -B scripts/check-testing-methods.py -v failed 6/6 with AssertionError: unrecognized delivery session operation
         context-packet: implementer successor none — no-packet
         tdd: green — Frozen six and two additional cases passed. Additional case reproduced exposure bypass with calibration off before correction. Policy 10/10 passed.
         context-packet: validator none — unavailable
         Independent review finding: Exposing a reviewer after revealing both assessments left an earlier short resolution replayable against a different risk. verification: review T-02 check none — unavailable
         Preserve original tests and evidence. Add regression before correction under delegated delivery.
         tdd: integration — AC-1 and AC-2 replacement
         tdd: red digest — test_revealed_resolution_cannot_approve_replacement_risk
         tdd: red output — Blocked not raised for the prior resolution after replacement.
         context-packet: implementer successor none — no-packet
         tdd: green — All 9 method cases passed after revision rotation on replacement.
         context-packet: validator none — unavailable
         verification: review T-02 check none — unavailable
         Independent full review PASS. Reviewed risk triggers, blind assessments, omissions, workload thresholds and amendment history.
T-03 | Behavioral evidence | atomic-tests: green | atomic-execution: complete | atomic-validation: complete
  last_action: Verified assertion identity, independent approval, baseline and input drift, isolated fault trials and exceptions.
  target_files: scripts/testing_evidence.py, scripts/delivery-session.py, scripts/check-testing-evidence.py
  blocker: none
  branch: feat/behavioral-test-evidence
  base_branch: feat/risk-method-selection
  base_commit: 726b217f608545b399199aad18970bd265ed59d4
  commits: 894a426db4c3b7f6e1975a107df16133f655abe4, c02bb6a0be90d93b591a44aab40249703c8c9b7d, 63b3924843ed76b8b09b46c801cf1006b1ef736c, 8339045730e2596bd8ee69eeb0cd56eae81f5985
  pr: https://github.com/AlekseiChirkov/orchestrail/pull/406
  notes: context-packet: implementer none — unavailable
         tdd: integration, contract — 8 tests, AC coverage 3/3
         tdd: red digest — AC-1 → test_red, test_wrong_failure, test_drift. AC-2 → test_native, test_trials. AC-3 → test_review, test_pins, test_exemption.
         tdd: red output — python3 -B scripts/check-testing-evidence.py -v failed 8/8 with AssertionError: unrecognized delivery session operation at designation.
         context-packet: implementer successor none — no-packet
         tdd: green — 10/10 integration cases plus live pytest 9.0.2 JUnit smoke passed. Additional failures for shared trials and replay after incomplete capture were corrected.
         context-packet: validator none — unavailable
         Independent review finding: A deeper fixture error could be attributed to an outer assertion. Designation and manual observations required a clean primary checkout even with an isolated linked checkout. verification: review T-03 check none — unavailable
         Preserve original tests and evidence. Add regression before correction under delegated delivery.
         tdd: integration — AC-1, AC-2 and manual evidence
         tdd: red digest — test_nested_failure, test_linked_red, test_linked_manual
         tdd: red output — Blocked not raised for an inner fixture failure and unexpected checkout overlay for linked RED and manual observations.
         context-packet: implementer successor none — no-packet
         tdd: green — All 13 tests passed with linked RED identity and innermost failure checks. Real pytest 9.0.2 rejected a nested exception.
         context-packet: validator none — unavailable
         verification: review T-03 check none — unavailable
         Independent full review PASS. Verified assertion identity, independent approval, baseline and input drift, isolated fault trials and exceptions.
T-04 | Candidate admission | atomic-tests: green | atomic-execution: complete | atomic-validation: complete
  last_action: Checked the reviewed prefix inventory, actual candidate bytes, independent impact, retry and merge reconciliation.
  target_files: scripts/testing_candidate.py, scripts/delivery_controller.py, scripts/delivery-session.py, scripts/check-testing-candidate.py
  blocker: none
  branch: feat/candidate-test-admission
  base_branch: feat/behavioral-test-evidence
  base_commit: 8339045730e2596bd8ee69eeb0cd56eae81f5985
  commits: 9b040f5fdc712894467df1306de8e062912bd9d0, 5ae99457bffaee58af9402615e685a68cff0734f, 791604ada40efd495ba0bda7dbe1ddb2b11fa684, b77a58938801f576c970a0377194b3795d5ceb94
  pr: https://github.com/AlekseiChirkov/orchestrail/pull/407
  notes: context-packet: implementer none — unavailable
         tdd: integration, contract — 9 tests, AC coverage 3/3
         tdd: red digest — AC-1 → test_inventory, test_prefixes. AC-2 → test_checkout, test_observation, test_reuse, test_exemption. AC-3 → test_retry, test_race, test_prefixes, test_renewal.
         tdd: red output — 9/9 failed with Blocked not raised for an unreviewed stack and merges lacking candidate evidence.
         context-packet: implementer successor none — no-packet
         tdd: green — 11/11 candidate cases including rematerialization and target advance, 3 legacy handoffs and post-merge drift readback passed.
         context-packet: validator none — unavailable
         Independent review finding: An inventory review change allowed reuse after a skipped case, and a repeated finish could replace a completed native report. verification: review T-04 check none — unavailable
         Preserve original tests and evidence. Add regression before correction under delegated delivery.
         tdd: integration — AC-1 to AC-3 recovery
         tdd: red digest — test_renewal_after_skip, test_finish_once
         tdd: red output — Blocked not raised for renewal after a skipped observation or a second finish with different bytes.
         context-packet: implementer successor none — no-packet
         tdd: green — 13/13 passed including renewal after skip and single-use completion.
         context-packet: validator none — unavailable
         verification: review T-04 check none — unavailable
         Independent full review PASS. Checked the reviewed prefix inventory, actual candidate bytes, independent impact, retry and merge reconciliation.
T-05 | Pilot comparison | atomic-tests: green | atomic-execution: complete | atomic-validation: complete
  last_action: Verified matched controls, unknown effort, incomplete attempts and independent recovery for mandatory misses.
  target_files: scripts/testing_pilot.py, scripts/check-testing-pilot.py
  blocker: none
  branch: feat/pilot-comparison
  base_branch: feat/candidate-test-admission
  base_commit: b77a58938801f576c970a0377194b3795d5ceb94
  commits: e26b6a6e16db5a5924aa620ed8e378c00d0871a7, 7295a748a211123696fc7ac843b6cc2188b923ba, 2ede904212a30408af8d301eb7cbbf49d52e55cf, 7676920770cda05ac2c71a01dd1db2dc753ae30b
  pr: https://github.com/AlekseiChirkov/orchestrail/pull/408
  notes: context-packet: implementer none — unavailable
         tdd: integration, contract — 8 tests, AC coverage 2/2
         tdd: red digest — AC-1 → test_assertion, test_freeze, test_incomplete_cost, test_independent_review, test_shared_panel, test_uncertain_settings. AC-2 → test_local_recovery, test_shared_hold.
         tdd: red output — 8/8 failed with missing matched pilot evaluator.
         context-packet: implementer successor none — no-packet
         tdd: green — All nine tests passed including multiple simultaneous holds, independent recovery and cost differences.
         context-packet: validator none — unavailable
         Independent review finding: A critical fault marked nonmandatory allowed a confirmed material selection miss without a recovery hold. verification: review T-05 check none — unavailable
         Preserve original tests and evidence. Add regression before correction under delegated delivery.
         tdd: contract — AC-2 suspension
         tdd: red digest — test_fault_severity_before_intake
         tdd: red output — ValueError not raised for four invalid severity declarations.
         context-packet: implementer successor none — no-packet
         tdd: green — All ten comparison checks passed after severity validation.
         context-packet: validator none — unavailable
         verification: review T-05 check none — unavailable
         Independent full review PASS. Verified matched controls, unknown effort, incomplete attempts and independent recovery for mandatory misses.
T-06 | Workflow qualification | atomic-tests: green | atomic-execution: complete | atomic-validation: complete
  last_action: Qualified both installed instruction sets offline and checked conditional guide loading and legacy routes.
  target_files: scripts/check-testing-workflows.py, .ai/context/runbook.md, docs/testing-methods-v1.md, docs/TESTING-METHODS.md, rules/contract-delivery.md, workflows/atomic-execution-implement.md, workflows/atomic-execution-tests.md, workflows/deliver-spec.md, workflows/discovery-decompose.md, workflows/spec-run.md, workflows/validation-contract.md
  blocker: none
  branch: feat/testing-method-workflows
  base_branch: feat/pilot-comparison
  base_commit: 7676920770cda05ac2c71a01dd1db2dc753ae30b
  commits: 49e64d1cebcfdb6d4a28f48742f58eee8c17ce34, c63dee60d95fe1ed807756b7a913ad541869d9f4
  pr: https://github.com/AlekseiChirkov/orchestrail/pull/409
  notes: context-packet: implementer none — unavailable
         tdd: integration, contract — 2 tests, AC coverage 2/2
         tdd: red digest — AC-1 → test_packaged_routes. AC-2 → test_bound_guide.
         tdd: red output — four failures across packaged routes for missing conditional lookup, guide and testing-policy protocol.
         context-packet: implementer successor none — no-packet
         tdd: green — Both isolated package tests, context checks, instruction lint and 17 legacy workflow checks passed. A guide edit during one fixture triggered the expected drift hold before a clean rerun.
         context-packet: validator none — unavailable
         Parent checked prior quick and unowned full task intake with enabled base declarations in two disposable repositories. Both stopped before enrollment, leaving task bytes and refs unchanged. Installed instructions preserve the read-only quick route.
         verification: review T-06 check none — unavailable
         Independent full review PASS. Qualified both installed instruction sets offline and checked conditional guide loading and legacy routes.
T-07 | InvestAI trial | atomic-tests: green | atomic-execution: complete | atomic-validation: complete
  last_action: Verified all six cells, recovery, privacy and costs. Parent checked the separate 66-second record including 1.016 seconds across five runs.
  target_files: scripts/check-testing-report.py, docs/analysis/2026-12-20-testing-method-pilot.md, docs/README.md
  blocker: none
  branch: docs/testing-pilot-results
  base_branch: feat/testing-method-workflows
  base_commit: c63dee60d95fe1ed807756b7a913ad541869d9f4
  commits: 1e199269230457cf617e7be4ce9d7bf4c9028d48, 8f8511c61a4167862a3f8c3b032c0a778d655caf
  pr: https://github.com/AlekseiChirkov/orchestrail/pull/410
  notes: context-packet: implementer none — unavailable
         tdd: integration, contract — 3 tests, AC coverage 2/2
         tdd: red digest — AC-1 → test_matched_controls_and_costs, test_indexed_sanitized_report. AC-2 → test_decision_and_limits.
         tdd: red output — three failures for missing report and index link.
         context-packet: implementer successor none — no-packet
         Isolated evaluator sealed 64328d28f1bfa61396e7d587b1a996a52b91e8edffc07ad605adb57a9709f521 and manifest 6a04ea3ca2e096986890df0ff4c76e1c39834c964975d3c2e0996042d7a0ffe2 before enrollment. Six frozen suites verified against manifest 9bace5a681677239f09e58b963b10f96b5d399d4944083f9b50a465764a891b4. Private comparison 46bcf6e1328aae2b24b336654f4ba509d4898e9923ca4465f30db4ca4fa4b8aa retained. Independent operational recovery at 02:18:22 UTC after original and fresh fault detections. No wider activation.
         tdd: green — 3/3 report checks passed. Original 17/18 retained with separate recovery. No adoption decision or short-method measurement.
         context-packet: validator none — unavailable
         verification: review T-07 check none — unavailable
         Independent full review PASS. Verified all six cells, recovery, privacy and costs. Parent checked the separate 66-second record including 1.016 seconds across five runs.
T-08-fix-validation-fixtures | Validation fixture compatibility | atomic-tests: green | atomic-execution: complete | atomic-validation: complete
  last_action: Verified the bound-session baseline and reviewed validator guard and oracle dependencies.
  blocker: none
  branch: fix/delivery-validation-fixtures
  base_branch: docs/testing-pilot-results
  base_commit: 8f8511c61a4167862a3f8c3b032c0a778d655caf
  commits: 61b5435cfd5bff060c7b2f73fa6669800e4a7596, 8a4fa061cd93cc41ba4cb295b824889af5e45188, f17dccd4c6ab85107b728ce26563c261d3a6e72d
  pr: https://github.com/AlekseiChirkov/orchestrail/pull/411
  target_files: scripts/check-testing-validation.py, tests/model-plan.py, tests/validator-runtime-oracle.py, tests/fixtures/validator-runtime/source_guard.py, tests/fixtures/validator-runtime/source_guard_exceptions.json, tests/fixtures/validator-runtime/inventory-amendment.json
  notes: context-packet: implementer none — unavailable
         tdd: integration, contract — 3 tests, AC coverage 2/2
         tdd: red digest — AC-1 → test_bound_session_checks_spec. AC-2 → test_reviewed_commands_pass_source_guard, test_inventory_accepts_only_reviewed_changes.
         tdd: red output — Git read failed (ls-tree), ten stale source classifications and a mismatched runtime inventory.
         context-packet: implementer successor none — no-packet
         tdd: green — All 149 focused checks passed including the original matching-spec assertion, negative guard mutations and exact inventory.
         context-packet: validator none — unavailable
         verification: review T-08 check none — unavailable
         Independent full review PASS. Verified the bound-session baseline and reviewed validator guard and oracle dependencies.
         Final review verified 63 standalone checks across eight suites. Bash syntax, instruction metadata, context and whitespace checks passed. ShellCheck unavailable.

## Execution Report
- T-01: reviewed — Policy admission. Policy admission, generation renewal and strict Markdown declaration review passed with 10 focused tests.
- T-02: reviewed — Independent method selection. Reviewed risk triggers, blind assessments, omissions, workload thresholds and amendment history.
- T-03: reviewed — Behavioral evidence. Verified assertion identity, independent approval, baseline and input drift, isolated fault trials and exceptions.
- T-04: reviewed — Candidate admission. Checked the reviewed prefix inventory, actual candidate bytes, independent impact, retry and merge reconciliation.
- T-05: reviewed — Pilot comparison. Verified matched controls, unknown effort, incomplete attempts and independent recovery for mandatory misses.
- T-06: reviewed — Workflow qualification. Qualified both installed instruction sets offline and checked conditional guide loading and legacy routes.
- T-07: reviewed — InvestAI trial. Verified all six cells, recovery, privacy and costs. Parent checked the separate 66-second record including 1.016 seconds across five runs.
- T-08-fix-validation-fixtures: reviewed — Validation fixture compatibility. Verified the bound-session baseline and reviewed validator guard and oracle dependencies.

One approved validation fix was reviewed. No open blockers or deferred work. Earlier evidence is retained above.
spec-run: proposals retained for post-delivery review. No proposals to apply.

## Model Selection
selection-openai: {"decisions":{"T-01":{"confidence":"preliminary","description_sha256":"aa92985ed0dc4f33d9135cd8d41f795c1540f2776744e6b301a8a21dfb90d75a","effort":null,"evidence":["Codex active invocation and worker capabilities","Codex fresh worker dispatch with no overrides"],"kind":"session-default","model":null,"observation_date":"2026-12-20","observed_default":null,"provider":"openai","reasons":["No verified candidate with current support and requested effort","Observed permitted session route"],"route_observation":"Codex fresh worker dispatch with no overrides","row_sha256":"af2224c6ab26d815d4006296f3bc8b7c1432de0c19bca8270e2c05c3fdebd20e","status":"selected","unknowns":["verified-effort-support-unconfirmed","inherited-effort","quality-unknown","default-identity-unknown"]},"T-02":{"confidence":"preliminary","description_sha256":"2614263e9d78465ef7ff90ad31e3dd37a8484addf634b741c2b5aed518f344c5","effort":null,"evidence":["Codex active invocation and worker capabilities","Codex fresh worker dispatch with no overrides"],"kind":"session-default","model":null,"observation_date":"2026-12-20","observed_default":null,"provider":"openai","reasons":["No verified candidate with current support and requested effort","Observed permitted session route"],"route_observation":"Codex fresh worker dispatch with no overrides","row_sha256":"a1e581e1b6b057edef95374a6671dd0ebe3c3ccdf076716f1e1672ac6f8d2d27","status":"selected","unknowns":["verified-effort-support-unconfirmed","inherited-effort","quality-unknown","default-identity-unknown"]},"T-03":{"confidence":"preliminary","description_sha256":"523f83613b76ec180e21d26d269cbddadd41f684422ff9eb0af94e8ef630b7c6","effort":null,"evidence":["Codex active invocation and worker capabilities","Codex fresh worker dispatch with no overrides"],"kind":"session-default","model":null,"observation_date":"2026-12-20","observed_default":null,"provider":"openai","reasons":["No verified candidate with current support and requested effort","Observed permitted session route"],"route_observation":"Codex fresh worker dispatch with no overrides","row_sha256":"7ecb4a2329d0de3b99225bb5944a69e530b47c1c1f09b780b02d2102f02bc901","status":"selected","unknowns":["verified-effort-support-unconfirmed","inherited-effort","quality-unknown","default-identity-unknown"]},"T-04":{"confidence":"preliminary","description_sha256":"70638fc86744976f409bf5a0b80580308ce4f4722092c46f00a123d0e4fedfc2","effort":null,"evidence":["Codex active invocation and worker capabilities","Codex fresh worker dispatch with no overrides"],"kind":"session-default","model":null,"observation_date":"2026-12-20","observed_default":null,"provider":"openai","reasons":["No verified candidate with current support and requested effort","Observed permitted session route"],"route_observation":"Codex fresh worker dispatch with no overrides","row_sha256":"3468fe84c4915a9e65e4c0b07294e00a5bc4989ddddf036bf5e2781af7209023","status":"selected","unknowns":["verified-effort-support-unconfirmed","inherited-effort","quality-unknown","default-identity-unknown"]},"T-05":{"confidence":"preliminary","description_sha256":"9405537836130bef7ac37b5c2989d3fa39a3525089b11202c3065b0fa03fa8ba","effort":null,"evidence":["Codex active invocation and worker capabilities","Codex fresh worker dispatch with no overrides"],"kind":"session-default","model":null,"observation_date":"2026-12-20","observed_default":null,"provider":"openai","reasons":["No verified candidate with current support and requested effort","Observed permitted session route"],"route_observation":"Codex fresh worker dispatch with no overrides","row_sha256":"b8cb8fa9fef9d6e4435ad5ff8eae4e61364a0ad60163b54044f35bd7115e56d7","status":"selected","unknowns":["verified-effort-support-unconfirmed","inherited-effort","quality-unknown","default-identity-unknown"]},"T-06":{"confidence":"preliminary","description_sha256":"76c55bd5fc98c4d846ac508dd3180204986df2bbdb490e767fa0398b29a6185b","effort":null,"evidence":["Codex active invocation and worker capabilities","Codex fresh worker dispatch with no overrides"],"kind":"session-default","model":null,"observation_date":"2026-12-20","observed_default":null,"provider":"openai","reasons":["No verified candidate with current support and requested effort","Observed permitted session route"],"route_observation":"Codex fresh worker dispatch with no overrides","row_sha256":"eefbd79b2f3c9dbd5921fcf805e324cab55fb30bcca2969cb6ab9b827b2535bb","status":"selected","unknowns":["verified-effort-support-unconfirmed","inherited-effort","quality-unknown","default-identity-unknown"]},"T-07":{"confidence":"preliminary","description_sha256":"13513eaed84e032fcacf50a92a2b5c91c6a341b19f6e343bef66ea40206e4ab6","effort":null,"evidence":["Codex active invocation and worker capabilities","Codex fresh worker dispatch with no overrides"],"kind":"session-default","model":null,"observation_date":"2026-12-20","observed_default":null,"provider":"openai","reasons":["No verified candidate with current support and requested effort","Observed permitted session route"],"route_observation":"Codex fresh worker dispatch with no overrides","row_sha256":"51e6e38c43e1399107dacb5530fb19a09b0f1243a87750ce74df129e7584e335","status":"selected","unknowns":["verified-effort-support-unconfirmed","inherited-effort","quality-unknown","default-identity-unknown"]},"T-08":{"confidence":"preliminary","description_sha256":"eb32632b204e2adab1c22bec876bbff99a943d9cd30a851865e3af8645206045","effort":null,"evidence":["Codex active invocation and worker capabilities","Codex fresh worker dispatch with no overrides"],"kind":"session-default","model":null,"observation_date":"2026-12-20","observed_default":null,"provider":"openai","reasons":["No verified candidate with current support and requested effort","Observed permitted session route"],"route_observation":"Codex fresh worker dispatch with no overrides","row_sha256":"9421eebc76152e405736e6c7344791926c141db4accc210b4ece63fc0b488a3f","status":"selected","unknowns":["verified-effort-support-unconfirmed","inherited-effort","quality-unknown","default-identity-unknown"]}},"provider":"openai","selection":"complete"}

The local snapshot was fresh. No current named model had independent quality and complete context and tool evidence. All leaves use the observed OpenAI session route without model or effort overrides. Actual identity, effort, quality and comparative cost remain unknown. Core invariants justify a high quality floor. Scores C/A/V/R/Ver/Crit/RW were 4/3/4/5/3/5/4 for policy, decisions, pilot metrics and workflow integration, 5/3/4/5/3/5/4 for evidence and candidate gates and 5/3/4/5/2/5/4 for the isolated comparison.

The session checkpoint retains the original T-08 execution key for the fix description. After reconciliation the plan and progress display its full classified assignment T-08-fix-validation-fixtures. No new dispatch is authorized from the historical selection.

## Contract Check
contract-format: exact

### Invariants
| Invariant | Status |
|---|---|
| Only a verified base declaration can enroll a fresh owned run. | PASS: test_binding, test_disabled, test_invalid |
| Mandatory triggers require full testing independently of workflow tier. | PASS: test_triggers, test_calibration |
| Independent evidence must bind the effective inputs and actual applicable candidate. | PASS: test_red, test_observation, test_advanced_target |
| A missed mandatory guarantee suspends the affected pilot scope until independently restored. | PASS: test_local_recovery, test_shared_hold, test_multiple_holds |

### Acceptance Criteria
| Criterion | Status |
|---|---|
| AC-01 (REQ-01, REQ-04). Given a fresh owned delivery with valid opt-in and accepted draft, when Development is admitted, then the parent already holds the base, policy and draft binding. Before recording the first full Discovery leaf's test scenarios, the child records the method and binds it to that leaf and policy. | PASS: test_binding, test_full_plan and test_packaged_routes |
| AC-02 (REQ-02, REQ-03). Given off, absent, malformed, duplicate and unsupported base declarations and a dirty runbook that claims opt-in, when delivery is admitted, then off and absent preserve existing behavior, malformed, duplicate and unsupported declarations yield a hold, and the dirty copy cannot activate the feature. | PASS: test_invalid, test_disabled, test_bom and test_hidden_declarations |
| AC-03 (REQ-05, REQ-06, REQ-07). Given fixtures for every mandatory trigger including changed currency units feeding an unchanged formula, an adjacent reversible edit, and disagreements with and without unresolved material harm, when calibration runs, then initial choices stay hidden until both are sealed and the independent recorded decisions follow the selection table. | PASS: test_triggers, test_calibration, test_reviewer_only_risk_cannot_be_downgraded |
| AC-04 (REQ-03, REQ-08). Given a bound enabled choice and RED evidence, when identical inputs resume or an unrelated runbook edit lands in the integration branch, then the decision is reused. When scope changes or the policy at the verified branch tip is edited, disabled or removed, progress holds for applicable reassessment. A feature-branch copy cannot reactivate the run. Prior RED stays intact and affected evidence is superseded before work resumes. | PASS: test_amendment, test_drift, test_owner_reconciliation and test_renewal |
| AC-05 (REQ-09, REQ-13). Given a short leaf with preserved and changed behavior, when the author records outcome, plausible defect, assertion or gap and adequate boundary check, then a passing preserved witness stays outside RED. A mixed run with a wrong failure, or a GREEN-only assertion offered as the sole changed-behavior witness, cannot satisfy pre-implementation RED approval. | PASS: test_short, test_red and test_wrong_failure |
| AC-06 (REQ-10, REQ-11, REQ-12). Given a full leaf with a critical calculation and an omitted historical record, when the reviewer independently analyzes the source before new test authoring, records the blind challenge and evaluates the isolated trials, then the omission is reconciled, the expected calculation is independent and each critical guarantee has a passing healthy observation and an intended fault assertion failure. A fixture failure or timeout leaves that evidence open. | PASS: test_full_plan, test_trials and test_shared_case_and_distinct_trials |
| AC-07 (REQ-10, REQ-11). Given a material latency or availability requirement with an unspecified threshold, when full planning runs, then planning remains open until the workload, threshold and evidence source are recorded. | PASS: test_full_plan and the public operational threshold trial |
| AC-08 (REQ-14, REQ-15). Given a successful runner exit with a required case filtered or skipped, partial output, an ambiguous case identity or missing independent approval, when Stage 2 validates, then it publishes no accepted record for that guarantee. Stage 3 holds the affected PR and identifies the unresolved guarantee. | PASS: test_native, test_review, test_artifact_readback and test_renewal_after_skip |
| AC-09 (REQ-14, REQ-15, REQ-16). Given accepted native results for an old tree, a verified planned hash with a checkout still at the PR head, or an overlay changing actual inputs with the same case ID, when Stage 3 evaluates the candidate, then it holds until affected obligations have accepted evidence from a verified materialization of the planned merge tree. On an unchanged candidate, complete evidence is reused without rerunning tests. | PASS: test_checkout, test_observation, test_reuse, test_rematerialize and test_advanced_target |
| AC-10 (REQ-17). Given a prior quick task and an unowned task, when owned delivery encounters them, then prior quick recovery follows its existing read-only handoff and the unowned attempt receives the existing ownership hold. Neither adds a method record or starts a new publication operation. | PASS: test_packaged_routes, test_existing_project_named_task_blocks_a_new_delivery and two read-only intake probes |
| AC-11 (REQ-14, REQ-15). Given preservation-only and justified no-test leaves, when each satisfies its existing evidence contract, then Stage 2 publishes the independent verdict and evidence reference and Stage 3 consumes it for that candidate. An unjustified no-test disposition for a mandatory testable guarantee holds Stage 3. | PASS: test_pins, test_linked_manual and both test_exemption cases |
| AC-12 (REQ-18). Given the matched pilot tasks and frozen inputs, when one arm has a nonportable case or no accepted delivery, then the report accounts for every arm and required metric, marks incomparable outcomes and undefined ratios, and supplies no positive rollout verdict from such evidence. The two full-task comparisons report short performance as unavailable until separate comparable short-eligible work supplies that measurement. | PASS: test_shared_panel, test_incomplete_cost, test_uncertain_settings and test_matched_controls_and_costs |
| AC-13 (REQ-19, REQ-20). Given a confirmed mandatory miss, when the pilot adjudicates it as a selection-rule error or as a test-design error, then both paths suspend affected acceptance until independent recovery. The selection-rule error additionally records a new version and its rationale before restart. Verify class-local suspension for isolated causes and project-wide enrollment suspension for unknown or common causes. Neither scope reopens without detecting the original fault and independently confirming a fresh representative case. | PASS: test_fault_severity_before_intake, test_local_recovery, test_shared_hold and test_multiple_holds |
| AC-14 (REQ-02, REQ-04, REQ-15). Given offline qualification for both supported harness distributions, when enabled full Discovery and disabled delivery fixtures run through both packages, then both apply the same selection and evidence rules and the disabled path preserves existing behavior. | PASS: test_packaged_routes and test_bound_guide |
| AC-15 (REQ-14, REQ-15, REQ-16). Given a stack where a later PR and its same-PR fix complete a composite, when Stage 3 verifies each prefix, then the earlier prefix records the future guarantee as deferred and admits its own verified obligations. The later prefix must prove the newly applicable composite guarantee and any affected earlier guarantee before retarget or merge. | PASS: test_inventory and test_prefixes |
| AC-16 (REQ-15, REQ-16). Given a pending publication or a target race after the last preflight, when the observed merge result differs from the verified candidate, then reconciliation reports the actual effect, withholds success and stops further writes without sending a duplicate merge. | PASS: test_retry, test_race and test_finish_once |
| AC-17 (REQ-06, REQ-11, REQ-13). Given a reviewer exposed to a hidden author record, an unavailable reviewer, or a resumed RED review with changed bound test bytes, when the coordinator tries to continue, then it holds the affected gate until a qualified independent verdict covers the current inputs. | PASS: test_exposure, test_revealed_resolution_cannot_approve_replacement_risk, test_review and test_drift |

### Off-limits
| Constraint | Status |
|---|---|
| Never enable the methods globally or enroll an existing disabled or prior delivery. | PASS: test_disabled and both prior task intake probes |
| Do not weaken TDD, independent review, candidate integrity or provider safeguards. | PASS: Original tests preserved with additive regressions, independent reviews and unchanged provider protections |
| Keep private fixtures, consumer data and fault trials out of production, public records and telemetry. | PASS: test_indexed_sanitized_report and isolated synthetic execution with private artifacts |

### Check Findings
The initial run at 8f8511c6 passed 917 checks and failed the model plan, nested source guard and runtime inventory groups. The fixture and dependency evidence repair at 8a4fa061 passed those three groups. Two independent logging fixtures then exceeded 12 seconds (918 passes). An unchanged complete rerun with the direct Pixi Python interpreter and two acceptance groups passed all 920 required checks. Both private-pattern checks were skipped on each attempt. The release-version warning remains outside the testing change.
verification: review task contract none — unavailable

## Code Review
### Findings
1. Validation fixtures and runtime fingerprints no longer match the delivery entry points
    Severity: important. Resolved by T-08-fix-validation-fixtures. Disposable Git admission now has a real baseline, all original authority assertions and 416 existing classifications remain, and one new Git command has an exact classification.

### Summary
Independent leaf reviews and combined inspection covered the delivery lease, methods, native evidence, candidate verification, private trial measurements, both harnesses and validation fixtures. No unresolved defects or proposals. All affected checks passed after the fix. One initial fixture failure group and two subsequent hook timeouts are retained above. Reported trial limitations do not authorize rollout.
verification: review task review none — unavailable

## Issue List
Automatic split under spec-run. Important findings approved.

### Approved
1. Validation fixtures and runtime fingerprints no longer match the delivery entry points
    Reason: Restored by T-08-fix-validation-fixtures with unchanged safeguards and a successful combined rerun.

### Deferred
(none)

## Fix-Tasks
fixes-created: complete
fixes-count: 1
Created: T-08-fix-validation-fixtures

### Fix Classification
| Issue | Severity | Gate 1 | Gate 2 | Gate 3 | Gate 4 | Grouping | Branch |
|---|---|---|---|---|---|---|---|
| #1 Validation fixtures and runtime fingerprints no longer match the delivery entry points | important | fail | pass | pass | pass | dedicated | T-08-fix-validation-fixtures |

## Deferred
(none)

## Final Verification
verification-record: {"observed_at":"2026-12-20T04:15:44Z","provenance":"The parent ran the complete native validator after independent reviews, the validator repair and the accepted decision commit. Repeated all standalone testing suites.","coverage":"Full product stack on macOS arm64 with Pixi Python 3.13.18 and ORCHESTRAIL_TEST_JOBS=2. Two local private-pattern checks skipped. No ShellCheck or live provider testing. Separate focused pilot in private copies.","source_tips":{".":"f17dccd4c6ab85107b728ce26563c261d3a6e72d"},"commands":[{"argv":["bash","scripts/validate-contracts.sh"],"exit_code":0,"stdout":"Passed: 920 Failed: 0 Skipped: 2. All required contracts valid.","stderr":"[WARN] Rules changed after VERSION; update the contract version before release."}]}

## Spec Sync
sync: complete
synced_at: 2026-12-20T04:15:44Z
deltas: 0 (implemented-differently: 0, not-implemented: 0, implemented-beyond: 0)
spec: .ai/specs/038-testing-method-integration.md

All 20 requirements and 17 criteria reconciled. The reviewed pilot permits inconclusive comparisons and unknown measurement fields. The original missed detection and separate recovery remain visible. Only the completion header was added.

## Solution Design

### Variants
Use the existing lease and content-bound evidence or introduce a separate service. The service would add an external dependency and would violate the scope.

### Decision
The existing controller admits opt-in from tracked Git objects before Development. Bound enabled runs verify the policy and require independent decisions before scenarios. Store private, immutable observations outside candidate trees, binding their references to the lease owner. Separate new RED assertions from preserved guarantees. Require complete applicable coverage on each verified isolated candidate before publication. Preserve pending provider intents and fail closed on drift. The pilot evaluator freezes a matched workload before separate authors see the tasks. Report unknowns without extrapolation.
adr: ADR-0052 (Accepted) — .ai/adr/0052-task-038-testing-methods.md

### Autonomous Decision
| Variant | Simplicity | Reversibility | Codebase fit | Testability | Blast radius | Total |
|---|---|---|---|---|---|---|
| Local delivery gates and private artifacts | 4 | 5 | 5 | 5 | 4 | 23 |
| Separate acceptance service | 1 | 2 | 1 | 3 | 1 | 8 |

Use the local gates under P2, P3, P4, P7 and P10. Follow the established evidence boundary in ADR-0048. Avoid global loading or a new runner.

### Scope
#### In
Policy admission, method decisions, acceptance evidence, protected candidate publication and isolated comparison.
#### Out
Production activation, model or workflow tier changes, automatic test removal and a broader adoption decision.

### Off-limits
- Never enable the methods globally or enroll an existing disabled or prior delivery.
- Do not weaken TDD, independent review, candidate integrity or provider safeguards.
- Keep private fixtures, consumer data and fault trials out of production, public records and telemetry.

### Invariants
- Only a verified base declaration can enroll a fresh owned run.
- Mandatory triggers require full testing independently of workflow tier.
- Independent evidence must bind the effective inputs and actual applicable candidate.
- A missed mandatory guarantee suspends the affected pilot scope until independently restored.

### Acceptance Criteria
- AC-01 (REQ-01, REQ-04). Given a fresh owned delivery with valid opt-in and accepted draft, when Development is admitted, then the parent already holds the base, policy and draft binding. Before recording the first full Discovery leaf's test scenarios, the child records the method and binds it to that leaf and policy.
- AC-02 (REQ-02, REQ-03). Given off, absent, malformed, duplicate and unsupported base declarations and a dirty runbook that claims opt-in, when delivery is admitted, then off and absent preserve existing behavior, malformed, duplicate and unsupported declarations yield a hold, and the dirty copy cannot activate the feature.
- AC-03 (REQ-05, REQ-06, REQ-07). Given fixtures for every mandatory trigger including changed currency units feeding an unchanged formula, an adjacent reversible edit, and disagreements with and without unresolved material harm, when calibration runs, then initial choices stay hidden until both are sealed and the independent recorded decisions follow the selection table.
- AC-04 (REQ-03, REQ-08). Given a bound enabled choice and RED evidence, when identical inputs resume or an unrelated runbook edit lands in the integration branch, then the decision is reused. When scope changes or the policy at the verified branch tip is edited, disabled or removed, progress holds for applicable reassessment. A feature-branch copy cannot reactivate the run. Prior RED stays intact and affected evidence is superseded before work resumes.
- AC-05 (REQ-09, REQ-13). Given a short leaf with preserved and changed behavior, when the author records outcome, plausible defect, assertion or gap and adequate boundary check, then a passing preserved witness stays outside RED. A mixed run with a wrong failure, or a GREEN-only assertion offered as the sole changed-behavior witness, cannot satisfy pre-implementation RED approval.
- AC-06 (REQ-10, REQ-11, REQ-12). Given a full leaf with a critical calculation and an omitted historical record, when the reviewer independently analyzes the source before new test authoring, records the blind challenge and evaluates the isolated trials, then the omission is reconciled, the expected calculation is independent and each critical guarantee has a passing healthy observation and an intended fault assertion failure. A fixture failure or timeout leaves that evidence open.
- AC-07 (REQ-10, REQ-11). Given a material latency or availability requirement with an unspecified threshold, when full planning runs, then planning remains open until the workload, threshold and evidence source are recorded.
- AC-08 (REQ-14, REQ-15). Given a successful runner exit with a required case filtered or skipped, partial output, an ambiguous case identity or missing independent approval, when Stage 2 validates, then it publishes no accepted record for that guarantee. Stage 3 holds the affected PR and identifies the unresolved guarantee.
- AC-09 (REQ-14, REQ-15, REQ-16). Given accepted native results for an old tree, a verified planned hash with a checkout still at the PR head, or an overlay changing actual inputs with the same case ID, when Stage 3 evaluates the candidate, then it holds until affected obligations have accepted evidence from a verified materialization of the planned merge tree. On an unchanged candidate, complete evidence is reused without rerunning tests.
- AC-10 (REQ-17). Given a prior quick task and an unowned task, when owned delivery encounters them, then prior quick recovery follows its existing read-only handoff and the unowned attempt receives the existing ownership hold. Neither adds a method record or starts a new publication operation.
- AC-11 (REQ-14, REQ-15). Given preservation-only and justified no-test leaves, when each satisfies its existing evidence contract, then Stage 2 publishes the independent verdict and evidence reference and Stage 3 consumes it for that candidate. An unjustified no-test disposition for a mandatory testable guarantee holds Stage 3.
- AC-12 (REQ-18). Given the matched pilot tasks and frozen inputs, when one arm has a nonportable case or no accepted delivery, then the report accounts for every arm and required metric, marks incomparable outcomes and undefined ratios, and supplies no positive rollout verdict from such evidence. The two full-task comparisons report short performance as unavailable until separate comparable short-eligible work supplies that measurement.
- AC-13 (REQ-19, REQ-20). Given a confirmed mandatory miss, when the pilot adjudicates it as a selection-rule error or as a test-design error, then both paths suspend affected acceptance until independent recovery. The selection-rule error additionally records a new version and its rationale before restart. Verify class-local suspension for isolated causes and project-wide enrollment suspension for unknown or common causes. Neither scope reopens without detecting the original fault and independently confirming a fresh representative case.
- AC-14 (REQ-02, REQ-04, REQ-15). Given offline qualification for both supported harness distributions, when enabled full Discovery and disabled delivery fixtures run through both packages, then both apply the same selection and evidence rules and the disabled path preserves existing behavior.
- AC-15 (REQ-14, REQ-15, REQ-16). Given a stack where a later PR and its same-PR fix complete a composite, when Stage 3 verifies each prefix, then the earlier prefix records the future guarantee as deferred and admits its own verified obligations. The later prefix must prove the newly applicable composite guarantee and any affected earlier guarantee before retarget or merge.
- AC-16 (REQ-15, REQ-16). Given a pending publication or a target race after the last preflight, when the observed merge result differs from the verified candidate, then reconciliation reports the actual effect, withholds success and stops further writes without sending a duplicate merge.
- AC-17 (REQ-06, REQ-11, REQ-13). Given a reviewer exposed to a hidden author record, an unavailable reviewer, or a resumed RED review with changed bound test bytes, when the coordinator tries to continue, then it holds the affected gate until a qualified independent verdict covers the current inputs.
