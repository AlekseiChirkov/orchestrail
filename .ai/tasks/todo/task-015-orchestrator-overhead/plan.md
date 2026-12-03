# Deterministic checkpoint boundaries

## Subtasks

| ID | Name | Key Steps (summary) | Depends On | Status | Model (Claude) | Model (Codex) |
|---|---|---|---|---|---|---|
| T-01 | Build bounded checkpoint inspection | Observe scoped failures → implement → independently verify | — | reviewed |  | gpt-6-astra |
| T-02 | Compose checkpoint attempts and messages | Observe scoped failures → implement → independently verify | T-01 | reviewed |  | gpt-6-astra |
| T-03 | Render exact protected checkpoint deltas | Observe scoped failures → implement → independently verify | T-02 | reviewed |  | gpt-6-astra |
| T-04 | Verify receipts and recover interrupted checkpoints | Observe scoped failures → implement → independently verify | T-03 | reviewed |  | gpt-6-astra |
| T-05 | Integrate checkpoints into the review workflow | Observe scoped failures → implement → independently verify | T-04 | reviewed |  | gpt-6-astra |
| T-06 | Document and verify checkpoint delivery | Observe scoped failures → implement → independently verify | T-05 | reviewed |  | gpt-6-astra |

## Execution Strategy

Deliver on a single branch stack in table order. Freeze and commit each RED test set before implementing. A separate reviewer verifies each exact branch and acceptance scope.

## Decomposition Decisions

| Subtask | Decision | Rationale |
|---|---|---|
| T-01 | leaf | Implement version, read-only Git facts, progress and plan readers, independent inspection, strict CLI and error envelope. Provide a shared path, journal and JSON foundation. |
| T-02 | leaf | Implement write-free attempt and composition including strict report forms, canonical report bytes, active lineage, note-entry parsing, exact dirty and staged test paths, frozen tests, deltas and latest role packet fields. |
| T-03 | leaf | Implement the five operations and closed policy, file-local byte-preserving transitions, derived proposals, deterministic patch production and Git apply support for tracked and ignored state. |
| T-04 | leaf | Implement receipt commit verification, ordered due events and exact reconciliation state machine, and journal-only summary. Exercise all listed interruptions, duplicate reports, manual routes and preserved test boundaries with real Git fixtures. |
| T-05 | leaf | Write the five bounded rule owners, worker delta references, vocabulary before rule usage, exact workflow routes and save transaction. Preserve inherited frozen assertions, packet handoff, manual flow, markers, and all known stop behavior. |
| T-06 | leaf | Add journal ignore defaults, usage and resume instructions and the accepted ADR. Preserve the immutable checkpoint subtree through whole-task archival and verify that report links never rewrite or block it. Run full delivered contract checks, offline Golden Runs, source guard and isolation checks, and reconcile delivery evidence against all 22 criteria. |
