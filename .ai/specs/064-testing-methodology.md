# 064 — Adopt testing methodology 1.0

## Source

[Testing with AI Agents — Methodology 1.0](../../docs/testing-methodology.md), release candidate dated 2026-12-29, sections 1–10, SHA-256 `2b421e1f3dd152b3f73c04c4293ec25965b9d6fa76b8a835dc1d807d8fd2ba25`. Local untracked input at drafting. Preserve this identity when reviewing distribution rights. A checkout lacking the file needs the verified source before implementation. No owner research access is needed.

English translation of the owner's Russian brief, 2026-12-29. Specify one staged adoption across Orchestrail, Claude Code, Codex and consumer projects. Preserve mandatory guarantees, independent decisions, test-first controls and the full-suite ceiling. Measure the whole accepted lifecycle. Limit this change to a specification and required indexing. Do not implement, deploy, deliver or publish.

## Context & Problem

Baseline `main` at `b8876d78785048524cb23d75e8a9cb5628f409aa`. The existing [v1 protocol](../../docs/testing-methods-v1.md) governs selected testing work. Its version names a protocol, not this candidate. A successful case report alone cannot show that an assertion observes the right actor, that two concurrent edits retain the last check, or that every mandatory job ran. The traceability table identifies today's controls and their limits. All additions below are proposed.

At preflight there were 23 local changes. Modified files were the ADR and specification indexes, specs 050–058 and the docs index. Untracked files were ADR 0070, specs 059–063, four analyses and the candidate. The separate 050 worktree was clean at `0c2ae4b7`, an ancestor of main containing design criteria. All visible branch tips were reachable from main. The GitHub open PR search returned no results. The archive held 001–049, active designs and reservations reached 063 and the standalone allocator reserved 064 (ADR-0026, `scripts/delivery_numbers.py:284–302`). This snapshot cannot cover hidden refs, other clones or later pushes. Recheck before integration.

## Goal

Enable each project to protect required observable behavior at the lowest justified total cost of authoring, review, execution, diagnosis and maintenance, with evidence that survives handoff and integration and an owner-controlled way to reverse adoption.

## Scope

Extend existing planning, TDD, review, repair, acceptance, installation and pilot paths. Include the repository's own checks, new project templates, upgrades, standalone advice and opted-in delivery. Use the same obligations for manual coordination and supported automation.

## Out of Scope

No automatic deletion, release, policy enrollment, mandatory index, new service, general workflow scheduler, prescribed model, paid call, live fault injection, mandatory access to private studies, blanket suite audit on each edit or retroactive certification. No test-count or reduction quota. No changes to product requirements by inference from current behavior.

## Actors & Roles

The rules owner names boundary owners and decides rollout and acceptable risk. The coordinator verifies scope, permissions, identities, versions and completeness and may author routine work. The author identifies gaps and edits tests. The auditor measures and proposes only. A qualified critic with separate history, working copy and conclusion sees primary sources and baseline first, records obligations before author rationale, controls hidden cases and reviews the exact patch. Authors, Implementers and auditors cannot approve their own work. Preserve independent code Validation, calibration seals and the separate inventory/candidate reviewer excluded from all leaf roles. A human resolves contract conflicts and supplies additional required authority. No participant can waive missing evidence.

## Terminology

A guarantee is an independently violable property. A scenario combines conditions and action. A case is one parameterized execution, an assertion one observation. A function or loop can contain many cases. A detection is an intended assertion failure caused by a demonstrated contract defect. A valid variant implements the same contract differently. A holdout contains previously unseen defects unavailable for tuning. Acceptance here concerns testing work only. Brief, Standard and Extended denote review depth. Quick/full denotes workflow routing. Short/full denotes v1 method selection.

## Requirements

- **REQ-01** Before adoption THE SYSTEM SHALL freeze the owner-approved component baseline and profile defined below.
- **REQ-02** WHEN an adapter is installed THE SYSTEM SHALL expose the verified section 1 checklist and resolvable guide and profile locations to its project entry point.
- **REQ-03** WHEN managed content changes THE SYSTEM SHALL reconcile it through the ownership and rollback rules below.
- **REQ-04** IF guide integrity, distribution authority or a required profile value is missing THE SYSTEM SHALL hold the affected use at the corresponding boundary.
- **REQ-05** WHEN scope is assessed or changes THE SYSTEM SHALL apply the strictest applicable depth and existing project gates.
- **REQ-06** WHEN Extended or an existing independent trigger applies THE SYSTEM SHALL require sealed independent obligation review before new test authoring.
- **REQ-07** WHEN selecting protection THE SYSTEM SHALL record the smallest justified decision against executable assertions for every affected guarantee.
- **REQ-08** WHEN designing a case THE SYSTEM SHALL distinguish the target defect from valid behavior at the contracted observation boundary.
- **REQ-09** WHEN a change enters execution THE SYSTEM SHALL enforce the applicable before/after sequence below.
- **REQ-10** WHEN a run closes THE SYSTEM SHALL reconcile the frozen job and case inventory against all attempts and native results.
- **REQ-11** WHEN judging evidence THE SYSTEM SHALL derive testing acceptance from both independent dimensions and required approvals.
- **REQ-12** WHEN conclusions disagree THE SYSTEM SHALL route the dispute according to the missing-fact and direct-conflict procedure.
- **REQ-13** WHEN protection could weaken THE SYSTEM SHALL require the complete reduction procedure before applying any proposal.
- **REQ-14** WHEN a contract changes THE SYSTEM SHALL verify the adapted unreduced baseline before comparing optimizations.
- **REQ-15** WHEN comparing suites THE SYSTEM SHALL reject loss of any applicable detection or guarantee under the comparison predicate.
- **REQ-16** IF reviewer independence or holdout secrecy cannot be established THE SYSTEM SHALL retain the original suite pending a qualified trial.
- **REQ-17** WHEN a material input changes THE SYSTEM SHALL invalidate and repeat the affected decisions through final combined confirmation.
- **REQ-18** WHEN work is interrupted or transferred THE SYSTEM SHALL reconcile durable records before continuing under current authority.
- **REQ-19** WHEN a fix changes tests or product THE SYSTEM SHALL reopen the affected work through the existing repair route.
- **REQ-20** WHEN verification spans consumers THE SYSTEM SHALL cover the applicable compatibility and failure paths in the profile.
- **REQ-21** WHEN a pilot begins THE SYSTEM SHALL freeze the comparison protocol before disclosing evaluation inputs.
- **REQ-22** WHEN reporting results THE SYSTEM SHALL separate protection, case volume, latency and cost under the measurement rules.
- **REQ-23** WHEN evaluating adoption THE SYSTEM SHALL require an observational lifecycle pilot with unchanged release permissions.
- **REQ-24** WHEN expanding adoption THE SYSTEM SHALL limit activation to owner-approved components meeting the entry conditions.
- **REQ-25** IF protection regresses THE SYSTEM SHALL execute the stop, restore and independent recovery procedure.
- **REQ-26** WHEN evaluating Orchestrail itself THE SYSTEM SHALL retain the qualifying full-run and coverage contract of 029.

