---
status: done
completed_task: 035-retire-pipeline-skill
completed_at: 2026-12-11
---

# Retire the legacy pipeline skill

## Source

Owner request, 2026-12-11, translated from Russian in the Codex conversation.

> Study the workflow implementation. I need to remove the obsolete pipeline skill. The full autonomous flow should now be started through deliver-spec. Remove the pipeline skill completely. First analyze dependencies with sub-agents, then remove only what is unnecessary and nonfunctional without this skill. Write a spec using spec-draft. Do not start implementation.

## Context & Problem

- The legacy command accepts a spec or task directory, runs Discovery through Validation, and suggests separately invoked Finalization after integration. Its overrides include an automatic choice to apply batched *Do Now* proposals. `workflows/pipeline.md:22–34,51–76,171–185` and `workflows/execution-finalize.md:101–119`.
- The owner-authorized delivery parent already owns drafting, development, integration, Finalization, and closure. It binds one spec and target and delegates development to `/spec-run --allow-pr`. Standalone `/spec-run` yields a local stack by default and can produce ready pull requests with `--allow-pr`. `workflows/deliver-spec.md:19–31,49–114`, `rules/contract-delivery.md:6–26,34–54`, and `workflows/spec-run.md:49–57,855–885`.
- `/spec-run` currently directs missing-capability and quick-tier cases to the legacy command. It can resume past the step containing the quick-tier stop after Discovery. Standalone Execution owns the quick inline contract and TDD. `workflows/spec-run.md:73–80,238–255,297–301` and `workflows/execution.md:104–149`.
- Sync discovers source files by name, deletes digest-proven obsolete managed skill files, and preserves changed or unowned files. Claude project links are currently created from global directory entries and pruned if broken, so a surviving legacy directory can keep a link available. `scripts/deploy-skills.py:522–546,633–707,1103–1195`.
- The old `phase-pipeline` to `pipeline` rename participates in the deployment leftover scan, linter, and frozen validator oracle. The golden catalog uses the legacy entry both for offline cases and for prompts that the experiment runner can dispatch. `docs/name-map.json:314–319`, `scripts/deploy-skills.py:418–466,776–784`, `scripts/lint-instructions.py:418–427,548–563,606–645`, `tests/validator-runtime-oracle.py:306–307`, `scripts/golden_cases.py:205–235,660–697`, and `scripts/golden_runner.py:688–718`.

## Goal

Retire the legacy skill from Orchestrail source, documented invocation, and managed installations so that owners start end-to-end autonomous delivery with `/deliver-spec`. Preserve standalone phase recovery, the review-ready stack workflow, and the shared rules and historical evidence that those routes and diagnostics still use.

## Scope

| Action | Dependency boundary |
|---|---|
| Remove | The legacy workflow source, installable names and invocation routes, its exclusive overrides and new producer paths, and test assertions that only require the retired implementation. |
| Update | Current command and capability guidance, quick and workerless routing, managed upgrade cleanup, condition vocabulary, active verification inputs, and active documentation. |
| Preserve | The supported phase workflows, `/spec-run` and its existing guards, `/deliver-spec` authority and stages, shared gates and helpers, offline golden evidence, historical logs and task records. |

## Out of Scope

- Changes to delivery target eligibility, authority, GitHub integration, lease or checkpoint formats, merge policy, or Finalization evidence. Adding quick, task-directory, multi-phase, or multi-repository support to `/deliver-spec`.
- A replacement single-session autonomous command, forwarding alias, stub skill, or adoption of old tasks into a delivery binding.
- Task-state, log, fixture-evidence, archive, or historical audit migrations. Removal of user-owned skills, project files, or historical references.
- New golden support for remote publication or a paid run. This spec authoring request covers the specification alone. Actual rollout remains a separately evidenced deployment outcome.

## Actors & Roles

