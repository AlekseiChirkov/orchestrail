---
description: Encode bounded shared-file changes without losing legacy deltas
load: on-demand
---

## Delta operations

Delta operations: plan-status | block-field | block-notes-append | section-append | request

Under `/spec-run`, put one JSON object per line in a fenced `delta` block for changes these
operations express. Return every other change in a free-text `delta` block. Agents author
operations only; the helper produces checkpoint records. Outside `/spec-run`, retain the
workflow's existing direct-write behavior.

| `op` | Required additional keys | Target and effect |
|---|---|---|
| `plan-status` | `row`, `from`, `to` | Change the `Status` cell of the `plan.md` `## Subtasks` row with matching `ID`; locate columns by header name. Use the plan vocabulary in `contract-phases → ## Canonical Status Formats`. |
| `block-field` | `block`, `field`, `from`, `to` | Change the named composite's `rollup` or `integration-validation` header segment, or its `blocker` field line; blocker text stays nonempty. |
| `block-notes-append` | `block`, `text` | Add `  notes: <text>` after the last notes field group of the composite block. |
| `section-append` | `section`, `lines` | Append the nonempty string list to `## Improvement Proposals (<leaf>)` or `## Integration Issues (<composite>)` in task state; create an absent section at EOF. Existing-line rewrites or upserts require a free-text block. |
| `request` | `action` | `compress-state` only; no patch effect; satisfied by the existing Orchestrator compression. |

Every string is single-line UTF-8 without CR, LF or NUL. Reject duplicate, unknown or missing
keys and wrong value types as `delta-invalid`; `lines` is the only list-valued field. Process
operations in order, each seeing earlier effects, under
`contract-delta-policy → ## Operation policy` before idempotence.

Classify `already-applied` when the current value equals `to` (including `from` = `to`), the
exact note exists in a notes group, or section lines occur contiguously. Otherwise classify
`apply` when `from` matches current content or the append text is absent; else `conflict`.

Preserve unknown fields and every untargeted byte for byte, including `state_receipts:`.
Keep header-segment positions. A Status cell starts with one space and pads to its previous
character length; if `to` is longer, use one trailing space. Preserve one blank line before
the next level-two heading and before a new section. Parse state blocks under
`contract-phases → ## Canonical Status Formats`.
