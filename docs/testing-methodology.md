# Testing with AI Agents — Methodology 1.0

**Release candidate · December 29, 2026 · Standalone guide**

**Goal.** Protect all required behavior at the lowest justifiable total cost of writing, reviewing, running, diagnosing and maintaining tests. Compare costs only when the options have sufficient evidence of quality. Set no quotas for test counts or percentage reductions. Preserve mandatory project thresholds and procedures.

**How to use this guide.** Start with Section 8 for adoption. Use Sections 1–4 for everyday work. Apply Section 5 whenever protection could weaken. Sections 6–7 cover measurement and organizing runs. Templates, research and limitations follow. You can include the entire guide in a repository.

This edition combines the working rules of 0.3 with refinements based on research. It requires no special harness, index or specific model. It neither changes permissions nor certifies any particular test suite. No universal speedup has been established.

## 1. Quick start

### Checklist for project instructions

> Read the task, applicable constraints and nearby tests. Identify required observable outcomes and a plausible failure. Find the assertions that would catch it at the right place and time. Close only a justified gap at the least expensive reliable test level. Confirm that the tests run and pass when the implementation behaves correctly. For fixes, reproduce the original bug. Verify that the test fails for the intended reason on the target defect whenever an assertion is disputed, extended mode applies or protection may be reduced. For features and refactoring, follow the table in Section 3. Run mandatory project checks. Link to actual results and identify remaining unknowns. If protection is sufficient, finish without adding tests. Follow the reduction procedure before weakening any protection. In cases of material uncertainty or critical risk, involve an independent reviewer before writing tests.

When embedding this checklist, include paths to the guide and profile. See Section 2 for mode selection and Section 5 for any reduction. If mandatory independent review is unavailable, prepare a proposal and retain the original suite.

| Decision | When to use it |
|---|---|
| Leave unchanged | Existing executable assertions already establish all affected guarantees. Identify them. |
| Extend a check | Preconditions and action match. The new observation concerns the same outcome and failures will remain easy to diagnose. |
| Add a case | A distinct transition, context, boundary, failure mechanism or requirement warrants it. |
| Optimize setup | Measurements establish the cost of repeated work. Isolation and behavior are preserved. |
| Propose a reduction | A specific edit is available and you can explain where each guarantee will remain protected. |
| Leave open | You cannot confirm the expectation or perform the check. Identify the constraint, owner and next action. |

**Counting units.** A test function can generate multiple executable cases. A case is one execution with specific parameters. An assertion checks an observable outcome. A scenario describes a meaningful combination of conditions and action. A guarantee is a behavioral property that needs protection. One guarantee may require several cases. One case can establish several related properties. Moving ten cases into a loop does not by itself demonstrate savings.

## 2. Scope and depth of review

1. Record the task, baseline revision, current changes and permissions. Read applicable instructions, acceptance criteria, contracts, supported versions, known defects and run results.
2. Trace the change to its consumer. Check shared dependencies, configuration, migrations, test setup, background jobs and error handling. Search for both old and new names after renames. For dynamic calls, verify registration and actual execution.
3. Required guarantees include promised behavior, invariants, applicable regression protections and safeguards against plausible critical consequences such as data loss, incorrect charges or irreversible actions. Rarity does not waive an obligation.
4. Separate confirmed facts, assumptions and unknowns. Current code may be wrong. When sources disagree, check the requirement's history and version. Refer unresolved conflicts to the contract owner. Avoid encoding disputed behavior as the standard. Continue independent work.
5. For measured frequencies, give the time window, denominator and source. Never invent probabilities when data is missing. For a deferred optional case, state the reason and a trigger for reconsideration, such as the first incident or a new consumer.

Respect project constraints. Choose the strictest applicable mode. Escalate when a new boundary or risk emerges.