| Actor | Role |
|---|---|
| Owner | Invokes `/deliver-spec <spec-path> [--base <branch>]` for an eligible delivery or invokes a standalone phase for an existing checkpoint. |
| Developer | Implements the retirement and proves fresh installs, upgrades, and retained workflow behavior in isolated fixtures. |
| Deployment engine | Reconciles Orchestrail-managed artifacts and identifies unowned legacy copies for the operator. |
| Operator or reviewer | Inspects diagnostics, re-runs eligible deploys, and uses historical data for offline review. |

## Terminology

| Term | Definition |
|---|---|
| Legacy skill | The source `workflows/pipeline.md` and installed command `/pipeline`. `phase-pipeline` is its earlier spelling per `docs/name-map.json:314–319`. |
| Autonomous delivery | The directly authorized `/deliver-spec` route for an eligible specification and integration target. `rules/contract-delivery.md:6–26`. |
| Standalone phase | One explicitly invoked Discovery, Execution, Validation, or Finalization phase. `rules/contract-phase-control.md:8–16`. |
| Quick task | The inline development tier that uses the quick contract instead of a leaf plan. `workflows/execution.md:114–141`. |
| Managed object | A deployment object with digest-backed ownership or a generated project link identified within the declared managed link boundary. `scripts/deploy-skills.py:641–683,1103–1155`. |
| Historical run label | A stored telemetry value such as `pipeline` or `phase-pipeline`. The `pipeline` field records run grouping and remains an exact-match filter. `scripts/log-step.sh:162–167,645–677,853–854` and `workflows/retro.md:20,53,117`. |

## Requirements

| ID | Requirement |
|---|---|
| REQ-01 | THE SYSTEM SHALL exclude both legacy command names from active workflow sources, command listings, active invocation instructions, and generated provider skill artifacts. |
| REQ-02 | THE SYSTEM SHALL present `/deliver-spec <spec-path> [--base <branch>]` as the sole end-to-end autonomous delivery entry, with its existing eligibility and stage boundaries. |
| REQ-03 | IF a required worker or Git capability for standalone `/spec-run` is unavailable, THEN THE SYSTEM SHALL stop before side effects with the exact capability, its declaration, tool availability, and recovery guidance to restore the capability or invoke the applicable standalone phase when its own prerequisites are met. |
| REQ-04 | WHEN standalone `/spec-run` reaches a valid quick task with completed Discovery and all prerequisite decisions resolved, THE SYSTEM SHALL stop before branch-per-leaf work and report the applicable standalone phase or completion using the resolved task directory. |
| REQ-05 | WHEN an owner resumes work begun by the retired command through a supported standalone phase, THE SYSTEM SHALL use its existing valid checkpoint and normal explicit phase boundary. |
| REQ-06 | THE SYSTEM SHALL remove the retired command's exclusive execution overrides, including automatic application of batched *Do Now* proposals and command-specific test-digest suppression. |
| REQ-07 | THE SYSTEM SHALL preserve the documented behavior of shared phase and stack contracts when removing the retired caller. |
| REQ-08 | WHEN sync upgrades an installation with a digest-verified, obsolete, managed skill file for a retired name, THE SYSTEM SHALL retire that file using the existing ownership and recovery rules. |
| REQ-09 | WHEN sync or project setup handles an eligible managed project-link directory, THE SYSTEM SHALL reconcile both retired names using exact-target link retirement and exclude them from new generated links. |
| REQ-10 | WHEN retirement encounters a modified or unowned skill object, an unsafe object, or companion content in its directory, THE SYSTEM SHALL preserve those objects and report the exact leftover or safety blocker. |
| REQ-11 | THE SYSTEM SHALL retain offline readability and original identity for historical task, audit, run-log, and golden evidence produced under either retired name. |
| REQ-12 | IF a golden run selects a live unit for a retired workflow entry, THEN THE SYSTEM SHALL reject that run before creating or modifying the experiment, constructing adapter arguments, reserving an attempt, or launching an adapter. |
| REQ-13 | THE SYSTEM SHALL enforce retirement with independently reviewed verification changes and the existing owner authority and evidence for each actual coverage reduction. |
| REQ-14 | THE SYSTEM SHALL keep retired golden units incapable of dispatch when planning or validating a mixed experiment. |
| REQ-15 | THE SYSTEM SHALL exclude `pipeline` from the active `run.orchestrator` condition vocabulary. |
| REQ-16 | THE SYSTEM SHALL remove production paths for run and override events from the retired command. |

