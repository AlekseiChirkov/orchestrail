---
description: Resolve mandatory and conditional instruction loads
load: always
---

# Instruction loads

## Schema

Workflows require front-matter `loads:`. Rules may declare it. References and
principles cannot. Leave its value empty. Require schema_version 1 and mandatory
list. Optional conditional list. Write empty lists as `[]`.

Each path starts at source root: rules/<stem>.md, rules/reference/<stem>.md
or principles/<stem>.md. Use lowercase alphanumeric stems with single hyphens.
Optional sections: nonempty JSON array of exact heading paths joined by ` → `.

Conditional entries require unique condition_id, JSON-string condition and
on_unknown: load. Compare registry features and values with ` == ` or ` != `,
joining by ` and `. Any false comparison wins, otherwise missing means unknown,
otherwise true.

Indent fields/items/continuations 2/4/6 spaces. Except JSON conditions and
section arrays use plain `[A-Za-z0-9_./-]+` scalars. Reject unknown or duplicate
fields, tabs, comments, single quotes, anchors, aliases, tags, flow mappings and
multiline scalars. Other metadata contracts remain unchanged.

## Condition features

Condition feature task.flow: `full` | `quick`
Condition feature leaf.type: `leaf` | `composite`
Condition feature leaf.atomic-tests: status values for `atomic-tests` | `absent`
Condition feature leaf.atomic-execution: status values for atomic-execution / atomic-validation | `absent`
Condition feature invocation.mode: `standalone` | `child`
Condition feature run.orchestrator: `none` | `spec-run`
Condition feature flag.characterize: `yes` | `no`
Condition feature method.policy: `off` | `v1`

Resolve method.policy from verified delivery `testing-policy` (null means off).
Otherwise use `python3 <source>/scripts/testing-advisory.py --root <checkout> --policy`
at HEAD. Absent, untracked, unborn and non-Git mean off. Stop at the first
hook naming any invalid declaration. Off skips all method loads, reviews
and records outside direct skill use.

Read task.flow from flow (default full), leaf.type from Context type (default
leaf), leaf statuses from the parent leaf block using unique Canonical Status
Formats. Fresh workers are standalone. Only same-session invocations by a parent
are children. Use the active orchestrator and invocation's characterize flag.

## Runtime resolution

Runtime resolution: load every mandatory entry before the Guard; after the Guard, evaluate each conditional entry and load it when its condition is true or unknown; apply the same to the declaration of every loaded rule.
Unknown condition: load the target.
Name resolution: rules/<stem>.md is rule-<stem>, rules/reference/<stem>.md is ref-<stem>, principles/<stem>.md is principle-<stem>.
Missing or unreadable declaration: load in full every top-level rule and every principle, then report "loads: fallback-full — <reason>".
Unavailable mandatory target: **stop**: "Required instruction <name> is unavailable. Deploy with scripts/sync.sh and re-run."
Standalone or fresh worker: load the complete mandatory closure yourself; a parent's report or receipt is not loaded content.
Child in the same session: reuse an already loaded source only while its content is in context and unchanged.
Load report: after resolution, report "Loaded: <names>; conditions: <condition_id>=true|false|unknown".
Sections: an entry with sections loads its whole skill; the named sections are the part this workflow must apply.
