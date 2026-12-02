# state.md — current task-level state and active work

## Purpose
The agent writes here the current state of all active tasks: which tasks are
in progress, their phase status, and any deferred or blocked items. This is
the canonical task-level context loaded at the start of every session.
Answers "what is the current work in flight?" Updated after every phase
transition.

## Structure

## Active Tasks
One entry per task: name, link to task directory, current phase, status.
Entry format: `contract-project-state → ## .ai/memory/state.md Entry Format`.
A task waiting on an external dependency stays here with `status: blocked` — there is no
separate blocked section.

## Done
Completed tasks. `/validation-finalize` moves an entry here from `## Active Tasks` when validation
completes with no deferred items. Separately invoked `/finalization` reconciles this entry
and current links after integration; preserve prior Validation and report finalization outcomes
from the stable journal without implying deployment or closing unfinished product scope.

## Deferred
Tasks or items explicitly postponed, with reason.

Later phases of a multi-phase spec are recorded here by `/discovery-finalize` in this format:
`- <basename> phase <K>/<M> | deferred | reason: later phase of <basename>, starts after phase <N> validation complete`