## Data Model

| Data | Impact |
|---|---|
| Current orchestrator feature | `run.orchestrator` admits `none` and `spec-run` after retirement. It is derived from the active invocation. Existing conditional loads match `spec-run`. `rules/contract-loads.md:35–45` and `workflows/atomic-execution.md:26–38`. |
| Retired names | Exact installed names `pipeline` and `phase-pipeline` are retirement metadata for exclusion, diagnostics, or historical name resolution. Orchestrail publishes zero callable targets for them. Unowned or released local skill copies can still be discovered directly by a harness until the operator handles the reported paths. Keep the historical rename equivalence available to the pinned inventory reader. `.ai/context/environment.md:16–34`. |
| Task and delivery records | Existing phase statuses, quick contract, TDD entries, immutable proposal decisions, bindings and journal receipts retain their formats and contents. `rules/contract-phases.md:6–55`, `rules/contract-task-description.md:6–25`, and `rules/contract-delivery.md:22–54`. |
| Deployment and logging | Existing SHA-256 ownership manifests, journal formats, telemetry vocabulary, and raw stored labels retain their formats. Retirement changes the desired skill set. `scripts/deploy-skills.py:633–707` and `rules/contract-run-log.md:25–50,72–87`. |
| Golden evidence | `flat/pipeline` and `quick/pipeline` are offline evidence identifiers. Existing expected results, raw historical inputs and artifact bindings keep their recorded identities. A retired unit in a newly generated plan carries `argv: null`, with its existing identity and source kind intact. In a mixed live run, only selected supported live units are dispatch candidates. A recorded-only import uses the recorded payload and never dispatches an adapter. Offline replay metadata carries no authority to dispatch. `docs/GOLDEN-RUNS.md:75–105`, `scripts/golden_cases.py:660–712`, and `scripts/golden_runner.py:688–720`. |

## Contracts & Interfaces

