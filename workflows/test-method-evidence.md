---
description: Record reviewed observations and require current continuation or acceptance.
phase: utility
step: "-"
reads:
  - "<source>/docs/testing-methods-v1.md"
  - ".ai/context/runbook.md"
  - "<task-dir>/state.md"
  - "<task-dir>/plan.md"
  - "<subtask-dir>/description.md"
  - "code"
  - "tests"
  - "git"
writes:
  - "git"
called_by:
  - "user"
  - "atomic-execution-tests"
  - "atomic-execution-repair"
  - "spec-run"
  - "execution-execute"
  - "atomic-validation-close"
  - "composite-validation"
  - "validation-execute-fixes"
  - "bugfix"
loads:
  schema_version: 1
  mandatory:
    - path: rules/contract-test-policy.md
    - path: rules/contract-test-method.md
---
Load the sources in `loads:` per `contract-loads → ## Runtime resolution`.

Invocation: `/test-method-evidence <task-dir> <leaf> --phase red|validation`

## Guard

Use the installed source of `docs/testing-methods-v1.md` and its helpers.
Follow `contract-test-policy → ## Authority`. Never infer a verified delivery
from a task path. Hold a missing prerequisite and report the first refusal.

## Observation

Resume at the first unrecorded `testing-evidence` operation. Require unchanged
plan and inputs. Apply `contract-test-policy → ## Uncommitted work` when needed.
Send reviews to the assigned `/test-method-review` participant only.

- `red`: designate cases with Implementer identity and frozen inputs. Begin,
  run and finish changed RED and preserved pinned observations separately.
  Obtain independent red review, submit it and return after recorded
  continuation. Never change product code here.
- `validation`: for any automated guarantee without approved continuation stop
  with "Testing continuation is not recorded for <leaf>. Run
  /test-method-evidence <task-dir> <leaf> --phase red." Manual-only leaves use
  this phase alone. Record the required healthy, fault and manual observations,
  obtain evidence review and submit acceptance on the tested tree. Check
  advisory live paths. Apply `contract-test-method → ## Leaf closure` on failure.

Return the mode, current digest, tree, completed gate and outstanding guarantee.
Keep native reports private.
