spec_path: .ai/specs/018-reasoning-effort-policy.md
contract_version: 0.9.0
flow: full
branch_model: per-composite

## Phases
- discovery: complete
- execution: in-progress
- validation: not-started

## Task Analysis
→ archived to state-archive.md

### Assumptions
- flow: full
branch_model: per-composite — gate: 1fail 2fail 3fail 4pass. New policy, dispatch stops and multiple contracts exceed the quick limits. No database migration.
- All prerequisites integrated. Main is the only target. No test override or prior task.
- No paid calls or verified positive declarations. Retain separate local runtime records.

## Open Questions (batch)
None.

## Decomposition
- decomposition: complete
- subtasks: T-01, T-02, T-03, T-04, T-05

## Subtask Progress

T-01 | Effort input validation | atomic-tests: green | atomic-execution: complete | atomic-validation: complete
  last_action: Four checks passed. Independent checks also confirmed file size limits, safe diagnostics and refusal of unreadable inputs.
  target_files: scripts/effort-policy.py, scripts/check-effort-policy.py
  blocker: none
  branch: feat/effort-inputs
  base_branch: main
  base_commit: 2fbda00eea604ff9e8ee0ebbd849f142b3ce3556
  commits: 62bfe6ea19bb130a7352869051e4fe57d67e854b, 999f94d617805af6c78183bb53d506620d1a1b4f, 7207c9697f1942e34a198c20f3b7990f66511251, 06a26a80c2baef68d4b410d76afc6a425043874c
  pr: https://github.com/AlekseiChirkov/orchestrail/pull/430
  notes: context-packet: implementer none — unavailable
         tdd: contract, integration — AC coverage 1/1
         tdd: red digest — AC-1 → fallback, invalid policy, policy check and request privacy
         tdd: red output — All four cases failed because scripts/effort-policy.py was missing.
         context-packet: implementer successor none — no-packet
         tdd: green — Four input checks passed, including policy absence, invalid data and private diagnostics. Nonregular path checks passed.
         context-packet: validator none — unavailable
         verification: review T-01 check none — unavailable
         Full independent review passed. Four checks passed. Independent checks also confirmed file size limits, safe diagnostics and refusal of unreadable inputs.
         Draft publication intent for feat/effort-inputs at 7207c9697f1942e34a198c20f3b7990f66511251 against main.

T-02 | Effort resolution | atomic-tests: green | atomic-execution: complete | atomic-validation: complete
  last_action: Ten groups passed. Malformed records are rejected and a million leading blank lines complete in under a second.
  target_files: scripts/effort-policy.py, scripts/check-effort-policy.py
  blocker: none
  branch: feat/effort-resolution
  base_branch: feat/effort-inputs
  base_commit: 06a26a80c2baef68d4b410d76afc6a425043874c
  commits: a5598f9aa54f5207318d97731ce9343f859a11a3, 2afa5c5d4c43daee7a20a7cd4e96300a3608be8d, bf7cb773d31b4c21d440aabae757818af0fdaa92, 17afcd796cc2991f6596161f0f19f3bbb17a3d6e, 0bf9162545e9c5e4fc23c3dc105646f8b3a52e21, a5de89eadbe988361d328a8fb6d0a91ae7cdbbfb
  pr: https://github.com/AlekseiChirkov/orchestrail/pull/431
  notes: context-packet: implementer none — unavailable
         tdd: contract, integration — AC coverage 1/1
         tdd: red digest — AC-1 → precedence, identity, evidence, minimums, unknown complexity and escalation
         tdd: red output — Six groups failed on missing target precedence, reversed reasons, unapplied floors and missing escalation. Four earlier groups passed.
         tdd: test amended — test_minimum — C-2 places minimum-raised before baseline-would-lower and escalation-raised after it.
         tdd: test amended — test_identity — replace invalid other/model with valid distinct anthropic/other so the comparison reaches identity resolution.
         context-packet: implementer successor none — no-packet
         tdd: green — Ten checks passed with precedence, isolation, declaration gates and escalation. Unverified lowering remains disabled.
         context-packet: validator none — unavailable
         verification: review T-02 check none — unavailable
         NEEDS WORK. Misplaced, nonfinal and duplicated capability records allowed a policy target. Leading blank removal is quadratic.
         Previous green evidence retained. Add failing coverage before repair and repeat independent review.
         tdd: contract, integration — additive regression
         tdd: red digest — AC-1 → reject misplaced and duplicated capability records
         tdd: red output — All three malformed declarations still admitted high. The valid control passed.
         tdd: green — All ten groups passed. The million blank line control resolved in 0.09 seconds.
         context-packet: validator none — unavailable
         verification: review T-02 check none — unavailable
         Full independent review passed. Ten groups passed. Malformed records are rejected and a million leading blank lines complete in under a second.
         Draft publication intent for feat/effort-resolution at 0bf9162545e9c5e4fc23c3dc105646f8b3a52e21 against feat/effort-inputs.