- **Commands.** Both legacy names become unavailable as Orchestrail skills. The removal provides no dispatcher, alias, wrapper, or forwarding script. `/deliver-spec` keeps the original signature and prerequisites, scoped stops, and same-target resume. `/spec-run` retains its standalone endpoint and capabilities. `workflows/deliver-spec.md:19–45,113–119` and `workflows/spec-run.md:66–85`.
- **Manual routing.** For a new spec, recovery guidance may point to `/discovery <spec-path>` and its existing `--phase N` handling. For an existing task, recommend a phase only after known prerequisites and in the absence of an unresolved orchestrated checkpoint or delivery binding. Before giving quick phase guidance from `/spec-run`, verify ordered phase markers and the existing class-B decision gate. Conflicting markers or unanswered questions stop at their recorded blocker. Advise `/execution <task-directory>` when Execution is incomplete and `/validation <task-directory>` once Execution is complete and Validation is incomplete. When Validation is complete, report completion and retain ordinary post-integration Finalization guidance. The standalone phases retain their current guards. `workflows/pipeline.md:114–118`, `workflows/spec-run.md:238–255,278–301`, `workflows/discovery.md:54–59,118–132,206–218,231–240`, `workflows/execution.md:104–149`, `workflows/validation.md:103–125,156–162`, and `workflows/finalization.md:59–72`.
- **Shared contracts.** Retain RED/GREEN and all current stop gates. `/atomic-execution-tests --batch` suppresses the duplicate digest display while preserving evidence. `/atomic-validation-propose --batch` records proposals without prompts or application. Standalone Execution finalization keeps all three owner choices: create pending subtasks, apply approved items now, or discard only *Do Now*. The stack keeps proposals pending, automatically approves critical and important Validation and composite findings, defers optional ones, and stops on failed Invariants or Off-limits. Retain spec reconciliation, checkpoint handling, and the `RUN_ID` ownership distinction. `rules/contract-phase-control.md:55–64`, `workflows/execution-finalize.md:101–120`, `workflows/spec-run.md:818–837`, `workflows/composite-validation.md:275–296`, `workflows/execution.md:74–87`, and `workflows/validation.md:71–90`.
- **Deployment.** A clean install stages neither old name. A managed upgrade removes proven obsolete skill files while preserving companion files. An eligible Claude refresh or setup in an existing project removes a same-name link whose target is exactly the declared or resolved global skill directory for that retired name, whether it currently resolves or is dangling. Compare link identity immediately before unlinking. For the two retired names apply this exact-target rule exclusively, including when another broken-link rule would match a repointed link. Preserve and report foreign or repointed retired-name links and their targets. Fresh setup and the documented manual link helper exclude both retired names from link creation. Keep unrelated custom linking and existing active-project skip and force rules. Report the exact path of modified or unowned legacy global objects, including non-directory objects. Existing unsafe-target handling may block before mutation. `scripts/deploy-skills.py:668–707,1026–1028,1103–1195,1256–1277,1297–1328` and `scripts/link-skills.sh:17–26`.
- **Golden execution and history.** Offline build, check, reporting, and a recorded-only import retain the original case and workflow identities and current authorization rules. Evaluate filters against the approved case/workflow selection and identify retirement by the resolved entry, including variant names prefixed with that entry. If any selected unit is both live and retired, report `retired-workflow` with its case and workflow and stop before effects. A new manifest filtered to supported live units may include unselected retired units in its full plan with `argv: null`. Recorded variants of retired units stay eligible for import under the existing approval and integrity checks. If selection passes but a pre-retirement stored plan contains non-null adapter arguments for a retired unit, refuse every update of that experiment, including an ordinary run that reopens an initialized plan, resume, retry, and additional import with a retired-plan diagnostic. Preserve the stored plan, artifacts, and ledger for offline evaluation and reporting. A separate approved experiment can schedule supported work or import recorded evidence. Keep exact stored-plan checks for compatible plans. `scripts/golden_cases.py:205–235`, `scripts/golden_runner.py:688–720,877–890,982–1029,2156–2169,2236–2277`, and `docs/GOLDEN-RUNS.md:294–315,453–489`.
- **Name and telemetry matching.** Retirement matching is on exact installed names, executable command references, or workflow source paths. Generic uses of “pipeline” and exact historical telemetry filters remain valid. `scripts/lint-instructions.py:548–563` and `workflows/retro.md:20,53,117`.

## Non-Functional Requirements

- **Ownership and replay.** Test staged clean install, upgrade, and identical retry for every declared adapter in isolated home, config, and state roots. Compare file bytes, manifest ownership, and eligible project-link targets. Preserve the existing deployment safety guards.
- **Verification integrity.** Start with an observed failing contract check and use the full validator and affected standalone suites as acceptance evidence. Preserve the frozen inventory and historical rename equivalence. Extend the inventory oracle through an exact, independently reviewed retirement amendment for the intentional removals and re-pin affected source-guard evidence. Keep surviving checks and document their passing replacements when an identity changes. Where an identity or count actually decreases, capture the required owner authorization and approval reference in `approved_changes` before accepting that reduction. Independent review applies to the implementation and to passing replacements under the baseline policy. `.ai/principles/coding.md:65–79`, `.ai/adr/0029-task-011-instruction-contract-migration.md:58–85`, `.ai/adr/0040-task-029-test-suite-optimization.md:129–158,186–219`, `tests/validator-runtime-oracle.py:439–455`, `tests/fixtures/validator-runtime/README.md:3–28`, and `scripts/README.md:124–168`.
- **Isolation.** Retirement acceptance requires zero live account operations or mutations to personal installation directories. Use offline provider fixtures, staged export, and disposable upgrades. `scripts/sync.sh:64–86` and `.ai/context/runbook.md:16–31,45–54`.

## Edge Cases & Failure Modes

