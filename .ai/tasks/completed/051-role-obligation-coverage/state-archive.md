# state-archive — 051-role-obligation-coverage

Archived after discovery: complete.
Read by Validation-phase workflows when full context is needed.
Do not edit manually.

## Archived Task Analysis

### Goal
Show missing reading obligations before an action and missing evidence before its acceptance, for each role and phase, on the code and the documentation route. Two arms are equivalent only against an obligation list that an independent verifier sealed. Existing operations and full loading stay unchanged.

### Affected Parts
- `scripts/obligation_coverage.py` (new) holds the pure transform.
- `scripts/measure-context.py` gains one optional `coverage` operation with a live source reader.
- `scripts/check-obligation-coverage.py` (new), `scripts/test-set.json` and `scripts/check-run-tests.py` hold and register the standalone checks.
- `docs/OBLIGATION-COVERAGE.md` (new), `docs/README.md`, `docs/USAGE.md` and `scripts/README.md` describe use and rollback.

### Codebase Analysis
- `scripts/measure-context.py` — declaration parser, instruction graph, exact section lookup, safe file reads, three-valued conditions, the `obligations` operation at lines 1962–2064 and the command line at lines 2075–2169. It loads no sibling module.
- `scripts/check-context-tiering.py` — copies the engine without its siblings at lines 1053 and 1558, forbids network imports and `eval` or `exec` calls in the engine, and runs 55 obligation checks in about 9 seconds.
- `scripts/lint-instructions.py`, `scripts/check-lint-instructions.py`, `scripts/check-deploy-skills.py`, `scripts/check-capture-output.py`, `scripts/check-testing-workflows.py` and `scripts/validate-contracts.sh` — load or copy the engine by path. A new import at its top would break the copies.
- `scripts/decomposition.py` — pattern for a sibling module loaded by path without bytecode.
- `scripts/retro_delivery.py` — module style, null values with reasons and the coverage claims that delivery reports accept.
- `scripts/check-run-tests.py` — pins the ordered unit list and the starting values of new units.
- `tests/fixtures/validator-runtime/source_guard.py` — binds shell and Python files under `tests/` and the validator only. The inventory amendment names neither the engine nor the new files, so no digest refresh is needed while those paths stay untouched.
- `scripts/usage_telemetry_contract.py` and `scripts/check-delivery-cost.py` — JSON primitives and the style of the preceding suite.
- Files read: 11/12 (6 entry-points, 5 deeper), in the parts that matter here. `scripts/check-lint-instructions.py`, `scripts/check-testing-workflows.py` and `scripts/validate-contracts.sh` were only searched for uses of the engine. CodeGraph was not used, because its scope check failed for this worktree in the preceding specification. Relationships were checked by direct search.

### Open Questions
None


## Archived Solution Design — Variants
- V1. A pure module with an injected source reader, and a thin `coverage` operation in the instruction meter that loads the module only when called. Advantages: fast tests without files, unchanged engine imports, reuse of the existing safe reads. Disadvantage: two files must be delivered together. Risk: a copied engine lacks the module, answered by exit code 3 for this operation only.
- V2. All logic inside `scripts/measure-context.py`. Advantage: one file. Disadvantages: the engine already has 2173 lines, its digest changes with every rule of the transform, and the next specification edits the same regions. Risk: accidental change of existing operations.
- V3. Extend the `obligations` operation and its baseline map with receipts and evidence. Advantage: no new operation. Disadvantages: legacy maps meet a wider schema, and a migration map has no roles, phases or outcomes. Risk: broken byte-identical behavior.


## Archived Solution Design — Rejected
- V2 mixes the new decisions with the shared engine that the next specification also changes.
- V3 changes a legacy interface that must stay byte-identical.