## Data Model

Extend the existing plan, evidence, review, candidate and pilot records by versioned references. The following are proposed logical fields. Keep the existing writer, lease, private evidence storage, report grammar and immutable history. No parallel registry. Where an existing schema is closed, add a versioned optional reference in its next reader-compatible format before enabling its writer. Use a verified link instead of transcribing data.

| Record | Required contents and identity |
|---|---|
| Profile and baseline | Descriptive Markdown, no new parser. Version, rules and boundary owners, component and consumers, versioned sources, guarantee IDs and links, critical effects, supported versions and dependencies, isolated setup, safe data, cleanup, collection, targeted, affected and full commands, mandatory jobs by stage and criterion, retry limits and owner, independent access, constraints, retention, permissions and rollback. Record representative group, revision, case inventory, durations, stability window, denominator, failures and source. A new project starts with its first contract and reproducible check. |
| Brief decision | Task, scope, revision, mode, outcome, possible defect, assertion or gap, decision and rationale, command, integer exit, executed IDs and link, technical and procedural results, acceptance, risk, unknown, owner and next action. A few lines suffice with verified references. |
| Guarantee map | Stable ID scoped to contract version, source, condition, action, expected observation, location, time, subject, prohibited effect and detector where relevant, defect ID, valid variant, test level and rationale, exact case and assertion, result. Add retained/changed/retired disposition, authority and versions for change. |
| Evidence binding | Repository and compatible revision set, task/leaf, generation, decision digest, baseline, test snapshot, final revision, exact patch including path, mode and bytes or deletion, hashes of guide, policy, profile, contract, case manifest, fixtures, dependencies, environment and effective filters. Use full Git IDs and SHA-256 of retained exact input manifests. Include runner, working directory, ordered arguments, resources, seed and runtime. |
| Attempt | Binding, stage, job, shard, invocation and attempt IDs, expected and actual parameterized IDs, collection status, skips and reasons, expected failures, retries, start/end, exit, failure cause, native report and full log references with digests. Preserve first and last outcomes. Each required job needs terminal evidence. |
| Review and transfer | Binding, role, verified actor, qualification, access separation, date, dimension values, all causes, obligation, evidence, approvals, remaining gap, next permitted action, owner, rollback. For reduction add removed-to-retained map, matrices, lost/new IDs, timings and dispersion, holdout custodian and restricted evidence reference. |
| Trial | Protocol version, task family, arm, pair and order, cost units and sources, raw measurements, missing values, exclusions, failures, disputes, decision and recovery history. Keep private records under profile retention. |

Require nonempty strings for identifiers, ordered lists for arguments, sets for distinct obligations, explicit units and nonnegative measured durations. Use unknown with reason for unavailable measurements. Missing mandatory facts never imply pass. A hash without retrievable authorized evidence is insufficient. Old records retain their actual semantics and absent fields remain unknown. Never backfill a successful run.

## Contracts & Interfaces

### Delivery and authority

Use [the candidate](../../docs/testing-methodology.md) as the single versioned methodology source. Keep the existing v1 guide as the transport and authority protocol, referencing that source. Derive the checklist verbatim from section 1 and the profile skeleton from section 8. Bind version, reviewed distributable digest and derivation to installation and activation. Record rationale, examples, affected scopes and reversal for each version. Before any public export the owner must clear redistribution and every private link, including the owner appendix. Without clearance, block export of those bytes. A reviewed public rendering may omit the optional private appendix with recorded provenance and its own digest. Check staged contents, references and manifests for leakage. Never require those links at runtime.

Proposed managed location under each adapter's skill root is `test-method-select/references/testing-methodology.md`. Extend installation ownership to the resource. Generate a managed checklist block and absolute installed guide pointer for each applicable adapter entry, with the profile relative to the physical project root at `.ai/context/testing-profile.md`. Include the checklist for enrolled work through the existing conditional load, with a discoverable entry pointer for explicit advice. Preserve off-mode behavior. Resolve from the installed entry in a fresh session outside the source checkout. Verify the helper source separately. Do not trust a same-named file from the consumer. An unreachable helper or mismatched guide holds enabled work, reports expected version, owner and repair path and cannot silently select off. Ordinary disabled work continues unchanged.

For this repository use its own runbook and a reviewed local profile. For new consumers propose `templates/.ai/context/testing-profile.md` and links from the setup-generated Claude instructions and `templates/AGENTS.md`. Keep executable tests in place. For existing consumers preview an explicit managed update, preserve local rules and selected stack profiles and request adoption before replacing foreign bytes. Use the shared profile plus stricter owner-maintained component additions. Conflicts go to the owner. Without write access attach a versioned profile to the change description for authorized review. It grants no enrollment. Unfilled placeholders are gaps. Verify commands in a clean environment before use.

Compare recorded, installed and incoming bytes. An unchanged second update produces no duplicate blocks or content drift. On interruption reconcile staged images under the installer lock. A third image requires review. Restore the previous verified managed generation and original local content on rollback, including profile links, then recheck resolution. Keep activation separate from installation. Propose an optional versioned component approval in the existing verified base policy, parsed only by upgraded readers. Keep legacy off and v1 declarations valid and reject unknown or conflicting declarations. Bind methodology and profile digests to that approval. Consumer-local profile bytes cannot authorize themselves. Require owner reconciliation on drift and fresh evidence on adoption. Observational trials use explicit advisory/pilot records only.

