# Instruction-tiering measurements and audit dispositions

## Evidence status

The single baseline is `c7c7c8b144cb6912fce3241a1bd0ab0cb3606042`. The delivered instruction tree was measured at
`7974d037c52a137834189777e4df47c54c9545b6`. The ordinary sync command installed both clean revisions into
separate disposable provider environments. Each raw record binds the Claude manifest
from that revision. Both provider manifests and all installed bytes were verified.
The manifest files bind their own deployment paths and revision.

The standalone engine checked the original instruction obligations against the fixed
baseline. The audit and scope tables below record 19 dispositions and 66 narrower loads.
[2026-12-02-context-tiering-obligations.json](2026-12-02-context-tiering-obligations.json).

## Mandatory closure measurements

Both workflows meet the half-baseline target for both harnesses. Every number in the
records is a word count or a UTF-8 byte count. The mandatory comparison uses maximal
non-whitespace runs as words.

| Workflow | Harness | Before words | After words | Exact fraction | After / before |
| --- | --- | ---: | ---: | --- | ---: |
| `atomic-execution-tests` | Claude | 23,113 | 11,546 | 11546/23113 | 0.499546 |
| `atomic-execution-tests` | Codex | 20,973 | 9,406 | 9406/20973 | 0.448481 |
| `atomic-execution-implement` | Claude | 27,207 | 13,232 | 13232/27207 | 0.486345 |
| `atomic-execution-implement` | Codex | 25,067 | 11,092 | 11092/25067 | 0.442494 |

### Raw records and deployment manifests

- `atomic-execution-tests` [before](2026-12-02-context-tiering-atomic-execution-tests-before.json) and [after](2026-12-02-context-tiering-atomic-execution-tests-after.json).
- `atomic-execution-implement` [before](2026-12-02-context-tiering-atomic-execution-implement-before.json) and [after](2026-12-02-context-tiering-atomic-execution-implement-after.json).

Engine SHA-256 `8cddaf1954c1b99a4c1e35346228209f57e905e0b29f27e2a6b57d6706b61863`.

| Source | Harness | Verified installed objects | Manifest SHA-256 |
| --- | --- | ---: | --- |
| Baseline | Claude | 69 | `0bdcac7a74f4d43555f965711ea4718b6a5c475857b9d081b36cacade13717f7` |
| Baseline | Codex | 69 | `7eefc2041ec4d3be3604164dcd58e5f2a75be1c16e853fc039fabc18e9a7727c` |
| Delivery | Claude | 115 | `5568b181372270c969152ad0086566150d05d41acf0b224622cbcb5cd896d5e2` |
| Delivery | Codex | 115 | `1128cdbd27aaf8c29aa26dbcf35abfff49d76010350455e395080d5b4f3ef406` |

The delivered instruction check reports all 66 top-level rules within the
700-word limit. The startup sets contain 5,795 words for Claude and 3,655 for Codex.
The atomic-execution bootstrap uses its audited 325-word exception. Finalization
uses 299 words. The capability and deploy declarations match the baseline byte for
byte. Every feature and value in the measured closures appears in the baseline
vocabulary.

Run the source check and replay either comparison from the checkout.

```bash
bash scripts/measure-context.sh check --root .
bash scripts/measure-context.sh compare --before docs/analysis/2026-12-02-context-tiering-atomic-execution-tests-before.json --after docs/analysis/2026-12-02-context-tiering-atomic-execution-tests-after.json
```

## Instruction ownership and scope

The always-on orchestration core retains strict sequential execution. Role boundaries,
independent validation, shared-file ownership and escalation now have distinct normative
rule owners. Every worker and parent that uses them declares their applicable scope.
The quick-flow core becomes on-demand, retaining checked fictional examples; the gate,
inline execution contract and promotion procedure have separate owners. TDD retains its
mandatory test-first premise and status meanings in the always-on core, with explicit
owners for observed RED, characterization, frozen GREEN and lifecycle interaction.
Classifier decisions remain separate from runtime promotion and decomposition limits.

