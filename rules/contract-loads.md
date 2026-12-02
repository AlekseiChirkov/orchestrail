---
description: Resolve mandatory and conditional instruction loads
load: always
---

# Instruction loads

## Schema

Declare `loads:` in workflow front matter; rules may also declare it. Reference files
and principles cannot. Use schema_version 1, a required mandatory list and an optional
conditional list. Write empty lists as `[]`; leave the `loads:` value empty.

Each entry requires a source-root-relative path: rules/<stem>.md,
rules/reference/<stem>.md or principles/<stem>.md. Stems use lowercase letters,
digits and single hyphens. An optional sections field is a non-empty JSON array of
exact heading paths joined with ` → `.

Conditional entries also require a unique condition_id, a JSON-string condition and
on_unknown: load. Use comparisons with `==` or `!=`, joined by ` and ` with single
spaces. A conjunction is false if any comparison is false, otherwise unknown if any
feature is unavailable, otherwise true. Only registry features and values are valid.

Indent declaration fields by two spaces, list items by four and their continuation
fields by six. Use plain scalars matching `[A-Za-z0-9_./-]+` except JSON conditions
and section arrays. Reject unknown or duplicate fields, tabs, comments, single quotes,
anchors, aliases, tags, flow mappings and multiline scalars. Other front-matter fields
retain their own contracts.

## Condition features

Condition feature task.flow: `full` | `quick`
Condition feature leaf.type: `leaf` | `composite`
Condition feature leaf.atomic-tests: status values for `atomic-tests` | `absent`
Condition feature leaf.atomic-execution: status values for atomic-execution / atomic-validation | `absent`
Condition feature invocation.mode: `standalone` | `child`
Condition feature run.orchestrator: `none` | `pipeline` | `spec-run`
Condition feature flag.characterize: `yes` | `no`

Read task.flow from the task's flow field (absent means full); leaf.type from the leaf's
Context type (absent means leaf); leaf statuses from the parent leaf block. Resolve
status values from the unique Canonical Status Formats section. A fresh worker is
standalone; child means invoked by a parent in the same session. Derive run.orchestrator
from the running orchestrator, and flag.characterize from the invocation flag.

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
