---
description: Classify test levels and require observed RED evidence
load: on-demand
---

## Test-level gate

Not all work is unit-testable. `/atomic-execution-tests` classifies every leaf before writing anything.
This is a checklist evaluated in order — the **first** level that applies wins.

| Level | Applies when | Executable form |
|---|---|---|
| `unit` | Pure logic: domain entities, use cases, transforms, validators, calculations | Test function asserting behaviour with InMemory fakes |
| `integration` | Crosses a real boundary: DB queries, migrations, external client, message bus | Test against a real (test) dependency |
| `contract` | Produces or consumes an interface another component depends on: HTTP route, event schema, shared payload | Test asserting status codes / response schema / payload shape |
| `smoke` | Declarative infrastructure or configuration with a validating tool: Terraform, k8s manifests, CI config, JSON/YAML schemas | `terraform validate` / `plan` assertion, schema validation, config lint — anything that fails before the change and passes after |
| `none` | **Only** when all four levels above are genuinely inapplicable | No test — justification required |

`none` is legitimate for: documentation-only changes, comment/docstring edits, dependency
pin bumps with no code change, pure file moves with no behaviour change, and formatting.

`none` is **not** legitimate for: "hard to test", "no test framework here", "will add tests
later", "the change is small", or "existing tests cover it". The first two are findings to
report, not exemptions; the last three are test-after in disguise.

**Justification record (mandatory when `none`).** `/atomic-execution-tests` writes one line to the leaf's
`notes:` field:

```
tdd: none — <which of unit/integration/contract/smoke was considered and why each is inapplicable>
```

An unjustified `n-a` is a validation finding in `/atomic-validation-check` and a code-review finding in
`/validation-review`.

## RED — what counts

A test is RED only when **all three** hold:

1. It exists as an executable artifact, runnable by the `test:` command from
   `.ai/context/runbook.md → ## Commands`.
2. It has been **actually run** and observed to fail. A test assumed to fail is not RED.
3. It fails **for the expected reason** — a missing function, an unimplemented branch, a
   wrong return value. A test that fails on an import error, a syntax error, a missing
   fixture, or a typo in the test itself is a broken test, not a RED test. Fix it and re-run.

If a newly written test **passes** before any implementation, that is a signal, not a
success. Either the behaviour already exists (then the subtask's scope is wrong — report it)
or the test asserts nothing meaningful (then it violates `testing-standards → Forbidden in
Tests`). Set `atomic-tests: failed`, record which test passed prematurely, and stop.
