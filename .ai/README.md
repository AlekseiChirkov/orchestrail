# Orchestrail project memory

## Start here

Read this page and [current state](memory/state.md) through **Deferred** before
the historical Done entries. Check the actual branch, revision, dirty paths
and worktrees. Resume from the task's own state. This is the source repository
for Claude Code and Codex workflows. Its tracked knowledge differs from the
consumer skeleton in `templates/.ai/`.

The product is Markdown workflows and contracts with local helpers.
`rules/` defines policy, `workflows/` orders work, `principles/` sets test and
code standards, `scripts/` verifies and installs, and `harness/` adapts the
instructions and hooks. Discovery → Execution → Validation preserves test-first
work and independent review. Finalization verifies recorded integration under
separate authority. Use only verified capabilities and current permissions.

## Load by task

This is the minimum for orientation. Workflow bootstrap, mandatory loads,
protected state and fresh-worker requirements still apply in full.
[Context reuse](../rules/contract-workflow-context.md) requires current evidence.
Always read live state directly. Expand to primary sources on uncertainty.

| Need | Read next |
|---|---|
| Choose or resume work | [Specification index](specs/README.md) for dependencies, [evidence map](roadmap.md) for implementation and checks, then the original spec and matching task state, plan and active description |
| Understand a component | [Architecture](memory/architecture.md) Overview, relevant layer and Contract surface. Check the [decision index](adr/index.md) and read applicable ADRs before changing that area |
| Change files | [Coding and placement](principles/coding.md), [architecture principles](principles/architecture.md) and [domain invariants](principles/domain.md#invariants). Follow the actual readers and tests |
| Validate, install or recover | [Runbook](context/runbook.md), [environment](context/environment.md), [integrations](context/integrations.md). Verify source and target separately |
| Investigate a prior result | Search [progress](memory/progress.md) by date or ID, then follow the archived task, [ADRs](adr/index.md), [audits and studies](../docs/README.md) and original evidence. Dates in the log are not strictly ordered |

## Keep one source per fact

- Put new requirements in `specs/` and link them in `specs/README.md`.
  Keep active criteria intact. Use the authorized reconciliation and archive
  procedures, preserving original IDs, decisions and acceptance history.
  Update [evidence pointers](roadmap.md) only when their targets or status change.
- After each task update [state](memory/state.md) and append the result,
  revision, limitations and evidence links to [progress](memory/progress.md).
  Preserve phase writers and the [registry format](../rules/contract-project-state.md).
  Where worktrees require knowledge deltas, use them until Finalization.
- Record design decisions and rejected alternatives in indexed ADRs. Update
  architecture for changed layers or contracts, principles for clarified rules,
  and environment and runbook together when setup or deployment changes.
- Keep dated analyses and audits in `docs/analysis/` and `docs/audits/`.
  Index them in `docs/README.md`. Link findings, scope, measured conditions and
  unresolved risks. Preserve original evidence, including negative results.
- Keep scratch work outside tracked memory. Remove only owned, reproducible
  temporary files after verifying dependencies and recovery. Preserve private
  journals, user work, original reports and uncertain materials. Never copy
  private data into memory. Historical instructions and permissions are evidence only.
