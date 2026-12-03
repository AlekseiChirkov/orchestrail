## Goal
The validator contains an acceptance scheduler between `# >>> acceptance scheduler` and `# <<< acceptance scheduler` that validates `ORCHESTRAIL_TEST_JOBS` after the warning call, runs groups in contained workers with private output and record files, runs unclassified groups alone, stops worker trees on INT/TERM, and reports a missing worker record as a failure — proven on assembled scripts with stub groups.

## Context
- Dependencies: T-05 (baseline committed before validator changes), T-03 (result helpers marker and timing).
- Constraints: `ORCHESTRAIL_TEST_JOBS` unset → `min(4, usable CPUs)`, fallback 1; set → `^[1-9][0-9]*$` else exit 2 naming the variable before the first result; clamp 37; validation placed after the warning call so the prefix digest at `:4769` is unchanged (REQ-38); every earlier result finishes before the region starts and every group tree is joined before tracked hygiene; containment, reaping and the 2 s TERM-to-KILL sequence include descendants in new sessions; INT/TERM exits 130/143 with no summary block (REQ-40); private stdout, stderr, status and result files per group with replay to the matching stream at the group's block (REQ-60); a group absent from the `parallel` table runs alone (REQ-61); worker-run groups report their own duration as `time_ms` (REQ-43); helper code lives inline in the validator between the markers (an inline Python 3.11+ standard-library supervisor with subreaper containment is permitted, as spec 008's candidate used; `.ai/memory/architecture.md → ## Contract validator runtime — partial delivery, owner-closed`), so fixtures can extract it; focused flags ignore the variable (REQ-42).
- Reason: the scheduler core is one component with its own criteria cluster (AC-35, AC-37, AC-50, AC-51) that can be proven without touching the real groups.

Off-limits: inherited from T-07; wiring the real 37 groups to the scheduler (T-07b); any change before the warning call.

## Scope
- **In scope:** jobs validation, worker supervision, containment and signal handling, per-group private files and replay, missing-record failure, the classification gate, worker `time_ms`, the scheduler markers, assembled-script fixtures in `scripts/check-run-tests.py`, the inventory amendment and guard re-pin for the added code.
- **Out of scope:** ordered replay equivalence for the real groups and the inline jobs-1 path for the real region (T-07b); the classification table's real contents (T-07b).
- **Target files:** `scripts/validate-contracts.sh`, `scripts/check-run-tests.py`, `tests/fixtures/validator-runtime/inventory-amendment.json`, `tests/fixtures/validator-runtime/source_guard.py`, `tests/fixtures/validator-runtime/source_guard_exceptions.json`.

## Steps
1. Extend the assembler in `scripts/check-run-tests.py` to extract the prefix through `# <<< result helpers` plus the scheduler between its markers, and to add stub groups and a classification table.
2. Add AC-35 (each invalid `ORCHESTRAIL_TEST_JOBS` value exits 2 naming the variable after the warning and before any `[PASS]` line; a focused flag with the same value behaves as before; the real `test_contract_version_rule_history_warns_until_version_changes` fixture passes with the `:4769` digest unchanged), AC-37 (stub groups leaving `setsid sleep 60`; an earlier check and a hygiene stub recording start times: the region starts after the earlier check, hygiene after every group tree ends, no `sleep 60` remains, SIGINT mid-region exits 130 with no summary), AC-50 (a group writing to stdout and stderr replays on the matching stream at its block; a worker killed before writing its record prints `[FAIL] <name>: acceptance worker record missing`, later groups still run, exit 1) and AC-51 (three groups, two classified `parallel`: the unclassified one is never concurrent with another).
3. Run and record RED.
4. Implement jobs resolution and validation after the warning call, and the scheduler markers.
5. Implement worker launch with per-group private files, completion detection and refill, the classification gate, worker `time_ms`, and record-based result reconstruction.
6. Implement containment and teardown: subreaper or equivalent ownership for descendants in new sessions, the 2 s TERM-to-KILL sequence, INT/TERM traps that suppress the summary, and the join barrier before hygiene.
7. Record the added scheduler in the inventory amendment as required by the oracle, re-pin the source guard, and run the guard, warning, characterization, oracle and amendment suites.
8. Run `scripts/check-run-tests.py` under CPython 3.12.16 and 3.14 until green.

## Acceptance Criteria
- AC-35: each invalid value exits 2 naming `ORCHESTRAIL_TEST_JOBS` after the warning (when applicable) and before any `[PASS]` line; focused flags with the same values behave as before; the version-warning fixture passes with the `:4769` digest unchanged.
- AC-37: the region starts after the earlier check, hygiene starts after every group tree ended, no `sleep 60` process remains, and SIGINT mid-region exits 130 with no summary block.
- AC-50: the writing group's lines appear on the matching stream at its block; the killed worker's group prints `[FAIL] <name>: acceptance worker record missing`; later groups still run; the exit is 1.
- AC-51: the handshake log shows the unclassified group never concurrent with another group while the two classified groups overlap.

## Test Plan
- **Level:** integration (assembled Bash scripts with stub groups, real processes and signals, handshake files).
- **Scenarios:** one per criterion above, as listed in Step 2.
- **Edge cases:** jobs greater than the number of groups; a worker whose group expression exits nonzero vs a worker that crashes; SIGTERM vs SIGINT; a group spawning a descendant that changes session and ignores TERM; zero classified groups (all run alone).