| Mode | Indicators | Minimum work |
|---|---|---|
| Brief | Local, reversible change with an unambiguous, directly testable expectation | A few lines on the outcome, existing check or gap, command, result and risk. |
| Standard | Interacting guarantees, a real system boundary or a need for interpretation | Guarantee map, rationale for test level, interaction checks, results and gaps. |
| Extended | Plausible critical harm, material uncertainty or difficulty assessing completeness | Independent review of requirements and gaps before writing tests. Then isolated checks of target defects and valid variants, followed by independent assessment of the result. |

If the project allows only brief and full paths, follow its rules. Use the standard map on the brief path only where permitted. In every mode, test a disputed assertion against a defect that distinguishes the competing behaviors. Always apply Section 5 to reductions.

## 3. Writing tests

### Guarantee map

For each property that can be violated independently, write one line in the form “Given X, action Y produces observable outcome Z.” Identify the source, version and a defect that would violate the guarantee. For prohibitions, define the unwanted effect and how to detect it. A map entry does not require a separate test function. Avoid copying the entire test catalog.

| Guarantee for an inclusive limit | Possible defect | Evidence |
|---|---|---|
| G1. A 10 MiB file is read in full | Streaming starts at the threshold itself | Verify the selected method at the exact threshold |
| G2. Streaming is selected for a file of size 10 MiB + 1 byte | The transition shifts upward | Check the nearest value on the other side |
| G3. With a configured 4 MiB limit, a 5 MiB file is streamed | Configuration is ignored | Change the value through normal configuration and verify the actual path |

G2 and G3 may detect the same seeded defect. Only G3 distinguishes use of the configured value from a constant. If the contract promises content integrity, observe the data read. Selecting the right method alone cannot establish integrity.

### Selecting cases

- Search by component, outcome, public interface and consumer. Read setup and assertions. Confirm that the runner collects and executes the case. An empty index does not establish absence of a check.
- Select a representative of each meaningful equivalence class. For a required boundary, check the exact value and the nearest value with a different outcome. Justify precision for continuous quantities. Combine parameters when factors interact. Reserve exhaustive enumeration for combinations with distinct risks or explicit requirements.
- Check shared logic in one place. Preserve distinct integration paths, transformations, states and side effects. For each new case, finish the sentence “Without this case, we would miss …” If there is no justification, an extra case is usually unnecessary.
- Choose the lowest reliable test level. Check pure logic locally, serialization through actual conversion and transactions on the relevant engine at the required isolation level. For service contracts, check sender and receiver. Retain an end-to-end path for failures in how components connect.
- Avoid replacing the boundary under test with your own stub. For paid or irreversible external operations, use an approved test environment or a simulator with a separate compatibility check. State what remains unverified.
- Derive expectations from a requirement, agreed example, invariant or independent calculation. Never generate expected values with the function under test. A change in program output alone does not justify updating a saved expectation.

### What the evidence establishes

An assertion must distinguish promised behavior from a plausible defect. Check **where**, **when** and **for whom** the outcome is observed. For a prohibition, specify the action that must never occur and how to confirm its absence.

| Obligation | Pitfall | Sufficient observation for this failure |
|---|---|---|
| An exception log entry includes the caller's frame in the current stack | The caller's name also appears in the exception description | Read the current stack field separately and check for the frame there. Removing only that frame must fail the test. Line numbers may change. |
| While a probe call is in progress, a second call is rejected | Two sequential calls never overlap | Hold the first operation open. Start the second as specified by the contract. Verify rejection and zero executions of the second operation. Release the first and check that a subsequent call is admitted. |

A nested synchronous call tests reentrancy in the same thread. If the contract covers different threads or processes, reproduce overlap across that boundary with controlled synchronization and bounded waits. A fake clock can test deadlines but cannot create overlapping operations on its own.

### Execution and stopping criteria

| Work | Before the change | After the change |
|---|---|---|
| Bug fix | Reproduce the bug and verify its cause. Reuse an adequate existing test. | Confirm the fix and adjacent scenarios. |
| Test-first feature development | Verify that each new case rejects the absence of the promised behavior for the expected reason. | Confirm the promised outcome. |
| Behavior preservation or refactoring | Run on the correct original implementation. | Expect tests to pass under the unchanged contract. Check disputed properties against target defects. |
| Requirements change | Classify guarantees as retained, changed or retired. Cite the retirement decision. | Check new, retained and backward-compatible paths. Apply Section 5 to any weakening of protection. |

