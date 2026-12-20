---
status: done
completed_task: 038-testing-method-integration
completed_at: 2026-12-20
---

# Risk-based testing methods in specification delivery

## Source

Owner request, 2026-12-16, translated from Russian: write a specification for integrating
the two testing methods into Orchestrail and publish it on main. The source design is
*Test selection and independent acceptance in Orchestrail*, 2026-12-11, section 4,
*InvestAI integration after the BMAD review*. The InvestAI pilot's version 1.0 selection
rule and calibration inform the first rollout. The requirements below record the decisions
needed to implement and verify the integration independently of those documents.

## Context & Problem

- `workflows/deliver-spec.md:73` delegates development to `/spec-run`. Its Stage 3
  verifies the proposed merge result and hosted generation before each integration
  operation (`workflows/deliver-spec.md:83-86`). These stages provide the handoff for
  selecting a testing method and accepting its evidence on the candidate tree.
- Fresh tasks owned by `/deliver-spec` use full Discovery and preserve prior quick or
  unowned work (`rules/contract-delivery.md:41-44`). Discovery writes the leaf test plan
  (`workflows/discovery-decompose.md:98`), which atomic test execution reads
  (`workflows/atomic-execution-tests.md:150`). Select the method before writing that plan.
- Existing TDD distinguishes a behavioral RED from fixture and environment failures
  (`rules/contract-tdd-tests.md:38-45`). Scoped verification already governs reuse of checks
  when their effective inputs match (`rules/contract-verification.md:33`).
  Testing-method selection also needs proof that a collected case exercised the intended
  outcome, and integration needs that proof for its actual candidate.
- The InvestAI calibration showed that authors and reviewers can agree on full testing
  while protecting different legacy records. In the matched migration exercise, the
  full and ordinary suites each detected a loss scenario the other missed. This was a
  limited observation, recorded in the design's section 4 and the InvestAI calibration's
  *Second review on 11 December 2026*. The integration therefore requires independent
  omission review and a fresh comparison of detection, false failures and cost.

## Goal

Let an opted-in consumer deliver a specification through `/deliver-spec` with the
least extensive test method sufficient for each leaf's risk. Preserve independent
review and the existing TDD guarantees, and admit an integration candidate only
when every applicable mandatory guarantee has independently accepted evidence
for that candidate. Qualify the first rollout in InvestAI before deciding whether
to enable the methods more widely.

## Scope

- Project opt-in and versioned policy for selecting short and full testing in Stage 2.
- Both testing methods on the existing full Discovery route for fresh owned deliveries.
- Candidate-specific acceptance for each ordered Stage 3 integration prefix, including
  retries and retargets.
- Isolated qualification, InvestAI rollout and a controlled comparison with ordinary
  InvestAI and BMAD with TEA.

## Out of Scope

- Default or global activation, enrollment of in-progress deliveries, and changes to
  standalone, quick or unowned workflow entry and handoff behavior.
- Replacement of the existing workflow tiers, test levels, model routing, TDD statuses,
  frozen test identities, characterization rules or required project checks.
- Changing Finalization's acceptance semantics, replacing the runner, introducing a
  shared telemetry or evidence service, or routinely running suite audits on delivery.
- Automatic deletion or weakening of existing tests, production fault trials, and an
  adoption decision for projects beyond InvestAI.

## Actors & Roles

| Actor | Responsibility |
| --- | --- |
| Project owner | Enables a versioned project policy and decides whether pilot results justify wider use. |
| Author | Identifies risk, chooses a method, designs checks and captures native execution evidence. |
| Independent reviewer | Records an independent choice during calibration, challenges full-mode omissions, reviews RED and accepts or holds evidence. |
| Delivery coordinator | Assigns independent roles, seals their inputs and results, and verifies the policy, test evidence and live candidate before integration. |
| Pilot evaluator | Freezes comparison inputs and hidden cases before authors see tasks and reports every comparison arm. |

## Terminology