The reference tier contains explanation only: quick-flow rationale and the reason tests
precede implementation. It contains no stop conditions, mandatory loads or normative
obligation destinations. Rule references keep those explanations discoverable without
adding them to every session.

The original unreachable discovery bootstrap, discovery conduct, autonomous decision
protocol and blocker reconciliation now have declared consumers. A blocked leaf loads
reconciliation before resuming; an orchestrated worker loads role, shared-state and
escalation contracts. RED loads characterization for either its flag or existing pinned
state; GREEN and validation use recorded pinned state. All unknown conditions load.

RED no longer loads the general task-description, state-layout, receipt-layout,
protected-section inventory or optional context-pack bundles solely to update its own
leaf test progress. It explicitly preserves all other task sections, fields, notes,
Git history and receipt lines. Its mandatory phase/status, bootstrap, execution-control,
test-evidence, lifecycle and testing-standard sources cover its actual actions. The
workflow still reads its full task description and parent constraints; it neither edits
those requirements nor acquires authority over unrelated state.

The obligation map records each changed baseline section, its surviving obligations,
actual consumers and complete destination-region coverage. Narrowing a baseline
always-on obligation is a deliberate change in reach and requires a disclosed reason;
a reference pointer by itself is never proof that the destination was loaded.

## Assigned audit findings

The scope includes all nineteen findings assigned to the instruction-tiering owner in
[the rules and workflows audit](../audits/2026-11-17-rules-workflows-audit.md).
A declined proposal is documented retained behavior, not a claim that its proposed
change was delivered. Workflow-boundary scope is checked from declarations. This delivery
retains the seven pinned condition features; adding more features remains possible with
verified before/after provenance, but is not silently inferred from a capability record,
refresh flag, model column or evaluation payload.