Isolate files and state. Control time and randomness. Avoid real network access and real delays in unit tests. Wait for asynchronous results up to a justified limit and provide diagnostics. For probabilistic behavior, specify the observable property, sample, retry conditions and acceptable uncertainty in advance.

Run targeted checks and all mandatory broader checks. Reconcile expected case IDs with actual executions, including parameters, skips and expected failures. Startup errors, unavailable services, timeouts and unrelated exceptions do not count as detections. For flaky tests, preserve the first failure and check order, state and environment. Retry only to test a specific hypothesis within an agreed limit. Quarantine counts as a reduction.

**Stopping condition.** All obligations and affected regression protections have adequate evidence, mandatory runs are complete and the remaining candidates add no justified protection. If the budget runs out while a gap remains, verification is incomplete.

## 4. AI agent responsibilities and acceptance

| Role | Input | Responsibility |
|---|---|---|
| Coordinator | Goal, constraints, versions | Selects mode and resources, separates access and consolidates results. The author normally doubles as coordinator. |
| Author | Contracts, tests and permitted tools | Identifies a gap, makes the smallest necessary edit and reports evidence and limitations. |
| Auditor | Catalog, dependencies, durations, history | Measures the baseline and proposes specific changes. Cannot approve their own reduction. |
| Independent critic | Primary sources and baseline first, then the patch | Records an independent list of obligations, checks for omissions, controls the holdout set and approves or rejects the exact revision. |
| Project owner | Critical risk, conflicts, rollout plan | Clarifies the contract and acceptable risk. Approval cannot replace a mandatory run. |

One agent may handle routine local work. Mandatory independent review requires another reviewer with a separate history and an independent conclusion. A reduction requires an independent agent. Without one, only a proposal is allowed.

Use separate working copies. Keep the holdout defects hidden from the author. Never transfer code, logs or data to an unauthorized environment. If shared permissions expose the holdout set, do not claim blind acceptance testing. Correct permissions before the confirmatory trial.

Delegate deterministic work to programs. Choose models based on comparable results, cost of error and ease of verification. When an omission would be costly, assign a qualified agent from the start. A lower-cost agent is acceptable for bounded, verifiable work. Apply the same requirements at every price tier.

Supply context on demand, starting with requirements and links. Read primary sources when risk is serious. When handing work to another agent, specify the gap and include existing evidence. After a failure, check the receipt and current state before repeating a paid call. Verify versions on resumption. Distinguish active instructions from quoted data.

### When evidence conflicts

The reviewer first reads primary sources and records an independent list of guarantees before seeing the author's rationale. Assess technical correctness and procedural compliance separately. For each disputed conclusion, identify the obligation, evidence and next step.

| Situation | Action |
|---|---|
| The summary omits a command but links to a log | Open the record and verify revision, command, exit status and executed cases. If they match, complete the summary. No test regeneration is needed. |
| The log lacks the required run or the record is stale | Perform the missing run or retain the “insufficient evidence” status. |
| One reviewer accepts and another is uncertain | Identify the missing fact and request just that fact. Uncertainty alone does not justify rejecting the test. |
| One accepts and another demonstrates a violation | Reproduce a distinguishing example on the disputed patch and a valid implementation. A confirmed gap in required protection blocks acceptance regardless of votes. |
| The environment prevented a mandatory check | Record the cause, restore the environment and rerun the check. Keep acceptance blocked pending the result. |

During handoff, separate current instructions from quotes, log excerpts and old assignments. Specify source versions, the gap under review, results already obtained and permitted actions. Check that the sources match in the new working copy. If the contract changed, identify retained, changed and retired guarantees. A previous successful run cannot establish a new requirement.