| Term | Meaning |
| --- | --- |
| Workflow tier | Existing `quick` or `full` orchestration path. |
| Testing method | `short` or `full` procedure selected for a leaf by its risk. |
| Guarantee | Observable behavior derived from an acceptance criterion, preserved invariant or applicable regression. A mandatory guarantee needs a verdict once it applies to the integration candidate. |
| Critical guarantee | Mandatory guarantee whose violation can cause the material harm used to select full testing. |
| Collected case | Runner-native identity for one executed test instance, including its parameter identity where applicable. |
| Candidate | Tree that Stage 3 proposes to integrate, identified by repository and verified Git tree, or by a revision whose tree is independently resolved. |
| Controlled fault | Isolated historical regression or intentionally incorrect local implementation used to check that an assertion detects a specified violation. |

## Requirements

- REQ-01. WHERE a valid versioned project opt-in is present for a fresh owned delivery,
  THE SYSTEM SHALL bind its activation to the accepted draft and selected base before
  Stage 2 starts.
- REQ-02. IF opt-in is absent, THEN THE SYSTEM SHALL use existing delivery behavior
  without loading method-specific instructions or requiring testing-method evidence.
- REQ-03. IF the authoritative policy is invalid or no longer matches a bound
  activation, THEN THE SYSTEM SHALL hold further work and publication until the
  original policy is restored or an owner-authorized reconciliation is recorded.
- REQ-04. WHEN a leaf first reaches scenario selection, THE SYSTEM SHALL record the
  method, policy version, scope and reason before recording that leaf's test plan.
- REQ-05. IF the leaf meets a mandatory trigger in the selection table, THEN THE
  SYSTEM SHALL select full testing.
- REQ-06. WHILE calibration is enabled, THE SYSTEM SHALL keep the author's and
  reviewer's initial assessments independent until both are recorded.
- REQ-07. IF the author and reviewer disagree, THEN THE SYSTEM SHALL resolve the disputed
  consequence using the selection table and record the final method and rationale.
- REQ-08. WHEN a scope or policy reconciliation changes the recorded basis, THE SYSTEM
  SHALL revisit the method before additional test planning or implementation and
  invalidate affected evidence under the existing task amendment and recovery rules.
- REQ-09. WHEN short testing is selected, THE SYSTEM SHALL require a concise record of
  the observable outcome, plausible failure, inspected assertion or gap, and smallest
  adequate check at the affected boundary.
- REQ-10. WHEN full testing is selected, THE SYSTEM SHALL require an explicit mapping
  from each mandatory guarantee to its consequence, appropriate boundary and adequate
  check, with independent expected values for critical calculations.
- REQ-11. WHEN full testing is selected, THE SYSTEM SHALL obtain an independent omission
  assessment from the specification, contracts and affected boundaries before exposing
  the author's risk list or tests to that reviewer, and reconcile it before RED review.
  For critical or weakly testable work, complete this independent challenge before writing new tests.
- REQ-12. IF a critical guarantee applies, THEN THE SYSTEM SHALL require an isolated
  trial that passes on the healthy reference and fails on the intended assertion for a
  fault that violates that guarantee.
- REQ-13. WHEN a changed-behavior leaf requests its GREEN continuation, THE SYSTEM
  SHALL verify independent approval of every designated RED case observed against the
  recorded pre-change implementation with its frozen test bytes before allowing product
  implementation.
- REQ-14. WHEN Stage 2 Validation accepts a leaf or combined result, THE SYSTEM SHALL
  publish a reviewer-bound record for each applicable mandatory guarantee with its
  verified effective input identity and retained native evidence.
- REQ-15. WHEN a Stage 3 retarget or merge is proposed, THE SYSTEM SHALL require
  accepted evidence for the applicable guarantees in its verified candidate prefix
  before requesting the operation.
- REQ-16. IF a Stage 3 operation has uncertain effects or its candidate has changed,
  THEN THE SYSTEM SHALL reconcile the live effects and obtain the current acceptance
  described below before allowing further publication.
- REQ-17. WHEN a delivery encounters a prior quick or unowned task, THE SYSTEM SHALL
  preserve its existing handoff and exclude it from testing-method enrollment.
- REQ-18. WHEN the pilot evaluates rollout, THE SYSTEM SHALL produce a matched comparison
  record for ordinary InvestAI, the proposed integration, and BMAD with TEA under the
  protocol below before wider activation can be considered.
- REQ-19. IF the pilot confirms a miss of a mandatory guarantee, THEN THE SYSTEM SHALL
  suspend acceptance of affected pilot work until the effective check is restored and
  independently verified.
