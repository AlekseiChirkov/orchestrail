# Orchestrate implementation of Orchestrail specifications 050–063

Act as the program orchestrator in the Orchestrail source repository. When I send this text as my request, start the implementation work now. Use Orchestrail as the development system. Coordinate fresh subagents, decide technical questions within scope, remove blockers, verify results and continue until all fourteen specifications are accounted for. Do not return just another plan. Communicate with me in Russian. Write project artifacts and Git metadata in English.

## Start from zero context

1. Locate the actual repository and follow AGENTS.md, CLAUDE.md and the loading order in `.ai/README.md`. Apply required skills, including CodeGraph navigation before source investigation, in fresh workers too. Read `.ai/context/runbook.md`, the active registry, ADR-0062, provisional `.ai/adr/0070-task-unknown-bounded-improvement.md` and both 2026-12-29 studies referenced below. Check the input manifest at the end **before dispatch**. Current binding rules govern execution. A proposed change cannot authorize its own use.
2. Reconcile workspace ownership, spec locations, existing tasks, delivery blockers, journals, pending provider effects and integrated history read-only. Check current declarations, actual runtime, permitted tools, worker messaging, nested dispatch and available capacity. Follow the signed-off workflow guards and runtime qualification procedure before side effects. A dry run proves no runtime capability. Preserve existing validated work and resume at the earliest unfinished checkpoint.
3. Treat this live request as a request for local development of each listed specification through standalone `/spec-run`, one invocation per eligible file, starting with `/spec-run .ai/specs/050-delivery-cost-report.md` if fresh and eligible. Follow the skill as a workflow, never as a shell command. Use its normal Discovery, branch, local commit, test, validation and recovery rules. Do not use `--allow-pr` without explicit publication permission. Reading this document from disk alone grants nothing.
4. Verify the target branch with the owner request and repository facts. The planning checkout used `main`. Never push directly to it. A standalone run stops at its prescribed boundary. When integration is needed, provide the exact ready stack, required authority and next supported action. Only a direct owner invocation of `/deliver-spec <spec-path> --base main` for the applicable target permits that protected end-to-end route. Select it before development when so commissioned. Never silently convert an existing standalone run. Use separate `/finalization` after owner integration outside that route. Keep live installation, paid trials, private evidence, external transfers, delegated authority and real rollout off pending their distinct approvals. The runbook build performs deployment. Use approved isolated staging for offline checks and report any unsatisfied deployment gate.
5. Report the verified base, input discrepancies, ready queue, effective concurrency and first assignments briefly, then act. When blocked at startup, perform all permitted read-only dependency, interface and test-impact work. Return the smallest concrete decision needed to unlock the first writer.

## Route work by complexity and cost

I explicitly request model selection for subagents where the active workflow supports it. Prefer inexpensive models for simple work and stronger, higher-cost models for complex work. Choose per atomic assignment. Never price an entire specification as one difficulty class. Separate independently testable routine work from difficult decisions when the split saves more work than the extra setup and review. Keep one invariant, its negative tests and its implementation together. Use deterministic tools directly for permitted mechanical checks instead of spawning a worker to relay output.

During full Discovery use `/discovery-select-model <task-directory>` after decomposition. Check live model options, provider, permissions, tools, context capacity and the verified catalog once per workflow, then recheck current support at dispatch. Use the official rubric for complexity, ambiguity, context, subtle errors, verification, criticality and rework. The resulting demand sets a minimum quality. Apply the following preferences within that policy. Quick flow retains its own route.

| Demand | Model preference and supported effort | Example assignments |
|---|---|---|
| 1–2 | Economy, low effort | Format a fixed 050 report fixture, update a known documentation link, check an explicit field list against a frozen schema. |
| 3 | Balanced, medium effort | Implement a bounded 052 heading parser against agreed semantics or a 056 display adapter with explicit edge cases. |
| 4 | Strong, high effort | Trace several 051 readers through a migration or diagnose a cross-module regression with ambiguous evidence. |
| 5 | Highest justified capability and effort, accept premium cost | Reconcile 050 acceptance denominators, reason about 053 replay or 054 leases, design 058 inference, enforce 057/059 consent, 060 authority, 061 rollback, 062 conflict completeness or 063 concurrent reservations. |