| Case | Expected outcome |
|---|---|
| Capability absent, unknown, or tool permission missing | Report the first failed capability in the existing order and stop before writes or dispatch. Standalone guidance is conditional on its own prerequisites. REQ-03. |
| Quick state reached through fresh Discovery or through resume that bypasses Step 1 | Use the same quick-tier routing before leaf validation or branch creation. Unanswered class-B questions keep the current decision stop. Preserve recorded evidence, the quick tier, and pending decisions. REQ-04 and REQ-05. |
| Phase incomplete, completed, malformed, or out of order | Continue from valid recorded progress. The stack's quick routing stops on contradictory markers before recommending a standalone command. Direct phase invocations use their existing guards. REQ-04 and REQ-05. |
| Managed skill removed but global directory survives | Preserve companion files and unlink the eligible project's exact managed link even if its target directory still exists. A fresh setup skips the retired name. REQ-08 through REQ-10. |
| Unowned install, changed file, foreign link, active project, or interrupted upgrade | Preserve foreign artifacts, diagnose the leftover, and let existing ownership, active-consumer and recovery safeguards determine whether sync can finish or retry. REQ-08 through REQ-10. |
| Stored logs use either legacy label, or records have already been archived | Keep original values, links, and bytes. Historical `/retro --pipeline` filtering remains meaningful. REQ-11. |
| Golden manifest mixes supported and retired selections | Reject selected live retired units. New filtered runs may plan supported units while representing unselected retired units with null arguments. Refuse updates to a historical mixed plan containing retired argv and retain it for offline review. REQ-11, REQ-12, and REQ-14. |
| Empty or unknown input, lock contention, or an unavailable provider | Use the existing input guards, deployment lock, and delivery prerequisites. This change adds no new provider operation. REQ-02 through REQ-05 and REQ-08. |

## Acceptance Criteria