Proposed wire format for upgraded readers: add one optional `methodology-approval: <relative-path>` field to the tracked v1 declaration. Keep `method.policy` equal to `v1`. Reject it under off. Legacy readers reject extra keys (`scripts/testing_policy.py:67–73`), so verify reader upgrades before opt-in. Resolve a single regular UTF-8 JSON file from the same base tree, with `version` equal to `1.0-candidate` and `components` a nonempty array of rows with string fields `prefix`, `owner`, `guide_sha256`, `profile_sha256`, `approval_ref`, `rollback_ref`. Use normalized project-relative paths, no traversal or links, lowercase SHA-256 and independently verified owner evidence. Reject duplicate keys, overlapping prefixes, unknown versions or invalid bindings. Match whole path components across old and new names and affected consumers. In mixed changes apply the approved obligations to matching components and their shared effects, retain existing gates elsewhere and require all results. Hold uncertain scope for boundary-owner resolution. Keep profile content descriptive and bind the shared profile and all applicable additions by digest of their sorted path and content-hash manifest.

For approved work extend existing `testing-method` plans, `testing-evidence` observations and reviews and `testing-candidate` reviews with a proposed `methodology` object. Require `version` (approved string), `binding` (SHA-256 of the input manifest), `record` (private immutable reference) and `record_sha256` together. Verify bytes, scope and generation before success. Retain existing evidence and plan digests. Use the same reference for advisory records without publication rights. No new command is required.

### Depth, analysis and writing

Before planning record baseline, dirty paths, permissions, supported versions, acceptance criteria, applicable instructions, outcomes, known defects and run history. Trace changed behavior through real consumers, shared inputs, setup, configuration, migrations, background work and errors. Search both names after renaming. Confirm dynamic registration by execution. Distinguish facts, assumptions and unknowns. Resolve disputed expectations from version history with the contract owner. Keep unrelated work moving. Record measured frequency with window, denominator and source or mark unknown. Give optional deferrals a reason and reconsideration trigger. Rare critical consequences remain required.

| Minimum depth | Routing and evidence |
|---|---|
| Brief | Local reversible unambiguous expectation. Quick only when all existing quick conditions hold. Otherwise use full workflow with brief evidence if short method permits. |
| Standard | Interaction, real boundary or interpretation. Use a map and interaction checks. Preserve full routing wherever required. Add detail on Quick only within its gate, otherwise promote before proceeding. |
| Extended | Critical harm, material uncertainty or hard-to-assess completeness. Require full workflow, full v1 method for outstanding triggers, independent pre-test omissions review, isolated healthy, faulty and valid runs and independent result review. Preserve stronger calibration on any method. |

Quick requires at most three files including tests, no new invariant, no shipped pipeline behavior change and no schema change or migration. Keep its inline contract and test-first step. Select v1 from the existing trigger union. Material uncertainty requires the unresolved trigger until independent resolution. Where completeness is difficult without any outstanding trigger or critical guarantee, retain v1 short and overlay every Extended check including isolated observations for uncertain properties. Never fabricate a critical guarantee to meet `scripts/testing_methods.py:121`. Hold a required full plan lacking support.

Reassess on every new boundary, significant unknown or scope change. Stop affected authoring, amend and reseal before resuming. Never downgrade an existing trigger. Apply reduction rules in every mode. Start with links and task constraints, read primary sources for high stakes, load applicable sections on demand and send only the missing context. Use qualified reviewers from the outset where omission is expensive. Choose resources by verified comparable results, error cost and ease of checking. Price never lowers the evidence bar.

Search by interface, consumer and outcome, read setup and assertions and verify collection and execution. Choose unchanged when adequate, extend the same action and outcome if diagnosis stays clear, or add a distinct case naming what would otherwise escape. Leave uncertain work open. Zero additions still requires applicable TDD and mandatory runs. Never use `none` just because a test exists. Preserve level order, justification for genuine inapplicability and any required manual evidence.

Select representatives by equivalence class, exact and nearest different boundary, justified precision and interacting parameters. Exhaust combinations only for distinct obligations. Test shared logic once while retaining unique boundary effects. Prefer the lowest reliable level, actual serialization, relevant transaction engine and isolation, both service ends and a wiring path. Do not stub the boundary being tested. Use approved simulators for costly or irreversible calls with separate compatibility evidence and explicit gaps. Derive expectations independently of the function and changing output. Use isolated state, controlled clocks and seeds, bounded asynchronous waits with diagnostics, no real network or delays in unit checks. Predeclare samples, retries and uncertainty for probabilistic properties. Test disputed assertions against a distinguishing defect in every mode.

| Work | Required before and after |
|---|---|
| Defect | Reproduce the original cause with an adequate existing or new assertion. Verify the fix, adjacent cases and regressions. |
| Feature | Observe each new check fail for the intended missing behavior before implementation, then pass intact. |
| Refactor | Pin passing behavior on the correct original. Rerun unchanged checks and challenge disputed properties on isolated defects. |
| Contract | Classify retained, changed and retired obligations with versioned authority. Verify new and compatible paths. For Orchestrail contracts first observe a failing smoke check in `scripts/validate-contracts.sh`, then update the canonical definition, every reader and the ADR, preserving inventory controls. Verify GREEN and the adapted baseline before optimization. |

Stop only with sufficient protection, complete mandatory runs and no justified remaining gap. Exhausted budget means incomplete work.

### Evidence, review and recovery

Extend the existing select, review, evidence and pilot requests by reference to the versioned records above. Keep current success envelopes, phase stops and stricter native validators. On malformed, stale, unsupported, incomplete or unauthorized input refuse progression, name the obligation, cause, responsible role and next permitted action. Keep failed evidence privately. Serialize shared updates through the existing writer. Match idempotent replay by binding and invocation ID. Reject different bytes under the same ID or stale concurrent generation.

Freeze expected jobs, shards, case IDs and parameters before execution. Join terminal reports by binding, job, shard and attempt. Investigate missing, unexpected, duplicate, disabled, uncollected, skipped, unexpected pass and expected failure outcomes. Preserve retries separately. Require agreement with the declared policy and evidence for every obligation. An empty report, unrelated exception, startup error, timeout or skipped case cannot establish detection. Preserve first flaky failure, order, state and environment. Retry only for a recorded hypothesis within the profile limit. Quarantine invokes reduction review. Run targeted checks locally, affected consumers and mandatory checks on proposals and prescribed full and cross-system checks before release on final configuration. Scheduled checks only supplement these.

