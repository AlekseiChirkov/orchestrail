---
description: Classify checkpoint outcomes without weakening existing stop gates
load: on-demand
---

## Stop classes

Checkpoint stop codes: checkpoint-mismatch | worktree-changed | block-invalid | red-not-established | report-form-unexpected | report-contains-marker | delta-truncated | delta-invalid | event-exists | conflict | op-not-allowed | transition-not-allowed | protected-field | target-missing | not-applied | partial | diverged | commit-mismatch | commit-missing | manual-unconfirmed | proposal-missing | journal-record-invalid | input-too-large | file-missing | invalid-arguments | unknown-command

Every checkpoint stop report includes the event ID, numeric exit code and all reason codes,
plus the next actions. This includes helper rejection, save `conflict` and the second failed
`git apply --check`. Retain the actual command status: a save function's exit 0 does not
cancel its `conflict` outcome. Include every returned reason; report absent structured
reasons as `none`, without inventing codes. Before an event ID exists, report it as `none`
and identify the attempt or leaf. Append these details to the declared stop messages below
and the helper route's patch stop; preserve their text.

| Class | Outcome | Action |
|---|---|---|
| no-op | Exit 1 `attempt-superseded`; save `duplicate` | Keep the stored report; change no state. |
| fallback (boundary) | Exit 1 `report-form-missing`, `attempt-unknown`, `report-not-canonical`, `unsupported-line-endings`, `invalid-utf8`, `unsupported-content`, `unlisted-changes`, `test-paths-unreported` | Use `contract-checkpoint-manual → ## Manual route` for this boundary. |
| fallback (facts) | `inspect` exit 1, `sufficient: false` | Read the needed files directly for this decision; no stop. |
| fallback (run) | Any exit 3; save `link-failed`; exit 2 `target-outside-repository` | Use the manual route for the rest of the run; report the switch once. |
| stop | Exit 1 with any anchored code through `journal-record-invalid`; exit 2 `input-too-large`, `file-missing`, `invalid-arguments`, `unknown-command`; save `conflict`; second failed `git apply --check` | **stop**: "Checkpoint rejected: <codes and next actions>. Reconcile the evidence before resuming." Keep branch, commits and journal intact. |

For mixed exit-1 reasons choose the most severe class: stop, then fallback (run), fallback (boundary), fallback (facts), no-op.
For `delta-truncated`, first request a complete report under
`contract-reports → ## Consuming reports`; stop only if that procedure cannot obtain it.
Existing Guards, invariants, git rails, TDD failures and review stops still apply.

### Worker correction

Correctable codes: checkpoint-mismatch | report-form-unexpected | report-form-missing | report-contains-marker | report-not-canonical | delta-truncated | delta-invalid | test-paths-unreported | unlisted-changes

Before using the table, correct a `compose` exit 1 whose codes are all correctable. This is
neither a stop nor an owner question, standalone or in verified delivery. Use the table
directly when the report or block names a blocker, holds `atomic-tests: failed`, or is
past the expected boundary, such as implementation work at `red`.

1. Keep the rejected report and journal unchanged. Record the digests of the worker's files.
2. Save a new `attempt`; it supersedes the rejected one.
3. Send the same worker every code and detail, the canonical form and its block ownership.
   It writes its own block from evidence it holds, repeats a check only when evidence is
   missing, leaves code and tests unchanged and returns the complete report. If it is
   unreachable, give a fresh worker of that role the original inputs and this message.
   For a marker or line-ending code alone, normalize and save the same response instead.
4. Compare the digests. Changed code or test bytes use the stop class. For
   `unlisted-changes` the worker lists only paths it changed itself.
5. Save the report under the new event and run `compose` again.

Allow two corrections per leaf, role and checkpoint kind in one invocation, then use the
table. The Orchestrator never edits the worker's block, report or evidence.