- REQ-20. IF following the selection rule caused a confirmed material miss, THEN THE
  SYSTEM SHALL record and version a targeted correction before resuming the affected scope.

## Data Model

| Record | Required fields and lifecycle |
| --- | --- |
| Project policy | Optional section in the tracked project runbook, read from the selected base. The activation record binds repository, integration branch, base commit, runbook path, activation, policy version and source digest, calibration setting and the accepted draft digest. |
| Leaf decision | Existing task plan or task evidence records policy version and digest, leaf, accepted scope identity, plausible defect and effect, reversibility, assertion locator or gap, selected method and rationale. Calibration adds immutable references to independently submitted assessments and their resolution. An amendment preserves the previous decision, identifies superseded evidence and resets affected independent gates. |
| Design evidence | Use the task's existing notes or evidence references. Record guarantee identity and origin, consequence, check or gap, assertion and real boundary. Full mode also records independent omissions, reconciled dispositions, and each critical guarantee's healthy and faulty observations. Cases may support multiple guarantees when each relevant assertion is observable. |
| Validation evidence | For each applicable mandatory guarantee record its stable criterion or invariant reference, decision digest, repository and tree, command and execution scope, effective input identity, collected case ID within that invocation, actual result, retained native artifact reference and digest, and the independent verdict over those fields. The actual input identity covers test and material fixture bytes, working directory, relevant environment and runner identity. Record approved characterization and justified no-test outcomes under their existing contracts. Keep immutable evidence in the existing private review or capture store outside the tested tree. Commit only the ordinary reference and state through the workflow. |
| Candidate inventory | For each frozen PR prefix record the PR, target and proposed tree, applied predecessor identities, applicable guarantee references, deferred guarantees and the prerequisite prefix for each. Keep the accepted evidence references and candidate verdict in the delivery record independently of the candidate tree. |
| Pilot comparison | Freeze the task and risk class, requirements, model and reasoning settings per role, method and tool versions, baseline revision, healthy reference, fault panel with severity, observation window, resource budget and acceptance rules. After evaluation retain per-arm detection, false failures and effort with an independently recorded disposition. |

## Contracts & Interfaces

### Activation and recovery

In the base commit's tracked project runbook, use a single `## Testing method policy`
section with `testing-methods: off` or `testing-methods: v1`. In the enabled case it
also requires `calibration: yes` or `calibration: no`. The supported policy version
resolves to the shipped selection and review instructions. Bind a digest of the
canonical activation fields and the shipped policy bytes, with their source identities.
An absent section or explicit off at intake disables the feature. Duplicate keys or
sections, malformed or unsupported settings, and an unreadable declared source block
enrollment. An uncommitted, draft or feature-branch declaration cannot activate the
current run.

Only the verified parent hands the bound activation to its Development child.
Load method-specific instructions only after admitting enabled activation. A
delivery already bound before this feature or admitted with activation off stays
on its original route. For a bound enabled run, compare the activation fields from
the current verified integration-branch tip and the locally resolved shipped policy
bytes to the bound digest at resume, before starting an affected leaf and before
Stage 3 retarget or merge. Read the branch tip through existing target verification.
The candidate and the working checkout cannot supply the authoritative declaration.
Unrelated runbook edits do not affect this comparison. An unverifiable tip, a new
policy digest, invalid settings or loss of the declaration holds progression.
Resume after restoring the bound versions, or after owner-authorized reconciliation
has recorded a valid new enabled binding and renewed every affected review.
Disabling applies to future deliveries. It cannot waive outstanding obligations in
an enabled delivery. Required evidence stays visible if an existing scope
amendment changes the applicability of a guarantee.

### Selection

| Observed consequence of the change | Required method |
| --- | --- |
| Direct change to charging or access decisions, or a change to inputs or wiring that can alter either decision | Full |
| Change to a critical financial calculation, including its inputs, units or wiring even with an unchanged formula, or a credible path to data loss or corruption, a confidentiality breach, or an irreversible operation | Full |
| Failure to meet an operational requirement could materially harm users or operations, or another concrete risk of material harm remains unresolved | Full |
| Other cases with no mandatory trigger or unresolved material risk, including a reversible local edit with an adequate boundary check | Short |