### Final decision

Assess technical correctness and procedural compliance separately. For each dimension, choose “confirmed,” “violation,” “insufficient evidence” or “blocked by environment.” Record all contributing causes. Keep confirmed violations visible even when another check fails to run.

Acceptance requires two positive assessments and all mandatory approvals. Verify revision, command, exit code, actual cases executed and supporting evidence. A single success signal is insufficient. Never resolve disputes by majority vote. Successful completion of a testing task alone does not authorize product release.

## 5. Auditing and safe reduction

Review affected cases with each change. Audit the component when runtime increases, failures recur, architecture changes or the suite grows sharply. Align periodic catalog reviews with the release cycle. Investigate priority groups and sample the rest to assess search completeness.

Start with measured costs of frequent or expensive groups. Test two hypotheses separately. Can setup run faster while retaining every case? Can cases be removed without losing protection? Attribute each effect to the right change. Never share mutable state between tests for speed. Verify independence of shared setup through isolated runs and changes in execution order.

### Mandatory procedure

Apply this procedure to removal, disabling, quarantine, weaker assertions, fewer parameters, replacement, relocation and consolidation that could reduce protection. Include changes to filters, parallel shards and shared setup if they might hide a check.

When the contract changes, separately verify retirement of old requirements and the versions affected. First build a complete adapted baseline without optimization and confirm retained and new guarantees. Only then evaluate a reduction against the same new contract.

1. **Record the baseline.** Capture suite composition and results on a working product, versions, known failures, parallelism settings, permissions and rollback method. Use a reversible working copy.
2. **Identify a candidate.** Compare conditions, actions, observations, boundaries, failure mechanisms and diagnostic value. Map every property being removed to a retained assertion. Matching text, coverage or detections merely identifies a pair worth investigating.
3. **Build a matrix.** Rows represent cases and columns represent specific defects. Count a detection only when the failure has the right cause. Distinguish untested cells from misses. Use known regressions when available and realistic changes in an isolated copy. Each defect must violate the contract and be independently demonstrable. Separate equivalent and unreachable variants.
4. **Assemble the entire proposal.** Retain mandatory and unique checks first. Among the rest, seek a lower-cost group preserving required guarantees and detections. You may select the greatest incremental contribution per unit cost, recalculating after each step. Break ties in favor of simplicity and clear diagnostics. This heuristic neither guarantees a minimum nor authorizes removal.
5. **Compare versions.** On the same product, run the original and reduced suites against the correct implementation, valid alternatives, applicable past bugs and identical target defects. Identify obligations both suites miss. Explicitly note any lack of history.
6. **Check the holdout set.** A different agent prepares a set of previously unseen defect variants in advance and keeps them hidden from the author. Run both suites against them. Replace the holdout set if exposed or used for tuning. Never introduce defects into a live environment.
7. **Confirm.** An independent agent checks primary sources, conditions, the exact patch, retained assertions and results. Critical risk or insufficient data also requires a human. If evidence remains insufficient, retain the original suite.
8. **Check the combined result.** Bind the decision to baseline and final revisions, patch contents, and versions of rules, dependencies, environment and cases. After merging branches, changing the baseline or changing a material input, repeat affected comparisons and mandatory runs and confirm the exact combined patch.
9. **Deploy only with authority.** Preserve the original version. If a detection disappears, a new false failure occurs, diagnostic value is lost or suite composition changes unexpectedly, restore protection and log the regression.

**Criterion.** The set of previously detected applicable defects must be a subset of those detected after the change. Evidence must still confirm each required guarantee at the appropriate boundaries. A new detection cannot compensate for a lost one. Valid variants must produce no false failures. Preserving an empty detection set provides no evidence of protection. Expand the set of control cases or retain the baseline.

**Example.** Two branches remove different copies of the same check. Each preserves protection on its own, but merging them eliminates it. Verify the final suite with build filters applied.

## 6. Measuring effectiveness

