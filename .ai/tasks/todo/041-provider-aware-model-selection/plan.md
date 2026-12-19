## Subtasks

| ID | Name | Key Steps (summary) | Depends On | Status | Model (Claude) | Model (Codex) |
|----|------|---------------------|------------|--------| --- | --- |
| T-01 | Catalog provenance | Accept legacy version 1 and validate version 2 per-row source bindings → Derive the display table and reject mismatched provenance before installation | — | not-started |  | gpt-6.3-astra |
| T-02 | Offline catalog initialization | Build a dated seed covering both providers and all tiers from verified references → Invoke from installation and first lookup with offline diagnostics | T-01 | not-started |  | gpt-6.3-astra |
| T-03 | Refresh candidate construction | Register exact HTTPS locations, parser names and required provider coverage → Validate complete candidate and temporal constraints against installed data | T-01 | not-started |  | gpt-6.3-astra |
| T-04 | Background refresh | Evaluate UTC age and network permission once per invocation → Record a sanitized failure for later retry and keep explicit refresh observable | T-02, T-03 | not-started |  | gpt-6.3-astra |
| T-05 | Provider fallback policy | Bind provider to invocation evidence and validate provider and legacy settings → Return reasons, preliminary confidence and unknowns or an actionable stop | — | not-started |  | gpt-6.3-astra |
| T-06 | Selection persistence | Recognize the reserved marker separately from named IDs and blank cells → Replay only exact before states and verify both postconditions before completion | T-05 | not-started |  | gpt-6.3-astra |
| T-07 | Dispatch eligibility | Verify the checkpoint pair and current provider, identity and restrictions → Reconcile interrupted dispatch and refuse a second attempt with unknown outcome | T-06 | not-started |  | gpt-6.3-astra |
| T-08 | Workflow integration | Add failing offline workflow checks for both provider paths → Document configuration, migration, offline operation and failure recovery | T-04, T-07 | not-started |  | gpt-6.3-astra |

## Execution Strategy

Run in table order, one reviewed branch at a time. Catalog initialization and candidate construction share a schema. Refresh consumes both. Resolve provider policy before encoding decisions, then gate dispatch on complete persisted state. Integrate all readers last. Serialize changes to shared helper and test files. The parent owns knowledge records. Parallel worktrees and concurrent workers lack verified capability records.

## Decomposition Decisions

| Subtask | Decision | Signals | Rationale |
|---------|----------|---------|-----------|
| T-01 | leaf | S1=3, S2=1, S3=1, S4=false, S5=1 | Extend the catalog reader to validate provider provenance without rejecting legacy data. |
| T-02 | leaf | S1=4, S2=1, S3=1, S4=false, S5=1 | Install a validated bundled catalog on first use or installation without replacing owner files. |
| T-03 | leaf | S1=4, S2=1, S3=1, S4=false, S5=1 | Build complete candidates from registered, dated provider documents. |
| T-04 | leaf | S1=4, S2=1, S3=1, S4=false, S5=1 | Run one due refresh without blocking selection and preserve the previous usable catalog on failure. |
| T-05 | leaf | S1=4, S2=1, S3=1, S4=false, S5=1 | Return the first permitted decision for the live provider with explicit uncertainty. |
| T-06 | leaf | S1=4, S2=1, S3=1, S4=false, S5=1 | Persist and recover provider-specific plan rows and matching checkpoints under the existing writer lease. |
| T-07 | leaf | S1=4, S2=1, S3=1, S4=false, S5=1 | Resolve each persisted route against current permission and prevent duplicate dispatch. |
| T-08 | leaf | S1=4, S2=1, S3=1, S4=false, S5=1 | Apply the provider decision contract consistently from installation through full Discovery and worker dispatch. |

Keeping eight independently testable outcomes scores 4/5/5/5/4 (23) for simplicity, reversibility, fit, testability and blast radius. Combining persistence and dispatch scores 3/3/3/3/3 (15) because each can fail independently. Separate their recovery tests under P2 and P4.
