---
description: Request reasoning effort only with current support evidence.
load: on-demand
---

## Reasoning effort

For a complete `@session-default` checkpoint, null effort means inherited even
when configurable. Omit both overrides. Report actual effort only if independently
observed. Never use an inherited route to bypass explicit instructions.

For each named leaf, read its reasoning effort recommendation and support evidence from
`## Model Selection`. Before dispatch, observe the current tool's supported effort levels
for the resolved model again; request the recommended level only if currently supported
and configurable. If the model changes, reassess effort for that model. If support is
unknown or the recommended level is unavailable, report the mismatch and stop that
explicit effort request; never silently substitute a level. If effort is explicitly not
configurable, use the tool's default and report it as unknown. Legacy tasks without a
recommendation retain their existing execution behavior without claiming a level was
selected. Inline execution cannot switch its own reasoning setting. Report recommended,
requested and actual reasoning separately; actual remains unknown unless separately
observed for this execution. Model identity receipts alone do not establish reasoning.