| Question | Measurement | When a conclusion is justified |
|---|---|---|
| Are there fewer tests? | Collected and actually executed cases including parameters, with skips and retries counted separately | Conditions and contracts are comparable. No filter or loop conceals cases. |
| Is protection intact? | Status of each obligation, detected and lost defects by ID, false failures and flakiness | All obligations are confirmed, there are no new losses and the reduced suite has passed an independent holdout check. |
| Is it faster? | Group, full build and critical path durations, CPU time and queue time | The gain is consistent and exceeds a predefined practically useful threshold after accounting for variability. Limit conclusions to the measured scope. |
| Is it cheaper? | Total cost of an accepted task and future runs over an agreed horizon | Include adoption and maintenance costs. Explicitly limit the conclusion where values are unavailable. |

**Comparison protocol.** Before measuring, select one hypothesis, a primary metric, the smallest useful difference, repetition count and stopping criteria. Fix the product revision, resources, data, versions, background load and parallelism. Alternate which version runs first within pairs. Measure initial runs separately from reuse of a prepared environment. Call a run cold only when cache state is controlled.

Retain raw timings, the median of paired differences and dispersion. A positive time difference (after minus before) means a slowdown. With sufficient data, estimate an uncertainty interval across independent tasks. Repeated executions of one task are not independent projects. When noise obscures the result, repeat according to a predefined rule or report the effect as uncertain. Never discard failed attempts based on their outcome.

**Cost per accepted result** = cost of all attempts in the group / number of fully accepted results. The metric is undefined with zero successes. Also report counts of rejections, disputes and incomplete work.

**Total cost of ownership over a period** = one-time setup + creation and review + actual costs of runs, cleanup and retries + diagnosis + changes and maintenance. For projections, multiply measured cost per run by the expected number of runs, stating an explicit range. Avoid double counting. With positive net savings per run, the break-even run count equals additional one-time costs divided by those savings, rounded up.

Account for all roles, handoffs, reading, corrections and tool costs. Distinguish list-price estimates, actual payments, subscription quota usage, human time and machine resources. Avoid adding cached tokens twice when already included in input. Unknown values are never zero by default. Report different units separately unless a conversion rate is justified. CPU time savings do not guarantee shorter waits.

### Evaluating the methodology itself

Compare usual practice, the current edition and the candidate on identical starting tasks. Hold model, permissions and tools constant when comparing rules. Keep rules fixed when comparing models. Change one factor at a time or specify combinations in advance. Use separate sessions and a randomized or balanced order. Separate open examples from the undisclosed holdout by task family.

Before disclosure, record criteria, exclusions, budget and unit of analysis. For maintenance, assess the whole sequence of writing tests, changing requirements, handoff and delayed regression. Failure at any mandatory stage disqualifies the cycle. Analyze quality, procedure and cost separately. Publish individual task contributions and sensitivity to disputed cases. Neither equal success counts nor the absence of a statistically significant difference establishes equivalence. Everyday changes do not each require a comparison of methodology versions.

## 7. Scaling and automation

| Scope | What to retain and how to expand verification |
|---|---|
| Local function | The change description usually needs only a link to the requirement, the specific assertion, the command result and the residual risk. |
| Library with multiple consumers | Keep evidence for shared rules with the library owner. At each consumer, check distinct integration paths, transformations and compatibility across supported versions. |
| Multiple services or teams | Record boundary owners, contract versions, compatible combinations and outcomes to verify for each participant. One person consolidates results for agreed revisions. |
| Large suite with parallel jobs | Reconcile expected checks with actual executions across all shards. Expand the run if the dependency graph is incomplete. Account separately for the longest chain's latency and total compute cost. |

Select depth according to the specific change's risk. A one-line change to charging rules in a small app may need deeper verification than a local text edit in a large system.

**Organizing runs.** Run targeted cases locally. For proposed changes, check affected components, consumers of shared rules and all mandatory project checks. Before release, run prescribed full and cross-system checks on the final configuration. Scheduled reviews and runs supplement mandatory checks. Expand scope for incomplete dependency information or changes to shared libraries, configuration, data schemas and infrastructure. A full run cannot cover a missing scenario.

