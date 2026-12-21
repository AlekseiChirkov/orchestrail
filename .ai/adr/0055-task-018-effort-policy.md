# ADR-0055: Decisions for Task 018 — Reasoning effort policy

## Status

Accepted

## Date

2026-12-21

## Related Task

- Task: .ai/tasks/todo/018-reasoning-effort-policy
- Related pull request: https://github.com/AlekseiChirkov/orchestrail/pull/430
- Related files: scripts/effort-policy.py, rules/contract-model-reasoning.md

## Summary

Preserve eligible worker settings while allowing an owner to request supported levels with auditable constraints.

## Context

Generic worker availability and CLI configuration do not prove that the spawn accepts an argument. Inherited and named selection already have separate dispatch authority.

## Decisions

### Decision 1: Resolve evidence before dispatch

**What was decided:**

Use a scoped sub-agent-effort capability with an exact runtime, ordered values, default and parameter. Treat missing evidence as unknown. Read bounded versioned owner policy offline. Resolve the applicable recommendation or harness default before targets, minimums, escalation and live gates. Preserve the session-only recommendation path with observed support unless explicitly denied. An owner raise may select the verified top setting. Require matching approved comparative qualification to lower an otherwise protected baseline.

Record protected Effort Inputs beside the provider checkpoint. Append Effort Decisions before dispatch and Effort Bindings before using a grant. Keep actual effort unknown without independent observations. Stop on invalid enabled policy, unmet enforced floors, unsafe baseline loss, broken persistence or grant conflict. Preserve inherited omission and exact authorized pairs. Reconcile uncertain creation without reusing authority.

**Why:**
Only current support and verified comparisons can authorize a change. A ledger grant applies to one exact invocation.

**Alternatives:**

Changing the selection ledger couples model selection to invocation evidence and breaks compatibility. Direct policy substitution lacks qualification and retry safeguards.

**Consequences:**

An explicit refusal may require reconciliation. The standalone suite is a separate release check. Disabling the policy preserves ordinary recommendations and leaves audit history intact.

**Related files:**
- scripts/effort-policy.py
- rules/contract-model-reasoning.md

## Questions and Answers

| Question | Answer | Impact on implementation |
|---|---|---|
| How should an unavailable resolver behave without policy? | Preserve eligible existing recommendations. | Record unavailable resolution separately and keep authorization gates. |

## Rejected Options

Replacing the provider checkpoint would change the meaning of existing grants.

## Implications for Future Work

Review scoped support and independent measurements before enabling a new default. A comparison does not grant tool access.

## Verification

Independent reviews covered bounded policy parsing, effort ordering, comparative evidence and dispatch recovery. Use the standalone policy check for the full acceptance matrix and the standard validator for frozen consumers.

## References

- docs/EFFORT-POLICY.md
- scripts/check-effort-policy.py
