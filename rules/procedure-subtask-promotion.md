---
description: Promote an unhealthy leaf without losing tests or ownership boundaries
load: on-demand
---

## Runtime self-correction (tripwire)

During atomic execution of a leaf (`atomic-execution-implement`), if any of these conditions arise:
- Steps balloon: more implementation steps are discovered than originally listed, crossing the leaf-health boundary.
- A second independently-testable component appears that was not anticipated during decomposition.
- Acceptance Criteria actually split into two or more independent verifiable clusters.

Then invoke the **Composite Promotion Protocol**:
1. Stop current atomic execution immediately.
2. Re-classify the current leaf as a composite. Update its `description.md → ## Context` to add `type: composite`.
3. Redistribute the leaf's steps into sibling children: create T-XXa, T-XXb, … directories with `description.md` files containing the redistributed steps and scoped AC.
4. Update `plan.md`: change the T-XX row `Type` to `composite`; add child rows (T-XXa, T-XXb, …) with `Type: leaf`.
5. Update `state.md → ## Subtask Progress`: replace the leaf block with a composite block; add leaf blocks for each child.
6. Depth-2 cap holds — do not promote a child of a composite.
7. Stop after recording the promotion and preserve existing test evidence. In orchestrated mode, return shared-artifact deltas instead of writing them. Report the proposed first child (T-XXa) and wait for the required promotion decision; do not start it automatically.
