# Opting into risk-based testing

Both Claude Code and Codex use the same verified Orchestrail delivery source.
Before starting a **new** owned delivery, commit exactly one section in the
project's tracked `.ai/context/runbook.md` on the selected integration branch.

```markdown
## Testing method policy
testing-methods: v1
calibration: yes
```

Use `calibration: yes` for two independent assessments on every leaf.
With `calibration: no`, full testing still requires a blind omission review.
Either setting requires independent evidence review. Arrange qualified
participants, isolated Git checkouts and a supported native pytest or Vitest JUnit
report for executable checks before enrolling. Unsupported evidence holds work.

To keep ordinary delivery, omit the section or use only these lines.

```markdown
## Testing method policy
testing-methods: off
```

Keep examples fenced. Duplicate, malformed and unknown policies block admission.
A checkout edit or feature branch cannot enroll a delivery. Prior disabled
deliveries stay disabled. Prior quick tasks retain their read-only handoff.
Unowned tasks stop at the ownership check.

Run `/deliver-spec <spec-path> [--base <branch>]`. The parent binds the reviewed
draft and policy before Development. On enabled runs follow the
[versioned protocol](testing-methods-v1.md) from that same source. It covers
selection, independent review, recovery and publication. Short testing keeps
the normal test level and gates. Full testing adds explicit consequences and
controlled fault trials. Neither changes the workflow tier or requires a
suite-wide audit. Keep private records and native reports out of telemetry.

To recover a changed policy, restore the original declaration and guide or
follow the protocol's owner reconciliation procedure for an enabled replacement.
Switching off cannot bypass a bound obligation.

## Run a leaf outside delivery

For a task in a Git repository with a commit, use
`/test-method-select <task-dir> <leaf> --standalone`. Omit the leaf to
process the active plan in order. With no declaration, add
`--calibration yes` to request two blind assessments. The default is no.
The explicit command works even when automatic hooks are off.

1. Review the plan before writing tests. A reviewer uses
   `/test-method-review <task-dir> <leaf> --phase omission` when required.
2. Run `/test-method-evidence <task-dir> <leaf> --phase red` and wait for
   reviewed continuation. Then implement and obtain the independent verdict.
3. Run `/test-method-evidence <task-dir> <leaf> --phase validation`.
   Manual-only leaves need just this evidence phase. Reviewers use phases
   `red` and `evidence` and return findings to the coordinator.
4. Reopen after a fix. Amend before adding a case. Test the amended plan
   on the original baseline. Preserve earlier receipts.

A standalone result cannot approve a pull request. The coordinator may
adopt a plan under the [protocol](testing-methods-v1.md#standalone-records)
and repeat its evidence in an owned delivery. Only delivery reviewers
use `inventory` and `candidate` phases.

For controlled comparisons run `/test-method-pilot <config> --ledger <path>`.
Keep each panel separate. The report distinguishes comparable short panels
from full-risk comparisons. A report never grants rollout permission.
