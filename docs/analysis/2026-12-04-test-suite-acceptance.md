# Test suite acceptance

Date: 2026-12-04. Revision measured: `4e371042568a422b28cbe3ba48889e57251ca03d`. The measured
tree was a fresh detached worktree with a clean tracked tree. Host: the owner's machine, an
x86-64 Linux reference host with 8 usable CPUs and 15,178 MiB `MemTotal`.

Interpreters:

- CPython 3.12.16: a virtual environment with `pytest` 9.2.0, run with
  `MISE_PYTHON_VERSION=3.12.16`.
- CPython 3.14.4: a virtual environment created from `/usr/bin/python3.14` with
  `--without-pip`, run with `MISE_PYTHON_VERSION` unset.

Both environments hold the same packages: `pytest` 9.2.0, `iniconfig` 2.3.1, `packaging` 26.4,
`pluggy` 1.7.0 and `pygments` 2.21.0. Only the 3.12.16 environment also holds `pip`. All 18
test conditions held the same value under both interpreters, before the series and in the
`host.conditions` of every report, and they match the coverage baseline's environment.

Evidence files are in [`2026-12-04-test-suite-acceptance/`](2026-12-04-test-suite-acceptance/).
In them, machine-local prefixes are replaced: `<scratchpad>` stands for the run directories
and virtual environments, `<worktree>` for the measured checkout, `<mise>` for the
interpreter installations and `<home>` for the home directory. Every captured run below
was checked with `capture-output.sh verify`, except where noted.

## Result

The test set passes the 900 s ceiling under both reference interpreters. Each interpreter
had three consecutive qualifying attempts, all six attempts qualified, and every one exited 0.
No qualifying attempt failed or exceeded, so the revision stands.

| Check | Result |
|---|---|
| Three qualifying runs per interpreter within 15 minutes | met: 727.3 to 742.1 s under 3.12.16; 745.8 to 831.6 s under 3.14 |
| One-job and four-job validator runs agree | met: same stdout without time lines, same results file; 36 of 37 groups yield inner counts, see below |
| Instruction suite under one busy loop per CPU | met: 10 of 10 runs exit 0 |
| A second report-directory run reads nothing of the first | met: 0 of 106,332 traced opens |
| Injected clocks and reduced scale | none recorded; every inventoried scale value is kept or raised |
| Controller helper `version` under 3.11, 3.12.16 and 3.14; controller suite under both reference interpreters | met |
| Runner overhead for 20 instant units | 0.285 s (at most 5 s allowed) |
| The coverage baseline commit precedes every later change to a unit source, `tests/` or the validator | met |
| Each change to a test file has a review record with the test-weakening statement | **not met**: 15 of 42 commits have one, see below |

## Acceptance series

Before every attempt:

1. Every `__pycache__` directory below the worktree was removed with
   `find . -name __pycache__ -prune -exec rm -rf {} +` (none was left).
2. A bounded wait loop waited for a quiet host: a one-minute load average of at most 1.00,
   at least 6,144 MiB `MemAvailable`, and no process of another suite (validator, golden
   suite, standalone check suite or test runner).
3. The same condition was checked again immediately before the run started.

Each attempt ran under the capture helper as
`/usr/bin/time -v bash scripts/run-tests.sh --report-dir <new directory>`.

The CPython 3.12.16 series ran first. The CPython 3.14 series started only after it ended.
Nothing else heavy ran on the host.

Every attempt shares these values:

- Revision `4e37104` with no dirty path.
- Mode `parallel`, selection `full`, 8 jobs (the default), 19 units.
- `host.reference`, `host.quiet` and `host.cold_start` all true.
- No other suite process at the start or during the run.
- No suspend: the boot-time minus wall-time difference was 0.000 s.
- Every unit passed and no process leaked.
- The coverage comparison against the baseline of `8d9b7d8` found no violation and no relaxed
  condition. All 37 acceptance groups ran 3873 inner tests and skipped 21.

