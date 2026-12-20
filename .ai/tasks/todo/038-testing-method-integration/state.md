spec_path: .ai/specs/038-testing-method-integration.md
contract_version: 0.9.0
flow: full

## Phases
- discovery: complete
- execution: in-progress
- validation: not-started
- finalization: not-started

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

T-01 | Policy admission | atomic-tests: not-started | atomic-execution: in-progress | atomic-validation: not-started
  last_action: Preparing focused regression tests.
  target_files: scripts/testing_policy.py, scripts/delivery_controller.py, scripts/delivery_state.py, scripts/delivery-session.py, scripts/check-testing-policy.py, docs/testing-methods-v1.md
  blocker: none
  branch: feat/testing-policy-binding
  base_branch: main
  base_commit: 3a351a6048ef97de0451dffce28ef54b7f1aa622
  commits:
  pr: none
  notes: context-packet: implementer none — unavailable
T-02 | Independent method selection | atomic-tests: not-started | atomic-execution: not-started | atomic-validation: not-started
  last_action: Planned.
  target_files: scripts/testing_methods.py, scripts/delivery-session.py, scripts/check-testing-methods.py
  blocker: none
  notes: Awaiting test-first execution.
T-03 | Behavioral evidence | atomic-tests: not-started | atomic-execution: not-started | atomic-validation: not-started
  last_action: Planned.
  target_files: scripts/testing_evidence.py, scripts/delivery-session.py, scripts/check-testing-evidence.py
  blocker: none
  notes: Awaiting test-first execution.
T-04 | Candidate admission | atomic-tests: not-started | atomic-execution: not-started | atomic-validation: not-started
  last_action: Planned.
  target_files: scripts/testing_candidate.py, scripts/delivery_controller.py, scripts/delivery-session.py, scripts/check-testing-candidate.py
  blocker: none
  notes: Awaiting test-first execution.
T-05 | Pilot comparison | atomic-tests: not-started | atomic-execution: not-started | atomic-validation: not-started
  last_action: Planned.
  target_files: scripts/testing_pilot.py, scripts/check-testing-pilot.py
  blocker: none
  notes: Awaiting test-first execution.
T-06 | Workflow qualification | atomic-tests: not-started | atomic-execution: not-started | atomic-validation: not-started
  last_action: Planned.
  target_files: workflows/deliver-spec.md, workflows/spec-run.md, workflows/discovery-decompose.md, workflows/atomic-execution-tests.md, workflows/validation-contract.md, rules/contract-delivery.md, docs/TESTING-METHODS.md, scripts/check-testing-workflows.py
  blocker: none
  notes: Awaiting test-first execution.
T-07 | InvestAI trial | atomic-tests: not-started | atomic-execution: not-started | atomic-validation: not-started
  last_action: Planned.
  target_files: docs/analysis/2026-12-20-testing-method-pilot.md, docs/README.md, scripts/check-testing-report.py
  blocker: none
  notes: Awaiting test-first execution.