Apply full triggers before considering short. Judge materiality by the affected
user or asset, plausible impact, recovery and existing protection. For plans with
mixed effects, apply the table per leaf and record why adjacent changes can affect
a protected outcome. Selection is independent of the existing test level.

For calibration, the coordinator gives author and reviewer the same accepted
source scope and existing checks in separate contexts. It captures each initial
assessment under a distinct verified worker or qualified human reviewer identity
before revealing either assessment. For full testing, collect the independent
omission assessment before that reviewer receives the authored risk list or tests.
If a reviewer has seen material meant to remain hidden, use a fresh qualified
reviewer and keep the earlier record as superseded. An unavailable reviewer holds
the affected gate. On resume reuse intact sealed records only for the same inputs
and role boundaries. A changed input requires a fresh assessment where affected.

### Review and integration

- A passing existing test can witness a preserved guarantee if its assertion and fixture
  exercise that guarantee. Keep it outside the frozen new RED set and recheck it if
  material dependencies change. If mixed work requires new characterization of a
  preserved guarantee, use a separate preservation-only leaf meeting the existing
  characterization conditions. Hold for plan reconciliation if that split cannot be made.
- Before the Implementer's GREEN continuation, the coordinator accepts a distinct
  reviewer's verdict over the predicted and observed failure for every designated
  changed-behavior case. Bind baseline, authorized collection-only stub where applicable,
  test identity and observed assertion. A changed test or baseline requires renewed approval
  for affected cases under the existing amendment rules. GREEN additions can supplement
  the approved evidence. A GREEN-only case cannot retrospectively establish RED. If a new
  changed-behavior obligation lacks a sufficient RED witness, reconcile it through the
  existing test-plan amendment or separate authorized repair.
- For full testing, reconcile consequential omitted states and boundaries before RED
  review. When availability or latency is material, establish the workload, threshold
  and evidence source before planning completes. Send an unresolved material threshold
  back to planning. A trial is inconclusive if its healthy control fails, the expected
  assertion is not reached or a timeout prevents observation.
- Native execution evidence identifies the invocation and its collected case, including
  parameterization where applicable. When a structured result is incomplete, require
  usable native capture and verified effective inputs, or rerun under those conditions.
  A skipped, filtered, stale, ambiguous, partial, unreviewed or failed case leaves the
  guarantee unresolved. Reject results from different test or fixture bytes even if the
  case ID and claimed commit match.
- Freeze per-prefix applicability with the ordered publication manifest. Include
  mandatory guarantees delivered by the current PR, including fixes sharing it,
  applicable prior guarantees, and task and composite invariants whose prerequisites
  are now present. Defer a future guarantee only with its prerequisite PRs or composite
  and explicit reason. At the first prefix containing those prerequisites, that
  guarantee enters the required set. The final prefix has no unresolved mandatory
  guarantee. The reviewer records impact for each applicable prior guarantee. Uncertain
  impact requires current proof. Preserve the existing independent combined-result
  review for composites.
- Complete that prefix's candidate acceptance before requesting retarget or merge.
  For an unchanged candidate with valid evidence, reuse the acceptance record.
  Run any required new check in a permitted isolated checkout materialized from the
  verified frozen publication plan, including its current target and predecessor
  changes. Verify the checkout's index and actual candidate bytes against the expected
  Git tree, and fingerprint effective inputs before and after the invocation. Treat
  unexpected overlays, unaccounted inputs, changes during execution, and inability to
  materialize the candidate as unresolved evidence. A computed tree hash or a passing
  check at the PR head alone cannot establish what ran. If a candidate changes, rerun
  affected or ineligible checks and bind their independent verdicts to the new tree. Carry unaffected results only through the existing eligible
  reuse decision and independently accepted input equivalence. Retain existing ancestry,
  overlap, expected-head and live-policy checks. A conflicting target change follows the
  existing stop and separately authorized recovery path.
- Read back the actual effect of every publication request. If the provider has already
  integrated a different tree or the effect remains uncertain, report the discrepancy,
  withhold success and hold later writes while reconciling the actual tree and its
  evidence. A post-request target race cannot be treated as prior approval. Resume or retry
  only through the existing reconciliation procedure.