| Interpreter | Attempt | Started (UTC) | Load at start | Available MiB | Runner wall s | `time -v` elapsed | `time -v` user s | `time -v` system s | CPU | Verdict | Exit | Captured output |
|---|---:|---|---:|---:|---:|---|---:|---:|---:|---|---:|---|
| 3.12.16 | 1 | 2026-12-04T15:05:40Z | 0.61 | 8537 | 727.273 | 12:08.57 | 2954.77 | 849.92 | 522 % | `within` | 0 | `OUTPUT f2d049e3489b29a7c0b302e606a0b057 \| sha256:60dbcdb2e6f6e56abfcf8ed2dabb9bed8eeb5e619d5e829297cb90d5f0ea3b20 \| exit:0 \| capture:complete` |
| 3.12.16 | 2 | 2026-12-04T15:20:02Z | 0.79 | 8581 | 742.094 | 12:23.47 | 3010.74 | 869.30 | 521 % | `within` | 0 | `OUTPUT 80f001441bb4e9a234ca938245eca9c6 \| sha256:239d284d193b86776d214c4e1b81b0403b56056c2b508939926125450b554296 \| exit:0 \| capture:complete` |
| 3.12.16 | 3 | 2026-12-04T15:34:16Z | 0.82 | 8438 | 730.490 | 12:11.81 | 2939.11 | 855.83 | 518 % | `within` | 0 | `OUTPUT be7adf6fe0b5cc28f53163584df80536 \| sha256:d446b86fe75afd8a85387a3553670996f64c713d0d405340c0b108fd94de3dd5 \| exit:0 \| capture:complete` |
| 3.14.4 | 1 | 2026-12-04T15:48:02Z | 0.90 | 8033 | 760.969 | 12:42.35 | 3170.60 | 894.72 | 533 % | `within` | 0 | `OUTPUT 82fa51a74e2088d0f569ada411cdd0f9 \| sha256:8b49eec8a9d0fc85c489394e35b88dc41b8404fdda64708b0062337f10bc7387 \| exit:0 \| capture:complete` |
| 3.14.4 | 2 | 2026-12-04T16:03:08Z | 0.83 | 8114 | 745.760 | 12:27.10 | 3130.04 | 890.82 | 538 % | `within` | 0 | `OUTPUT 25abef020a5ace6067d6604905dde7b2 \| sha256:d79e69b2468e2a16a887c118d72d36393bbd1198c4c802b6a89fc2848eec05ef \| exit:0 \| capture:complete` |
| 3.14.4 | 3 | 2026-12-04T16:18:38Z | 0.79 | 8204 | 831.619 | 13:52.94 | 3252.58 | 915.58 | 500 % | `within-margin-warning` | 0 | `OUTPUT 05d53e8cd34424e471235d237a1016c0 \| sha256:385702d0b404e33ae4e813b8f456ef37d867e6dc222d1af040031652fb89579a \| exit:0 \| capture:complete` |

There were no non-qualifying attempts. Before the third CPython 3.14 attempt, one bounded wait
ended without a quiet host (load 1.21 after 151 s). No run started then. The next wait
reached a quiet host 20 s later, and that attempt is the one in the table.

The third CPython 3.14 attempt ran under higher load than the others. It started quiet
(load 0.79) and qualified, so it counts and is recorded as measured. In the middle of the
run, the one-minute load average reached about 20, compared with about 16 at the peak of
the other attempts. Other activity on the host caused this; the runner saw no other suite
process. The run's CPU share fell from about 520 to 538 % to 500 %, and every unit took 10
to 15 % longer than in the first two 3.14 attempts. The wall time, 831.619 s, is above the
810 s warning and below the 900 s ceiling, so the verdict is `within-margin-warning`, and
stderr holds `CEILING MARGIN: 831.619s of 900s`.

Unit wall times, in seconds:

| Unit | 3.12.16 #1 | 3.12.16 #2 | 3.12.16 #3 | 3.14 #1 | 3.14 #2 | 3.14 #3 |
|---|---:|---:|---:|---:|---:|---:|
| `contract-validator` | 726.2 | 741.1 | 729.5 | 745.1 | 727.8 | 817.3 |
| `golden-runs` (4 shards) | 401.4 | 414.1 | 412.9 | 430.9 | 426.6 | 472.3 |
| `run-tests-suite` | 374.5 | 379.9 | 375.5 | 394.4 | 390.6 | 438.6 |
| `audit-instructions-suite` | 297.5 | 306.2 | 297.9 | 328.9 | 323.4 | 375.5 |
| `capture-output` | 215.7 | 221.5 | 218.8 | 231.9 | 228.2 | 266.8 |
| `controller-step` | 145.4 | 148.2 | 141.8 | 160.6 | 156.1 | 183.3 |
| `finalization-workflow` | 164.8 | 166.0 | 149.6 | 187.3 | 177.9 | 203.7 |
| `lint-instructions-suite` | 137.3 | 137.9 | 129.6 | 143.1 | 135.2 | 153.8 |
| `inventory-amendment` | 131.9 | 131.9 | 121.7 | 138.9 | 129.0 | 147.6 |
| `context-tiering` | 94.6 | 95.8 | 90.1 | 99.6 | 95.8 | 107.7 |
| `finalization-coordinator` | 77.4 | 77.2 | 78.8 | 82.0 | 79.5 | 92.1 |
| `context-pack` | 39.8 | 39.6 | 39.2 | 41.6 | 40.1 | 44.8 |
| `deploy-skills` | 19.6 | 19.5 | 19.4 | 22.6 | 20.7 | 22.8 |
| `finalization-safety` | 17.8 | 17.7 | 17.5 | 19.0 | 18.2 | 20.1 |
| `lint-instructions` | 15.5 | 15.9 | 15.5 | 17.8 | 16.1 | 18.6 |
| `knowledge-inventory` | 8.2 | 8.1 | 7.9 | 8.7 | 8.2 | 9.2 |
| `repo-set` | 3.7 | 3.2 | 3.4 | 4.1 | 3.8 | 4.3 |
| `spec-draft-contract` | 0.1 | 0.1 | 0.1 | 0.1 | 0.1 | 0.1 |
| `measure-context` | 0.4 | 0.5 | 0.4 | 0.4 | 0.4 | 0.5 |

The validator was the critical path in every attempt. Its whole process tree peaked at:

- 301.9, 296.7 and 299.6 MiB under CPython 3.12.16;
- 391.6, 337.4 and 483.5 MiB under CPython 3.14.

All of these are within its 576 MiB `memory_mib`. Memory admission did not bind, since at
least 8,033 MiB was available at every start.

Every attempt has three evidence files:

- `report-<interpreter>-<attempt>.json`, the runner's report, which includes the coverage
  comparison;
- `run-<interpreter>-<attempt>.stdout`, the runner's summary;
- `run-<interpreter>-<attempt>.stderr`, the progress lines followed by the complete
  `/usr/bin/time -v` output.

The reports' sha256 values before the prefixes were replaced:

| Report | Original sha256 |
|---|---|
| 3.12.16 #1 | `aa97e9041d9dcdc3750ab0a115a8779c78a86671be87d842dd3414bb9f1a504f` |
| 3.12.16 #2 | `a249ce341bb45fea8d7888e78f7a77e2921f37b0aca7265401067cce979197b2` |
| 3.12.16 #3 | `7d92ed3a768fd8f81966fe8cd05644ca4daf959184d64a13843651b587b3675b` |
| 3.14 #1 | `e4bd0b23a9a67d317ca2f423c10381d2ffdfa930c94e48d05a6625184b39af42` |
| 3.14 #2 | `12bfb2b96581b2e1049398ed592a46c0dd0123c094c8232c0461e511f84de928` |
| 3.14 #3 | `c4d513534f3f2f2d8402e38786755327fca3268866e8c591c0e4d81ef9f02e41` |

## Validator at one and four jobs