For each dimension choose one of `confirmed`, `violation`, `insufficient evidence`, `blocked by environment`. Technical assessment covers actual protection and correct behavior. Procedure covers sequence, authority, independence and complete evidence. Record all causes per dimension. A demonstrated violation takes priority, then a proven environmental block, then missing evidence. Only positive proof permits confirmation. Testing acceptance requires both confirmed and every current required approval. No voting, inferred release or owner waiver of a run.

Open a linked log to repair an omitted summary field after checking revision, command, exit and cases. Request a missing fact without treating uncertainty as a demonstrated flaw. Rerun absent or stale evidence. For contradictory claims reproduce a distinguishing example on the disputed patch and a valid implementation. Hold unresolved disputes. A confirmed loss blocks acceptance. Restore an unavailable environment and rerun before reconsideration.

| Event | What expires and what must happen |
|---|---|
| Handoff, interruption, ambiguous completion | Separate live instructions from quoted logs and old assignments. Pass versions, gap, authority and links. Recheck workspace, receipts, pending effects, actor eligibility and current inputs before replay or paid work. Reuse only verified equivalent evidence under existing rules. Replace exposed or lost reviewers and reseal affected decisions. |
| Contract, policy, source or profile drift | Hold affected scope, reconcile authority and version, renew selection, maps, omissions, evidence and reviews including dependents. Archive prior generations. No retroactive approval. |
| Fixture, test, dependency, environment, command, filter or shard change | Invalidate affected inventory and observations, compare the new and old scope, rerun mandatory and affected checks and reviews. Expand uncertain impact to full scope. Replan when guarantees or risk can change. |
| NEEDS WORK or bugfix | Preserve failed evidence and repair limits. Amend before new tests, reobserve old and new on original baseline. Reopen after product changes, revalidate independently and renew downstream fix, composite and candidate evidence. No new unbounded retry route. |
| New base, retarget, merge, combined patch | Expire candidate and reduction approvals. Recompute actual tree, obligations and effective build filters at each applicable prefix. Before integration prove the proposed combination. After merge verify actual revision and repeat affected comparisons, mandatory runs and independent exact-patch confirmation before acceptance or further promotion. A pre-merge receipt alone is insufficient. Record post-merge checks in integration or authorized post-merge review before separate finalization. Finalization verifies revision-bound evidence without executing criteria (ADR-0031 and ADR-0048). |

For libraries retain shared evidence with its owner and verify consumer-specific transformations and supported versions. For services bind compatible producer and consumer revisions including mixed rollout and rollback, owner per boundary and one consolidator. Check queue loss, duplicates and ordering, migration of old and new data with interruption and recovery, and user-visible actions, accessibility and supported platforms where applicable. Broaden unknown dependencies, schema, infrastructure and shared configuration changes. A full run cannot supply a missing assertion.

### Reduction procedure

Audit affected checks with each change. Trigger component review on rising duration, repeated failures, architecture change or sharp growth. Align periodic review with releases, prioritize costly groups and sample the rest. Separate setup optimization from case reduction. Share only immutable setup proven independent through isolated and reordered runs. Apply all steps to removal, disabling, quarantine, weakening, replacement, moves, consolidation, parameter loss or potentially concealing setup, build filters and shards.

1. Capture a reversible working baseline, suite composition, outcomes, known failures, versions, permissions, parallel settings and tested restoration. After a requirement change first confirm authorized retirements and the complete adapted, unoptimized suite including retained, new and compatible paths.
2. Specify the exact candidate. Compare conditions, actions, observations, boundaries, defect mechanisms and diagnostic value. Map each removed property to a named surviving assertion. Similarity, coverage or equal detections only nominate candidates.
3. Build a case-by-defect matrix. Use applicable regressions and realistic independently demonstrated isolated defects. Label intended detection, executed miss, skipped and untested separately. Record equivalent or unreachable variants apart with reasons. Record absent history.
4. Assemble the entire proposal keeping mandatory and unique checks. Compare lower-cost groups by incremental protection per cost, recalculating after each selection if using that heuristic. Prefer simplicity and diagnostic clarity on ties. Never claim optimality or authorize edits by ranking.
5. Run both suites on the same correct product, valid variants, applicable past bugs and identical target defects. Identify common blind spots. Require all applicable prior detected defect IDs to be a subset of the new IDs, per comparable population. List lost and new IDs separately. Require every guarantee, preserved diagnosis and no false failures on valid behavior. Empty detection evidence needs more controls or retention.
6. A separate agent prepares unseen variants before tuning, with access isolation verified beyond separate directories. Compare both suites against the same concealed set in disposable copies. If exposed or used for tuning, invalidate the trial and replace the set under corrected permissions. Never claim blindness under shared access.
7. Require an independent agent's primary-source and exact-patch confirmation. Without one, proposal only. Critical risk or insufficient data additionally requires a human. Neither endorsement cures inadequate evidence. Preserve the baseline on uncertainty and enforce existing project approvals.
8. Repeat applicable comparisons and mandatory checks on the final combined patch under actual filters and the recovery table. Bind both revisions, exact bytes, cases, rules, dependencies and environment to fresh independent confirmation.
9. Apply only with separate authority and retain the original. On lost detection, new false failure, diagnostic loss, unexpected composition or lost guarantee, halt expansion, restore the suite and last confirmed procedure, retain logs and useful additions, record regression and rerun mandatory checks. Resume only after cause correction and independent confirmation under renewed owner scope.

### Pilot and measurement protocol

Before disclosure register one hypothesis, primary metric and direction, scope, unit, quality constraints, task families, exclusion rules, horizon, resources and budget. The owner selects the smallest useful difference in metric units from adoption cost, projected run range and acceptable wait or spend. Document the rationale. Use independent baseline variability to choose and freeze a feasible paired count, precision target, maximum additional pairs and stopping rule. If unavailable, collect exploratory observations only. No post-result threshold selection.

Fix product, data, versions, permissions, tools, background load and parallelism. Alternate AB and BA for two-arm comparisons. For three arms preregister distinct immutable identities for ordinary project practice, the currently approved methodology edition and the candidate. Use candidate minus current as primary and candidate minus ordinary as secondary, pairing within each identical task. Balance all six orders across matched blocks. If the current edition is absent or aliases ordinary practice, report that contrast unavailable and limit any separate preregistered comparison to distinct arms. Never infer a three-arm benefit. Separate initial from prepared reuse and label cold only with controlled caches. For methodology evaluation compare usual practice, current edition and candidate on identical starts in separate balanced or randomized sessions. Freeze models when comparing rules and rules when comparing models. Predeclare any factorial combinations. Use separate open and holdout task families. Keep legacy pilot arms unchanged for old records. A proposed new protocol version explicitly labels the three comparison arms. Routine tasks need no repeated methodology comparison.

