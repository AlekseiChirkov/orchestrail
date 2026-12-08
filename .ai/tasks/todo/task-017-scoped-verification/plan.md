# Scoped verification implementation plan

## Subtasks

| ID | Name | Key Steps (summary) | Depends On | Type | Status | Model (Claude) | Model (Codex) |
| --- | --- | --- | --- | --- | --- | --- | --- |
| T-01 | Prepare review evidence and manifests | Resolve the worktree, plan check and coverage inputs, build the exact change manifest | — | leaf | reviewed |  | gpt-6-astra |
| T-02 | Execute checks and verify their receipts | Resolve effective inputs, execute or reuse one check, validate both forms of captured evidence | T-01 | leaf | reviewed |  | gpt-6-astra |
| T-03 | Publish review records and plan rechecks | Read independent history, select required coverage, validate and publish one immutable record | T-02 | leaf | reviewed |  | gpt-6-astra |
| T-04 | Apply verification across review workflows | State the canonical review procedure, wire callers and coordinator handoff, prove freshness and stale-state gates | T-03 | leaf | reviewed |  | gpt-6-astra |
| T-05 | Document and verify scoped verification delivery | Describe operation and deployment, record design and audit decisions, verify the complete release contract | T-04 | leaf | reviewed |  | gpt-6-astra |
| T-06-fix-review-blockers | Enforce current review evidence at every acceptance boundary | Reject stale approvals, preserve stopped composite state and verify receipt reuse at publication | T-05 | leaf | reviewed |  |  |
| T-07-fix-review-authority | Require current review evidence at completion and publication | Bind approved fixes, active composite evidence and all check receipts to the current decision and source | T-06-fix-review-blockers | leaf | in-progress |  |  |

## Execution Strategy

Run in dependency order on one verified branch stack. Exercise tests before implementation and submit each reviewed leaf for independent promotion after task validation.

## Decomposition Decisions

| Subtask | Decision | Signals | Rationale |
| --- | --- | --- | --- |
| T-01 | leaf | S1=3, S2=1, S5=1 | CLI, Git and runbook parsing, exact source and evidence hashing, coverage and subject preparation. Review history and verdict enforcement follow in the record slice. |
| T-02 | leaf | S1=3, S2=1, S5=1 | Test capture delegation, portable launch interruption, exact tree and output verification, bounded reuse. Reuse fixtures may provide a previous accepted record from exact specimen data; public record production follows. |
| T-03 | leaf | S1=3, S2=1, S5=1 | Review record provenance and immutable publication, finding-led carry and expansion, exact failure outcomes. The workflow owner and state-marker integration follow. |
| T-04 | leaf | S1=3, S2=1, S5=1 | Instruction sources and independent contract cases only. Preserve frozen validator checks and existing GREEN, critical-failure, verdict, issue and composite trigger contracts. |
| T-05 | leaf | S1=4, S2=1, S5=1 | User-facing documentation, the Accepted ADR, audit proposal disposition, full release checks and deployment staging. Add the new ADR file under the next verified index number. |
