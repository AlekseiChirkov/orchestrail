# T-09d — Controller packet-read bound without slack

## Goal
The controller suite's packet-read test bounds the helper's reads at the fixture's four trailing lines rounded up to whole 4096-byte chunks, without an extra chunk, so a helper that reads one chunk more than it needs fails the test again, as it did before the T-04 correction.

## Context
- Dependencies: T-09b's measurement (stack order). Found by the independent REQ-63 review of the delivery's test-file changes (AC-53) during T-09b.
- Cause: afb317b (T-04c) changed `test_attempt_and_message_packet_reads_are_bounded_from_file_end` (`scripts/check-controller-step.py:1261`). The old bound, 8192 bytes, counted every read twice, so its effective limit was one real chunk. The new bound is `(ceil(trailing / 4096) + 1) * 4096` with reads counted once, which is two real chunks at the default TMPDIR. A helper reading one superfluous chunk passes (the T-04c Validator's probe confirms it). The T-04c Validator also recorded that a bound without the extra chunk passes under every TMPDIR length tried.
- The extra chunk rested on an Orchestrator decision (task `### Assumptions` → "Controller packet-read bound"), not on an approved change under REQ-63, so it is a weakening that this leaf removes. The once-only read counting and the path-independent derivation from the trailing lines stay.
- The helper (`scripts/controller-step.py`, the backward tail reader near lines 1333–1339) stops once its tail holds the lines it needs; the test's `trailing` sums the last four whole lines.

Off-limits: inherited task Off-limits; `scripts/controller-step.py` and every other file except the one test; every other assertion of the test and of the suite.

## Scope
- **In scope:** the `bound` expression of that one test, and its comment.
- **Out of scope:** the helper; the acceptance series (T-09b decides what the change requires of it).
- **Target files:** `scripts/check-controller-step.py`.

## Steps
1. RED (probe, not committed): in a scratch copy, make the helper read one extra 4096-byte chunk (for example, start its backward read one chunk earlier) and observe the current test PASS. That pass is the defect. Record it.
2. RED (committed): change `bound` to `-(-trailing // chunk) * chunk` and adjust the comment; with the unmodified helper the test must still pass, and with the scratch helper from step 1 it must now fail on the total-read or offset assertion. This leaf's committed change is the test tightening itself; the probe pair is its RED/GREEN evidence (`tdd: test amended`, test stricter).
3. Run the controller suite under 3.12.16 and 3.14 with TMPDIR unset and with TMPDIR paths of 35, 121 and 240 characters; all pass.
4. Run `python3 -I scripts/lint-instructions.py`.
5. No complete validator run in this leaf: the validator does not run the controller suite, and the acceptance decision covers the full run.

## Acceptance Criteria
- With the helper unchanged, the test passes under both reference interpreters and every TMPDIR length above.
- A scratch helper that reads one superfluous chunk passes the test before the change and fails it after; both observations are recorded.
- Only the `bound` expression and its comment changed; the suite's test count is unchanged (158).

## Test Plan
- **Level:** integration (the helper's real `attempt` and `message` commands with reads observed).
- **Edge cases:** trailing lines exactly a multiple of 4096 bytes (the bound equals them; the helper must not need the next chunk; check by computing the fixture's trailing length under each TMPDIR and report whether any lands on a multiple); a long TMPDIR that pushes the trailing lines past one chunk.
