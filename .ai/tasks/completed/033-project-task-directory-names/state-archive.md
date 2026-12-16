# state-archive — 033-project-task-directory-names

Archived after discovery: complete.
Read by Validation-phase workflows when full context is needed.
Do not edit manually.

## Archived Task Analysis
### Goal
Deliver the in-place refinement of the project-defined task directory names specification
as the accepted source of record: the shipped naming behavior is already implemented, so the
work records the refined specification in the project knowledge base and verifies that the
documented contract still holds against the repository.

### Affected Parts
The specification file itself (already refined and independently reviewed at 96/100), the
roadmap entry in `.ai/specs/README.md`, `.ai/memory/state.md` and `.ai/memory/progress.md`.
No workflow, rule, script or template changes: the spec states it is documentation and
verification only (assumption A-06 of the spec).

### Codebase Analysis
Verified at the starting tip: the naming rule at `rules/contract-spec-phases.md:15-35`,
Discovery matching at `workflows/discovery.md:130-143`, bug-fix matching at
`workflows/bugfix.md:67-76`, delivery resolution at `scripts/delivery_state.py:118-163`,
archived-phase inspection at `scripts/finalization_history.py:18` and `:94-127`, and the
template sections at `templates/.ai/README.md:62` and `templates/.ai-umbrella/README.md:104`.
Files read: 8/12 (6 entry-points, 2 deeper); no additional source files needed.

### Open Questions
None blocking. The specification's own Q-01 (control characters in the completion header) and
Q-02 (a custom-named first phase without a number) are non-blocker follow-ups outside this task.

## Archived Solution Design — Variants
1. Record-only leaf: edit the roadmap entry, the active-work line and the session log, then run the two existing check scripts. Advantage: smallest reversible change that matches the specification's documentation-and-verification scope. Disadvantage: no new automated assertion. Risk: low.
2. Add new smoke assertions to the frozen validator inventory for the phrases the specification proposes. Advantage: pins the naming rule text. Disadvantage: changes `scripts/validate-contracts.sh`, which requires re-pinning source-guard digests, and contradicts the specification's no-code-change assumption. Risk: medium, wide blast radius.
3. Do nothing beyond the specification file. Advantage: zero extra change. Disadvantage: leaves the delivered status unrecorded and the task without a verifiable leaf. Risk: low, but incomplete.

## Archived Solution Design — Rejected
- Variant 2: contradicts the specification's no-code-change assumption and forces a source-guard re-pin for documentation-level value.
- Variant 3: leaves the delivered status unrecorded.
