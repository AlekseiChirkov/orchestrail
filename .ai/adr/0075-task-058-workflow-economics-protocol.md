# ADR-0075: Decisions for Task 058 — Offline protocol for workflow economics

## Status

Accepted

## Date

2026-12-30

## Related Task

- Task: 058-workflow-economics-pilot
- Related pull request: none
- Related files: [specification](../specs/completed/058-workflow-economics-pilot.md)

## Summary

Calculate absolute savings for each accepted result in separate pure modules, expose them through one separate view of the golden report module and save private linked revisions with a small command.

## Context

`scripts/golden_report.py` compares paired cost ratios of tasks. It has no workload weights, sampling strata, shadow arm or absolute threshold. `scripts/testing_pilot.py` has fixed arms for testing methods and a protected reserve. The specification requires a separate view, whole-block resampling, exact refusal of undefined draws and unchanged existing methods.

## Decisions

### Decision 1: Five pure modules and one separate view

**What was decided**

Protocol, ledger, statistics, planning and verdict are separate standard-library modules. `absolute_savings_view` in the golden report module joins them and imports them only when it is called.

**Why**

The parts have different inputs and refusals and can be checked alone. Existing report code and its dispatcher stay unchanged. This follows ADR-0032.

**Alternatives**

One enlarged report module with a new subcommand makes every part edit released code. Extending the testing pilot would mix two studies.

**Consequences**

The joining view carries the integration risk and is tested against direct calls of every part. A digest pin of the report module needs a reviewed refresh.

**Related files**

- `scripts/golden_report.py`
- `scripts/economics_*.py`

### Decision 2: Exact deterministic resampling of whole matched blocks

**What was decided**

Draw indices come from SHA-256 of seed, stream, stratum, draw and position. One block has one multiplicity for all its cells and arms. Arithmetic uses integers and fractions, intervals use sorted nearest ranks, and one undefined draw withholds the interval. All simulations of one sample size share one nested index matrix.

**Why**

Equal inputs must give equal bytes and a replay archive. Integer sums and comparison of cross products keep nested simulation fast without another dependency.

**Alternatives**

A pseudorandom generator of the language ties results to its implementation. Float arithmetic can change a decision at an equal bound. Own nested indices for every simulation enlarge the archive by the number of simulations.

**Consequences**

Simulation errors within one size are correlated. A work limit refuses very large requests before any draw.

**Related files**

- `scripts/economics_statistics.py`
- `scripts/economics_planning.py`

### Decision 3: Exact limits for safeguards

**What was decided**

Safeguard precision uses one-sided exact binomial limits for independent matched blocks, with a correction for several safeguards. A comparative claim uses the difference of two such limits. Other designs are refused as unproven.

**Why**

Resampling a rare harm without observed events gives a zero-width limit and a false proof.

**Alternatives**

Resampling of rare events, or an absolute limit presented as a comparison of arms.

**Consequences**

Comparative claims need more independent blocks. A hard loss still vetoes adoption whatever the limit says.

**Related files**

- `scripts/economics_planning.py`

### Decision 4: Private linked revisions and document-bound authority

**What was decided**

The command checks an authority document bound to the plan digest, operations, budget and expiry. It saves each revision once with the digest of its predecessor.

**Why**

Replay must be safe after interruption, and an expired permission must stop new work without touching saved evidence.

**Alternatives**

A signed envelope as in ADR-0071 adds a key procedure to an offline helper. A subcommand of the golden dispatcher changes many pinned digests.

**Consequences**

The document does not prove who wrote it. Live use needs an owner-controlled signed authority and a separate approval of the complete plan and budget.

**Related files**

- `scripts/workflow-economics.py`
- `scripts/atomic_filesystem.py`

### Decision 5: Stage limits, portability and channel are separate facts

**What was decided**

