---
description: Record structural evidence for full-flow merge and split decisions
load: on-demand
---

## Structural boundaries

In `plan.md` write `economics: structural-only` as the first nonblank line of
`## Decomposition Decisions`, before the classifier table. Allow exactly one
`economics:` line. Forbid cost, token, probability and duration estimates in
plans and descriptions. Never split solely for a cheaper model. Keep alternative
policy evaluation in a separately approved golden-run comparison.

After the classifier table add one `### Boundary Alternatives` subsection.
Write `None — <nonempty reason>` alone if no alternatives were considered.
Otherwise record each considered merge or split in one row.

`| Alternative | Kind | Candidates | Outcome | Codes | Evidence |`

Assign unique `B-<n>` IDs. Name candidate units or IDs and cite observed
conditions as evidence. Require nonempty cells. Use only these comma-separated
codes for each Kind and Outcome.

- `merge` / `chosen` requires all five. `one-result` means joint acceptance
  for one coherent outcome. `compatible-files` requires compatible file and
  interface ownership and ordering. `context-fits` requires no hidden spec
  context. `no-intermediate-gate` preserves all approvals and independent
  verification boundaries. `compatible-risk` requires compatible risks and
  quality floors with no critical work hidden in mechanical changes.
- `merge` / `rejected` requires at least one of `separate-results`,
  `leaf-health` (violates S2 or S5 unity), `incompatible-files`,
  `context-too-wide` (including unclear impact), `intermediate-gate`,
  `incompatible-risk`, `architectural-boundary`.
- `split` / `chosen` requires at least one of `separate-acceptance`,
  `architectural-boundary`, `incompatible-conditions`, `context-too-wide`,
  `contended-interface` (competing changes need ordered stages), `uncertainty`
  (localized uncertainty, criticality or expected rework).
- `split` / `rejected` requires at least one of `one-result`,
  `no-independent-verification`, `leaf-health`, `below-minimum-steps` (under three).
