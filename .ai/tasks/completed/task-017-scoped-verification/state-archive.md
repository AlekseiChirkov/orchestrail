# state-archive — task-017-scoped-verification

Archived after discovery: complete.
Read by Validation-phase workflows when full context is needed.
Do not edit manually.

## Archived Task Analysis

### Goal

Add deterministic review preparation, content-bound check reuse, bounded finding-led rechecks and immutable evidence while preserving independent semantic review and the existing gates.

### Current State

The established leaf, task and composite review workflows read the runbook, recompute required checks and judge the reviewed scope. They lack a shared record of which obligations, paths and tool results support the review. The accepted specification records the current source anchors and captures the dependency on the shipped output helper.

### Flow

Full. The anticipated product and test surface exceeds three files. Review evidence and immutable publication introduce new invariants. The detection and handling of failed checks change shipped review behavior. No database migration is required. The delivery parent selects full Discovery independently of quick eligibility.

## Archived Solution Design — Variants

| Variant | Simplicity | Reversibility | Codebase fit | Testability | Blast radius |
| --- | --- | --- | --- | --- | --- |
| One optional helper with internal preparation, execution and publication boundaries | 5 | 5 | 5 | 5 | 4 |
| Several public helpers sharing cross-process inputs and stores | 2 | 3 | 2 | 4 | 3 |
| Workflow-only guidance without machine-verifiable evidence | 4 | 4 | 2 | 2 | 2 |

## Archived Solution Design — Rejected

Several public helpers duplicate scope and provenance enforcement. Workflow-only guidance has no byte-exact freshness or publication conflict gate.