Stop immediately on protection loss. Otherwise finish planned pairs, extend only by the predeclared noise rule and stop at the cap or budget. Retain attempts regardless of outcome. Report per-task contributions, raw times, median paired after-minus-before difference, interquartile spread, sensitivity to disputes and, with sufficient independent tasks, a preregistered uncertainty interval across tasks. Positive time difference is slower. Claim a gain only if quality holds and the entire interval clears the useful threshold in the favorable direction within the measured scope. Otherwise report uncertainty or observed harm. Repetitions on one task do not establish cross-project effects. Equal counts and nonsignificance cannot establish equivalence.

| Question | Separate measures |
|---|---|
| Volume and protection | Collected and executed parameterized cases, skipped and repeated attempts, assertion coverage per guarantee, detected, lost and new IDs, false failures, flakiness, technical and procedural results. |
| Time | Setup, execution, cleanup, group and full wall times, queue, longest dependency path and total CPU. Compute savings need not change latency. |
| Cost | Include all participants, context reading, handoffs, corrections, tools, retries, diagnosis, adoption and maintenance. Separate actual payments, list estimates, quota, human time and machine units. Do not double count cached inputs. Record conversion basis or keep units separate. Unknown stays unknown. |
| Acceptance | All attempt costs per group divided by fully accepted results, undefined at zero. Report rejections, disputes and incomplete attempts. Failure of any mandatory lifecycle stage disqualifies the whole cycle. |
| Ownership | One-time setup plus creation and review, actual runs including cleanup and retries, diagnosis, changes and maintenance over the agreed horizon. Project runs from measured unit cost times a stated range, without duplicating actuals. Break-even runs equal the ceiling of additional setup cost divided by positive net savings per run. Otherwise report no demonstrated break-even. |

### Implementation sequence

Each stage depends on acceptance of its predecessor. For each Orchestrail contract change apply REQ-09 first. The paths in Traceability locate current surfaces. New profile, resource, report references, versioned comparison arms and checks are proposals.

| Stage | Change and observable exit | Verification and reversal |
|---|---|---|
| 1. Ownership | Name owners, freeze representative composition, duration, stability, environment and profile in the runbook context before changing behavior. | Reproduce commands on a clean copy. Hold unknowns and keep prior policy. |
| 2. Distribution | Extend installer, generated entries and setup templates with reviewed version and links. | Test both adapters in disposable homes and projects, including repeated upgrade and interrupted rollback. Restore prior managed images. |
| 3. Planning | Extend existing method rules, tests and workflow readers with depth and maps. | Compare off and enabled fixtures, verify independent chronology and frozen tests. Disable new selection and restore last approved version on failure. |
| 4. Evidence | Extend evidence, reports, review, repair and candidate reconciliation with versioned records. | Replay valid, partial and stale fixtures. Hold affected work on incompatible downgrade and retain private history. |
| 5. Reduction | Exercise proposals and combined confirmation in isolated copies. | Verify the matrix and restored inventory. Keep baseline in force. |
| 6. Observation | Run the section 8 sample on fresh changes under existing release rules. Document training substitutes and their limited reach. | Check lifecycle and cost records. Stop trial and preserve all attempts on loss. |
| 7. Decision | Present owner with commands reproduced, mandatory paths verified, unsafe reduction rejected, protection and uncertainty by component. | Enable only approved and verified scopes. List unverified areas separately. Keep unproven savings automation off, evaluate tool updates separately and rehearse step 9 recovery. |

## Non-Functional Requirements

Maintain disabled behavior, least necessary context and private evidence access. Deterministic tools may check schemas, identity, counts, joins, hashes and set differences. Independent humans or agents judge meaning, coverage, causation and valid variants. No automatic semantic certification. Optional local indexes must be rebuildable outside version control. Rebuild after shared fixture, import, configuration, environment, deletion or rename changes. Sample against full checks and fall back to sources on mismatch.

For Orchestrail preserve [029](completed/029-test-suite-optimization.md) AC-48 and coverage controls. Run `bash scripts/run-tests.sh --report-dir <new-directory>` under its prescribed timing wrapper and cold-start procedure on the owner's quiet reference Linux x86-64 machine defined in 029, assumption A-02, at default parallelism. Require both engine monotonic and external `/usr/bin/time -v` elapsed times within the ceiling. Other reference machines enforce the guard but cannot certify AC-48. Restart both series only on a corrected revision after a qualifying failure. Require three consecutive qualifying full runs per reference interpreter (CPython 3.12.16 and system 3.14), each exit zero, at most 900 seconds wall, stable unit statuses, within or within-margin-warning and no coverage violations. Log every attempt. A failed qualifying attempt invalidates the revision. No median substitution or trading coverage for speed. Nonqualifying runs cannot certify the ceiling. Consumers retain their own budgets.

## Edge Cases & Failure Modes

Malformed or empty evidence, stale identity and unsupported formats hold REQ-10 and REQ-11. Concurrent writers and interrupted requests follow REQ-17 and REQ-18. Lost access blocks REQ-04 or REQ-16. Incomplete dependency knowledge expands REQ-20. Noisy, incomplete or unpriced trials limit REQ-22. Unreproducible commands prevent REQ-24. A regression invokes REQ-25 even after prior acceptance.

## Acceptance Criteria

All criteria are invariants. Use disposable fixtures and compare recorded outcomes to the stated evidence.

