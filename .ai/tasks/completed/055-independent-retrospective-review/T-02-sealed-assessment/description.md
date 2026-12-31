## Goal
Let a critic judge redacted facts first, require a testable rival explanation and reach one of nine conclusions by an ordered table.

## Context
- Dependencies: none
- Constraints: Python 3.11 standard library with annotations. Exact integers and Fraction for every amount. Synthetic, offline fixtures with an injected time and no waiting. English files without planning identifiers. Check the type of every container and key before use, and validate before copying, sorting or hashing. Invalid input raises only `ValueError`, and no message contains an unchecked value. Unknown is never zero, absent or permission, and only `True` counts as an answer of a verifier. A result shares no mutable part with its input, and its reasons do not depend on the order of the input. The check of a finished record derives its reasons again and names in its docstring what it takes as stated. No path check raises to the caller of an operation. Each changed expectation of an existing test gets a line `tdd: test amended` with its reason. Exact record shapes, tables, reason codes and worked examples are in the parent state under Solution Design → Decision.
- Reason: Independence, falsifiability and the wording of a conclusion are judged on plain records before any budget or storage exists.
- Exclusive resources: none

Off-limits: No trial, model call, live review, paid run, network access, live data, deployment or edit of installed copies. No access to the run log, its store or a loader dataset, and no change to `workflows/retro.md`. No change to the modules, records or results of the delivery report, finalization observer, obligation coverage and economic protocol. No review of a report, summary or draft, and no rewrite of a closed task, a saved record or an earlier judgment. No permission, adoption, release or specification number granted by a result. No float in a decision and no new check in the frozen validator inventory.

## Scope
- **In scope:** Facts packet, critic seal, disclosure check, rebuttal, hypothesis with rival and predictions, test selection, scope checks and the conclusion table.
- **Out of scope:** Depth, budgets, trial states, storage, dispatch of a critic and commands.
- **Target files:** scripts/retro_assessment.py, scripts/check-retro-assessment.py

## Steps
1. Create `scripts/check-retro-assessment.py` with one saving, one failure and one ordinary example.
2. Build the packet from an allowed field list. Replace arm labels by neutral ones, leave out cause, author, hypothesis, proposed fix and depth, and list the names of withheld fields.
3. Validate `critic_seal`. Refuse a different packet digest, a critic who is also author, coordinator or experimenter, and a declared exposure.
4. Accept a disclosure only for the draft bytes whose digest was fixed with the input. Accept a rebuttal only as a new record that names the seal digest and leaves the first judgment unchanged.
5. Validate `review_hypothesis`: mechanism, one factor, forecast, rejection condition, safeguards, strongest rival, stop rule, cap and predictions for each candidate test. Compute its digest only from the fields that the design lists, so that new evidence, a new name or another cap gives the same digest.
6. Require the checks cache, model, workload and omitted duties for a win, and symptom and earliest reproducible cause for a failure.
7. Select the cheapest test whose predictions differ between author and rival and whose cost fits. Without one return `no_distinguishing_test`.
8. Check a general claim: an untouched task for a practice, and also a separately authorized second project for a claim across projects. Implement `check_generality` over the subjects of two confirmed trials.
9. Implement `conclude(facts)` as the ordered conclusion table and return status, verification and every reason.

## Acceptance Criteria
- A general claim is refused with `untouched_task_missing` when its task was used before, and a claim across projects with `second_project_missing` until a separate authorization for that project is given. (covers: AC-04)
- Two confirmed trials that share an ID in `evidence_ids`, use a used holdout family, or differ in candidate, comparison or cells do not support each other, each with its own reason. An equal project or authority is refused across projects only, and another control is a named gap. (covers: AC-04, interface:sealed-assessment)
- The packet for a saving that skips a mandatory review holds facts and criteria only. After the seal the conclusion is `refuted` with `mandatory_safeguard_lost`, whatever the saving is. (covers: AC-06)
- For a cheap success with a possible cache effect the hypothesis is accepted only with a warm and cold test in which author and rival predict different results, and only with the digest of an earlier seal. (covers: AC-14)
- The nine conclusions are each reached by one example. A missing critic gives verification `unverified` and never a positive conclusion, and equal inputs give equal digests. (covers: interface:sealed-assessment)

## Test Plan
- **Level:** unit, contract
- **Quick command:** `python3 -I -B scripts/check-retro-assessment.py` (target below 10 seconds for the whole suite)
- **Scenarios:**
  - AC-04 → A general claim is refused with `untouched_task_missing` when its task was used before, and a claim across projects with `second_project_missing` until a separate authorization for that project is given.
  - AC-04, sealed-assessment → Two confirmed trials that share an ID in `evidence_ids`, use a used holdout family, or differ in candidate, comparison or cells do not support each other, each with its own reason. An equal project or authority is refused across projects only, and another control is a named gap.
  - AC-06 → The packet for a saving that skips a mandatory review holds facts and criteria only. After the seal the conclusion is `refuted` with `mandatory_safeguard_lost`, whatever the saving is.
  - AC-14 → For a cheap success with a possible cache effect the hypothesis is accepted only with a warm and cold test in which author and rival predict different results, and only with the digest of an earlier seal.
  - sealed-assessment → The nine conclusions are each reached by one example. A missing critic gives verification `unverified` and never a positive conclusion, and equal inputs give equal digests.
- **Edge cases:** nested author text in an allowed field, renamed arm label, equal predictions, two tests of equal cost, test above the remaining budget, unknown check state, critic equal to author, changed draft bytes, empty objection, forecast changed after the seal, a list, number, null, boolean or nested object in place of each container, key and ID, a boolean as a count, a repeated key, a lone surrogate, a change of the input after the call, rows in reversed order

### Deferred to the final check of the specification
Full contract validator, `scripts/check-run-tests.py`, `scripts/check-lint-instructions.py`, `scripts/check-context-tiering.py`, `scripts/check-gen-docs.py`, `scripts/check-deploy-skills.py`, `scripts/check-install.py`, `scripts/check-capture-output.py`, `scripts/check-context-pack.py`, `scripts/check-delivery-cost.py`, the suites of the observer and of the economic protocol, the source guard with its regression suites and all new suites on Python 3.12. Run them once after all leaves and report them as not run until then.