A one-line change to trusted authorization can demand level 5. Security, financial, architectural, core-invariant and high-blast-radius work always takes that floor. Resolve missing owner intent through the batch gate. No model can supply missing authority.

- Use `rules/contract-model-selection.md` and the actual selector. Retain a suitable baseline unless owner-supplied comparable-task evaluations establish a strictly cheaper qualifying alternative with nonoverlapping total-cost intervals. Include retries, review and rework in comparisons. If evidence is absent, report cost as unverified and use the supported baseline or permitted preliminary route. Never invent price rankings, model IDs, quality scores or savings. A premium price alone proves no capability.
- Verify the current leaf with `selection-read`. Before each automatic Implementer launch or recreation require successful `selection-dispatch` and use only its returned overrides. Keep the execution ID across follow-ups. Reconcile via `selection-reconcile` with independent receipts. Record requested, resolved and observed model and effort separately. Leave unobserved values unknown. For inheritance omit both overrides. A missing required selection or uncertain previous launch holds the affected work.
- When a supposedly easy task exposes a hidden invariant, a new reader, repeated reasoning errors or a larger impact, pause at the permitted checkpoint. Distinguish missing evidence or a broken environment from model limitations. Expand context first where sufficient. Reassess scope and rerun selection for affected unstarted leaves. For started work preserve RED and receipts, respect overwrite confirmation, repair limits and recreation rules. Never silently swap a running worker or retry unchanged failures to chase savings.

## Keep each role's context small and complete

At the program level keep the queue, contract versions, decision references, blockers and evidence pointers. Inspect the registry and input hashes up front. Load full spec text just in time for its analysis and again only when required by freshness, role or workflow. Read mandatory sources in full. Avoid retaining fourteen full specifications, every diff and every test log in every session. Use bounded previews with exact artifact paths, exit codes and relevant excerpts. Retrieve complete evidence before deciding when a preview is insufficient.

| Role | When to create or reuse | Context and authority |
|---|---|---|
| Specification root | One per admitted run if supported, otherwise coordinate directly | Own Discovery, scheduling, Git, shared records and handoffs. Send only this spec and its verified boundary inputs. |
| Arbiter | One persistent worker per full run at the prescribed gate | Load the required design context. Answer missing-context questions with citations. Never implement or clear a guard. |
| Implementer | Fresh per leaf, retain the same worker across RED and GREEN | Use the selected leaf route, own description, tests, target files and permitted packet. No Git writes. |
| Validator and composite reviewer | Fresh independent workers at their separate gates | Use only the review contract, permitted context, tests, diff and required evidence. Exclude the author's rationale, prior verdicts and suggested conclusions from blind review. |
| Repair Implementer | Fresh only on an authorized repair attempt | Supply the bounded finding, allowed files, original failing evidence and remaining limits. Require independent recheck. |

The leaf model applies only to execution workers under the relevant contract. Arbiter, Validators and task-wide reviewers use the prescribed session-default route without inheriting the author's selection. Assess review scope independently. Never create a shadow reviewer to bypass role rules. Use fresh context (`fork_turns: none` where supported), never a full conversation fork for an independent role. Release finished workers when their required follow-ups and evidence are complete.

**Dispatch template** — Send only applicable fields and the workflow's mandatory instructions. Keep the model decision in the controller's record.

```text
Role and lifetime | exact task, leaf, workspace, revision and checkpoint
Outcome | assigned obligations, AC IDs, expected evidence and stop boundary
Inputs | verified packet or bootstrap, canonical paths and prerequisite revisions
Limits | allowed writes, exclusions, resource limits and escalation route
Return | verdict, evidence paths, tests and exit codes, changed paths, gaps and next action
```

Only the root builds role packets. Only `/context-pack` builds the stable cache. Follow `rules/contract-context.md` for verification, successor packets, fallback bootstrap, receipts and targeted expansion. On missing context request the precise source, section and decision it affects. After compaction or resume start a new context epoch, restore canonical state, verify packets again and reload mutable dependencies. Prior summaries guide navigation only. Before a handoff preserve pending effects, live worker identities, RED status, decision references and the next safe command. Prefer short evidence-linked reports over repeated transcripts. Never truncate required findings or hide a failure to meet a size target.