The default validator ran twice, alone on the host, on the measured worktree with CPython
3.12.16. Each run was
`/usr/bin/time -v bash scripts/validate-contracts.sh` with `ORCHESTRAIL_TEST_TIMINGS=1` and
`ORCHESTRAIL_TEST_RESULTS` naming a new file outside the worktree. Both runs started on a
quiet host after a cold start.

| `ORCHESTRAIL_TEST_JOBS` | Started (UTC) | Load | Available MiB | Elapsed | User s | System s | CPU | Result | Captured output |
|---:|---|---:|---:|---|---:|---:|---:|---|---|
| 1 | 2026-12-04T16:34:49Z | 0.84 | 8079 | 11:07.67 | 489.94 | 186.40 | 101 % | 895 passed, 0 failed, 2 skipped, exit 0 | `OUTPUT 5f236e144d62e4db10229e8181043181 \| sha256:4b63376ce06965a334776182abc7c2abc02ee1f683692e60fc68f3694556cb39 \| exit:0 \| capture:complete` |
| 4 | 2026-12-04T16:46:25Z | 0.91 | 8424 | 7:12.63 | 537.71 | 192.25 | 168 % | 895 passed, 0 failed, 2 skipped, exit 0 | `OUTPUT 1094dee4d297c09c7eb8b819d1f4c2be \| sha256:c6865df6c6cd1fae9a431a6de9efb82859902c1880f7ef1d1a4b44b1d98995d6 \| exit:0 \| capture:complete` |

Comparison of the two runs:

- **Stdout.** Without its 897 `  time_ms=` lines, each run's stdout is byte-identical to the
  other's (sha256 `c98ff831839dcba2f3fa8d762c8516cbf9c83669633d61bf8ec0317e335c6528`). That
  is also the digest of the validator's stdout before the delivery, recorded in
  [the validator results evidence](2026-12-03-test-suite-prerequisite-results/validator-results-and-timing.md).
- **Results file.** The two results files are byte-identical (sha256
  `f4e3c4878ee8fc7bd182bc8ec259fbd862a237f3b715244065f1a9dd974cc532`, 897 records).
- **Group files.** Both runs wrote the same group file list and the same `index.tsv`.
- **Inner counts.** The runner's own parser read every group log. In both runs, 36 of the 37
  acceptance groups yield inner counts: 3873 tests ran and 21 were skipped, with the same
  count per group. The remaining group, `test_workflow_instruction_contracts`, runs a checker
  that prints nothing when it passes. Its log is empty, it has no inner tests, and the
  coverage baseline records it with null counts, as the validator results evidence above
  does.

Evidence files:

- `validator-jobs1.stdout` and `validator-jobs4.stdout`;
- `validator-jobs1.stderr` and `validator-jobs4.stderr`, which include `/usr/bin/time -v`;
- `validator-results.bin`;
- `validator-groups.tsv`, with the ordinal, group and inner counts.

## Instruction suite under CPU contention

A harness started one `python3 -c 'while True: pass'` busy loop per usable CPU (8) and waited
2 s. It then ran `python3 -I scripts/check-lint-instructions.py` ten times in a row with the
CPython 3.12.16 environment. Before each run it checked that all 8 loops were alive. It
stopped them in a `finally` block, and none was left (a process search found none
afterwards). Captured output:
`OUTPUT 4ac1c4401a408ddc76739a0a99111e88 | sha256:131377d39da033097104a6ab981f62eaa20b9eca3cdda86fd0848e112b5157c0 | exit:0 | capture:complete`.

All 10 runs exited 0 with `Ran 90 tests … OK` and no failing test. They took 191.3 to
225.8 s, and the one-minute load average was 9.0 to 12.3 at run ends. The per-run table is
`lint-suite-loaded-runs.tsv`.

