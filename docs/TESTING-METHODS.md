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
participants, isolated Git checkouts and a supported native pytest JUnit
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
