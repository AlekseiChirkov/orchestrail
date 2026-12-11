# T-04c — Controller packet read bound under the runner

## Goal
The controller suite passes under `scripts/run-tests.sh` for any per-unit TMPDIR length the runner produces, so `bash scripts/run-tests.sh --sequential --only controller-step,lint-instructions-suite --report-dir <new>` exits 0 with both units `pass` under the CPython 3.12.16 and 3.14 virtual environments.

## Context
- Dependencies: T-04a, T-04b. Parent composite: T-04.
- Cause: `ControllerCompositionTests.test_attempt_and_message_packet_reads_are_bounded_from_file_end` (scripts/check-controller-step.py) requires `attempt` and `compose` to read at most 8192 bytes of the context packet. `packet_fields` (scripts/controller-step.py) reads the packet backwards in 4096-byte chunks until it holds four newlines. The packet's manifest line embeds absolute work and task roots, so with the fixture under a TMPDIR longer than about 31 characters the reads total 16384 bytes. The runner gives each unit TMPDIR `<run dir>/tmp/<unit>`, so the unit fails in every runner run. The failure is present at af4596d.
- Decision (Orchestrator, recorded in task state.md → Assumptions): correct the test, not the helper. The test's invariant is that the helper reads only the packet's trailing lines, never the whole packet; the fixed 8192 constant encoded the fixture's path length. The bound becomes the byte length of the fixture packet's four trailing lines rounded up to whole 4096-byte chunks, plus one chunk, and the test also asserts that bound is well below the packet size, so reading the whole packet still fails. This is a test correction recorded with the TDD amendment rule, not a weakening; it is the explicit exception to T-04's Off-limits for this change only.

Off-limits: inherited task Off-limits; retries; any helper change; any change beyond the test bound; shortening the runner's per-unit TMPDIR.

## Scope
- **In scope:** the packet-read bound in scripts/check-controller-step.py; a reproduction; the composite runner command under both interpreters; review-record evidence (suite counts before and after, DM-5 records unchanged).
- **Out of scope:** scripts/controller-step.py, scripts/run-tests.py.
- **Target files:** scripts/check-controller-step.py; docs/analysis/2026-12-03-test-suite-prerequisite-results/ (evidence record); docs/README.md (index line if a new record is added).

## Steps
1. Reproduce: run the affected test with a TMPDIR of at least 35 characters and observe `16384 not less than or equal to 8192` under 3.12.16 and 3.14 (the reproduction is this existing frozen test under a long TMPDIR; record the command and output as RED evidence).
2. Amend the test bound as decided, with a `tdd: test amended` record naming what changed and why.
3. Run the controller suite directly with TMPDIR unset and with TMPDIR of 35, 121 and 240 characters, under both reference interpreters.
4. Run the composite runner command for both interpreters with a report directory under a path of at least 100 characters; record suite counts and unchanged DM-5 records.

## Acceptance Criteria
- Before the amendment the test fails under a TMPDIR of at least 35 characters for the recorded cause; after it, it passes for TMPDIR unset and 35, 121 and 240 characters, and it still fails when `packet_fields` is made to read the whole packet (probe in the scratchpad).
- `bash scripts/run-tests.sh --sequential --only controller-step,lint-instructions-suite --report-dir <new>` exits 0 with both units `pass`, once with `ORCHESTRAIL_TEST_PYTHON` naming the CPython 3.12.16 venv and once naming the 3.14 venv, with the report directory under a path of at least 100 characters.

## Test Plan
- **Level:** integration (real helper, fixture packet, real TMPDIR).
- **Scenarios:** TMPDIR unset or 19 characters; 35, 121 and 240 characters; whole-packet read probe; the composite runner command under both interpreters.
- **Edge cases:** trailing lines exactly at a 4096-byte chunk boundary; 3.11 import of the helper (T-04a's tests stay green).
