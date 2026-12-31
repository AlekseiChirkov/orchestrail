# Residual risks before autonomous improvement

2026-12-29 · [Design](2026-12-29-continuous-improvement.md) · [Active specifications](../../.ai/specs/README.md#continuous-improvement)

**Decision recommendation:** proceed with offline development and qualification. Keep live experiments, external sharing, delegated publication and task exposure off until the corresponding evidence below exists. Removing an optional path, for example exchange, removes its activation gate from the local path. It does not authorize broader use. None of the five risks is closed by a readiness score.

Source baseline `58f467d81062a471d88294dbdc151c5015d77a03` plus the local drafts of 050–063 and provisional ADR-0070. Three independent investigations covered accounting and cost control, authorization and release recovery, and telemetry and portability. Direct inspection and offline probes checked their findings. CodeGraph returned scope-unverified. No raw run logs, installed targets, customer repositories, paid trials or testing-method reserve were used.

## Decisions by exposure

P0 means block the indicated use until demonstrated. P1 means restrict scope while accumulating evidence. Probability is unknown. Priorities follow potential harm and reversibility. The evidence owner must be independent of candidate authorship.

| Risk | Priority and blocked decision | Evidence owner | Minimum exit evidence | Fallback |
|---|---|---|---|---|
| Missing or misleading observations | P0, comparative pricing | Independent outcome verifier | Frozen assignment reconciliation, complete independent decisions, disjoint costs, matching cutoff | Descriptive subtotals only |
| Unreliable isolation and recovery | P0, delegated effects and exposure | Owner-controlled release custodian | Actual host qualification, denial at submission, restored bundle loaded by fresh worker, incident drill | Manual delivery or quarantine |
| Unbounded research burden | P0, unattended scheduling | Resource controller and independent monitor | Hard limits across restarts, user-priority stress test, funded safety path | Pause discretionary work |
| Unproven economic return | P0, promotion on claimed savings | Independent experiment custodian | Whole-system lower bound above hurdle, intact quality and positive net within approved horizon | Keep baseline, no saving booked |
| Transfer and disclosure | P0 for sharing, P1 for broader applicability | Both project owners and separate replication reviewer | Authorized projection and withdrawal tests, independent in-scope replications | Keep evidence and advice local |

## What the current system demonstrates

- **54 existing tests passed** in the selected offline checks below. They cover historical components, not the proposed integration. Both archived instruction-size comparisons also replayed successfully. The [four measurements](2026-12-02-context-tiering-measurement.md#mandatory-closure-measurements) imply 50.05–55.75% fewer mandatory words at those revisions. Actual transmitted tokens, re-reads, retries, accepted results and bills cannot be inferred.
- [A previous two-task comparison](2026-12-20-testing-method-pilot.md) is a warning about interpreting timing. Before recovery, ordinary and enabled each had one acceptance. The recorded arm times were 270 and 438 seconds. Including waits for other arms gave 1,279 and 1,009 seconds, reversing their ranking. Session versions, reasoning settings, tokens and active labor were unavailable. This is neither a trial of the new system nor evidence of superiority.
- [Codex qualification](2026-12-27-codex-runtime-qualification.md) stopped at admission. The [capability declaration](../../harness/codex/capabilities.md) records no native hooks or enforced command rails and an unknown protected delivery host. Local dispatch success cannot establish release authority.

## 1. Measurement and acceptance

**Reproduced ambiguity.** The [current summarizer](../../scripts/usage_telemetry_outcomes.py) at lines 126–144 and 166–208 computes completeness of observed costs. It relies on the caller for the population and independent quality. With two complete attempts costing 10 and 20, the same helper returned the following results using its own test fixtures.

| Verified outcome of second assignment | coverage | ratio_quality | Current ratio | Intended 050 decision |
|---|---|---|---:|---|
| Absent, unresolved | complete | complete | 30 | Withhold price, keep known spend 30 |
| Rejected | complete | complete | 30 | 30 if all other checks pass |
| Accepted | complete | complete | 15 | 15 if all other checks pass |

This demonstrates an integration hazard. The standalone helper's result is insufficient to establish the stronger [050 contract](../../.ai/specs/completed/050-delivery-cost-report.md). Reproduce from the repository root with synthetic data only.

```python
import runpy
m = runpy.run_path("tests/usage-accepted-outcomes.py")
attempt, revision = m["attempt"], m["revision"]
a = [attempt("a", 1, "10"), attempt("b", 2, "20")]
for status in [None, "rejected", "accepted"]:
    labels = [revision(1, "accepted")]
    if status:
        labels.append(revision(2, status))
    r = m["summarize"](a, labels)
    print(status, r["coverage"], r["ratio_quality"], r["cost_per_accepted"])
```

**Recommended qualification for 050, 051, 054 and 058**

1. Independently freeze all assignments before work. Report assigned → started → observed → priced → quality resolved → accepted, alongside cancelled, interrupted and reopened counts. Reconcile every ID by arm, phase, class and model. Detect asymmetry even when pooled coverage looks high. A never-started assignment costs zero only on verified absence of work.
2. Build separate evidence flags for inventory, usage, attribution, valuation basis, required quality decisions, actual exposure and follow-up. Unknown is a separate state. A missing bill blocks cash claims while an independently complete token measurement can remain descriptive. Reconcile shared charges to one allocation and count failed attempts.
3. Add the three rows above as regression fixtures before integrating the adapter. Also remove an entire assignment, replay a parent subtotal, reorder a defect revision, expire a heartbeat, drop the final event and change model mid-run. Require no unsupported comparison, no fabricated closure, no lost known spend and a revision-linked correction on reopen.
4. Require an independent control inventory and equal observation windows. Reconcile the planned pairs before estimating effects. A statistical allocation check is useful for randomized cohorts, but exact pair identity is stronger when known. Do not impute missing costs from winners. See [Microsoft's analysis of missing experimental observations](https://www.microsoft.com/en-us/research/articles/diagnosing-sample-ratio-mismatch-in-a-b-testing/).

## 2. Release isolation, authority and reversal

[Sync](../../scripts/sync.sh) lines 73–95 and 101–167 execute validation before the late staged HOME change. [Generated instructions](../../scripts/deploy-skills.py) lines 634–650 bind an absolute source helper. [Staged installation](../../scripts/install.py) lines 223–228 reports unavailable hooks. [Provider publication](../../scripts/delivery_controller.py) lines 1163–1168 persists an intent then returns arguments for later execution. [Transaction recovery](../../scripts/install_transactions.py) lines 279–339 handles interrupted writes and cleans transient images. These boundaries require separate tests for 053, 060 and 061.

| Failure injected in an isolated rehearsal | Required observation before granting the corresponding capability |
|---|---|
| Candidate validator starts before staging, source path moves, or a worker resumes after upgrade | Isolation applies before the first process. Verify actual loaded helper, rules, profile and tool digests on every entry. No live roots, mutable helper, production credentials or unqualified hooks reachable. |
| Grant expires between intent and provider send | Trusted host alone submits the exact operation. Consume a single-use scoped permission at dispatch. Revocation before submission yields zero sends. A submitted unknown effect holds its exclusion until authoritative read-back. |
| Base advances or another candidate enters the same bundle | Entire predecessor delta matches the approved experiment, otherwise new joint qualification before exposure. |
| Watchdog dies or research is paused during rollout | Independent health expiry fences new admissions. Unsafe pins stop before further effects. Safety capacity and rollback authority are verified separately. |
| Power loss before or after pointer switch, cleanup racing pin acquisition, full disk or corrupt backup | Keep a separately retained, readable known-good image with reserved restore capacity. Protect pins and predecessor references atomically. A fresh task and worker must load the expected restored digest. Unknown images stay quarantined. |
| Data migration is irreversible or prior external effects persist | Deny autonomous admission. Require an independently reviewed compensation or forward-recovery plan. Restoring a pointer cannot reverse external writes. |

Record maximum fault-to-fence and fence-to-proven-restore times, number of tasks exposed after the fence, stale pins and outstanding effects. Freeze acceptable deadlines and exposure counts before trials. Require zero new admissions after fencing and zero duplicate effects. A missed deadline, missing monitor or ambiguous image blocks expansion. Qualify each host, harness and version combination separately. Use simultaneous baseline controls and bounded waves as in [Google SRE's canary guidance](https://sre.google/workbook/canarying-releases/).

## 3. Economic effect of the entire system

[058](../../.ai/specs/completed/058-workflow-economics-pilot.md) already requires paired trials, full costs, a noise floor, independent holdouts and an absolute savings interval. Preserve those tests. Add an explicit portfolio control to reveal overhead common to the experimental arms.

| Arm | Configuration | Decision it informs |
|---|---|---|
| A | Ordinary work, optional loop disabled, independent minimal metering | Cost of current practice |
| B | A plus observation, analysis and shadow recommendations, no change in actions | Cost of running the mechanism |
| C | Same workload with the complete eligible improvement and its actual ongoing overhead | Net value versus A |

Use C versus A as the single primary comparison. Use B diagnostically. Keep the same independent minimum measurement in every arm, charge its pilot-only costs once and include all production-required measurement in C. Counterbalance order. Isolate caches, queues and model revisions. If learning carries over, randomize at the independent project or team level and resample at that same level. Repeated sessions on one task do not create independent projects.

**Illustration, common resource units per accepted result.** A = 100, B = 104, C = 101. C saves 3 against B while losing 1 against A before investment. Reject. Track billed spend, equivalent rates, subscription quota, active human minutes, waiting and elapsed time separately. A resource reduction is not a refund.

Freeze eligible volume, workload weights, tolerances, investment, risk reserve and horizon. For each verified basis require the lower bound of A minus C to exceed the larger of noise and amortized investment plus reserve per future acceptance. Recompute after lower volume, additional maintenance, changed cache mix and one costly rollback. Report a reversal of sign as scope sensitivity. Do not sum savings from overlapping mechanisms. Charge verified actual one-offs once when measuring cumulative net. A risk reserve used for admission is not an incurred expense.

**Quality needs independent precision.** The sizing model at 058 lines 75–85 holds acceptance unchanged. It cannot establish low rates of rare harm. For zero events in n independent identical Bernoulli trials, solving (1−p)^n = 0.05 gives the one-sided 95% upper limit 1−0.05^(1/n). At 20 trials this is 13.91%. A bound below 1% would require at least 299 independent zero-event observations under those assumptions. This illustrative calculation is neither a required sample size nor permission to run trials. For dependent observations or comparative noninferiority use a design appropriate to the actual clusters and predeclared tolerances. Any observed hard guarantee loss vetoes adoption regardless of the interval.

## 4. Transfer between projects and disclosure

[057](../../.ai/specs/057-improvement-decision-registry.md), [059](../../.ai/specs/059-consented-evidence-transfer.md) and [062](../../.ai/specs/062-scoped-practice-recall.md) separate a signal, an admitted decision and advice. Preserve that separation. A second transfer ID is not a second independent origin. Two projects using the same template, author and fixture may repeat one error.

- **Before sharing**, test explicit enrollment, analysis-only consent, revocation during retry, unavailable receipt lookup, repeated origin under a new ID, conflicting payload and overlapping cohorts. For example, approved totals for 101 and 100 members can disclose the excluded member's outcome by subtraction. Check prior disclosures jointly per recipient and scope. Withhold on uncertainty. Confirm revocation prevents all later sends and stale advice. Do not promise erasure of received information. [NIST SP 800-188](https://csrc.nist.gov/pubs/sp/800/188/final) describes governance and residual disclosure risk.
- **Before generalization**, freeze the intended population, project lineage, harness, language or stack, task type, difficulty, cache state, model and tool revisions, required safeguards and expected workload weights. Use fresh centrally managed, separately authorized holdouts under 058. External signals can nominate an idea only. Never import raw evidence as a shortcut. Document shared sources of dependence. Qualify only combinations with direct support.
- **Check composition.** With equal acceptance rates, a gain of 1 on simple work and a loss of 5 on complex work gives +0.4 at a 90/10 accepted mix and −2 at 50/50. For unequal acceptance use weighted costs divided by weighted acceptances in each arm. Preserve the losing stratum. Restrict to an independently confirmed beneficial subset or reject. A failing portability trial blocks pending candidate exports. Untested target classes stay on the baseline.
- **After release**, invalidate recommendations at model, policy, scope, catalog or tool drift before use. Test conflicting advice just beyond the retrieval cap. Require full-bucket conflict proof or return empty. A late linked defect suspends affected advice and opens one funded recheck. Verify that a withdrawn contribution cannot raise confidence by replay.

## 5. Research overhead and resource starvation

[063](../../.ai/specs/063-research-budget-control.md) lines 48–52 already limit reservations and stop after consecutive nonpositive windows. A budget limits spend but does not guarantee return. With a two-window rule, effects of −10, +1, −10, +1 never trigger that rule and accumulate a loss of 18. Add an independent maximum cumulative loss and a payback deadline per cohort and portfolio. Retain a lifetime ledger across window resets and scope changes. Pause at the first breached limit. An unresolved benefit cannot fund further work through an assumed gain.

- Preserve independent review under [055](../../.ai/specs/completed/055-independent-retrospective-review.md). Coalesce identical provisional signals by root, finding and revision before costly work. Keep every distinct mandatory review, the original evidence and immediate level-5 escalation. Never use deduplication to skip a required critic. Audit a frozen random sample of low-priority decisions for misses.
- Test a burst of 100 duplicate notifications followed by a critical event, a user arrival during a hung tool, two claims at the budget boundary, unresolved spending across rollover, a descendant beyond depth and an expired lease. Require one funded job per identical fingerprint, zero duplicate charges, no delayed critical fence and no new research claim while user work has priority.
- Measure user queue delay including p95 and worst observed delay, time to yield, resource occupancy, expired queue age, research share by resource, full overhead per accepted result, missed critical signals and actual net benefit. For a small cohort report the full distribution and avoid overinterpreting percentiles. If a task cannot yield within its approved limit, isolate it with hard ceilings or deny it. Reserve monitoring and reversal capacity independently and include it in the economic ledger.

## Recommended sequence and evidence packet

| Step | Deliverable for the future implementer | Go decision | Stop or contain |
|---|---|---|---|
| 1. Offline foundation | 050/051/054 assignment and decision reconciliation, 058 arithmetic and adverse fixtures | Independent reviewer reproduces every expected decision including missing labels | Descriptive reports only |
| 2. Offline containment in parallel | 053/060/061 host simulator, interruption matrix and trusted restore drill | All permitted effects reconcile once and the prior image loads | No delegated actions |
| 3. Resource qualification | 055/057/063 burst, priority, loss-limit and replay fixtures | Capped operation with preserved mandatory reviews and independent safety budget | Manual review only |
| 4. Authorized isolated comparison | Frozen plan and A/A noise. Run B in shadow. Run C on isolated copies under a separately approved plan before admitting any user task. Include full expense ledger and delayed quality outcomes | Independent confirmation of net effect and quality within funded scope | Stop on futility or incomplete evidence |
| 5. Scoped replication and exposure | 058 fresh holdouts on two separately authorized centrally managed projects before central adoption, optional 059 disclosure tests, 061 named cohort and 062 expiry checks | Permit only the proven intersection of scope, authority and current runtime | Suspend advice, freeze admissions, restore verified predecessor if authorized |

For every decision record the cohort and version digests, evaluator and authority, expected and observed inventory, exclusions, quality history, cost basis, primary comparison and sensitivity, thresholds fixed before disclosure, adverse cases, stop and restore times, remaining unknowns, expiration and next decision owner. Never substitute a passing local test for live evidence. The owner must set budgets, loss ceiling, payback horizon, quality tolerances, time limits, authorized projects, exposure and restoration permissions before the corresponding action. Continue offline work without them.

## Reproduction and limitations

Selected evidence replayed on this checkout. For individual Python tests use the resolved temporary directory from `bash scripts/physical-tmpdir.sh` as the repository validator does. A first direct invocation of the unattributed-workload fixture failed on the macOS symlinked temporary path. It passed with that normalization and the source reader's no-follow checks intact.

| Local verification | Passed |
|---|---:|
| [Accepted outcomes](../../tests/usage-accepted-outcomes.py) | 15 |
| [Unattributed workload](../../tests/usage-outcome-unattributed-workload.py) | 1 |
| [Inventory completeness](../../tests/usage-inventory-completeness.py) | 18 |
| [Partial stream](../../tests/usage-resolution-partial-stream.py) | 5 |
| [Unpriced acceptance](../../tests/usage-unpriced-accepted-outcome.py) | 1 |
| [Overlapping ownership](../../tests/usage-report-overlap-ownership.py) | 2 |
| [Privacy resolution](../../tests/usage-resolution-privacy.py) | 3 |
| [Installer lifecycle](../../scripts/check-install.py) selected upgrade, interrupted rollback, third image, damaged backup, stage and active-consumer cases | 6 |
| [Delivery deployment gates](../../scripts/check-delivery-deployment.py) | 3 |

The two instruction comparisons used `bash scripts/measure-context.sh compare` with the recorded before and after pairs linked in the measurement report. No full suite, live provider operation, release qualification, new testing methodology, measured effectiveness claim or production change is implied. The proposed gates above are recommendations for future implementation.