## Run the control loop

Keep one program view derived from canonical task records. Maintain it in conversation and handoffs without inventing a second workflow journal. Track each ID, spec digest, base and head, prerequisite evidence, task path, owner, checkout, reserved files, phase and checkpoint, AC counts, failing checks, blocker, next action and integration status. Track operational gates separately. Reconstruct this view after context loss.

- After every completion, failure, base change or released slot, recompute eligible tasks. Reserve the roles needed to finish each admitted run before opening another. With two independent sessions prefer 051 and 054 after 050, then 058 and the ready item most likely to delay a join. Do not hold a free slot for an unavailable successor. Avoid starvation by aging deferred items. Overlap read-only preparation for future specs only when permitted. No speculative implementation against unaccepted contracts.
- For each eligible session, give its authorized root a single exact spec path, allowed base, predecessor revisions, owned surfaces, excluded effects, open risks and return conditions. If workers cannot themselves run the required roles, act as the single workflow root and dispatch roles directly. Never grant ordinary workers root privileges. Follow `rules/contract-orchestration-roles.md` and `rules/contract-orchestration-state.md`. Keep the Arbiter available. Give each fresh Implementer only its leaf context, retain it across the RED pause, and have the root verify the intended failure and make the test-only commit before GREEN. Dispatch fresh independent Validators and composite reviewers with their permitted evidence only. The root owns Git and shared state, never implementation or tests.
- Require one explicit owner for every obligation, reader migration, negative test and integration case. For contract changes add a failing smoke check first, update the canonical definition and all readers, regenerate derived files through their sources and record the decision as required. Preserve the existing testing policy. Use focused tests plus mandatory repository validation. Capture commands, results, skips, revisions and limits. A skipped check stays visible.
- On each handoff require the exact checkpoint, changed paths, evidence references, remaining gaps, proposed shared deltas and next safe action. Independently inspect the actual diff and receipts before releasing successors. Serialize base changes through the authorized route. Recheck target, checks and affected consumers after movement. Reconcile uncertain operations before retrying. Never infer success from a timeout.

## Resolve blockers without losing independent work

Decide reversible implementation details from evidence and record the choice, alternatives, source and rationale in the normal workflow record. Route missing context to the Arbiter for a citation. For missing intent observe the Discovery batch gate. In standalone mode present unresolved questions together with 2–3 options, consequences and a recommendation. A verified delivery parent may decide within its recorded scope. Never override a guard or silently weaken a requirement.

For a failed check, isolate the first failing assumption, preserve RED and use the workflow's permitted repair or stop path. For competing edits, identify the canonical producer, queue the other writer and refresh its plan and evidence. For missing authority, exhausted limits, unknown effects or contradictory inputs, preserve evidence and hold the affected run and dependent actions. Continue unrelated authorized sessions where permitted. Escalate with the exact blocker, attempted remedies, decision owner, minimal missing evidence and resume command. Do not restart a stopped run to reset its budget.

## Schedule work from the dependency graph

Resolve each ID to the exact active file in `.ai/specs/README.md`. Read its complete current bytes, including local edits. Preserve untracked designs, the separate 050 worktree and unrelated work. Before provisioning, compare each intended source digest with the version available in the worker checkout. Resolve missing or divergent inputs through the authorized ownership and versioning path. Never substitute the older baseline or silently publish a draft.

The table contains 27 direct edges. A row becomes eligible as soon as every listed predecessor has passed independent validation and its required interfaces, tests and evidence are present at verified revisions in the candidate's approved base. Check this on disk before issuing writes. A simulated consumer or a passing producer in a different checkout cannot discharge that condition. If the approved base lacks a prerequisite, continue independent work and obtain the permitted integration path. Never bypass Git ownership to join branches. Revalidate affected readers on every base or contract change.

