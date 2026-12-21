---
description: Serialize effort decisions and bind automatic launch grants.
load: on-demand
---

## Effort records

Have the sole state writer reread and validate protected `## Effort Decisions`
before every allocation. Create it after the last section on first use.
Append exactly one row atomically before acting. Never edit, remove or reorder
history. Every append failure stops dispatch visibly. On duplicate heading,
invalid row, key gap, duplicate allocation or orphan rejection, stop and report
only the first offending line number, never its contents. Restore from durable
history before resuming.

Use exactly these full lines with single spaces as shown:

```text
- <key> | <harness> | <role>/<stage> | model <model> | outcome <outcome> | requested <requested> | resolved <resolved> | source <source> | policy <policy> | reasons <reasons> | audit <policy-digest> <capability-digest> <runtime-digest> <rules> <baseline_resolved>
- <key> | rejected-by-harness
- <key> | <harness> | <role>/<stage> | model <model> | outcome <outcome> | requested <requested> | resolved <resolved> | source none | policy none | reasons <reasons>
```

- Key `<scope>.<role>.<n>` matches dispatch scope and role under
  `contract-effort-inputs`. Only Arbiter uses task. Count decisions and
  unavailable rows together from 1 in document order per scope and role,
  incrementing by one in decimal without leading zeroes. An interrupted
  launch consumes its durable key. Recreate with the next number.
- For decisions copy validated response fields. Format policy as
  `policy_id@policy_version`. Use `[a-z0-9][a-z0-9-]{0,63}` for IDs,
  `[0-9]+(\.[0-9]+){0,3}` for versions. Join ordered reasons and sorted
  unique rule IDs with commas. Use none for missing data or empty lists.
  Always write audit with policy byte digest, capability byte digest,
  observed runtime digest, rule IDs and baseline_resolved. Read legacy
  decisions lacking the entire suffix as unknown audit evidence.
- A rejection repeats a prior requested decision or unavailable key once
  without allocating. Unavailable rows follow `contract-effort-recovery`.
  Accept older unavailable rows with reasons resolver-unavailable alone.

Report each append immediately in run output, substituting the rejection
variant for a refusal:

```text
effort: <key> model <model> requested <requested> resolved <resolved|none> actual unknown (<reasons|none>)
effort: <key> rejected-by-harness
```

After automatic authorization and before launch, the sole writer must
durably append exactly one `grant: <decision-key> execution_id <execution_id>`
to separate protected `## Effort Bindings` atomically. Verify each key and
execution_id independently unique and paired against the runnable decision
and unchanged selection ledger. Validate history before allocation and
recheck the published binding before use. Missing, corrupt, duplicate or
ambiguous bindings or persistence failure prevent launch and require
reconciliation. Never infer authority from an effort row.
