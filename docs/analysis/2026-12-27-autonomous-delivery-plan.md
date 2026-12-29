# Autonomous delivery plan for 044 and seven queued specifications

Planning snapshot at main `8863e4f8`, 2026-12-27. No execution approval, task creation or rollout is implied. Revalidate against the integration tip after [044](../../.ai/specs/044-parallel-spec-worktrees.md). Keep 026, follow-ups and historical archive repairs outside this queue.

## Resume 044 first

The live run takes priority. At inspection, the linked worktree `orchestrail-parallel-specs` was on `feat/worktree-cleanup` at `e8f89583`. T-01 through T-09 passed review. T-10 had green tests and completed implementation, with independent validation pending. This is a snapshot, never a restart instruction.

1. Locate the physical worktree via `git worktree list --porcelain`. Check the session owner and outstanding operations, task state, plan, work orders, journal, current tip and uncommitted changes. A quiet checkout does not establish that a session ended. If another coordinator owns the run, keep it as the only writer. Use its supported handoff or wait for release while doing independent preparation. Never take over a live lock or launch a second delivery.
2. Resume the earliest incomplete gate on the existing branch. Preserve the recorded model selection, prior tests, accepted commits and review history. Skip completed rows. Reconcile pending effects before any retry. If T-10 still awaits review, start a fresh independent validator immediately.
3. Separate the official sequential run from independent read-only preparation outside it. The [orchestration rule](../../rules/contract-orchestration.md) and live task plan require T-10 → T-11 → T-12 → T-13. Do not change the graph, run concurrent official leaves or depend on the new scheduler to implement itself. Parallelize only independent planning and isolated checks allowed by the active contracts. No background worker writes production files, state, Git refs, locks or live deployments.

### Rolling assignment for 044

Give the next mandatory gate first claim on capacity. Count the parent, arbiter, current worker and all existing sessions. With four total slots and three occupied, one preparation agent takes the nearest pending row. With more verified spare slots, assign the remaining rows concurrently. With none, keep the current gate moving. Never block an eligible task waiting for optional research. Return and release each preparation slot immediately. Reassign from live state after each verdict.

| Priority and role | Work that can start from a pinned snapshot | Official handoff |
|---|---|---|
| T-10 independent validation, high | Check AC-25/26/45/48 against the actual candidate using disposable worktrees. Check archive integrity, unknown files, adopted worktrees, missing content, interrupted cleanup, retry and retained reasons. | Only the assigned validator records the verdict. No branch deletion or live cleanup in tests. |
| T-11 CodeGraph analyst, medium | Map shared session gate and per-root lock ordering. Design AC-31 fixtures for two simultaneous roots, same-root exclusion, old lock holders, timeout and ignored borrowed descriptors. | After T-10 review, the implementer proves RED, changes cache and navigation, then obtains fresh independent review. |
| T-12 deployment analyst, high | Trace every sync and staged write. Prepare AC-29/30 cases for forced sync, child failure, absent paths, linked-only tasks and refusal before the first write. Use disposable homes. | After T-11 review recheck T-10 changes to `scripts/delivery-session.py` and the live gate interface. Test exclusive deployment against new session entry. |
| T-13 contract analyst, medium | Map readers, entry points, knowledge deltas, setup, rollback, docs, 027 boundaries and AC-14/21 negative checks. Prepare an acceptance checklist for the entire spec. | After T-12 review verify the actual command surface. Start with failing contract assertions. Check forbidden stash and repository config changes. Keep accepted ADR text protected. |

Use fresh contexts and send only the relevant description, clauses, interface, path list and revision. Each analyst returns a compact test matrix, dependencies, expected failure and source references. Preparation never counts as RED, a verdict or a completed task. Exclude author reasoning from independent review. Drop stale findings on interface drift. Run unrelated checks on an immutable candidate concurrently only with separate temporary roots, homes, caches and ports, no shared mutable resources and no required sequential ordering. Serialize timing measurements and deliberate contention suites against other load.

After T-13, reconcile all acceptance cases, run required validation and independent review, repair defects with regression coverage, integrate in order through the authorized parent, then finalize separately. Preserve recovery evidence before any cleanup. Verify the source checkout and deployment gates after session release. Confirm both successful and refused isolation cases before opening portfolio concurrency. If rollout is unavailable, keep the supported sequential route and report the unmet gate.