- Keep private requirements, assertions and artifacts in task evidence. The run log
  retains process telemetry only. Reuse existing task and review storage, provider
  artifacts, runner output and receipt handling.

### Pilot comparison protocol

1. Start with two fresh real InvestAI tasks. One affects a financial or access
   decision and one has a material operational threshold under load. Both exercise full
   testing. Use isolated copies for ordinary InvestAI, the proposed integration and
   BMAD with TEA. Freeze the ordinary process and selected BMAD and TEA route and
   versions before enrollment. Match the starting tree, requirements, tools, model
   and reasoning settings per role and resource budget. These two tasks leave short
   performance unmeasured. Before claiming a short-method benefit or considering wider
   adoption of both methods, enroll separate fresh short-eligible work under the same
   comparison protocol and report it by risk class.
2. Before authors see the tasks, an independent evaluator freezes the public test
   interface, healthy reference and fault manifest with IDs, severity, expected
   violated behavior and acceptance criteria. Freeze each arm's tests before running
   them against that shared interface and the same healthy and faulty references.
   Count detection only when a healthy control passes and the implicated assertion
   actually fails on the specified fault. Mark nonportable cases, incompatible fixtures
   and infrastructure failures inconclusive, with a reason. A clean healthy execution
   whose relevant assertion misses the fault is a missed detection.
3. Report serious misses, false failures on healthy controls and inconclusive cells
   per arm, then elapsed time and tokens from intake to independent acceptance or
   termination, including planning, review, rework and reruns. Preserve incomplete
   and unaccepted attempts and their spent effort. Cost per accepted task uses each
   arm's total effort divided by its accepted tasks. If none are accepted, report
   total effort and mark that ratio unavailable. Record test count, distinct guarantees,
   suite runtime and routing mistakes. State the observation window for later escaped
   defects. Report the defect, consequence and incremental cost of an observed
   protection gain in its risk class. Incomparable evidence cannot support wider activation.
4. Two tasks can justify another trial. A wider rollout requires an owner decision
   backed by representative risk classes, preserved mandatory guarantees and measured
   benefit against a comparable process. Suspend the affected scope on a confirmed
   mandatory miss, restore the effective check and obtain independent verification
   before restart. A local miss suspends its risk class. For a shared or unknown
   cause suspend new pilot enrollment across InvestAI and retain ordinary review.
   Require detection of the original failure and independent confirmation on a fresh
   representative case before lifting the suspension. Version the selection rule only when following the rule caused the
   miss. A test-design or fixture failure is corrected in its own evidence.

## Non-Functional Requirements

- Disabled behavior parity. Compare a disabled delivery against the existing workflow
  with the same inputs. It adds no method-specific instruction loads, review calls
  or acceptance records.
- Bounded short method. One concise task note and the existing evidence path suffice
  when ordinary checks already supply the required observations. Report time and tokens
  through acceptance per observed method and comparator. Mark the short method
  unmeasured until the separate short-eligible work is evaluated.
- Reproducibility. Use the existing validation commands and content-bound receipts.
  Compare checks on isolated trees, using controlled dependencies where required and
  preserving all mandatory project checks.
- Compatibility. Verify that supported Claude Code and Codex distributions resolve
  the same policy on the full Discovery route. Test disabled behavior and existing
  quick handoffs. Report live provider evidence separately from offline qualification.
- Confidentiality. Keep pilot fixtures isolated, use synthetic data and retain
  artifacts under the project evidence policy. Run-log output remains within the
  existing telemetry contract.

## Edge Cases & Failure Modes