## Model Selection
selection-openai: {"decisions":{"T-01":{"confidence":"preliminary","description_sha256":"aa92985ed0dc4f33d9135cd8d41f795c1540f2776744e6b301a8a21dfb90d75a","effort":null,"evidence":["Codex active invocation and worker capabilities","Codex fresh worker dispatch with no overrides"],"kind":"session-default","model":null,"observation_date":"2026-12-20","observed_default":null,"provider":"openai","reasons":["No verified candidate with current support and requested effort","Observed permitted session route"],"route_observation":"Codex fresh worker dispatch with no overrides","row_sha256":"af2224c6ab26d815d4006296f3bc8b7c1432de0c19bca8270e2c05c3fdebd20e","status":"selected","unknowns":["verified-effort-support-unconfirmed","inherited-effort","quality-unknown","default-identity-unknown"]},"T-02":{"confidence":"preliminary","description_sha256":"2614263e9d78465ef7ff90ad31e3dd37a8484addf634b741c2b5aed518f344c5","effort":null,"evidence":["Codex active invocation and worker capabilities","Codex fresh worker dispatch with no overrides"],"kind":"session-default","model":null,"observation_date":"2026-12-20","observed_default":null,"provider":"openai","reasons":["No verified candidate with current support and requested effort","Observed permitted session route"],"route_observation":"Codex fresh worker dispatch with no overrides","row_sha256":"a1e581e1b6b057edef95374a6671dd0ebe3c3ccdf076716f1e1672ac6f8d2d27","status":"selected","unknowns":["verified-effort-support-unconfirmed","inherited-effort","quality-unknown","default-identity-unknown"]},"T-03":{"confidence":"preliminary","description_sha256":"523f83613b76ec180e21d26d269cbddadd41f684422ff9eb0af94e8ef630b7c6","effort":null,"evidence":["Codex active invocation and worker capabilities","Codex fresh worker dispatch with no overrides"],"kind":"session-default","model":null,"observation_date":"2026-12-20","observed_default":null,"provider":"openai","reasons":["No verified candidate with current support and requested effort","Observed permitted session route"],"route_observation":"Codex fresh worker dispatch with no overrides","row_sha256":"7ecb4a2329d0de3b99225bb5944a69e530b47c1c1f09b780b02d2102f02bc901","status":"selected","unknowns":["verified-effort-support-unconfirmed","inherited-effort","quality-unknown","default-identity-unknown"]},"T-04":{"confidence":"preliminary","description_sha256":"70638fc86744976f409bf5a0b80580308ce4f4722092c46f00a123d0e4fedfc2","effort":null,"evidence":["Codex active invocation and worker capabilities","Codex fresh worker dispatch with no overrides"],"kind":"session-default","model":null,"observation_date":"2026-12-20","observed_default":null,"provider":"openai","reasons":["No verified candidate with current support and requested effort","Observed permitted session route"],"route_observation":"Codex fresh worker dispatch with no overrides","row_sha256":"3468fe84c4915a9e65e4c0b07294e00a5bc4989ddddf036bf5e2781af7209023","status":"selected","unknowns":["verified-effort-support-unconfirmed","inherited-effort","quality-unknown","default-identity-unknown"]},"T-05":{"confidence":"preliminary","description_sha256":"9405537836130bef7ac37b5c2989d3fa39a3525089b11202c3065b0fa03fa8ba","effort":null,"evidence":["Codex active invocation and worker capabilities","Codex fresh worker dispatch with no overrides"],"kind":"session-default","model":null,"observation_date":"2026-12-20","observed_default":null,"provider":"openai","reasons":["No verified candidate with current support and requested effort","Observed permitted session route"],"route_observation":"Codex fresh worker dispatch with no overrides","row_sha256":"b8cb8fa9fef9d6e4435ad5ff8eae4e61364a0ad60163b54044f35bd7115e56d7","status":"selected","unknowns":["verified-effort-support-unconfirmed","inherited-effort","quality-unknown","default-identity-unknown"]},"T-06":{"confidence":"preliminary","description_sha256":"76c55bd5fc98c4d846ac508dd3180204986df2bbdb490e767fa0398b29a6185b","effort":null,"evidence":["Codex active invocation and worker capabilities","Codex fresh worker dispatch with no overrides"],"kind":"session-default","model":null,"observation_date":"2026-12-20","observed_default":null,"provider":"openai","reasons":["No verified candidate with current support and requested effort","Observed permitted session route"],"route_observation":"Codex fresh worker dispatch with no overrides","row_sha256":"eefbd79b2f3c9dbd5921fcf805e324cab55fb30bcca2969cb6ab9b827b2535bb","status":"selected","unknowns":["verified-effort-support-unconfirmed","inherited-effort","quality-unknown","default-identity-unknown"]},"T-07":{"confidence":"preliminary","description_sha256":"13513eaed84e032fcacf50a92a2b5c91c6a341b19f6e343bef66ea40206e4ab6","effort":null,"evidence":["Codex active invocation and worker capabilities","Codex fresh worker dispatch with no overrides"],"kind":"session-default","model":null,"observation_date":"2026-12-20","observed_default":null,"provider":"openai","reasons":["No verified candidate with current support and requested effort","Observed permitted session route"],"route_observation":"Codex fresh worker dispatch with no overrides","row_sha256":"51e6e38c43e1399107dacb5530fb19a09b0f1243a87750ce74df129e7584e335","status":"selected","unknowns":["verified-effort-support-unconfirmed","inherited-effort","quality-unknown","default-identity-unknown"]}},"provider":"openai","selection":"complete"}

The local snapshot was fresh. No current named model had independent quality and complete context and tool evidence. All leaves use the observed OpenAI session route without model or effort overrides. Actual identity, effort, quality and comparative cost remain unknown. Core invariants justify a high quality floor. Scores C/A/V/R/Ver/Crit/RW were 4/3/4/5/3/5/4 for policy, decisions, pilot metrics and workflow integration, 5/3/4/5/3/5/4 for evidence and candidate gates and 5/3/4/5/2/5/4 for the isolated comparison.

## Solution Design

### Variants
Use the existing lease and content-bound evidence or introduce a separate service. The service would add an external dependency and would violate the scope.

### Decision
The existing controller admits opt-in from tracked Git objects before Development. Bound enabled runs verify the policy and require independent decisions before scenarios. Store private, immutable observations outside candidate trees, binding their references to the lease owner. Separate new RED assertions from preserved guarantees. Require complete applicable coverage on each verified isolated candidate before publication. Preserve pending provider intents and fail closed on drift. The pilot evaluator freezes a matched workload before separate authors see the tasks. Report unknowns without extrapolation.
adr: ADR-0052 (Provisional) — .ai/adr/0052-task-038-testing-methods.md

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