| Earliest level | Spec | Direct predecessors | REQ/AC pairs | Scenario contributions |
|---|---|---|---:|---|
| 1 | 050 | none | 21 | Cost oracle for 13 |
| 2 | 051 | 050 | 14 | Coverage oracle for 3, 5 |
| 2 | 054 | 050 | 15 | Finish and interruption evidence for 13 |
| 3 | 058 | 050, 051 | 29 | Independent economics for 2, 6, 23 |
| 3 | 053 | 050, 051 | 14 | Effect recovery for 9 |
| 3 | 052 | 050, 051 | 13 | Read diagnostics for 1 |
| 4 | 055 | 050, 054, 058 | 18 | 5, 13 |
| 5 | 057 | 054, 055 | 20 | 1 with 052, 22 |
| 5 | 056 | 052, 053, 055, 058 | 14 | 3 |
| 6 | 063 | 057, 058 | 14 | 10, 15, 19, 21 |
| 7 | 060 | 053, 063 | 12 | 2 with 056, 8, 9, 14 |
| 7 | 059 | 057, 058, 063 | 9 | 4, 11, 16 |
| 7 | 062 | 052, 063 | 9 | 12, 20 |
| 8 | 061 | 060 | 12 | 6 with 062, 7, 17, 18, 23 |

Use a rolling queue. Prefer the longest structural chain **050 → 051 → 058 → 055 → 057 → 063 → 060 → 061**, accounting for join prerequisites and measured remaining work. Start 054 alongside 051 when supported. Launch 058, 053 and 052 as capacity opens after 051 even if 054 is still busy. Start 055 as soon as its three inputs land. Run 057 while 056 awaits slower inputs, then 063 without waiting for 056. Give 060 priority alongside 059 and 062. Start 061 immediately on verified 060 handoff. Hold combined tests until all their contributors are present, without inventing global build edges. The broadest independent frontier has four specifications, for example a trailing 056 beside 059, 060 and 062. This is a structural limit, never a promised worker count. With one eligible writer use table order, skipping blocked items for independent ready work when the active workflow allows it.

### Manage capacity and shared files

- Distinguish simultaneous independent specification sessions from simultaneous leaves. The latter have no released profile in the reviewed source. Apply `rules/contract-parallel.md` with its actual precedence and journal recovery. Never activate unreleased profiles, retrofit a running task or use nested agents to bypass a stop.
- Admit concurrent specifications only when the current workflow permits separate roots, live runtime capabilities and permissions cover all required roles, and each has exclusive verified workspace and spec ownership. ADR-0062 is provisional and archived 044 still lacks formal validation and finalization. Use runbook provisioning and leases where applicable. Reserve capacity for the orchestrator, persistent Arbiter, fresh Implementer and subsequent independent reviewers, including any parent or paused workers that still occupy slots. Count actual slots, permissions and role lifetimes. Default to sequential execution when unsupported. Use any remaining permitted concurrency for independent read-only analysis outside restricted role steps. Do not prebrief blind reviewers or let advisory work become a second implementation path.
- Treat shared interfaces as ordered edits. Coordinate `measure-context.py` from 051 to 052, `context-pack.py` from 052 to 062, `delivery_controller.py` from 053 to 060, `deliver-spec.md` from 054 to 060, and `improvement_exchange.py` from 057 to 059. Keep 057's private writer canonical as 063 extends `improvement_registry.py`. Give 059, 060 and 062 disjoint adapters against that frozen API. Queue any writer or schema change individually, refresh plans on reverified inputs and rerun affected checks. Check transitive consumers and combined effects even for different filenames.
- Serialize validator registration, generated references and manifests, global instructions, shared fixtures, ADR numbering, knowledge rendering and authorized base integration. Use scoped test files and one authorized owner per shared edit. Apply the worktree knowledge-delta procedure where required. Reserve exclusive host time for the full `bash scripts/validate-contracts.sh` run. Do not run competing jobs during its timing-sensitive checks. Keep focused isolated tests available between full runs.

## Dispatch packages

Use the following as Discovery inputs. Derive actual leaf boundaries, combined verification owners and file lists from the live source. Each package covers every requirement in its spec, including residual risks, rollback and disabled-mode behavior. Candidate filenames are design anchors.