In the commit history, the reproduction for the recorded cause (`2f69994`, an isolated
command's 30 s watchdog below the hang guard) precedes its fix (`b58be36`). The reproduction
was seen failing before the fix, as
[the instruction suite contention record](2026-12-03-test-suite-prerequisite-results/lint-suite-under-contention.md)
shows.

## Run directories, injected clocks and scale

**Report directories.** Two consecutive runs of the `inventory-amendment` unit used
`--report-dir`. The second ran under `strace -f -qq -s 4096 -e trace=openat`, so every
process the runner started was traced, the unit included. The trace has 106,332 `openat`
calls. None of them names a path under the first run's directory; 7,874 name paths under
the second run's own directory.

Captured output:

- First run: `OUTPUT 27b3fb865860c2ffb6e25af0f0771e68 | sha256:12ea1235f94318c99c1ab1db8e5fc7473a956c298ebaa1f9136b36e96f514d80 | exit:0 | capture:complete` (pass, 75.468 s).
- Second run: `OUTPUT 5430224e4a869204d0b354c4f63f9e89 | sha256:0f6bb86cbef8feaa473650f627e32ddc353a470499e1c2b4f307018ae3449475 | exit:0 | capture:complete` (pass, 82.408 s).

The summary is `report-dir-trace.txt`.

**Injected clocks.** The coverage baseline holds no approved change, so there is no
`clock-injected` record whose real-time test needs checking.

**Scale.** The inventory is every work-determining literal listed by
[the baseline record](2026-12-04-test-suite-baseline.md#scale-inventory): 277 tests and the
validator results of at least 10,000 ms, which gives 386 distinct path, line and value
entries. Each was mapped from the baseline revision to this revision.

- 382 lines are unchanged.
- 4 lines changed, all subprocess timeouts. Each was raised from 30 s or 15 s to a 120 s
  hang guard; none was reduced.
- No `reduced-scale` record exists, and none is needed.

The comparison is `scale-inventory-check.txt`.

## Interpreters for the controller helper

`python3 -I scripts/controller-step.py version` ran from the measured worktree with `python3`
resolving to each interpreter. Each run exited 0 and printed the same 1092-byte line (sha256
`ec065cd5e4fa17cf9c0412964ae04628bbf2430f177933c2ce5c78f55b6e3366`).

| `python3` | Selected by | Captured output |
|---|---|---|
| CPython 3.11.18 | `MISE_PYTHON_VERSION=3.11` | `OUTPUT bc11d3698067186c033bb45c6394df65 \| sha256:c65b90d28fff90f8d40c9113568fb5f3f5a41e640b40acfa1dd5f8387cf7877d \| exit:0 \| capture:complete` |
| CPython 3.12.16 | `MISE_PYTHON_VERSION=3.12.16` | `OUTPUT 3d297a9b52336a856d2bb2b51d825a6c \| sha256:22ca7dc7472bdb7206fd5dead856208b3a2924256e0656942f0879afbaef37ff \| exit:0 \| capture:complete` |
| CPython 3.14.4 | `MISE_PYTHON_VERSION` unset | `OUTPUT d0908384208121304fcce3ed69484376 \| sha256:36ccfa6bc0e51d528ff873123beac5a175f908936b916e5b17c3bebf83f961c7 \| exit:0 \| capture:complete` |

`python3 -I scripts/check-controller-step.py` ran with each reference environment's
interpreter, on a quiet host:

- 3.12.16: `Ran 158 tests in 86.340s`, `OK`.
  `OUTPUT b482854f07401b4d23fcd912a8c4af98 | sha256:467a85a6ca1bcbb9c3c9c4c0f87fa99084234ea153e20600ee513fab7c7fa047 | exit:0 | capture:complete`
- 3.14.4: `Ran 158 tests in 90.182s`, `OK`.
  `OUTPUT 03768aa24e645fd7c5dd216ef7206564 | sha256:358d5509f50e53ec9f2811e6461324357fb0f8abbb17348b41f6417ab3083921 | exit:0 | capture:complete`

## Runner overhead

`runner-overhead-fixture.py` builds a separate git checkout. It holds this revision's
launcher, engine and unit bootstrap, and a definition of 20 units, each `bash <script>`
exiting 0 at once. The definition requires exactly one validator unit; that unit's script
first creates its (empty) results file, which the runner requires of a validator. The other
19 are check units.

One run at the default 8 jobs, on a quiet host, with CPython 3.12.16, passed all 20 units:

- wall time 0.387 s;
- longest unit 0.102 s;
- **overhead 0.285 s**, against at most 5 s allowed.

The report is `runner-overhead-report.json`. Captured output:
`OUTPUT a6cd9698f065c226d2d2ca718006a9e2 | sha256:5b5308d1920bff453fd462ce91561b8816f32f9d2afdfaaac9f7ced7b04e0658 | exit:0 | capture:complete`.
It is stored in the fixture checkout's own capture store, which is in a temporary
directory. It verified there, but it will not outlive that directory.

An earlier attempt used a fixture whose validator wrote no results file. The runner rightly
reported that unit as an error (exit 1, wall 0.386 s), so the attempt is not a measurement.
That fixture was rebuilt and its capture is gone with it.

## Delivery history

**Coverage baseline order.** `scripts/test-coverage-baseline.json` was added by `4436156`,
whose parent is the baseline revision `8d9b7d8`. Over `af4596d..4e37104`, 43 commits touch a
unit source, `tests/` or `scripts/validate-contracts.sh`:

- 25 are ancestors of `4436156`: the runner, coverage and prerequisite changes the baseline
  measured.
- 18 descend from it.
- None is on another line of history.
- The range holds no merge commit.

So the commit that added the baseline precedes every later change to those paths.
[The baseline record](2026-12-04-test-suite-baseline.md) shows `8d9b7d8` with every unit
passing under both interpreters. The validator-results, instruction-suite and
controller-helper changes kept their before and after records and test counts:

- [validator results and timing](2026-12-03-test-suite-prerequisite-results/validator-results-and-timing.md);
- [instruction suite under contention](2026-12-03-test-suite-prerequisite-results/lint-suite-under-contention.md):
  87 to 88 tests;
- [controller helper](2026-12-03-test-suite-prerequisite-results/controller-helper-python-311.md):
  156 to 158 tests.

**Review records of test-file changes.** The statement is required for each delivery
commit that changes a file under `tests/` or a `scripts/check-*` suite. It must say that no
test-data row, `subTest` parameter set or assertion was deleted or weakened, and that no
literal size, count, duration or memory value that determines a test's work was reduced.

Over `af4596d..4e37104`, 42 commits change such files.

The independent review records of 15 of them contain the statement:

- `a9a6404`, `7dcf50a`
- `2f69994`, `b58be36`
- `36a3bf4`, `797e4bf`
- `9c060af`
- `f08734b`, `108c686`
- `d15a813`, `deff768`, `99deba7`
- `a67a5f6`, `29827f1`, `098405a`

The review records of the other 27 commits do not contain the statement in this form:

- `2223c54`, `319025a`, `e28cb16`, `9f35c3a`, `b8dd087`, `fb3d931`, `41939d8`, `d14d464`
- `1191ca9`, `9ffba9b`, `b53be9c`, `a242334`
- `7e98acd`, `f2bf3b2`, `bd97e79`
- `afb317b`, `dd7f0a6`
- `44663a8`, `7a90852`, `fc68c2f`, `391ce93`, `cb8249e`
- `3e5eb88`, `5bd1add`, `aec1f97`
- `a9af138`, `8ff947d`

Most of those records confirm narrower facts instead. Examples include "frozen set intact",
"no assertion changed", "no earlier assertion removed or weakened", and a byte-identical
test file since the failing-test commit. Many of those commits only add tests, some to the
runner suite this delivery created. Until an independent reviewer records the statement for
these changes, this criterion stays open. No code or test change is needed to close it.

## Documentation

The measured times in the project runbook and [the operating manual](../USAGE.md#run-all-tests) now cite this record.
They give the series' walls in place of the earlier busy-host measurement.
`scripts/README.md` and `docs/GOLDEN-RUNS.md` state no measured run time, so they are
unchanged.
