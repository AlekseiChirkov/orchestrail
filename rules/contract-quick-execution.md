---
description: Apply the inline contract and test-first quick execution path
load: on-demand
loads:
  schema_version: 1
  mandatory:
    - path: rules/contract-tdd-tests.md
    - path: rules/contract-tdd-green.md
    - path: rules/contract-tdd-lifecycle.md
  conditional:
    - condition_id: testing_method
      condition: "method.policy == v1"
      path: rules/contract-test-method.md
      on_unknown: load
---

## The quick path — what changes

**SKIPPED on the quick path:**
- `discovery-decompose` — no T-XX split.
- `discovery-design` — no 2–3 variant exploration.
- `discovery-archive` — nothing verbose to archive.
- Subtask directories and `T-XX/description.md` — there are no subtasks.
- `validation-create-fixes` / `validation-execute-fixes` as separate atomic cycles — review findings are
  fixed inline (see Validation below).

For `method.policy == v1` apply `contract-test-method → ## Quick`.

**MANDATORY on the quick path (non-negotiable):**
- **An inline contract in `state.md`, written before any code is touched.** Under a
  `## Contract (quick)` heading, with the same three sub-sections the full path uses, same
  terminology: `### Off-limits`, `### Invariants`, `### Acceptance Criteria`. Write one distinct, single-line `- ` bullet per requirement
  so Validation can match each entry to its complete text. "No new
  invariant" (gate condition 2) means `### Invariants` lists only the *existing* invariants
  the change must not break — it never adds one.
- **`validation-contract` and `validation-review` still run** — against the inline contract. The verdict is
  recorded in `state.md` exactly as on the full path (`## Contract Check`, `## Code Review`).
- **An ADR is still required whenever a decision is made that a future reader would need to
  understand** — same trigger as the full path, not weakened. A quick task that reaches an
  ADR-worthy decision writes the ADR and links it from `adr/index.md`.
- **The TDD step, run inline.** The quick tier has no T-XX subtasks, so there is no
  `/atomic-execution-tests` invocation — but the RED-before-GREEN sequence is identical and mandatory.
  Against `## Contract (quick) → ### Acceptance Criteria`, before touching implementation
  code:
  1. Classify the test level with the gate from the `contract-tdd-tests` rule
     (`unit` → `integration` → `contract` → `smoke` → `none`, first match wins).
  2. Write the failing tests, run the `test:` command, and **observe them fail for the
     expected reason**. A test assumed to fail is not RED.
  3. Record the result in `state.md` under a `## TDD (quick)` heading:
     ```
     ## TDD (quick)
     level: <unit | integration | contract | smoke | none>
     tests: <test names>
     red-observed: <yes — command output summary | n-a — justification>
     green-observed: <yes — after implementation>
     ```
  4. Implement until green. The RED set is frozen exactly as on the full path — no deleting,
     skipping, or weakening without a recorded amendment.

  `level: none` needs the same justification as the full path and the same rejections apply
  ("hard to test", "small change", "will add later", "existing tests cover it"). Note that
  the gate condition 3 exclusions — log-level changes, comments, dependency pins, pure UI
  copy — are exactly the cases that legitimately land on `none`, so on the quick tier `none`
  will be common. That is the gate working, not the rule being bypassed: a change with no
  behaviour change has no behaviour to test.
  For an independently justified `level: none`, a test command may be absent. Record
  actual manual/AC verification; `green-observed: yes` means that verification completed,
  not that nonexistent tests passed. Missing tooling never implies `none`.

- **A `progress.md` entry on completion** — same format as a full task.

Because there is no decomposition, the quick contract is the audit trail. The point of the
tier is a *lighter contract, not the absence of one*.