T-03 | Effort qualification | atomic-tests: green | atomic-execution: complete | atomic-validation: complete
  last_action: Eleven groups and six independent probes passed. Each decision reads shared evidence once and verifies each pin.
  target_files: scripts/effort-policy.py, scripts/check-effort-policy.py
  blocker: none
  branch: feat/effort-qualification
  base_branch: feat/effort-resolution
  base_commit: a5de89eadbe988361d328a8fb6d0a91ae7cdbbfb
  commits: 644d16ec48e8cd35125fb381b6726eda2bbad570, 58fcbc9cd9be05dd661835529663f257f60189e6, b6155c437e5d1f2a15f9d7c4ae8ca0ba478ce8ca, 719d5683c44a6b61c6a699a4e60a24ce3ea4b9ac, f7e27feb9a33842e5c5040e8e093273375f0e5ef
  pr: https://github.com/AlekseiChirkov/orchestrail/pull/432
  notes: context-packet: implementer none — unavailable
         tdd: contract, integration — AC coverage 1/1
         tdd: red digest — AC-1 → approved comparison, digest mismatch, model binding and incomplete evidence
         tdd: red output — A valid comparison still kept harness-default instead of applying low. Ten prior groups passed.
         context-packet: implementer successor none — no-packet
         tdd: green — Eleven groups and four extra probes passed. Verified comparison remains subject to runtime and capability gates.
         context-packet: validator none — unavailable
         verification: review T-03 check none — unavailable
         NEEDS WORK. Two matching rules with different expected digests reread the same report path instead of sharing a single snapshot.
         Previous green evidence retained. Add failing coverage before repair and repeat independent review.
         tdd: contract, integration — additive regression
         tdd: red digest — AC-1 → check shared evidence snapshot consistency
         tdd: red output — Failure followed by a second read of the same evidence wrongly admitted low.
         tdd: green — Eleven groups passed. Repeated evidence references retain one snapshot or failure with independent pin checks.
         context-packet: validator none — unavailable
         verification: review T-03 check none — unavailable
         Full independent review passed. Eleven groups and six independent probes passed. Each decision reads shared evidence once and verifies each pin.
         Draft publication intent for feat/effort-qualification at 719d5683c44a6b61c6a699a4e60a24ce3ea4b9ac against feat/effort-resolution.

T-04 | Dispatch and recovery | atomic-tests: green | atomic-execution: complete | atomic-validation: complete
  last_action: All sixteen groups passed. Four entry points retain mandatory reasoning rules, including inherited settings and refusal recovery.
  target_files: rules/contract-model-reasoning.md, rules/contract-state-files.md, scripts/check-effort-policy.py, scripts/check_effort_dispatch.py, rules/contract-effort-inputs.md, rules/contract-effort-records.md, rules/contract-effort-recovery.md, rules/contract-effort-resolver.md
  blocker: none
  branch: feat/effort-dispatch
  base_branch: feat/effort-qualification
  base_commit: f7e27feb9a33842e5c5040e8e093273375f0e5ef
  commits: 237f2dae639af1037ef54d4e81d3ded56ff0dcba, 0dd6a1d8610415b7f92309e1ad80ac0958fadbea, b41fadfb8cd1c3d51b06b7eb265473169e34527a
  pr: https://github.com/AlekseiChirkov/orchestrail/pull/433
  notes: context-packet: implementer none — unavailable
         tdd: contract, integration — AC coverage 1/1
         tdd: red digest — AC-1 → dispatch arguments, refusal, recovery, inputs, grant isolation and reporting
         tdd: red output — Seven missing workflow obligations failed. Nine standalone cases passed.
         context-packet: implementer successor none — no-packet
         tdd: green — Sixteen groups, instruction lint and context limits passed. Mandatory rules cover dispatch, recording and recovery.
         context-packet: validator none — unavailable
         verification: review T-04 check none — unavailable
         Full independent review passed. All sixteen groups passed. Four entry points retain mandatory reasoning rules, including inherited settings and refusal recovery.
         Draft publication intent for feat/effort-dispatch at 0dd6a1d8610415b7f92309e1ad80ac0958fadbea against feat/effort-qualification.

