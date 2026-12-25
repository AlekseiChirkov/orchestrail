# ADR-0063: Reuse of a passed validation in sync

## Status

Accepted

## Date

2026-12-25

## Related Task

- Task: direct owner request, no task directory
- Related files: `scripts/sync.sh`, `scripts/validation-record.py`, `scripts/deploy-skills.py`,
  `scripts/check-deploy-skills.py`

## Summary

Sync looks for active consumers before its checks, and on request skips the contract validator when
it passed for exactly the same inputs within 24 hours.

## Context

Sync decided about active consumers only at the deploy step. A deferred deployment therefore cost
the full checks, about 14 minutes, and the next attempt repeated them on the same commit.

## Decision

- Before the checks, sync asks the deploy engine whether deployment would defer. The answer uses the
  same task and change detection and writes nothing. The deploy step decides again under its lock.
  `--force` and `--stage` skip the early check. An error in it leaves the decision to the full run.
- A validator that passes inside a live sync leaves a private record in
  `${XDG_STATE_HOME:-~/.local/state}/orchestrail/validation.json`.
- The record is bound to the checkout path, commit, index, content and mode of every file including
  ignored ones, private pattern file, platform, main tools and `ORCHESTRAIL_*` settings. Only
  untracked bytecode, `output/`, `logs/runs/`, `logs/.active/` and `.DS_Store` are left out.
- `--reuse-validation` accepts the record for 24 hours. Any difference, damage, unsafe permission or
  missing Git runs the validator. Without the flag the validator always runs.
- A failed validation removes the record. Inputs that change during validation leave none.
- The finalization suites and the instruction check always run.

## Alternatives

- **Reuse without a flag.** Rejected: skipping a check stays an explicit choice.
- **Bind to the commit only.** Rejected: uncommitted and ignored files also reach the checks.
- **Write the record from the validator.** Rejected: test fixtures run it many times and would touch
  the owner's record.

## Consequences

- A repeated sync of the same checkout skips the longest check. A first sync of new content is not
  faster.
- A validator started by hand leaves no record.
- An early deferral also leaves hook installation and the legacy report undone.
- Tools outside the listed ones can change without withdrawing a record.