- [ ] **AC-01 (REQ-01)** Given a representative existing group and an empty new project, when onboarding starts, then the first profile records owners, stability, inventory, duration and reproduced commands and the second records its first reproducible contract check with savings unknown.
- [ ] **AC-02 (REQ-02)** Given each of Claude Code and Codex crossed with new and existing projects, when installed in clean homes and opened from the consumer without owner access, then each entry resolves the reviewed checklist, guide digest, profile and matching helper from outside the source checkout.
- [ ] **AC-03 (REQ-03)** Given those installations with local additions, when upgraded twice, interrupted and rolled back, then image comparisons show one managed block, preserved edits, conflict on a third image and restored working links and prior bytes.
- [ ] **AC-04 (REQ-04)** Given missing or altered guide, unresolved private link rights or a placeholder command, when requesting use or export, then enabled use holds on integrity or profile gaps, uncleared export is refused and off-mode comparisons show no new records or gates.
- [ ] **AC-05 (REQ-05)** Given a local reversible edit, when discovery finds a consumer interaction then a charging risk, then the recorded depth moves from Brief through Standard to Extended before further authoring and workflow routing retains the stronger gate. In a separate completeness-only fixture with no trigger, the plan shows short v1 plus independent Extended checks without an invented critical guarantee.
- [ ] **AC-06 (REQ-06)** Given critical risk or material uncertainty, when the author requests tests without a sealed independent list, then authoring holds until dated seals and omission dispositions precede the first test edit. An exposed reviewer is replaced.
- [ ] **AC-07 (REQ-07)** Given protected behavior, a missing observation on the same action and a distinct transition, when planning, then the record links executed assertions with zero additions, extends the shared check and justifies a new case respectively. Existing RED or preservation obligations remain visible.
- [ ] **AC-08 (REQ-08)** Given a caller name in two fields, when only the current stack loses its frame, then the field-specific assertion fails despite the neighboring match and passes on a valid line-number change. Logs identify the failed assertion.
- [ ] **AC-09 (REQ-08)** Given an inclusive limit, when running at the exact limit, nearest higher value and a custom lower configuration, then observations distinguish both shifted comparisons and a hard-coded default while permitting equivalent branch ordering.
- [ ] **AC-10 (REQ-08)** Given a one-probe contract, when a barrier holds the first call open across the contracted thread or process boundary, then the second is rejected with zero executions and a later call succeeds after release. A trace demonstrates overlap and bounded cleanup. Sequential or nested-only evidence fails that claim.
- [ ] **AC-11 (REQ-09)** Given bug, feature, refactor and Orchestrail contract fixtures, when inspecting their histories, then reproduction and neighboring checks, intended RED to GREEN, passing pins on both revisions and failing validator before definition, readers and ADR respectively are evidenced. Swapping required order fails procedure.
- [ ] **AC-12 (REQ-10)** Given a manifest with parameterized cases, when an empty report, absent shard, duplicate ID, uncollected parameter, unexpected skip or unrelated exception is submitted, then each discrepancy is identified and none counts as successful proof or intended detection.
- [ ] **AC-13 (REQ-10, REQ-11)** Given a flaky first failure and an unavailable required environment, when retry is requested, then only the bounded hypothesis retry proceeds, both attempts persist and the blocked dimension remains open until a restored run. Quarantine enters reduction review.
- [ ] **AC-14 (REQ-11)** Given every pair of dimension values with and without required approvals, when judging, then only both confirmed with all approvals pass testing and none grants release. A known violation remains visible alongside environment failure.
- [ ] **AC-15 (REQ-12)** Given one positive reviewer and another missing a command, when opening a current complete log, then only the summary is repaired. With absent evidence request the fact or rerun. With demonstrated contradiction reproduce on patch and valid variant and block confirmed loss despite other votes.
- [ ] **AC-16 (REQ-13)** Given a true duplicate and similar checks protecting different actors, when auditing, then only the duplicate may advance after a retained assertion map, matrix and all nine steps. A weaker filter, shard, fixture, parameter list or quarantine triggers the same review. No automatic edit occurs.
- [ ] **AC-17 (REQ-14)** Given a revised contract, when optimization precedes the adapted baseline, then comparison is refused until retained, changed and retired IDs, retirement authority and full new and compatible results are recorded.
- [ ] **AC-18 (REQ-15)** Given detections {A,B} before and {B,C} after, when totals match, then the review rejects loss A. Empty sets, a valid-variant false failure and a shared required blind spot also fail. Executed misses remain distinct from skips and untested cells.
- [ ] **AC-19 (REQ-16)** Given an unavailable critic or shared holdout permissions, when reducing, then only a proposal remains with original suite intact. A confirmatory retry needs corrected access and a fresh unseen set. Missing human approval for critical risk or inadequate data still blocks. Approval alone cannot fill missing evidence.
- [ ] **AC-20 (REQ-17)** Given two branches each removing a different duplicate, when their combined filtered suite loses the last boundary assertion, then the merged comparison identifies the lost defect, invalidates both standalone approvals and blocks further promotion. The restored suite must detect it again.
- [ ] **AC-21 (REQ-17, REQ-18)** Given a stale receipt, when changing base, dependency, environment or effective filter separately, then affected evidence is superseded and the new binding shows reruns and independent confirmation. Legacy records remain readable without synthetic success.
- [ ] **AC-22 (REQ-18)** Given an interrupted invocation and new worker, when replaying a receipt with quoted instructions, then current authority governs, identical replay adds no second effect, divergent replay or competing generation holds and unverified paid work is reconciled before retry.
- [ ] **AC-23 (REQ-19)** Given NEEDS WORK on a shared fix after GREEN, when another test and a product change are needed, then history shows amendment, original-baseline evidence, unchanged prior failures, independent recheck and renewed composite and candidate acceptance before closure.
- [ ] **AC-24 (REQ-20)** Given mixed producer and consumer versions, a queue and interrupted migration, when dependency information is incomplete, then scope expands and a revision matrix records compatibility, loss, duplicate, order, recovery and rollback observations per owner. A missing mandatory consumer blocks.
- [ ] **AC-25 (REQ-21)** Given a preregistered comparison, when executing balanced pairs with a noisy result and failed attempt, then frozen thresholds, ordering, cold status, dispersion and stop history reproduce an uncertain verdict at the cap. Outcome-based removal is refused. The three-arm fixture logs balanced orders and the frozen primary contrast. Aliased arms cannot support that contrast.
- [ ] **AC-26 (REQ-22)** Given unchanged assertions with faster setup, unknown payment and no accepted cycles, when calculating the report, then setup changes separately from execution, counts, protection, compute and critical path. Payment stays unknown and unit cost undefined. With 12 cost units across attempts and two accepted cycles it is 6.
- [ ] **AC-27 (REQ-23)** Given fresh pilot work covering protected behavior, a local gap, interaction, critical risk and disputed reduction, when one cycle proceeds through authoring, changed requirement, handoff, interruption, resume, refactor and delayed regression, then the linked timeline preserves all mandatory evidence and unchanged release permissions. A missed delayed regression disqualifies the entire cycle.
- [ ] **AC-28 (REQ-24)** Given verified and unverified components, when the owner approves only the former after unsafe-reduction rejection, then only their scoped activations change. Without measured benefit corresponding automation stays disabled. A mixed patch applies the approved gates to shared effects without enrolling its other components. Unknown scope holds, and a legacy reader refuses the new key. Study figures confer no threshold or approval.
- [ ] **AC-29 (REQ-25)** Given a lost detection, diagnostic regression, false failure or unexpected suite change during rollout, when detected, then expansion stops, prior suite and procedure are restored, logs and useful additions survive and recorded mandatory reruns, cause correction and independent confirmation precede resumption.
- [ ] **AC-30 (REQ-26)** Given reference series and a consumer profile, when a qualifying run exceeds 900 seconds or coverage regresses despite faster peers, then the revision fails the Orchestrail contract. Only compliant series on both interpreters and both clocks on the owner's reference machine defined in 029, assumption A-02, qualify. Passing runs elsewhere cannot certify acceptance. The consumer keeps its declared threshold.