| ID | Requirements | Given / When / Then |
|---|---|---|
| AC-01 | REQ-01, REQ-02 | Given an implementation checkout and a fresh staged export, when active sources, invocation references, capability tables, and all harness skill inventories are checked, then neither retired name is an Orchestrail entry or recommendation and `deliver-spec` is present with its existing signature. |
| AC-02 | REQ-02, REQ-07 | Given verified and blocked isolated delivery fixtures, when existing delivery checks run, then the eligible fixture reaches closure only after independent draft review, validated stack, verified integration, and completed Finalization. Blocked fixtures keep their current stops. Standalone stack fixtures retain the local-only default and the ready-PR endpoint with `--allow-pr`. |
| AC-03 | REQ-03 | Given each missing, absent, or unpermitted required capability, when standalone `/spec-run` is requested, then it identifies the first unusable key in the existing order, its exact declaration (`yes`, `no`, `unknown`, or `absent`), and session tool availability or permissions. It shows capability restoration or conditional standalone guidance before any write, branch, worker, or log start. |
| AC-04 | REQ-04, REQ-05 | Given equivalent fresh and resumed quick states with completed Discovery, when `/spec-run` routes them, then it preserves evidence, creates zero leaves or branches, and gives the same resolved task path. It recommends Execution or Validation as appropriate, reports already-completed Validation, and gives no phase recommendation for a blocked question or an out-of-order phase marker. |
| AC-05 | REQ-05, REQ-07 | Given legacy-created full and quick task records with valid checkpoints, when the advised standalone phase is used, then it continues its recorded first incomplete step and stops at the phase boundary, keeping completed predecessors complete. Given malformed or missing prerequisites already covered by a standalone phase guard, the same guard still stops. |
| AC-06 | REQ-06, REQ-07, REQ-15 | Given pending proposals and test or validation fixtures, when standalone and stack paths are checked, then standalone has its three explicit choices, the stack retains pending proposals, and no legacy automatic marker is emitted. The test `--batch` suppresses only duplicate display, and proposal `--batch` records without prompting or applying. The stack approves critical and important findings and defers optional ones in both relevant review flows. Failed Invariants or Off-limits stop. The context check accepts `none` and `spec-run` and rejects `pipeline` as an active orchestrator. |
| AC-07 | REQ-08 | Given an isolated prior manifest-owned install, when upgraded and synced again, then owned retired files and ownership entries are absent in both harnesses, the same retry makes no further retirement change, and supported installed skills remain available. |
| AC-08 | REQ-09, REQ-10 | Given exact retired links and foreign or repointed links, in both resolving and dangling cases, when sync refreshes an eligible project or setup runs in an eligible existing project, then only the exact retired links disappear. Fresh setup and the manual link helper create neither retired link. Foreign links and companion objects remain, with diagnostics for surviving retired-name links. A deferred project follows the existing active-task policy and succeeds on a later eligible refresh. |
| AC-09 | REQ-10 | Given modified and manifest-free legacy skill files, top-level symlink or regular-file objects, and unsafe `SKILL.md` entries, when sync runs, then those objects and any targets remain and diagnostics identify their exact paths for review or an existing unsafe-target stop. A nonempty directory with a verified managed skill loses only that skill and keeps its companion files. |
| AC-10 | REQ-06, REQ-07, REQ-11, REQ-16 | Given historical run labels and legacy task and golden evidence, when historical reporting and offline fixture checks run, then the original labels and digests compare equal and both raw labels can be filtered. Current supported producers retain logging behavior, with zero new production run starts or override events emitted by either retired command. |
| AC-11 | REQ-11, REQ-12, REQ-14 | Given historical flat and quick references, when offline checks and a matching authorized recorded-only import are run, then the projections and recorded input remain usable without invoking an adapter. Given an otherwise eligible live selection resolving to a retired entry, including a prefixed workflow name, live, dry-run, resume and retry paths return the retirement diagnostic before adapter arguments or experiment effects. |
| AC-12 | REQ-01, REQ-13 | Given the pre-change checkout and reviewed implementation, when the retirement regression and full validator are run, then the regression has observed RED on the old checkout and passes on the implementation. The pinned oracle accounts for exact retired checks, surviving checks retain their assertions, and the source guard and coverage ledger verify with required owner evidence for actual reductions and independent evidence for passing replacements. |
| AC-13 | REQ-11, REQ-14 | Given a new mixed plan filtered to a supported live unit, when it runs, then only that supported unit launches, and every retired unit has null arguments. Given an existing mixed plan with non-null retired arguments, an ordinary run reopening an initialized experiment, resume, retry, and additional import refuse with a retired-plan diagnostic and leave its plan, ledger and artifacts byte-identical and readable offline. |

## Traceability

| Requirements | Acceptance criteria |
|---|---|
| REQ-01, REQ-02 | REQ-01 maps to AC-01 and AC-12. REQ-02 maps to AC-01 and AC-02. |
| REQ-03, REQ-04, REQ-05 | REQ-03 maps to AC-03. REQ-04 maps to AC-04. REQ-05 maps to AC-04 and AC-05. |
| REQ-06, REQ-07 | REQ-06 maps to AC-06 and AC-10. REQ-07 maps to AC-02, AC-05, AC-06, and AC-10. |
| REQ-08, REQ-09, REQ-10 | REQ-08 maps to AC-07. REQ-09 maps to AC-08. REQ-10 maps to AC-08 and AC-09. |
| REQ-11, REQ-12, REQ-13, REQ-14 | REQ-11 maps to AC-10, AC-11, and AC-13. REQ-12 maps to AC-11. REQ-13 maps to AC-12. REQ-14 maps to AC-11 and AC-13. |
| REQ-15, REQ-16 | REQ-15 maps to AC-06. REQ-16 maps to AC-10. |

## Risks

| Risk | Impact | Likelihood | Mitigation |
|---|---|---|---|
| Fresh export passes while an upgraded installation retains the skill | Retired command can still be loaded | High with source-only removal | Exercise prior manifests, surviving directories, setup, and eligible refresh independently. |
| Fallback points to another blocked route or loses the saved tier | Existing tasks stall or duplicate work | High with a text substitution | Test missing capabilities and quick entry on initial progression and resume. |
| Retired log labels or tests are removed by broad token matching | Historical reporting or surviving verification loses coverage | Medium | Match exact command/path context, preserve offline inputs, and independently review each inventory change. Capture exact owner approval when the coverage policy requires it. |
| Legacy experiment selects a paid adapter or aliases delivery | Real dispatch or provider effects | Medium with an entry rename | Reject executable retired selections and preserve offline fixture purpose. |