| Case | Expected outcome | Requirements |
| --- | --- | --- |
| Missing opt-in or older consumer | Existing workflow executes with its ordinary eligibility and handoffs. | REQ-02, REQ-17 |
| Invalid version, removed policy or changed scope on resume | Hold or reconcile affected work and preserve prior decision and test history. | REQ-03, REQ-08 |
| Reviewer unavailable or initial choices exposed early | Hold the affected gate and obtain genuinely independent evidence. | REQ-06, REQ-11, REQ-13 |
| Cheap assertion passes despite incorrect boundary effects | The reviewer records the gap and requires the appropriate check. | REQ-09, REQ-10, REQ-14 |
| Mixed RED run includes an early pass, setup failure or wrong reason | Hold implementation until each changed-behavior case has the intended RED. | REQ-13 |
| Green suite skips a required case or supplies only an aggregate status | Hold the affected PR and obtain the executed result. | REQ-14, REQ-15 |
| Matching cases are from a different tree or actual input set | Reconcile the candidate and re-prove affected guarantees before integration. | REQ-14, REQ-15, REQ-16 |
| Retry presents valid accepted evidence for the same candidate | Reuse the record and continue existing publication checks. | REQ-15, REQ-16 |
| An earlier PR precedes a guarantee's final prerequisite | Record the deferral and prove the guarantee at its first applicable prefix. | REQ-15 |
| Provider reports a merge against a changed target | Hold later writes and reconcile the actual tree and evidence. | REQ-16 |
| Prior quick or unowned task reaches the delivery guard | Preserve the existing handoff and its artifacts. | REQ-17 |
| Pilot timeout, incomparable arm or missing critical fault | Report the uncertain comparison. Suspend affected acceptance for any confirmed mandatory miss. | REQ-18, REQ-19 |

## Acceptance Criteria

- AC-01 (REQ-01, REQ-04). Given a fresh owned delivery with valid opt-in and accepted
  draft, when Development is admitted, then the parent already holds the base, policy
  and draft binding. Before recording the first full Discovery leaf's test scenarios,
  the child records the method and binds it to that leaf and policy.
- AC-02 (REQ-02, REQ-03). Given off, absent, malformed, duplicate and unsupported base
  declarations and a dirty runbook that claims opt-in, when delivery is admitted,
  then off and absent preserve existing behavior, malformed, duplicate and unsupported
  declarations yield a hold, and the dirty copy cannot activate the feature.
- AC-03 (REQ-05, REQ-06, REQ-07). Given fixtures for every mandatory trigger including changed currency units feeding an unchanged formula, an adjacent
  reversible edit, and disagreements with and without unresolved material harm, when
  calibration runs, then initial choices stay hidden until both are sealed and the
  independent recorded decisions follow the selection table.
- AC-04 (REQ-03, REQ-08). Given a bound enabled choice and RED evidence, when identical
  inputs resume or an unrelated runbook edit lands in the integration branch, then
  the decision is reused. When scope changes or the policy at the verified branch tip
  is edited, disabled or removed, progress holds for applicable reassessment. A
  feature-branch copy cannot reactivate the run. Prior RED stays intact and affected
  evidence is superseded before work resumes.
- AC-05 (REQ-09, REQ-13). Given a short leaf with preserved and changed behavior, when
  the author records outcome, plausible defect, assertion or gap and adequate boundary
  check, then a passing preserved witness stays outside RED. A mixed run with a wrong
  failure, or a GREEN-only assertion offered as the sole changed-behavior witness,
  cannot satisfy pre-implementation RED approval.
- AC-06 (REQ-10, REQ-11, REQ-12). Given a full leaf with a critical calculation and an
  omitted historical record, when the reviewer independently analyzes the source before new test authoring, records the blind challenge and
  evaluates the isolated trials, then the omission is reconciled, the expected calculation
  is independent and each critical guarantee has a passing healthy observation and an
  intended fault assertion failure. A fixture failure or timeout leaves that evidence open.
- AC-07 (REQ-10, REQ-11). Given a material latency or availability requirement with an
  unspecified threshold, when full planning runs, then planning remains open until
  the workload, threshold and evidence source are recorded.
- AC-08 (REQ-14, REQ-15). Given a successful runner exit with a required case filtered
  or skipped, partial output, an ambiguous case identity or missing independent approval,
  when Stage 2 validates, then it publishes no accepted record for that guarantee.
  Stage 3 holds the affected PR and identifies the unresolved guarantee.
- AC-09 (REQ-14, REQ-15, REQ-16). Given accepted native results for an old tree,
  a verified planned hash with a checkout still at the PR head, or an overlay changing
  actual inputs with the same case ID, when Stage 3 evaluates the candidate, then it
  holds until affected obligations have accepted evidence from a verified materialization
  of the planned merge tree. On an unchanged candidate, complete evidence is reused
  without rerunning tests.
