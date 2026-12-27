---
description: Validation Step 5 — Execute fix-tasks via atomic execution → validation cycles
phase: validation
step: 5
reads:
  - "<spec>"
  - "<task-dir>/state.md"
  - "<task-dir>/plan.md"
  - "<subtask-dir>/description.md"
  - "code"
  - "tests"
  - "git"
writes:
  - "<task-dir>/state.md"
  - "<task-dir>/plan.md"
  - "code"
  - "tests"
  - "git"
  - "run-log"
called_by:
  - "validation"
loads:
  schema_version: 1
  mandatory:
    - path: rules/contract-execution-control.md
    - path: rules/contract-phases.md
    - path: rules/contract-state-files.md
    - path: rules/contract-state-fixes.md
    - path: rules/contract-state-layout.md
    - path: rules/contract-state-receipts.md
    - path: rules/contract-workflow-context.md
    - path: rules/bootstrap-validation.md
    - path: rules/contract-verification.md
  conditional:
    - condition_id: testing_method
      condition: "method.policy == v1"
      path: rules/contract-test-method.md
      on_unknown: load
---
Load the sources in `loads:` per `contract-loads → ## Runtime resolution`.

Invocation: `/validation-execute-fixes <task-directory>`
Called by: `/validation` as Step 5.

Task directory = provided argument (trailing slash optional).

---

## Guard

Before accepting earlier decisions or completion, read the first non-blank body line of
`## Contract Check`, `## Code Review` and `## Issue List`. A line beginning `blocked: verification check ` or
`stale: verification review pending` rejects that prior result. **stop**: "Verification check
<name, or stale review> requires refresh. Rerun its existing writer: `/validation-contract`,
`/validation-review` or `/validation-issues`, in dependency order." Preserve prior evidence;
write no issue decisions, fix assignments, execution or finalization on this path. Clean
sections continue through the existing guards below; presence alone does not clear a marker.

1. Read `state.md` in the task directory.
2. Check `## Phases → validation`. If `complete` → **stop**: "Validation phase is already complete. Re-running will overwrite existing artifacts. Confirm to proceed? (yes/no)" Wait for explicit confirmation.
3. Check `## Fix-Tasks → fixes-created`:
   - If the section is missing or the marker is absent → **stop**: "`/validation-create-fixes` has not been completed. Run it first."
   - If the marker is `complete`, compute current approval readiness below from current
     approvals, regardless of historical `fixes-count`. With no required pending fix, proceed
     to step 4's integration readiness; do not skip it solely because no new fix will execute.
4. Otherwise → continue.

---

## Context Bootstrap

Load the `bootstrap-validation` rule (`## Context Bootstrap`) before code reads or writes; perform the
full bootstrap when standalone. Quick tasks execute approved fixes inline in `/validation`.

For `method.policy == v1` apply `contract-test-method → ## Fix evidence`.

## Instructions

### Current approval readiness

For every caller, read the first non-blank body line of `## Contract Check`,
`## Code Review` and `## Issue List` in the current task state before reading the
approval decisions. If any line begins `blocked: verification check ` or
`stale: verification review pending`, **stop** and require the existing writers
`/validation-contract`, `/validation-review` or `/validation-issues` to refresh
the affected sections in dependency order. Preserve the existing decisions and
assignments while the refresh is pending.

Compute current approval readiness from the refreshed task and integration issue decisions
and their resolution evidence, every historical `Created:` assignment and composite fix
assignment, its complete description, plan row and progress block. Ordinary children with no
fix assignment require no issue-approval record. Retain prior approvals still supported by refreshed findings or resolution
evidence; a finding no longer being open is not itself revocation. Do not infer an assignment
from an identifier or an empty directory. Missing or conflicting ownership/approval evidence
is uncertain, not permission to run or exclude work. A successful authoritative refreshed
Issue List replacing earlier approvals can establish revocation without a new revocation
record or field; missing or contradictory evidence remains unresolved.

Exclude a fix as inactive only when authorization for its complete assigned scope was revoked,
the fix is demonstrably never-started and has no execution evidence. Verify not-started lifecycle
fields and the absence of attributable test results, code changes, commits and other execution
artifacts; a description and assignment alone are not execution. Any unapproved work that is
started or uncertain → **stop**: "Resolve the unapproved fix's actual scope and evidence before
continuing." For a grouped assignment, every issue must remain supported by current approvals
before running any of it; a partially approved group → **stop**: "Resolve all assigned issues
before running this grouped fix." Do not silently narrow or rewrite its description.

For a proven never-started partially approved group, first resolve authorization for the old
mixed assignment. Once its full-scope authorization is revoked, use `/validation-create-fixes`'s
existing append route and `/validation-classify-fixes` to assign only still-approved work.
Preserve the old assignment and description as history; never execute that original mixed
description or treat it as a currently authorized assignment for the remaining issues.

