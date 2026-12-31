# Continuous improvement from real work

Design review, 2026-12-29. [Roadmap](../../.ai/specs/README.md#continuous-improvement) · [Provisional decision](../../.ai/adr/0070-task-unknown-bounded-improvement.md). This is a proposal. It grants no authority and reports no live trial.

## Audit boundary

Local HEAD and origin/main were `58f467d81062a471d88294dbdc151c5015d77a03`. The nine local draft refinements were included (initial tracked specification diff SHA-256 `6c07225eaced615b15deeb1d3281c9521b7a7c26a9f75699aff4f26aae476f6a`). No active task directory, no open GitHub PR, no listed local or remote tracking tip outside HEAD ancestry. Remote heads also included docs/archive-runner-guidance, docs/archive-stacked-merge-regressions, docs/archive-validator-portability, docs/reconcile-completed-reviews and spec/050-delivery-cost-report. Preserve the separate 050 worktree and unrelated untracked delivery analysis. The registry previously ended at archived 049. The 044 archive still lacks formal validation and finalization. Scope verification for CodeGraph failed, so source inspection used direct reads.

Read the following as a capability ladder. Source paths below are integrated in this revision. Installation exposes only the selected adapter and deployed dependencies. A source file or archived specification proves neither installation nor operation. The current Codex declaration reports no native hooks or command rails. Prompt timing is approximate. Usage defaults off. No installed version, enabled consumer population, representative field success or net benefit for the proposed loop was established. All 050–063 increments are design only.

## Requirements and evidence matrix

The rows below trace the initial design. The [additional risk checks](../../.ai/specs/README.md#residual-risk-checks) extend these contracts after the [risk study](2026-12-29-improvement-risk-review.md). The current specifications govern qualification.

Numbers after a slash identify requirement and matching acceptance suffixes. P0 blocks safe operation, P1 adds coverage or reach, P2 is optional research. Paths are repository-relative baseline anchors. Historical identifiers refer to the [archive](../../.ai/specs/completed/).

| Brief | Existing mechanism and actual behavior | Missing capability → design owner and tests | Evidence | Priority |
|---|---|---|---|---|
| 1–5, 19–20, 22–23 | 030/040 orchestrate one directly requested delivery. Existing review checks one draft | Link the stages below, preserve owner authority and provide reviewable artifacts. 060/01–09 and registry | `rules/contract-delivery.md:15–32`, `workflows/spec-draft.md:62–78` | P0 |
| 6, 14 | 006 reconciles usage and revised outcomes. Logging writes fail soft, retro alone reads after runs | Preclosure assignment inventory, phase events, interrupted cost and gaps. 050/01–18, 054/13–14 | `scripts/log-step.sh:1442–1469`, `scripts/usage_telemetry_report.py:125–190`, `scripts/usage_telemetry_outcomes.py:164–193`, `rules/contract-run-log.md:69–75` | P0 |
| 6, 17 | 013/014/016 define loads, packets, direct expansion and output preservation | Compare actual obligations by phase and task pin. Distinguish redundant and required reads. 051/01–13, 052/01–13 | `rules/contract-loads.md:37–60`, `rules/contract-context.md:10–23`, `scripts/context-pack.py:1120–1188`, `rules/contract-output.md:16–30` | P0 |
| 6, 12 | 017/019/040 bound reuse, pending operations and repair | Preserve identity through limits and permission drift. 053/01–13 | `rules/contract-verification.md:9–40`, `scripts/delivery_controller.py:1157–1214`, `scripts/repair-episode.py:2831–2848` | P0 |
| 6–7 | 025/028/032/036/039/049 verify closure and original evidence independently of delivery | Recover lost hints and linked incident revisions without inventing finish. 054/01–14 | `scripts/phase-finalize.py:474–489,721–741`, `scripts/delivery_closure.py:74–106`, `scripts/delivery_cleanup.py:400–420` | P0 |
| 7 | Retro records observations separately from hypotheses. 026 delivered offline review only | Blind first assessment, both tails, falsification and bounded trials. 055/01–16 | `workflows/retro.md:432–462`, `rules/contract-orchestration-roles.md:12–19` | P0 |
| 8 | 057 proposes manual exchange and independent intake | Automate approved same-host transfers with revocation and durable receipt. 057/08–12, 059/01–07 | `rules/contract-run-log.md:69–75`, `workflows/retro.md:44–145` | P1 |
| 9–10 | 014 provides packet freshness. Number reservations avoid collisions, without semantic grouping | Ten knowledge classes, bounded recall, alternatives and removal. 057/01–07,13–16, 062/01–06 | `scripts/delivery_numbers.py:282–298`, `scripts/context-pack.py:1120–1188` | P1 |
| 11–12 | 007/030/044/045 provide scoped checks, locks and capability gates. Qualification alone grants nothing | External authority, impact classification and target-bound admission. 060/01–09 | `workflows/deliver-spec.md:44–66,93–165`, `rules/contract-git-enforcement.md:36–55`, `scripts/delivery_state.py:269–296` | P0 |
| 13 | 022 stages or installs globally. Installer recovery checks prior images. Staging reports hooks unavailable and generated helper paths can reference source | Isolated releases, actual load proof and post-success reversal. 061/01–09 | `scripts/sync.sh:73–95,139–167`, `scripts/install.py:223–228`, `scripts/deploy-skills.py:634–650`, `scripts/install_transactions.py:279–339` | P0 |
| 14–16 | 012 estimates paired ratios. 038/043 retain a separate method and reserve | Absolute savings, fixed holdouts and global funding. 058/01–21, 063/01–08 | `scripts/golden_report.py:715–760`, `scripts/testing_pilot.py:13–44` | P0 |
| 17 | 015/018/020/041 record operations, approved effort and decomposition counts, excluding direct costs | Measure model, optional roles, handoff, skill and task size by cohort. 056/01–13 | `scripts/controller-step.py:2770–2828`, `scripts/effort-policy.py:425–433`, `scripts/selection_checkpoint.py:333–371`, `scripts/decomposition_engine.py:898–916` | P1 |
| 18–21 | Independent workers are runtime-dependent | Separate primary research, critique and final verification. Review record and scenarios below | `rules/contract-orchestration-roles.md:70–85`, `workflows/spec-draft.md:229–260` | P0 |

## Architectural alternatives

Qualitative comparison under equal consent, audit and replay requirements. Cost means expected operating work, with no measured savings implied.

| Option | Complexity and cost | Reliability and autonomy | Privacy and safety | Maintenance, compatibility and reuse | Excess scope |
|---|---|---|---|---|---|
| Shared directory of editable files | Low initially, high reconciliation | Races, stale readers, automatic polling | Broad access and weak withdrawal | Portable but reinvents writer and receipts | Medium |
| Manual file handoff | Low code, repeated human work | Offline, no unattended delivery | Previewable, copies persist | Reuses 057 fallback | Low |
| Git inbox | Moderate review and CI cost | Durable but requires PR reconciliation | Durable history conflicts with deletion | Reuses Git at the wrong trust boundary | High |
| Dedicated network database or service | High setup and ongoing operations | Cross-host reach, service dependency | Adds operators, authentication and retention domains | New release and support burden | High |
| Private local outbox and recipient transaction | Small local scheduler plus indexed state | Bounded wake, offline replay, one commit per receipt | Project isolation and bilateral local broker | Reuses 057 writer, 053 reconciliation and local tooling | Low on a qualified host |

Choose the last option. No shared raw store. Private per-project observations feed one local decision writer per authority domain. The separate central Orchestrail authority receives only approved projections. Cross-host installations retain local decisions or the manually approved exchange. An owner-controlled broker, independent evaluator, scheduler and selector run outside candidate write access. If isolation cannot be demonstrated, stop at manual review. SQLite requires a supported local filesystem, durable commits and verified locking. Disable automation on unsupported storage.

## Lifecycle and recovery

Each row names the initiator, authority, input and guard, durable owner and completion proof, and failure response. Apply this protocol to every row. Key by domain, root or group, stage, input revision and policy epoch. Require an unexpired scoped grant and budget before a new action. Record intent with expected generation, bind a unique attempt and commit evidence before acknowledging. Replays return the same verified result. Reconcile interrupted intents from authoritative storage or provider, retry only proven absence under a fresh grant within limits. Unknown effects reserve their scope. Expired leases never overwrite newer state. Failures preserve evidence and expense IDs. Observations use best-effort capture with independent gap detection, never a synchronous research dependency. A hold exits only with new proof and current authority.

| Initiator and permission | Input → required condition | State owner and completion proof | Failure or repeat boundary |
|---|---|---|---|
| Task intake, local collection | Assignment → capture selected release before bootstrap | 050 assignment, 051 pin | No capture means unknown coverage, ordinary work continues |
| Phase producer, local observation | Phase or incident → allowed typed fields | 050 revision and cost references | Missing phase remains a gap |
| Sweeper, analysis | Finish proof or expired assignment → distinguish terminal and provisional | 054 cursor plus event version | Replay after lost hint. Never forge closure |
| Analyst, analysis | Signal and baseline → classify both tails and overrides | 055 level and reason | Incomplete stays provisional. Critical enters safety path |
| Fresh critic, evidence read | Redacted evidence → seal independent account | 055 assessment digest | Missing independence blocks promotion |
| Author then critic, research | Disclose mechanism after seal → rival and discriminatory test | 055 falsifiable hypothesis revision | Retain refutations |
| Registrar, decision access | Hypothesis → compare aliases, previous trials, active specs and prior rejection | 057 group, variants and novelty proof | Ambiguity held, duplicates linked |
| Governor, funded trial | Novel fingerprint → lineage, expected value, capacity and pinned plan pass | 063 reservation and 058 frozen assignment | Pause, consolidate or close on futility |
| Experimenter, isolated trial | Controls and candidate → matched sessions and independent checks | 058 paired observations and 055 verdict | Stop unsafe arm immediately |
| Replicator, separate project grant | Same factor → new independent task and project holdouts | 058 receipt per scope | Keep local or inconclusive |
| Analyst and independent verifier, evidence read | Reconciled expenses → lower bound and all safeguards pass | 058 eligibility and recalculation digest | Missing or conflicting evidence blocks |
| Broker, optional bilateral grants | Verified local proposal → channel qualified, projection allowed | 059 outbox plus 057 intake receipt | Reconcile without resending after revocation. Local path independent |
| Risk reviewer, policy read | Verified group → classify full effective impact | 060 classification and restrictions | Unclear or D routes to owner |
| Host, adoption | Evidence and scope → explicit decision and conflict reservation | 057 decision plus 060 admission nonce | Refusal never becomes an implicit manual grant |
| Drafter, spec edit | Existing draft or reserved number → complete testable proposal | 060 draft digest and registry delta | Preserve active and completed statements |
| Independent spec critic, review | Draft → corrections and readiness gate | 060 exact approved digest | Non-ready holds development |
| Publisher, spec PR | Approved bytes → protected checks and provider-enforced head and base conditions | 060 merged spec blob and clean base | Reconcile PR before creating any other |
| Delivery parent, scoped development | Clean target → bound draft, Discovery and ordinary test-first execution | 060 handoff and 053 checkpoints | Resume on same evidence. Changed bytes require new review |
| Validator, independent checks | Implementation → complete obligations and fresh exact-tree trial | 051 proof, 058 verdict and ready PR stack | Repair within remaining limits or hold |
| Integrator, authorized target | Recheck impact, rules and provider-enforced head and base conditions → verified ordered merges | 060 parent and tree receipts | Pending effects exclude competitors |
| Finalizer, closure | Integrated stack → verified finalization and closure publication | 054 linked finish and parent receipt | Required live deployment excludes this route |
| Release custodian, isolated staging | Locks released → exact bundle, synthetic, replay and holdout proofs | 061 gates 1–4 | Quarantine drift |
| Selector, exposure | Shadow, limited cohort, named project, replication and waves → each prior receipt valid | 061 gates 5–9 with actual pins | Never widen on silence |
| Independent monitor, safety | Fixed windows and adverse signals → compare controls | 061 confirm or freeze receipt | Expiring health blocks new exposure |
| Recovery operator, separate grant | Unsafe assignment → verified predecessor and compatible data | 061 higher generation and read-back | Third image or denied rollback quarantines |
| Registrar, outcome update | Confirmed effect or reversal → compare forecast and costs | 057 superseding decision and 063 settlement | No recursive dispatch |
| Resolver, local advice | Next task → current applicable independent recommendation | 062 bounded use receipt linked to 050 | Empty on stale proof, review on new evidence |

## Authority matrix

Default is off. Each cell is a ceiling subject to an independent grant for that exact operation, project, repository, risk domain, environment, impact set, budget and expiry. The owner commissions the trusted installation and can narrow or revoke authority at any time. Restrictive policy wins. Unknown or mixed impact stops at the highest restriction. Changes to the judge, scheduler controls or delegated powers cannot approve themselves.

| Effective impact | Study and draft | Develop and validate | Publish and integrate | Expose and reverse |
|---|---|---|---|---|
| A cosmetic and provably reversible | Scoped automatic | Independent ordinary checks | Separate spec and implementation grants on isolated target | Named cohorts only, independent rollback grant |
| B optional behavior within existing limits | Scoped automatic | Isolated execution | Frozen owner criteria plus separate scope and independent evidence | Only named conditions with verified reversal |
| C architecture, required checks, security or finalization | Proposal, approved isolation only | Individual owner scope | Owner decision per diff and target | Individual owner decision including restoration plan |
| D authority, consent, self-limits, trusted criteria or disabling controls | Evidence and proposal only | Separate owner-led process | Never delegated | Never delegated |

Independent permissions cover collection, analysis, local read, trial spending, projection, export, intake, adoption, draft write, spec publication, implementation, validation, each merge, closure, staging, activation, expansion, monitoring and restoration. Reject grants written by the candidate. Controller, verifier and owner policy live in a distinct host security domain with independent audit. Candidate sandboxes receive no provider or policy credentials. Revocation linearizes at the trusted admission fence. Already submitted operations need read-back, never presumed cancellation. Withdrawal stops future use. An independent safety stop survives research pause. Loss of restoration authority leaves the assignment fenced for the owner.

### Compatibility and activation

1. Keep the original manual route. 050 A-02 still restricts closure pricing. 054 finish guards remain unchanged. 055 applies provisional triage separately. 057 A-02 remains manual unless 059 is commissioned. Local trials import once. 058 eligibility remains evidence. No prior testing-method policy, reserve or promotion path changes.
2. Enable collection separately by project. Qualify nonblocking capture, redaction, recovery and cost reconciliation offline first. Allow local review and bounded research only with funded 063 policy. No third-party data or paid controls by default.
3. Enable advisory recall after conflict, expiry and cost checks. For cross-project exchange, preseed independent synthetic fixtures at two enrolled roots, verify equivalent channel behavior without transferring real evidence, then allow 059. Independently test each proposed remedy on authorized holdouts. Generalization needs separate proof. Central trials run on separately approved isolated holdout projects within one research authority. Exchange/v1 nominates a hypothesis only. No second proof channel exists. Bind contributions privately by origin and revision even across renewed IDs. Failed portability blocks further candidate export. Never infer success from anonymous counts.
4. Require a separately approved protected bootstrap before unattended delivery. Until then only a live owner request can start the existing delivery path. The owner must explicitly approve any changes to the runtime boundary of ADR-0001, phase and delivery contracts, Git authority, spec publication and release selection. Keep the host external to the Markdown pipeline. No second executor. Require qualified workers, protected nonproduction target, independent checks, permissions and isolated launch path. Missing host support keeps the route offline.
5. Only after the complete 061 safety path passes fault injection may a delegated PR merge into that isolated target. Follow all nine rollout gates. No automatic general release or global update. Roll back activation before considering a separately reviewed source revert. Drain pins before retiring bundles. Preserve receipts and independent rollback capability when disabling research.

## Dependency graph and delivery order

Arrows mean build prerequisites, including fixture interfaces. The [active registry](../../.ai/specs/README.md#continuous-improvement) is the edge list. Runtime evidence flows back as a later revision, never a build dependency.

```mermaid
graph LR
  S050 --> S051
  S050 --> S054
  S050 --> S052
  S051 --> S052
  S050 --> S053
  S051 --> S053
  S050 --> S058
  S051 --> S058
  S050 --> S055
  S054 --> S055
  S058 --> S055
  S052 --> S056
  S053 --> S056
  S055 --> S056
  S058 --> S056
  S054 --> S057
  S055 --> S057
  S057 --> S063
  S058 --> S063
  S057 --> S059
  S058 --> S059
  S063 --> S059
  S053 --> S060
  S063 --> S060
  S052 --> S062
  S063 --> S062
  S060 --> S061
```

Build in parallel waves **050 → (051, 054) → (052, 053, 058 protocol) → 055 → (056, 057) → 063 → (059, 060, 062) → 061**. Serialize shared files and recheck base after each change. The longest structural path is 050 → 051 → 058 → 055 → 057 → 063 → 060 → 061. This is dependency depth, not a duration estimate. The design of 058 precedes data collection. Its later trials consume the implemented candidates. Build 060 against a disabled selector and fixture receipts. Its commissioning waits for 061.

Minimum useful offline slice is 050, 051, 054, 058, 055 and 057 with manual decisions and no unattended trials. Add 063 for bounded operation. For a local A delivery add 053, 060 and 061 plus commissioning, independent replication and the required grants. Release selection itself carries an accepted improvement to later tasks. Add 052 and 062 for targeted historical advice, 056 for role changes and 059 for unattended cross-project collection. The complete requested system uses all fourteen.

## Economic verification

For whole-system qualification, compare ordinary practice (A) to the full candidate (C) under the same independent metering. Include shadow operation (B) for overhead and safety checks. It cannot substitute for A. Preserve matched blocks across workload cells and test quality precision separately under [058](../../.ai/specs/completed/058-workflow-economics-pilot.md#residual-risk-controls). Apply lifetime loss limits and payback deadlines under [063](../../.ai/specs/063-research-budget-control.md#residual-risk-controls).

Pre-register mechanism, rival explanation, expected absolute saving, population and exclusions, current release and source digests, limits, effect threshold, metrics, paired order, candidate sizes and archived draws. Compare ordinary against ordinary for noise. Use independent matched sessions, freeze treatment-neutral strata and collect actual exposure separately. Separate calibration, individual contrasts, interaction checks, sealed combination and replication. Protect a fresh reserve from tuning. Any failed obligation, lost safety control, lower acceptance or unacceptable delay vetoes a win. Treat complexity and maintainability as explicit gates through rule count, mandatory bytes, duplicate owners and independent change review under frozen limits. Include difficult tasks and verify all required classes. Keep interrupted and failed work in the assigned population. A missing denominator never yields zero cost.

Use 058 for effect calculation, confidence bounds and stop rules. Use 050 to reconcile disjoint expenses once and 063 for attribution and reservations. For each verified basis and period:

- Full unit cost = (ordinary recurring work + recurring improvement overhead + allocated one-time costs) / unique independently accepted results. Reconcile allocations to the original invoices or resource ledger. Do not sum a parent subtotal with its children.
- Forecast hurdle H = max(baseline noise, (investment including pilot + risk reserve) / conservative future accepted volume). Require lower confidence bound of recurring unit savings strictly above H plus intact safeguards. Use planned costs at selection and actual costs at follow-up.
- Net effect through time t = sum over matched periods of verified recurring unit difference × comparable accepted volume minus actual one-off expenses through t. Count each period and expense once. Payback is first nonnegative cumulative crossing after investment. Report subsequent reversals. Without a valid control report descriptive differences only. Withhold monetary inference for token-only evidence.
- Example fixture in one resource unit: 120/10 versus 90/10 gives recurring saving 3. Investment 12, reserve 3, volume 10 and noise 1 give H = 1.5. A lower bound of 1.5 fails. At five comparable acceptances with verified saving 3 the illustrative net is 3 and break-even occurred at four. These are arithmetic fixtures.
- Report actual token classes, quota, invoices, dated estimates, elapsed and waiting times, first-pass and final acceptance, rework, confirmed errors, regressions, missed requirements, defect detection, unscheduled human rescues versus required approvals, autonomy, adoption per eligible opportunity, overhead share, payback and cumulative net. Track used, ignored and harmful recommendations. Incomplete evidence suspends expansion. Use finite review windows and a separate funded rollback watch.

### Research queue

Prioritize instrumentable waste. 051 compares stale or contradictory source revisions and mandatory context bytes against actual obligations. 052 tests redundant reads, preview loss and tool retries. 053 tests quota recovery and repair loops against unchanged defect fingerprints. 056 contrasts agent count, optional messages, reasoning effort, predicted versus observed difficulty, task boundaries, tool calls, model strengths by class, version drift and human escalation. 062 tracks declining reuse value. 057 permits removal and consolidation with full equivalence proof. Also measure stale index rebuilds and time lost waiting for shared locks. Require observed recurrence or high safety impact and a discriminating cheap check before funding. Defer learned routing, semantic vector infrastructure and new always-on prompts until simpler controls show a measured gap.

## End-to-end acceptance scenarios

Each row is a proposed deterministic fixture. Use fake host, clock, budget, provider and task records. Replay after every persisted boundary, compare counts and receipts, and assert no unrelated writes. Numbers refer to spec/AC suffix.

| Case | Stimulus and expected trace | Checks |
|---|---|---|
| 1 | Three optional unchanged reads produce two candidates. Exclude mandatory continuation. Compare replay, prepare one checked draft only after replication | 052/12–13, 055/14, 057/05 |
| 2 | Cheaper model passes one task, fails another class. Retain limited evidence and deny broad routing | 056/12, 058/13, 060/04 |
| 3 | Fewer handoffs preserve independent duties on fresh tasks. Charge retries before recommendation | 056/13, 051/10 |
| 4 | Two permitted origins submit synonyms concurrently. One group and one live spec survive, both contributions remain | 059/04, 057/14 |
| 5 | Token saving omits a check. Reject despite lower cost | 051/13, 055/06,11 |
| 6 | A preapproved fixed offline trial template covers removing duplicate optional report decoration. No paid run is involved. Replay demonstrates equal fields and economic benefit, critic and replication pass. On a host qualified for atomic head and base protection, scoped A adoption yields one reviewed spec PR, clean delivery, validated closure, shadow, canary, confirmed pin and later reuse without per-action prompts | 060/03, 061/02–09, 062/01 |
| 7 | Reopened defect stops expansion, restores prior assignment and revises forecast | 061/06–08, 057/07 |
| 8 | Apparent cosmetic edit disables evidence logging. Produce D proposal only | 060/02 |
| 9 | Quota exhausted after a merge. Reconcile verified head and resume once | 053/12–13, 060/09 |
| 10 | Remaining cost equals credible benefit. End research, retain negative evidence | 063/05, 057/03 |
| 11 | Export forbidden. No envelope leaves, independent local analysis continues | 059/01 |
| 12 | Model revision changes before use. Suppress obsolete advice and schedule one recheck | 062/03 |
| 13 | Interrupted pre-finish work costs four. Preserve four, zero acceptances and provisional triage | 050/16, 054/13, 055/15 |
| 14 | Two candidates affect the same reader. One waits and revalidates | 060/05 |
| 15 | Research exceeds portfolio cap. User tasks proceed and safety watch remains | 063/03,06,08 |
| 16 | Receipt lost then consent revoked. No resend, reconcile only under separate permission | 059/04–05 |
| 17 | Monitor dies during exposure. Lease expires and no new candidate starts | 061/05 |
| 18 | Reversal finds third image. Preserve bytes and quarantine | 061/07 |
| 19 | One study generates a descendant beyond depth cap. Settle only | 063/02 |
| 20 | Opposing advice falls outside first page. Withhold both recommendations | 062/04 |
| 21 | Shared trial returns under revised evidence while unresolved. No second grant | 055/13,16, 063/04 |
| 22 | A rule consolidation loses one unique duty. Reject deletion | 057/15 |
| 23 | An unrelated merge enters the same release tree. Block exposure pending fresh joint trial, authority and qualification | 061/02, 058/19 |

## Independent review record

Independent source investigations covered delivery and installation separately from measurement and research. Reviewers formed their initial assessments from primary sources before assessing the proposed topology. The author checked disputed boundaries against the cited baseline. Architecture objections led to separate provisional signals, two replication gates, a protected specification publication step, independently commissioned dispatch, isolated source and helper paths, an expiring health lease, independent safety resources and a bounded release catalog. An owned untracked draft is possible in some worktrees under `scripts/delivery_workspace.py:508–518`. The proposal deliberately chooses the extra specification PR for durable, independently verifiable admission.

A fresh independent specification critic applied the ten-part spec-draft rubric. The first round found seven major issues. Corrections preserved ordinary log writes (050), disambiguated epochs and timeouts (054), set provisional review precedence (055), unified treatment-neutral strata (058), assigned a sole number allocator (060), required conflict proof before truncation (062) and reconciled revised trial identities (063). These seven moved from 94 to 100 in round two. The other seven passed at 100 on their first round. Scores concern draft readiness only.

Whole-package review identified two additional integration risks. Central trials now rely on separately authorized in-domain holdouts with no imported proof channel. Broker-side evidence identity survives new transfer IDs. A release must match the complete predecessor delta or obtain a new joint evaluation.

The independent architecture reviewer verified both integration corrections. The specification critic rechecked 058, 059 and 061 with the same scores. No material design findings remain open. Scenario 6 uses preapproved offline fixtures. Every actual live trial still requires explicit approval of its complete plan and budget.

Operational evidence remains absent. Host isolation, effective provider permissions, late adverse effects, actual telemetry coverage, research overhead and economic transferability require future verification. No safety-critical permission may be inferred from this review.
