---
trigger: always_on
---
# Testing Standards

---

## Philosophy: Test Behavior, Not Implementation

Tests document what the system does, not how it does it.
A test that breaks on refactoring without behavior change is a bad test.

```text
create an order using an in-memory repository
retrieve it by identifier and verify pending status
avoid assertions on internal call counts
```

---

## TDD Workflow with AI

Every feature follows this sequence — no exceptions:

```
1. SPEC       → write spec in .ai/specs/ with Acceptance Criteria
2. TESTS      → AI generates tests from Acceptance Criteria
3. REVIEW     → YOU review tests (this is the critical gate)
4. IMPLEMENT  → AI writes implementation to pass tests
5. VERIFY     → all tests green, lint passes
6. REVIEW     → you review architecture decisions only
```

**Why reviewing tests is more important than reviewing code:**
Correct tests + wrong code = tests catch the bug.
Wrong tests + correct code = you've built the wrong thing and don't know it.

### Where this sequence is executed

This sequence is not advisory — it is enforced by the pipeline:

| Step above | Executed by |
|---|---|
| 1. SPEC | `/discovery` → `.ai/specs/` + `T-XX/description.md → ## Acceptance Criteria` |
| — plan | `/discovery-decompose` → `T-XX/description.md → ## Test Plan` (level + scenario per criterion) |
| 2. TESTS | **`/atomic-execution-tests`** — writes the tests and observes them fail (RED) |
| 3. REVIEW | `/atomic-execution-tests` review gate — AC→test mapping presented before implementation |
| 4. IMPLEMENT | `/atomic-execution-implement` — implements until the RED set passes (GREEN), set frozen |
| 5. VERIFY | `/atomic-execution-implement → ## Final Verification` — GREEN check + regression run + lint |
| 6. REVIEW | `/atomic-validation-check` (test-set audit) → `/validation-review` (architecture) |

The process contract — the test-level gate, what counts as RED, and what implementation may
not do to a test — lives in the **`contract-tdd`** rule. This file governs test *style*; that rule
governs test *process*. Where a project's `flow: quick` tier applies, the same sequence runs
inline against `## Contract (quick)` — see `contract-quick-flow`.

---

## Test Structure: AAA

Every test follows Arrange → Act → Assert. No exceptions.

```text
arrange an in-memory repository and a command containing 51 items
execute the command and expect a validation error stating the limit of 50 items
```

---

## What to Test

| Layer | Test type | What to cover |
|-------|-----------|---------------|
| Domain entities | Unit | Business rules, state transitions, validation |
| Use cases | Unit (with InMemory repos) | Happy path, all error paths, edge cases |
| Repositories | Integration | Real DB queries, transactions, constraints |
| Routers | Integration | HTTP contract: status codes, response schema, auth |
| End-to-end | E2E (few) | Critical user journeys only |

**Coverage targets:**
- Domain + Use cases: 90%+
- Infrastructure: 70%+ (integration tests are expensive)
- API layer: 80%+ (contract tests)
- E2E: cover top 3-5 critical paths only

---

## InMemory Repositories — Required Pattern

Never mock repositories directly. Always use InMemory implementations.

```text
in-memory repository with a map keyed by order identifier
get returns the matching order if present
save inserts or updates an order
delete removes an order if present
test helpers list and count the stored orders
```

**Why:** InMemory implementations test the full use case logic including repository interaction patterns. Mocks test nothing but call signatures.

---

## Test Naming

Test name = what behavior is being verified.

```text
use names that describe behavior
  created order is persisted
  cancelled order cannot ship
  creation without items raises a validation error
```

Pattern: `test_<subject>_<condition>_<expected_outcome>`

---

## Fixtures

```text
provide fresh in-memory repositories and event buses per test
inject both into the use case
build a valid command with fresh customer and product identifiers, quantity two and a delivery address
```

---

## Edge Cases Checklist

AI must generate tests for these categories for every use case:

- [ ] Happy path — correct inputs, expected output
- [ ] Empty / null inputs — `None`, empty list, empty string
- [ ] Boundary values — min/max quantities, lengths, amounts
- [ ] Duplicate operations — create twice, delete twice
- [ ] Invalid state transitions — cancel shipped order, ship cancelled order
- [ ] Missing dependencies — entity not found (returns `None` from repo)
- [ ] Concurrent operations — if applicable (optimistic locking)
- [ ] Permission boundaries — unauthorized access

---

## Integration Test Pattern

```text
open an isolated test database and initialize its schema once
for each test begin a transaction and construct the repository
save a pending order and retrieve it by identifier
verify existence, identifier and status
always roll back the transaction and dispose the database after the suite
```

---

## Forbidden in Tests

- `Mock()` for repository interfaces — use InMemory implementations
- `time.sleep()` in tests — use time mocking or async fixtures
- Tests that depend on execution order
- Hardcoded IDs or dates — use `uuid4()` and `datetime.utcnow()`
- Assertions on internal state of objects not exposed via public interface
- `assert True` or `assert result is not None` as the only assertion
