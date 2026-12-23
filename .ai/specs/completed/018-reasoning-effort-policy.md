---
status: done
completed_task: 018-reasoning-effort-policy
completed_at: 2026-12-21
---

# 018. Reasoning effort policy by role, stage, complexity and harness capability

## Source

- **2026-12-02 refinement:** Reconcile the existing English specification against delivered
  specs 011 and 012, current canonical workflow and capability contracts, and the active
  peer specifications. Keep the historical request, identifiers and sequential scope.
- **2026-11-25 scope reconciliation:** Spec 027 consolidated the former spec 23. The historical
  design remains at Git revision `42325d2` and supplies provenance only.

- **Current dependencies:** 005, 006, 012, 015 and 017 (`.ai/specs/README.md`).
  The original roadmap labels below are historical.

- **Origin:** workstream 7 ("reasoning effort") of the owner's token-optimization request of
  2026-10-21. Roadmap row 7 of `.ai/specs/README.md` → "Nine token optimization workstreams" — "Role/stage/complexity-based effort,
  capability checks, conservative fallback, measured quality" — and dependency row
  `.ai/specs/README.md` → "Dependency order" (order 12, prerequisites 04, 05, 10, 13, 15, disposition "New
  workstream 7"). The shared acceptance gates G1–G8 (`.ai/specs/README.md` → "Shared acceptance gates") are part of
  this specification's acceptance contract.
- **Previous revision:** 2026-10-28 (reconciled 2026-11-06), written in Russian. The full
  Russian text is retrievable from the git history of this file at
  `060ce6dbc7116002ac5e6cd47981cfd3c13d60ff`. Every requirement and acceptance identifier is
  preserved below. Faithful English translation of its request (translated from Russian;
  previous revision §1–§3, §4 and §10; the remaining sections §5–§9 and §11 are summarized in
  one line each):
  - Implementation review of 2026-11-06 (originally English, quoted): "Disposition: Planned;
    model-resolution foundations delivered. … Delivered evidence: Selection supports an
    explicit recommendation fallback with a reasoning_effort field and keeps
    unsupported/unknown capability states explicit. Outstanding scope and limits: The
    versioned role/stage/risk effort policy, verified setting application, and independent
    quality/economic qualification are not delivered. A fallback field alone is not this
    policy."
  - Status (§1): "Future capability of workstream 7 of the request of 2026-10-21. … Current
    model selection uses the existing catalog and suitability rules; the orchestrator
    separates the executor from the independent reviewer and keeps the executor between its
    checkpoints. A versioned effort policy by role/stage and qualified cheaper values are not
    considered implemented. … Settings of a specific installed harness and the exact syntax
    are verified at implementation against its version and authoritative information; the
    fields below are not a claim about current provider parameters."
  - Goal (§2): "Use only actually supported effort settings, choose them by role, stage,
    complexity and risk, and honestly record what was requested, permitted by the harness and
    observed. Mechanical work is performed by a deterministic tool when that suffices. Complex
    and critical work keeps a conservative configuration until alternatives are
    independently qualified."
  - Ownership (§2): "018 owns the resolution of a supported setting. The model catalog and
    availability belong to 04, harness capabilities to 09, measurement to 05, qualification to
    10, verification to 15, the escalation decision to 17. 17 is a later consumer of setting
    resolution, not a prerequisite of 16. Until 019's repair policy is enabled, the existing
    stops and owner-authorized assignments apply; no autonomous escalation arises from this
    specification."
  - Out of scope (§2): "invented parameters, transferring level names between providers, a
    learned router, automatic change of model/provider, production cost limits and a promise
    of visibility of hidden reasoning tokens."
  - Terms (§3): requested effort — "the intent of the owner, the task or the policy"; resolved
    setting — "the exact value the current verified capability allows to be passed to the
    selected model"; confirmation of application — "only an acceptance of the parameter
    explicitly returned by the harness; absent confirmation is not invented"; observed effort
    — "the execution characteristic actually disclosed by the harness; may remain unknown";
    policy intent class — "a local notion of complexity/risk, not a universal numeric
    provider scale"; minimum quality floor — "an approved suitability constraint of a
    configuration for a task class".
  - Invariants (§3): "1. The same level name on different models does not mean the same
    computation, quality or cost. 2. A sent parameter does not prove its application, let
    alone the actual amount of reasoning. 3. Unknown measures are not recorded as zero. 4. An
    unsupported parameter is not sent at random. The model is not silently substituted. 5. A
    cheaper setting does not become the default without qualification of the full result under
    10. 6. A stage switch resolves the setting anew; a cheap mechanical action does not lower
    the next complex check."
  - REQ-01: "Define an optional versioned policy by role (`orchestrator`, `Arbiter`,
    `Implementer`, `Validator`), stage, complexity, risk, ambiguity and task kind. For
    sufficient mechanical actions prefer deterministic tools. Planning, uncertain
    architecture, critical invariants and complex verification keep conservative minimum
    floors."
  - REQ-02: "Supported model/harness settings are described in a single 04/09 registry: exact
    syntax, allowed values, scope, date/version of confirmation and states of
    unknown/unsupported. Cross-provider equating of names and invented token budgets are
    forbidden."
  - REQ-03: "Priority: an explicit approved owner/run override, an approved task override, a
    qualified role/stage policy, the previous suitable conservative harness value. All
    options are checked against quality floors. A conflict with a floor is shown for decision;
    it is not hidden by lowering or by ignoring the request."
  - REQ-04: "If effort control is absent or application cannot be confirmed, use the
    documented suitable value without unsupported parameters and separately record requested,
    resolved and observed. Observed remains unknown when data is absent. Substituting the
    model for the sake of a setting without permission is forbidden."
  - REQ-05: "On stage change, recovery and retry keep the policy's provenance and determine
    suitability anew. Inheriting the cheap effort of a mechanical stage into a complex fix or
    review is not allowed. The decision to escalate belongs to 17; here only the supported
    setting is checked."
  - REQ-06: "Until an independent evaluation of the quality and full cost of the accepted
    result under 012, keep the previous defaults. An offline check of setting resolution proves
    the correctness of the parameter choice, not the quality of the model."
  - REQ-07: "Account under 006 for full input/output, the available part of reasoning, cache,
    time, failures, retries, verification and escalation. Reasoning tokens already included in
    output are not paid twice. The absence of a separate counter does not equal absence of
    reasoning."
  - REQ-08: "Old plans remain valid; describe disable/rollback and satisfy G1–G8. Ordinary
    setting resolution and checks do not call the provider and do not start a paid
    experiment."
  - AC-01 (REQ-01, REQ-03): "Tabulated roles/stages/risks yield the expected rule and source.
    Architectural/critical uncertainty keeps the floor; an incompatible override and a rule
    conflict are explicitly detected."
  - AC-02 (REQ-02, REQ-04): "Supported values are passed exactly. An unknown model/version and
    an unsupported value produce no invented argument or model change. Requested, resolved,
    confirmed and observed are distinguished."
  - AC-03 (REQ-05): "Stage change, recovery and 019's escalation use one registry and recheck
    the floors. A mechanical stage's setting is not inappropriately inherited; the
    session-scope limitation is respected."
  - AC-04 (REQ-06, REQ-07): "An unqualified economical entry does not become the default. A
    synthetic report accounts for verification/repair, unknown measures and the part of
    reasoning included in output without double counting. An offline scenario is not
    presented as an evaluation of live model quality."
  - AC-05 (REQ-08): "An old plan, absent policy, viewing a decision without a run, disable and
    resume keep the current behaviour. No network/paid calls occur during resolution and
    offline checks."
  - Summarized: §5 sketched a capability registry keyed by exact harness/model version and a
    declarative policy record with `require_exact`; §6 an eight-step deterministic resolution
    algorithm; §7 stage change and recovery (no claimed switch inside a live worker; RED and
    GREEN stay in one Implementer); §8 qualification only through a separate 10 plan; §9 an
    error/fallback table; §11 an implementation order (verify capabilities, schema, offline
    scenarios, wiring to 13/05, rollback documentation).

## Context & Problem

Baseline 2026-12-21, revision 2fbda00e. See ADR-0051, rules/contract-model-selection.md
and rules/contract-model-reasoning.md for paired overrides and the separate legacy path.
scripts/model_plan.py and scripts/selection_checkpoint.py enforce active-provider bindings.
workflows/spec-run.md covers early Arbiter creation and sequential delivery including
composite scopes. Both harnesses have scoped generic sub-agent support in their capability
records. Neither establishes an effort argument. A schema alone or a golden CLI option
cannot establish permitted worker configuration. scripts/lint-instructions.py reads
extensions inside Capability records. scripts/deploy-skills.py deploys them.
scripts/usage_telemetry_contract.py supports opaque effort dimensions. Comparative reports
remain advisory. See the shared roadmap gates and scripts/golden_report.py.
tests/model-workflow.py checks the split contracts. The guard inventory in
tests/fixtures/validator-runtime/source_guard_exceptions.json pins consumers and catalog
documentation. Preserve every pinned dependency through the mandatory reasoning rule.

Baseline citations for current-code claims throughout (line numbers before implementation):
- Selection and source checks: rules/contract-model-selection.md:12-65,
  rules/contract-model-guidance.md:6-23, rules/contract-model-reasoning.md:7-21,
  workflows/discovery-select-model.md:227-245, scripts/model_plan.py:382-395,
  scripts/selection_checkpoint.py:105-185 and scripts/selection_checkpoint.py:324-357.
- Roles and routing: rules/contract-orchestration-roles.md:25-80,
  workflows/spec-run.md:366-383, workflows/spec-run.md:439-460,
  workflows/spec-run.md:982-987, workflows/spec-run.md:1125-1126,
  workflows/atomic-execution.md:117, workflows/execution-execute.md:58-69,
  docs/MODEL-CATALOG.md:175-181.
- Current evidence: harness/claude/capabilities.md:111-118, harness/codex/capabilities.md:25-33,
  rules/contract-phases.md:75, scripts/lint-instructions.py:753-770,
  scripts/lint-instructions.py:1059, scripts/deploy-skills.py:611,
  scripts/usage_telemetry_contract.py:537 and scripts/usage_telemetry_contract.py:2911,
  scripts/golden_report.py:813-875, scripts/golden_manifest.py:366-369,
  tests/model-workflow.py:164-177 and .ai/specs/README.md:140.

- Frozen dependencies and comparative evidence: tests/fixtures/validator-runtime/source_guard_exceptions.json:3624-3633,
  scripts/golden_manifest.py:862-865, scripts/golden_cases.py:112-115,
  scripts/usage_telemetry_contract.py:499-502, scripts/usage_telemetry_contract.py:2911-2915,
  scripts/usage_telemetry_adapter.py:20-24, scripts/deploy-skills.py:610-614,
  .ai/specs/README.md:96-111.

A leaf recommendation can guide today's explicit request without an effort-specific
declaration. The repository has no common effort policy decision and dispatch record for
the covered roles. A policy therefore needs a separate capability gate, an auditable
fallback and a qualification rule before a lower value can be sent.

## Goal

Resolve reasoning effort offline for each covered sequential worker spawn from the leaf's
existing recommendation, optional owner policy, current runtime evidence and the worker
tool's applicable options. Preserve the supported recommendation path when the owner has
no enabled policy, including resolver failure. Require verified support for policy- or
escalation-chosen parameters and qualifying evidence for a lower policy target. Record the
decision before dispatch and keep actual effort unknown until separate execution evidence
can support it.

## Scope

1. A per-harness `sub-agent-effort` extension record (DM-1) in the shipped
   capability section, with anchored value, order, default and parameter lines; shipped as `unknown`
   unless evidence is collected at implementation.
2. An optional owner policy file (DM-2) with `target` and `minimum` rules matched on role,
   stage, quality floor, hard constraints and leaf kind, an optional spec 012 qualification
   reference (DM-3) and a bounded owner raise.
3. A standard-library helper `scripts/effort-policy.py` with `resolve` and `check-policy`
   commands (C-1–C-3): pure, offline, deterministic.
4. A per-leaf complexity and recommendation line written by the model-selection workflow
   (DM-4).
5. A task-level, protected, append-only `## Effort Decisions` section (DM-5) written by the
   dispatcher.
6. Dispatcher integration for the `/spec-run` Arbiter, Implementer and Validator spawns and the
   leaf worker spawn of the single-session executors; harness rejection; resolver
   unavailability; the disable switch (C-4).
7. The effort dimension source string offered to spec 006 (C-5) and the contracts exposed to or
   consumed from specs 005, 006, 012, 027, 011, 015, 017, 019 and 020 (C-6); G1–G8 conformance (C-8).
8. A companion guide `docs/EFFORT-POLICY.md`, domain vocabulary entries, an ADR and a
   standalone acceptance suite `scripts/check-effort-policy.py` (C-7).

## Out of Scope

- Model or provider selection, replacement, eligibility and fallback, which stay with
  `contract-model-selection → ### Model columns and resolution` and spec 005.
- Orchestrator-session effort, per-message or live-worker changes, inline execution,
  inline Discovery children, the quick tier, `/spec-draft` critics and `/bugfix`.
- Worker spawns admitted by the parallel scheduler. Spec 027 owns parallel dispatch,
  claims and recovery. Including those spawns in the effort policy requires a later
  policy version with its own schema and writer contract (C-6).
- Changing the current recommendation heuristic (`workflows/discovery-select-model.md`),
  adding a shipped policy, asserting effort targets or budgets, or equating provider levels.
- Running, scheduling or approving a golden experiment or any other paid model run.
- Repair and escalation authorization (019), new decomposition signals (020), and
  choosing deterministic tools for mechanical work (016 and 020).
- Writing telemetry, measuring reasoning tokens, adding a confirmation-of-application
  field or changing spec 006's schema. C-5 supplies an attribution label. REQ-10 records
  an explicit rejection.
- Changing spec 015's `checkpoint_attempt` schema.

## Actors & Roles

| Actor | Allowed actions | Forbidden |
|---|---|---|
| Owner | Writes, versions, disables or removes the policy file; adds qualification references after adopting a spec 012 `promote` verdict; sets `owner_raise`; collects capability evidence | — |
| Dispatcher — the `/spec-run` Orchestrator, or the single-session executor (`execution-execute`, `atomic-execution`) when it spawns a leaf worker | Builds the request, runs the resolver, appends `## Effort Decisions` lines, passes the effort parameter only on `outcome: requested`, stops on `outcome: stop` | Editing or deleting decision lines; choosing a value the decision did not resolve; retrying another value after a rejection |
| Resolver `scripts/effort-policy.py` | Reads the capability file, the policy file, the qualification files the policy names and the request; prints one decision | Writing any file; network access; starting processes; reading other paths |
| Model-selection workflow | Writes `effort-input:` lines into `## Effort Inputs` after verified bulk selection | Running the resolver |
| Worker (Arbiter, Implementer, Validator) | Runs at the effort it was spawned with | Writing `## Effort Decisions` |
| Spec 019 policy (future) | Supplies an `escalation` value in the request | Bypassing the capability gate |

## Terminology

