---
description: Select a testing method and seal each plan before test authoring.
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
  - "discovery-decompose"
  - "validation-create-fixes"
  - "atomic-execution-repair"
  - "bugfix"
loads:
  schema_version: 1
  mandatory:
    - path: rules/contract-test-policy.md
    - path: rules/contract-test-method.md
---
Load the sources in `loads:` per `contract-loads → ## Runtime resolution`.

Invocation: `/test-method-select <task-dir> [<leaf>] [--standalone] [--calibration yes|no]`

## Guard

Use the installed source of `docs/testing-methods-v1.md` and its helpers.
Follow `contract-test-policy → ## Authority`. Never infer a verified delivery
from a task path. Hold a missing prerequisite and report the first refusal.

## Selection

Use the named leaf or all active leaves and composites in plan order, parents
before children. For inline work use `quick`. Before writing any test follow
`contract-test-method → ## Reviewers`. For each scope the coordinator alone
sends `testing-method` requests. Open or resume, check manifest and revision,
and seal the author assessment. For eligible adoption first follow
`contract-test-policy → ## Admission` before sealing.

When required, obtain a fresh blind `/test-method-review` omission report,
seal the reviewer assessment separately and reveal only after both seals.
Record exposure and replace the reviewer on contamination. Submit the
resolution for selection and include each omission's disposition, guarantees
and combined effects in the plan. Require the helper's accepted plan digest
before authoring. Report mode, leaf, revision, method, digest and next gate.
