# Specifications and execution roadmap

Review date: 2026-11-06. This index separates delivered source cleanup from planned
roadmap work. The owner authorized workflow optimization and specification reconciliation;
that request does not schedule unrelated roadmap implementation, deployment or paid
comparisons. Project artifacts use English.

Start with `/phase-discovery .ai/specs/<file>.md`; use `/discovery` after the command
migration. Completed records are historical evidence, not work to repeat. A completed
task does not authorize merging, tagging, or publication.

## Current implementation status

[Provider-aware catalog and selection](completed/041-provider-aware-model-selection.md) was integrated and verified on 2026-12-20. The workflow supports offline initialization, background refresh, provider defaults and recovery before dispatch.

**Parallel execution direction, 2026-11-25:** The owner requested automatic safe
parallel execution across the task graph in both `spec-run` and `phase-execution`,
parallel-aware Discovery, and preservation of stacked PRs via sequential materialization.
[Program specification and implementation plan](027-parallel-execution-program.md)
records this direction and its unresolved implementation blockers. Former spec 23 was
consolidated into that specification; spec 020 covers independent decomposition and has passed review.
The sequential composite branch model passed independent review. Parallel scheduling remains separate.

The delivery review (`docs/audits/2026-11-06-specification-delivery-review.md`, never
committed; its conclusions are summarized in the 2026-11-06 progress entry) covers all **23 specifications** at main revision `23bded3`: seven historically
completed foundations (00-06), one partially delivered runtime specification whose
task was closed by owner decision, and fifteen planned/backlog specifications.
Each specification now distinguishes existing foundations from its outstanding scope.
The review does not certify a fresh full suite or deployed installations.

Runtime task closure is administrative. Warning-fixture, identity-scan and source-guard
changes are integrated; concurrent acceptance execution, opt-in timing, an additional
identity-output I/O correction and comparative performance acceptance remain undelivered.
Deleted experimental branch names do not count as delivery. The dated review above remains
historical evidence. The state tool was merged and archived on 2026-11-16, as recorded in
[progress](../memory/progress.md). Current active work is listed in
[task state](../memory/state.md); the rules/workflows audit (08) was delivered, accepted and closed
on 2026-11-19, and the post-merge closure implementation below does not advance other roadmap scope.

## Test suite runtime, 2026-12-03

The owner set an iron requirement: running all tests must take at most 15 minutes of
wall-clock time. [Test suite optimization](029-test-suite-optimization.md) defines "all
tests" as an explicit test set, makes the ceiling a verifiable acceptance requirement with
a failing guard, forbids trading coverage for speed, and completes the concurrency and
timing scope that [spec 008](completed/008-test-suite-runtime.md) left undelivered. It does
not depend on spec 017 and is distinct from the pipeline parallelism of spec 027.

## Owner-scheduled post-merge closure

On 2026-11-17 the owner approved [task finalization](completed/025-task-finalization.md) as a separate development task, outside the earlier roadmap ordering. Implementation was independently validated locally on 2026-11-18 on the pinned multi-repository support dependency: full validator 725/0/2 and all 156 finalization acceptance tests passed; staged provider outputs were generated in isolation. The owner authorized integration on 2026-11-18: the dependency and all three implementation branches were merged in order into main at 75168ca; 194 fresh post-merge acceptance tests passed. Live synchronization and this task's own finalization remain separate follow-ups. It does not advance unrelated roadmap scope or authorize deployment. Current execution evidence lives in [task state](../tasks/completed/task-025-task-finalization/state.md).

The [finalization readiness follow-up](completed/028-finalization-readiness.md)
adds pre-review checks for future deliveries and recognizes existing project roadmaps.

## Nine token optimization workstreams

There are **nine feature-sized tasks: two expanded existing specs and seven new specs**.
Supporting roadmap items remain separate. Each workstream has one owning spec;
consumers reference its contract rather than redefining it.