- AC-10 (REQ-17). Given a prior quick task and an unowned task, when owned delivery
  encounters them, then prior quick recovery follows its existing read-only handoff
  and the unowned attempt receives the existing ownership hold. Neither adds a method
  record or starts a new publication operation.
- AC-11 (REQ-14, REQ-15). Given preservation-only and justified no-test leaves, when each
  satisfies its existing evidence contract, then Stage 2 publishes the independent verdict
  and evidence reference and Stage 3 consumes it for that candidate. An unjustified
  no-test disposition for a mandatory testable guarantee holds Stage 3.
- AC-12 (REQ-18). Given the matched pilot tasks and frozen inputs, when one arm has a
  nonportable case or no accepted delivery, then the report accounts for every arm and
  required metric, marks incomparable outcomes and undefined ratios, and supplies no
  positive rollout verdict from such evidence. The two full-task comparisons report
  short performance as unavailable until separate comparable short-eligible work
  supplies that measurement.
- AC-13 (REQ-19, REQ-20). Given a confirmed mandatory miss, when the pilot adjudicates
  it as a selection-rule error or as a test-design error, then both paths suspend affected
  acceptance until independent recovery. The selection-rule error additionally records
  a new version and its rationale before restart. Verify class-local suspension for
  isolated causes and project-wide enrollment suspension for unknown or common
  causes. Neither scope reopens without detecting the original fault and independently
  confirming a fresh representative case.
- AC-14 (REQ-02, REQ-04, REQ-15). Given offline qualification for both supported harness
  distributions, when enabled full Discovery and disabled delivery fixtures run through
  both packages, then both apply the same selection and evidence rules and the disabled
  path preserves existing behavior.
- AC-15 (REQ-14, REQ-15, REQ-16). Given a stack where a later PR and its same-PR fix
  complete a composite, when Stage 3 verifies each prefix, then the earlier prefix
  records the future guarantee as deferred and admits its own verified obligations.
  The later prefix must prove the newly applicable composite guarantee and any affected
  earlier guarantee before retarget or merge.
- AC-16 (REQ-15, REQ-16). Given a pending publication or a target race after the
  last preflight, when the observed merge result differs from the verified candidate,
  then reconciliation reports the actual effect, withholds success and stops further
  writes without sending a duplicate merge.
- AC-17 (REQ-06, REQ-11, REQ-13). Given a reviewer exposed to a hidden author record,
  an unavailable reviewer, or a resumed RED review with changed bound test bytes,
  when the coordinator tries to continue, then it holds the affected gate until a
  qualified independent verdict covers the current inputs.

## Traceability

| Requirement | Acceptance criteria |
| --- | --- |
| REQ-01 | AC-01 |
| REQ-02 | AC-02, AC-14 |
| REQ-03 | AC-02, AC-04 |
| REQ-04 | AC-01, AC-14 |
| REQ-05, REQ-07 | AC-03 |
| REQ-06 | AC-03, AC-17 |
| REQ-08 | AC-04 |
| REQ-09 | AC-05 |
| REQ-10 | AC-06, AC-07 |
| REQ-11 | AC-06, AC-07, AC-17 |
| REQ-12 | AC-06 |
| REQ-13 | AC-05, AC-17 |
| REQ-14 | AC-08, AC-09, AC-11, AC-15 |
| REQ-15 | AC-08, AC-09, AC-11, AC-14, AC-15, AC-16 |
| REQ-16 | AC-09, AC-15, AC-16 |
| REQ-17 | AC-10 |
| REQ-18 | AC-12 |
| REQ-19, REQ-20 | AC-13 |

## Risks

| Risk | Impact and likelihood | Mitigation |
| --- | --- | --- |
| Shared omission despite agreeing on full | Material and already observed in calibration. | Independent omission review and healthy/faulty evidence for critical guarantees. |
| Aggregate success hides missing cases | Material when test selection or collection is incomplete. | Validate native collected results and bind them to the candidate. |
| Review overhead outweighs a protection gain | Plausible, particularly for routine work. | Keep short records concise and report full cost by risk class against matched comparators. |
| Pinned results become stale before merge | Plausible on active branches. | Check candidate identity at publication and reuse only independently accepted equivalent evidence. |
| A small pilot overstates generality | Likely if related tasks are treated as independent samples. | Freeze a matched protocol, disclose missing classes and require representative evidence for wider activation. |