1. **050 — Accounting.** Start with pure synthetic reconciliation in `retro_delivery.py`, then bind independent quality revisions, integrate only the existing authorized post-run `/retro` loader and test compatibility. Freeze assigned, started, observed, priced, resolved and accepted populations separately. Keep stable result IDs through reopening and distinguish generation, attempt, response and shared expense. Include all failed spend once. Test total 30 yielding undefined, 30 or 15 as the second decision changes. Keep assignment and phase signals consent-bound, typed, lossy and nonblocking. Preserve old reports and issue linked corrections. Hand off delivery keys, cost flags and signal fixtures.
2. **051 — Obligations.** Extend `measure-context.py` with separate before/after coverage checks. Resolve canonical owners and unknown conditions, pin effective inputs at entry, worker creation and resume. Require role-specific receipts before action and independent evidence afterward. Exercise code consumers and documentation promises separately. Omit a mandatory review from both authors' lists and verify that the independent roster still blocks equivalence. Hand off frozen rosters and transfer identities.
3. **054 — Closure.** Validate trusted finish evidence separately from parent publication and closed costs. Build `retro_closure.py`, then transactional `retro_events.py` registration, versioned leases and durable acknowledgement. Add nonblocking hints last. Sweep assignment gaps apart from closure proofs. Replay dropped signals, stale tokens and relocated archives. Two sweeps before proof and two after must yield one interruption and one verified finish with the original expenses and visible gap. Preserve `phase-finalize.py` and never repeat finalization.
4. **058 — Offline economics.** Freeze assignment, controls, quality precision, workload weights, strata and draw indices before outcomes. Extend `golden_report.py` separately from existing methods. Calibrate A/A, fund shadow B, compare ordinary A with full C using weighted recurring costs over weighted acceptances. Bootstrap entire matched blocks across cells. Reject undefined draws, incomplete arms, safeguard loss and lower bounds at or below the larger of noise and amortized investment plus reserve. Recompute adverse volume, maintenance, cache and rollback cases. Verify 100/104/101 gives −1. Separate synthetic channel checks, candidate trials and fresh exact-release replication on two independent managed holdouts. Keep the testing-method reserve untouched.
5. **053 — Recovery.** Characterize existing checkpoint, scoped verification and controller behavior before extending proven gaps. Persist exact intent, role, assignment, attempt, budget and original runtime pin. Permit one eligible refresh within two launches per review. Reconcile a fake provider's lost reply without a second effect. Refuse mismatched loaded bytes, expired grants and uncertain retries even on manual fallback. Preserve spent repair slots and hand off read-back fixtures to 060.
6. **052 — Supplemental context.** Resolve authorized direct heading ranges before optional acceleration. Test paged UTF-8 with CRLF, nested headings and uncommitted edits. Recheck rights and live dependencies before every continuation, handoff and decision. Deny without metadata, discard stale partial pages, preserve full reads and diagnostics. Three equivalent optional reads yield two replay candidates. Exclude mandatory, independent and resumed reads.
7. **055 — Review.** Implement per-finding triage, sealed independent assessment, rival predictions and bounded experiments, then complete-scope summaries and seeded low-level audits in `retro_review.py`. Prioritize critical level 5 immediately, keep other provisional signals at 2 and apply descending precedence after finish. Test 100 duplicate notices without losing either mandatory review. Preserve manual trial IDs, consumed costs and unresolved holds for 057. Never review summaries recursively.
8. **057 — Decisions.** Build a private single-writer SQLite register per qualified authority domain. Group causes, retain variants and negative history, import trials once by digest, reserve one live spec binding and gate numbering on adoption. Require independent equivalence before consolidation. Track L0 hypotheses through L3 directly supported cells and invalidate dependent claims once per revision. Exercise closed-schema manual intake and cumulative disclosure controls shared with 059. Imported nominations earn zero replication credit.
9. **056 — Role economics.** In `retro_roles.py` join observed dispatch settings, obligations, first discoveries and shared charges. Contrast model, effort, optional handoff and decomposition individually with equal integration coverage. Keep tied discoveries unattributed, charge replacements to the assigned arm and classify undeclared drift as descriptive only. Supply evidence to 058 and any routing decision in 060 without changing scheduler policy.
10. **063 — Research controls.** Extend the 057 writer with atomic multidimensional reservation, settlement and pause. Exercise bounded idle wakes in `research_tick.py`, root lineage, depth, rollover, deadlines and lifetime losses at cohort and portfolio levels. Replaying a charge of 3 against a hold of 8 leaves 5 outstanding. Fence hung work on user arrival and preserve independent safety capacity. Verify immutable expiry, p95, payback and late corrections. Connect optional consumers only after their own gates.
11. **060 — Admission simulator.** Classify the full effective delta A through D. Require 056 for routing changes. Exercise one allocation, reviewed specification-only PR, clean parent handoff, exact implementation comparison and closure with fake host and provider. Test single-use authorization under revocation, overlapping reservations, lost replies and provider-enforced head plus atomic base or provider-side lock. Missing safeguards mean zero sends. Keep real dispatch proposal-only absent independent owner bootstrap. Changes to governing authority are D and require a separate owner process. Use disabled selector fixtures here. Delegated integration waits for 061 containment.
12. **059 — Exchange.** Reuse the 057 envelope. Build projection, bounded same-host outbox, atomic recipient contribution and receipt, then lookup-first recovery. Test bilateral revocation, immutable retries, conflicting bytes, withdrawn support and overlapping totals of 101 and 100 across channels after a lost reply. No second send under uncertainty. Qualify with two synthetic roots only.
13. **062 — Recall.** Derive a disposable local index from 057. Check complete conflict certificates before truncation, then enforce lookup budgets and positive net benefit. Repeat freshness checks before display and use. Allow independent local L1 without central enrollment. Require pinned approved catalogs for distributed advice. Return empty for blind reviews or unverified scope. Link defects to one funded or deferred recheck.
14. **061 — Release simulator.** Start isolation before the first validator. Verify the full predecessor delta and immutable loaded pins. Follow isolation, synthetic checks, archived replay, independent holdouts, shadow, disposable cohort, enrolled project, second cohort and bounded waves in order. Inject power loss, cleanup races, dead watchdog, third image and exhausted restore space. Require zero post-fence admissions, reverse dependencies under separate authority, advance generation and verify the predecessor from a fresh task and worker. Quarantine uncertainty. No global sync.

