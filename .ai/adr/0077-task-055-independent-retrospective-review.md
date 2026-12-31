# ADR-0077: Decisions for Task 055 — Ordered records for independent retrospective review

## Status

Accepted

## Date

2026-12-30

## Related Task

- Task: 055-independent-retrospective-review
- Related pull request: none
- Related files: [specification](../specs/completed/055-independent-retrospective-review.md)

## Summary

Keep every step of a review in one private chain of immutable records, decide the depth of review by one ordered table, and keep critic, coordinator and experimenter apart.

## Context

`workflows/retro.md` separates observations from hypotheses, but nothing shows that a critic judged before reading the author's explanation. A forecast or a sample that is written after the result has no value as a check. The review must work offline on finished records of the delivery report, the finalization observer, the obligation coverage and the economic protocol. The run log keeps its single reader.

## Decisions

### Decision 1: A chain of immutable files proves the order

**What was decided**

Each record is one file with the next number and the digest of its predecessor. Files are installed without replacement. A staging file that a crash leaves is ignored and never read as a record. A later step is accepted only when the journal already holds the earlier step that it names. Every operation returns the head digest and accepts an expected head.

**Why**

A time field in one replaced file can be edited and shows only the latest state.

**Alternatives**

One replaced state file, or new fields in the event registry of the observer.

**Consequences**

The chain cannot prove what happened outside it. The owner of the files can write a new chain or remove the last records. A copy of the head digest elsewhere makes that visible. The guide states these limits.

**Related files**

- `scripts/retro_journal.py`
- `scripts/atomic_filesystem.py`

### Decision 2: Depth, permission and confidence are three results

**What was decided**

One table with seven rows covers every combination of seven facts, unknown values included. It gives the depth only. Eligibility for a trial, the grant for a trial and the conclusion have their own rules.

**Why**

A deep review must not look like a permission, and missing data must not look like a good result.

**Alternatives**

A judgment by the coordinator, or one score that mixes risk, evidence and benefit.

**Consequences**

A critical fact always wins and is reported before anything is written. An unknown fact gives at least depth 2.

**Related files**

- `scripts/retro_triage.py`
- `scripts/retro_assessment.py`

### Decision 3: The trial register is separate from the event lease

**What was decided**

The trial ID comes from the digests of hypothesis, cohort, variants and criterion. The register holds the full cap until evidence settles the trial. Only a reserved trial that is proven not started is released. A started trial is settled, if necessary with an empty expense list and evidence. A settlement without a complete result accounts for the costs only and supports no conclusion.

All differing copies of one trial stay stored, and one of them is confirmed with evidence and never with a smaller spent amount. An overrun stops new admissions and starts until a new budget revision accepts the exact debt of the trial with evidence. The spent amount stays counted in full. A shared expense is listed and counted by one paying trial, and another trial only refers to it. The review does not write to the event registry.

**Why**

A new lease or a new evidence revision must not restart a trial with an unknown result or reset the budget.

**Alternatives**

Effects of the event registry, which end with one event version and know no shared budget.

**Consequences**

A later decision registry imports the rows by ID and digest and uses the same state table and functions. A conflict stops all new reservations of the project, because the spent amount is then unknown. A trial that refers to a shared expense can be settled only after its paying trial. An accepted debt makes no room under the limit, so the owner may also have to raise the limit.

**Related files**

- `scripts/retro_trials.py`

### Decision 4: Economic evidence needs a verifier from the caller

**What was decided**

The coordinator recomputes a trial through the economic view with a verifier that the caller supplies. A fixed table turns the checked report into confirmed, rejected or undecided. The command supplies no verifier.

**Why**

The review has no authenticated source of proofs. A comparison of digests shows equal bytes and not that the evidence is true.

**Alternatives**

A digest comparison in the command, or acceptance of the outcome of the report alone. A trial with one factor is never confirmatory in the economic protocol, so its outcome alone would never support a conditional conclusion.

**Consequences**

Through the command a trial ends as missing data. Rejected and positive conclusions from a trial need a caller with an owner-controlled verifier, which is a separate approval. The report is always built again from the request, because a finished one never proves that a flag is absent. A loss of the candidate that is stated without verified evidence decides nothing, but it is returned as an escalation. Two confirmed trials support a general claim only with separate evidence and holdouts and with the same candidate and comparison.

**Related files**

- `scripts/retro_review.py`

### Decision 5: Open work holds back a summary, and saved limits only fall

**What was decided**

A summary of a task is refused while the latest input of one of its events has an undecided finding, while a confirmed audit miss is open, or while a notice that the registry links to the task was reviewed without it. These states are derived from the journal and are not stored. An audit miss ends with a decision after the confirmed answer, with a later input that was already judged at least as deep, or with a withdrawal.

An event keeps the first task that a decision named. A link that is corrected later is shown and moves no cost. The budget of the cohort and `remaining_trials` are enforced for each new reservation. A later statement about the same hypothesis can lower the number of trials and never raise it.

The reading operation `decision` returns saved decisions with their digest and says whether each one still holds. It answers null when the registry cannot tell.

**Why**

A saved summary must not hide a cost or a critical fact that the journal knows. A limit that its user can state again is no limit. A later consumer needs a way to read a decision without opening the private journal.

**Alternatives**

A visible warning beside an issued summary, which a reader of the saved record never sees. A new count of trials for each hypothesis revision, which one hypothesis could renew without end. Costs that follow a corrected link, which would change issued summaries or count a cost twice.

**Consequences**

Opening an event after a confirmed miss and the operation `decision` go beyond the text of the specification without contradicting it. A changed hypothesis is needed for more trials. A journal that already holds decisions of one event for two tasks gets no summary with either task. A notice that was never taken is listed by `scan` only.

**Related files**

- `scripts/retro_review.py`
- `scripts/retro_review_records.py`
- `scripts/retro_trials.py`

## Questions and Answers

| Question | Answer | Impact on implementation |
|---|---|---|
| Does a review start an experiment | No. It checks a grant and records a reservation | No operation runs a command |
| Is a summary or draft reviewed | No | The input refuses these kinds and the scan never lists them |

## Rejected Options

- An own calculation of savings, because the economic view already owns it.
- Signed records, because they add a key procedure to an offline helper. Live use needs an owner-controlled source of authority.

## Verification

Verified on 2026-12-31 with synthetic data on macOS. Independent reviews of the whole specification found every invariant, criterion and limit met after three repair tasks. The contract validator passed with 1011 checks, 0 failures and 2 skipped, and the 1061 tests of the eight new suites passed on Python 3.13 and 3.12. The offline golden suite fails 43 of 323 tests on macOS, the same ones as before this change. Four other suites failed only in their comparison with the file count of the architecture record, which Finalization updates.

Not verified: Linux, a review with a real critic, live data, a paid trial and a real verifier.
