---
description: Atomic Execution Step 4 (Repair) — apply one bounded repair attempt from a repair contract, test-first
phase: atomic-execution
step: 4
reads:
  - "<task-dir>/state.md"
  - "<task-dir>/plan.md"
  - "<subtask-dir>/description.md"
  - "code"
  - "tests"
  - "git"
writes:
  - "<task-dir>/state.md"
  - "<task-dir>/plan.md"
  - "code"
  - "tests"
  - "git"
  - "run-log"
called_by:
  - "spec-run"
loads:
  schema_version: 1
  mandatory:
    - path: rules/contract-repair.md
    - path: rules/contract-repair-attempt.md
    - path: rules/bootstrap-atomic-execution.md
    - path: rules/contract-reports.md
    - path: rules/contract-output.md
    - path: rules/contract-tdd-tests.md
    - path: rules/protocol-orchestration-escalation.md
  conditional:
    - condition_id: testing_method
      condition: "method.policy == v1"
      path: rules/contract-test-method.md
      on_unknown: load
---

Invocation: `/atomic-execution-repair <path-to-atomic-description> --contract <path>`
Called by: `/spec-run` (repair loop)

Load the sources in `loads:` per `contract-loads → ## Runtime resolution` and follow `contract-repair-attempt → ## Repair attempt`. Work only in the supplied WORK_DIR on the supplied branch. Never run git.

## Guard

Require atomic-execution: complete and atomic-validation: failed in the leaf block. A status mismatch, missing contract, contract for another leaf or description.sha256 differing from the current description SHA-256 means contract-mismatch. Change nothing.
If `tdd: repair green — <attempt_id>` already exists, **stop**: "Repair attempt <attempt_id> already completed."

For `method.policy == v1` apply `contract-test-method → ## Repairs`.

## Reproduce

Use the ordinary Implementer bootstrap and supplied packet when present. Read the contract, frozen tests, description and Solution Design. For each finding in order run the bound reproduction.

- frozen-test must fail and failing-check must exit nonzero for the expected reason. Otherwise report not-reproduced.
- new-test requires a failing test for the expected reason before fixing. Otherwise report red-not-established. For coverage record pass or fail. Write tests only in new files.
- inspection must identify the listed defect or report not-reproduced.

RED wait: report RED and wait only when this attempt wrote new test files; otherwise continue to the fix without a RED report.
Status fields: keep atomic-tests, atomic-execution: complete and atomic-validation: failed unchanged.
Infrastructure: a command that ends with launch-error, timeout, interrupted or signal is blocker infrastructure, and one without a known outcome is blocker evidence-gap; change no code to make it pass.
Order: observe every reproduction before editing any allowed path.

Append one note per finding using `tdd: repair red — <attempt_id> — <finding> — <kind> → <test or check and result>`. Name the inspection evidence when applicable. Use fails or passes for executable observations. Never replace earlier notes. Attach captured ` — OUTPUT <evidence>` when applicable. For tracked state return these notes as a leaf delta without editing state. With new files use the RED report form with `Mode: ordinary` and `Test commit: pending — created by the orchestrator`. Resume only after the Orchestrator's continuation.

## Fix

Apply the smallest sufficient change to existing allowed paths. Create no files. A required edit outside scope means repair-scope, changing a frozen test means test-basis. Send class-A questions to the Arbiter. Missing intent means contract-question.

## Verify

Run the entire frozen set, new tests and required checks. Verify every reproduction against its expected behavior. Iterate within Fix until green or blocked. A passing coverage addition can finish without a fix. Append `tdd: repair green — <attempt_id> — <comma-separated finding IDs without spaces>` with any OUTPUT suffix. Set `last_action: repair <attempt_id> complete — <summary>` and union existing target_files, new tests and changed paths in order. For tracked tasks return the leaf delta instead, including unreported red notes. Report GREEN with `Frozen tests: intact`.

## Blockers

Report the applicable code in the contract form's Blockers field and stop. Leave blocker fields untouched and revert nothing.
