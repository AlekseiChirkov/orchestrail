## Goal
A record-backed retroactive row is authorized only through the existing pinned-revision derivation, single-use, reachability and ancestry checks, and a local journal that disagrees with the record is refused.

## Context
- Dependencies: T-02
- Constraints: The retroactive rows reach `check_composite_bindings` only through the `evidence` argument in the shape `persisted_decisions` returns, never through the synthesized journal; `revision_in_integration` stays unchanged and the caller adds the diagnostic naming the missing commit or branch.
- Reason: One component: retroactive-row authorization and journal/record reconciliation.

Off-limits: The check on active tasks is unchanged; no existing assertion of `scripts/check-phase-finalize.py`, `scripts/check-finalization-safety.py`, `scripts/check-finalization-workflow.py` or `tests/state-tool.py` is edited, removed, skipped or weakened; `test_completed_task_directories_still_conform` is not narrowed; `scripts/sync.sh` and `.ai/context/finalization/` are not touched; `.claude/` is not touched; the finalization-path behavior of specification 037 is unchanged; no integration note, decision or `## Spec Sync` text of a completed task is hand-edited; no Git write command is run by the helper or the validator.

## Scope
- **In scope:** Validator checks retroactive rows from the record.
- **Out of scope:** Composite binding rows (T-02), export, closure, rule text.
- **Target files:** scripts/finalization_evidence.py, scripts/check-finalization-record.py

## Steps
1. Add failing tests first, including the naive-synthesis case from the spec Notes: a decision id also present in another task's record or journal, a revision missing from the clone, a derivation at the pinned revision that differs from the note's digest, and a journal whose retroactive rows differ from the record; each must fail against a synthesis that puts `retroactive_bindings` into the journal.
2. Build the `evidence` attestations from the record's `retroactive_bindings` rows with `task_name` bound to the directory name and no machine path comparison.
3. Scan other tasks' records (cached once per run) next to the existing journal scan for the single-use rule.
4. Compare record rows with a local journal's retroactive rows as unordered sets without `project_root`; a journal without retroactive rows does not conflict; refuse with `composite-incomplete` naming both sources.
5. Add the diagnostic for a missing commit or base branch around the unchanged predicate and run the suites unchanged.

## Acceptance Criteria
- Given a record-backed retroactive row, when its decision id also appears in another task's record, or its revision is missing from the clone, or the binding derived at the pinned revision differs from the note's digest, then the check fails naming the cause; otherwise it passes (AC-04, REQ-07, REQ-08, REQ-22).
- Given a journal and a record whose retroactive rows differ, then the check fails naming both; a journal without retroactive rows does not conflict (AC-05 first half, REQ-09).

## Test Plan
- **Level:** unit and integration (disposable repositories with real commits and records); contract level is the refusal reasons; smoke is inapplicable until T-07
- **Scenarios:**
  - Decision id in another record -> refused naming the cause
  - Revision absent from clone / base branch absent -> refused naming the missing object
  - Digest at pinned revision differs -> refused
  - Journal vs record retroactive rows differ -> refused naming both; empty journal rows -> no conflict
  - All conditions satisfied -> pass
- **Edge cases:** Row order, duplicate decision ids, `task_name` mismatch, multi-repository composite, branchless composite revision, base branch ref missing.
