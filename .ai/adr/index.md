# index.md — index of architectural decision records

## Purpose
Lists all ADRs for Orchestrail itself with number, title, status, and date.
ADR-0001 … 0006 are reconstructions of decisions already embedded in the rules, written
so that a contributor can find the *why* without reading every rule. ADR-0007 and 0009 record owner decisions of September 2026; ADR-0008 is provisional.

## Structure

## Records
| Number | Title | Status | Date | Link |
|--------|-------|--------|------|------|
| 0001 | The pipeline is markdown instructions with no runtime | Accepted | 2026-07-01 | [0001-task-unknown-markdown-only-no-runtime.md](0001-task-unknown-markdown-only-no-runtime.md) |
| 0002 | All pipeline state lives on disk in `.ai/` and is never committed in consumer projects | Accepted | 2026-07-01 | [0002-task-unknown-state-on-disk-untracked.md](0002-task-unknown-state-on-disk-untracked.md) |
| 0003 | Rules deploy to Claude Code and Codex as `rule-<name>` skills; essentials duplicated | Accepted (deployment targets only superseded by ADR-0029) | 2026-07-21 | [0003-task-unknown-rules-as-prefixed-skills.md](0003-task-unknown-rules-as-prefixed-skills.md) |
| 0004 | Orchestrated mode uses context-bounded roles and strictly sequential execution | Accepted | 2026-08-26 | [0004-task-unknown-sequential-orchestration-context-roles.md](0004-task-unknown-sequential-orchestration-context-roles.md) |
| 0005 | Stacked branches, two commits per subtask, no pipeline identifiers or attribution in the repository | Superseded by ADR-0057 for Git task numbers | 2026-08-26 | [0005-task-unknown-pipeline-invisible-in-repository.md](0005-task-unknown-pipeline-invisible-in-repository.md) |
| 0006 | Central cross-project run log written by a helper and read only by `/retro` | Accepted | 2026-08-26 | [0006-task-unknown-central-run-log-and-retro.md](0006-task-unknown-central-run-log-and-retro.md) |
| 0007 | This repository commits its own `.ai/` knowledge base in full | Superseded by ADR-0012 | 2026-09-16 | [0007-task-unknown-commit-ai-directory-in-this-repository.md](0007-task-unknown-commit-ai-directory-in-this-repository.md) |
| 0008 | Roadmap direction: move enforcement from prose into the harness before adding rules | Accepted | 2026-09-16 | [0008-task-unknown-enforcement-moves-to-harness.md](0008-task-unknown-enforcement-moves-to-harness.md) |
| 0009 | Roadmap decisions of September 2026 (identity, harness abstraction, naming, composites, telemetry, profiles, order) | Accepted (Decisions 5 and 7 amended by 0017; state-tool paragraph of Decision 5 superseded by 0021) | 2026-09-17 | [0009-task-unknown-roadmap-decisions-2026-09.md](0009-task-unknown-roadmap-decisions-2026-09.md) |
| 0010 | Public hygiene, complete knowledge-base preservation, and local publication | Accepted | 2026-10-19 | [0010-task-unknown-public-hygiene-and-local-publication.md](0010-task-unknown-public-hygiene-and-local-publication.md) |
| 0011 | Run-log contract validation and usable retrospective evidence | Accepted | 2026-10-21 | [0011-task-02-run-log-contract.md](0011-task-02-run-log-contract.md) |
| 0012 | Respect repository-owned knowledge tracking policy | Accepted | 2026-10-22 | [0012-task-unknown-knowledge-tracking-policy.md](0012-task-unknown-knowledge-tracking-policy.md) |
| 0013 | Explicitly correlated hooks and coverage-aware timing | Accepted | 2026-10-26 | [0013-task-03-correlated-hook-logging.md](0013-task-03-correlated-hook-logging.md) |
| 0014 | Clarify workflow execution and context ownership | Accepted | 2026-10-28 | [0014-task-unknown-workflow-contract-clarity.md](0014-task-unknown-workflow-contract-clarity.md) |
| 0015 | Optional cached catalog and conservative model resolution | Partially superseded by ADR-0051 | 2026-10-28 | [0015-task-04-cached-model-selection.md](0015-task-04-cached-model-selection.md) |
| 0016 | Additive usage telemetry | Accepted | 2026-10-30 | [0016-task-05-additive-usage-telemetry.md](0016-task-05-additive-usage-telemetry.md) |
| 0017 | Enforced git rails through a PreToolUse hook with owner-approval asks | Accepted (amended by 0058 for repositories with a production scope) | 2026-11-05 | [0017-task-06-enforced-git-rails-hook.md](0017-task-06-enforced-git-rails-hook.md) |
| 0018 | Bounded contract validator runtime with preserved expression semantics | Accepted as amended by ADR-0040 (schema-2 inventory amendment recorded by ADR-0029) | 2026-11-05 | [0018-task-06-1-bounded-validator-runtime.md](0018-task-06-1-bounded-validator-runtime.md) |
| 0019 | Independent bounded Devil's Advocate review in specification authoring | Accepted | 2026-11-13 | [0019-task-unknown-spec-draft-devils-advocate-review.md](0019-task-unknown-spec-draft-devils-advocate-review.md) |
| 0020 | Source guard timeouts are watchdogs, not budgets | Accepted | 2026-11-13 | [0020-task-unknown-source-guard-watchdog-timeouts.md](0020-task-unknown-source-guard-watchdog-timeouts.md) |
| 0021 | Schedule the state tool with a kernel-released lock, `scripts/` path and ignore rules | Accepted | 2026-11-13 | [0021-task-07-schedule-state-tool.md](0021-task-07-schedule-state-tool.md) |
| 0022 | State tool: in-block operation receipts, invariant-only checks and line-preserving writes; follow-up rulings of 2026-11-16 on in-block fences, write refusals, the lock owner report, signals and project setup | Accepted | 2026-11-13 | [0022-task-07-state-tool-receipts-and-line-preserving-writes.md](0022-task-07-state-tool-receipts-and-line-preserving-writes.md) |
| 0023 | Specification numbers follow the execution order: open specifications renumbered 08–23, history rewritten, ledger baseline moved | Accepted | 2026-11-16 | [0023-task-unknown-spec-numbers-follow-execution-order.md](0023-task-unknown-spec-numbers-follow-execution-order.md) |
| 0024 | One shared specification across several git repositories in `/spec-run`: explicit repository set, read-only helper, one stack per repository | Accepted | 2026-11-17 | [0024-task-unknown-multi-repository-spec-run.md](0024-task-unknown-multi-repository-spec-run.md) |
| 0025 | Evidence-backed post-merge task finalization | Accepted | 2026-11-17 | [0025-task-24-post-merge-finalization.md](0025-task-24-post-merge-finalization.md) |
| 0026 | Three-digit specification numbers across active and completed records | Accepted; integration pending | 2026-11-25 | [0026-task-unknown-specification-number-format.md](0026-task-unknown-specification-number-format.md) |
| 0027 | Evidence-bound knowledge relocations | Accepted | 2026-11-25 | [0027-task-011-evidence-bound-relocations.md](0027-task-011-evidence-bound-relocations.md) |
| 0028 | Harness deployment engine | Accepted | 2026-11-25 | [0028-task-011-harness-deployment-engine.md](0028-task-011-harness-deployment-engine.md) |
| 0029 | Adapter-declared deployment targets and canonical instruction names | Accepted | 2026-11-26 | [0029-task-011-instruction-contract-migration.md](0029-task-011-instruction-contract-migration.md) |
| 0030 | Preserve completed phase evidence through specification archival | Accepted | 2026-11-30 | [0030-task-011-completed-phase-spec-evidence.md](0030-task-011-completed-phase-spec-evidence.md) |
| 0031 | Share evidence checks across PR readiness and finalization | Accepted | 2026-11-30 | [0031-finalization-readiness.md](0031-finalization-readiness.md) |
| 0032 | Golden-run framework: stage modules behind one dispatcher, standalone offline suite, per-change guard re-pin, normalization errors are technically incomplete | Accepted | 2026-11-26 | [0032-task-012-golden-run-stage-modules.md](0032-task-012-golden-run-stage-modules.md) |
| 0033 | Declarative instruction loading and exact report evidence | Accepted | 2026-12-02 | [0033-task-013-instruction-loading-and-evidence.md](0033-task-013-instruction-loading-and-evidence.md) |
| 0034 | Reuse project context through verified packets | Accepted | 2026-12-03 | [0034-task-014-reusable-context-packets.md](0034-task-014-reusable-context-packets.md) |
| 0035 | Deterministic checkpoint boundaries | Accepted | 2026-12-03 | [0035-task-015-deterministic-checkpoint-boundaries.md](0035-task-015-deterministic-checkpoint-boundaries.md) |
| 0036 | Bounded tool output with full local evidence: optional capture helper, Git common-directory store, refusal of Git and logging commands, literal wrapper recognition in git rails | Accepted | 2026-12-03 | [0036-task-016-bounded-tool-output.md](0036-task-016-bounded-tool-output.md) |
| 0037 | Native no-replace filesystem operations for macOS | Accepted | 2026-12-03 | [0037-macos-host-compatibility.md](0037-macos-host-compatibility.md) |
| 0038 | Autonomous delivery authority | Accepted | 2026-12-03 | [0038-task-030-autonomous-delivery-authority.md](0038-task-030-autonomous-delivery-authority.md) |
| 0039 | Require a runtime match for scoped capability evidence | Accepted | 2026-12-04 | [0039-scoped-capability-evidence.md](0039-scoped-capability-evidence.md) |
| 0040 | All tests in one runner within a 900-second ceiling, with a committed coverage invariant | Accepted | 2026-12-04 | [0040-task-029-test-suite-optimization.md](0040-task-029-test-suite-optimization.md) |
| 0041 | Content-bound checks and independent scoped review | Accepted | 2026-12-08 | [0041-scoped-verification.md](0041-scoped-verification.md) |
| 0042 | Declare verified Claude Code worker, messaging, worktree and Git capabilities | Accepted | 2026-12-08 | [0042-claude-capability-declaration.md](0042-claude-capability-declaration.md) |
| 0043 | macOS 26 host baseline without GNU coreutils, physical temporary directory at entry, portability guard for shipped shell code, Linux-only test runner | Accepted | 2026-12-10 | [0043-task-031-macos-host-baseline.md](0043-task-031-macos-host-baseline.md) |
| 0044 | Project-defined parent task directories and source-based lookup | Accepted | 2026-12-10 | [0044-project-task-directory-names.md](0044-project-task-directory-names.md) |
| 0045 | Accept stack-merge heads in finalization and verify their leases independently in the hook (amends ADR-0025) | Accepted | 2026-12-10 | [0045-task-032-stack-merge-finalization.md](0045-task-032-stack-merge-finalization.md) |
| 0046 | Bind CodeGraph to private worktree projections | Accepted | 2026-12-11 | [0046-codegraph-source-projection.md](0046-codegraph-source-projection.md) |
| 0047 | Retire the legacy workflow entry while preserving guarded recovery and historical evidence | Accepted | 2026-12-11 | [0047-retire-legacy-pipeline-skill.md](0047-retire-legacy-pipeline-skill.md) |
| 0048 | Delivery-bound acceptance evidence: acceptance bound to the recorded revision, criterion kinds checked at creation, owner-approved retroactive binding | Accepted | 2026-12-15 | [0048-task-036-delivery-bound-acceptance-evidence.md](0048-task-036-delivery-bound-acceptance-evidence.md) |
| 0049 | Finalization record: completed tasks verify from a tracked immutable record, a deliberately weaker self-asserted trust anchor than the local journal | Accepted | 2026-12-17 | [0049-finalization-record-trust-model.md](0049-finalization-record-trust-model.md) |
| 0050 | Delivery recovery and abandonment: evidence-based recovery and a terminal, never-complete abandonment disposition on the existing record and lease, under live owner authorization | Accepted | 2026-12-19 | [0050-delivery-recovery-and-abandonment.md](0050-delivery-recovery-and-abandonment.md) |
| 0051 | Provider-aware selection and recoverable catalog refresh | Accepted | 2026-12-19 | [0051-task-041-provider-aware-selection.md](0051-task-041-provider-aware-selection.md) |
| 0052 | Risk-based testing and candidate acceptance | Accepted | 2026-12-20 | [0052-task-038-testing-methods.md](0052-task-038-testing-methods.md) |
| 0053 | Acceptance coverage in decomposition | Accepted | 2026-12-20 | [0053-decomposition-contract.md](0053-decomposition-contract.md) |
| 0054 | Sequential composite delivery | Accepted | 2026-12-21 | [0054-task-024-composite-delivery.md](0054-task-024-composite-delivery.md) |
| 0055 | Reasoning effort policy | Accepted | 2026-12-21 | [0055-task-018-effort-policy.md](0055-task-018-effort-policy.md) |
| 0056 | Bounded local repair policy | Accepted | 2026-12-23 | [0056-task-019-bounded-repair.md](0056-task-019-bounded-repair.md) |
| 0057 | Optional task numbers in Git metadata | Accepted | 2026-12-24 | [0057-task-unknown-git-task-numbers.md](0057-task-unknown-git-task-numbers.md) |
| 0058 | Production-scoped git rails | Accepted | 2026-12-24 | [0058-production-scoped-git-rails.md](0058-production-scoped-git-rails.md) |
| 0059 | Explicit items instead of shell loops | Accepted | 2026-12-25 | [0059-explicit-items-instead-of-loops.md](0059-explicit-items-instead-of-loops.md) |
| 0060 | Return correctable worker reports before stopping | Accepted | 2026-12-25 | [0060-worker-report-correction.md](0060-worker-report-correction.md) |
| 0061 | Bounded duration of the full check | Accepted | 2026-12-25 | [0061-bounded-check-duration.md](0061-bounded-check-duration.md) |
| 0062 | Parallel specifications in separate worktrees with narrow locks (would amend 0017, 0025, 0026, 0028, 0031, 0038, 0045, 0046, 0050 and 0054 on acceptance) | Provisional | 2026-12-25 | [0062-task-unknown-parallel-spec-worktrees.md](0062-task-unknown-parallel-spec-worktrees.md) |
| 0063 | Commit entries in checkpoint records | Accepted | 2026-12-25 | [0063-checkpoint-commit-entries.md](0063-checkpoint-commit-entries.md) |
| 0064 | Reuse of a passed validation in sync | Accepted | 2026-12-25 | [0064-reuse-of-a-passed-validation.md](0064-reuse-of-a-passed-validation.md) |
| 0065 | Qualify scoped Codex capabilities for the current runtime | Accepted | 2026-12-27 | [0065-runtime-requalification.md](0065-runtime-requalification.md) |
| 0066 | Reproducible references and harness instructions | Accepted | 2026-12-27 | [0066-generated-docs.md](0066-generated-docs.md) |
| 0067 | Qualify isolated leaf execution and preserve review history | Provisional | 2026-12-27 | [0067-parallel-task-execution.md](0067-parallel-task-execution.md) |
| 0068 | Share testing decisions across skills without sharing publication authority | Accepted | 2026-12-27 | [0068-testing-method-skills.md](0068-testing-method-skills.md) |
| 0069 | Recoverable installation and explicit project profiles | Accepted | 2026-12-27 | [0069-public-installation.md](0069-public-installation.md) |
| 0070 | Bounded continuous improvement | Provisional | 2026-12-29 | [0070-task-unknown-bounded-improvement.md](0070-task-unknown-bounded-improvement.md) |
| 0071 | Delivery report authority and location | Accepted | 2026-12-29 | [0071-task-050-delivery-report-authority.md](0071-task-050-delivery-report-authority.md) |
| 0072 | Obligation coverage as a separate read-only transform | Accepted | 2026-12-30 | [0072-task-051-obligation-coverage-module.md](0072-task-051-obligation-coverage-module.md) |
| 0073 | Targeted lookup with stateless continuation | Accepted | 2026-12-30 | [0073-task-052-targeted-lookup.md](0073-task-052-targeted-lookup.md) |
| 0074 | Private registry of verified finalization events | Accepted | 2026-12-30 | [0074-task-054-recoverable-finalization-events.md](0074-task-054-recoverable-finalization-events.md) |
| 0076 | Recovery records beside the existing sources and separate read-back permission | Accepted | 2026-12-30 | [0076-task-053-verified-recovery-records.md](0076-task-053-verified-recovery-records.md) |
| 0075 | Offline protocol for workflow economics | Accepted | 2026-12-30 | [0075-task-058-workflow-economics-protocol.md](0075-task-058-workflow-economics-protocol.md) |
| 0077 | Ordered records for independent retrospective review | Accepted | 2026-12-30 | [0077-task-055-independent-retrospective-review.md](0077-task-055-independent-retrospective-review.md) |
