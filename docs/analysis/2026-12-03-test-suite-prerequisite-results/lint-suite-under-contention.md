# Instruction suite under CPU contention — before and after

Date: 2026-12-04. Host: 8 usable CPUs, Linux. Interpreters: CPython 3.12.16
(`MISE_PYTHON_VERSION=3.12.16`) for the loaded runs and the validator, and CPython 3.14.4
(the default `python3`) for one more unloaded run. Each suite or validator run was the only
test suite running on the host.

## How the load was made

A small harness started one `python3 -c 'while True: pass'` process for each usable CPU
(8), waited 2 s, and then ran `python3 -I scripts/check-lint-instructions.py` 10 times in
a row. Before each run it checked that all 8 busy loops were still alive and recorded the
load average and `MemAvailable`. It recorded each run's exit status, duration and failing
tests, and it stopped the busy loops when it exited. After each series, `pgrep` found no
busy loop left. The per-run tables are `lint-suite-contention-before.tsv` and
`lint-suite-contention-after.tsv` in this directory.

## What failed before

All 10 loaded runs exited 1 (170.7–192.5 s each, 87 tests, one failure and one error in
every run). The two causes were different.

1. **A watchdog that worked as a speed limit.**
   `RuleSourceMigration.test_current_rule_readers_and_frozen_inventory_are_coherent` ended
   in `subprocess.TimeoutExpired ... timed out after 30 seconds` in every loaded run. The
   command it timed out on runs two tests of `tests/validator-runtime-oracle.py` in an
   isolated home. That command is CPU-bound. It took 15.7–16.7 s alone (14.5–14.8 s before
   the validator results change), so with every CPU busy it needs about 32 s. The 30 s
   default of the suite's `isolated_command` helper is shorter than that. The 2 s and 5 s
   subprocess timeouts that were suspected passed in every run.
2. **Missing receipts in an audit record. This is not contention.**
   `MigrationEvidenceContract.test_audit_index_phase_one_evidence_and_supersession_receipts`
   also failed in an unloaded run. It requires the `## Superseded checks` table of
   `docs/audits/2026-11-25-rule-migration-map.md` to list exactly the contract changes of
   `tests/fixtures/validator-runtime/inventory-amendment.json`. The validator results change
   added 34 contract changes to the amendment (15 → 49) but no rows to the table (15).

## What changed

- The 34 missing rows were added to the audit table, along with one sentence naming the
  review of those changes. The assertion did not change.
- `isolated_command` now waits for the suite's hang guard (`CHECKER_TIMEOUT`, 120 s) instead
  of 30 s. This applies to the oracle command and to the whole-repository lint run through
  the same helper. No other timeout and no assertion changed.
- A new test, `test_isolated_commands_wait_for_the_whole_hang_guard`, records the watchdog
  the helper passes to the process runner and requires it to be at least the hang guard.
  It was committed and seen failing (`30 not greater than or equal to 120`) before the
  change.

## Runs

| Run | Interpreter | Outcome | Output reference |
|---|---|---|---|
| Suite unloaded, before | 3.12.16 | 87 tests, 1 failure (audit receipts); exit 1, 79.3 s | `OUTPUT 78bd55c16b5f94a1385ee9eb1eb6b60a \| sha256:8a5d7267df4cfc158a536546ab241283427a018054f3f1d9e68feb61e57f8d8e \| exit:1 \| capture:complete` |
| 10 loaded runs, before | 3.12.16 | 10 of 10 exit 1, 170.7–192.5 s | `OUTPUT e1b66663d396417cfc017ce97e3b7a09 \| sha256:44fa182d8c09e52b7f1ed6756193ade22cf06f39f67521dbee6d2d93ceba3842 \| exit:0 \| capture:complete` (the harness's own exit status) |
| New test before the change | 3.12.16 | 1 failure; exit 1 | `OUTPUT 68598a1cb06c8dc35fa833469fd7778d \| sha256:420f0714f0f37b8e79c4165352ae6e0a4bcaff7a16707289a76fbcd417b0a749 \| exit:1 \| capture:complete` |
| New test before the change | 3.14.4 | 1 failure; exit 1 | `OUTPUT b479f750e3276a477468f6b2992070fc \| sha256:78c34d7c50e5e79499b2b03274473571ac94e5e015e3c8a9a97422794a91f9cc \| exit:1 \| capture:complete` |
| Suite unloaded, after | 3.12.16 | 88 tests, OK; exit 0, 78.9 s | `OUTPUT 89d137f83dcc8625781ffdfa45559fb1 \| sha256:1869cfddb64fd2c4921ad3324e437fd770d5cd4f3c64d8ee0c105217bc0b4aac \| exit:0 \| capture:complete` |
| Suite unloaded, after | 3.14.4 | 88 tests, OK; exit 0, 80.7 s | `OUTPUT 812115de690f686f911d69cd24d0c569 \| sha256:27bf2ab3c9862b897590b50208f59fbe973676433e75e01c74f4065e67ba2381 \| exit:0 \| capture:complete` |
| 10 loaded runs, after | 3.12.16 | 10 of 10 exit 0, 88 tests OK each, 190.0–196.2 s | `OUTPUT d1898f3fc4af7541aa8340bdd6a7f96c \| sha256:c060b9250b6c71fcc5ea3169731aafc300edd22a22c6e8e8db47d55fb62dc620 \| exit:0 \| capture:complete` |
| Default contract validator, after | 3.12.16, `ORCHESTRAIL_TEST_RESULTS` set | 895 passed, 0 failed, 2 skipped; exit 0 | `OUTPUT 0b9ffc43972b21738672c6d7597769b5 \| sha256:7dff0cd7c3ae8c8942f28e0110778450dd815434866895b76fb48ec7dc7a766b \| exit:0 \| capture:complete` |

## Loaded runs after the change

| Run | Exit | Seconds | Tests |
|---|---|---|---|
| 1 | 0 | 190.079 | 88, OK |
| 2 | 0 | 190.040 | 88, OK |
| 3 | 0 | 193.054 | 88, OK |
| 4 | 0 | 193.168 | 88, OK |
| 5 | 0 | 191.160 | 88, OK |
| 6 | 0 | 191.810 | 88, OK |
| 7 | 0 | 195.567 | 88, OK |
| 8 | 0 | 193.982 | 88, OK |
| 9 | 0 | 196.195 | 88, OK |
| 10 | 0 | 195.961 | 88, OK |

All 8 busy loops were alive at the start of every run. The 1-minute load average stayed
between 9.6 and 10.4 from the second run on.

## Comparison

- Instruction suite: 87 tests before and 88 after, which is the earlier count plus the one
  added test. Every earlier test passes after the change under 3.12.16 and 3.14.4.
- Contract validator results records: the "before" records are `validator-after-results.bin`
  in this directory, which the controller helper change also found unchanged. The "after"
  run wrote 897 complete records (895 `PASS`, 0 `FAIL`, 2 `SKIP`). They are byte-identical
  to the before file (`sha256:f4e3c4878ee8fc7bd182bc8ec259fbd862a237f3b715244065f1a9dd974cc532`),
  and the acceptance group index equals `validator-after-groups.tsv` byte for byte. The
  instruction suite is a standalone suite outside the validator, and the validator does not
  read the audit record, so no validator result was added or changed.