## How to schedule work

One portfolio coordinator maintains a compact queue of spec, pinned base, predecessor receipts, resource claims, current gate, next action and blocker. It delegates through the native harness. Each eligible delivery has one orchestrator owning its task records, Git and handoffs, a persistent read-only arbiter, a fresh implementer and a separate validator. The portfolio coordinator can act as the single active delivery orchestrator when slots are scarce. Use the authorized delivery parent for integration. Only the designated integration owner may modify the base. No autonomous scheduler script.

1. While 044 is active, prioritize the rolling assignments above. Use only surplus capacity for downstream contract maps and fixture designs. No competing delivery writes. After 044 is accepted, verify deployed workflow versions, lock behavior, checkout isolation, recovery and deployment guards in disposable roots. Re-read changed contracts and refresh stale line references.
2. Check session capabilities before promising concurrency. The observed Codex version is 0.180.0-alpha.5.1, while scoped positive records target 0.179.0. Require an applicable qualified runtime or a separately authorized qualification path. A successful planning fan-out does not certify delivery. Verify spawn, messaging, Git, worktrees, concurrent workers, overrides and host access separately. Use the current sequential path where supported. Hold a required unsupported operation.
3. Schedule the longest dependency chain first. Start 021, then 045 and 046 in independent eligible sessions as capacity permits. Start 043 when another slot and its files are free. After 021 integrates, give 022 priority, then 023. Queue 027 after 045 for shared entry points. This ordering reduces conflicts. Its formal predecessors are 020 and 024. Never wait for unrelated work when an eligible separate lane fits.
4. Budget the entire role tree. This session has four total slots, including the parent. With one arbiter and one worker, reserve the remaining slot for a fresh specialist or reviewer. Release finished workers before replacement. Start concurrent deliveries only with independent supported session capacity and enough roles. Within each spec keep one execution leaf at a time until 027 is integrated and the profile is qualified. Never bootstrap either 044 or 027 using its own unshipped behavior.
5. Use one worktree per admitted specification. Declare exact read/write sets, interface versions, generated outputs, exclusive tests, Git refs and environment before admission. Unknown or overlapping writes wait. Prepare isolated fixtures in parallel when permitted. Serialize edits to shared files and regenerate from current inputs. Use one integration queue per base. Revalidate every queued candidate after the base moves. Keep the expensive Linux timing host exclusive.

## Work packages and acceptance

The linked specifications own the detailed requirements. Before implementation, Discovery must map every requirement, acceptance case, negative case and delivery-only check to an owner, files, prerequisites, test command and evidence location. Reject missing coverage or duplicate ownership. Do not estimate scope from the highest ID. Derive the actual leaves from the current tree.

### [021 • Generated references](../../.ai/specs/021-generated-reference-docs.md)

Start the public distribution chain. Compare live workflow names, adapter declarations, instruction tiers and source layout with the older examples. Freeze canonical schema, vocabulary, ordering, byte format and manifest first. Separate metadata validation, deterministic rendering, ownership and crash recovery, and adapter source splitting. One writer assembles generated outputs, sync preflight and context metering. Begin with failing disposable fixtures in `scripts/check-gen-docs.py`. Prove repeatability, drift detection, concurrent writer refusal, interruption recovery, staged exports and meter behavior. Hand the verified manifest, output paths and freshness command to 022 and 023. Regenerate after workflow changes from other lanes.

### [022 • Public installer and profiles](../../.ai/specs/022-public-installer-and-profiles.md)

Wait for 021. Inventory actual sync and setup behavior, including early deferral, validation reuse and 044's active-session checks. Freeze the plan, ownership, manifest, migration and rollback formats. Separate transactional writes, read-only hook planning, profiles and three-way upgrade decisions. One owner integrates entry points. Test fresh install, adoption, upgrade, local edits, conflicts, interrupted operations, retry and uninstall in disposable HOME and XDG roots. Run `scripts/check-install.py`, the inventory oracle and full contracts. Prove preservation of unrelated files and current safety checks. Supply versioned installation examples and profile fixtures to 023.

### [023 • Public readiness](../../.ai/specs/023-open-source-readiness.md)