T-05 | Capability and usage guidance | atomic-tests: green | atomic-execution: complete | atomic-validation: complete
  last_action: All eighteen scenarios and both compatibility checks passed. Documentation examples work with and without the policy.
  target_files: harness/codex/capabilities.md, harness/claude/capabilities.md, rules/contract-phases.md, docs/EFFORT-POLICY.md, docs/README.md, scripts/README.md, .ai/principles/domain.md, scripts/check-effort-policy.py, scripts/check_effort_guidance.py
  blocker: none
  branch: feat/effort-guidance
  base_branch: feat/effort-dispatch
  base_commit: b41fadfb8cd1c3d51b06b7eb265473169e34527a
  commits: 49dbf7604ed9c5466a189dfa52658bcd4fdd4266, abb5fbc9086f8d91f8fb8032200b100e91f836c5, aaac7e61e8c53e81ce0494e2abc037cfe9d90f1d, 29ca7586737f85c267ad7c56285ee79e1078dbde, b48eef420523a8ee3808999aba327e7a9f85ad40
  pr: https://github.com/AlekseiChirkov/orchestrail/pull/434
  notes: context-receipt: implementer bootstrap — no-packet epoch 1; tdd: contract — 3 checks, AC coverage 3/3; tdd: red digest — AC-12 → test_authority_and_guidance, AC-13 → test_delivery, AC-16 → test_declarations; python3 -I scripts/check-effort-policy.py exited 1 with AssertionError for missing effort behaviour, missing Accepted effort policy decision and claude declaration.
         context-packet: implementer none — unavailable
         tdd: contract, integration — AC coverage 1/1
         tdd: red digest — AC-1 → capability placement, guidance, accepted decision and frozen inventory
         tdd: red output — Three cases failed on missing behaviour, decision acceptance and declarations. Fifteen passed.
         tdd: green — all 18 standalone checks passed unchanged. Instruction lint, context budgets and enabled/disabled examples passed. Architecture already covers the standalone check.
         context-packet: implementer successor none — no-packet
         tdd: green — Eighteen groups, lint, context and guide examples passed. Both worker effort capabilities remain unknown.
         context-packet: validator none — unavailable
         verification: review T-05 check none — unavailable
         NEEDS WORK. Two compatibility checks reject the shortened repository field. Preserve context loading before any codebase file read.
         Previous green evidence retained. Add failing coverage before repair and repeat independent review.
         context-receipt: implementer bootstrap — no-packet epoch 2; tdd: red digest — AC-12 → test_authority_and_guidance / check_phase_compatibility; python3 -I scripts/check-effort-policy.py exited 1 for the canonical repo field and phase-specific context before any codebase read. Seventeen groups passed.
         tdd: contract, integration — additive regression
         tdd: red digest — AC-1 → preserve repository and context contracts
         tdd: red output — Two pre-existing checks and one new group failed on field spelling and context scope.
         tdd: green — Both focused compatibility checks, instruction budgets and all 18 effort cases passed unchanged. No interface or architecture changes.
         tdd: green — Both compatibility checks, all eighteen groups and context limits passed.
         context-packet: validator none — unavailable
         verification: review T-05 check none — unavailable
         Full independent review passed. All eighteen scenarios and both compatibility checks passed. Documentation examples work with and without the policy.
         Draft publication intent for feat/effort-guidance at b48eef420523a8ee3808999aba327e7a9f85ad40 against feat/effort-dispatch.

## Solution Design

### Variants
→ archived to state-archive.md

### Decision
Use a pure CLI and mandatory reasoning contracts with separate protected inputs and binding records.

### Scope
#### In
Sequential authorized spawns, qualification and recovery.
#### Out
Provider selection changes and live economic experiments.

### Rejected
→ archived to state-archive.md

### Autonomous Decision
Simplicity, reversibility, fit, testability and blast radius score 4/5/5/5/4 for the standalone resolver versus 3/2/2/3/2 for embedded dispatch changes. Keep the existing ledger.

### Off-limits
- No frozen edits, implicit overrides or inferred actual effort.

