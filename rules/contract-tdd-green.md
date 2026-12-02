---
description: Preserve the frozen test set through implementation and refactoring
load: on-demand
---

## GREEN — what implementation may and may not do

During `/atomic-execution-implement`, the RED test set is a **frozen contract**.

**Forbidden without an explicit, recorded amendment:**
- Deleting, renaming, commenting out, or `skip`/`xfail`-marking any test from the RED set.
- Weakening an assertion (narrowing a range, replacing an exact value with a truthiness
  check, removing a case from a parametrized set).
- Changing an expected value in a test to match what the implementation happens to produce.

**Permitted amendments** — a RED test may be corrected when the *test itself* is wrong, not
when the implementation is inconvenient. Legitimate causes: the test encoded a
misunderstanding of the Acceptance Criterion, used a wrong fixture, or asserted an
implementation detail rather than behaviour (`testing-standards → Test Behavior, Not
Implementation`). Every amendment is recorded in the leaf's `notes:`:

```
tdd: test amended — <test name> — <what changed and why the original was wrong>
```

Adding *new* tests during GREEN is always allowed and never needs an amendment record.

**Refactor.** Once every RED test passes, refactoring is permitted only while the whole
suite stays green, and only within the subtask's `## Scope`. Rerun the tests after
refactoring. Refactoring is not an excuse to widen scope.
