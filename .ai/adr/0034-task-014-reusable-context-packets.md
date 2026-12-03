# ADR-0034: Reuse project context through verified packets

## Status

Accepted

## Date

2026-12-03

## Related Task

- Task: [Reusable project context](../tasks/completed/task-014-task-context-and-reuse/state.md)
- Related files: `scripts/context-pack.py`, `rules/contract-context.md`, `workflows/spec-run.md`

## Summary

Reuse verbatim context only after content-hash verification and let workers read canonical sources when they need more evidence.

## Context

Fresh workers repeatedly read the same project guidance, but project state and task progress can change between dispatches. A reusable snapshot needs to keep those different lifetimes visible while preserving workflow ownership and existing stops.

## Decisions

### Decision 1: Derive stable context and task parts verbatim

**What was decided:** Render selected whole files and exact sections with labelled source markers. Use SHA-256 for independent stable and task part verification. Read `memory/state.md` directly or include it in the packet's Execution View, outside the stable block.

**Why:** A progress change should affect only the parts that use it. A worker can trace each quotation to the canonical source and detect content changes without relying on file metadata.

**Alternatives:** Model summaries and size or time heuristics cannot establish the same provenance and freshness.

**Consequences:** Packets preserve a stable prefix. A separate design-basis digest line identifies the source decisions to recheck.

### Decision 2: Publish immutable packets in the Git common directory

**What was decided:** Publish role packets at content-addressed paths under the Git common directory. Workers verify and expand on demand from canonical sources, recording receipts in their existing leaf notes. Only the orchestrator creates role packets.

**Why:** The store can be shared across worktrees and two dispatches never rewrite a packet while a worker is reading it.

**Alternatives:** Mutable branch-local packet files would require more coordination. Orchestrator-issued context expansions would delay worker decisions and duplicate source reads.

**Consequences:** Existing invariant-conflict procedures handle contradictions. Context change creates a successor or a direct-source fallback without a new stop.

### Decision 3: Keep context reuse optional

**What was decided:** Preserve the full bootstrap path, its existing writes and the standalone rule loads. Record the exact atomic execution bootstrap size after adding the packet clause. Keep the atomic validation bootstrap within its existing budget. Use `ORCHESTRAIL_CONTEXT_PACKETS=off` to disable the helper.

**Why:** Missing context or disabled reuse must preserve direct workflow execution. The current deploy engine already installs top-level rules without a new rule list.

**Consequences:** Validation can check byte-preserved bootstrap instructions and exact budgets. No automatic cleanup or cache reporting is required.

## Verification

Independent review confirmed 36 stable pack tests at `9a7ece33e76843cca91f1e707528d57be9cf5242` and 87 role packet tests at `3897ac5965ba36ed3b61ee6e42a6976333e1a1d4`. These checks cover verbatim parts, current source hashes, immutable publication and read-only Git evidence.

The rule review at `a303a03eca6f6a0cc6a2c9c6d236cfb598909221` verified the exact consumption and receipt anchors, the 332-word execution bootstrap size record and the 297-word validation bootstrap. The workflow review at `f4af8e5ee910fa8e55ad0765c0c12921b4cce331` verified all 113 maintained tests, source-guard preservation, direct instruction lint and the measurement check. It independently checked dispatch, continuation and direct-source fallback.
