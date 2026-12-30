# state-archive — 052-targeted-context-requests

Archived after discovery: complete.
Read by Validation-phase workflows when full context is needed.
Do not edit manually.

## Archived Task Analysis

### Goal
Let a role request one exact additional section or output range, and check that this material is still current at each later boundary. Mandatory reading, access limits and independent review stay as they are. Repeated optional reads are reported for a later comparison and never suppressed here.

### Affected Parts
- `scripts/context_query.py`, `scripts/context_boundary.py` and `scripts/context_reads.py` (new) hold the decisions.
- `scripts/measure-context.py` gains the operation `evidence query`. `scripts/context-pack.py` and the usage line of `scripts/context-pack.sh` gain `boundary` and `reads`.
- `scripts/check-context-query.py`, `scripts/check-context-boundary.py` and `scripts/check-context-reads.py` (new), `scripts/test-set.json` and `scripts/check-run-tests.py` hold and register the checks.
- `workflows/context-pack.md`, `docs/CONTEXT-REQUESTS.md` (new), `docs/USAGE.md`, `docs/README.md` and `scripts/README.md` describe the optional use.
- `docs/reference/commands.md` and `docs/reference/manifest.json` change only if the generator reports a difference.

### Codebase Analysis
- `scripts/measure-context.py` — `evidence` already requires `make` or `verify`. Heading lookup, line regions, `open_beneath` and the safe input reader can be reused. `evidence_scope` reports missing and escaping paths differently and must not serve the query.
- `scripts/check-context-tiering.py` — copies the engine alone, forbids network imports and accepts subprocess calls only in the revision lookup.
- `scripts/context-pack.py` — five commands, the disable switch is read first, own regular file reader without links, standard-library imports only.
- `scripts/check-context-pack.py` — pins the workflow text, one table row for each script, command examples, the inventory counts and exactly one decision index row that names both context and packet. The new decision title avoids that pair of words.
- `scripts/capture-output.py` — reference format, exact range reader and read log. It stays unchanged.
- `scripts/usage_telemetry_contract.py` and `scripts/retro_delivery.py` — JSON primitives and the module style that reuses them.
- `scripts/decomposition.py` — pattern for loading a sibling module by path without bytecode.
- `scripts/obligation_coverage.py` of the merged predecessor — shapes of receipts, transfers, references and the before record.
- `workflows/context-pack.md`, `rules/contract-context.md`, `rules/contract-output.md` — packet consumption, receipts, epochs and output access.
- `scripts/check-run-tests.py` and `scripts/test-set.json` — ordered unit list and starting values of new units.
- Files read: 14/12 (8 entry-points, 6 deeper), in the parts that matter here. The budget was exceeded by two files, because two shared engines, their pinning suites and the predecessor module had to be compared. After the merge of the predecessor its module, command and guide were read again. CodeGraph was not used, because its scope check fails for this worktree. Relationships were checked by direct search.

### Open Questions
None


## Archived Solution Design — Variants
- V1. Three pure modules with injected live access and small branches in both engines, plus a stateless cursor. Advantages: separate leaves, fast tests, unchanged engine imports, no recovery. Disadvantages: more files, and every page reads the source again. Risk: an engine copied without its modules, answered by exit code 3 for the new operations only.
- V2. All logic inside `scripts/measure-context.py` and `scripts/context-pack.py`. Advantage: no new modules. Disadvantages: long files grow further, all leaves share files and later specifications edit the same regions. Risk: accidental change of existing operations.
- V3. A stored session or index for continuations. Advantage: less repeated reading. Disadvantages: locks, retention, recovery and a revocation problem for saved bytes. Risk: old and new content mixed after an interrupted update.


## Archived Solution Design — Rejected
- V2 mixes new decisions with two shared engines and prevents parallel leaves.
- V3 adds a store and an index before direct reading was compared, against the specification.