| # | Workstream | Owning spec | Boundary and evidence |
|---|---|---|---|
| 1 | Telemetry and baseline | [006 — telemetry](completed/006-cost-and-duration-telemetry.md) | Actual usage, role/stage/attempt attribution, cache accounting, API-equivalent valuation, coverage and accepted-result cost |
| 2 | Compact context preparation | [014 — task context](completed/014-task-context-and-reuse.md) | Stable context reuse, fresh leaf views, task contracts, relevant files, load-once behavior, cache-compatible ordering |
| 3 | Shorter instructions and outputs | [013 — context tiering](completed/013-context-tiering.md) | Compact rules, on-demand reference, explicit loads, concise reports with evidence |
| 4 | Orchestrator overhead | [015 — controller overhead](completed/015-orchestrator-overhead.md) | Fewer status turns, bounded history, deterministic inspection and delta rendering; shared state stays single-writer |
| 5 | Review overhead | [017 — scoped verification](completed/017-scoped-verification.md) | Independent review, evidence reuse for unchanged inputs, finding-led repair review with impact expansion |
| 6 | Bounded tool output | [016 — tool output](completed/016-bounded-tool-output.md) | Bounded previews, full local artifacts, preserved errors and exit status, complete retrieval |
| 7 | Reasoning effort | [018 — effort policy](completed/018-reasoning-effort-policy.md) | Role/stage/complexity-based effort, capability checks, conservative fallback, measured quality |
| 8 | Local repair and escalation | [019 — repair policy](completed/019-local-repair-and-escalation.md) | Opt-in bounded repair, preserved correct code and RED evidence, independent recheck, explicit escalation |
| 9 | Economical decomposition | [020 — decomposition](completed/020-cost-aware-decomposition.md) | Coherent leaves, measured setup/review overhead, architectural boundaries, integration and AC coverage |

This is an ownership map, not a measured ranking of savings. No percentage or dollar
saving is established here. Word/byte reductions are diagnostics; token usage and
API-equivalent valuation are separate measurements.

## Delivered source cleanup — 2026-10-28

The workflow set now has clearer guards, resumable phase/checkpoint handling, explicit
parent-versus-standalone context loading, consistent model-selection scoring, protected
compression, conservative restack recovery, and source-backed spec reconciliation.
A separate token-efficiency pass removed repeated prose; instruction-contract checks
cover these interfaces. The historically cited `docs/audits/2026-10-28-workflow-clarity-and-size.md`
is absent from the current tree and is not available evidence. These are source changes, not evidence of measured token/cost
savings or deployed behavior.

That cleanup alone partially advanced 04/11/08/12/13/15 without completing them.
Cached catalog selection, conservative quality/economic filtering, compatible plan
resolution and installed workflow guidance were subsequently delivered under
[005](completed/005-model-catalog-cache.md), with 594 required checks passing and 87 focused model tests.
Full rule inventory/naming, reference tiers/load metadata, content-hash packets,
effort/repair policies and economic evaluation remain separate work. Completed 00–06
remain foundations, not work to repeat. No deployment or model-usage savings is claimed.

## Shared acceptance gates

These gates are part of each owning spec's acceptance contract. Feature implementation
can be accepted with deterministic evidence. Promotion of a cheaper default also needs
an explicitly approved comparative evaluation under spec 012.

| Gate | Required evidence |
|---|---|
| G1 — Attribution | Source/deployed versions, actual harness/model, configuration, role/stage/attempt, usage coverage, and experiment identity where applicable. Use spec 006's schema; missing counters are not zero. |
| G2 — Comparable measurement | Same initial revision, specification, acceptance criteria and task set. Report input, cached input, cache writes, output/reasoning where available, API-equivalent cost, calls, retries, wall time and coverage separately. No model-run claims from word counts or simulations. |
| G3 — Independent quality | Preserve test-first order, frozen RED evidence, contracts, git rails, owner stops, independent Validator and integration checks. Tests and reviewer verdicts are evidence, neither is absolute truth. Evaluate held-out criteria and later defects under spec 012. |
| G4 — Compatibility | Legacy artifacts remain readable. Missing optional capabilities use a documented conservative path; unsafe or ambiguous state stops before mutation. Unknown usage stays unknown. No hidden model substitution. |
| G5 — Ownership | Only the authorized writer updates shared state and git. Helpers do not spawn models, become a mandatory runtime, or bypass approval/sandbox policies. Spec 009 is scheduled as an optional, unwired tool (ADR-0021). |
| G6 — Testing | New behavior has failing deterministic fixtures before implementation and passing fixtures afterward. Markdown receives contract/reachability checks. Paid runs never start during ordinary validation, sync, or default CI jobs. |
| G7 — Rollback | Document disable/resume from the last verified checkpoint using the previous policy. Preserve task history, evidence and verified code. |
| G8 — Economics | Compare expected total cost of a correct result, including planning, tools, verification, repair and escalation. Subscription payments are actual billing; API-equivalent USD is not an invoice or quota estimate. No production cost/time cap is introduced. |