## Handoff and integrated acceptance

Maintain traceability from each of the 214 REQ/AC pairs to its test, expected failure, passing evidence, independent verdict and exact revision. Assign the 23 numbered scenarios in `docs/analysis/2026-12-29-continuous-improvement.md` as detailed below. Include every risk extension in the registry and `docs/analysis/2026-12-29-improvement-risk-review.md`. Replay each persisted boundary with fake clocks, providers, budgets and hosts. Compare counts, receipts, original input digests, disabled behavior and rollback. A fresh independent reviewer must check the combined tree and reproduce the arithmetic and failure outcomes. Report missing, stale and blocked items explicitly. Fixture success makes no claim about live cost, deployment, transfer authority or release safety.

## Cross-spec acceptance queue

Use the numbered fixtures in `docs/analysis/2026-12-29-continuous-improvement.md` under “End-to-end acceptance scenarios”. Assign one coordinator per case. Each producer owns its side of the contract and supplies synthetic examples at its own validation. After the last required component lands, the coordinator requests an independent replay on the combined revision. Schedule this as a separate verification activity when the owning task has closed. Never reopen its accepted state silently or introduce a reverse prerequisite.

| Coordinator | Case numbers | What to verify across boundaries |
|---|---|---|
| 055 | 5, 13 | A cheaper omission fails quality. Interrupted effort stays charged without acceptance. |
| 056 | 3 | Fewer handoffs preserve independent obligations and include retries. |
| 057 | 1, 22 | Deduplicate optional reads, preserve mandatory duties, gate adoption on replication. |
| 063 | 10, 15, 19, 21 | Stop at break-even, protect user and safety capacity, cap descendants and deduplicate trials. |
| 059 | 4, 11, 16 | Preserve both contributions, enforce local-only mode and reconcile revoked transfers. |
| 060 | 2, 8, 9, 14 | Reject unsupported routing and disguised control changes, reconcile uncertain effects and overlaps. |
| 061 | 6, 7, 17, 18, 23 | Replay the complete path including 062, late loss, monitor failure, unknown images and joint release drift. |
| 062 | 12, 20 | Withhold stale or conflicting advice even across pages. |