| Finding | Disposition | Evidence and reason |
|---|---|---|
| AUD-08-010 | declined | The requested reference migration of the checked fictional outcomes would change `test_public_examples_quick_gate_preserves_fictional_outcomes` from `rules/contract-quick-flow.md` to a reference path. The existing inventory oracle rejects that exact attempted re-point with `Source change exceeds the path and name mask`. Keep the outcomes in their original rule migration class, now on-demand; the separate explanation moves to `rules/reference/quick-flow-rationale.md`. The unexplained incident pointer is removed from the eligibility gate. |
| AUD-08-013 | declined | The helper and native-adapter contracts are split into on-demand owners, including `rules/contract-run-log-writes.md`, `rules/contract-run-log-intervals.md`, `rules/contract-hook-evidence.md` and `rules/contract-hook-ownership.md`. This delivery selects proven workflow boundaries rather than adding a hook-capability condition feature. Applicable dispatch still verifies the capability, live tool and permission inside `workflows/spec-run.md`; it does not claim that hook internals are conditionally absent merely because a capability says no. |
| AUD-08-018 | already resolved | `rules/contract-state-files.md:10` contains the protected-section contract, `rules/contract-state-layout.md:75` preserves composite field constraints, and `rules/contract-state-files.md:71` gives the former empty reference heading actual scoped pointers. Protected state is no longer an accidental tail of the multi-phase section. |
| AUD-08-024 | declined | Capability declarations are counted intact and are outside this delivery's editing scope. Moving the residual-risk register out of `harness/claude/capabilities.md` would alter those protected bytes. The complete declaration remains in the measured always-on closure. |
| AUD-08-025 | implemented | `scripts/measure-context.py:224` parses explicit `loads` declarations; its graph uses those declarations as authoritative loading edges. Prose load detection separately diagnoses undeclared references and does not convert descriptions of other readers into the measurement's declared edge inventory. |
| AUD-08-026 | implemented | `rules/contract-phase-control.md` separates phase transitions, resume, decisions, the mode-override registry and batch behavior into named subsections. `rules/contract-execution-control.md` separately names trust, strict artifacts, orchestrated mode and test-first execution. `rules/contract-workflow-context.md:25` contains the optional context-pack policy. Existing anchored mandates remain intact. |
| AUD-08-028 | declined | Model guidance and resolution have separate owners (`rules/contract-model-guidance.md`, `rules/contract-model-selection.md`, `rules/contract-model-reasoning.md`), while the plan table is in `rules/contract-task-plan.md`. This delivery scopes them to actual model-selection consumers and retains their in-workflow presence/request checks. It does not add model-column or explicit-request condition features merely to omit them conditionally; that further refinement needs verified provenance. |
| AUD-08-037 | already resolved | `workflows/restack.md:57` retains the recovery journal as a contract owned by its sole writing workflow. Existing validator and journal readers keep the same section authority. |
| AUD-08-038 | implemented | `workflows/validation-finalize.md:87` introduces the dedicated `### ADR schema` subtree. `adr-new`, `discovery-design`, `spec-sync` and `bugfix` cite that subtree; loading it grants no permission to execute finalization. The trigger, body, numbering, filename and index remain one canonical schema. |
| AUD-08-039 | implemented | Execution, validation, bugfix and spec-run declare the logging calls, value contract and routing they use. `workflows/bugfix.md` cites `procedure-run-log` and the routing section explicitly; `workflows/spec-run.md` separately declares native dispatch and ownership. The always-on run-log core preserves nonblocking behavior and the exact runtime vocabulary. |
| AUD-08-040 | implemented | `workflows/atomic-execution-implement.md` cites `procedure-subtask-promotion` for runtime promotion. `atomic-validation-close` and `execution-finalize` cite `contract-state-progress` for status translation; both finalizers cite `contract-project-state` for memory and project-state updates. Each actual owner has a declared load instead of claiming that the protected-state inventory contains those moved sections. |
| AUD-08-041 | declined | `workflows/discovery-select-model.md:44` retains the refresh branch and `workflows/discovery-select-model.md:116` retains the qualified input rules. This delivery preserves their explicit flag/evidence gates inside that workflow and the seven pinned condition features. It does not introduce refresh/evaluation features or move the input schema while other model behavior remains outside this change. |
| AUD-08-042 | implemented | The actual RED calls in `workflows/atomic-execution.md` and `workflows/spec-run.md` pass `--batch`. Classification, mapping, observed evidence, the complete boundary report and the test-only commit pause remain mandatory. Parent summaries reuse the child's recorded TDD evidence rather than printing another digest; suppression never applies to deltas or required evidence fields. |
| AUD-08-043 | implemented | `workflows/pipeline.md` reuses the final Discovery report as its progress marker and adds the phase-transition decision. The final pipeline report retains the run-level outcomes it owns. |
| AUD-08-044 | implemented | `workflows/execution.md`, `workflows/validation.md` and `workflows/atomic-validation.md` reuse their final child's complete report, adding only their own run-closing facts or decisions. They retain stops, verification, final status and the next command without issuing a second equivalent handoff. |
| AUD-08-058 | implemented | `docs/PIPELINE.md:158` now states that fix creation always calls the fix classifier, matching the actual workflow in ordinary and orchestrated modes. |
| AUD-08-059 | implemented | The RED pre-check delegates working-directory resolution and its single report to the bootstrap. The GREEN pre-check resolves paths but leaves the report to that same bootstrap. Neither step omits standalone bootstrap, umbrella precedence or the absolute artifact paths needed after changing working directory. |
| AUD-08-060 | declined | `rules/contract-phases.md` remains the canonical status owner. The legacy summary in `rules/contract-state-progress.md` retains the exact status anchor required by the frozen `CHAR: workflow-reference lists pinned in the atomic-tests vocabulary` expression. Re-pointing that state-family assertion to the phase family crosses the original migration mask classes. |
| AUD-08-061 | declined | The three callers already use `contract-model-selection` and its canonical guidance preflight. Their local dispatch instructions retain current capability/permission verification, supported fallback, unknown actual identity until an execution receipt, and the caller-specific reuse/stop boundaries. This delivery declines further textual consolidation of those checked dispatch obligations; shared lookup or an earlier resolution is not current execution evidence. |

## Verification

- The default validator passed 874 checks with 2 optional private-hygiene skips.
  Ordinary sync also passed the three standalone preflight suites (105, 23 and 83 tests).
  This isolated invocation took 1021.882 seconds.