### Invariants
- Input snapshots are bounded, deterministic, private and offline.
- Resolution preserves the applicable baseline and reports actual effort as unknown.
- Lowering requires exact qualified evidence for the observed worker.
- Dispatch respects paired overrides and durable decisions without grant reuse.

### Acceptance Criteria
- AC-01 (REQ-01, REQ-03) — Given the fixture capability and the requests below, when `resolve` runs, then each decision's `requested`, `source`, `outcome` and `rules` equal the row and its `reasons` contain the listed codes (plus `policy-absent`/`policy-not-used` only where the row says no policy): | # | Request and policy | requested | source | outcome | rules | reasons include | |---|---|---|---|---|---|---| | 1 | Implementer, recommendation `low` for its model; target rule `t1` (implementer, value `high`) | `low` | recommendation | requested | — | `recommendation-precedes-target` | | 2 | Validator; target `t1` (validator, `high`) | `high` | policy-target | requested | `t1` | — | | 3 | Validator; capability `default: unknown`; target `t1` (validator, `high`) | `harness-default` | baseline | not-requested | — | `rule-unqualified`, `harness-default` | | 4 | As 3 with `owner_raise: true` | `high` | policy-target | requested | `t1` | `owner-raise` | | 5 | Validator; target `t1` (validator, `low`) with a verifying qualification | `low` | policy-target | requested | `t1` | `rule-qualified` | | 6 | Implementer, recommendation `low`; minimum `m1` (implementer, `medium`, `enforce: false`) | `medium` | policy-minimum | requested | `m1` | `minimum-raised` | | 7 | Validator; `default: unknown`; minimum `m1` (validator, `medium`) | `harness-default` | baseline | not-requested | — | `minimum-unverifiable` | | 8 | Arbiter; target `t1` (roles `["arbiter"]`, value `high`, `quality_floors: [4]`) | `harness-default` | baseline | not-requested | — | `harness-default` | | 9 | Implementer floor 5, hard `["security"]`; minimum `m1` (`quality_floors: [5]`, `hard_constraints: "present"`, `high`), recommendation `medium` | `high` | policy-minimum | requested | `m1` | `minimum-raised` | | 10 | Fix leaf `T-04-fix-x`; target `t1` with `leaf_kinds: ["ordinary"]`, validator | `harness-default` | baseline | not-requested | — | `harness-default` |
- AC-02 (REQ-02, REQ-04, REQ-31, REQ-35, REQ-37, REQ-43) — Given these requests, when `resolve` runs, then each has the listed `outcome`, `resolved` and gate code, and every non-null `resolved` equals its `requested`: | # | Request, capability and session | outcome | resolved | gate code (exactly one) | |---|---|---|---|---| | 1 | Validator, target `t1` (validator, `high`); fixture | requested | `high` | — | | 2 | As 1; session values `["low","medium"]` | not-requested | `null` | `session-value-absent` | | 3 | As 1; session `absent` | not-requested | `null` | `session-parameter-absent` | | 4 | As 1; session `unknown` | not-requested | `null` | `session-unknown` | | 5 | As 1; session `exposed`, `values: null` | not-requested | `null` | `session-unknown` | | 6 | Implementer, recommendation `high` for its model; capability values `low, medium` (`default: medium`) | not-requested | `null` | `value-not-declared` | | 7 | As 6 with capability `state: no` (values `none`) | not-requested | `null` | `capability-unsupported` | | 8 | Validator, target `t1` (validator, `high`) with a verifying DM-3 qualification; capability `state: unknown` | not-requested | `null` | `capability-unknown` | | 9 | As 8 with a malformed section (`order: ascending` with one value) | not-requested | `null` | `capability-invalid` | | 10 | As 8 with no `### sub-agent-effort` section | not-requested | `null` | `capability-invalid` | | 11 | Implementer, recommendation `high` for its model; capability `state: unknown`; session exposes `high` | requested | `high` | — (reasons include `capability-unknown`, `session-only-recommendation`) | | 12 | As 1 with a different or missing observed runtime, valid qualification and exact default model | not-requested | `null` | `session-runtime-unverified` | | 13 | Implementer, applicable recommendation `high`, runtime mismatch, exact session support | requested | `high` | — (reasons include `session-runtime-unverified`, `session-only-recommendation`) | | 14 | As 1 with current runtime and observed name `reasoning_effort` | not-requested | `null` | `session-parameter-mismatch` | | 15 | As 13 with observed name `reasoning_effort` | requested | `high` | `session-runtime-unverified` (also `session-only-recommendation`) | Every requested response includes the exact observed name, including `reasoning_effort` in row 15. If the live field changes after resolution, the workflow withholds that call and resolves a fresh observation.
- AC-03 (REQ-05, REQ-09, REQ-10, REQ-16, REQ-33, REQ-35, REQ-36, REQ-43, REQ-44) — Given the delivered `### Reasoning effort resolution`, then it states: one resolver run per spawn or recreation; no decision for messages to a live worker; the request sources of C-4 step 2 including the `null` complexity, legacy evidence and recommendation cases, and the REQ-35 session observation; appending the DM-5 line before spawning and stopping on a write failure; the REQ-33 report line; applying exactly the pair `resolved_parameter: resolved` on a supported call; and the rejection procedure with `session.parameter: "absent"`. And given each DM-7 fixture decision of AC-01, AC-02, AC-06 and AC-07, the suite's DM-5 mapping produces a line matching the DECISION regex, and a fixture rejection line matches the REJECTION regex. Check the legacy cases: one current exact same-model recommendation is preserved, while stale digests, duplicate lines, mismatched identity and ambiguous levels cannot send a value. Replay the dispatch and ledger contract against fixtures. A value-only refusal at `max` above eligible `high` and default `medium` records REJECTION and stops the parameterless retry with `baseline-would-lower`. Changing the default to `high` allows a parameterless retry. An explicit parameter refusal follows the same omission rule. Uncertain worker creation makes no effort retry. A ledger starting at `.2` or with an orphan rejection stops. An interruption after durable `.1` lets the next spawn use `.2`. Two policies with equal IDs and versions and different bytes produce distinct audit digests. Given `resolved_parameter: reasoning_effort` and `resolved: high` with unchanged invocation evidence, dry-run the contract against a fixture call: its only effort argument is `reasoning_effort=high`. An otherwise identical `not-requested` decision omits the field entirely. A prepared `stop` writes one keyed DECISION without reserving. A preparation that 019 declines writes none. A field change after a 019 reservation makes no worker call, decision replacement or new reservation. Before reservation, that change sends the candidate back through admission.
- AC-04 (REQ-06, REQ-07) — Given a Validator target `low` under the fixture capability, when `resolve` runs with no qualification, with a report whose digest differs, with verdict `insufficient-data`, with a manifest whose candidate's validator effort is `medium`, with a manifest whose variants differ in validator model, a report from a different manifest with the same experiment ID, a manifest model differing from the dispatch model, an unknown default-worker model, and with a verifying reference, then the first keeps the baseline with `rule-unqualified`, the mismatches keep it with `qualification-invalid`, and the last applies the rule with `rule-qualified`; every decision has `actual: "unknown"`, a C-5 `dimension_source`, no numeric reasoning measure, and no fixture path.
- AC-05 (REQ-08, REQ-19, REQ-21, REQ-37, REQ-45) — Given a missing policy path and, separately, `--no-policy`, when `resolve` runs for an Implementer with recommendation `medium` for its model and for a Validator, then `requested` equals `medium` and `harness-default`, and `resolved` equals `medium` and `null`, respectively; the same holds with `state: unknown` and the session exposing `medium` (Implementer `resolved: "medium"`); running each request twice yields byte-identical stdout; in-process runs with `socket.socket`, `subprocess.Popen`, `os.system` and `open` in a write mode patched to raise complete with exit 0; and the delivered C-4 text states that any `ORCHESTRAIL_EFFORT_POLICY` value other than empty or `on` (documented `off`) selects `--no-policy`.
- AC-06 (REQ-11, REQ-12) — Given policy files that are invalid UTF-8, contain a duplicate key, an unknown key, 257 rules, 1,048,577 bytes, or a `target` with `enforce`, each reserved spelling in `levels`, and a policy with two matching minimum rules `m1` `low` and `m2` `high`, when `resolve` runs, then each exits 1 with `outcome: "stop"`, `resolved: null`, a `baseline` computed by step 2, and reason `policy-invalid` with `rules: []` (the malformed cases) or `policy-conflict` with `rules: ["m1","m2"]` (the last).
- AC-07 (REQ-13, REQ-34, REQ-42) — Given an enforced minimum `high` for validators and (a) the fixture, (b) session values `["low","medium"]`, (c) `order: unknown`, (d) `default: unknown` with no other rule, when `resolve` runs, then (a) exits 0 with `outcome: requested`, `resolved: "high"`, and (b)–(d) exit 1 with `outcome: stop`, `resolved: null` and `minimum-unsatisfied`; and the delivered C-4 text contains the stop message and forbids the spawn on `stop`. For an Implementer with eligible `high` above the declared `medium` default, declare `max` above `high` and expose only `high`. A non-enforced minimum or escalation of `max` yields exit 1, no spawn and `baseline-would-lower`. Changing just the default to `high` yields exit 0 and `not-requested` without that reason.
- AC-08 (REQ-14, REQ-40) — Given the delivered C-4 text, then it maps every non-DM-7 result to the REQ-14 path, stops when an enabled policy file exists (valid or malformed) without a fallback and without a DM-5 line, and applies REQ-39 to the eligible ordinary branch; and a fixture earlier-form UNAVAILABLE line (`outcome not-requested`, `requested unknown`, `resolved none`, `reasons resolver-unavailable`) matches its DM-5 regex.
- AC-09 (REQ-15, REQ-16) — Given the delivered model-selection workflow, then its selection mandatory reasoning rule requires one DM-4 line per current leaf and contains the DM-4 pattern; and given a request with `quality_floor: null` and `hard_constraints: null`, then a rule with `quality_floors: null` and `hard_constraints: "any"` matches and rules with `quality_floors: [1]`, `hard_constraints: "present"` or `hard_constraints: "absent"` do not.
- AC-10 (REQ-17, REQ-18, REQ-38) — Given `model: session-default` and an independently observed exact `default_model`, when resolving, then an exact same-model recommendation remains eligible. Differing exact identities produce `recommendation-model-mismatch` even when `not-configurable` is present. Two default markers or a missing observed identity produce `recommendation-identity-unknown`. Same-model `not-configurable` and a null recommendation produce `recommendation-not-configurable` and `recommendation-unavailable` respectively. Every failure case has `harness-default` as its baseline and exactly one baseline reason.
- AC-11 (REQ-20) — Given a valid policy, an invalid one, an absent path and a valid policy with a value missing from `--capabilities`, when `check-policy` runs, then the exits are 0, 1, 1, 1, `valid` is `true`, `false`, `false`, `false`, and the `errors` arrays of the last three contain the codes `policy-invalid`, `policy-absent` and `value-not-declared` respectively.
- AC-12 (REQ-22, REQ-23, REQ-24, REQ-25, REQ-32) — Given the delivered tree, then the four workflows each require contract-model-selection which requires contract-model-reasoning. Its mandatory closure contains ### Reasoning effort resolution and explicitly covers all C-4 sites including early Arbiter and composite leaves. Verify inherited omission, exact named pairs, provider isolation, blocked drift and no grant reuse against the current checkpoint and dispatch contracts. The state-files Protected Sections Contract lists `## Effort Decisions`, `## Effort Inputs` and `## Effort Bindings`. Verify binding persistence failure blocks launch and requires reconciliation; the C-4 capability row is present where the phases contract has `## Capabilities`, and every harness's `capabilities.md` holds the DM-1 extension inside `## Capability records`; `python3 scripts/lint-instructions.py` passes with both extensions and reports `capability-behaviour-table-invalid` on a fixture that moves one extension outside the canonical section; `docs/EFFORT-POLICY.md` exists and is listed in `docs/README.md`, cross-linked with `docs/MODEL-CATALOG.md` in the reasoning rule and both helpers are listed in `scripts/README.md`; and `.ai/principles/domain.md` defines the four REQ-32 terms.
- AC-13 (REQ-26, REQ-27, REQ-28) — Given the delivered tree and its base commit (the merge-base with `main` at delivery), then `scripts/check-effort-policy.py` exists, neither `scripts/validate-contracts.sh` nor `scripts/sync.sh` names it, `git diff --name-only <base> -- tests/` is empty, `git diff <base> -- scripts/validate-contracts.sh` is empty, `.ai/adr/index.md` lists an Accepted ADR whose title names the effort policy, and `bash scripts/validate-contracts.sh` exits 0.
- AC-14 (REQ-29) — Given the common fixture with no policy, when resolving: an Implementer recommended `low` and escalating to `high` returns `requested: "high"`, `source: escalation`, `escalation-raised` and both check booleans true. A recommended `high` with declared `low` also has both booleans true, keeps `source: recommendation` and adds neither escalation code. Escalation `zz` against recommendation `medium` keeps `medium`, adds `escalation-unverifiable` and sets both booleans false. A Validator with escalation `high` resolves `high` and both booleans true. A recommendation `high`, requested escalation `medium` and live enum `["high"]` resolves `high` but sets `declared_supported: false`, `resolved_at_least_declared: true` and `escalation-unverifiable`. 019 rejects that prepared effort. With a capability `unknown`, the identical recommended and escalated token `high` can pass the recommendation gate, but `declared_supported` stays false and `escalation-unverifiable` is present.
- AC-15 (REQ-30, C-1 exit 3) — Given requests with a Validator recommendation, role/stage `validator`/`execution`, scope `task` for an Implementer, `leaf_kind` contradicting the scope, `values` with `parameter: "absent"`, each reserved spelling as an escalation value, an unknown key, a repeated option, an unknown option, and both `--policy` and `--no-policy`, when `resolve` runs, then each exits 2 with empty stdout and one stderr line matching `^(invalid-arguments|invalid-request): ` that contains no fixture content or path. Include an unknown argument carrying an absolute path and an unknown key carrying a newline, a path and a unique marker. Stderr contains none of those strings or the actual request file path. An in-process run with `sys.version_info` patched to `(3, 10, 0)` exits 3 with `unavailable: python`.
- AC-16 (REQ-02) — Given the delivered harness files, then each contains exactly one `### sub-agent-effort` heading positioned inside the canonical capability section per DM-1, one record named `sub-agent-effort` valid under DM-1, a `Limitations:` paragraph containing the words "resolved" and "actual", each of the four anchored lines exactly once and consistent with DM-1 (a `state: unknown` section has `none`/`unknown` values), no `.ai/`, `T-NN` or `ADR-NNNN` text, and the bytes of `harness/claude/capabilities.md → ## git-rails` and the Codex line `git-rails: none (textual rules only)` are unchanged from the AC-13 base commit (the frozen git-rails checks read them; AC-13 runs the validator).
- AC-17 (REQ-33) — Given the delivered C-4 text, then it contains the REQ-33 report line format with `actual unknown` and the `rejected-by-harness` variant.
- AC-18 (REQ-14, REQ-39, REQ-40, REQ-41) — Given the delivered C-4 text and C-2, then C-4 step 8 states REQ-39's rule and the REQ-40 boundary, and each fixture below yields the listed parameter, state record and reason shown. For rows with an UNAVAILABLE line, check its grammar and exact outcome, `requested`, `resolved` and reasons. The suite builds the line with its own copy of the DM-5 mapping. The Implementer has recommendation `high` for its own model unless stated. | # | No policy file unless stated; resolver state; spawn and session | parameter sent | outcome / requested / resolved | reasons | |---|---|---|---|---| | 1 | Helper missing; Implementer; session exposes `low,medium,high` | `high` | requested / `high` / `high` | `capability-unknown,session-only-recommendation,resolver-unavailable,resolver-missing` | | 2 | Python 3.10 (exit 3); Implementer; session `absent` | none | not-requested / `unknown` / `none` | `capability-unknown,session-only-recommendation,session-parameter-absent,resolver-unavailable,resolver-python` | | 3 | Crash or time-limit kill; Validator | none | not-requested / `unknown` / `none` | `harness-default,resolver-unavailable,resolver-failed` | | 4 | Exit 2; Implementer with recommendation for another model | none | not-requested / `unknown` / `none` | `recommendation-model-mismatch,harness-default,resolver-unavailable,resolver-failed` | | 5 | Helper missing; Implementer; session exposes `low,medium` only | none | not-requested / `unknown` / `none` | `capability-unknown,session-only-recommendation,session-value-absent,resolver-unavailable,resolver-missing` | | 6 | Policy file exists and `ORCHESTRAIL_EFFORT_POLICY=off`; as row 1 | `high` | as row 1 | as row 1 | | 7 | Valid policy file; helper missing, or crash, or time-limit kill | none (stop) | no DM-5 line | — | | 8 | Malformed policy file (invalid UTF-8); helper missing | none (stop) | no DM-5 line | — | | 9 | Malformed policy file; resolver working | none (stop, REQ-11) | DECISION line `stop` | `policy-invalid` (AC-06) | | 10 | 019 preparation declares required effort; helper missing; session exposes `high` | none (no reservation) | no DM-5 line | `resolver-unusable` returned to 019 | | 11 | As row 1 with the capability record `state: no` | none | not-requested / `unknown` / `none` | `capability-unsupported,resolver-unavailable,resolver-missing` | | 12 | Refusal retry with an eligible prior floor; resolver unusable; no enabled policy | none (stop) | no DM-5 line for the retry | refusal floor cannot be verified | and in no row is a value sent that differs from the leaf's recommendation.

