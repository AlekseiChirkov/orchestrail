# ADR-0060: Return correctable worker reports before stopping

## Status

Accepted

## Date

2026-12-25

## Related Task

- Task: direct owner request, no task directory
- Related files: `rules/contract-checkpoint-stops.md`, `rules/contract-checkpoints.md`,
  `rules/contract-reports.md`, `scripts/controller-step.py`, `workflows/spec-run.md`,
  `workflows/deliver-spec.md`, `workflows/atomic-execution-tests.md`

## Summary

A checkpoint rejected only for the form of a worker report, or for a progress block the worker
did not write, goes back to that worker as a new attempt. The run stops only after two failed
corrections.

## Context

An autonomous delivery stopped after a valid RED because of three mistakes in one report. The
orchestrator had told the worker to return its progress block instead of writing it. The worker
wrote two list fields on one line, and the report contract did not say which fields are lists.
The controller named only "report forms" and "checkpoint block state". Every fact needed for the
repair was available, but the stop table required an owner to resume the run.

## Decision

- `contract-checkpoint-stops → ### Worker correction` lists the correctable codes and the
  procedure. It applies before the stop table and uses the existing superseding attempt.
- Blockers, failed tests, work past the expected boundary, changed code or tests and all other
  codes keep their class.
- Two corrections are allowed per leaf, role and checkpoint kind in one invocation.
- The report contract names the list fields. Worker assignments state who writes the block.
- Rejection details name the wrong fields and the recorded statuses, never report values.

## Alternatives

- **Let the controller accept single-line lists.** Rejected: it would guess item boundaries and
  would not repair an unwritten progress block.
- **Let the orchestrator edit the report or block.** Rejected: it would then author the evidence
  that it accepts.
- **Use the manual route for these codes.** Rejected: it would accept a boundary whose recorded
  state contradicts the report.

## Consequences

- An ordinary formatting mistake costs one message instead of an owner's return.
- The correction loop is an instruction for the orchestrator. The controller stays read-only and
  does not count corrections.
- Genuine blockers and safety gates still stop a delivery.