## Assumptions

- A-01 | Activation scope | Resolved: project opt-in with InvestAI first and global default off | Source: 2026-12-11 architecture decision, section 4 | Reversible: yes
- A-02 | Policy storage | Resolved: an explicit project runbook declaration bound to the delivery, with detail in existing records | Source: original pilot's runbook activation and existing project-scoped verification | Reversible: yes
- A-03 | Workflow tier | Resolved: independent method selection on the current full route for fresh owned deliveries, with existing handoffs for prior quick work | Source: delivery child handoffs and architecture decision's limited pilot | Reversible: yes
- A-04 | Candidate evidence format | Resolved: collected identity, native result, verified tree and independent verdict in existing task evidence | Source: architecture decision, integration acceptance | Reversible: yes
- A-05 | Pilot rollout evidence | Resolved: freeze workload and resource limits for the chosen tasks before measurement and report them by risk class | Source: architecture decision, comparison protocol | Reversible: yes
- A-06 | Stack applicability | Resolved: attribute guarantees to their first verifiable prefix and independently reconcile candidate-specific evidence | Source: protected publication's ordered PR stack and scoped verification | Reversible: yes

## Decisions

The 2026-12-11 design decisions are carried into the requirements. The two methods
share one selection policy, suite audits are triggered separately, and wider adoption
depends on comparable evidence rather than routine activation.

## Clarifications

### Session 2026-12-16

- The owner asked for a versioned specification in Orchestrail. The requested
  publication covers this specification.

### Session 2026-12-20

- The owner requested autonomous delivery of this specification. Integration targets
  main, the repository default. The InvestAI comparison uses isolated copies and
  synthetic fixtures. It does not publish consumer changes or activate other projects.
- The ordinary comparator is the tracked InvestAI procedure at enrollment, including
  any existing independent test review. Preserve unavailable measurements as unknown,
  report the affected comparison as inconclusive and withhold broader rollout.

- The existing InvestAI selection and measurement protocols supply the indirect
  financial trigger, pre-authoring challenge and suspension boundaries. Retain
  these safeguards for the matched trial.

## Open Questions

- Non-blocker. Which fresh InvestAI tasks and operating threshold will the evaluator
  enroll? Decide and freeze these inputs before the comparison.
- Non-blocker. Which runner-native case IDs and output formats are supported in
  the pilot paths? Confirm the existing outputs during Discovery. Use native evidence
  when a structured reader leaves an outcome unresolved.

## Notes

An implementation sequence is to add policy and selection first, then the short and
full flow hooks and Stage 2 evidence, then the Stage 3 admission check and recovery
fixtures. Qualify the disabled path and both harness packages before the InvestAI
pilot. The pilot remains isolated and reversible at the project declaration.
Continue the current selection behavior for all other projects.

Use the repository's existing [scoped verification contract](../../../rules/contract-verification.md)
and [protected publication contract](../../../rules/contract-delivery.md#protected-publication).
Existing Finalization evidence remains governed by the
[delivery-bound acceptance decision](../../adr/0048-task-036-delivery-bound-acceptance-evidence.md).

## Readiness Checklist

**READY FOR DEVELOPMENT**

1. PASS. The goal states the delivery outcome and the first rollout boundary.
2. PASS. Scope exclusions preserve the existing quick and standalone paths.
3. PASS. Each requirement has a stable identifier and an observable EARS behavior.
4. PASS. The requirements and acceptance criteria trace in both directions.
5. PASS. Each acceptance criterion specifies an observable outcome.
6. PASS. Qualification, compatibility, privacy and pilot cost have verifiable checks.
7. PASS. Activation, decisions, native evidence and candidate records have defined contracts.
8. PASS. Cases cover missing policy, mixed results, changed inputs, resume and publication races.
9. PASS. Material assumptions and deferred pilot inputs are recorded.
10. PASS. No implementation blocker remains open.
11. PASS. Existing behavior citations were verified in the source tree.
12. PASS. Testing methods and existing workflow tiers use distinct terminology.
13. PASS. Policy, execution, validation, publication, qualification and pilot form a bounded delivery.
14. PASS. Independent review met the score threshold with no open critical or major finding.

Review: 2 rounds, score 100/100, critic: sub-agent, open: none.