Wait for verified 021 and 022. Split public documentation, contribution templates, flat example, dry-run checks, offline CI and release diagnostics. Compare claims with actual installed behavior. Run `scripts/check-public-readiness.py`, synthetic onboarding, hygiene and release checks. Rebuild generated references. After integration use a separately authorized audit-only PR for real onboarding and the pinned candidate report. Report release readiness independently. Reserve rights, license wording, history disposition, branch settings, version, tags and publication for explicit owner decisions. Never infer publication permission.

### [045 • Codex runtime requalification](../../.ai/specs/045-codex-runtime-requalification.md)

Build on 030. Verify CODEX_VERSION presence per surface. Freeze runtime identity, declaration digest, status and challenge schemas. Separate store and expiry, disposable Git probe, two-turn worker messaging evidence, and guard integration. Update spec-run, deliver-spec and instruction checks under one owner. Cover all 25 cases including absent identity, stale or malformed records, cold and warm parent/child reuse, disabled mode, dry run, abort, timeout and no premature project writes. Missing identity preserves existing checks. Do not credit concurrency, effort, worktrees or delivery-host support from this probe.

### [046 • Standalone suites](../../.ai/specs/046-standalone-suite-reliability.md)

Build on 031 and 042. Reserve native macOS and quiet Linux. Reproduce current failures and capture baseline test IDs, outcomes, inventory, skips and elapsed time before edits. Separate interpreter and negative fixtures, process teardown and portable reads, stale assertions, timing and Git maintenance isolation, and the sequential standalone runner. Discover suites from the registry. Coordinate registration, inventory amendments, coverage and source guards with 021 and 022. Preserve hook limits. Verify all 20 cases including continuation, exit codes, clean checkout, Linux coverage and full-suite time at most 900 seconds. Obtain test-specific approval for new skips. Without Linux evidence, keep closure pending and continue other eligible work.

### [043 • Reusable testing methods](../../.ai/specs/043-reusable-testing-method-skills.md)

Build on 019 and 038. Capture failing pytest and Vitest reports first. Separate parser fixtures, independent reviewer boundaries, reopening and invalidation, advisory operation, repair handoff, telemetry and resumable pilot records. Integrate hooks with corresponding workflow assertions. Validate all 37 requirements, policy-off behavior, advisory isolation and offline end-to-end behavior in both harness packages. Blind reviewers receive only permitted evidence. Hold acceptance if independence cannot be demonstrated. A live InvestAI comparison is optional and requires separate permission and budget.

### [027 • Parallel task execution](../../.ai/specs/027-parallel-execution-program.md)

Use the eight slices in the source. A projects Discovery evidence and claims. B separates admission, isolated test and validation handoffs, and journal recovery. C separates stack and history readers from checkout replay and parent receipts. D connects execution entry points. E evaluates matched offline cases against 012 and coordinates rollout. Freeze receipt interfaces between groups. Exercise collisions, lost workers, stale bases, stop propagation, interruption and replay, all seven acceptance scenarios and both entry points. Preserve original test commits, sequential legacy behavior and 044's cross-spec locks. Require prospective ADR decisions, compatible readers and dated positive and negative disposable rehearsals per profile. Keep unqualified profiles disabled. Measure quality, wall time and cost separately.

## Resource ownership

| Contested area | Admission and handoff |
|---|---|
| Workflow entry points and adapters | Apply 044 first. Serialize 045, 043 and 027 edits where paths intersect. Re-run compatibility and negative cases after each change. |
| Sync, setup, templates and exports | Sequence 021 then 022. Reconcile current deployment guards and simultaneous harness changes. Verify both staged packages. |
| Registry, oracle, pins and coverage | One writer per candidate. Recompute after the last relevant edit. Require authorized inventory amendments. Never drop a check to meet timing. |
| Generated docs, decisions and memory | Each delivery emits only its own changes. Apply through 044 at integration, rebuild references, check links and review the final diff. |
| Test hosts and release | Isolate fixture roots and ports. Serialize full timing runs. Defer deployment while sessions conflict. Preserve separate release authority. |

## Model and context policy

These are proposed routes from the session's model inventory. No measured price or speed advantage is assumed. Before dispatch use current provider selection, role quality floor, tools, context headroom, permissions and effort resolver. Respect higher minimums. Only send supported overrides. Record requested and observed values separately. When evidence is missing use qualified inheritance only if policy permits, otherwise hold that leaf and reselect.

