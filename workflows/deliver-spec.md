---
description: Refine, validate, integrate and close one specification under an authenticated delivery grant.
phase: orchestrated
step: "-"
loads:
  schema_version: 1
  mandatory:
    - path: rules/contract-delivery.md
    - path: rules/contract-phase-control.md
    - path: rules/contract-phases.md
    - path: rules/contract-git-flow.md
    - path: rules/contract-git-publication.md
    - path: rules/contract-git-finalization.md
    - path: rules/protocol-autonomous-decision.md
    - path: rules/procedure-run-log.md
---
Load the sources in `loads:` per `contract-loads → ## Runtime resolution`.

Invocation: `/deliver-spec <spec-path> [--base <branch>]`

## Guard

Resolve the physical project, requested spec and target, then apply
`contract-delivery → ## Invocation and ownership`. Verify the authenticated host
grant, native tool and exclusive provider route for every required operation.
Require declared `delivery-host`, `sub-agents`, `agent-messaging` and `git`.
Read the repository, base and spec from `mcp__delivery__inspect` in the active
native host session and match them to the requested target.
Require its protected child routes and the permitted `mcp__delivery__child_action`
tool before entering the draft stage.
Require both declared capability and permitted live tools; availability in a
different session does not count. A plain slash invocation without its
authenticated host binding is insufficient.

Resolve the Discovery destination read-only. Verify the authoritative repository
and target tip, local branch and upstream, checked-out generation, clean starting
index and tracked working tree. Check prior delivery records before deciding
whether the run is fresh. On resume reconcile accepted receipts and outstanding
intents, including original and relocated spec and task paths. A mismatched
target, unowned child run or unresolved competing effect **stops** here.

Acquire the host lease before mutation. Open an optional prompt run log under
`contract-run-log`; log accepted boundaries and report actual retries.

## Stage 1 — Draft

Record the original spec and intended write before invoking `/spec-draft --auto-mode`
with the verified child binding. Check the independent review and acceptance
result under `contract-delivery → ## Child handoffs`. A non-ready draft or
mismatched receipt **stops** before creating any development branch.

## Stage 2 — Development

Invoke `/spec-run --allow-pr` with the verified single-repository child binding
and exact selected base and draft digest. Record sourced autonomous decisions
within the delegated task boundary. Preserve TDD, independent review and PR
promotion. On interruption reconcile the exact child evidence before resuming.
Require completed task Validation and authoritative verified ready PRs.

## Stage 3 — Integration

Freeze the manifest under `contract-delivery → ## Protected publication`.
For each distinct PR oldest first, independently verify the accepted predecessors,
live generation and merge result tree. Acquire and verify the protected provider
boundary before the final reads. With the exact recorded PR and head, reconcile
or execute the retarget and synchronous merge through the authenticated host.
The protected publisher accepts only its current checkpoint action through
`mcp__delivery__publish`. Use the returned provider result for reconciliation.
Reconcile every operation and store the dated authoritative receipt before
moving on. Exhausted retries, unresolved results or mismatches **stop** here.

## Stage 4 — Finalization

Verify the complete manifest on the integration branch, then invoke
`/finalization <task-directory>` for that exact task with ordinary evidence and
authorization. Keep its deployment criterion gate. Resume the existing journal
after interruptions. Require helper `complete: true` and re-read the persisted
`finalization: complete` marker before transferring ownership back.

## Stage 5 — Closure publication

Resolve the accepted exact closure delta under
`contract-delivery → ## Protected publication`. Record a verified no-op for
an empty eligible delta. Otherwise independently check the candidate archive
and links, create one closure branch from the verified integration tip, stage
literal eligible paths and verify the complete staged delta. Open the bound
closure PR and use the same protected integration and reconciliation process.
Verify the exact closure on the live branch.

## Terminal report

Report `complete` only after integration, Finalization and verified closure or
no-op. Include original/current paths, target, canonical PRs, full revisions,
decisions with evidence, recovered errors and separately evidenced deployment.
On a hard blocker report `blocked`, the failed gate, preserved results, exact
prerequisite and same-target invocation. Release the lease after persisting the
outcome and retaining any unresolved operation. Close optional telemetry.
