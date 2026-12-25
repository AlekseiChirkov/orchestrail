# ADR-0061: Bounded duration of the full check

## Status

Accepted

## Date

2026-12-25

## Related Task

- Task: direct owner request, no task directory
- Related files: `tests/git-rails.sh`, `scripts/validate-contracts.sh`,
  `scripts/scoped_verification_engine.py`, `scripts/finalization_evidence.py`,
  `scripts/check-phase-finalize.py`, `hooks/log-step-hook.sh`

## Summary

The full contract validator should finish within 15 minutes on the owner's Mac. Repeated tests go,
and each distinct check stays.

## Context

A full run took 33 minutes with two parallel groups. One group, the git hook tests, took 27 of them:
about a thousand table cases ran twice, once in the decision core and once more through the shell
hook. Two other tests failed at their time limits because product code started a process per file or
read a transcript byte by byte.

On 2026-12-25 the owner asked to remove redundant tests and checks that are not required, to keep
only what matters, and to bound the checks at 15 minutes. The owner then told the work to proceed.

## Decision

- Every table case runs in the decision core. Through the shell hook runs a sample chosen by code:
  a case joins when it adds a table, a result, a permission mode, a directory, an environment or
  registry setup, or an unusual input form. A test selected by name still takes both routes.
- Repeated runs of one hook event are replaced by one test of byte-identical output for each kind of
  decision.
- Fixture repositories are built once per run and restored for each test.
- A slow test caused by slow product code is fixed in the product code. Time limits are not raised.
- The finalization suites that deployment runs after the validator use up to four worker processes.
  The finalization helper reads the origin settings and the repository layout in one Git call each and
  remembers, for one process, only facts about full object IDs and branch-name syntax. Refs,
  configuration, remotes and worktree state are read again each time.
- The run-log contract checks change all keys in one run and require that each key is named.

## Alternatives

- **Drop whole suites from the default run.** Rejected: defects in them would reach deployment.
- **Raise the time limits.** Rejected: it hides slow product code that also slows real sessions.
- **More parallel groups.** Rejected: the largest group sets the duration, and a loaded host makes
  time-limited tests fail.

## Consequences

- The git hook group runs 2089 tests instead of 3026. The set of distinct decisions, reasons and
  rules is the same before and after, both in the core and through the hook.
- The sample reads the declared result of a case. A new case that omits its rule can stay outside
  the sample, but still runs in the core.
- If an object is deleted or grafts change during a single finalization helper call, a remembered
  ancestry fact is not read again in that call.
- A much loaded host can still exceed the bound.