- The clean standalone instruction, context and deployment suites passed 87, 288
  and 69 tests at `de8d63423333a3416c61bff5a2fe1fa5142b28b2`. Its reader audit
  is current and its instruction and executable trees match the measured revision. The offline Golden Runs suite passed all 318 tests with unchanged
  expectations. Staging and ownership checks use isolated provider directories.
- The original 514 static validator descriptions remain in their original order.
  The 52 changed expressions match exact recorded physical path replacements.
  The source guard and all 23 original inventory oracle tests passed with the
  closed schema and the original classified groups.
- The delivered source check took 0.209 seconds in the observed invocation and
  reported zero findings. The map verifies 178 rows across 137 changed sections.

## Narrowed instruction scope

These obligations previously reached sessions at startup. The obligation map identifies the precise workflow consumers and records the required section coverage for each harness.

| Obligation | Destination | Condition | Rationale |
| --- | --- | --- | --- |
| `OBL-001` | `rules/contract-finalization-state.md → ## Finalization` | `mandatory` | Finalization is the sole invocation that consumes these required inputs. Its declarations now load the detailed policy for that decision. Workflow-free sessions omit the operational instructions. |
| `OBL-004` | `rules/contract-finalization-state.md → ## Finalization` | `mandatory` | Finalization is the sole invocation that consumes these required inputs. Its declarations now load the detailed policy for that decision. Workflow-free sessions omit the operational instructions. |
| `OBL-009` | `rules/contract-git-branches.md → ## Branch model — the stack` | `mandatory` | The listed workflows load these instructions at their applicable boundary. Workflow-free sessions omit this detailed scope. Git mutations, metadata, branch-stack readers and publication/finalization actors; safety remains always-on. |
| `OBL-010` | `rules/contract-git-commits.md → ## Commits` | `mandatory` | The listed workflows load these instructions at their applicable boundary. Workflow-free sessions omit this detailed scope. Git mutations, metadata, branch-stack readers and publication/finalization actors; safety remains always-on. |
| `OBL-011` | `rules/contract-git-finalization.md → ## Finalization Git ownership` | `mandatory` | The listed workflows load these instructions at their applicable boundary. Workflow-free sessions omit this detailed scope. Git mutations, metadata, branch-stack readers and publication/finalization actors; safety remains always-on. |
| `OBL-012` | `rules/contract-git-repositories.md → ## Multi-repository runs` | `mandatory` | The listed workflows load these instructions at their applicable boundary. Workflow-free sessions omit this detailed scope. Git mutations, metadata, branch-stack readers and publication/finalization actors; safety remains always-on. |
| `OBL-013` | `rules/contract-git-branches.md → ## Preflight (mandatory, before any branch is created)` | `mandatory` | The listed workflows load these instructions at their applicable boundary. Workflow-free sessions omit this detailed scope. Git mutations, metadata, branch-stack readers and publication/finalization actors; safety remains always-on. |
| `OBL-014` | `rules/contract-git-publication.md → ## Pull requests` | `mandatory` | The listed workflows load these instructions at their applicable boundary. Workflow-free sessions omit this detailed scope. Git mutations, metadata, branch-stack readers and publication/finalization actors; safety remains always-on. |
| `OBL-015` | `rules/contract-git-publication.md → ## Recorded state — required for resume and for restack` | `mandatory` | The listed workflows load these instructions at their applicable boundary. Workflow-free sessions omit this detailed scope. Git mutations, metadata, branch-stack readers and publication/finalization actors; safety remains always-on. |
| `OBL-016` | `rules/contract-git-enforcement.md → ## Enforcement scope` | `mandatory` | The listed workflows load these instructions at their applicable boundary. Workflow-free sessions omit this detailed scope. Git mutations, metadata, branch-stack readers and publication/finalization actors; safety remains always-on. |
| `OBL-018` | `rules/contract-git-branches.md` | `mandatory` | The listed workflows load these instructions at their applicable boundary. Workflow-free sessions omit this detailed scope. Git mutations, metadata, branch-stack readers and publication/finalization actors; safety remains always-on. |
| `OBL-019` | `rules/protocol-orchestration-escalation.md → ## Escalation protocol` | `mandatory` | The listed workflows load these instructions at their applicable boundary. Workflow-free sessions omit this detailed scope. The detailed instructions apply to workflow-specific decisions. |
| `OBL-020` | `rules/protocol-orchestration-escalation.md → ## Escalation protocol` | `run.orchestrator == spec-run` | The listed workflows load these instructions at their applicable boundary. Workflow-free sessions omit this detailed scope. The detailed instructions apply to workflow-specific decisions. |
| `OBL-021` | `rules/contract-orchestration-state.md → ## Finalization ownership` | `mandatory` | The listed workflows load these instructions at their applicable boundary. Workflow-free sessions omit this detailed scope. The detailed instructions apply to workflow-specific decisions. |
| `OBL-022` | `rules/contract-orchestration-state.md → ## Finalization ownership` | `run.orchestrator == spec-run` | The listed workflows load these instructions at their applicable boundary. Workflow-free sessions omit this detailed scope. The detailed instructions apply to workflow-specific decisions. |
| `OBL-023` | `rules/contract-orchestration-roles.md → ## Roles` | `mandatory` | The listed workflows load these instructions at their applicable boundary. Workflow-free sessions omit this detailed scope. The detailed instructions apply to workflow-specific decisions. |
| `OBL-024` | `rules/contract-orchestration-roles.md → ## Roles` | `run.orchestrator == spec-run` | The listed workflows load these instructions at their applicable boundary. Workflow-free sessions omit this detailed scope. The detailed instructions apply to workflow-specific decisions. |
| `OBL-025` | `rules/contract-orchestration-state.md → ## Shared-file discipline` | `mandatory` | The listed workflows load these instructions at their applicable boundary. Workflow-free sessions omit this detailed scope. The detailed instructions apply to workflow-specific decisions. |
| `OBL-026` | `rules/contract-orchestration-state.md → ## Shared-file discipline` | `run.orchestrator == spec-run` | The listed workflows load these instructions at their applicable boundary. Workflow-free sessions omit this detailed scope. The detailed instructions apply to workflow-specific decisions. |
| `OBL-028` | `rules/contract-phases.md → ## Canonical Status Formats` | `mandatory` | The listed workflows load these instructions at their applicable boundary. Workflow-free sessions omit this detailed scope. Always-on stops and mode overrides; state/status/capability consumers declare their detailed contracts. Bootstrap sources and capability bytes are unchanged. |
| `OBL-029` | `rules/contract-state-fixes.md → ## Fix-task and plan formats` | `mandatory` | The listed workflows load these instructions at their applicable boundary. Workflow-free sessions omit this detailed scope. Always-on stops and mode overrides; state/status/capability consumers declare their detailed contracts. Bootstrap sources and capability bytes are unchanged. |
| `OBL-030` | `rules/contract-state-layout.md → ## State field semantics` | `mandatory` | The listed workflows load these instructions at their applicable boundary. Workflow-free sessions omit this detailed scope. Always-on stops and mode overrides; state/status/capability consumers declare their detailed contracts. Bootstrap sources and capability bytes are unchanged. |
| `OBL-031` | `rules/contract-state-receipts.md → ## Receipt placement` | `mandatory` | The listed workflows load these instructions at their applicable boundary. Workflow-free sessions omit this detailed scope. Always-on stops and mode overrides; state/status/capability consumers declare their detailed contracts. Bootstrap sources and capability bytes are unchanged. |
| `OBL-032` | `rules/contract-phases.md → ## Capabilities` | `mandatory` | The listed workflows load these instructions at their applicable boundary. Workflow-free sessions omit this detailed scope. Always-on stops and mode overrides; state/status/capability consumers declare their detailed contracts. Bootstrap sources and capability bytes are unchanged. |
| `OBL-033` | `rules/contract-phases.md → ## Context Bootstrap` | `mandatory` | The listed workflows load these instructions at their applicable boundary. Workflow-free sessions omit this detailed scope. Always-on stops and mode overrides; state/status/capability consumers declare their detailed contracts. Bootstrap sources and capability bytes are unchanged. |
| `OBL-034` | `rules/contract-execution-control.md → ## Execution control` | `mandatory` | The listed workflows load these instructions at their applicable boundary. Workflow-free sessions omit this detailed scope. Always-on stops and mode overrides; state/status/capability consumers declare their detailed contracts. Bootstrap sources and capability bytes are unchanged. |
| `OBL-036` | `rules/contract-workflow-context.md → ## Context Pack` | `mandatory` | The listed workflows load these instructions at their applicable boundary. Workflow-free sessions omit this detailed scope. Always-on stops and mode overrides; state/status/capability consumers declare their detailed contracts. Bootstrap sources and capability bytes are unchanged. |
| `OBL-037` | `rules/contract-finalization-state.md → ## Finalization` | `mandatory` | The listed workflows load these instructions at their applicable boundary. Workflow-free sessions omit this detailed scope. Always-on stops and mode overrides; state/status/capability consumers declare their detailed contracts. Bootstrap sources and capability bytes are unchanged. |
| `OBL-038` | `rules/contract-flow-tiers.md → ## Flow tiers (quick \| full)` | `mandatory` | The listed workflows load these instructions at their applicable boundary. Workflow-free sessions omit this detailed scope. Always-on stops and mode overrides; state/status/capability consumers declare their detailed contracts. Bootstrap sources and capability bytes are unchanged. |
| `OBL-039` | `rules/contract-phases.md → ## Rule references` | `mandatory` | The listed workflows load these instructions at their applicable boundary. Workflow-free sessions omit this detailed scope. Always-on stops and mode overrides; state/status/capability consumers declare their detailed contracts. Bootstrap sources and capability bytes are unchanged. |
| `OBL-040` | `rules/contract-workflow-context.md → ## Rule references` | `mandatory` | The listed workflows load these instructions at their applicable boundary. Workflow-free sessions omit this detailed scope. Always-on stops and mode overrides; state/status/capability consumers declare their detailed contracts. Bootstrap sources and capability bytes are unchanged. |
| `OBL-042` | `rules/procedure-quick-flow.md` | `mandatory` | The listed workflows load these instructions at their applicable boundary. Workflow-free sessions omit this detailed scope. The detailed instructions apply to workflow-specific decisions. |
| `OBL-043` | `rules/procedure-quick-flow.md` | `task.flow == quick` | The listed workflows load these instructions at their applicable boundary. Workflow-free sessions omit this detailed scope. The detailed instructions apply to workflow-specific decisions. |
| `OBL-044` | `rules/procedure-quick-flow.md → ## Setting the flow (Discovery)` | `mandatory` | The listed workflows load these instructions at their applicable boundary. Workflow-free sessions omit this detailed scope. The detailed instructions apply to workflow-specific decisions. |
| `OBL-045` | `rules/procedure-quick-flow.md → ## Setting the flow (Discovery)` | `task.flow == quick` | The listed workflows load these instructions at their applicable boundary. Workflow-free sessions omit this detailed scope. The detailed instructions apply to workflow-specific decisions. |
| `OBL-046` | `rules/protocol-quick-flow-gate.md → ## The escalation gate` | `mandatory` | The listed workflows load these instructions at their applicable boundary. Workflow-free sessions omit this detailed scope. The detailed instructions apply to workflow-specific decisions. |
| `OBL-047` | `rules/protocol-quick-flow-gate.md → ## The escalation gate` | `task.flow == quick` | The listed workflows load these instructions at their applicable boundary. Workflow-free sessions omit this detailed scope. The detailed instructions apply to workflow-specific decisions. |
| `OBL-048` | `rules/contract-quick-execution.md → ## The quick path — what changes` | `task.flow == quick` | The listed workflows load these instructions at their applicable boundary. Workflow-free sessions omit this detailed scope. The detailed instructions apply to workflow-specific decisions. |
| `OBL-051` | `rules/contract-quick-flow.md` | `mandatory` | The listed workflows load these instructions at their applicable boundary. Workflow-free sessions omit this detailed scope. The detailed instructions apply to workflow-specific decisions. |
| `OBL-053` | `rules/procedure-run-log.md → ## Contract version` | `mandatory` | The listed workflows load these instructions at their applicable boundary. Workflow-free sessions omit this detailed scope. Always-on nonblocking/privacy/vocabulary rules; explicit telemetry writers, native adapter consumers and the sole historical reader load their API/routing sections. |
| `OBL-054` | `rules/contract-run-log-intervals.md → ## Correlated hook intervals` | `mandatory` | The listed workflows load these instructions at their applicable boundary. Workflow-free sessions omit this detailed scope. Always-on nonblocking/privacy/vocabulary rules; explicit telemetry writers, native adapter consumers and the sole historical reader load their API/routing sections. |
| `OBL-055` | `rules/contract-run-log-values.md → ## Vocabulary semantics` | `mandatory` | The listed workflows load these instructions at their applicable boundary. Workflow-free sessions omit this detailed scope. Always-on nonblocking/privacy/vocabulary rules; explicit telemetry writers, native adapter consumers and the sole historical reader load their API/routing sections. |
| `OBL-057` | `rules/procedure-run-log.md → ## How a pipeline logs` | `mandatory` | The listed workflows load these instructions at their applicable boundary. Workflow-free sessions omit this detailed scope. Always-on nonblocking/privacy/vocabulary rules; explicit telemetry writers, native adapter consumers and the sole historical reader load their API/routing sections. |
| `OBL-058` | `rules/contract-hook-evidence.md → ## Native hook adapter` | `mandatory` | The listed workflows load these instructions at their applicable boundary. Workflow-free sessions omit this detailed scope. Always-on nonblocking/privacy/vocabulary rules; explicit telemetry writers, native adapter consumers and the sole historical reader load their API/routing sections. |
| `OBL-059` | `rules/contract-hook-ownership.md → ## Project activation and private ownership` | `mandatory` | The listed workflows load these instructions at their applicable boundary. Workflow-free sessions omit this detailed scope. Always-on nonblocking/privacy/vocabulary rules; explicit telemetry writers, native adapter consumers and the sole historical reader load their API/routing sections. |
| `OBL-060` | `rules/procedure-run-log-lint.md → ## Read-only lint` | `mandatory` | The listed workflows load these instructions at their applicable boundary. Workflow-free sessions omit this detailed scope. Always-on nonblocking/privacy/vocabulary rules; explicit telemetry writers, native adapter consumers and the sole historical reader load their API/routing sections. |
| `OBL-063` | `rules/contract-run-log-writes.md → ## Validation and writes` | `mandatory` | The listed workflows load these instructions at their applicable boundary. Workflow-free sessions omit this detailed scope. Always-on nonblocking/privacy/vocabulary rules; explicit telemetry writers, native adapter consumers and the sole historical reader load their API/routing sections. |
| `OBL-065` | `rules/procedure-run-log.md → ## Where the log lives` | `mandatory` | The listed workflows load these instructions at their applicable boundary. Workflow-free sessions omit this detailed scope. Always-on nonblocking/privacy/vocabulary rules; explicit telemetry writers, native adapter consumers and the sole historical reader load their API/routing sections. |
| `OBL-066` | `rules/contract-run-log-routing.md → ## Workflow coverage and routing` | `mandatory` | The listed workflows load these instructions at their applicable boundary. Workflow-free sessions omit this detailed scope. Always-on nonblocking/privacy/vocabulary rules; explicit telemetry writers, native adapter consumers and the sole historical reader load their API/routing sections. |
| `OBL-086` | `rules/contract-tdd-characterization.md → ## Characterization mode — behaviour-preserving work` | `flag.characterize == yes` | The listed workflows load these instructions at their applicable boundary. Workflow-free sessions omit this detailed scope. The detailed instructions apply to workflow-specific decisions. |
| `OBL-087` | `rules/contract-tdd-characterization.md → ## Characterization mode — behaviour-preserving work` | `leaf.atomic-tests == green` | The listed workflows load these instructions at their applicable boundary. Workflow-free sessions omit this detailed scope. The detailed instructions apply to workflow-specific decisions. |
| `OBL-088` | `rules/contract-tdd-characterization.md → ## Characterization mode — behaviour-preserving work` | `leaf.atomic-tests == pinned` | The listed workflows load these instructions at their applicable boundary. Workflow-free sessions omit this detailed scope. The detailed instructions apply to workflow-specific decisions. |
| `OBL-089` | `rules/contract-tdd-green.md → ## GREEN — what implementation may and may not do` | `mandatory` | The listed workflows load these instructions at their applicable boundary. Workflow-free sessions omit this detailed scope. The detailed instructions apply to workflow-specific decisions. |
| `OBL-090` | `rules/contract-tdd-green.md → ## GREEN — what implementation may and may not do` | `flag.characterize == yes` | The listed workflows load these instructions at their applicable boundary. Workflow-free sessions omit this detailed scope. The detailed instructions apply to workflow-specific decisions. |
| `OBL-091` | `rules/contract-tdd-green.md → ## GREEN — what implementation may and may not do` | `leaf.atomic-tests == pinned` | The listed workflows load these instructions at their applicable boundary. Workflow-free sessions omit this detailed scope. The detailed instructions apply to workflow-specific decisions. |
| `OBL-092` | `rules/contract-tdd-green.md → ## GREEN — what implementation may and may not do` | `task.flow == quick` | The listed workflows load these instructions at their applicable boundary. Workflow-free sessions omit this detailed scope. The detailed instructions apply to workflow-specific decisions. |
| `OBL-093` | `rules/contract-tdd-lifecycle.md → ## Interaction with existing mechanisms` | `mandatory` | The listed workflows load these instructions at their applicable boundary. Workflow-free sessions omit this detailed scope. The detailed instructions apply to workflow-specific decisions. |
| `OBL-094` | `rules/contract-tdd-lifecycle.md → ## Interaction with existing mechanisms` | `task.flow == quick` | The listed workflows load these instructions at their applicable boundary. Workflow-free sessions omit this detailed scope. The detailed instructions apply to workflow-specific decisions. |
| `OBL-095` | `rules/contract-tdd-tests.md → ## RED — what counts` | `mandatory` | The listed workflows load these instructions at their applicable boundary. Workflow-free sessions omit this detailed scope. The detailed instructions apply to workflow-specific decisions. |
| `OBL-096` | `rules/contract-tdd-tests.md → ## RED — what counts` | `leaf.atomic-tests == n-a` | The listed workflows load these instructions at their applicable boundary. Workflow-free sessions omit this detailed scope. The detailed instructions apply to workflow-specific decisions. |
| `OBL-097` | `rules/contract-tdd-tests.md → ## RED — what counts` | `task.flow == quick` | The listed workflows load these instructions at their applicable boundary. Workflow-free sessions omit this detailed scope. The detailed instructions apply to workflow-specific decisions. |
| `OBL-098` | `rules/contract-tdd-tests.md → ## Test-level gate` | `mandatory` | The listed workflows load these instructions at their applicable boundary. Workflow-free sessions omit this detailed scope. The detailed instructions apply to workflow-specific decisions. |
| `OBL-099` | `rules/contract-tdd-tests.md → ## Test-level gate` | `leaf.atomic-tests == n-a` | The listed workflows load these instructions at their applicable boundary. Workflow-free sessions omit this detailed scope. The detailed instructions apply to workflow-specific decisions. |
| `OBL-100` | `rules/contract-tdd-tests.md → ## Test-level gate` | `task.flow == quick` | The listed workflows load these instructions at their applicable boundary. Workflow-free sessions omit this detailed scope. The detailed instructions apply to workflow-specific decisions. |
| `OBL-102` | `rules/contract-tdd-lifecycle.md → ## Where the step sits` | `mandatory` | The listed workflows load these instructions at their applicable boundary. Workflow-free sessions omit this detailed scope. The detailed instructions apply to workflow-specific decisions. |
| `OBL-103` | `rules/contract-tdd-lifecycle.md → ## Where the step sits` | `task.flow == quick` | The listed workflows load these instructions at their applicable boundary. Workflow-free sessions omit this detailed scope. The detailed instructions apply to workflow-specific decisions. |