Across repositories, record a compatible set of revisions. For gradual rollouts, test supported combinations of old and new producers and consumers, data compatibility and rollback. For queues, check loss, duplicate delivery and ordering according to the contract. For migrations, check existing and new data, interruption and the prescribed recovery path. For user interfaces, check user actions and visible effects, accessibility and supported environments according to the profile.

**Completeness checks.** Obtain the expected cases and mandatory jobs before execution. Afterward, combine reports from every shard by revision and ID. Identify missing, unexpected, repeated, disabled and uncollected cases. Never treat an empty report as success. Investigate discrepancies, failures and completion of every mandatory job. Record initial and final decisions while preserving retry history.

**Optional tools.** For frequent searches, a rebuildable local index outside version control is acceptable. Store measurement history separately under project rules. Expand rebuilds after changes to shared fixtures, imports, configuration or environment, and after deletions or renames. Compare incremental results with a full check on a sample. Fall back to source files when the index is unreliable. A tool may find candidates, validate formats or link results. It cannot certify semantic equivalence or remove tests.

## 8. Project adoption

### Step 1. Establish ownership and the baseline

Assign a rules owner and owners for critical boundaries. Document supported environments, access constraints, mandatory checks, independent confirmation and rollback procedures. Record baseline case inventory, stability and duration for at least one representative group. For new projects, start with the first contract and reproducible check. Never claim savings without a baseline.

### Step 2. Add instructions and a profile

Place the guide alongside current instructions, for example in `.ai/tests/methodology.md`. Include the Section 1 checklist and links at the agent entry point. Preserve existing project directories. Keep executable tests in their usual structure. A small project needs only one profile in its documentation. Large projects use a shared profile with component-specific additions maintained by their owners. A component profile may extend shared requirements but cannot weaken them. The owner resolves conflicts. Avoid duplicating each guarantee across locations.

```yaml
version: "1.0-candidate"
owner: "<responsible party>"
scope: "<component and consumers>"
sources: ["<requirement and version>"]
required_guarantees: ["<ID and link>"]
critical_consequences: ["<event>"]
supported_environments: ["<version and dependencies>"]
isolated_environment: "<setup, safe data and cleanup>"
commands:
  collect_cases: "<project command>"
  targeted: "<project command>"
  affected_components: "<project command>"
  full: "<project command>"
mandatory_checks: ["<check, stage and criterion>"]
flakiness_policy: "<limits, owner and retry>"
independent_review: "<who, when and how the holdout is separated>"
constraints: "<access, time, budget and data>"
retention: "<location, duration, access and cleanup>"
rollback: "<how to restore tests and rules>"
```

Replace angle-bracket placeholders with verified values. The profile is descriptive and needs no dedicated parser. Record any missing required field as a gap. Verify commands in a clean environment and check actual results. If you lack file permissions, attach the profile to the change description.

### Step 3. Run an observational pilot

Initially keep existing release permissions unchanged. Include a local gap, already protected behavior, a component interaction, a critical risk and a disputed reduction. Several tasks may cover these situations together. In a safe copy, test a true duplicate, similar but distinct guarantees and two conflicting reductions. Take at least one task through a requirement change, handoff to another agent and refactoring.

Define the gain the team seeks in advance. Check that the author can justify adding zero cases, the critic distinguishes defects from missing evidence and losing a guarantee stops a reduction. If a real critical case is unavailable, use a training example and state how far its findings can generalize. This pilot assesses process applicability.

### Step 4. Decide and expand scope

Enable the rules component by component after successfully reproducing commands, checking mandatory paths, demonstrating rejection of an unsafe reduction and obtaining owner approval. List approved areas separately from unverified ones. Where savings are unproven, make no promises and leave the corresponding automation disabled. Evaluate new tool versions separately from rule changes.

