## Goal
The task records prove the Linux baseline on history-bearing checkouts, and the architecture
memory states that `scripts/run-tests.sh` is Linux-only and reports `ERROR: Linux is required`
on macOS, instead of claiming that repaired fixtures will make it pass under the stock macOS PATH.

## Context
- Dependencies: T-15 (stack parent only).
- Constraints: Issue List #8 (important, AC-15: the Linux validator had only been run on a
  history-less copy, where the identity-ledger check cannot find its baseline commit) and #14
  (important, task review recheck finding A: `.ai/memory/architecture.md`, section "macOS native
  host support", last paragraph). Owner decision `run-tests-linux-only` (spec D-05, ADR-0043
  Decision 5).
- Reason: two knowledge-record issues with one criteria set (the delivered Linux and macOS
  status); shared group.

Off-limits: product code, tests and the validator inventory; the inventory-count sentence of the
architecture memory.

## Scope
- **In scope:** Linux validator and runner evidence on history-bearing clones of main and the
  stack tip; the architecture memory paragraph and the `scripts/run-tests.sh` component row.
- **Out of scope:** porting the runner to macOS.
- **Target files:** `.ai/memory/architecture.md`.

## Steps
1. Run the full validator in a Linux container on history-bearing clones of main and the tip;
   compare the `[PASS]` sets and require `Failed: 0` at the tip.
2. Run `bash scripts/run-tests.sh` on both clones and compare units and coverage violations.
3. Replace the stale paragraph with the Linux-only runner statement and the validated status;
   note the Linux requirement in the `scripts/run-tests.sh` component row.
4. Run the instruction lint and the architecture inventory checks.

## Acceptance Criteria
- Linux validator: tip `Failed: 0`, and main's `[PASS]` set is a subset of the tip's.
- Linux `scripts/run-tests.sh`: the tip passes every unit that passes on main with the same
  coverage violations.
- `.ai/memory/architecture.md` no longer states that `scripts/run-tests.sh` will pass under the
  stock macOS PATH and states its Linux requirement; inventory counts are unchanged.

## Test Plan
- **Level:** none for the memory text (knowledge record, no behaviour); smoke for the evidence
  (full Linux validator and runner runs). Unit, integration and contract levels do not apply to a
  knowledge paragraph; its readers are covered by the instruction lint and the inventory tests.
- **Scenarios:** history-bearing Linux runs on main and the tip; lint and inventory checks after
  the edit.
- **Edge cases:** the identity-ledger check needs history; pytest must be provisioned for the
  golden-runs unit.
