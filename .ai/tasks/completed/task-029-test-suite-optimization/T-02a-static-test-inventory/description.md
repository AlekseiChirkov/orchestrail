## Goal
`bash scripts/run-tests.sh --static-inventory` prints, without importing or running any test, the DM-4 static inventory of every `test_*` method in every Python unit source, top-level `tests/*.py` file and quoted unittest here-document of top-level `tests/*.sh`, each with its skip-marker count.

## Context
- Dependencies: T-01 (engine and suite).
- Constraints: `ast` parsing only; classes deriving directly or through a same-file class from `unittest.TestCase` or from an attribute of a module object (`<name>.<Class>`, for example `scripts/check-finalization-safety.py:49` `FIXTURE.FinalizationChecks`); identities `<path>::<Class>.<method>` and `<path>#<here-document label>.<n>::<Class>.<method>` (n counts earlier here-documents with the same label from 1); skip markers are decorators on the method or its class whose callee is `skip`, `skipIf`, `skipUnless` or `expectedFailure` of `unittest`, or a module-level name bound to such a call (for example `requires_pytest`, `tests/golden-runs.py:56`), plus `self.skipTest(` calls in the method body; `tests/fixtures/`, `tests/golden/` and `tests/expected/` excluded; Bash unit sources are not parsed and cause no error; no lock taken.
- Reason: the static inventory is a standalone component with its own criteria cluster (AC-18), consumed by baseline writing and comparison.

Off-limits: inherited from T-02.

## Scope
- **In scope:** here-document extraction from shell files (quoted delimiters only, body containing `import unittest`), the AST walk, skip-marker detection, identity formatting, JSON output, `--static-inventory` option handling.
- **Out of scope:** comparison and baseline writing (T-02b).
- **Target files:** `scripts/run-tests.py`, `scripts/check-run-tests.py`.

## Steps
1. Add the AC-18 fixture tree: a Python suite; a shell file with two `<<'PY'` unittest programs; a method under `@unittest.skip`; a method under a module-level alias `requires_x = unittest.skipUnless(...)`; a class `Derived(FIXTURE.Base)` with two `test_*` methods whose base is loaded from a sibling file; a Bash unit source; a file under `tests/fixtures/`; marker files that any executed test would create.
2. Add a real-tree scenario asserting exit 0, valid JSON, and that `tests/git-rails.sh` here-documents and `tests/golden-runs.py` `requires_pytest` methods appear with the expected markers, without creating marker or bytecode files.
3. Run and record RED.
4. Implement the file set (Python unit sources, top-level `tests/*.py`, top-level `tests/*.sh` here-documents) and exclusions.
5. Implement class resolution (direct, same-file chain, attribute bases) and method collection.
6. Implement skip-marker counting (decorators, class decorators, module-level aliases, `self.skipTest(`) and the identity forms with here-document labels `PY.1`, `PY.2`.
7. Run the suite under CPython 3.12.16 and 3.14 until green.

## Acceptance Criteria
- AC-18: every fixture method appears in the DM-4 identity forms with labels `PY.1` and `PY.2`; both `Derived` methods appear under `Derived`; both decorated methods have `skip_markers: 1`; the Bash source is not parsed and causes no error; the fixture-directory file is absent; no marker file exists after the command.
- On the real repository the command exits 0 and prints valid JSON containing at least one identity for each Python unit source of `scripts/test-set.json`, without writing any file under the checkout.

## Test Plan
- **Level:** unit (inventory functions over fixture sources) and integration (the CLI on a fixture tree and the real tree).
- **Scenarios:** AC-18 fixture → exact identities, labels, markers, absences and no execution; real tree → exit 0, JSON coverage of every Python unit source, no writes.
- **Edge cases:** syntax error in a scanned file (reported, exit nonzero, named path); unquoted here-documents ignored; nested classes; methods defined via assignment (not counted); multiple inheritance with one TestCase base; decorators with arguments.
