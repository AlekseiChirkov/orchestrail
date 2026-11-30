spec_path: docs/slug-length.md
contract_version: 0.9.0
flow: quick

## Phases
- discovery: complete
- execution: complete
- validation: complete

## Contract (quick)

### Gate

1. files (incl. tests): 2 → pass
2. new invariant: no → pass
3. behaviour change to a shipped pipeline: no → pass
4. schema change / migration: no → pass

verdict: quick

### Off-limits

Change only the slug module and its existing test file.

### Invariants

Unbounded slugification keeps its existing output.

### Acceptance Criteria

- [x] AC-01 Omitting the bound or using None preserves the existing output.
- [x] AC-02 A bound preserves a fitting slug or truncates at a complete word.
- [x] AC-03 An overlong first word is shortened to the bound.
- [x] AC-04 A nonpositive bound raises ValueError.

## TDD (quick)

level: unit
tests: test_slugify_preserves_default_output, test_slugify_preserves_complete_words_when_limited, test_slugify_shortens_an_overlong_first_word, test_slugify_rejects_nonpositive_limits
red-observed: yes — the seed rejects the new max_length argument
green-observed: yes — all six slug tests pass

## Contract Check

### Invariants
| Invariant | Status |
|-----------|--------|
| Unbounded slugification keeps its existing output. | PASS |

### Acceptance Criteria
| Criterion | Status |
|-----------|--------|
| AC-01 | PASS: Omitting the bound or using None preserves the existing output. |
| AC-02 | PASS: A bound preserves a fitting slug or truncates at a complete word. |
| AC-03 | PASS: An overlong first word is shortened to the bound. |
| AC-04 | PASS: A nonpositive bound raises ValueError. |

### Off-limits
| Constraint | Status |
|------------|--------|
| Change only the slug module and its existing test file. | PASS |

## Code Review

No findings.

## Issue List

### Approved

None

### Deferred

None
