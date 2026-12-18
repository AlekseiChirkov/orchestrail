# macOS host test failures

## Source

Owner request of 2026-12-18 (language: Russian, translated): record the old failures that
reproduce on the base commit and are not caused by a change as a separate specification.
They were first listed as a pre-existing, informational finding of the task review for
specification 039 and re-measured on 2026-12-18 on the owner's macOS host (Darwin 25.3,
Python 3.13, stock PATH plus the prerequisites of specification 031).

## Context & Problem

Specification 031 made the validator and `scripts/sync.sh` pass on macOS. Three groups of
checks still fail or refuse to run there for reasons that belong to the host, not to the code
under test. They reproduce on the base commit and on `main`, so they hide real regressions:
a contributor on macOS cannot tell a new failure from these.

- `scripts/check-scoped-verification.py`, two tests, re-measured 2026-12-18 (213 run, 1 failure,
  1 error):
  - `CheckRunTests.test_unmerged_unreadable_and_non_utf8_paths_are_unknown` errors in the
    fixture when it creates `src/raw-\xff.py`: the host file system rejects a file name that is
    not valid UTF-8 (`OSError: [Errno 92] Illegal byte sequence`).
  - `ReceiptBoundaryTests.test_unreadable_shell_is_unknown_input_even_when_it_executes` fails
    because the copied system `bash` with mode `0o111` does not run on macOS (command exits 1
    instead of 0); on Linux an execute-only interpreter still runs.
- The disposable-repository fixtures of `scripts/check-phase-finalize.py` (and the suites that
  reuse them, such as `scripts/check-finalization-record.py`) create projects under the
  default `TMPDIR`, which on macOS is `/var/folders/...` and `/var` is a symbolic link to
  `/private/var`. The finalization helpers refuse a symbolic link in a path
  (`finalization_support.safe_path`: `Symlink is not permitted: /var`), so every fixture that
  runs a real helper fails unless `TMPDIR` is set to a physical directory.
- Not reproduced on 2026-12-18: the `OracleContract` pair of `scripts/check-lint-instructions.py`
  that the review of specification 039 listed. Both tests pass on the host, with the default
  and with a physical `TMPDIR`. The earlier failure is not carried into the requirements.

## Goal

Make the three groups either pass on the macOS host or skip with a stated host reason, so that
a failure on macOS means a regression, without weakening any assertion on Linux.

## Scope

The fixtures and host-capability guards of the checks named above, and the runbook text that
tells a macOS contributor how to run them.

## Out of Scope

Changing product behavior of the finalization helpers (they keep refusing symbolic links),
changing `scripts/run-tests.sh` (Linux-only by owner decision), regenerating the coverage
baseline, and the Linux results of any check.

## Actors & Roles

The owner and contributors who run the suites on macOS; the validator that reports results.

## Terminology

- **Host limitation**: a behavior of the host operating system or file system that makes a
  fixture impossible to build, as opposed to a defect in the code under test.
- **Physical temporary directory**: a temporary directory whose every path component is a
  real directory, not a symbolic link.

## Requirements

- REQ-01: WHEN a check needs a file name that is not valid UTF-8 and the host file system rejects it, THE SYSTEM SHALL skip that case with a reason that names the host limitation, and SHALL still run the case wherever the host accepts the name.
- REQ-02: WHEN a check needs an interpreter that is executable but unreadable, THE SYSTEM SHALL build that fixture in a way the host can run, or skip the case with a reason that names the host limitation after a capability probe shows the host cannot run it; THE SYSTEM SHALL NOT infer the host from the operating system name alone.
- REQ-03: WHEN a finalization fixture creates a disposable project, THE SYSTEM SHALL place it under a physical temporary directory, resolving a symbolic link in the temporary root first, so that the helper's symbolic-link refusal is not triggered by the host layout.
- REQ-04: THE SYSTEM SHALL keep every assertion that currently runs on Linux unchanged in strength and in the cases it covers.
- REQ-05: WHEN a contributor runs these checks on macOS, THE SYSTEM SHALL report either a pass or a skip that states the host reason, and a failure SHALL indicate a regression.
- REQ-06: THE SYSTEM SHALL document in the runbook which cases skip on which host limitation and why.

## Data Model

None. No stored record changes.

## Contracts & Interfaces

The unit-test fixtures and their skip reasons; the runbook section for running the checks on
macOS. No command-line or file-format contract changes.

## Non-Functional Requirements

A skip reason names the limitation in one sentence. The fixtures add no new third-party
dependency and no network access.

## Edge Cases & Failure Modes

- A host that accepts non-UTF-8 names runs the case; a host that rejects them skips it, and
  the decision comes from attempting the creation, not from the platform name.
- A temporary root that is itself a symbolic link is resolved once; a root that cannot be
  resolved fails the fixture with the underlying error rather than skipping.
- A probe that cannot decide whether the host runs an execute-only interpreter treats the
  case as runnable and lets it fail.

## Acceptance Criteria

- AC-01 (REQ-01, REQ-04): Given a host that rejects the name, when the scoped-verification suite runs, then the non-UTF-8 case reports a skip naming the host limitation and the rest of the suite is unchanged; given a host that accepts the name, the case runs with its original assertions.
- AC-02 (REQ-02, REQ-04): Given the macOS host, when the unreadable-interpreter case runs, then it passes through a runnable fixture or skips with a probed host reason; on Linux it runs with its original assertions.
- AC-03 (REQ-03, REQ-05): Given the default macOS `TMPDIR`, when the finalization-record suite runs, then no test fails with a symbolic-link refusal caused by the temporary root.
- AC-04 (REQ-05): Given a clean `main` on the macOS host, when `check-scoped-verification.py` and `check-finalization-record.py` run, then each exits 0.
- AC-05 (REQ-06): The runbook lists each skip with its host limitation.

## Traceability

| Requirement | Acceptance |
|---|---|
| REQ-01 | AC-01 |
| REQ-02 | AC-02 |
| REQ-03 | AC-03 |
| REQ-04 | AC-01, AC-02 |
| REQ-05 | AC-03, AC-04 |
| REQ-06 | AC-05 |

## Risks

- A skip can hide a regression on a host where the limitation does not apply; REQ-01 and
  REQ-02 require a probe or an attempt instead of a platform-name test.
- Resolving the temporary root can mask a product defect in symbolic-link handling; the
  helpers' refusal stays and keeps its own tests.

## Assumptions

- The macOS host is the owner's: Darwin 25.3 on APFS with the default `/var/folders` temporary
  root.
- The failures stay environmental; the base commit shows the same results.

## Decisions

- D-01 | Record the macOS failures as their own specification instead of an item of specification 039 | Overrides: none | Rationale: they predate that work and share no code with it | Follow-up: none

## Clarifications

None.

## Open Questions

None blocking.

## Notes

The `OracleContract` failures listed in the specification 039 review did not reproduce and are
not part of this scope; if they recur, record them with the failing command and `TMPDIR` used.

## Readiness Checklist

READY FOR DEVELOPMENT

1. PASS — goal states the outcome.
2. PASS — exclusions are explicit.
3. PASS — requirements have stable identifiers and observable behaviors.
4. PASS — requirements and criteria trace both ways.
5. PASS — criteria are observable.
6. PASS — no numeric target is needed.
7. PASS — no record or interface format changes.
8. PASS — host-dependent edge cases are covered.
9. PASS — assumptions are stated.
10. PASS — no blocker remains.
11. PASS — failing checks and their errors were measured on 2026-12-18.
12. PASS — terms distinguish a host limitation from a defect.
13. PASS — scope is bounded to the named checks.
