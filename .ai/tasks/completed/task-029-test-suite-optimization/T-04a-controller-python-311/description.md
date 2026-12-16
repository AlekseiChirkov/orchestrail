## Goal
`python3 -I scripts/controller-step.py version` exits 0 under CPython 3.11, 3.12.16 and 3.14, and `python3 -I scripts/check-controller-step.py` passes under both reference interpreters.

## Context
- Dependencies: T-03 (DM-5 records for the before/after review evidence).
- Constraints: `scripts/controller-step.py:739` annotates `context: Context | None` before `class Context` at `:801` and the module lacks postponed annotation evaluation, so Python before 3.14 raises `NameError`; the helper claims Python 3.11+ (`scripts/README.md:26`); the fix must not change any command's output; suites that pin an absolute system interpreter keep it (spec A-36); CPython 3.11 is provisioned with `mise install python@3.11` outside any measured run (A-34), and unavailable provisioning is a blocker, not a skip.
- Reason: one defect in one helper with one criteria cluster (AC-46).

Off-limits: inherited task Off-limits; behavioural changes to the controller beyond annotation evaluation; weakening `scripts/check-controller-step.py`.

## Scope
- **In scope:** a regression test that imports and runs `version` under the current interpreter (fails under 3.12 today); the annotation fix; any further 3.12-only failure of `scripts/check-controller-step.py` found while making it pass, each with its own failing test first; the REQ-20 evidence (DM-5 before/after, suite test counts before/after).
- **Out of scope:** performance of the controller suite (profile and levers).
- **Target files:** `scripts/controller-step.py`, `scripts/check-controller-step.py`, `docs/analysis/<date>-test-suite-prerequisite-results/` (evidence).

## Steps
1. Record the suite's test count and outcome under CPython 3.12.16 and 3.14, and reuse or produce the parent revision's DM-5 records (from T-03's "after" evidence when the tree is identical apart from this leaf).
2. Add a regression test to `scripts/check-controller-step.py` that runs `<run interpreter> -I scripts/controller-step.py version` and asserts exit 0 and the version document; run it under CPython 3.12.16 and observe the `NameError` failure.
3. Fix the forward reference (postponed evaluation or a string annotation) without changing behaviour.
4. Run `scripts/check-controller-step.py` under CPython 3.12.16; for each remaining failure, write or identify the failing test, record the cause, fix it, and re-run.
5. Provision CPython 3.11 and run `version` under 3.11, 3.12.16 and 3.14; run the suite under both reference interpreters.
6. Produce the "after" evidence: DM-5 records of one default validator run (alone on the host) and the suite's test counts; confirm equality apart from added results.

## Acceptance Criteria
- AC-46: `python3 -I scripts/controller-step.py version` exits 0 with `python3` set in turn to CPython 3.11 (`MISE_PYTHON_VERSION=3.11`), CPython 3.12.16 and CPython 3.14; `python3 -I scripts/check-controller-step.py` exits 0 under each reference interpreter.
- The suite's test count after the change is at least its count before plus the added regression tests, and the default validator's DM-5 records after the change equal those before apart from added results.

## Test Plan
- **Level:** integration (the helper and its suite run as real interpreter subprocesses).
- **Scenarios:**
  - Regression test under 3.12.16 → fails before (NameError), passes after.
  - `version` under 3.11, 3.12.16, 3.14 → exit 0 each.
  - Suite under both reference interpreters → exit 0; counts and DM-5 evidence equal apart from additions.
- **Edge cases:** annotations evaluated by `typing.get_type_hints` or dataclasses elsewhere in the module; other forward references hidden behind the first failure; `-I` import path for sibling modules.