For each methodology change, retain the version, rationale, supporting examples, affected areas and rollback method. If protection is lost, pause further adoption, restore the previous suite and last confirmed procedure, and rerun mandatory checks. Preserve logs and useful new checks. Resume adoption after resolving the cause and obtaining independent confirmation.

## 9. Working record templates

In brief mode, the first form suffices. Avoid transcribing information available through a verified link.

```text
Task, scope, revision and mode —
Required outcome and possible defect —
Existing protection and decision —
Command, exit code, executed cases and link —
Technical result / procedural compliance / acceptance —
Risk, open question and next action —
```

For interacting requirements, add map entries.

| ID | Source and version | Condition and action | Observation, location and timing | Defect and valid variant | Test and assertion | Result |
|---|---|---|---|---|---|---|
| G1 | Limit rule, rev. 2 | Select a method for 10 MiB | The non-streaming path is selected before reading | Incorrect equality handling, alternative branch ordering allowed | Link to specific check | Unconfirmed pending execution |

For handoff or reduction, add the applicable fields.

```text
Baseline, final revision and exact patch —
Retained, changed and retired guarantees with rationale —
What the candidate removes and where each observation remains —
IDs of previously detected, new and lost defects —
Correct implementation, valid alternatives, holdout set and failure causes —
Executed and skipped cases, timings before and after, dispersion —
Independent decision, date, scope and required permissions —
Technical result / procedural compliance —
Open gap, permitted actions, owner and rollback —
```

**Illustrative brief decision.** “The hint text changed. The limit rule is unchanged. G1 and G2 are already checked at the threshold and one byte above. No new calculation test is needed. Run the user-facing text check and the component's usual suite. The release decision remains open pending results.” After execution, replace the plan with the actual command, case inventory and result.

## 10. Rationale and limits of applicability

The figures below describe specific studies. They set no standards for other projects.

| Source | Findings reflected in this edition |
|---|---|
| Early 0.1 studies and 0.2–0.3 pilot | Two selected sets of 24 scenarios each retained detection of 172 and 309 artificial defects respectively. This supports searching for compact groups. Safe removal of the remaining cases has yet to be established. |
| Working version 0.3 and experiments with amendments | Retained risk-based depth, an adequate test level and independent confirmation of reductions. The experiments did not establish a consistent advantage for later amendments. |
| Automated audit 0.4–0.4.1 | For 0.4.1, the median paired change in token use relative to 0.3 was +26.84%. Full indexing is excluded from everyday minimum requirements. |
| Context savings in 0.5 | Agent token savings fell from 4.41% to 0.84% after accounting for judging. The short checklist guides navigation. Total cost includes every participant. |
| Harness 1.0 and 2.0 | Incorporated verifiable evidence, separation of feedback from holdout data and completeness checks after handoff. Automatic model selection and automated acceptance are outside the mandatory procedure. |

### Additional checks during preparation

**1. A perfect detection count can conceal a violation.** The critic recounted 1,020 stages from Appendix 18 of report 1.0. Among stages with full detection counts, 37 were rejected. Of these, 34 had flags for problems on the reference and valid variant, and three had loss flags. The recount used the published table entries. These findings motivated separate checks on correct behavior, valid variants and defects.

**2. Reviewer agreement.** The editor recalculated results from Sections 4 and 6 of report 2.0. Technical assessments agreed on four of 14 tasks. In eight of the ten disagreements, one assessment was inconclusive. The other two were direct conflicts. Procedural assessments produced four agreements, six inconclusive disagreements and four direct conflicts. The reviewers agreed on both dimensions for two tasks. The critic independently confirmed that in 10 of 12 disputes, the adjudicator agreed with the second judge on both dimensions. They used the same model in separate sessions. The table establishes neither cause nor correctness. Section 4 therefore separates requests for missing evidence from experiments to resolve direct conflicts.

**3. Location and timing of observations.** In two illustrative reproductions by the editor, searching the entire message for a name and making sequential calls missed defects. Checking a specific field and making a nested call detected them. Both forms of observation passed on the original and valid implementations. This demonstrates the mechanism without testing multithreading.