## Traceability

Each REQ maps back to every AC citing it above. The table groups the corresponding source provisions by section. Line numbers refer to the baseline. Reader paths below are relative to the repository root.

| Methodology provision | Current behavior and source | Gap | Proposed change | Acceptance |
|---|---|---|---|---|
| 1 checklist and units | `rules/contract-test-policy.md:8–29` resolves the protocol and advisory authority | No candidate checklist and profile path | Deliver one derived checklist and count executions separately | AC-02, AC-04, AC-07, AC-26 |
| 2 scope and depth | `rules/contract-flow-tiers.md:6–16` gates Quick, `docs/testing-methods-v1.md:8–23` selects short/full | Different axes, no three-depth record | Add scope escalation and independent pre-test list | AC-05, AC-06 |
| 3 map and selection | `scripts/testing_methods.py:73–129` selects and plans, `principles/testing-standards.md:59–87,129–156` covers structure and edges | Need precise observer and counterexample | Extend plan and justify unchanged, extended or new cases | AC-07, AC-08, AC-09, AC-10 |
| 3 execution and stop | `rules/contract-tdd-tests.md:6–36`, `rules/contract-tdd-characterization.md:38–59` and `rules/contract-tdd-green.md:6` govern RED, pins and integrity | Distinguish contract adaptation and false detections | Preserve stronger gates and link before/after evidence | AC-11, AC-12, AC-17, AC-23 |
| 4 responsibilities and disputes | `rules/contract-test-method.md:10–20,50–58` separates reviewers, `rules/contract-verification.md:6–15,27–36` handles current evidence | A verdict alone conflates missing facts and contradictions | Independent records, two dimensions, discriminating replay | AC-06, AC-13, AC-14, AC-15, AC-22 |
| 5 audit, steps 1–4 | `scripts/README.md:144–179` guards coverage changes | Identity alone cannot prove retained observations | Require adapted baseline, map, matrix and combined proposal | AC-16, AC-17 |
| 5 steps 5–9 | `scripts/testing_candidate.py:69,139,214` freezes and checks prefixes, `scripts/delivery_controller.py:353,506` checks proposed and observed results | No general proof for combined removals | Compare defect sets and hidden variants, reconfirm actual merge and restore on loss | AC-18, AC-19, AC-20, AC-29 |
| 6 effectiveness | `scripts/testing_pilot.py:13–40,97` fixes arms and metrics | Current arms cannot identify a candidate lifecycle by themselves | Version comparisons, charge all attempts, preserve runtime contract | AC-25, AC-26, AC-27, AC-30 |
| 7 scaling | `scripts/testing_evidence.py:126–212,327–394` checks Vitest and pytest JUnit observations | Per-run evidence cannot establish complete distributed execution | Reconcile jobs, cases, consumers and actual filters | AC-12, AC-13, AC-21, AC-24 |
| 8 ownership and delivery | `scripts/setup-new-project.sh:117–153` seeds templates and selects profiles, `scripts/install.py:484,583,661` records managed state | No methodology-specific updated profile or component rollout | Baseline, install, pilot, owner decision, rollback | AC-01, AC-02, AC-03, AC-04, AC-27, AC-28, AC-29 |
| 9 working records | `rules/contract-reports.md:10–30` defines RED/GREEN reports, `scripts/testing_methods.py:129–175` retains decision generations | Missing complete transfer and reduction context | Extend by binding and verified links | AC-07, AC-14, AC-21, AC-22, AC-23 |
| 10 study limits | `.ai/adr/0052-task-038-testing-methods.md:49–60` limits prior pilot conclusions | Examples could become unwarranted targets | Treat all figures as illustrations, gate claims on fresh evidence | AC-25, AC-26, AC-28 |

### Reader and distribution inventory

Preserve these consumers when changing the canonical definitions. Line references below identify existing entry points. Re-scan conditional loads and imports on the implementation revision.

