---
description: Keep coherent leaf boundaries and explicit decomposition limits
load: on-demand
---

## Decomposition Rules

Record alternatives under `protocol-decomposition-boundaries → ## Structural boundaries`.

A subtask (T-XX) must represent a logical unit of work, not an individual operation.

Criteria for a valid subtask:
- Groups related operations around a single domain or module
  (e.g., "Terraform staging module" — NOT "create variables.tf" + "create outputs.tf" as separate tasks)
- Contains between 3 and 15 implementation steps internally
- Is independently verifiable (has a clear done-state)
- Is NOT split by operation type (create / configure / validate must live together inside one subtask)

Decomposition limits:
- Target 8 subtasks per task (soft guidance, not a hard limit)
- If natural decomposition produces more than 8, compare coherent merges with splitting the task. In `--step-by-step` mode, present both options and wait for explicit user decision. In autonomous Discovery, use the Autonomous Decision Protocol and record the choice; do not merge unrelated components merely to reach 8.
- If a candidate has fewer than 3 steps, merge it only with a coherent neighbor that
  preserves one testable component and one AC cluster. If no such merge exists, re-slice
  the boundaries through the Autonomous Decision Protocol. If the minimum and leaf-health
  constraints cannot both hold, stop and report that conflict for an explicit decision.
  Never pad steps or merge independent components solely to reach the minimum.

These rules apply strictly during `/discovery-decompose` and must be enforced before `/discovery-finalize` runs.