**4. Combined reductions.** The critic reproduced the rule “size at most 10” with two checks at 10 and one at 11. Changing the comparison to strict inequality produced two detections in the original suite. Removing either duplicate alone left one detection. Combining the removals left zero. All variants passed on the correct implementation. This supports confirming the final suite composition.

**5. Isolated check of a real component.** The call-limiting module and four unit test methods came from the main branch of invest-ai. Only the TestCircuitBreaker group ran in a local copy on Python 3.12.16. Expected exceptions were checked using a standard library context manager for these cases. The remaining tests, shared project setup and standard project run were omitted. The baseline and an alternative formulation of the time comparison passed all seven cases at the selected integer values.

| One artificial change per run | Original four checks | Additional check that detected it |
|---|---|---|
| Clear the active probe flag before executing the operation | All passed | Invoke the second operation from the first. Verify that the second operation is rejected and produces no side effect. |
| Count a local wait for a slot as a provider failure | All passed | Retry immediately after the wait error. The faulty variant rejected the retry. |
| Block at the exact end of the cooldown | All passed | With a cooldown of 10 and time exactly 10, verify admission. The faulty variant continued to block calls. |

To reproduce each case, create a separate instance with a controllable clock, a one-failure threshold and a cooldown of 10. At time 0, invoke an operation that fails due to a provider error. Start the first two probes at time 11 and the last at time 10. The second probe uses an exception marked as unrelated to provider failure. Change one condition at a time in a reversible copy. The result demonstrates the sensitivity of the selected assertions. It neither establishes product defects nor rules out other checks in the repository.

**6. Setup cost and assertion count.** In a local SQLite 3.55.0 experiment, each setup created a separate in-memory database containing 1,000 rows. Row j had price 2 × j. For each of 12 IDs from 0 through 11, a primary-key lookup checked the price. After one warm-up per variant, each variant was measured 30 times, repeating all six order permutations five times. Timings include database creation, population, reads and closure.

| Illustrative variant | Setups | Price checks | Median, ms | Interquartile interval, ms |
|---|---:|---:|---:|---:|
| Two identical passes with a separate database for each read | 24 | 24 | 23.78 | 21.59–30.23 |
| One pass | 12 | 12 | 12.77 | 11.70–14.43 |
| Two identical reads per ID using one setup for that ID | 12 | 24 | 12.12 | 11.27–15.41 |

The last two intervals overlap. A speedup was also observed with the assertion count unchanged. The experiment deliberately uses exact repetitions without state changes. It does not assess equivalence of different scenarios, a production build or an expected percentage saving.

### Release limitations

Refinements to 0.3 cover observation location and timing, dispute resolution, handoff, confirmation of combined reductions and separate accounting for setup and execution. During further review, the critic and editor identified ambiguities in requirements for testing against defects and handling contract changes. Sections 1, 3 and 5 clarify these conditions. Section 9 now records both decision dimensions.

Approval for a specific project still requires Steps 3–4 of Section 8 on fresh changes. Preserve current checks until then. The latest harness pilot involved two tasks and seven modes. No mode earned acceptance for the complete lifecycle. Whole-project speedup, safe automatic removal and model equivalence remain unconfirmed.

**Materials for the owner.** [Working documents for 0.3](https://drive.google.com/drive/folders/1DU_lbVtGKc6mcHvZ8dvcJdh6uTiQ5ooe) · [Research summary](https://drive.google.com/file/d/18dQFXPzF2kL5rDFAAZTFlxCcG9fwQ0KJ/view) · [Review of 1.0](https://drive.google.com/file/d/1kDaDPWwFHH1OiaWuuBQgOnQRBH0kTNtv/view) · [Review of 2.0](https://drive.google.com/file/d/1Dipixl4ksHB5bNz4gWlC3bTZwqh5XkxR/view). Access to these materials is optional for applying the guide.