- Authority and resumption: `rules/contract-loads.md:37–44`, `rules/contract-test-policy.md:8–60`, `scripts/testing_policy.py:12–14,43–85,95–107,156`, `scripts/delivery_state.py:787,1034`, `scripts/delivery-session.py:52–60,274`, `scripts/testing_advisory.py:58,109,130`. Verified delivery uses the integration base. Explicit advice and adoption retain distinct authority under ADR-0052 and ADR-0068. Preserve `scripts/testing-advisory.py` and `scripts/testing-pilot.py` interfaces in `docs/testing-methods-v1.md:221–278`.
- Planning and dispatch: in `workflows/`, `discovery-analyze.md:59,147`, `discovery-decompose.md:62,134`, `discovery-finalize.md:53`, `spec-run.md:275`, `execution-execute.md:74`. In `rules/`, `contract-test-method.md:22–36,78–95` and `contract-quick-execution.md:27`. Retain decomposition coverage and ordered execution under ADR-0053 and ADR-0067.
- Preserve state and handoff readers in `rules/`: `contract-tdd.md:9–16`, `contract-tdd-lifecycle.md:6–39`, `contract-execution-control.md:67`, `contract-state-progress.md:29,65`, `contract-state-layout.md:44–47`, `contract-spec-phases.md:62`, `contract-state-files.md:10–28` and `contract-orchestration-roles.md:68–85`. Use existing TDD status values and reference the new dimensions separately.
- Method entry points in `workflows/`: `test-method-select.md:30–47`, `test-method-review.md:21–35`, `test-method-evidence.md:34–57`, `test-method-pilot.md:20–25`. Check their installed readers against `scripts/check-testing-workflows.py:145–154`.
- Execution and independent checks in `workflows/`: `atomic-execution-tests.md:164,195`, `atomic-execution-implement.md:155`, `atomic-execution-finalize.md:65–66`, `atomic-validation-check.md:84,176–181`, `atomic-validation-close.md:111`, `execution-finalize.md:84,129`, `composite-validation.md:184`, `validation-contract.md:102`, `validation-review.md:79,153–165` and `validation-finalize.md:50–53`. Preserve scoped review and stale markers under ADR-0041.
- Repair in `workflows/`: `bugfix.md:200–206`, `atomic-execution-repair.md:48`, `validation-issues.md:58`, `validation-classify-fixes.md:58`, `validation-create-fixes.md:81`, `validation-execute-fixes.md:75`. Preserve `rules/contract-repair-loop.md:14–18`, `rules/contract-test-method.md:38–48,60–76` and ADR-0056 limits.
- Integration and closure: `rules/contract-delivery.md:41,65`, `workflows/deliver-spec.md:103–107`, `scripts/delivery_controller.py:284,353,506,1058,1401`, `workflows/finalization.md:101,233`. Testing cannot grant publication, merge, archive or deployment authority.
- Packaging: `harness/claude/deploy.env:1–3` targets `~/.claude/CLAUDE.md` and `~/.claude/skills`, `harness/codex/deploy.env:1–2` targets `~/.codex/AGENTS.md` and `~/.codex/skills`. Follow `scripts/deploy-skills.py:322,629,776`, `scripts/install.sh:2–4`, `templates/.ai/context/runbook.md:10–13` and ADR-0069. Update canonical entry sources and generated references together. Verify `bash scripts/install.sh --dry-run`, isolated installation, project setup and maintainer sync staging under `.ai/context/runbook.md:70–71,355–373` during implementation only.

## Risks

Likelihood is unknown pending the baseline. Shared access can invalidate independence and expose data. Enforce private custody and deny blind claims. Silent filtering can lose protection. Reconcile real executions and combined results. Added review can cost more than it saves. Start with brief evidence and measure all roles. Divergent guide copies can silently change obligations. Verify digests and restore known images.

## Assumptions

- A-01 | Guide transport | Resolved: managed resource derived from one reviewed source with local profile | Source: sections 1 and 8, ADR-0069 | Reversible: yes
- A-02 | Compatibility | Resolved: additive versioned references and explicit component approval, with unchanged off mode | Source: ADR-0052 and ADR-0068 | Reversible: yes
- A-03 | Pilot uncertainty | Resolved: register thresholds from actual costs and variability before comparison, no universal target | Source: sections 6 and 10 | Reversible: yes
- A-04 | Dependencies | Resolved: implement against verified existing contracts, optional later mappings to active designs | Source: roadmap and observed branch history | Reversible: yes

## Decisions

N/A — no new owner approval or architecture decision is implied by drafting.

## Clarifications

### Session 2026-12-29

The requested output is one unimplemented specification. The owner requires the existing 15-minute Orchestrail ceiling and no consumer-wide limit. Section 10 supplies rationale only.

## Open Questions

- Q-01 (non-blocker for implementation, blocks public distribution) Which appendix links and source bytes does the owner clear for redistribution?
- Q-02 (non-blocker for fixtures, blocks live pilot) Which owners, representative group, access boundaries, horizon, useful difference and paired plan will be approved after baseline collection?

## Notes

[008](completed/008-test-suite-runtime.md) closed partially. Its guard and scan improvements do not prove scheduling or timing. [029](completed/029-test-suite-optimization.md) supplies the full-run constraint and coverage ledger, with [047](completed/047-test-runtime-followup.md) follow-up. See `.ai/adr/0040-task-029-test-suite-optimization.md:29–47`, `.ai/context/runbook.md:258–288` and the [roadmap](README.md#dependency-order). Preserve owner approval for removals, skips and count or unit reductions and independent review where required by `scripts/README.md:168–185`. [038](completed/038-testing-method-integration.md) and [043](completed/043-reusable-testing-method-skills.md) provide existing foundations. Their inclusion is not evidence of candidate adoption.

No active design is a hard prerequisite. The [continuous improvement roadmap](README.md#continuous-improvement) lists 050 cost, 051 obligations, 052 context, 053 reuse, 054 finalization events, 055 retrospective review, 056 role cost, 057 decisions and 058 economics. Reuse verified interfaces if delivered, keeping trial identity, authority and holdouts separate. Likewise respect future 059 consent, 060 delegation, 061 rollback, 062 recall and 063 budgets. No implementation was established by the active documents, task inventory, branch or PR review. Do not assume those features or require them.

During implementation verify the focused `scripts/check-testing-*.py` suites listed by `.ai/context/runbook.md:103–108`, the contract validator, instruction lint, generated references and qualifying runner separately. Do not weaken frozen checks for speed.

## Readiness Checklist

READY FOR DEVELOPMENT

1. PASS — One goal links protection to justified lifecycle cost.
2. PASS — Exclusions separate authoring, rollout and release authority.
3. PASS — 26 numbered requirements each prescribe an observable outcome.
4. PASS — Every requirement appears in the linked acceptance set and every criterion traces to a requirement.
5. PASS — 30 invariant scenarios specify inputs, action and observable evidence.
6. PASS — The existing full-run ceiling and proposed trial protocol distinguish limits from local measurements.
7. PASS — Record bindings, component approval format, interfaces and old-reader behavior are specified.
8. PASS — Missing jobs, disputed detections, interruptions, mixed scope and concurrent reductions have defined outcomes.
9. PASS — Assumptions identify reversible choices and sources. External decisions have explicit gates.
10. PASS — No open question blocks fixture development. Publication and live trials remain gated.
11. PASS — Source digest, current paths and line references were checked against the stated baseline and local input.
12. PASS — Workflow tier, v1 method, review depth, assertion and case are distinct. The host assumption is qualified by source.
13. PASS — Seven dependent stages fit one adoption effort.
14. PASS — Review: 2 rounds, score 99/100, critic: sub-agent, open: none. The minor host-reference ambiguity was corrected after scoring.

Automated readiness is not sign-off. Review before implementation.