| Role or work | Preferred model | Effort |
|---|---|---|
| Coordinator, routine planning and integration order | gpt-6.3-astra | medium |
| Arbiter, ambiguous contracts, recovery, locking, installer rollback and critical acceptance | gpt-6.3-astra | high |
| Focused implementation, parsers, fixtures and normal regression tests | gpt-6.2-sol | medium |
| Mechanical inventory, link checks and extraction after deterministic tools | gpt-6-luna | low |
| Fresh independent validator and composite reviewer | gpt-6.3-astra | medium, high for state, Git or concurrency |

Prefer deterministic commands for counting, rendering and checking. Use no agent for a simple command the authorized owner can run. Escalate only the failing leaf after classification. Reserve xhigh for unresolved cross-contract reasoning with verified support and budget. Never substitute a cheaper unqualified reviewer.

- The arbiter reads the complete current spec and governing decisions once per valid epoch. Maintain a source map keyed by revision, contract digest and owned paths. Give fresh workers no parent transcript.
- Verify the context packet's stable and contract components before use. Supply the leaf description, applicable clauses, interfaces, invariants, forbidden paths, tests and current receipts. Read write targets directly. Expand on ambiguity, missing requirements or failure. Rebuild stale packets or use the full required bootstrap. Record expansions.
- Keep unrestricted logs local. Return verdict, changed paths, revision, test outcomes, evidence paths, remaining risks and next gate in roughly 150 words when the reporting contract permits. Preserve mandatory evidence. Never expose implementation reasoning to blind reviewers.
- At a handoff persist the current revision, next action, outstanding side effects, acceptance coverage and evidence references. Resume from verified state. Do not replay an operation of unknown outcome. Track actual input, cached input, output, retries, latency and accepted leaves by role. Keep unknown costs unknown. Compare cost per accepted leaf and first-pass quality against a matched baseline before changing routes.

## Exit and recovery

Prove a relevant failing test before production changes, retain it through implementation and independent validation, and review each composite on its integrated candidate. Apply bounded repair only where enabled. Preserve failed attempts. Route ambiguous ownership, damaged evidence and unverified side effects to the applicable stop. Continue unrelated deliveries only outside the affected lock and failure scope.

Run the affected checks and required full validator on the candidate. Record exact revision, test counts, skips, failures and coverage. Reuse only verified unchanged inputs where explicitly allowed. After authorized integration, verify the base, invoke separate finalization, confirm recovery evidence, archive only eligible scope and report deployment independently. Keep blocked items visible with the exact missing evidence and resumption point. Do not infer a successful rollout from merged code.

## Orchestrator launch prompt

Copy the following block into the primary checkout session when execution is authorized.

```text
Act as the single portfolio coordinator for Orchestrail. Read docs/analysis/2026-12-27-autonomous-delivery-plan.md in the primary checkout, the current instructions and the live delivery contracts. Carry out the plan through verified closure of 044, 021, 022, 023, 027, 043, 045 and 046. Preserve other work.

Start with "Resume 044 first". Locate the existing run, verify ownership and resume its actual pending gate without restarting Discovery. Never compete with a live coordinator. Start independent preparation for every remaining 044 row that fits verified spare capacity immediately. Prioritize the active gate, fill vacancies dynamically and enforce the rolling assignment table. Preserve required dependency order, fresh validation and one writer. Use isolated concurrent verification where allowed. Never claim skipped or speculative work as accepted.

After 044, schedule 021 → 022 → 023, 045 → 027, 043 and 046 concurrently as capability, path and host claims permit. Use native subagents with the plan's model, effort, context, cost and recovery policy. Recheck every route and actual slot count. Keep the coordinator focused on dependencies, evidence and integration. Prefer short handoffs and qualified low-cost workers. Escalate difficult decisions selectively.

Resolve routine choices autonomously. Keep working across eligible lanes, repair failures and revalidate affected scope. Use the authorized delivery workflows for branches, commits, PRs, ordered merges and main synchronization. Run separate finalization, archive eligible records and verify cleanup and deployment. Honor owner-only decisions, permissions, release boundaries and required evidence. Preserve unresolved work with precise resume instructions. Do not buy services, publish releases or weaken checks to finish.

Report each specification's completion, acceptance coverage, test outcomes, PRs, revision, finalization, archive, deployment, known costs, elapsed time and any remaining blockers. Do not stop after one specification.
```
