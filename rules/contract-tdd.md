---
description: Preserve mandatory test-first execution and canonical test statuses
load: always
---


# TDD Contract

Test-Driven Development is a **mandatory, additive step** in the atomic execution cycle.
It does not replace any existing step — it precedes implementation and constrains it.

The canonical cycle is in `contract-tdd-lifecycle`; the executable step lives in `/atomic-execution-tests`.
Test *style* (AAA, InMemory repositories, naming, coverage targets, forbidden practices)
lives in `testing-standards` — this rule governs *process and enforcement*, not style.

## The three states

`atomic-tests:` is a field in the leaf `## Subtask Progress` block (see
`contract-phases → ## Canonical Status Formats`). Values:

| Value | Meaning | Set by |
|---|---|---|
| `not-started` | `/atomic-execution-tests` has not run for this subtask | default; absent field is read as this |
| `red` | Tests written, executed, and **observed failing for the expected reason** | `/atomic-execution-tests` |
| `green` | Implementation complete; every test from the RED set passes | `/atomic-execution-implement` |
| `n-a` | Test-level gate returned `none` — justification recorded | `/atomic-execution-tests` |
| `pinned` | Characterization tests written and observed **passing against the unchanged code** — behaviour-preserving work only | `/atomic-execution-tests --characterize` |
| `failed` | RED could not be reached (tests passed before implementation, or the suite errored) | `/atomic-execution-tests` |

**Backward compatibility:** a leaf block with no `atomic-tests:` field is a pre-TDD task.
Readers treat the missing field as `not-started` and must not fail on it. Workflows that
encounter an in-flight task (`atomic-execution: in-progress`) without the field continue
without retroactively demanding RED — record `notes: pre-TDD task, TDD step skipped` and
proceed.

Canonical evidence: `contract-tdd-tests`; characterization: `contract-tdd-characterization`;
frozen-set and refactoring obligations: `contract-tdd-green`; lifecycle: `contract-tdd-lifecycle`.
Rationale: `ref-test-first-rationale`.

On a qualified journal route also enforce `procedure-parallel-execution → ## Role handoff` before opening production writes.