Preserve history: `Created:`, `fixes-count`, descriptions, assignments, `children:`, plan rows
and progress blocks remain intact. An inactive exclusion is derived, not a persisted status.
Ordinary work, approved fixes and completed work remain required unless the exact exclusion
above is proven. Every required fix must be assigned and `reviewed` before completion;
read its actual lifecycle fields, not the historical count. New approvals without assignments
return to fix creation. Exclude only proven inactive historical fixes from derived active
children; preserve ordinary, approved and completed children and the stored membership list.

For machine completion and delivery, the existing authorized state writer records an additive
`notes:` entry only after current classification and approval resolution are final:
`verification: withdrawn <fix-id> sha256:<approval-context>`. Under `/spec-run`, return it as
a delta for the orchestrator. Compute SHA-256 over canonical JSON: a UTF-8 object with sorted
keys, compact separators, literal Unicode and one trailing newline. Keys are `## Issue List`,
`## Fix-Tasks → ### Fix Classification`, and every exact `## Integration Issues (<id>)` heading;
values are their trimmed section bodies using the existing visible-state parser (fenced examples
excluded), with an empty string for absent classification. Duplicate sections are unresolved.
The last withdrawal entry must match this exact current authority; refresh it only after
re-proving eligibility, never by merely copying a new hash over contradictory evidence.

Keep all three atomic lifecycle fields and the plan status `not-started`, `last_action: not-started`,
empty `target_files:` and `blocker: none`; require no commits, PR, TDD results, source changes,
branch execution artifacts or other execution evidence. The machine exclusion accepts only exact
withdrawal entries in these notes and these known fields; unexplained content is uncertain.
Preserve valid `repo:` routing. Optional allocation metadata must contain valid `branch:` and
`base_branch:` names plus a full `base_commit:` together; `commits:` must be absent or empty,
and `pr:` absent, empty or canonical `none`. Before recording withdrawal, the authorized publisher
checks the actual local allocated branch still points exactly at that base and no attributable
work occurred. The before-completion reader checks only recorded evidence, with no Git or network
access. Delivery independently reads the exact local ref and base commit, stopping if missing or
divergent; it excludes unused allocation from delivery and cleanup groups without deleting its
branch or routing metadata.
Preserve older withdrawal entries. A current approval cannot be hidden by a hash: every surviving
issue needs exactly one distinct active reviewed assignment covering only approved work; unresolved integration
approvals stop. Use actual stored composite membership to locate relevant integration decisions, then match
classified issue numbers and titles against authoritative decisions. Membership alone does not
turn a task-approved child into an integration-approved fix. Equal numbers across scopes are
not matching identities; ambiguous authority stops. Preserve title identity when appending a
reason to an approval or deferral. An authoritative
successful replacement with both decision lists empty can revoke earlier assignments; no extra
Deferred entry is required. Missing historical classification or ambiguous issue ownership stops. Both completion
and delivery independently validate this predicate and classification uniqueness even without a
withdrawal note. Preserve the legacy path without concrete classification evidence; ordinary
leaves are never excluded by a note.

### Execute current work

1. Read `## Fix-Tasks → Created:` and match every listed ID to its plan row, description,
   and canonical leaf block. Include both `T-XX-fix-<slug>` and `T-XXc-fix-<slug>`;
   do not use a top-level-only glob. A missing artifact → **stop**: "Repair incomplete fix-task creation before executing."
2. Recompute current approval readiness after issue refresh. Execute only pending fixes
   for which all assigned issues are still backed by current approvals. Preserve
   valid prior assignments and completed fixes. A fresh unassigned approval resumes
   `/validation-create-fixes` through its append route before execution.
   Process fixes strictly sequentially in dependency order, with the readiness and resume
   rules from `/execution-execute`. `reviewed` skips; execution complete / plan `done` resumes at
   validation. Require `## Steps` and `## Acceptance Criteria` before running a leaf.
3. For each ready fix:
   - If needed, call `/atomic-execution <fix-description>`.
   - After successful execution, call `/atomic-validation <fix-description> --batch`.
     `--batch` records proposals, prompts for nothing, applies nothing.
   - A child failure/stop propagates immediately. Follow declared caller overrides for
     ambiguities; a blocker, Guard confirmation, or test gate still stops.
   - After review, run `/compress-state --auto` on parent state, preserving protected fields.
   - Re-read the Created list and plan after every cycle; composite integration may append
     approved fix siblings. Complete these before declaring the fix cycle finished.
4. Confirm every fix required by current approval readiness is `reviewed`; preserved
   inactive history does not block completion. Require successful integration evidence for
   every affected composite on the current tree and derived active children. If fresh
   integration is needed after withdrawal, resume `/atomic-validation-close` at step 5 with
   an already reviewed active child, through its bounded integration-only Guard. Keep all
   live verification blockers effective; no new composite invoker is introduced.
   Apply `contract-verification → ## Recheck` to each fresh review.
   Re-run `/validation-contract` and `/validation-review` for the changed surface; preserve original issue
   decisions and record resolution evidence. New findings require another decision cycle,
   not silent approval or replacement of the existing fix list.

Report: "Step 5 (Execute Fix-Tasks) complete. N fix-tasks reviewed."
Return to the caller; this is a progress marker.
