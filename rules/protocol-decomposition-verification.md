---
description: Verify full plans and reconcile interface decisions before first execution
load: on-demand
loads:
  schema_version: 1
  mandatory:
    - path: rules/contract-decomposition-coverage.md
    - path: rules/contract-decomposition-topology.md
    - path: rules/protocol-decomposition-boundaries.md
---

## Verify a decomposition

Quick flow is inapplicable. Default absent flow to full. For fresh or authorized
rerun Discovery and explicit checks (including legacy), use configured ORCHESTRAIL_HOME,
a readable helper and available Python to run the following command.

`python3 -I "$ORCHESTRAIL_HOME/scripts/decomposition.py" verify --task <task-directory>`

Only during pre-batch `/spec-run` Discovery append
`--allow-pending-interface-questions`. Otherwise require a resolving invariant per interface.

Exit 0 continues. Exit 1 **stop** and report violations by responsible step below.
Exit 2 **stop** with diagnostic. Route invalid specification/state metadata to
analysis, plan/options to their producer, invocation/internal failures to verifier
repair. Preserve progress and retry after correction.
Exit 3 or unavailable configuration, helper or Python reports unavailability
once and requires identical manual checks.

Apply `contract-decomposition-coverage → ## Coverage and Interfaces`,
`contract-decomposition-topology → ## Sequential plan order` and
`protocol-decomposition-boundaries → ## Structural boundaries`. Require unique
sections and exact headers with separators and equal row widths (trim pipe-delimited
cells). Report independent failures once per code and subject. Skip checks depending
on missing, duplicated or malformed sections, invalid cells or unresolved descriptions.
Suppress path checks for malformed dependencies, unresolved prerequisites or cycles.

### Violations by step

`/discovery-analyze` — criteria-absent.

`/discovery-design` — interface-contract-pending, interface-contract-unknown,
interface-contract-shared, interface-question-unknown (batch reconciliation).
Also handle invalid Contract cells and missing task-owned design criteria.

`/composite-validation` — fix-origin-invalid.

`/discovery-decompose` — section-missing, section-duplicate, table-malformed,
criterion-uncovered, criterion-unknown, criterion-duplicate-row, withdrawal-unrecorded,
deferral-invalid, tag-missing, tag-unlisted, owner-missing, owner-invalid,
interface-party-invalid, interface-order-missing, shared-file-unordered,
id-unresolved, depends-on-malformed, graph-cycle, composite-membership-invalid,
repository-unresolved, description-unresolved, resources-line-invalid,
boundary-row-invalid, economics-line-invalid, cell-invalid except design cases above.

### Started-record preservation

Compare proposed decomposition, design and batch changes with saved records.
Any present plan Status or progress block status differing from `not-started`
means started. Preserve every Coverage and Interfaces row naming started work
as party or owner, its description covers tags and resource declaration,
and linked invariant text and ordinal. On conflict **stop** before writing
affected records and report a reconciliation blocker naming the row, subtask
or invariant. Retain Guards, statuses, branches and test history.

### Pre-branch gate

After completed Discovery retain legacy Execution and Validation without automatic
recheck when all four artifacts (`## Coverage`, `## Interfaces`,
`### Boundary Alternatives`, `economics:`) are absent. Return to existing routing in that case. If any exists require
the full contract before first execution (no saved branch checkpoint or atomic
test/execution progress). Later resumes retain checkpoint rules and skip this initial check.

In fresh and resumed `/spec-run` reconcile even an empty batch. Ask only for
unresolved intent. Allocate question IDs above saved answers and open questions.
For parent decisions verify the bound receipt, options, authority, answer and rationale against current
delivery before writing or replaying. Missing or conflicting evidence blocks
reconciliation. Keep unresolved questions open.

In Task Analysis Assumptions save each accepted answer and all its interface
shapes together before clearing the question. Expand letters into full option
meaning with amendments. Use `(source: delivery <receipt>)` instead of user
provenance for authorized parent decisions.

`- Q<n>: <question> → <self-contained resolution> (source: user)`

`- Interface <name> (Q<n>) — <agreed shape>`

Reuse saved answers and shapes by question ID even after clearing. Never ask again for persisted answers. Append one Invariants item
`- Interface <name> — <agreed shape>` per interface resolved by a saved answer in Interfaces row order,
copying the saved shape verbatim, then bind its Contract to that ordinal.
Preserve existing identities. Do not rebind unrelated rows. Reuse existing named items only for one exact
match. Duplicates or conflicts **stop** with a reconciliation blocker.

Standalone execution skips reconciliation. Both paths require passing strict
verification before any branch or execution worker. Retry unfinished reconciliation
and verification on resume. A failed check never permits execution.