| Term | Definition | Source |
|---|---|---|
| Reasoning effort | A harness-specific setting, chosen when a worker is spawned, that the harness documents as controlling how much the model reasons. Values are exact strings of one harness; equal strings on different harnesses are unrelated. | Previous §3 invariant 1 |
| Effort value | One exact token from a harness's declared `sub-agent-effort values:` line (DM-1), or a token the session exposes. | New |
| Harness default | Spawning without any effort parameter. Its level is unknown unless DM-1 declares `default:`. Written `harness-default` in records. | New; `rules/contract-model-reasoning.md:7-21` |
| Recommended effort | The per-leaf level from the model-selection workflow (existing). | `workflows/discovery-select-model.md` |
| Requested effort | The effort the precedence of C-3 settles on before the capability gate: an effort value or `harness-default`. Only DM-5's unavailable line writes `unknown`, because no decision exists. | Previous §3; model analogue `.ai/memory/architecture.md` |
| Resolved effort | The permitted parameter value selected for the contemplated spawn, or `none`. The decision is recorded before the tool call. See C-4 for rejection and interruption. | Previous §3 |
| Actual effort | The effort the execution used, from separate execution evidence. Always `unknown` in this spec. | Previous §3 "observed"; `rules/contract-model-reasoning.md:7-21` |
| Baseline | Today's behaviour for a spawn: the recommended effort for an Implementer whose recommendation applies (C-3 step 2), otherwise `harness-default`. | New; G4/G7 |
| Effort policy | The optional owner file DM-2. | Previous REQ-01 |
| Target rule / minimum rule | A policy rule that sets the requested effort when no recommendation applies / that raises a lower requested effort. | New |
| Owner raise | `owner_raise: true` on a target rule whose value is the highest declared value: the owner's explicit acceptance that the top value is not a lowering (C-3 step 3). | Previous REQ-03 "explicit approved owner override" |
| Provably at least / provably lower | The C-3 comparisons on a declared ascending order. | New |
| Qualification | A DM-3 reference to a spec 012 comparison whose verdict is `promote` and bound to its manifest and applicable to the same model and the matched role effort (DM-3). | spec 012 DM-6 Manifest, `Promotion rule (REQ-12)` |
| Spawn (dispatch) | One start of a worker, including recreation after interruption or rejection. A message to a live worker is not a spawn. Not the run-log `dispatch` marker (`rules/contract-run-log.md`). | `rules/contract-orchestration-roles.md:25-80`, `rules/contract-orchestration-roles.md:25-80` |
| Decision | The resolver's output DM-7 for one spawn. | New |
| Quality floor | The ordinal 1–5 demand floor computed by `quality_floor` (`scripts/model_selection.py:30-107`). Used here as the complexity signal. | Spec 005 |

Rejected synonyms: "reasoning level" for an effort value outside quotations of existing text;
"applied effort" (use resolved for what was sent and actual for what ran); "budget" for
effort.

## Requirements

### Preserved identifiers, restated

- **REQ-01 Policy matching.** WHEN the resolver evaluates a spawn with a valid policy, THE
  resolver SHALL treat as matching exactly the rules whose every `match` condition holds for
  the request under DM-2 → Matching and whose `levels` object has a key equal to the
  request's `harness`.
- **REQ-02 Capability declaration.** THE SYSTEM SHALL declare exactly one DM-1
  `sub-agent-effort` extension record in each shipped `capabilities.md`, using the
  `unknown` form when evidence for that runtime is unavailable.
- **REQ-03 Precedence.** WHEN the resolver computes the requested effort, THE resolver SHALL
  apply the steps of C-3 in their listed order: policy, baseline, target rule, minimum rule,
  escalation, gate, enforcement.
- **REQ-04 Capability gate.** IF the requested effort is an effort value and any C-3 step 6
  check fails, THEN THE resolver SHALL set `resolved` to `null` and `outcome` to
  `not-requested` (or `stop` under REQ-13 or REQ-42) with the first failing check's reason code, and
  SHALL NOT resolve any other value.
- **REQ-42 No lowering through a blocked raise.** IF a policy- or escalation-chosen
  value fails the gate and the baseline would have sent a recommendation, THEN THE
  resolver SHALL stop when the harness default cannot be proved at least as high as
  that baseline, with reason `baseline-would-lower`.
- **REQ-05 One decision per spawn.** WHEN preparing a covered worker invocation,
  THE dispatcher SHALL resolve effort once using C-4, including its unusable-resolver path.
- **REQ-43 Apply the decision.** WHEN dispatching a recorded and admitted decision,
  THE dispatcher SHALL apply its exact effort argument or omission as specified in C-4.
- **REQ-44 Live-worker continuation.** WHEN messaging a live worker, THE dispatcher
  SHALL preserve its original setting without making a spawn decision.
- **REQ-06 Qualified lowering.** IF a matching target rule's value is not provably at least the
  baseline and the rule has no valid `owner_raise`, THEN THE resolver SHALL apply that rule
  only when a matching rule's `qualification` verifies under DM-3, and otherwise SHALL keep
  the baseline with reason `rule-unqualified` (no qualification) or `qualification-invalid`
  (verification failed).
- **REQ-07 No invented measurement.** THE decision SHALL carry `actual: "unknown"` and a
  `dimension_source` string (C-5), and SHALL contain no token count, cost, duration or other
  numeric measure of reasoning.
- **REQ-08 Compatibility without a policy.** IF no policy is used (file absent, `--no-policy`, or
  the disable switch) and the request's `escalation` is `null`, THEN THE resolver SHALL preserve the
  baseline request and gate it as specified in C-3 step 6.

### Persistence and reporting

- **REQ-09 Decision line before spawn.** WHEN an ordinary decision is ready,
  a preparation yields an effort `stop`, or spec 019 admits the prepared
  decision, THE dispatcher SHALL append exactly one keyed DM-5 DECISION
  before the corresponding stop or dispatch handoff under C-4 step 5.
- **REQ-10 Harness rejection.** IF the harness explicitly rejects a spawn's effort
  parameter before worker creation, THEN THE dispatcher SHALL follow the effort-refusal
  transition in C-4 step 7.
- **REQ-33 Report line.** WHEN a DM-5 line is appended, THE dispatcher SHALL report one line
  `effort: <key> model <model> requested <requested> resolved <resolved|none> actual unknown
  (<reasons|none>)` in its run output (`rejected-by-harness` in place of the values for a
  rejection line).

### Stops and degraded paths

- **REQ-11 Invalid policy.** IF the policy file exists and fails DM-2 validation, THEN THE
  resolver SHALL print a decision with `outcome: "stop"` and reason `policy-invalid` and exit
  1.
- **REQ-12 Policy conflict.** IF two matching rules of the same `kind` name different values
  for the request's harness, THEN THE resolver SHALL print a decision with `outcome: "stop"`
  and reason `policy-conflict` and exit 1.
- **REQ-13 Enforced minimum.** IF a matching minimum rule has `enforce: true` and the
  effective effort of the decision (the resolved value, or `harness-default` when nothing is
  resolved) is not provably at least that rule's value, THEN THE resolver SHALL set
  `outcome: "stop"`, add reason `minimum-unsatisfied` and exit 1.
- **REQ-34 Stop before spawn.** WHEN a decision has `outcome: "stop"`, THE dispatcher SHALL
  NOT spawn the worker and SHALL stop with the C-4 stop message.
- **REQ-14 Resolver unusable.** IF the resolver cannot be run or does not return a usable
  result (C-4 step 4: Python 3.11+ or the helper missing, exit 2 or 3, any other exit code, or
  stdout that is not a DM-7 document, including a crash or a kill by the tool's own command time
  limit), THEN THE dispatcher SHALL use the fallback or stop prescribed in C-4 step 8. A policy file that
  exists counts whatever its content: without the resolver the dispatcher cannot tell a malformed
  file from a valid one, so a malformed file with an unusable resolver stops as well (a
  malformed file with a working resolver stops under REQ-11).
- **REQ-39 Today's rule without a usable resolver.** IF REQ-14 applies to an ordinary route without a pending refusal retry floor
  and either no policy file exists or the disable switch is in effect, THEN THE dispatcher SHALL decide the effort
  parameter itself by today's rule, as C-3 step 2 and step 6c do with the capability treated as
  `unknown` (REQ-37, A-26): for an Implementer spawn whose C-4 recommendation is a level token
  (not `none` and not `not-configurable`) made for the spawn's own model identity (REQ-17,
  REQ-18, REQ-36), THE dispatcher SHALL send that level as the effort parameter only when the
  REQ-35 observation shows the parameter exposed with that level among its enumerated values; in
  every other case (Arbiter, Validator, no usable recommendation, parameter absent, unknown or
  without enumeration, level not enumerated) it SHALL spawn without an effort parameter. This path never applies a policy or escalation value. Required escalation uses
  the preparation-only interface in C-4. Where it can read
  the harness capability record and the record declares `state: no`, it SHALL send no parameter.
- **REQ-40 No fallback for an owner policy.** WHILE a policy file exists and the disable switch
  (REQ-21) is not in effect, THE dispatcher SHALL NOT apply REQ-39: a policy that cannot be
  evaluated is a stop (REQ-14, REQ-11, REQ-12, REQ-13), never today's rule. A value chosen by a
  policy rule (`policy-target`, `policy-minimum`), and any lowering of the baseline, therefore
  reaches a spawn only through a usable resolver; REQ-39 can send only the leaf's own
  recommendation, which is today's request.
- **REQ-41 Unavailable line.** WHEN REQ-39 applies, THE dispatcher SHALL append one DM-5
  UNAVAILABLE line before it spawns (REQ-09) and report it (REQ-33): outcome `requested` with
  `requested` and `resolved` both the level sent, or outcome `not-requested` with `requested
  unknown` and `resolved none`; reasons in C-2 order holding the codes that C-3 steps 2 and 6 would add for that decision, then `resolver-unavailable`,
  then the cause code of C-2 (Unusable-resolver output). For a harness other than `claude` or
  `codex` (C-4 step 2) no DM-5 line can be written (DM-5 admits only those two); the dispatcher
  applies REQ-39 and reports with `key = unrecorded` (REQ-33) without a line.
- **REQ-31 Unusable capability section.** IF the capability file is unreadable or its
  `### sub-agent-effort` subsection is absent or violates DM-1, THEN THE resolver SHALL treat the
  capability as `invalid` with reason `capability-invalid` and continue C-3 (exit 0 unless
  REQ-11, REQ-12 or REQ-13 applies).
- **REQ-21 Disable switch.** WHERE the environment variable `ORCHESTRAIL_EFFORT_POLICY`
  is set to a value other than the empty string or `on` (documented value `off`; the rule of
  spec 014 REQ-32), THE dispatcher SHALL invoke the resolver with `--no-policy` for every spawn of
  the run.

### Inputs

- **REQ-15 Complexity line.** WHEN the model-selection workflow records `selection: complete`
  in bulk mode, THE workflow SHALL write one DM-4 `effort-input:` line per current leaf in
  a separate protected `## Effort Inputs` provider block after verified selection-read.
- **REQ-16 Unknown complexity.** IF a leaf has no `effort-input:` line, or the spawn is an
  Arbiter, THEN THE dispatcher SHALL send `complexity.quality_floor: null` and
  `complexity.hard_constraints: null`.
- **REQ-17 Recommendation applicability.** IF a non-null Implementer recommendation
  cannot be tied to the same exact worker identity, THEN THE resolver SHALL use
  `harness-default` as the baseline with the C-3 identity reason.
- **REQ-18 Not-configurable recommendation.** IF the same-model recommendation is
  `not-configurable`, THEN THE resolver SHALL use `harness-default` as its baseline
  with `recommendation-not-configurable`.
- **REQ-29 Escalation input.** WHEN a request carries `escalation`,
  THE resolver SHALL evaluate and report the declared value under C-3 step 5
  and return the DM-7 `escalation_check` for spec 019 to consume.
- **REQ-30 Request validation.** IF the arguments violate C-1 or the request violates DM-6,
  THEN THE resolver SHALL exit 2 with one `<code>: <detail>` line on stderr (C-2) and print
  nothing on stdout.
- **REQ-35 Session observation.** WHEN preparing a contemplated spawn, THE dispatcher
  SHALL construct its fresh, invocation-specific observation using C-4 step 2.
- **REQ-36 Legacy recommendation.** IF an Implementer has no usable DM-4 line,
  THEN THE dispatcher SHALL derive its recommendation from applicable current-format
  checkpoint evidence under C-4 step 2, including `null` when that evidence is absent,
  ambiguous, stale or incompatible.
- **REQ-38 Missing recommendation.** IF an Implementer request has `recommendation: null`,
  THEN THE resolver SHALL use `harness-default` as the baseline with reason
  `recommendation-unavailable`.
- **REQ-37 Session-only recommendation.** IF the requested effort's source is
  `recommendation` and the capability is `unknown` or `invalid`, THEN THE resolver SHALL
  apply the session checks of C-3 step 6 instead of failing, adding
  `session-only-recommendation`.

### Helper properties

- **REQ-19 Determinism.** THE resolver SHALL print byte-identical stdout for
  identical argument values and file bytes.