## Model Selection
selection-openai: {"decisions":{"T-01":{"confidence":"preliminary","description_sha256":"555fef7346d0780c6ec3031656caaf0f064de7009e028d7e2143847f379e7999","effort":null,"evidence":["Codex Work fresh worker capability","Fresh dispatch and followup in this session"],"kind":"session-default","model":null,"observation_date":"2026-12-21","observed_default":null,"provider":"openai","reasons":["No verified candidate with current support and requested effort","Observed permitted session route"],"route_observation":"Fresh dispatch and followup in this session","row_sha256":"1b1cedc6cf3317abdb8e4ce8d16aa3ce04cf82bf85e7edfe8e5f73becc69bbbc","status":"selected","unknowns":["verified-effort-support-unconfirmed","inherited-effort","quality-unknown","default-identity-unknown"]},"T-02":{"confidence":"preliminary","description_sha256":"5fa1830cc94559a7692c92d628304a45cf9a570b0236402158817b10ea289a4d","effort":null,"evidence":["Codex Work fresh worker capability","Fresh dispatch and followup in this session"],"kind":"session-default","model":null,"observation_date":"2026-12-21","observed_default":null,"provider":"openai","reasons":["No verified candidate with current support and requested effort","Observed permitted session route"],"route_observation":"Fresh dispatch and followup in this session","row_sha256":"cf4ca288db3376b1cb706fd731e3c8cb2ce1c0899648d07e89d9982dba09aa36","status":"selected","unknowns":["verified-effort-support-unconfirmed","inherited-effort","quality-unknown","default-identity-unknown"]},"T-03":{"confidence":"preliminary","description_sha256":"59cfb1035d2028c2ba9c7978548ac9b8f1f2cc2ec3a0eb9a1a9ed501b03ba35f","effort":null,"evidence":["Codex Work fresh worker capability","Fresh dispatch and followup in this session"],"kind":"session-default","model":null,"observation_date":"2026-12-21","observed_default":null,"provider":"openai","reasons":["No verified candidate with current support and requested effort","Observed permitted session route"],"route_observation":"Fresh dispatch and followup in this session","row_sha256":"9077e2bfe8ba670a6e9e06521acaa5f08f52d1d6b604ef3e6bd541c84ee3ae39","status":"selected","unknowns":["verified-effort-support-unconfirmed","inherited-effort","quality-unknown","default-identity-unknown"]},"T-04":{"confidence":"preliminary","description_sha256":"5c9a7742787372b0a1ad7218f3858b08bc470da7fd546b68fa95efc8cbcf23e3","effort":null,"evidence":["Codex Work fresh worker capability","Fresh dispatch and followup in this session"],"kind":"session-default","model":null,"observation_date":"2026-12-21","observed_default":null,"provider":"openai","reasons":["No verified candidate with current support and requested effort","Observed permitted session route"],"route_observation":"Fresh dispatch and followup in this session","row_sha256":"aab50d410ef4dfa67ab49c6a7b14f4b89a5b6ae6979351b4049e562d8f761450","status":"selected","unknowns":["verified-effort-support-unconfirmed","inherited-effort","quality-unknown","default-identity-unknown"]},"T-05":{"confidence":"preliminary","description_sha256":"0baaa291b45e767f642a2e391b5cfe0f838a7c44a220d72d8380a53b9d6aba17","effort":null,"evidence":["Codex Work fresh worker capability","Fresh dispatch and followup in this session"],"kind":"session-default","model":null,"observation_date":"2026-12-21","observed_default":null,"provider":"openai","reasons":["No verified candidate with current support and requested effort","Observed permitted session route"],"route_observation":"Fresh dispatch and followup in this session","row_sha256":"21ccf6dfc73d34b401cd9e4023e43f1d00a2a353d4f921bb7b7f7b17d76f6dbc","status":"selected","unknowns":["verified-effort-support-unconfirmed","inherited-effort","quality-unknown","default-identity-unknown"]}},"provider":"openai","selection":"complete"}
