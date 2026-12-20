---
description: Assign full-flow criteria, interfaces and integration owners to verifiable work
load: on-demand
---

## Coverage and Interfaces

### Identify criteria

Read `spec_path:` from task state relative to the parent of the nearest enclosing
`.ai` (absolute paths unchanged), or task `description.md` if absent. Use the whole
source unless `active_phase: N` selects the preamble plus phase N up to the next
phase heading. Match unfenced `^#{2,3} Phase ([0-9]+)\b`. Reject malformed selectors
or anything other than one match.

Read all Acceptance Criteria headings in scope, case insensitive after optional
number and period. Count top-level items in document order. Nonblank prose alone
counts as one unstructured item requiring ordinals. Ignore list markers, optional
checkboxes and leading emphasis or backticks. Exclude only withdrawals starting
with `AC-<digits>`, optional closing formatting and parenthesized requirement IDs,
then `—` or `:` and the word Withdrawn (case insensitive).

Keep leading `AC-<digits>` tokens ending before a non-alphanumeric or line end
if all active items have unique labels. Otherwise number all from `SPEC-1`.
Without active items use distinct leading `DC-<digits>` tokens from
`## Task Analysis → ### Assumptions` items in order. Require at least one criterion.

### Record responsibility

Write one `## Coverage` table in `plan.md` with one row per criterion.

`| Criterion | Subtasks | Integration owner |`

List distinct comma-separated IDs matching `T-[0-9]{2,}[a-z]?(-fix-[a-z0-9]+(-[a-z0-9]+)*)?`.
Require at least one except for these exact alternatives with owner `—`.

- `withdrawn — amendment` requires authorized `- Amended: withdraw <id>`
  under `### Description Amendments`.
- `deferred — phase <K>` requires a preamble criterion, active N, one later
  source phase K, one matching `## Spec Phases` entry starting
  `- phase <K>: deferred — ` and one assumption
  `- Defer <id> to phase <K> — <source and rationale>`.

Write one `## Interfaces` section containing `None` alone or this table.

`| Interface | Producer | Consumers | Contract | Integration owner |`

Use unique domain names matching `^[a-z0-9]+(-[a-z0-9]+)*$`. Name one producer
and one or more distinct comma-separated consumer IDs excluding it. Replace initial
`pending-design` with `INV-<n>` pointing to a dedicated shape item in
`## Solution Design → ### Invariants` (one-based source order). Only pre-batch
orchestrated Discovery permits `pending:Q<n>` with exactly one corresponding
`- Q<n>:` entry under `## Open Questions (batch)`.

For active rows count all listed parties. Allow `—` only for a sole leaf.
Otherwise choose an integration owner, also allowed for singletons.

- A composite containing every party among itself and its children.
- A party depending transitively on every other party through explicit edges.
- `task` for Validation when the design Acceptance Criteria include the criterion ID
  as a token (letters, digits and hyphens bind), or the interface has a resolving
  invariant or allowed provisional contract.

### Link descriptions

Match directory names by longest plan ID equal to the name or preceding a hyphen.
Require one readable `description.md` per required ID. In top-level Acceptance
Criteria items add one or more `(covers: <ref>, …)` tags for every listed party
and subtask owner, including composites. Use criterion IDs or `interface:<name>`.
Ignore tags elsewhere. Reject any association absent from its valid table,
including withdrawals and deferrals.

In each Discovery leaf Context write exactly one `- Exclusive resources: none`
or `- Exclusive resources: <name>[, <name>]…`. Require unique case-sensitive
trimmed nonempty names excluding commas and `none`. Omit for composites.