## Assumptions

- A-01 | Missing-capability and quick fallback | Resolved: use the existing standalone phase chain with explicit calls and existing prerequisites | Source: `rules/contract-phase-control.md:8–16`, `workflows/execution.md:104–149`, and `rules/contract-delivery.md:34–54` | Reversible: yes
- A-02 | Ownership of modified and untracked copies | Resolved: remove verified managed objects, preserve local bytes and diagnose surviving paths | Source: `scripts/deploy-skills.py:633–707` | Reversible: yes
- A-03 | Legacy golden cases and plan compatibility | Resolved: retain flat and quick as offline evidence, keep new retired plan rows inert, and require a compatible experiment before continuing with supported execution or recorded import | Source: `scripts/golden_cases.py:205–235,660–712` and `scripts/golden_runner.py:688–718,883–890,2236–2266` | Reversible: yes
- A-04 | Historical rename and validator scope | Resolved: retain the historical rename equivalence and explicitly retire only obsolete assertions through a reviewed amendment and existing coverage approval rules | Source: `.ai/adr/0029-task-011-instruction-contract-migration.md:58–85`, `tests/validator-runtime-oracle.py:306–307,439–455`, and `scripts/README.md:152–168` | Reversible: yes
- A-05 | Existing roadmap references | Resolved: mark the obsolete dependency and future question in the open local-repair spec as retired through its permitted reconciliation route, preserving its standalone NEEDS WORK contract and recorded history | Source: `.ai/specs/019-local-repair-and-escalation.md:371–376,2725–2731` and `rules/contract-task-description.md:15–26` | Reversible: yes

## Decisions

N/A — the owner defined the command retirement and delivery entry point. The remaining implementation boundaries follow the cited existing contracts.

## Clarifications

### 2026-12-11 — Delivery refinement

- Confirmed the independent checks for historical evidence and active dispatch. A new mixed plan can retain retired rows with null arguments while running only the selected supported units. Existing plans with executable retired arguments remain readable offline and cannot be updated. See `scripts/golden_runner.py:688–718,988–1029`.
- Confirmed that current manual project link creation falls within the exclusion of new generated links. The managed retirement action remains limited to proven links in eligible refresh or setup. The current manual helper also links from the global Claude skill directory. See `scripts/link-skills.sh` and `docs/USAGE.md:991`.

## Open Questions

None. The owner resolved OQ-01 on 2026-12-11.

### Coverage retirement approval

On 2026-12-11 the owner explicitly confirmed removal of the 16 obsolete `contract-validator` runtime checks listed below after reviewing the exact list. The approval applies to these 16 identities and their obsolete assertions. Preserve the shared Discovery, Execution, and logging checks. Any additional actual reduction still follows the existing coverage policy.

### Approved obsolete checks

- `TDD: phase-pipeline registers pae-tests child#1`
- `TDD: phase-pipeline does not allow skipping the TDD step#1`
- `DOC: pipeline appears in docs/USAGE.md#1`
- `PIPE: phase-pipeline delegates task-directory naming to phase-discovery Step 0#1`
- `PIPE: phase-pipeline no longer computes the task directory itself#1`
- `PIPE: phase-pipeline names the multi-phase suffix it must not drop#1`
- `PIPE: the Pipeline Overrides region exists#1`
- `PIPE: pe-finalize step 5 is answered by the pipeline, not waited on#1`
- `PIPE: pv-contract's critical-failure gate is still a declared stop#1`
- `PIPE: Guard confirmations are still a declared stop#1`
- `BATCH: pipeline.md passes or receives --batch#1`
- `PIPE: pe-finalize's composite-failure stop appears in the Pipeline Overrides region#1`
- `LOG: pipeline declares its run logging#1`
- `LOG: pipeline opens the run through the helper#1`
- `LOG: pipeline names its pipeline correctly in run-start#1`
- `LOG: phase-pipeline keeps a single run across its child phases#1`