## Dependency order

Historical foundations follow ADR-0009 and completed work. The requested optimization
program adds the edges below; rows are one valid sequential order. Record changes to
accepted behavioral contracts in an ADR during implementation. This index does not
rewrite historical decisions. Files in `scripts/` are the current helpers; old bare
script names in historical context identify their earlier locations.

| Order | Spec | Prerequisites | Review disposition |
|---|---|---|---|
| Done | [001 — scrub](completed/001-sensitive-data-scrub.md) | — | Retain completed history and approved exceptions |
| Done | [002 — source of truth](completed/002-git-source-of-truth.md) | 001 | Retain license/tag deferrals; unchecked historical boxes do not reopen the task |
| Done | [003 — log vocabulary](completed/003-run-log-vocabulary-validation.md) | 002 | Retain strict grammar, non-blocking writes and read-only lint; merge status belongs to task records |
| Done | [010 — audit](completed/010-rules-workflows-audit.md) | 002 | Pinned audit delivered and accepted (`Accepted: owner 2026-11-18`); follow-ups applied, spec 011 amended; PRs #105–#125 merged; specification archived with its identity-ledger path updated |
| Done (2) | [011 — harnesses/naming](completed/011-model-only-harnesses-and-rule-naming.md) | 002, 010 | Preserve IDs; capability-based behavior and current script paths |
| Done (2a–2b) | [011 — phased delivery](completed/011-model-only-harnesses-and-rule-naming.md#phase-1--harness-infrastructure-and-inventory) | 002, 010; phase 2 after phase 1 integration | Phase 1 infrastructure and inventory integrated at `c7e986fbd79b01868efb8adc54dd1ba6ff379204` after PRs #139–#157 were merged. Phase 2 names, finalization and integrated verification merged at 2ba93324043ae5210d22354a095f07f65ee0de3c through PRs #160–#166 and #169 on 2026-11-30. Both delivery phases have passed validation and are integrated. |
| Done | [005 — catalog](completed/005-model-catalog-cache.md) | Current-invocation capabilities; wider 011 migration remains separate | Reviewed cached catalog, conservative selection and compatible plan resolution; PRs #31–#36 merged |
| Done | [004 — logging](completed/004-hook-based-logging.md) | 003; minimal harness/registry scaffold | Reviewed explicit correlation, owned hooks and exact timing; minimal hook scaffold only, wider harness migration was pending at that checkpoint |
| Done | [006 — telemetry](completed/006-cost-and-duration-telemetry.md) | 003, 004 | Reviewed offline telemetry and recovery; PRs #37–#63 merged; 619 required checks passed |
| Done | [007 — git rails](completed/007-harness-git-rails.md) | 006 (011 not required, ADR-0017) | Integrated before 08/09: #64 marked merged, #65–#75 closed after local stack integration; historical 717 required checks passed; residual risks X1–X20 retained |
| Closed; partial | [008 — validator runtime](completed/008-test-suite-runtime.md) | — | Owner closed the task after #77–#79 merged. Warning-prefix, per-file scan and bounded guard delivered; scheduling, timing and comparative targets remain unmet. No automatic resumption or passing AC claim; the remaining runtime scope continues in 029 |
| Done | [012 — regression/evaluation](completed/012-golden-run-tests.md) | 002, 011, 006, 007 | Offline regression suite, approved runner, independent evaluation, reports and calculator delivered; PRs #171–#198 merged on 2026-12-01; 318 offline tests and 739 required checks passed after integration; paid live runs remain an owner decision |
| Done | [013 — instructions/output](completed/013-context-tiering.md) | 011, 012 | Explicit loads, owned reference skills and concise reports delivered. PRs #199–#206 merged and the task archived. |
| Done | [014 — context](completed/014-task-context-and-reuse.md) | 006, 013, 012 | Integrated at `ec03eeed41613888c3905b0caa877bf8b28bf1ec` through PRs #207–#211. Stable packs, role packets and direct-source fallback are verified. |
| Done | [015 — orchestrator](completed/015-orchestrator-overhead.md) | 007, 012, 014 | Integrated at `5ed94179ede9413e4424401cfcc53ae4313664dc` through PRs #212, #214, #217, #220, #222, #223. Verified checkpoint inspection, immutable receipts and recovery. |
| Done | [016 — tool output](completed/016-bounded-tool-output.md) | 007, 012, 014 | Integrated at `1483dd9a9a1bfbc0ecdd1f1869dd388d3bb20472` through PRs #213, #215, #216, #218, #219, #221, #224. Verified bounded previews, byte-exact local artifacts and complete retrieval. The deferred optional findings were resolved on 2026-12-03 and the specification archived. |
| Done | [017 — verification](completed/017-scoped-verification.md) | 012, 014, 015, 016 | Verified receipts, independent review records, bounded repair rechecks and approval gates in PRs #264–#270 |
| Done | [018 — effort](completed/018-reasoning-effort-policy.md) | 005, 006, 012, 015, 017 | Offline resolver and protected dispatch. Integrated at 2b54c895 through PRs #430–434. Verified retarget recovery at 440246dc in PR #435. |
| Done | [019 — repair/escalation](completed/019-local-repair-and-escalation.md) | 005, 007, 012, 015, 017, 018 | Bounded sequential repair and explicit escalation integrated at 2b2754d6 through PRs #437–441. |
| Delivered | [020 — decomposition](completed/020-cost-aware-decomposition.md) | 005, 006, 012, 014, 015, 017 | New workstream 9 |
| 15 | [021 — references](021-generated-reference-docs.md) | 011, 013 | Render metadata without inlining optional context |
| 16 | [022 — installer and profiles](022-public-installer-and-profiles.md) | 002, 021, 011 | Split from 21 on 2026-11-16: installer, ownership records, neutral core and profiles |
| 17 | [023 — public readiness](023-open-source-readiness.md) | 002, 012, 021, 022 | Accurate docs; license/release remain explicit owner actions |
| Delivered | [024 — composite branch model](completed/024-composite-branch-model.md) | 011, 012, 003, 004, 006, 014, 017, 019 | Split from 23 on 2026-11-16: one branch per composite, sequential children on temporary branches |
| Delivered | [025 — task finalization](completed/025-task-finalization.md) | Multi-repository support | Implementation integrated; task archival remains separate |
| Partial | [026 — specification-driven PR review](completed/026-spec-driven-pr-review.md) | — | Offline phase delivered; historical comparison and standalone pilot remain deferred |
| Direction | [027 — parallel execution program](027-parallel-execution-program.md) | Reconcile peer contracts; resolve program blockers | Owner direction and staged plan; not an implementation-ready replacement for the dependent specs |
| Delivered | [029 — test suite optimization](029-test-suite-optimization.md) | — | Test suite optimization was integrated through PRs #230–#261. Finalization closed the task with revision-pinned retroactive composite bindings recorded by owner decision of 2026-12-15. The task record is archived; the specification record follows. |
| Delivered; optional scope deferred | [031 — macOS native host support](031-macos-native-host-support.md) | — | Delivered on 2026-12-10 through PRs #273–#287 and archived by #288: the validator, `scripts/sync.sh` and `scripts/setup-new-project.sh` run on stock macOS with Bash 5.1+, Python 3.11+, Git, `jq` and `flock`; `scripts/run-tests.sh` stays Linux-only by owner decision (D-05, ADR-0043). Five optional review findings remain deferred, so the specification stays active |
| Owner priority | [032 — finalization after stacked merges](032-finalization-after-stacked-merges.md) | 025 (delivered) | Owner decision of 2026-12-05: finalization must accept a stack merged one pull request at a time without rewriting recorded fields; blocks the closure of 029. Ready for development; not started |
| Delivered | [036 — delivery-bound acceptance evidence](completed/036-delivery-bound-acceptance-evidence.md) | 025, 032 (delivered) | Owner decision of 2026-12-15: finalization accepts recorded acceptance evidence bound to a recorded revision and never re-runs criteria; acceptance criteria are invariants or marked pinned or measured; owner-approved retroactive binding for tasks validated before the binding existed. It unblocked the closure of 029, which is now finalized. Implemented, validated and merged into main: helper provenance parsing and `--composite-revision`, owner-authorized retroactive bindings persisted in the journal list `retroactive_bindings`, and the criterion-kind check in `scripts/lint-instructions.py`; ADR-0048 is accepted. The task was finalized after its delivery merges; archival of the task record follows in the closing change |
| Delivered | [037 — persisted composite bindings](037-persisted-composite-bindings.md) | 036 (delivered) | Finalization verifies each composite binding once at `prepare`, persists it in the journal list `composite_bindings`, and later phases and re-inspection of a completed task rely on the persisted result instead of re-hashing the relocated tree |
| Delivered | [038 — risk-based testing methods](completed/038-testing-method-integration.md) | 017, 030, 036 (delivered) | Project opt-in for short and full testing in specification delivery, independent acceptance on the integration candidate, and an InvestAI pilot with a matched comparison. |
| Planned | [043 — reusable testing-method skills](043-reusable-testing-method-skills.md) | 019, 038 (delivered) | Owner decision of 2026-12-24: thin skills over the delivered testing helpers, an advisory mode outside delivery, defined reviewers, wider test-evidence support, repair wiring and quality measures. Ready for development; not started. |
| Planned | [044 — parallel specifications in separate worktrees](044-parallel-spec-worktrees.md) | 025, 030, 040 (delivered) | Approved by the owner on 2026-12-25: one worktree per specification, narrow locks instead of one lease per repository, and shared knowledge files updated at closure. It covers independent runs, which spec 027 excludes. Not started. |
| Planned | [045 — Codex runtime requalification](045-codex-runtime-requalification.md) | 030 (delivered) | Requested by the owner on 2026-12-25: a run on a Codex CLI version without a matching capability record checks the needed capabilities itself and continues instead of stopping. |
| Planned | [046 — standalone suite reliability](046-standalone-suite-reliability.md) | 031, 042 (delivered) | Requested by the owner on 2026-12-25: standalone suites that fail on macOS, stale expectations, unregistered suites and load-dependent tests. |
| Delivered | [039 — reproducible verification of completed tasks](completed/039-reproducible-completed-task-verification.md) | 036, 037 (delivered) | A tracked finalization record per completed task, written outside the archived task directory, lets the validator verify composite bindings and retroactive decisions identically in any checkout without a machine-local journal; active tasks keep re-derivation, and tasks 029 and 036 are brought into conformance only through existing evidence and a real spec-sync run. |
| Delivered | [040 — delivery recovery and abandonment](completed/040-delivery-recovery-and-abandonment.md) | 030 (delivered) | Delivery checks for unfinished work, resumes verified integrations and records owner-confirmed abandonment. Uncertain external effects still block further changes. |
| Delivered | [042 — macOS host test failures](completed/042-macos-host-test-failures.md) | 031 (delivered) | Recorded on 2026-12-18 from the pre-existing findings of the 039 review: two scoped-verification cases that the macOS host cannot build (non-UTF-8 file name, execute-only interpreter) and the finalization fixtures that break on the symbolic-link `/var` temporary root; fixtures skip with a probed host reason or use a physical temporary directory, no Linux assertion is weakened. |
| Delivered | [009 — state tool](completed/009-state-tool.md) | — | Scheduled by the owner on 2026-11-13 (ADR-0021); delivered 2026-11-16 on stacked pull requests #80–#98, merged into main the same day (ADR-0022); specification archived; optional and unwired, not a prerequisite of the nine tasks |

## Renumbering — 2026-11-25

All active and completed specification files now use unique three-digit prefixes.
The previous numbers are shown for historical lookup; requirement, audit and other
identifiers are not renumbered. Task directories were later
aligned with these specification numbers, except the journal-bound review task. Historical
Git paths remain valid only at their recorded revisions. The earlier 2026-11-16 renumbering
is recorded in ADR-0023.

| Previous number | Current number | Specification |
|---|---|---|
| 00 | 001 | [sensitive-data-scrub](completed/001-sensitive-data-scrub.md) |
| 01 | 002 | [git-source-of-truth](completed/002-git-source-of-truth.md) |
| 02 | 003 | [run-log-vocabulary-validation](completed/003-run-log-vocabulary-validation.md) |
| 03 | 004 | [hook-based-logging](completed/004-hook-based-logging.md) |
| 04 | 005 | [model-catalog-cache](completed/005-model-catalog-cache.md) |
| 05 | 006 | [cost-and-duration-telemetry](completed/006-cost-and-duration-telemetry.md) |
| 06 | 007 | [harness-git-rails](completed/007-harness-git-rails.md) |
| 06-1 | 008 | [test-suite-runtime](completed/008-test-suite-runtime.md) |
| 07 | 009 | [state-tool](completed/009-state-tool.md) |
| 08 | 010 | [rules-workflows-audit](completed/010-rules-workflows-audit.md) |
| 09 | 011 | [model-only-harnesses-and-rule-naming](completed/011-model-only-harnesses-and-rule-naming.md) |
| 10 | 012 | [golden-run-tests](completed/012-golden-run-tests.md) |
| 11 | 013 | [context-tiering](completed/013-context-tiering.md) |
| 12 | 014 | [task-context-and-reuse](completed/014-task-context-and-reuse.md) |
| 13 | 015 | [orchestrator-overhead](completed/015-orchestrator-overhead.md) |
| 14 | 016 | [bounded-tool-output](completed/016-bounded-tool-output.md) |
| 15 | 017 | [scoped-verification](completed/017-scoped-verification.md) |
| 16 | 018 | [reasoning-effort-policy](completed/018-reasoning-effort-policy.md) |
| 17 | 019 | [local-repair-and-escalation](completed/019-local-repair-and-escalation.md) |
| 18 | 020 | [cost-aware-decomposition](completed/020-cost-aware-decomposition.md) |
| 19 | 021 | [generated-reference-docs](021-generated-reference-docs.md) |
| 20 | 022 | [public-installer-and-profiles](022-public-installer-and-profiles.md) |
| 21 | 023 | [open-source-readiness](023-open-source-readiness.md) |
| 22 | 024 | [composite-branch-model](completed/024-composite-branch-model.md) |
| 24 | 025 | [task-finalization](completed/025-task-finalization.md) |
| 25 | 026 | [spec-driven-pr-review](completed/026-spec-driven-pr-review.md) |
| 26 | 027 | [parallel-execution-program](027-parallel-execution-program.md) |

## Review record and remaining decisions

The 2026-11-06 reconciliation reviewed all **23 specifications**: seven completed
records retain delivery history and owner deferrals; sixteen root-level records include
the administratively closed, partially delivered runtime scope and fifteen planned/backlog
specifications. The seven optimization specs added on 2026-10-21 remain planned; this
index is not a spec. Shared acceptance gates remain binding; metadata-only context reuse,
textual review/checkpoint rules and existing offline tests do not satisfy the future
content-hash, bounded-output, effort, repair, parallel-scheduler or evaluation interfaces.

The missing historical clarity report was not reconstructed. Broken current local links
were repaired to available canonical records. Historical pinned source links and all
requirement/acceptance identifiers were retained.

The nine workstreams cover the identified mechanisms. Cheap-first execution is still a
hypothesis. Spec 012 compares strong-first, cheap execution plus strong verification,
strong planning plus cheap execution, adaptive chains, tiered verification, and hybrids.
Strong-first remains valid where expected repair cost is higher.

Before paid comparison, the owner chooses the task set, quality tolerances, available
models, sample/repetition counts, experimental spend/time limits and stop conditions.
These limits do not become production run budgets. Unanswered experimental settings
do not block deterministic implementation or authorize paid work.

Later separate candidates: RED-set enforcement hook, secrets/PII review gate, optional
third harnesses and a documentation site. Optimization does not waive existing RED-set
protection, test-first order or independent review.

## Project task directory conventions

[Project-defined task directory names](completed/033-project-task-directory-names.md) is refined with numbered requirements and acceptance criteria covering Discovery, bug fixes, delivery and historical phase inspection; two non-blocking open questions remain recorded in the specification.

## CodeGraph project navigation

[CodeGraph project navigation](completed/034-codegraph-project-navigation.md) specifies automatic setup and graph-assisted source navigation for Claude Code and Codex.

## Retire the legacy pipeline skill

[Retire the legacy pipeline skill](completed/035-retire-pipeline-skill.md) covers removal from active workflows and managed installations while preserving standalone phases and historical evidence.
