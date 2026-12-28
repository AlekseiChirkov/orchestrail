# ADR-0067: Qualify isolated leaf execution and preserve review history

## Status

Provisional for concurrent operation. The shipped route is sequential.

## Date

2026-12-27

## Related Task

[Parallel execution across the task graph](../specs/completed/027-parallel-execution-program.md)

## Context

The owner requested automatic overlap of independent leaves across top-level
and composite boundaries while preserving one ordered review stack per
repository. The shared progress file has one writer. Capability declarations
alone cannot prove isolation, reconnect or stop semantics.

## Decisions

1. On coordinated release, narrow ADR-0004 Decision 3, ADR-0009 Decision 4
   and ADR-0024 Decision 3 to permit verified overlap within one graph in
   both full Execution and spec-run. Preserve repository routing, cross-repository
   receipts and all role boundaries. Preserve the legacy and ADR-0054 sequential
   models for existing work. No immediate change to their authority.
2. For the new stack model only, prospectively amend ADR-0005 Decision 1.
   Root owns isolated same-repository candidate checkpoints, immutable test
   evidence and additive merges from each accepted predecessor. Composite
   units require a current combined receipt. After owner integration use
   additive anchors to preserve original history. Checkout mode leaves
   project Git untouched. No new push, merge-to-protected or deletion rights.
3. Preserve ADR-0001. Markdown directs the coordinator. Optional offline
   readers validate facts and a single-writer store persists requested
   operations. Never delegate dispatch, Git actions or workflow execution
   to these helpers.
4. Keep concurrent operation disabled pending owner approval of the release,
   matching readers and a dated authorized real rehearsal including all
   negative probes. Synthetic fixtures exercise the contract only.

## Rejected Options

Parallel edits to shared progress would race. Rebasing a candidate would
replace its test history. Inferring concurrency from available worker tools
would omit permission and recovery evidence.

## Verification

The standalone offline fixtures cover graph order, qualification, journal
CAS and replay, local merge history, bundle import, additive restack and
matched measurement. No live concurrency qualification or deployment is
claimed.