- **REQ-45 Resolution isolation.** THE resolver SHALL stay within C-1's I/O boundary.
- **REQ-20 Policy check.** WHEN `check-policy` runs, THE resolver SHALL validate the policy
  (and, with `--capabilities`, each rule value against that harness's declared values) and
  print the C-1 summary, exiting 0 when valid and 1 otherwise.

### Delivery

- **REQ-22 Dispatcher text.** THE SYSTEM SHALL define C-4 in the mandatory
  rules/contract-model-reasoning.md closure under ### Reasoning effort resolution.
  Name all C-4 sites there. Preserve the mandatory selection load in each frozen workflow.
- **REQ-23 Protected section.** THE delivery SHALL list `## Effort Decisions`, `## Effort Inputs` and `## Effort Bindings` under task-level
  `state.md` in the state-files contract's `## Protected Sections Contract`.
- **REQ-24 Capability behaviour row.** THE SYSTEM SHALL publish the C-4 capability
  row in `rules/contract-phases.md → ## Capabilities`.
- **REQ-25 Guide.** THE delivery SHALL add `docs/EFFORT-POLICY.md` with the DM-1, DM-2, DM-3
  schemas, one runnable fictional example per command and the disable and rollback procedure;
  an entry for it in `docs/README.md`; one sentence cross-linking it and `docs/MODEL-CATALOG.md` in the reasoning rule; and table rows for `effort-policy.py` and `check-effort-policy.py` in
  `scripts/README.md`.
- **REQ-26 Standalone suite.** THE delivery SHALL add `scripts/check-effort-policy.py`
  (C-7), SHALL NOT register it in `scripts/validate-contracts.sh` or `scripts/sync.sh`, and
  SHALL add no file under `tests/`.
- **REQ-27 Decision record.** THE delivery SHALL add an Accepted ADR recording DM-1, DM-2, the
  C-3 precedence, the session-only recommendation path, the owner raise, the qualification
  rule, the `## Effort Decisions` section and the new stops, indexed in `.ai/adr/index.md`.
- **REQ-28 Frozen suite intact.** THE delivery SHALL leave every check expression of
  `scripts/validate-contracts.sh` and every file under `tests/` byte-identical, and the full
  validator SHALL pass on the delivered tree.
- **REQ-32 Vocabulary.** THE delivery SHALL add the terms Reasoning effort, Harness default,
  Effort policy and Effort decision to `.ai/principles/domain.md → ## Vocabulary`.

## Data Model

All entities are **new** unless marked. JSON is UTF-8; files over 1,048,576 bytes are
rejected; duplicate object keys, `NaN`/`Infinity` and unknown keys are invalid everywhere.
"Token" means a string matching `^[A-Za-z0-9][A-Za-z0-9._-]{0,31}$`.
An effort token excludes `harness-default`, `session-default`, `none`, `unknown` and
`not-configurable` (case-sensitive). These sentinels are valid only where listed
explicitly. A parameter name matches `^[A-Za-z_][A-Za-z0-9_]{0,63}$`. "Model identity" means
`<provider>/<id>` matching `^(anthropic|openai)/[^\s|;]{1,256}$` or the literal
`session-default` (a spawn without a model override).

### DM-1 Capability subsection `### sub-agent-effort` (extends `harness/<id>/capabilities.md`)

Position: the last subsection inside `## Capability records`, before the next level-one or
level-two heading or end of file. Place the single `name: sub-agent-effort` block directly
under its subsection heading. This structure lets the shipped linter collect the key
without a second declaration (`scripts/lint-instructions.py`) and leaves the
earlier `## git-rails` section outside the edit
(`harness/claude/capabilities.md`, `scripts/validate-contracts.sh`).

```text
### sub-agent-effort

name: sub-agent-effort
state: yes
runtime: <runtime name and version>
verified: <YYYY-MM-DD>
evidence: <URL or repository-relative path>

Limitations: <one paragraph>

sub-agent-effort values: <token>, <token>, …
sub-agent-effort order: ascending
sub-agent-effort default: <token>
sub-agent-effort parameter: <token>
```

| Line | Rule (validated by the resolver unless marked) |
|---|---|
| Heading | Exactly one line `### sub-agent-effort` in the file; the subsection runs to the next level-one, level-two or level-three heading or the end of file |
| Record (`name:` … first empty line) | Spec 011 DM-4 grammar: keys `name`, `state` (`yes`/`no`/`unknown`), `runtime`, `verified` (valid `YYYY-MM-DD`), `evidence` (repeatable, no whitespace); `runtime`, `verified` and ≥1 `evidence` required unless `state: unknown`. Extension record name `sub-agent-effort` |
| `Limitations:` paragraph | A line starting `Limitations: ` must follow the record. Its content is not validated by the resolver; AC-16 checks that it says resolved is not actual |
| `sub-agent-effort values:` | Exactly once in the section. `none` iff `state` is not `yes`; otherwise one or more unique effort tokens joined by `, ` |
| `sub-agent-effort order:` | Exactly once. `ascending` (values listed lowest to highest, with evidence) requires `state: yes` and ≥2 values; otherwise `unknown` |
| `sub-agent-effort default:` | Exactly once. An effort token from `values` when evidence establishes the omitted-argument default across the declaration scope, otherwise `unknown` |
| `sub-agent-effort parameter:` | Exactly once. An exact spawn tool parameter name when `state: yes`, otherwise `unknown`. The sentinel `unknown` is never a valid name. |

Meaning of `state: yes`: the harness's worker-spawn mechanism used by the shipped workflows
accepts an effort setting at spawn with the listed values, per the cited evidence for the
named runtime. `no`: the documented mechanism has no such setting for that runtime. The
section contains no `.ai/` path, `T-NN` id or `ADR-NNNN` (it is deployed into the always-on
context, `scripts/deploy-skills.py`). The resolver reads the source checkout's file
(`$SOURCE_ROOT/harness/<id>/capabilities.md`), which is authoritative; the deployed always-on
copy is refreshed by sync and is not read by the resolver.

### DM-2 Policy file (owner configuration)

Path: `${XDG_CONFIG_HOME}/orchestrail/effort-policy.json` when `XDG_CONFIG_HOME` is set and
non-empty, otherwise `~/.config/orchestrail/effort-policy.json` (the pattern of
`workflows/discovery-select-model.md`). Optional; never created by any workflow.

```json
{
  "schema_version": 1,
  "policy_id": "owner-policy",
  "policy_version": "1",
  "rules": [
    {
      "rule_id": "validators-at-least-high",
      "kind": "minimum",
      "enforce": false,
      "match": {"roles": ["validator"], "stages": null, "quality_floors": [4, 5],
                "hard_constraints": "any", "leaf_kinds": null},
      "levels": {"claude": "high"}
    }
  ]
}
```

| Field | Rule |
|---|---|
| `schema_version` | `1` |
| `policy_id`, `rule_id` | `^[a-z0-9][a-z0-9-]{0,63}$`; `rule_id` unique in the file and cannot be `none` |
| `policy_version` | `^[0-9]+(\.[0-9]+){0,3}$` |
| `rules` | Array of 0–256 rules; an empty array is valid |
| `kind` | `target` or `minimum` |
| `enforce` | Boolean; required for `minimum`; forbidden for `target` |
| `owner_raise` | Optional boolean, `target` only; default `false` |
| `qualification` | Optional DM-3 object, `target` only; default absent |
| `match.roles` | Non-empty unique subset of `arbiter`, `implementer`, `validator` |
| `match.stages` | `null` (any) or non-empty unique subset of `context`, `execution`, `validation` |
| `match.quality_floors` | `null` (any, including unknown) or non-empty unique integers 1–5 |
| `match.hard_constraints` | `any`, `present` (known non-empty list) or `absent` (known empty list) |
| `match.leaf_kinds` | `null` (any) or non-empty unique subset of `ordinary`, `fix` |
| `levels` | Object with 1–2 keys, each `claude` or `codex`, each value an effort token |

All `match` keys are required. **Matching.** A rule matches a request when:
`request.dispatch.role ∈ roles`; `stages` is `null` or contains `request.dispatch.stage`;
`quality_floors` is `null` or contains a non-null `request.complexity.quality_floor`;
`hard_constraints` is `any`, or `present` with a known non-empty list, or `absent` with a known
empty list (a `null` list matches only `any`); `leaf_kinds` is `null` or contains a non-null
`request.dispatch.leaf_kind`; and `levels` has the key `request.harness`. A rule's value is
`levels[request.harness]`.

Where a file is read, take one bounded byte snapshot from a regular file and parse the
same bytes used for its hash. A successful open through a symlink must still resolve
to a regular file. Refuse pipes, sockets, devices and directories without blocking.
A missing policy means only confirmed path absence. Other policy read errors,
including permission errors and broken links, are `policy-invalid`. Evidence and
request read errors follow their respective failure contracts.

### DM-3 Qualification reference

```json
{"report": "/abs/report.json", "report_sha256": "<64 hex>",
 "manifest": "/abs/manifest.json", "manifest_sha256": "<64 hex>",
 "candidate": "B", "baseline": "A"}
```

Paths are absolute; digests 64 lowercase hex; variant ids match `^[A-F][a-z0-9-]{0,15}$`
(spec 012 DM-6). The 1,048,576-byte limit of check 1 is this spec's own: spec 012 sets no size
limit on `report.json`. A report or manifest above it is rejected as unreadable evidence
(`qualification-invalid`) and the rule applies no lowering; this is a documented limit, not a
defect, and the conservative reading. For a rule with value `v` evaluated for request harness `h`, the reference
verifies when all hold:

1. Both files are regular files of at most 1,048,576 bytes whose SHA-256 equals the given
   digest. Both parse as JSON objects with exact integer `schema_version: 1`. The closed-key
   rule for this specification's own objects does not close the external spec 012 objects.
   Validate the consumed fields, reject duplicate keys at any depth and ignore additional
   spec 012 fields.
2. The report has `kind: "observed"`, its nonempty `experiment_id` matches the manifest's,
   and its `config_sha256` equals SHA-256 of the canonical manifest object with its
   top-level `approval` member omitted. Reuse the digest semantics in
   `scripts/golden_manifest.py`; canonical JSON is UTF-8 with sorted keys,
   compact separators, unescaped Unicode and no trailing newline
   (`scripts/golden_cases.py`). The report contains exactly
   one comparison for the two distinct named IDs with verdict `promote`, has measured
   entries for both IDs and uses the manifest's `baseline_variant`.
   (`scripts/golden_report.py`, `scripts/golden_report.py`.)
3. The manifest contains exactly one variant for each named ID. Both variants have
   availability `recorded` or `executable`, `adapter: h`, and the four role keys in
   spec 012 DM-6. For every role in the rule's `match.roles`, both variants name the
   same nonempty exact model ID, the candidate uses effort `v`, and the baseline
   uses effort `"session-default"` (the CLI representation of omitted effort). The
   compared model ID for the dispatched role equals the exact ID part of the request's
   `<provider>/<id>` identity, with provider corresponding to the harness. A request
   model of `session-default` may use DM-6 `default_model` for that comparison.
   (`scripts/golden_manifest.py`, `.ai/specs/completed/012-golden-run-tests.md`,
   `.ai/specs/completed/012-golden-run-tests.md`.)
4. The owner selects and pins the report and manifest for the rule only after adopting
   the comparison for the matched roles and runtime scope. Hash and configuration
   matching guard against mixing evidence; the local policy is the trust boundary.

Any other result is `qualification-invalid`. Executable variants apply a uniform
effort to all roles, so an observed comparison can measure a configuration change
across the whole worker group. The owner must decide whether that evidence covers
the matched role and deployed worker-spawn mechanism. The resolver checks exact
model and matched-role effort, and does not infer that the CLI gives a spawn tool
effort support. The current spec 012 adapter enum is `claude` or `null`, so it supplies
no verifying Codex reference. This describes the current evidence limit.
(`scripts/golden_manifest.py`,
`.ai/specs/completed/012-golden-run-tests.md`,
`.ai/specs/completed/012-golden-run-tests.md`.)

### DM-4 `effort-input:` line (companion to `## Model Selection`)

After successful selection-read, the sole writer atomically replaces only the active
provider block in ## Effort Inputs. Header "provider: <openai|anthropic> sha256 <hex64>"
binds SHA-256 of canonical JSON (UTF-8, sorted keys, compact separators, ensure_ascii)
of the ordered active provider selection rows including row and description hashes.
Use the same verified bulk inputs for floor and constraints. Require matching current
provider, digest and complete ordered leaf set on read. Preserve other providers and
all checkpoint bytes. Interrupted or stale companion data is missing. Invalid automatic
selection always stops. Write one line per current leaf:

```text
effort-input: <leaf_id> floor <1-5> hard <none|c1,c2> recommended <token|not-configurable|none> for <model identity>
```

Pattern: `^effort-input: (T-[0-9]{2,}[a-z]?(-fix-[a-z0-9]+(-[a-z0-9]+)*)?) floor [1-5] hard (none|[a-z-]+(,[a-z-]+)*) recommended ([A-Za-z0-9][A-Za-z0-9._-]{0,31}|not-configurable|none) for ((anthropic|openai)/[^\s|;]{1,256}|session-default)$`.
`floor` is the helper's `quality_floor` (`scripts/model_selection.py:30-107`); `hard` lists the leaf's hard constraints in `HARD_CONSTRAINTS` order
(`scripts/model_selection.py:30-107`); `recommended` is an effort token or one of the two explicit sentinels, recording the reasoning recommendation already
recorded for that leaf (`none` when the record holds no single level); `for` is the identity
the recommendation was made for. Existing checkpoint lines are unchanged. Legacy checkpoints
without these lines remain valid under C-4 step 2 (REQ-16, REQ-36). A DM-4 row is
usable only with the current checkpoint and verified scope digests. A malformed,
duplicate or stale row supplies no DM-4 complexity and the dispatcher applies
the same legacy recommendation rule as for a missing row.

### DM-5 `## Effort Decisions` (task `state.md`, protected, append-only)

Created by the dispatcher on the first DM-5 line of the task, after the last existing section.
Lines are appended to the existing section and never edited, reordered or removed.
The sole writer serializes allocation and insertion before dispatch. An append failure
stops that spawn visibly. On retry, re-read the section. A durable decision with no
confirmed spawn consumes its key, and a recreated attempt uses the next number.
Before allocating, require at most one `## Effort Decisions` heading. DECISION
and UNAVAILABLE keys start at 1 and advance by 1 per scope and role in document
order. Check key and dispatch roles agree, only Arbiter keys use `task`, and a
REJECTION follows a requested record for its key with no earlier rejection.
A gap, extra section, duplicate allocation, invalid row or unmatched rejection
stops the contemplated spawn. Report the first offending line number without
its contents. Publish changes atomically under the existing single state writer
before dispatch. The owner can recover the state from durable history. Exactly three line forms, each a
full-line match:

```text
DECISION    ^- (?P<key>KEY) \| (claude|codex) \| (arbiter/context|implementer/execution|validator/validation) \| model (MODEL) \| outcome (requested|not-requested|stop) \| requested (EFFORT|harness-default) \| resolved (EFFORT|none) \| source (baseline|recommendation|policy-target|policy-minimum|escalation) \| policy ([a-z0-9][a-z0-9-]{0,63}@[0-9]+(\.[0-9]+){0,3}|none) \| reasons ([a-z-]+(,[a-z-]+)*|none)( \| audit (DIGEST|none) (DIGEST|none) (DIGEST|none) (RULES|none) (EFFORT|none))?$
REJECTION   ^- (?P<key>KEY) \| rejected-by-harness$
UNAVAILABLE ^- (?P<key>KEY) \| (claude|codex) \| (arbiter/context|implementer/execution|validator/validation) \| model (MODEL) \| outcome (requested|not-requested) \| requested (EFFORT|unknown) \| resolved (EFFORT|none) \| source none \| policy none \| reasons ([a-z-]+,)*resolver-unavailable(,[a-z-]+)*$
```

with `KEY` = `(T-[0-9]{2,}[a-z]?(-fix-[a-z0-9]+(-[a-z0-9]+)*)?|task)\.(arbiter|implementer|validator)\.[1-9][0-9]*`,
`MODEL` = `(anthropic|openai)/[^\s|;]{1,256}|session-default`, `TOKEN` =
`[A-Za-z0-9][A-Za-z0-9._-]{0,31}`.
`EFFORT` excludes the reserved tokens. `DIGEST` matches `[0-9a-f]{64}`.
`RULES` is a sorted, unique, comma-separated list of DM-2 rule IDs. Each new
DECISION writes the `audit` suffix. Its five fields are, in order, the policy
byte digest, capability byte digest, observed runtime digest, decision rule IDs,
and `baseline_resolved`. Missing data is `none`. A legacy DECISION without the
suffix remains readable with unknown evidence. The digest distinguishes two
policy files carrying the same owner-assigned version.

- Key: `<scope>.<role>.<n>`; `<scope>` is the leaf id or `task` for the Arbiter; `<n>` = 1 +
  the number of existing DECISION and UNAVAILABLE lines with the same scope and role.
- DECISION mapping from DM-7: harness ← `harness`; `<role>/<stage>` ← `dispatch.role` and
  `dispatch.stage`; model ← `model`; outcome ← `outcome`; requested ← `requested`; resolved ←
  `resolved` or `none`; source ← `source`; policy ← `policy.policy_id@policy.policy_version`
  or `none`; reasons ← `reasons` joined by `,` in DM-7 order, or `none` when empty.
- UNAVAILABLE mapping (REQ-39, REQ-41): the dispatcher writes it without a DM-7 document.
  Outcome `requested` goes with `requested` equal to `resolved`, both the level sent; outcome
  `not-requested` goes with `requested unknown` and `resolved none`. `source` and `policy` are
  always `none`. `reasons` lists the C-3 codes of the decision, `resolver-unavailable`, and the
  cause code, in C-2 order. The grammar is a backward-compatible widening of the earlier form: a
  line `outcome not-requested | requested unknown | resolved none | ... | reasons
  resolver-unavailable` still matches, and readers treat the cause code as optional on such
  earlier lines; lines written under REQ-41 always carry it.
- A REJECTION line follows its `requested` DECISION or UNAVAILABLE line and
  repeats its key. A rejection line does not allocate another sequence number.

### DM-6 Resolver request (`--request FILE`)

```json
{"schema_version": 1, "harness": "claude", "model": "anthropic/example-model",
 "dispatch": {"role": "implementer", "stage": "execution", "scope": "T-03", "leaf_kind": "ordinary"},
 "complexity": {"quality_floor": 4, "hard_constraints": []},
 "recommendation": {"value": "high", "for": "anthropic/example-model"},
 "escalation": null,
 "session": {"parameter": "exposed", "parameter_name": "effort", "values": ["low", "medium", "high"], "runtime": "Fixture 1"}}
```

| Field | Rule |
|---|---|
| `harness` | `claude` or `codex`; must equal the `--capabilities` file's parent directory name |
| `model` | Model identity of the spawn: the identity resolved under `### Model columns and resolution`, or `session-default` when no model override is passed |
| `default_model` | Optional exact provider/model identity, permitted only when `model` is `session-default`, and only with current invocation evidence for the default-worker route. Omit when unknown. Used for identity matching in DM-3 and C-3. It never becomes an override. |
| `dispatch.role` / `stage` | Exactly `arbiter`/`context`, `implementer`/`execution`, or `validator`/`validation` |
| `dispatch.scope` | `task` iff role `arbiter`; otherwise a leaf id (DM-4 leaf pattern) |
| `dispatch.leaf_kind` | `null` iff role `arbiter`; otherwise `fix` when the scope contains `-fix-`, else `ordinary` (a mismatch is invalid) |
| `complexity.quality_floor` | Integer 1–5 or `null`; must be `null` for the Arbiter |
| `complexity.hard_constraints` | `null` or unique names from `HARD_CONSTRAINTS`; must be `null` for the Arbiter |
| `recommendation` | `null`, or `{"value": effort token or "not-configurable", "for": model identity}`; must be `null` unless role `implementer` |
| `escalation` | `null` or `{"value": effort token, "reference": "^[A-Za-z0-9][A-Za-z0-9._:-]{0,127}$"}` |
| `session.parameter` | `exposed`, `absent` or `unknown`; `values` is a non-empty unique effort-token array or `null`, and must be `null` unless `exposed` |
| `session.parameter_name` | Exact valid name when `exposed`, `null` when `absent` or `unknown`. Missing in a legacy request is treated as null, which cannot authorize a send. |
| `retry_floor` | Optional non-null effort token only when `session.parameter` is `absent` for a refusal retry. It records the prior eligible recommendation when distinct from the refused value. |
| `session.runtime` | Optional nonempty runtime/version string from current local evidence for this invocation. Missing is unknown; never copy it from the declaration to satisfy the gate. |

### DM-7 Decision (stdout of `resolve`)

Canonical JSON: sorted keys, `ensure_ascii=False`, separators `,` `:`, one trailing LF.

| Field | Value |
|---|---|
| `schema_version`, `kind` | `1`, `"effort_decision"` |
| `harness`, `model`, `dispatch` | Copied from the request |
| `baseline` | Effort token or `"harness-default"` (step 2) |
| `requested` | Effort token or `"harness-default"` |
| `source` | Source of `requested` (C-2) |
| `resolved` | Effort token or `null` |
| `resolved_parameter` | Exact DM-6 `session.parameter_name` when requested, else `null` |
| `baseline_resolved` | Effort token admitted by an isolated baseline gate check, or `null` |
| `escalation_check` | `null` when the request has no escalation, otherwise `{"declared_supported": bool, "resolved_at_least_declared": bool}` per C-3 steps 5 and 7 |
| `session_runtime_sha256` | SHA-256 of the UTF-8 observed runtime string, or `null` if unknown |
| `actual` | `"unknown"` |
| `outcome` | `requested`, `not-requested` or `stop` |
| `reasons` | Unique C-2 codes sorted by their C-2 table order |
| `rules` | Sorted `rule_id`s per C-3 → Rule listing |
| `policy` | `null` when the policy is absent, not used or invalid; otherwise `{"policy_id", "policy_version", "sha256"}` (SHA-256 of the file bytes) |
| `capability` | `{"state": "yes"|"no"|"unknown"|"invalid", "runtime": string|null, "verified": string|null, "sha256": string|null}`. The digest covers the exact bounded capability bytes, or is null when a complete bounded snapshot is unavailable. |
| `dimension_source` | C-5 string |

The decision carries no input path, artifact content or arbitrary request text.
A runtime string in a declaration or observation is one line of at most 128
printable ASCII characters with no path separators.

## Contracts & Interfaces

### C-1 Command line

```text
python3 -B -I scripts/effort-policy.py resolve --capabilities FILE (--policy FILE | --no-policy) --request FILE
python3 -B -I scripts/effort-policy.py check-policy --policy FILE [--capabilities FILE]
```

- A `--policy FILE` path that does not exist means "policy absent" (reason `policy-absent`);
  `--no-policy` adds reason `policy-not-used`. Repeated, missing or unknown options, or both
  `--policy` and `--no-policy` → exit 2.
- `check-policy` prints one canonical JSON document `{"schema_version":1,"kind":
  "effort_policy_check","valid":bool,"policy":{"policy_id","policy_version","sha256","rules":
  <count>}|null,"errors":[{"code","detail","rule_id"}]}`. Error codes: `policy-absent` (file
  missing), `policy-invalid` (any DM-2 violation; `detail` names the JSON path), and, with
  `--capabilities`, `value-not-declared` (a rule value for that harness absent from its
  declared values, or the section not `state: yes`). `rule_id` is the rule's id or `null`.
  `errors` is sorted by code, then by `rule_id` with `null` first, then by `detail`.
- The helper checks `sys.version_info >= (3, 11)` before any other work and exits 3 otherwise;
  so that this check, not a syntax error, decides on an older interpreter, the entry file as a
  whole uses only syntax older Python 3 interpreters parse and loads any 3.11-only code after the
  check (spec 020 A-26: entry module plus path-loaded engine).

The helper only reads named files and policy-referenced qualification artifacts,
apart from loading the interpreter, standard library and shipped helper code.
It opens no socket, starts no process and writes no file, including bytecode.

### C-2 Exit codes, sources and reason codes

| Exit | Meaning |
|---|---|
| 0 | `resolve`: decision with outcome `requested` or `not-requested`. `check-policy`: valid |
| 1 | `resolve`: decision with outcome `stop`. `check-policy`: not valid |
| 2 | Invalid arguments or request; stdout empty; stderr one line `invalid-arguments: <detail>` or `invalid-request: <JSON path>` without file contents |
| 3 | Python older than 3.11; stderr `unavailable: python` |

For `invalid-arguments` the detail is one of `unknown-option`,
`duplicate-option`, `missing-option`, `conflicting-options` or `unsupported-command`.
For `invalid-request` and policy schema errors, the detail is a JSON path with
only predefined field names and numeric indices. An unknown key identifies its
parent. A read or parse failure identifies `$`. Omit supplied paths, flags, decoder
text, content, keys and values from every diagnostic.

Sources: `baseline`, `recommendation`, `policy-target`, `policy-minimum`, `escalation`.

Reason codes, in this order: `policy-absent`, `policy-not-used`, `policy-invalid`,
`policy-conflict`, `recommendation-unavailable`, `recommendation-identity-unknown`,
`recommendation-model-mismatch`,
`recommendation-not-configurable`, `recommendation-precedes-target`, `owner-raise`,
`rule-qualified`, `rule-unqualified`, `qualification-invalid`, `minimum-raised`,
`minimum-unverifiable`, `minimum-unsatisfied`, `baseline-would-lower`, `escalation-raised`,
`escalation-unverifiable`, `harness-default`, `capability-invalid`, `capability-unknown`,
`capability-unsupported`, `value-not-declared`, `session-only-recommendation`,
`session-runtime-unverified`, `session-parameter-mismatch`, `session-unknown`, `session-parameter-absent`,
`session-value-absent`, `resolver-unavailable`,
`resolver-python`, `resolver-missing`, `resolver-failed` (the last four DM-5 UNAVAILABLE only).

**Unusable-resolver output.** An unusable resolver prints no DM-7 document; the only
machine-readable signal is exit 3 with stderr `unavailable: python` (above). The dispatcher
derives the cause code of the DM-5 UNAVAILABLE line from what it observed: `resolver-python`
(exit 3 with that stderr line), `resolver-missing` (the interpreter or `scripts/effort-policy.py`
cannot be started or found), `resolver-failed` (anything else: exit 2, any other exit code, a
crash, a kill by the tool's own command time limit, or stdout that is not a DM-7 document). The
UNAVAILABLE line is therefore this contract's output for an unusable resolver, and carries what
the dispatcher needs: the decision it took under REQ-39 and the cause.

### C-3 Resolution algorithm

Let `cap` be `invalid` (REQ-31), or the section's `state`. A usable positive
declaration matches the current invocation only when `session.runtime` exactly
matches the declaration's `runtime`. Let `V` be the declared values for a usable
positive declaration, else empty. Record `capability-invalid` when parsing fails,
even for a default or stop decision. `rank(x)` is the index of `x` in `V` when `order: ascending` and
`x ∈ V`; `rank("harness-default")` is `rank(default)` when `default` is a token, else
undefined; every other rank is undefined. `a` is **provably at least** `b` when `a == b`, one is `harness-default` and the other is its
known declared effort token, or both ranks are defined and `rank(a) ≥ rank(b)`. `a` is **provably lower** than `b` when both
ranks are defined and `rank(a) < rank(b)`.

1. **Policy.** Load the policy unless absent or `--no-policy` (adding `policy-absent` or
   `policy-not-used`). Invalid → mark stop with `policy-invalid` and treat the rule set as
   empty. Otherwise compute the matching rules (DM-2); if two matching rules of the same kind
   have different values → mark stop with `policy-conflict` and treat the rule set as empty.
   Continue with step 2 in every case.
2. **Baseline.** For an Implementer choose the first case: a null recommendation
   uses default with `recommendation-unavailable`. If either side lacks an exact
   identity, use default with `recommendation-identity-unknown`. If the exact
   identities differ, use default with `recommendation-model-mismatch`. An applicable
   `not-configurable` uses default with `recommendation-not-configurable`.
   Otherwise use the recommendation with source `recommendation`. The
   contemplated exact identity is `model` when explicit, else the independently
   observed `default_model`. Two `session-default` markers establish no match.
   Arbiter and Validator use default. Default means `harness-default` and
   source `baseline`. Set `baseline` and `requested` from this step.
3. **Target.** Let `T` be the matching target rules (all have one value `v`). If `T` is
   non-empty: when the source is `recommendation`, keep it and add
   `recommendation-precedes-target`. Otherwise:
   a. `v` provably at least `requested` → set `requested = v`, source `policy-target`;
   b. else if some rule in `T` has `owner_raise: true`, `order: ascending` holds and `v` is the
      last element of `V` → set `requested = v`, source `policy-target`, add `owner-raise`;
   c. else if some rule in `T` has a `qualification` that verifies (DM-3) → set
      `requested = v`, source `policy-target`, add `rule-qualified`;
   d. else keep `requested`; add `qualification-invalid` when some rule in `T` has a
      `qualification`, otherwise `rule-unqualified`.
4. **Minimum.** Let `M` be the matching minimum rules (one value `m`). If non-empty:
   `requested` provably lower than `m` → `requested = m`, source `policy-minimum`, add
   `minimum-raised`; `requested` provably at least `m` → no change; otherwise no change and add
   `minimum-unverifiable`.
5. **Escalation.** For declared effort `e`, apply the rank comparison in step 4
   with source `escalation` and codes `escalation-raised` / `escalation-unverifiable`.
   Independently gate the exact `e` as source `escalation` using step 6,
   without emitting the isolated gate's reasons. Set
   `escalation_check.declared_supported` to whether that isolated gate would
   send `e`. If it would omit `e`, add `escalation-unverifiable` even when
   the rank comparison retained a higher, supported recommendation. The
   recommendation-only exception never establishes support for declared
   escalation effort. Step 7 completes the check.
6. **Gate.** If a stop is marked, set `resolved: null` and skip to step 7. If
   `requested == "harness-default"` → `resolved: null`, `not-requested`, add
   `harness-default`. Otherwise evaluate in order; the first failing check adds its code and
   gives `resolved: null`, `not-requested`:
   a. capability: `cap` = `no` fails (`capability-unsupported`). `cap` = `invalid` or
      `unknown` adds `capability-invalid` / `capability-unknown`; it fails unless `source` is
      `recommendation`, in which case add `session-only-recommendation` and go to c.
   b. positive declaration: if the runtime does not match, use
      `session-runtime-unverified`. Otherwise a different known observed field
      name adds `session-parameter-mismatch`. On either mismatch, fail policy
      or escalation. A recommendation may proceed to c with
      `session-only-recommendation`. With a matching runtime and field,
      `requested ∉ V` fails with `value-not-declared`.
   c. session: `absent` fails with `session-parameter-absent`, and `unknown`
      or exposure without a usable name and enum fails with `session-unknown`.
      A token outside the observed enum fails with `session-value-absent`.
   If all pass set `outcome: requested`, `resolved = requested` and
   `resolved_parameter = session.parameter_name`. Otherwise clear the name
   along with the value.
7. **Enforcement and output.** Preserve any previously marked stop. For a decision
   that reached the gate, set effective effort to `resolved`, or `harness-default`
   when `resolved` is null. Add `minimum-unsatisfied` for each enforced minimum
   whose floor is not proved by effective effort. When an explicit policy or
   escalation request fails the gate, re-evaluate the original recommendation
   with step 6 as an isolated check. If that recommendation would have been sent
   and the harness default is not provably at least that recommendation, add
   `baseline-would-lower`. If a refusal retry supplies `retry_floor`, also add
   `baseline-would-lower` when the default cannot be proved at least that floor.
   Either enforcement code sets `outcome: stop` and clears the resolved value
   and name. Compute `baseline_resolved` by applying the gate to the original
   baseline in isolation. This adds no reasons and cannot send an alternative.
   If escalation is present, set `escalation_check.resolved_at_least_declared`
   to true only when the final outcome is `requested` and `resolved` is
   provably at least the declared escalation value. On a `stop` it is false.
   `escalation_check.declared_supported` remains the separate isolated result.
   Print DM-7 and exit per C-2.

**Rule listing (`rules`).** The ids of: every rule in `T` when step 3 set `requested`
(branches a–c); every rule in `M` when step 4 raised; the two or more conflicting rules on
`policy-conflict`; every enforced minimum rule that caused `minimum-unsatisfied`. Empty
otherwise, and always empty on `policy-invalid`.

### C-4 Dispatcher procedure (mandatory reasoning rule → `### Reasoning effort resolution`)

**Binding precedence over all steps, examples and retries.** ADR-0051 remains binding.
For automatic Implementers read verified active provider selection first. Prepare C-4
before selection-dispatch. @session-default maps to session-default with null recommendation,
never to an observed named choice. Omit both overrides even with a known default.
A literal provider/session-default is a named model. Named overrides must equal the
authorized pair including effort omission. Stop conflicting policy, fallback or escalation
before authorization. Keep existing explicit eligibility and D-01. Task-wide Arbiter,
independent Validator and eligible unpaired manual paths have no automatic Implementer grant.
After grant but before launch the sole writer must durably append exactly one
`grant: <decision-key> execution_id <execution_id>` to protected ## Effort Bindings
outside DM-5. Each key and execution_id is unique. Check both against DM-5 and the
unchanged selection ledger. Missing, corrupt or ambiguous bindings or failed persistence
prevent launch and require reconciliation. Recheck the exact
overrides and inputs before use. After reservation, drift, refusal, interruption and
uncertain outcomes require selection reconciliation. Never retry or omit arguments on
a spent grant, including after reconciliation. Step 7 retry applies only without a grant.
Test these boundaries and reject Codex qualification even with fabricated adapter data
(scripts/golden_manifest.py).

1. **When.** Apply before sequential `/spec-run` Arbiter (Step 1),
   Implementer (4.2, after model eligibility) and Validator (4.3) worker calls
   and recreations. `execution-execute` cites this rule in its model handoff
   before calling `atomic-execution`. `atomic-execution` applies it only before
   an already authorized worker call, including direct invocation. The calling
   dispatcher owns the decision and state write. Neither citation adds any
   worker call. Inline execution, messages, `--dry-run` and parallel-scheduler
   worker calls skip the effort decision.
2. **Request.** Resolve the harness directory and model using the existing model
   contract. Read the current leaf's DM-4 line for complexity. Use nulls without a
   usable line and for the Arbiter. For the Implementer, use the DM-4 recommendation
   when available. A DM-4 `recommended none` maps to null. If there is no usable DM-4
   line, preserve the existing checkpoint rule: read the current leaf's explicit
   per-leaf recommendation and identity from `## Model Selection`. Use it only when
   the checkpoint still applies to this leaf and unambiguously supplies one exact
   level token or `not configurable` bound to one exact model identity. Map
   `not configurable` to `not-configurable` and any missing or ambiguous result to
   null. This legacy read does not write or migrate the checkpoint. An explicit
   identity still passes REQ-17. Arbiter and Validator send a null recommendation.
   A current exact default-worker identity may populate `default_model` without
   changing the model call. Only spec 019 can supply non-null escalation.

   For `session`, examine the exposed, permitted worker tool's schema and restrictions
   for the contemplated role, model, tier and spawn invocation. Observe the
   exact name of the unambiguous applicable field in that tool and record it
   in `session.parameter_name`. Never use a stale declaration as that observation. A similar
   name alone is insufficient. Return `absent` when the tool has no such permitted
   argument for the invocation, `unknown` when the schema or applicability cannot be
   observed, and `exposed` for an applicable parameter. `exposed` carries the proven
   enum for this model and invocation, or `values: null` when enumeration is absent or
   cannot be tied to the invocation. Filter reserved effort spellings out of an
   observed enum and set `values: null` if none remain. Keep the original model
   and fork arguments. A
   tool that requires a changed model, incompatible fork, different permission or
   additional unsupported arguments to set effort is unavailable for that spawn.
   Take `session.runtime` from verified local runtime/version evidence when available.
   Never probe with a network or paid call.
3. **Run.** Use the read-only source guidance preflight from the model
   contract (`rules/contract-model-guidance.md:6-23`), including before the
   Arbiter's Step 1 worker call. Reuse an already verified source root only
   under that preflight. Unavailable source preflight takes REQ-14 with cause
   `resolver-missing`. With the verified `SOURCE_ROOT`, invoke
   `python3 -B -I "$SOURCE_ROOT/scripts/effort-policy.py" resolve
   --capabilities "$SOURCE_ROOT/harness/<harness>/capabilities.md"
   --policy <DM-2 path> --request <file>`. Pass `--no-policy` when disabled.
   Pass paths as separate argument values. Keep the request in a private
   temporary file outside the project and remove it afterwards.
4. **Interpret.** Accept only exit 0 with `requested` or `not-requested`, or exit 1
   with `stop`, and one DM-7 document matching the request identity and DM-7
   invariants. Other exits, malformed output or mismatches use REQ-14. A policy
   path whose absence cannot be confirmed is treated as present for this stop.
   Unsupported harness IDs enter the unusable-resolver route directly.
5. **Record and report.** Ordinary dispatch appends and reports DM-5 before
   acting. Spec 019 calls steps 1–4 to prepare a decision before admission,
   reservation or spawn. Record and report a usable effort `stop` here,
   then use step 6 without a repair reservation. A runnable decision that
   019 declines has no key and makes no effort record or spawn. Once 019
   admits a runnable decision, append and report it here and bind its key
   before reserving or dispatching; 019 still controls reservation and its
   remaining guards. A prepared required-effort resolver failure uses step 8.
6. **Act.** A `stop` issues "Effort decision <key> stopped the spawn:
   <reasons>. Correct or disable the policy and resume." Before a runnable
   call, confirm the relevant schema, runtime, model, permissions and
   reservation binding still apply. If current, send exactly
   `resolved_parameter: resolved` for `requested` and omit the argument
   entirely for `not-requested`. Withhold the worker call on drift:

   - Ordinary route: prepare and record a fresh decision for the new observation,
     using a new key.
   - Spec 019 before reservation: return through 019's pre-dispatch and
     admission checks before recording or using a replacement decision.
   - Spec 019 after reservation: keep the recorded key and reservation,
     invoke no spawn, and **stop**: "Effort decision <key> changed before
     reserved worker dispatch. Recover the reservation through the repair
     workflow before preparing another attempt." The existing permission-denial
     transition in 019 C-5 step 9 applies when permission is explicitly denied.
     For schema, runtime or field drift, use 019's existing pending-reservation
     recovery (C-5 and the recovery instructions). This step cannot replace the
     reserved decision or synthesize a refusal or cancellation. A later fresh
     decision needs a new admitted reservation.
7. **Rejection.** Append and report a REJECTION only for an explicit refusal
   of the sent field or value before worker creation. A field refusal blocks
   that field. A value-only refusal establishes no fact about other values.
   An authorized retry omits all effort arguments. In its new request set
   `session.parameter: "absent"`, `parameter_name: null` and `values: null`
   to encode that retry constraint. If the refused value differed from the
   prior non-null `baseline_resolved`, copy that token into `retry_floor`,
   recovering it from the durable audit suffix if needed. A refusal of a
   policy or escalation value with an absent or unreadable prior audit suffix
   stops automatic retry. An intact suffix can explicitly record no prior floor. An enforced minimum or the prior floor can stop the retry.
   Ordinary retry is bounded to one. Other failures or uncertain worker
   creation use current worker recovery. Spec 019 retains authority over
   cancellation and retry admission on its route.
8. **Unusable resolver.** In 019 preparation for required escalation effort,
   return `resolver-unusable` without a DM-5 line, reservation or spawn.
   See [spec 019 C-8 step 3](../019-local-repair-and-escalation.md#c-8-escalation-resolution).
   A refusal retry with a non-null prior floor also stops if the resolver is
   unusable. For an ordinary spawn with an enabled policy, **stop**: "Effort
   policy present but the effort resolver is unusable: <cause>. Restore
   Python 3.11+ and the helper, or disable the policy and resume." In the
   remaining ordinary cases apply REQ-39, append and report UNAVAILABLE as in
   REQ-41, and use the applicable observed field for the recorded level or omit
   effort. Handle its explicit refusal under step 7.

The subsection also states that adding effort to Arbiter and Validator spawns leaves them
session-default *model* roles: ADR-0015 Decision 3 concerns model identity, and effort is
recommended separately from model identity (`docs/MODEL-CATALOG.md`).

**Capability row** (REQ-24), in the header of spec 011 DM-4's behaviour table:

```text
| Policy- or escalation-chosen reasoning effort for a spawned worker | `spec-run`, `atomic-execution`, `execution-execute` | `sub-agent-effort` | Apply the standalone recommendation gate in C-3 only where permitted. Otherwise omit effort and record the decision, or stop at a declared floor or policy guard. |
```

The narrowed Behaviour cell keeps 011 REQ-16 (a `no`, `unknown` or undeclared capability takes the
"Without it" path) consistent with REQ-37, under which a session-observed recommendation is still
sent while the record is `unknown` (C-3 step 6a refuses it for `state: no`).

### C-5 Effort dimension source (exposed to spec 006)

`dimension_source` = `requested:<harness>:<resolved token>` when `outcome` is `requested`,
otherwise `requested:<harness>:none`. It labels the requested configuration, never the actual
one. A spec 006 producer that attributes a spawn's usage maps this string to the opaque
`effort` dimension value through its keyed mapping (`scripts/usage_telemetry_adapter.py`;
values must be `sha256:` identifiers, `scripts/usage_telemetry_contract.py`,
`:2911-2915`; ADR-0016 Decision 3, last paragraph). This spec writes no telemetry record.

### C-6 Contracts with other specs

| Spec | Relationship |
|---|---|
| 005 (completed) | Consumed: `quality_floor`, `HARD_CONSTRAINTS`, the reasoning recommendation and model resolution, unchanged. Extended additively: DM-4 lines in the model-selection workflow |
| 006 (completed) | Consumed: none required. Exposed: C-5. Needed for actual effort (not required here): a source-profile parameter for observed effort in a new schema version of 006's contract; until then actual stays `unknown` |
| 012 | Consumed: DM-12 `report.json` fields `kind`, `experiment_id` and `comparisons[].candidate`, `baseline`, `verdict`, and DM-6 manifest `variants[].roles[].effort`/`model`/`adapter` (DM-3). Aligned with 012 REQ-53: `roles` has exactly `orchestrator`, `arbiter`, `implementer`, `validator`; 018 reads the last three and ignores `orchestrator`. The uniform-effort limitation of executable variants is stated in DM-3. 012 sets no `report.json` size limit; DM-3's limit is 018's own |
| 027 | Independent dispatch boundary. Spec 027 owns parallel admission, dispatch and recovery (027 → Scope and C-1). Policy v1 covers the ordinary sequential path, including fallback to that path before a parallel reservation exists. Parallel-scheduler calls produce no v1 effort decision. The design of former spec 23 at `42325d2` is historical (027 → Notes → Git prototype and design provenance). |
| 011 | Consumed: DM-4 record grammar and extension-record convention; file and section names (Notes → Name mapping and Files and sections created after this spec); the behaviour table; REQ-67, which admits a declared capability record name such as `sub-agent-effort` in a `Requires` cell (Q-01 resolved) |
| 015 | Consumed: none. DM-2 `checkpoint_attempt` is not amended: it exists only on the helper route and for Implementer and Validator, is written once before the spawn, and cannot carry a later rejection; DM-5 covers every route and role. 015's C-10 row 018 records that DM-2 is not used |
| 017 | Consumed: none in policy version 1. 017's C-6 row for 018 offers `tier`, `risks`, `scope` and `expansion_reasons`; policy version 1 reads none of them, and a later policy version may add a match key |
| 019 | C-4 steps 1–4 expose preparation before admission and reservation. REQ-29 supplies DM-6 escalation, DM-7 `escalation_check` and C-3 steps 5–7. 019 C-8 step 3 requires `outcome: requested`, both check booleans true and no `escalation-unverifiable`. It considers a result effective only when `source: escalation`. 019 owns admission, reservation, cancellation and the `resolver-unusable` / `effort-not-applied` outcomes. A usable 018 `stop` is recorded and stops before reservation. C-4 never swaps a decision bound to a repair reservation. Without a caller from 019, escalation is null. |
| 020 | Exposed: nothing new. 020 REQ-29 produces no complexity value; the complexity input `{quality_floor, hard_constraints}` stays produced by `/discovery-select-model` through DM-4's `effort-input:` line |

### C-7 Acceptance suite

`python3 -I scripts/check-effort-policy.py` builds a temporary directory with fixture
capability files, policy files, spec 012-shaped reports and manifests and requests; runs
`scripts/effort-policy.py` as a subprocess (`python3 -B -I`) and, for AC-05 and AC-15, also
in-process with `runpy.run_path` and patched standard-library functions; reads, never edits,
the repository's workflows, rules, harness files, guide, `scripts/README.md` and ADR index for
the contract cases; prints one line per AC case and exits 0 only when every case passes. It
implements the DM-5 mapping and regexes itself. It is not referenced by
`scripts/validate-contracts.sh` or `scripts/sync.sh`.

### C-8 Shared acceptance gates

| Gate | How this spec meets it |
|---|---|
| G1 Attribution | DM-5 records harness, model identity, role/stage and a per-scope spawn number. C-5 labels usage for spec 006. Actual stays `unknown`. |
| G2 Comparable measurement | Approved comparative measurement belongs to spec 012. DM-3 verifies its artifacts. |
| G3 Independent quality | No change to test-first order, RED/GREEN in one Implementer, Validator independence, git rails or owner stops (C-4 step 1) |
| G4 Compatibility | Legacy plans and checkpoints readable (REQ-16, REQ-36); unknown capability uses the harness default or the session-only recommendation (REQ-37); invalid policy stops before mutation (REQ-11); no model substitution (Out of Scope; REQ-04) |
| G5 Ownership | The resolver writes nothing and spawns nothing; only the dispatcher writes `## Effort Decisions` |
| G6 Testing | AC fixtures written first; no paid run in resolution, checks, sync or validation (NFR-07) |
| G7 Rollback | Notes → Rollback; disable switch (REQ-21); recorded lines kept |
| G8 Economics | No cheaper default without a qualified comparison (REQ-06); no cost or time cap introduced |

## Non-Functional Requirements

| Id | Attribute | Target or standard | Verification |
|---|---|---|---|
| NFR-01 | Determinism | Byte-identical stdout for identical inputs (REQ-19) | AC-05 |
| NFR-02 | Isolation | No socket, subprocess or file write by the resolver (REQ-45) | AC-05 |
| NFR-03 | Portability | Python 3.11+ standard library only, `-B -I` mode; exit 3 below 3.11 | AC-15 (exit 3 case), review of imports |
| NFR-04 | Bounded input | 1,048,576 bytes per read file; 256 rules | AC-06 |
| NFR-05 | Performance | N/A — no owner target exists and none is invented | — |
| NFR-06 | Privacy | Decisions and stderr carry no file contents or paths | AC-04, AC-15 |
| NFR-07 | Cost | No provider call or paid run in resolution, checks, sync or validation (G6) | AC-05 |

## Edge Cases & Failure Modes

| Case | Expected behaviour | REQ |
|---|---|---|
| No policy file | Baseline; `policy-absent` | REQ-08 |
| Empty `rules` array | Valid; baseline | REQ-08 |
| Policy not UTF-8 JSON, duplicate key, unknown key, missing `match` key, >1 MiB, >256 rules | Stop `policy-invalid` | REQ-11 |
| Two target rules match with equal values | No conflict; both listed when applied | REQ-12, C-3 |
| Two minimum rules match with different values | Stop `policy-conflict`; both listed | REQ-12 |
| Rule for `codex` only, spawn on `claude` | Rule does not match | REQ-01 |
| Unknown floor, rule `quality_floors: [1,2]` | No match | REQ-01, REQ-16 |
| Target value lower than recommendation | Recommendation kept; `recommendation-precedes-target` | REQ-03 |
| Target over `harness-default` with `default: unknown`, no owner raise, no qualification | Baseline kept; `rule-unqualified` | REQ-06 |
| Owner raise on a value that is not the top value, or with `order: unknown` | No raise; falls to qualification or `rule-unqualified` | REQ-06 |
| Qualification report changed after referencing | Hash mismatch; `qualification-invalid` | REQ-06 |
| Qualification verdict `insufficient-data`, or variants differ in model | `qualification-invalid` | REQ-06 |
| Minimum over `harness-default` with unknown default | `minimum-unverifiable`; with `enforce: true` stop | REQ-03, REQ-13 |
| `order: unknown`, two different tokens | Only equality is provable | REQ-03 |
| Section `state: yes` but value not declared | `value-not-declared` | REQ-04 |
| Capability `unknown`, recommendation exposed by the session | Requested (today's behaviour); `capability-unknown`, `session-only-recommendation` | REQ-37 |
| Capability `unknown`, target rule with a verifying qualification | `capability-unknown`, not-requested | REQ-04 |
| Capability `unknown`, target rule without qualification over `harness-default` | `rule-unqualified`, `harness-default`, not-requested | REQ-06 |
| Session shows parameter without enumeration | `session-unknown` | REQ-04, REQ-35 |
| Capability file missing or malformed | `capability-invalid` | REQ-31 |
| Recommendation made for another model | Baseline `harness-default` | REQ-17 |
| Recommendation `not-configurable` | Baseline `harness-default` | REQ-18 |
| Legacy leaf without DM-4 line | Reuse unambiguous current checkpoint recommendation with bound identity, else null and `recommendation-unavailable`. Complexity is unknown. | REQ-16, REQ-36, REQ-38 |
| Positive declaration for another runtime | No policy or escalation request; keep only the applicable recommendation when the current spawn tool exposes it. | REQ-04, REQ-35, C-3 |
| Spawn tool restricts effort to a model or fork form outside the contemplated spawn | No model or fork change; capability unavailable for this invocation. | REQ-35, C-4 |
| Invalid section and a baseline default | `capability-invalid` and `harness-default`; no effort parameter. | REQ-31, C-3 |
| Duplicate or corrupt decision state, or append failure | Report and stop before spawn. Resume from freshly read durable state. | REQ-09, DM-5 |
| Harness refuses the spawn because of the parameter | Rejection line; new spawn with `absent`; no other value tried | REQ-10 |
| Harness refuses the spawn for another reason | Existing spawn-failure handling; no additional DM-5 line | REQ-10 |
| Interrupted between decision line and spawn | On resume the next spawn is a new spawn `<n+1>`; the earlier line is kept | REQ-09 |
| RED continuation, Arbiter question | No decision | REQ-05 |
| Recreated Implementer after resume | New decision; the RED/GREEN rule of the orchestration contract is unchanged | REQ-05 |
| Resolver exits 2, 3, other code, or prints non-JSON | REQ-14 path | REQ-14 |
| Same, no policy file (or disable switch in effect), Implementer with a recommendation the session exposes | Today's rule: level sent; UNAVAILABLE line `requested`/`resolved` the level | REQ-39, REQ-41 |
| Same, no policy file, any other spawn or session state | Today's rule: no parameter; UNAVAILABLE line `not-requested` | REQ-39, REQ-41 |
| Same, policy file exists (valid or malformed), switch not in effect | Stop; no fallback; no DM-5 line | REQ-14, REQ-40 |
| 019 preparation for required effort and unusable resolver | Return `resolver-unusable` before reservation. No decision line or baseline spawn. | REQ-14, C-4 |
| `ORCHESTRAIL_EFFORT_POLICY=off` | `--no-policy`; gate still applies | REQ-21 |
| Escalation with no policy | Applied by step 5; REQ-08 does not apply | REQ-29 |
| Malformed request (Validator with recommendation, unknown stage) | Exit 2 | REQ-30 |
| Concurrent mutation of task state | P4 assigns one writer; simultaneous runs against the same task and parallel-worker writes are outside v1. | REQ-09, C-4 |
| Legacy task without `## Effort Decisions` | Readers tolerate absence; first line creates the section | REQ-09 |
| Blocked raise would replace an applicable recommendation with a lower or incomparable default | Stop with `baseline-would-lower`. | REQ-42 |
| Escalation value not declared | `escalation-unverifiable`, then the gate decides | REQ-29 |

## Acceptance Criteria

Each case runs inside `scripts/check-effort-policy.py` against fixtures. Unless stated, the
capability fixture is `state: yes`, runtime `Fixture 1`, values `low, medium, high`, `order: ascending`,
`default: medium`, `parameter: effort`, and the session is `exposed` with that runtime, exact name `effort` and
`["low","medium","high"]`. Session `absent` or `unknown` sets
`parameter_name` and `values` to null. Capability `no` or `unknown` sets
`values: none`, `order: unknown`, `default: unknown` and `parameter: unknown`.
An intentionally malformed case overrides the relevant fixture field. Every
minimum has `enforce: false` unless explicitly enforced. A verifying qualification fixture supplies an independently
observed exact default model, the DM-3 bound report and manifest, and the required owner
reference.

- **AC-01** (REQ-01, REQ-03) — Given the fixture capability and the requests below, when
  `resolve` runs, then each decision's `requested`, `source`, `outcome` and `rules` equal the
  row and its `reasons` contain the listed codes (plus `policy-absent`/`policy-not-used` only
  where the row says no policy):

  | # | Request and policy | requested | source | outcome | rules | reasons include |
  |---|---|---|---|---|---|---|
  | 1 | Implementer, recommendation `low` for its model; target rule `t1` (implementer, value `high`) | `low` | recommendation | requested | — | `recommendation-precedes-target` |
  | 2 | Validator; target `t1` (validator, `high`) | `high` | policy-target | requested | `t1` | — |
  | 3 | Validator; capability `default: unknown`; target `t1` (validator, `high`) | `harness-default` | baseline | not-requested | — | `rule-unqualified`, `harness-default` |
  | 4 | As 3 with `owner_raise: true` | `high` | policy-target | requested | `t1` | `owner-raise` |
  | 5 | Validator; target `t1` (validator, `low`) with a verifying qualification | `low` | policy-target | requested | `t1` | `rule-qualified` |
  | 6 | Implementer, recommendation `low`; minimum `m1` (implementer, `medium`, `enforce: false`) | `medium` | policy-minimum | requested | `m1` | `minimum-raised` |
  | 7 | Validator; `default: unknown`; minimum `m1` (validator, `medium`) | `harness-default` | baseline | not-requested | — | `minimum-unverifiable` |
  | 8 | Arbiter; target `t1` (roles `["arbiter"]`, value `high`, `quality_floors: [4]`) | `harness-default` | baseline | not-requested | — | `harness-default` |
  | 9 | Implementer floor 5, hard `["security"]`; minimum `m1` (`quality_floors: [5]`, `hard_constraints: "present"`, `high`), recommendation `medium` | `high` | policy-minimum | requested | `m1` | `minimum-raised` |
  | 10 | Fix leaf `T-04-fix-x`; target `t1` with `leaf_kinds: ["ordinary"]`, validator | `harness-default` | baseline | not-requested | — | `harness-default` |

- **AC-02** (REQ-02, REQ-04, REQ-31, REQ-35, REQ-37, REQ-43) — Given these requests, when `resolve`
  runs, then each has the listed `outcome`, `resolved` and gate code, and every non-null
  `resolved` equals its `requested`:

  | # | Request, capability and session | outcome | resolved | gate code (exactly one) |
  |---|---|---|---|---|
  | 1 | Validator, target `t1` (validator, `high`); fixture | requested | `high` | — |
  | 2 | As 1; session values `["low","medium"]` | not-requested | `null` | `session-value-absent` |
  | 3 | As 1; session `absent` | not-requested | `null` | `session-parameter-absent` |
  | 4 | As 1; session `unknown` | not-requested | `null` | `session-unknown` |
  | 5 | As 1; session `exposed`, `values: null` | not-requested | `null` | `session-unknown` |
  | 6 | Implementer, recommendation `high` for its model; capability values `low, medium` (`default: medium`) | not-requested | `null` | `value-not-declared` |
  | 7 | As 6 with capability `state: no` (values `none`) | not-requested | `null` | `capability-unsupported` |
  | 8 | Validator, target `t1` (validator, `high`) with a verifying DM-3 qualification; capability `state: unknown` | not-requested | `null` | `capability-unknown` |
  | 9 | As 8 with a malformed section (`order: ascending` with one value) | not-requested | `null` | `capability-invalid` |
  | 10 | As 8 with no `### sub-agent-effort` section | not-requested | `null` | `capability-invalid` |
  | 11 | Implementer, recommendation `high` for its model; capability `state: unknown`; session exposes `high` | requested | `high` | — (reasons include `capability-unknown`, `session-only-recommendation`) |
  | 12 | As 1 with a different or missing observed runtime, valid qualification and exact default model | not-requested | `null` | `session-runtime-unverified` |
  | 13 | Implementer, applicable recommendation `high`, runtime mismatch, exact session support | requested | `high` | — (reasons include `session-runtime-unverified`, `session-only-recommendation`) |
  | 14 | As 1 with current runtime and observed name `reasoning_effort` | not-requested | `null` | `session-parameter-mismatch` |
  | 15 | As 13 with observed name `reasoning_effort` | requested | `high` | `session-runtime-unverified` (also `session-only-recommendation`) |

  Every requested response includes the exact observed name, including
  `reasoning_effort` in row 15. If the live field changes after resolution,
  the workflow withholds that call and resolves a fresh observation.

- **AC-03** (REQ-05, REQ-09, REQ-10, REQ-16, REQ-33, REQ-35, REQ-36, REQ-43, REQ-44) — Given the delivered
  `### Reasoning effort resolution`, then it states: one resolver run per spawn or recreation;
  no decision for messages to a live worker; the request sources of C-4 step 2 including the
  `null` complexity, legacy evidence and recommendation cases, and the REQ-35
  session observation; appending the
  DM-5 line before spawning and stopping on a write failure; the REQ-33 report line; applying exactly the pair `resolved_parameter: resolved` on a supported call; and the rejection
  procedure with `session.parameter: "absent"`. And given each DM-7 fixture decision of AC-01,
  AC-02, AC-06 and AC-07, the suite's DM-5 mapping produces a line matching the DECISION regex,
  and a fixture rejection line matches the REJECTION regex. Check the legacy cases:
  one current exact same-model recommendation is preserved, while stale digests,
  duplicate lines, mismatched identity and ambiguous levels cannot send a value.
  Replay the dispatch and ledger contract against fixtures. A value-only refusal
  at `max` above eligible `high` and default `medium` records REJECTION and
  stops the parameterless retry with `baseline-would-lower`. Changing the
  default to `high` allows a parameterless retry. An explicit parameter refusal
  follows the same omission rule. Uncertain worker creation makes no effort
  retry. A ledger starting at `.2` or with an orphan rejection stops. An
  interruption after durable `.1` lets the next spawn use `.2`. Two policies
  with equal IDs and versions and different bytes produce distinct audit digests.
  Given `resolved_parameter: reasoning_effort` and `resolved: high` with
  unchanged invocation evidence, dry-run the contract against a fixture call:
  its only effort argument is `reasoning_effort=high`. An otherwise identical
  `not-requested` decision omits the field entirely. A prepared `stop` writes
  one keyed DECISION without reserving. A preparation that 019 declines
  writes none. A field change after a 019 reservation makes no worker call,
  decision replacement or new reservation. Before reservation, that change
  sends the candidate back through admission.
- **AC-04** (REQ-06, REQ-07) — Given a Validator target `low` under the fixture capability, when
  `resolve` runs with no qualification, with a report whose digest differs, with verdict
  `insufficient-data`, with a manifest whose candidate's validator effort is `medium`, with a
  manifest whose variants differ in validator model, a report from a different manifest
  with the same experiment ID, a manifest model differing from the dispatch model, an
  unknown default-worker model, and with a verifying reference, then the
  first keeps the baseline with `rule-unqualified`, the mismatches keep it with
  `qualification-invalid`, and the last applies the rule with `rule-qualified`; every decision
  has `actual: "unknown"`, a C-5 `dimension_source`, no numeric reasoning measure, and no fixture path.
- **AC-05** (REQ-08, REQ-19, REQ-21, REQ-37, REQ-45) — Given a missing policy path and, separately,
  `--no-policy`, when `resolve` runs for an Implementer with recommendation `medium` for its model
  and for a Validator, then `requested` equals `medium` and `harness-default`, and `resolved` equals
  `medium` and `null`, respectively; the same holds with `state: unknown` and the session exposing
  `medium` (Implementer `resolved: "medium"`); running each request twice yields byte-identical stdout;
  in-process runs with `socket.socket`, `subprocess.Popen`, `os.system` and `open` in a write
  mode patched to raise complete with exit 0; and the delivered C-4 text states that
  any `ORCHESTRAIL_EFFORT_POLICY` value other than empty or `on` (documented `off`) selects
  `--no-policy`.
- **AC-06** (REQ-11, REQ-12) — Given policy files that are invalid UTF-8, contain a duplicate
  key, an unknown key, 257 rules, 1,048,577 bytes, or a `target` with `enforce`, each reserved spelling in `levels`, and a policy
  with two matching minimum rules `m1` `low` and `m2` `high`, when `resolve` runs, then each exits
  1 with `outcome: "stop"`, `resolved: null`, a `baseline` computed by step 2, and reason
  `policy-invalid` with `rules: []` (the malformed cases) or `policy-conflict` with
  `rules: ["m1","m2"]` (the last).
- **AC-07** (REQ-13, REQ-34, REQ-42) — Given an enforced minimum `high` for validators and (a) the
  fixture, (b) session values `["low","medium"]`, (c) `order: unknown`, (d) `default: unknown`
  with no other rule, when `resolve` runs, then (a) exits 0 with `outcome: requested`,
  `resolved: "high"`, and (b)–(d) exit 1 with `outcome: stop`, `resolved: null` and
  `minimum-unsatisfied`; and the delivered C-4 text contains the stop message and forbids the
  spawn on `stop`. For an Implementer with eligible `high` above the declared
  `medium` default, declare `max` above `high` and expose only `high`. A
  non-enforced minimum or escalation of `max` yields exit 1, no spawn and
  `baseline-would-lower`. Changing just the default to `high` yields exit 0
  and `not-requested` without that reason.
- **AC-08** (REQ-14, REQ-40) — Given the delivered C-4 text, then it maps every non-DM-7 result
  to the REQ-14 path, stops when an enabled policy file exists (valid or malformed) without a
  fallback and without a DM-5 line, and applies REQ-39 to the eligible ordinary branch; and a fixture earlier-form UNAVAILABLE line (`outcome
  not-requested`, `requested unknown`, `resolved none`, `reasons resolver-unavailable`) matches
  its DM-5 regex.
- **AC-09** (REQ-15, REQ-16) — Given the delivered model-selection workflow, then its selection
  mandatory reasoning rule requires one DM-4 line per current leaf and contains the DM-4 pattern; and
  given a request with `quality_floor: null` and `hard_constraints: null`, then a rule with
  `quality_floors: null` and `hard_constraints: "any"` matches and rules with
  `quality_floors: [1]`, `hard_constraints: "present"` or `hard_constraints: "absent"` do not.
- **AC-10** (REQ-17, REQ-18, REQ-38) — Given `model: session-default` and an
  independently observed exact `default_model`, when resolving, then an exact
  same-model recommendation remains eligible. Differing exact identities
  produce `recommendation-model-mismatch` even when `not-configurable`
  is present. Two default markers or a missing observed identity produce
  `recommendation-identity-unknown`. Same-model `not-configurable` and a
  null recommendation produce `recommendation-not-configurable` and
  `recommendation-unavailable` respectively. Every failure case has
  `harness-default` as its baseline and exactly one baseline reason.
- **AC-11** (REQ-20) — Given a valid policy, an invalid one, an absent path and a valid policy
  with a value missing from `--capabilities`, when `check-policy` runs, then the exits are 0, 1,
  1, 1, `valid` is `true`, `false`, `false`, `false`, and the `errors` arrays of the last three
  contain the codes `policy-invalid`, `policy-absent` and `value-not-declared` respectively.
- **AC-12** (REQ-22, REQ-23, REQ-24, REQ-25, REQ-32) — Given the delivered tree, then the
  four workflows each require contract-model-selection which requires contract-model-reasoning.
  Its mandatory closure contains ### Reasoning effort resolution and explicitly covers all
  C-4 sites including early Arbiter and composite leaves. Verify inherited omission, exact
  named pairs, provider isolation, blocked drift and no grant reuse against the current
  checkpoint and dispatch contracts. The state-files Protected Sections Contract lists
  `## Effort Decisions`, `## Effort Inputs` and `## Effort Bindings`. Verify binding persistence failure blocks launch and requires reconciliation; the C-4 capability row is present where the phases contract has `## Capabilities`,
  and every harness's `capabilities.md` holds the DM-1 extension inside
  `## Capability records`; `python3 scripts/lint-instructions.py` passes with
  both extensions and reports `capability-behaviour-table-invalid` on a fixture
  that moves one extension outside the canonical section; `docs/EFFORT-POLICY.md` exists and is listed in `docs/README.md`, cross-linked with
  `docs/MODEL-CATALOG.md` in the reasoning rule and both helpers are listed in
  `scripts/README.md`; and `.ai/principles/domain.md` defines the four REQ-32 terms.
- **AC-13** (REQ-26, REQ-27, REQ-28) — Given the delivered tree and its base commit (the
  merge-base with `main` at delivery), then `scripts/check-effort-policy.py` exists, neither
  `scripts/validate-contracts.sh` nor `scripts/sync.sh` names it, `git diff --name-only
  <base> -- tests/` is empty, `git diff <base> -- scripts/validate-contracts.sh` is empty,
  `.ai/adr/index.md` lists an Accepted ADR whose title names the effort policy, and
  `bash scripts/validate-contracts.sh` exits 0.
- **AC-14** (REQ-29) — Given the common fixture with no policy, when resolving:
  an Implementer recommended `low` and escalating to `high` returns
  `requested: "high"`, `source: escalation`, `escalation-raised` and both check
  booleans true. A recommended `high` with declared `low` also has both
  booleans true, keeps `source: recommendation` and adds neither escalation
  code. Escalation `zz` against recommendation `medium` keeps `medium`,
  adds `escalation-unverifiable` and sets both booleans false. A Validator with
  escalation `high` resolves `high` and both booleans true. A recommendation
  `high`, requested escalation `medium` and live enum `["high"]` resolves
  `high` but sets `declared_supported: false`,
  `resolved_at_least_declared: true` and `escalation-unverifiable`. 019 rejects
  that prepared effort. With a capability `unknown`, the identical recommended
  and escalated token `high` can pass the recommendation gate, but
  `declared_supported` stays false and `escalation-unverifiable` is present.
- **AC-15** (REQ-30, C-1 exit 3) — Given requests with a Validator recommendation, role/stage
  `validator`/`execution`, scope `task` for an Implementer, `leaf_kind` contradicting the scope,
  `values` with `parameter: "absent"`, each reserved spelling as an escalation value, an unknown key, a repeated option, an unknown option, and
  both `--policy` and `--no-policy`, when `resolve` runs, then each exits 2 with empty stdout
  and one stderr line matching `^(invalid-arguments|invalid-request): ` that contains no
  fixture content or path. Include an unknown argument carrying an absolute
  path and an unknown key carrying a newline, a path and a unique marker.
  Stderr contains none of those strings or the actual request file path.
  An in-process run with `sys.version_info` patched to `(3, 10, 0)` exits
  3 with `unavailable: python`.
- **AC-16** (REQ-02) — Given the delivered harness files, then each contains exactly one
  `### sub-agent-effort` heading positioned inside the canonical capability section per DM-1, one record named `sub-agent-effort` valid
  under DM-1, a `Limitations:` paragraph containing the words "resolved" and "actual", each of
  the four anchored lines exactly once and consistent with DM-1 (a `state: unknown` section has
  `none`/`unknown` values), no `.ai/`, `T-NN` or `ADR-NNNN` text, and the bytes of
  `harness/claude/capabilities.md → ## git-rails` and the Codex line
  `git-rails: none (textual rules only)` are unchanged from the AC-13 base commit (the frozen
  git-rails checks read them; AC-13 runs the validator).
- **AC-17** (REQ-33) — Given the delivered C-4 text, then it contains the REQ-33 report line
  format with `actual unknown` and the `rejected-by-harness` variant.
- **AC-18** (REQ-14, REQ-39, REQ-40, REQ-41) — Given the delivered C-4 text and C-2, then C-4 step 8
  states REQ-39's rule and the REQ-40 boundary, and each fixture below yields the listed
  parameter, state record and reason shown. For rows with an UNAVAILABLE line,
  check its grammar and exact outcome, `requested`, `resolved` and reasons.
  The suite builds the line with its own copy of the
  DM-5 mapping. The Implementer has recommendation `high` for its own model unless stated.

  | # | No policy file unless stated; resolver state; spawn and session | parameter sent | outcome / requested / resolved | reasons |
  |---|---|---|---|---|
  | 1 | Helper missing; Implementer; session exposes `low,medium,high` | `high` | requested / `high` / `high` | `capability-unknown,session-only-recommendation,resolver-unavailable,resolver-missing` |
  | 2 | Python 3.10 (exit 3); Implementer; session `absent` | none | not-requested / `unknown` / `none` | `capability-unknown,session-only-recommendation,session-parameter-absent,resolver-unavailable,resolver-python` |
  | 3 | Crash or time-limit kill; Validator | none | not-requested / `unknown` / `none` | `harness-default,resolver-unavailable,resolver-failed` |
  | 4 | Exit 2; Implementer with recommendation for another model | none | not-requested / `unknown` / `none` | `recommendation-model-mismatch,harness-default,resolver-unavailable,resolver-failed` |
  | 5 | Helper missing; Implementer; session exposes `low,medium` only | none | not-requested / `unknown` / `none` | `capability-unknown,session-only-recommendation,session-value-absent,resolver-unavailable,resolver-missing` |
  | 6 | Policy file exists and `ORCHESTRAIL_EFFORT_POLICY=off`; as row 1 | `high` | as row 1 | as row 1 |
  | 7 | Valid policy file; helper missing, or crash, or time-limit kill | none (stop) | no DM-5 line | — |
  | 8 | Malformed policy file (invalid UTF-8); helper missing | none (stop) | no DM-5 line | — |
  | 9 | Malformed policy file; resolver working | none (stop, REQ-11) | DECISION line `stop` | `policy-invalid` (AC-06) |
  | 10 | 019 preparation declares required effort; helper missing; session exposes `high` | none (no reservation) | no DM-5 line | `resolver-unusable` returned to 019 |
  | 11 | As row 1 with the capability record `state: no` | none | not-requested / `unknown` / `none` | `capability-unsupported,resolver-unavailable,resolver-missing` |
  | 12 | Refusal retry with an eligible prior floor; resolver unusable; no enabled policy | none (stop) | no DM-5 line for the retry | refusal floor cannot be verified |

  and in no row is a value sent that differs from the leaf's recommendation.

## Traceability

| REQ | AC |
|---|---|
| REQ-01 | AC-01 |
| REQ-02 | AC-02, AC-16 |
| REQ-03 | AC-01 |
| REQ-04 | AC-02 |
| REQ-05 | AC-03 |
| REQ-06 | AC-04 |
| REQ-07 | AC-04 |
| REQ-08 | AC-05 |
| REQ-09 | AC-03 |
| REQ-10 | AC-03 |
| REQ-11 | AC-06 |
| REQ-12 | AC-06 |
| REQ-13 | AC-07 |
| REQ-14 | AC-08, AC-18 |
| REQ-15 | AC-09 |
| REQ-16 | AC-03, AC-09 |
| REQ-17 | AC-10 |
| REQ-18 | AC-10 |
| REQ-19 | AC-05 |
| REQ-20 | AC-11 |
| REQ-21 | AC-05 |
| REQ-22 | AC-12 |
| REQ-23 | AC-12 |
| REQ-24 | AC-12 |
| REQ-25 | AC-12 |
| REQ-26 | AC-13 |
| REQ-27 | AC-13 |
| REQ-28 | AC-13 |
| REQ-29 | AC-14 |
| REQ-30 | AC-15 |
| REQ-31 | AC-02 |
| REQ-32 | AC-12 |
| REQ-33 | AC-03, AC-17 |
| REQ-34 | AC-07 |
| REQ-35 | AC-02, AC-03 |
| REQ-36 | AC-03 |
| REQ-37 | AC-02, AC-05 |
| REQ-38 | AC-10 |
| REQ-39 | AC-18 |
| REQ-40 | AC-08, AC-18 |
| REQ-41 | AC-18 |
| REQ-42 | AC-07 |
| REQ-43 | AC-02, AC-03 |
| REQ-44 | AC-03 |
| REQ-45 | AC-05 |

Every AC names at least one REQ; AC-01–AC-18 are all covered above.

## Risks

| Risk | Impact | Likelihood | Mitigation |
|---|---|---|---|
| Both capability sections ship `unknown` | Policy- and escalation-chosen values are never sent | High until evidence is collected | Today's recommendation path stays (REQ-37); reasons are visible; Q-02 |
| The session observation is the dispatcher's own reading of its tool schema | A wrong reading sends or withholds a value | Medium | Declared and session values must agree when declared; `values: null` is `session-unknown` |
| Harness accepts a value but the model ignores or remaps it | Resolved ≠ actual | Unknown | `actual: unknown`; `Limitations:` paragraph; no claim of application |
| Existing heuristic already recommends low effort for low-demand leaves | Lower effort without a spec 012 comparison continues | Existing | Out of scope to change; owners can add minimum rules |
| Minimum rules and target raises are inert while `default:` is unknown | Floors over the harness default cannot be proved | High | `minimum-unverifiable` visible; `enforce: true` stops; owner raise for the top value |
| Owner raise when the real default lies outside the declared values | Requesting the top value could still be lower | Low | Only the top declared value; the owner explicitly accepts it; recorded as `owner-raise` |
| Spec 012 experiments run through the CLI flag, not a spawned worker | Qualification measures a proxy | Medium | Owner adoption is explicit; DM-3 pins model, role and effort correspondence |
| Frozen checks read edited files | A frozen check fails | Low (edits are additive) | REQ-28; stop and report rather than change a check |
| Delivery omits a harness's `sub-agent-effort` record | Spec 011's checker rejects the REQ-24 row (`capability-behaviour-table-invalid`) | Low | REQ-24 requires both records, `unknown` allowed; Q-01 resolved by 011 REQ-67 |

## Assumptions

- A-01 | Capability record placement | Resolved: one `### sub-agent-effort` subsection within `## Capability records` | Source: supersedes the earlier placement based on `scripts/lint-instructions.py` | Reversible: yes
- A-02 | Declared worker effort | Resolved: ship unknown unless implementation cites installed-runtime evidence | Source: `harness/claude/capabilities.md`, `harness/codex/capabilities.md` and archived 011 DM-4 | Reversible: yes
- A-03 | Policy location and ownership | Resolved: optional owner file under the XDG configuration directory; never created by workflows | Source: `workflows/discovery-select-model.md` pattern; ADR-0015 Decision 1 | Reversible: yes
- A-04 | Default when no evidence establishes one | Resolved: today's behaviour (baseline, including the session-observed recommendation) | Source: owner standing decision; G4, G7; previous REQ-06 | Reversible: yes
- A-05 | What counts as lowering | Resolved: any target value not provably at least the baseline; unknown order or default makes values incomparable | Source: previous invariants 1, 5; `.ai/specs/README.md` → "Shared acceptance gates" | Reversible: yes
- A-06 | Qualification evidence | Resolved: verify an owner-adopted, hash-pinned report and manifest using the canonical configuration digest and exact comparable model/role effort | Source: archived spec 012 DM-6/DM-12, `scripts/golden_manifest.py` and `scripts/golden_report.py` | Reversible: yes
- A-07 | Precedence between a leaf recommendation and a target rule | Resolved: recommendation wins; target rules only fill spawns without one; minimum rules apply to both | Source: ADR-0015 Decision 3; previous REQ-03 order (task override before role policy) | Reversible: yes
- A-08 | Behaviour on unsupported value | Resolved: omit the argument, with a stop for an unsatisfied enforced floor or loss of a supported baseline to a lower or incomparable default | Source: `rules/contract-model-reasoning.md:7-21`, roadmap G4/G8 and REQ-42 | Reversible: yes
- A-09 | Enforced floors | Resolved: `enforce: true` makes the minimum a stop. REQ-42 independently checks the baseline | Source: P5 and original conflict-with-floor rule | Reversible: yes
- A-10 | Invalid or conflicting policy | Resolved: stop before the spawn | Source: G4 ("unsafe or ambiguous state stops before mutation"); previous §9 | Reversible: yes
- A-11 | Complexity signal | Resolved: spec 005's quality floor and hard constraints, persisted by DM-4 | Source: `scripts/model_selection.py:30`, `scripts/model_selection.py:107`, `scripts/model_selection.py:324`; `workflows/discovery-select-model.md` | Reversible: yes
- A-12 | Ambiguity and risk dimensions of the previous REQ-01 | Resolved: covered through the quality floor, which weights ambiguity A and risk R and forces floor 5 for hard constraints | Source: `workflows/discovery-select-model.md` | Reversible: yes
- A-13 | Where per-spawn facts are recorded | Resolved: protected append-only `## Effort Decisions` in task `state.md`, not 015's DM-2 | Source: P2, P4; 015 DM-1/DM-2; C-6 | Reversible: yes
- A-14 | Roles in scope | Resolved: Arbiter, Implementer and Validator in the ordinary sequential paths, with the exclusions above | Source: `rules/contract-orchestration-roles.md:25-80`, `rules/contract-model-reasoning.md:7-21` and C-6 row 027 | Reversible: yes
- A-15 | Stage vocabulary | Resolved: `context` for Arbiter, `execution` for Implementer, and `validation` for Validator | Source: `rules/contract-orchestration-roles.md:25-80` | Reversible: yes
- A-16 | Effort inside a live worker | Resolved: never changed; set only at spawn | Source: previous §7; `rules/contract-orchestration-roles.md:25-80` | Reversible: no (harness limitation unknown)
- A-17 | Recording actual effort | Resolved: always `unknown`; no source in 006's profile parameters | Source: `scripts/usage_telemetry_contract.py`; `rules/contract-model-reasoning.md:7-21` | Reversible: yes
- A-18 | Telemetry attribution | Resolved: offer a dimension source string; 006's producer maps it | Source: `scripts/usage_telemetry_contract.py`; ADR-0016 Decision 3 (keyed opaque identifiers) | Reversible: yes
- A-19 | Test placement | Resolved: `scripts/check-effort-policy.py`, standalone | Source: ADR-0019 Decision 3; precedent `scripts/check-spec-draft.sh` (`scripts/README.md`) | Reversible: yes
- A-20 | Helper form | Resolved: one stdlib CLI, `-I`, exit codes 0–3 | Source: `.ai/principles/coding.md`; `scripts/model-catalog.py` precedent | Reversible: yes
- A-21 | Unusable resolver | Resolved: ordinary dispatch stops with an enabled policy and otherwise preserves today's rule. Required 019 escalation and bound refusal retries follow C-4's own stops | Source: G4, D-01, `workflows/spec-run.md` and C-4 | Reversible: yes
- A-22 | Disable switch | Resolved: `ORCHESTRAIL_EFFORT_POLICY=off`. Values other than unset, empty or `on` disable policy evaluation | Source: spec 014 REQ-32 and the configuration pattern in `workflows/discovery-select-model.md` | Reversible: yes
- A-23 | Legacy checkpoints without usable DM-4 | Resolved: keep unknown complexity and reuse applicable unambiguous evidence for the same leaf and model | Source: `rules/contract-model-reasoning.md:7-21`, `workflows/discovery-select-model.md` and A-34 | Reversible: yes
- A-24 | Previous REQ-01 "prefer deterministic tools for mechanical actions" | Resolved: out of scope here | Source: roadmap ownership `.ai/specs/README.md` → "Nine token optimization workstreams" | Reversible: yes
- A-25 | Previous "explicit owner/run override" | Resolved: expressed through the owner's policy file, including `owner_raise` for the top declared value; no new command flag | Source: previous REQ-03; P5/P6 | Reversible: yes
- A-26 | Today's session-observed recommendation while no declaration exists | Resolved: kept (REQ-37); policy-chosen values still need `state: yes` | Source: owner standing decision (default is today's behaviour); `rules/contract-model-reasoning.md:7-21`; 011 REQ-16 governs new capability-dependent behaviour | Reversible: yes
- A-27 | Arbiter and Validator as "session-default roles" | Resolved: the phrase concerns model identity; effort is a separate setting | Source: ADR-0015 Decision 3; `docs/MODEL-CATALOG.md` | Reversible: yes
- A-28 | Target tree | Resolved: current canonical paths in the integrated spec 011 migration | Source: `docs/audits/2026-11-25-rule-migration-map.md` and `.ai/memory/state.md` | Reversible: yes
- A-29 | Parallel-worker scope | Resolved: v1 excludes parallel-scheduler dispatch. The ordinary sequential route retains the policy and the former spec 23 design is historical | Source: 027 → Scope, C-1 and Git prototype and design provenance | Reversible: yes
- A-30 | Live applicability | Resolved: positive support uses the exact current runtime/version and applicable, permitted spawn schema. Keep the compatible recommendation fallback with unknown, invalid or stale positive evidence | Source: P11 and `rules/contract-phases.md` | Reversible: yes
- A-31 | File and process failure | Resolved: one bounded regular-file snapshot, original bytes for hashes, and resolver output that agrees with the exit status and request identity | Source: P2/P3/P5 and C-1–C-4 | Reversible: yes
- A-32 | State sequence and rejection | Resolved: one writer allocates and persists before spawn, damaged state stops, uncertain worker creation follows normal recovery, explicit refusal allows at most one ordinary retry | Source: P2/P4/P5, `workflows/spec-run.md`, 019 C-8 and C-4 | Reversible: yes
- A-33 | Unsupported raise | Resolved: stop if default would lower a request the eligible recommendation path otherwise sends | Source: roadmap G4/G8 and `rules/contract-model-reasoning.md:7-21` | Reversible: yes
- A-34 | Legacy migration | Resolved: use the existing current checkpoint only for an exact unambiguous recommendation and require no migration | Source: P3, `workflows/discovery-select-model.md` and D-01. Supersedes A-23's former unconditional null recommendation outcome | Reversible: yes
- A-35 | Actual effort and economics | Resolved: report requested configuration with actual unknown. Ordinary resolution never runs a comparative experiment | Source: `rules/contract-model-reasoning.md:7-21`, `.ai/specs/README.md` and C-5 | Reversible: yes

- A-36 | Conditional dispatch | Resolved: the existing caller prepares only an authorized worker call. Verify source early for the Arbiter | Source: `workflows/spec-run.md` and `workflows/atomic-execution.md` | Reversible: yes
- A-37 | Dispatch provenance | Resolved: bind the exact observed field and preserve non-sensitive evidence digests, matched rule IDs and the prior refusal floor | Source: P2, G1, DM-5 and DM-7 | Reversible: yes
- A-38 | Repair admission | Resolved: prepare before reservation. Required escalation uses 019's failure path, and a post-reservation drift check stops without changing the bound decision | Source: spec 019 C-5 steps 5–9 and C-8 step 3, and C-4 | Reversible: yes

## Decisions

Auto mode made no choice that overrides a principle, accepted ADR or shipped invariant (A-26,
A-27); the replacement of the prose effort paragraph and the resolution and persistence contracts are recorded by REQ-22
and REQ-27. One owner decision is recorded:

- D-01 | With no policy file and an unusable resolver, the dispatcher applies today's rule (REQ-39) instead of spawning without an effort parameter; the DM-5 UNAVAILABLE grammar is widened to carry the decision and a cause code | Overrides: none (replaces the earlier REQ-14 / C-4 step 8 / A-21 wording, which departed from the Goal) | Rationale: the Goal and gate G4 say nothing changes without an owner policy; reusing the existing rule for the failure case is more conservative than a new "spawn without effort" variant | Follow-up: REQ-14, REQ-39–REQ-41, DM-5, C-2, C-4 step 8, AC-08 and AC-18 amended; with a policy file present the stop stays (REQ-40); no change in other specs required

## Clarifications

### Session 2026-12-21

Preserve paired dispatch authority and D-01. Keep protected extensions separate from provider data.

### Session 2026-11-14

- No question was put to the owner (auto mode under standing authorization). Gaps are resolved
  in A-01–A-29.

### Session 2026-11-14 (owner decision)

- Q: With no enabled policy and an unusable resolver, should the spawn carry no effort
  parameter (earlier text) or follow today's rule, as the Goal requires? → A: Follow today's
  rule (REQ-39); extend the DM-5 UNAVAILABLE grammar accordingly (D-01).
- Q: Does the same fallback apply when an owner policy file exists but cannot be evaluated? →
  A: No. That stays a stop (REQ-14, REQ-40); only the no-policy case changes.

### Session 2026-12-02

Auto mode. The existing scope and owner decision were carried forward. The current
capability location, live applicability, evidence matching and compatibility rules
are recorded in A-01, A-06, A-23 and A-28–A-35.

## Open Questions

- Q-01 | resolved | Spec 011 admits registered extension keys in the `Requires` cell: resolved
  by spec 011 REQ-67 and the shipped shared-record check
  (`scripts/lint-instructions.py`). REQ-02 supplies the records and REQ-24
  publishes the row.
- Q-02 | non-blocker | Can the Claude Code worker-spawn mechanism's effort setting be evidenced
  for the installed runtime? Impact: until it is, only session-observed recommendations are
  sent. Recommended: collect evidence at implementation; otherwise ship `unknown`.
- Q-03 | resolved | With no enabled policy and an unusable resolver (Python older than 3.11
  or the helper missing), REQ-14, C-4 step 8 and A-21 spawned without an effort parameter, while
  the Goal requires that with no policy and no escalation the request sent equals today's, and
  today's rule (historical dispatch paragraph, now `rules/contract-model-reasoning.md:7-21`) sends the leaf's recommendation when the session exposes the setting.
  Resolved 2026-11-14: apply today's rule in that case (REQ-39: send the DM-4 recommendation only
  when REQ-35 observes it exposed, otherwise no parameter) and widen the DM-5 UNAVAILABLE grammar
  (DM-5; AC-08, AC-18). Owner decision D-01. An existing policy file still stops (REQ-40).

## Notes

### Canonical names

Use the shipped names verified by the canonical migration map. The model-selection contract owns model resolution. The state-files contract owns state protection. The phase and role contracts are `rules/contract-phases.md` and
`rules/contract-orchestration-roles.md:25-80`. The relevant entry points are
`workflows/discovery-select-model.md`, `workflows/execution-execute.md`,
`workflows/atomic-execution.md` and `workflows/spec-run.md`. Use heading anchors in
workflow references. See `docs/audits/2026-11-25-rule-migration-map.md`,
`docs/audits/2026-11-25-rule-migration-map.md` and
`docs/audits/2026-11-25-rule-migration-map.md`.

### Implementation hints (nonbinding)

1. Subtask order: capability sections and guide; `effort-policy.py` with the suite (RED first:
   AC-01, AC-02, AC-04–AC-07, AC-09–AC-11, AC-14, AC-15 fixtures); DM-4 in the model-selection
   workflow; dispatcher text, protected section and vocabulary; ADR and capability row.
2. Evidence for DM-1 can come from the runtime's official documentation of its sub-agent or
   task tool and the installed version string. The CLI flag observed by spec 012 concerns
   `claude -p`, not a spawned sub-agent, and is not evidence for this section.

### Rollback

New runs: set `ORCHESTRAIL_EFFORT_POLICY=off` or move the policy file aside; the gate keeps
working with the baseline. Full rollback: revert the delivery; `## Effort Decisions` and
`effort-input:` lines then remain as inert, readable history. No recorded line is rewritten.

### Rejected alternatives

- Embedding effort in spec 015's `checkpoint_attempt`: covers one route and two roles, and is
  written before the outcome is known (C-6).
- A per-model capability registry keyed by model version (previous §5): no evidence source
  exists per model; the session and harness declaration are the only checkable facts.
- Stopping on every unsupported value: changes today's behaviour of
  `rules/contract-model-reasoning.md:7-21`.
- Treating the top declared value as at least an unknown default without an owner statement:
  assumes the default is one of the declared values, which no evidence states.
- Dropping today's session-only recommendation until a declaration exists: would change the
  request sent for every Implementer without a policy (A-26).

### Identifier history

REQ-01–REQ-08 and AC-01–AC-05 keep their previous subjects, restated as single behaviours, with
these narrowings: previous REQ-07's accounting and previous AC-04's synthetic report belong to
spec 006 (Out of Scope); previous AC-02's "confirmed" state is reduced to the rejection line
because no acknowledgement mechanism exists. REQ-09–REQ-41 and AC-06–AC-18 are new (REQ-39–REQ-41 and AC-18 appended 2026-11-14 by D-01).

### Related delivery boundaries

Spec 011's existing checker accepts the shared extension key in DM-1. Spec 012 supplies
report and manifest evidence through DM-3. Specs 006, 015, 017, 019, 020 and 027 retain
their own contracts (C-6). Adoption of measured evidence and any later extension to
parallel dispatch require their own recorded authorization.

### Change log

- 2026-12-21. Task 018, D1 implemented-differently. Corrected the actor summary from inline Model Selection entries to companion Effort Inputs as required by REQ-15 and DM-4 and verified in rules/contract-effort-inputs.md:8-22. Provider checkpoints remain unchanged.

- 2026-12-21. Reconcile provider bindings and mandatory rule loads. Preserve frozen consumers and D-01.

- 2026-11-14 — reconciliation with refined peer specs: parallel-mode spawns kept outside policy
  version 1 with the later amendment stated (C-6 row 23, A-29; agrees with spec 23 A-27);
  qualification attachment aligned with spec 012 REQ-53 and DM-12 (ignored `orchestrator` key,
  uniform-effort limitation, size limit of DM-3 documented as 018's own, rejected as
  `qualification-invalid`); spec 017 row lists all four offered fields; spec 019, 13, 18 rows
  confirmed; Q-01 resolved by spec 011 REQ-67 and REQ-24 made unconditional with the record
  declaration required in each harness; spec 021's `## Behaviours` rendering confirmed (while both
  records are `state: unknown` the row shows `unavailable` for both harnesses). Ids preserved; A-29 added.
- 2026-11-14 — Refined in English: capability section, owner policy, offline resolver,
  decision persistence and integration; identifiers preserved.
- 2026-11-06 — Implementation/state reconciliation (previous revision; preserved under Source).
- 2026-11-14 — independent final review: capability row narrowed so 011 REQ-16 agrees with REQ-37; new non-blocker Q-03 (unusable resolver without a policy versus the Goal); disable switch follows spec 014 REQ-32; version check needs a parseable top level; 10 `session-default` mapped to `harness-default`; AC-16 made checkable in the suite; citations by id or heading.
- 2026-11-14 — owner decision recorded: D-01 resolves Q-03; with no policy file (or the disable
  switch) and an unusable resolver the dispatcher applies today's rule (REQ-39–REQ-41, AC-18);
  DM-5 UNAVAILABLE widened backward-compatibly (outcome `requested`, `requested`/`resolved`
  tokens, optional extra reasons, cause codes `resolver-python`, `resolver-missing`,
  `resolver-failed` in C-2); the Goal's exception wording removed; REQ-14, C-4 step 8, A-21, AC-08
  and the edge-case rows amended; an existing policy file still stops (REQ-40).

- 2026-12-02 — Reconciled the shipped capability reader and canonical workflow paths
  with the policy. Preserved sequential ownership, current recommendation
  compatibility and peer scope. Clarified evidence matching and dispatch failures.

## Readiness Checklist

| # | Check | Result |
|---|---|---|
| 1 | Goal | PASS — one paragraph defines the outcome for covered sequential worker invocations. |
| 2 | Scope | PASS — concrete exclusions cover model selection, inline and parallel paths, paid evaluation and peer schema ownership. |
| 3 | Requirements | PASS — 45 stable EARS requirements define observable decisions, dispatch transitions and delivery contracts. |
| 4 | Traceability | PASS — all 45 requirements and 18 criteria have 53 reciprocal links. |
| 5 | Acceptance | PASS — fixtures identify exact resolver fields, exit states, recorded evidence, invocation arguments and omission. |
| 6 | Non-functional requirements | PASS — determinism, isolation, compatibility, file bounds, diagnostic privacy and offline operation have checks. Performance is explicitly inapplicable without an owner target. |
| 7 | Data and interfaces | PASS — DM-1–DM-7 and C-1–C-8 define capability, policy, evidence, qualification, request, decision and dispatcher contracts. |
| 8 | Error and boundary cases | PASS — malformed and absent input, refusal, interruption, changed observations, bound reservations and single-writer ownership have stated outcomes. |
| 9 | Ambiguities | PASS — A-01–A-38 record resolutions. The live capability question remains non-blocking and has an evidence-safe default. |
| 10 | Blockers | PASS — no blocker question remains. |
| 11 | Evidence | PASS — current implementation claims have verified repository anchors. Active peer contracts use stable section references. |
| 12 | Terminology | PASS — canonical roles and model identities are reused, with effort values and protocol markers defined independently. |
| 13 | Feature size | PASS — five implementation groups are outlined in Notes. |
| 14 | Devil's Advocate review | PASS — Review: 4 rounds, score 100/100, critic: sub-agent, open: none |

Independent review 2026-12-21: 69, 87, 94, 100. All seven findings resolved.

Verdict: **READY FOR DEVELOPMENT**. Review before implementation. Automated readiness
is separate from owner sign-off.

Historical review of the 2026-11-14 refinement: three independent rounds, final score
100/100 with no open findings. This entry preserves provenance for the earlier text.
