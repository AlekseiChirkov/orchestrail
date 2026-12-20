## Subtasks

| ID | Name | Key Steps (summary) | Depends On | Status | Model (Claude) | Model (Codex) |
|----|------|---------------------|------------|--------|----------------|---------------|
| T-01 | Policy admission | Parse tracked runbook declarations strictly → Retain legacy and disabled behavior and expose the enabled child binding | — | reviewed |  | @session-default |
| T-02 | Independent method selection | Classify full triggers and short boundaries → Bind scope, thresholds, guarantees and supersession to the policy and reject stale decisions | T-01 | reviewed |  | @session-default |
| T-03 | Behavioral evidence | Capture immutable native invocation and effective input identity → Publish reviewer-bound guarantee results with explicit characterization and no-test paths | T-02 | reviewed |  | @session-default |
| T-04 | Candidate admission | Freeze prefix inventory including prerequisites, combined obligations and same-branch fixes → Gate retarget, merge, retries and reconciliation while preserving expected-head and race protection | T-03 | reviewed |  | @session-default |
| T-05 | Pilot comparison | Freeze versioned inputs and evidence for each risk class → Enforce miss disposition, suspension and independent recovery with version changes when required | T-01 | reviewed |  | @session-default |
| T-06 | Workflow qualification | Connect policy admission and planning before scenarios → Qualify enabled and disabled flows against both packaged distributions including legacy handoffs | T-04, T-05 | reviewed |  | @session-default |
| T-07 | InvestAI trial | Freeze real financial or access and operational tasks, reference, hidden faults and budget independently before authors start → Audit cost, detection and missed guarantees and record the decision and limits | T-06 | reviewed |  | @session-default |
| T-08-fix-validation-fixtures | Validation fixture compatibility | Restore real Git inputs and recheck pinned sources | T-07 | reviewed |  | @session-default |

## Execution Strategy

Use one reviewed branch per leaf in table order. The policy, planning and evidence gates build sequentially on the existing controller. The pilot is isolated and follows qualification. Only the coordinator writes shared files. No concurrent worktrees.

## Decomposition Decisions

| Subtask | Decision | Signals | Rationale |
|---------|----------|---------|-----------|
| T-01 | leaf | S1=4, S2=1, S3=1, S4=false, S5=1 | Bind project opt-in to the accepted draft, Git base and shipped policy before development. |
| T-02 | leaf | S1=4, S2=1, S3=1, S4=false, S5=1 | Choose a risk method before planning, retaining independent assessments and superseded scope. |
| T-03 | leaf | S1=4, S2=1, S3=1, S4=false, S5=1 | Bind RED and Validation verdicts to inspected native evidence and independent review. |
| T-04 | leaf | S1=4, S2=1, S3=1, S4=false, S5=1 | Require complete applicable evidence for each actual merge candidate before any integration mutation. |
| T-05 | leaf | S1=4, S2=1, S3=1, S4=false, S5=1 | Evaluate frozen comparisons across three arms, account for incomplete evidence and enforce suspension. |
| T-06 | leaf | S1=4, S2=1, S3=1, S4=false, S5=1 | Wire the enabled flow into both harnesses while preserving ordinary delivery. |
| T-07 | leaf | S1=4, S2=1, S3=1, S4=true, S5=1 | Run a private matched InvestAI comparison and publish its sanitized findings. |
| T-08-fix-validation-fixtures | leaf | S1=3, S2=1, S3=1, S4=false, S5=1 | Combined validator compatibility, approved issue 1. |

Seven independently testable boundaries score 4/5/5/5/5 for simplicity, reversibility, fit, testability and containment. Combining policy, evidence and publication scores 3/2/3/2/2 because a single failure would obscure three distinct gates. Only the final trial reads a separately frozen project revision.