## Notes

- Workflow review targets are `workflows/{discovery,execution,execution-finalize,atomic-execution-tests,validation,validation-issues,composite-validation,validation-finalize,spec-run}.md` and `rules/{contract-phase-control,contract-phases,contract-loads,contract-run-log,contract-run-log-routing,contract-execution-control,contract-tdd-lifecycle,contract-finalization-state,protocol-autonomous-decision}.md`. The exclusive override table and automatic proposal marker originate in `workflows/pipeline.md:57–93` and `workflows/execution-finalize.md:101–119`. Shared stack proposal and Validation behavior is documented in `workflows/spec-run.md:818–837`.
- Current references include `docs/USAGE.md:119,522–538,564–579,741–749,1049–1056,1509`, `docs/PIPELINE.md:6–11,172–177,232–238`, `docs/GOLDEN-RUNS.md:75–86`, `.ai/memory/architecture.md:67,269`, and `.ai/principles/{architecture.md:56–59,domain.md:111–117}`. Keep the phase reference document and the historical audit at `docs/audits/2026-11-25-rule-migration-map.md:417–438`.
- Verification targets include the old-only TDD checks at `scripts/validate-contracts.sh:1555–1559`, workflow inventory and stop checks at `:2086–2092,2294–2363,2507–2517`, and logging/environment checks at `:2606–2617,3004–3012`. Retain tests for Discovery naming and collisions, the composite stop, TDD, and surviving telemetry producers. Review `scripts/check-lint-instructions.py:2052–2142,2202–2220`, `scripts/check-context-tiering.py:24–31,142–156`, `scripts/check-finalization-workflow.py:1696–1703`, `tests/workflow-instructions.py:37–41`, and `tests/hook-workflow-contract.sh:181–189` alongside the deployment and golden acceptance suites.
- Implementation hint. Keep one exact retirement inventory for deploy and active instruction checks. Keep the historical rename mapping as evidence or an explicitly pinned historical input. A normal rename row is a poor fit because supported targets remain callable, and the linter's ordinary mapped-old-name pattern includes the bare token. `scripts/lint-instructions.py:311–343,548–568`.
- Verification should include `bash scripts/validate-contracts.sh`, `bash scripts/measure-context.sh check --root .`, the standalone lint, deploy, context-tiering, delivery and Finalization checks, the offline golden suite, the frozen inventory oracle and source-guard checks, staged sync, and the Linux full runner where available. `.ai/context/runbook.md:10–54` and `scripts/README.md:59–85,124–165`. Capture the future deployment revision and environment separately. Keep release numbering and existing stored version stamps under the current release contract. `scripts/validate-contracts.sh:5487–5494`.

## Readiness Checklist

1. PASS — Goal states the command retirement and surviving delivery route.
2. PASS — Out of Scope bounds authority, data migrations, and benchmark execution.
3. PASS — Sixteen stable EARS requirements describe the intended behavior.
4. PASS — Thirteen criteria map to every requirement in both directions.
5. PASS — Criteria specify inspectable source, deployment, routing, history, and verification outcomes.
6. PASS — Ownership, replay, verification, and isolation have observable checks.
7. PASS — Live command, diagnostic, data, and offline compatibility contracts are described.
8. PASS — Missing tools, quick resume, bad state, local ownership, interruption, and historical input are addressed.
9. PASS — The five recorded assumptions resolve the remaining scope choices.
10. PASS — The owner resolved OQ-01 and the exact approvals are recorded.
11. PASS — Current behavior and dependency locations are referenced by file and line.
12. PASS — Command name, delivery, quick, and historical label have explicit definitions.
13. PASS — The change fits within workflow, deployment, verification, golden, and documentation work.
14. PASS — Review: 3 rounds, score 100/100, critic: sub-agent, open: none.

**Verdict: READY FOR DEVELOPMENT**
