## Goal
Resolve slots, constraints and escalation evidence. Bind contracts to frozen paths, context, policy and model reports. Check dispatch, cancellation, stage boundaries and status. Prove limits and no substitution across refusals.

## Context
- Dependencies: T-01. Read the task spec at .ai/specs/019-local-repair-and-escalation.md for exact schemas and caller semantics. C-1 through C-3 and C-11 apply throughout.
- Exclusive resources: none
- Constraints: Preserve every earlier assertion. Extend the same helper and unittest suite incrementally. Use only standard library and disposable fixtures. Never touch real Git state in tests.
- Purpose: Verify attempt reservation within the sequential repair policy.

## Scope
- **In scope:** Resolve slots, constraints and escalation evidence. Bind contracts to frozen paths, context, policy and model reports. Check dispatch, cancellation, stage boundaries and status. Prove limits and no substitution across refusals. Include C-4 split rules where required. Return shared knowledge changes to the parent.
- **Out of scope:** Other leaves, parallel admission, changing test expectations, real external calls. The final leaf may refresh only the five approved guard digests per REQ-68.
- **Target files:** scripts/repair-episode.py, scripts/check-repair-episode.py

## Steps
1. Resolve slots, constraints and escalation evidence.
2. Bind contracts to frozen paths, context, policy and model reports.
3. Check dispatch, cancellation, stage boundaries and status.
4. Prove limits and no substitution across refusals.

## Acceptance Criteria
- AC-02 (REQ-03, REQ-07, REQ-40, REQ-41) — Given R1 after `open`, a valid draft, `classify` (which reports `eligible: true` although one location is the frozen `tests/test_a.py`) and `reserve --slot local`, then the contract has every DM-8 field, `allowed_paths` is `["src/a.py"]`, `frozen_tests` is `[tests/test_a.py with its digest]`, `report_forms` is `["GREEN"]`; given a new untracked `tests/test_b.py`, `check --stage red` gives `stage_paths: ["tests/test_b.py"]`; given an edit to `src/b.py`, `check --stage green` reports `scope-exceeded`; given a clean tree, `nothing-to-stage`.
- Require attempt reservation to satisfy all enumerated scenarios with exactly the stated outputs and no other effects. (covers: AC-02, AC-03, AC-04, AC-14, AC-16, AC-17, AC-19, AC-20, AC-36, AC-40, AC-45, AC-54, interface:eligibility, interface:reservation)

## Test Plan
- **Level:** contract, integration
- **Scenarios:**
  - AC-02 (REQ-03, REQ-07, REQ-40, REQ-41) — Given R1 after `open`, a valid draft, `classify` (which reports `eligible: true` although one location is the frozen `tests/test_a.py`) and `reserve --slot local`, then the contract has every DM-8 field, `allowed_paths` is `["src/a.py"]`, `frozen_tests` is `[tests/test_a.py with its digest]`, `report_forms` is `["GREEN"]`; given a new untracked `tests/test_b.py`, `check --stage red` gives `stage_paths: ["tests/test_b.py"]`; given an edit to `src/b.py`, `check --stage green` reports `scope-exceeded`; given a clean tree, `nothing-to-stage`.
  - AC-03 (REQ-04, REQ-08, REQ-62) — Given an episode with a non-cancelled local attempt, then a second `reserve --slot local` exits 1 `slot-exhausted`; after an escalated attempt, `reserve --slot local` exits 1 `slot-order`; given a contract file for `A3` without a line, the next `next_attempt_id` is `A4`; given the ledger copied to a fresh clone without `repairs/` and every episode closed, `status` still counts the slots from the lines.
  - AC-04 (REQ-05, REQ-06) — Given a policy with `start: escalated` and an entry for `claude`, then `status` reports `reserve-escalated` first; given no policy file, `reserve-local`; and the helper's records contain no key named `probability`, `cost`, `saving` or `duration`.
  - AC-14 (REQ-27) — Given a `missing-context` finding, `reserve` without `--context-answers` exits 1 `context-answer-missing`; with an answer whose `source` is empty, the same; with a cited answer, the contract's `context_answer` equals it.
  - AC-16 (REQ-31) — Given the save function of spec 015 run on a contract whose final file exists with other bytes, the result is `conflict`; and the rule holds the C-5 `Saving:` verbatim line.
  - AC-17 (REQ-32, REQ-33, REQ-34) — Given a `RESERVED` line without a follow-up, `status` reports `stop`/`dispatch-unknown`; with a DM-4 `repair-cancel: T-01.E1.A1 — not dispatched (source: user)` line, `status` reports `cancel` and `cancel --reason owner-confirmed-undispatched` exits 0 with a `CANCELLED` line; without that line the same `cancel` exits 1 `cancel-unauthorized`; given two `spawn-refused` cancellations in the local slot, `status` reports `close` and `close` prints `- T-01.E1 | closed | stopped | dispatch-refused`; and the rule's step 9 appends the `dispatched` line immediately after an affirmative worker-start acknowledgement and, for an effort refusal, states the DM-5 rejection line and `session.parameter: "absent"`.
  - AC-19 (REQ-42) — Given a reserved attempt and a changed byte in `tests/test_a.py`, `check --stage green` reports `frozen-tests-changed`; given an attempt whose `test:` commit added `tests/test_b.py` and a later edit to it, `outcome` reports `frozen-tests-changed` with terminal `violation`.
  - AC-20 (REQ-43) — Given an edited description after reservation, `check` reports `contract-changed`; given a recheck record with another `contract_digest`, `outcome` reports outcome `contract-changed`.
  - AC-36 (REQ-06, C-8) — Given a policy whose `claude` entry has only `effort: high` and a synthetic spec 018 decision with `outcome: not-requested` and reasons containing `capability-unknown` and `escalation-unverifiable`, `reserve --slot escalated` exits 1 `effort-not-applied`, and `close --terminal escalation-unavailable --detail effort-not-applied` then exits 0; given a policy declaring a model and a spec 005 report with status `fallback` for it, exit 1 `model-unresolved`; given a declared model whose resolved identity equals the `--local-model` identity and no effort, exit 1 `escalation-identical`.
  - AC-40 (REQ-04, REQ-06, REQ-33, C-8) — Given a `spawn-refused` cancellation of the escalated attempt `A2`, `reserve --slot escalated` exits 0 with `A3`; given a policy whose `claude` entry has only `effort: high` and an effort decision with both DM-7 `escalation_check` booleans true, `outcome: requested` and `source: recommendation` (no raise) and a model equal to the local resolution, `reserve --slot escalated` exits 1 `escalation-identical`; given the same with `source: escalation`, exit 0.
  - AC-45 (REQ-78) — Given an opened episode, WHEN `status`, `reserve` or `outcome` receives a different valid file digest or the opposite file presence, THEN the command exits 1 `policy-changed` with no new ledger line; restoring the recorded file or its absence reinstates the same episode and slot counts.
  - AC-54 (REQ-04, REQ-05, REQ-06) — Given an authorized escalation with `start: local`, an initial direct escalated reservation refuses `slot-order`; with `start: escalated` an initial local reservation does likewise. An existing pending attempt takes precedence as `attempt-pending`; an already used slot refuses `slot-exhausted`.
- **Command:** python3 -I scripts/check-repair-episode.py
