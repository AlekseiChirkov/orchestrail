---
description: Preserve state field ownership, lifecycle and legacy reader behavior.
load: on-demand
---

## State field semantics

These formats are the contract between all workflows. Do not rename, reformat, or extend them without updating every workflow that reads them.

**Top-level task `state.md`:**
branch_model: per-leaf | per-composite
A missing `branch_model:` reads as `per-leaf` when any block records `branch:`. Otherwise leave it unselected until `/spec-run` Step 3 writes it once after `flow:`. Manual runs omit it.

`flow:` is a top-of-file field (alongside `spec_path:`), set during Discovery by `/discovery-analyze` and defaulting to `full`. It selects the tier — see `contract-flow-tiers → ## Flow tiers (quick | full)` and the `contract-quick-flow` rule. `## Phases` uses the same format in both tiers. Finalization is additive: a missing `finalization:` marker means `not-started` for every reader and never invalidates prior Validation. Multi-phase fields (`active_phase:`, `spec_phase_count:`) keep their existing position after `spec_path:`.

**Parent `state.md` → `## Subtask Progress` (one block per T-XX):**

*Leaf block* (any subtask without children — this is the default):


The five git fields are written only when the task runs under `/spec-run` (see the
`contract-orchestration` and `contract-git-flow` rules). They are absent in ordinary manual runs, and readers
must not require them. `repo:` is written with them, at branch creation, only in a
multi-repository run (`contract-git-repositories → ## Multi-repository runs`); a block without it belongs to
the single repository of its task. `base_commit` is written once, at branch creation, and only replaced by verified replay, never
recomputed — it is the only input that lets `/restack` replay a branch after its parent was
squash-merged.

**Task `state.md` → `## Repositories`** (multi-repository `/spec-run` only; placed after
`## Phases`):



`cross_repo_dependencies:` lists every `plan.md` dependency whose two leaves belong to
different repositories, as `<leaf> (<repository>) → <dependency> (<repository>)`, or `none`;
`/spec-run` writes it when it resolves the stacks and refreshes it after each plan delta.
**Backward compatibility:** a task without `## Repositories` is a single-repository task;
every reader keeps its existing behaviour for it.


Written by `/atomic-execution-tests` (`red` / `pinned` / `n-a` / `failed`) and `/atomic-execution-implement` (`green`);
preserved by `/atomic-execution-finalize`, `/atomic-validation-close`, and `/compress-state`. `pinned` is characterization
mode — tests that pin existing behaviour and pass before the change, used for
behaviour-preserving work; it transitions only to `green`. Semantics → the `contract-tdd` rule.

**Backward compatibility (required of every reader):** a leaf block **without** an
`atomic-tests:` field is a pre-TDD task. Treat the missing field as `not-started`, do not
error, and do not retroactively demand RED for a subtask already `atomic-execution:
in-progress` — record `pre-TDD task, TDD step skipped` in `notes:` and continue. The field's
position (first status field, before `atomic-execution:`) is fixed; parsers must key on the
field name, never on ordinal position.

*Composite block* (a subtask that owns leaf children — written by `discovery-decompose` when a subtask is classified as Type 2 or is the product of Type 3 re-slicing):


A composite's `plan.md` Status reaches `reviewed` **only** after `integration-validation: complete`.

Detection rule: a block starting with `[composite]` is a composite block; all others are leaf blocks. Readers that encounter an unrecognized prefix must treat the block as a leaf (backward compatibility).

T-XX subdirectories no longer contain their own `state.md` or `plan.md`. All atomic-level progress lives in the parent task's `state.md → ## Subtask Progress`.

**`notes:` field rules:**
- `notes:` is ALWAYS written, even when empty. Example: `notes:`
- `/compress-state` must NOT remove an empty `notes:` line.
- `target_files:` is ALWAYS written, even when empty. Example: `target_files:`
- `/compress-state` must NOT remove an empty `target_files:` line.
- `atomic-tests:` is ALWAYS written in leaf blocks once `/atomic-execution-tests` has run, and is never
  removed or downgraded by a later workflow.
- `branch:`, `base_branch:`, `base_commit:`, `commits:`, `pr:` — once written by `/spec-run`,
  never removed, rewritten, or summarized by any workflow other than `/restack`. Losing
  `base_commit` makes the branch stack unrepairable; losing `commits` makes the run's history
  unreportable.
- `notes:` lines beginning with `tdd:` (test level, `none` justification, test amendments)
  are part of the TDD audit trail — `/compress-state` must NOT remove or summarize them.

**Composite field rules:**
- `children:` is ALWAYS written in composite blocks, even if only one child exists.
- `blocker:` is ALWAYS written in composite blocks, even when `none`.
- `notes:` in a composite block MUST include the classifier rationale (which signals fired).
- `/compress-state` must NOT remove or summarize composite block headers or field lines.
