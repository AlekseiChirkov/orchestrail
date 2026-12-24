## Goal
Verify attempt changes and independent recheck receipts. Compute progress, violations and remaining eligibility. Derive close, status and continuation decisions. Reject unauthenticated or missing review evidence.

## Context
- Dependencies: T-02. Read the task spec at .ai/specs/019-local-repair-and-escalation.md for exact schemas and caller semantics. C-1 through C-3 and C-11 apply throughout.
- Exclusive resources: none
- Constraints: Preserve every earlier assertion. Extend the same helper and unittest suite incrementally. Use only standard library and disposable fixtures. Never touch real Git state in tests.
- Purpose: Verify reviewed outcomes within the sequential repair policy.

## Scope
- **In scope:** Verify attempt changes and independent recheck receipts. Compute progress, violations and remaining eligibility. Derive close, status and continuation decisions. Reject unauthenticated or missing review evidence. Include C-4 split rules where required. Return shared knowledge changes to the parent.
- **Out of scope:** Other leaves, parallel admission, changing test expectations, real external calls. The final leaf may refresh only the five approved guard digests per REQ-68.
- **Target files:** scripts/repair-episode.py, scripts/check-repair-episode.py

## Steps
1. Verify attempt changes and independent recheck receipts.
2. Compute progress, violations and remaining eligibility.
3. Derive close, status and continuation decisions.
4. Reject unauthenticated or missing review evidence.

## Acceptance Criteria
- AC-22 (REQ-47, REQ-48, REQ-50) — Given a dispatched attempt with a `fix:` commit and no newer record, `outcome` exits 1 `review-required`; given no commit, a clean tree and `--worker lost`, it reports `worker-lost` with `verdict_source: unchanged-tree`.
- Require reviewed outcomes to satisfy all enumerated scenarios with exactly the stated outputs and no other effects. (covers: AC-22, AC-23, AC-24, AC-25, AC-26, AC-27, AC-28, AC-46, AC-51, interface:reservation, interface:outcomes)

## Test Plan
- **Level:** contract, integration
- **Scenarios:**
  - AC-22 (REQ-47, REQ-48, REQ-50) — Given a dispatched attempt with a `fix:` commit and no newer record, `outcome` exits 1 `review-required`; given no commit, a clean tree and `--worker lost`, it reports `worker-lost` with `verdict_source: unchanged-tree`.
  - AC-23 (REQ-49) — Given a commit after the start head that is not in `commits:`, `outcome` reports `foreign-change`; given a `feat:` commit of the attempt, the same.
  - AC-24 (REQ-51, NFR-01, NFR-02, NFR-05) — Given a recheck record resolving `T-01/F1` and adding `T-01/F2` (`important`, no `same_as`), progress is `regression`; with `T-01/F2` `same_as: T-01/F1` and `remains` for F1, `no-progress` with `repeats: ["T-01/F2"]`; with F1 resolved and nothing new but verdict NEEDS WORK, `progress`; running every subcommand twice gives byte-identical stdout, the fixture tree's bytes, modes and mtimes and `.git` are unchanged, no module of `socket`, `http`, `urllib`, `ssl` is imported, and stderr lines contain no finding title.
  - AC-25 (REQ-52, NFR-03, NFR-04) — Given a `rejected` local attempt and a policy authorizing escalation, `next_action` is `classify`; with `no-change`, `reserve-escalated`; without a policy file, `close_line` ends `exhausted | local`; given a 1,048,577-byte draft, exit 2 `input-too-large`; given Python 3.10 (version guard imported by path), exit 3.
  - AC-26 (REQ-53, REQ-54, REQ-57) — Given a `rejected` escalated attempt, `exhausted | escalated` with `next_action: stop`; given `--worker blocked --blocker repair-scope`, `stopped | worker-blocked-repair-scope`; given `--worker provider-stopped`, `stopped | provider-stopped`; given a lost worker and a dirty tree, `stopped | worker-lost-dirty`; given an attempt commit, the leaf note `verification: review T-01 check none — blocked` after the answered entry and `blocker: verification check test could not complete — x`, outcome `recheck-blocked`; given a `none — helper-error` entry instead, `recheck-unrecorded`; given a `provider-limit` cancellation, `close` prints `- T-01.E1 | closed | stopped | provider-stopped`; and the rule holds the C-5 `Provider:` verbatim line.
  - AC-27 (REQ-55) — Given the exact DONE recheck and its matching DM-20 result receipt, `outcome` reports `accepted`, progress `resolved` and `close_line` `- T-01.E1 | closed | accepted | recheck-done`.
  - AC-28 (REQ-58, REQ-59, REQ-60) — Given an open episode with every dispatched outcome recorded and matching DM-4 outside resolution and canonical close evidence, `status` reports `close`/`resolved-outside`; a bare status change does not; given instead a dispatched attempt with a `fix:` commit, no `OUTCOME` and a newer DONE record, `status` reports `outcome`; given a dispatched attempt without commits, `dispatched-pending`; with `ORCHESTRAIL_REPAIR_POLICY=off`, `status` exits 4 and the state file is unchanged, and after unsetting it `status` reports the same slots as before; the rule's step 0 names Step 0 items 1–4, and the resume table maps confirmed-ended `dispatched-pending` to `outcome --worker lost` and stops if ownership is unknown.
  - AC-46 (REQ-47, REQ-55, REQ-79) — Given a valid, newly published DONE recheck from the durable check handoff of a repaired candidate with the answered review as its prior, WHEN `outcome` runs, THEN it emits `accepted`. Change only the recheck's head, sequence or prior and recompute its record and notes digests, THEN `outcome` refuses `review-invalid` and emits no accepted terminal.
  - AC-51 (REQ-55, REQ-79, REQ-82, REQ-85) — Given two valid same-head review records with an equal prior, WHEN only one matches the durable receipt of the dispatched Validator, THEN only that one may be accepted. Given atomic state complete but the original shared return missing, THEN status does not allow step 4.4 until the bound original terminal response is recovered and its exact shared effects are reconciled. If that response is permanently unavailable, there is no release. Given a known-ended partial close with a canonical retry marker, THEN the replacement is journaled under the next close sequence, with prior dispatch files intact.
- **Command:** python3 -I scripts/check-repair-episode.py