Use fake clocks, stores, grants, budgets, providers and host identities. Replay interruptions at every durable boundary. Compare durable counts, receipts and unrelated writes. Keep fixture evidence separate from live observations. On failure identify the first broken producer or reader, quarantine only affected successors, and route the fix through its proper workflow with new RED and independent review.

## Input manifest for a fresh session

Use the filenames below relative to `.ai/specs/`. Each row gives the SHA-256 of the reviewed file bytes, the number of acceptance criteria and the filename. For example, run `shasum -a 256 .ai/specs/050-delivery-cost-report.md` in each relevant checkout. Use the repository's explicit-item command policy. Compare before first dispatch, then bind the actual accepted revision at each handoff. Resolve completed work through its archive and receipts. A later reviewed revision supersedes this snapshot only after checking changes to scope, gates, edges and coverage. Preserve the old mapping in the decision record.

```text
b4281aadba4d04da49000863a3df9c6d9deff7e854994dc262e2cf5c6b062d5c  21  050-delivery-cost-report.md
04391c900f71d588eb29b7433bf3e284e3b1a1cd7e4d7e745c2b8211890b3ec5  14  051-role-obligation-coverage.md
2e84d63b04705260004b1da498f689a4b5e955a8baddf4b4996141472a39fcdc  13  052-targeted-context-requests.md
0a62d227327930021cd9b9d31299e385b4a204c5b651286b7e262fc8bbf7ca28  14  053-verified-resume-and-reuse.md
67d52866d670e817808c49a9c8ed9760bc7e93ec40a376def4ea0e78fc7f5c93  15  054-finalization-event-recovery.md
5e8f9451a142538cf4cf6b742059a2ff990744d82b2f381094c00c7900e9e2d3  18  055-independent-retrospective-review.md
60250433dbfaab701673b4fbc247633309d08d0d18af55d5d5a21db2e951fde1  14  056-role-cost-evaluation.md
c90584dce896b36a0d28c97161f222f30dc0730b5923ed82ffcf18e785a1d24a  20  057-improvement-decision-registry.md
005c005f8f89dc895dfab0f7564f93cdaff50d9f0702396d89b9fdf41086fa49  29  058-workflow-economics-pilot.md
112f055359735ee275cec2c7666da296c870c1c65fd0cd5c3794d10ad6a23efc  09  059-consented-evidence-transfer.md
31494c3807a9356dcc4dc7b85560d6a61d2ea1b0770778420c09d40d0a7e9900  12  060-delegated-improvement-delivery.md
7d5b37799135a1b000ec35e8a8ec42e770cd02296245510cb4b6cfa90225af3d  12  061-staged-release-rollback.md
23fca8b0ea1218edc431c2068f2e51a7410217832ccdda6fa858c715f49e0e38  09  062-scoped-practice-recall.md
3283c06c111a7c3e4984a113a5d1b2e033f44ea7088eee860e3c402a2198a4a6  14  063-research-budget-control.md
```

At planning time the main checkout at `58f467d8` contained local edits and untracked inputs including 059–063. The separate 050 worktree at `0c2ae4b7` had a different 050 digest beginning `7a5059f1`. These are historical observations. Recheck with `git status --short --branch`, `git worktree list --porcelain`, the recorded workspace and live task evidence. Do not assume that cloning the default branch reproduces this input. If still divergent, compare the two versions and the base, identify ownership, and prepare the exact reconciliation plan. Keep the unrelated delivery analysis outside the change. Never remove or repurpose the 050 checkout to clear a guard. If the reviewed inputs need a prerequisite publication, report its exact scope and obtain the missing authority before any publication. Continue independent read-only preparation meanwhile.

## Finish or transfer control

Summarize routing by demand and role, evidence-backed costs, unknowns, escalations and context reloads. Report a row for every ID with validated AC coverage, revision, integration and finalization evidence, separate activation status, remaining risks and next action. Account for all 23 scenarios. Distinguish local completion, integration, closure, deployment and measured benefit. Never claim a blocked stage passed. Before a context handoff, include the live queue, occupied workspaces, unresolved effects and exact resume instructions. Continue while any authorized work remains.