- Only the stages confirmatory and replication can give a supported outcome. The number of treatment factors sets no limit, so a release contrast with one factor is possible. Earlier stages return `inconclusive` and a separate component support.
- An implementation tree before a merge and the exact release bundle are separate candidates with own plans, series and reports. `release_digest` has one meaning within a series, and a report about one never counts for the other.
- The register defines no worker and no recovery identity. Its assignment ID is not comparable with that of a recovery record, and a missing match is a gap.
- `failure` is a statement about the series, and `failed_arms` names the arm. Only a failure of the candidate arm counts against the candidate.
- A portability trial is a registered replication with one of the states missing, incomplete, failed or successful. A failed trial of the exact candidate disables its export for good. An incomplete one gives no credit.
- The channel input is the unchanged signed qualification statement of the transfer part. One function derives `channel_qualified` from it, and `qualification_digest` covers the complete signed statement. `export_allowed` needs a supported outcome, a qualified channel and no trial that claims a failure of the candidate, proven or not, and it grants nothing.
- An expense ID is derived from kind, project scope and reference. A response has the same ID in every project.
- `realized_net` takes entries with explicit kind, effects, expenses and evidence and returns no amount when one of them is unknown or refused. The research budget uses the same call.
- The reading gate proves ordinary reading only. Ordinary settings, handoffs and decomposition need evidence of the consumer.

**Why**

Two-arm component comparisons are diagnostics in the specification. Later parts read outcome, portability and channel for different purposes, so one shared flag would hide which condition is missing. An unsafe control arm makes a comparison invalid, but it is no evidence against the candidate.

**Alternatives**

A supported outcome for the stage single_factor turns a diagnostic without shadow arm and exact release into a recommendation. Counting every unsupported replication as failed blocks a candidate because of a missing record. A channel flag set by the caller has no evidence.

**Consequences**

A later comparison of one role needs its own confirmatory plan after its single-factor trial. A new channel statement needs a new report revision. A failed trial of a tree does not stop the bundle here, so the consumer must connect the two when it needs that. The view cannot see a trial that a caller leaves out, so the command refuses a revision that drops a listed trial.

**Related files**

- `scripts/economics_protocol.py`
- `scripts/economics_ledger.py`
- `scripts/economics_planning.py`
- `scripts/economics_decision.py`
- `scripts/workflow-economics.py`

### Decision 6: What a replication, a revision and a delivery must show

**What was decided**

A replication counts only when it repeats the frozen comparison: basis, unit, look, draws, simulations, target power, all safeguards, the delay limit and the follow-up are equal, which `comparison_digest` shows. It also needs its own project, authority, reserve and evidence, so a trial that shares an accepted proof, a coverage record, a delivery report or a provider response with the series or with a counted trial is no success, while its failure still counts.

Every revision of a series keeps the first `frozen_at` and the frozen content of its plan, which `frozen_digest` names without revision and authority. Other content needs a new series that is frozen before its own work, and any recorded work before `frozen_at` withholds support.

Every gap of a given delivery report withholds support, and once one delivery is given, so does every assignment without its own, except one with a verified zero. Without any delivery, expenses are taken as stated. No acceptance counts when two results share its proof. A larger share of harmed blocks of the candidate than of the control withholds support under every safeguard, and a larger share in one cell withholds only the broad claim.

**Why**

Two reviews of the whole specification built reports in which a plan written after its results, lost gaps of a delivery or more harm under a soft safeguard supported a saving, copied evidence widened its scope, and harm in one cell left the broad claim allowed.

**Alternatives**

Refusing every request with such a fact hides the records that show it. Counting it with a warning still supports the saving.

**Consequences**

A finished report proves that its parts agree, and never that a flag is absent. Only the view that is computed from the records shows every flag. A bill that two deliveries share is not compared, because it can be legitimate.

**Related files**

- `scripts/economics_view.py`
- `scripts/economics_decision.py`
- `scripts/economics_ledger.py`

## Questions and Answers

| Question | Answer | Impact on implementation |
|---|---|---|
| Does a result permit adoption | No. The best outcome is eligible for owner review | The verdict has no release or export operation |
| How many replications are needed | One for review of a project scope, two for central adoption | `adoption_scope` separates both |
| Does a finished report prove its origin | No. Its validator checks shape and inner relations | Consumers bind the report by digest or call the view again |

## Rejected Options

- Extending `scripts/testing_pilot.py`, because its policy and reserve must stay unchanged.
- Numerical libraries, because the standard library is sufficient and exact.

## Verification

Verified on 2026-12-31 with synthetic data on macOS. Independent reviews of the whole specification found every invariant, criterion and limit met after five repairs. The contract validator passed with 1010 checks, 0 failures and 2 skipped, and the 1033 tests of the six new suites passed on Python 3.13 and 3.12. The offline golden suite fails 43 of 323 tests on macOS. With Bash 5.3 42 of them pass, and the last one fails in the same way without this change. Four other suites failed only in their comparison with the file count of the architecture record, which Finalization updates.

Not verified: Linux, a real or paid trial, a real verifier and an owner-controlled authority. No saving of any workflow has been measured.
