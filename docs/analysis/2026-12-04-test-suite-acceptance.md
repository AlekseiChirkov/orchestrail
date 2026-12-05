# Test suite acceptance

Date: 2026-12-04. Revision accepted: `268f78e3c0f3f95ab1be627ad6f0cd91bc0e8ffe`. An earlier
series measured `4e371042568a422b28cbe3ba48889e57251ca03d`; see
[Earlier measurement](#earlier-measurement) for why the series was repeated. Each measured
tree was a detached worktree with a clean tracked tree. Host: the owner's machine, an x86-64
Linux reference host with 8 usable CPUs and 15,178 MiB `MemTotal`.

Interpreters:

- CPython 3.12.16: a virtual environment with `pytest` 9.2.0, run with
  `MISE_PYTHON_VERSION=3.12.16`.
- CPython 3.14.4: a virtual environment created from `/usr/bin/python3.14` with
  `--without-pip`, run with `MISE_PYTHON_VERSION` unset.

Both environments hold the same packages: `pytest` 9.2.0, `iniconfig` 2.3.1, `packaging` 26.4,
`pluggy` 1.7.0 and `pygments` 2.21.0. Only the 3.12.16 environment also holds `pip`. All 18
test conditions held the same value under both interpreters, before each series and in the
`host.conditions` of every report, and they match the coverage baseline's environment.

Evidence files are in [`2026-12-04-test-suite-acceptance/`](2026-12-04-test-suite-acceptance/).
In them, machine-local prefixes are replaced: `<scratchpad>` stands for the run directories
and virtual environments, `<worktree>` for the measured checkout, `<mise>` for the
interpreter installations and `<home>` for the home directory. Every captured run below
was checked with `capture-output.sh verify`, except where noted.

## Result

The test set passes the 900 s ceiling under both reference interpreters at `268f78e`. Each
interpreter had three consecutive qualifying attempts, all six attempts qualified, and every
one exited 0 with verdict `within`. No qualifying attempt failed or exceeded, so the revision
stands. The earlier series at `4e37104` also passed, and is kept below as an earlier
measurement.

| Check | Revision | Result |
|---|---|---|
| Three qualifying runs per interpreter within 15 minutes | `268f78e` | met: 665.8 to 757.1 s under 3.12.16; 681.5 to 751.3 s under 3.14 |
| Controller suite under both reference interpreters | `268f78e` | met: 158 tests OK under each |
| Each change to a test file has a review record with the test-weakening statement | through `268f78e` | met: 44 of 44 commits |
| One-job and four-job validator runs agree | `4e37104` | met: same stdout without time lines, same results file; 36 of 37 groups yield inner counts, see below |
| Instruction suite under one busy loop per CPU | `4e37104` | met: 10 of 10 runs exit 0 |
| A second report-directory run reads nothing of the first | `4e37104` | met: 0 of 106,332 traced opens |
| Injected clocks and reduced scale | `4e37104` | none recorded; every inventoried scale value is kept or raised |
| Controller helper `version` under 3.11, 3.12.16 and 3.14 | `4e37104` | met |
| Runner overhead for 20 instant units | `4e37104` | 0.285 s (at most 5 s allowed) |
| The coverage baseline commit precedes every later change to a unit source, `tests/` or the validator | through `268f78e` | met |

The checks marked `4e37104` were not repeated, because `268f78e` differs from `4e37104` only
in one test of `scripts/check-controller-step.py` (12 lines) and in records. That test runs
only inside the controller suite. It does not change:

- the validator or the instruction suite;
- the runner, its report directories or its scheduling;
- any scale value or clock.

The controller suite and the history checks were run again at `268f78e`.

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

- Revision `268f78e` with no dirty path.
- Mode `parallel`, selection `full`, 8 jobs (the default), 19 units.
- `host.reference`, `host.quiet` and `host.cold_start` all true.
- No other suite process at the start or during the run.
- No suspend: the boot-time minus wall-time difference was 0.000 s.
- Every unit passed and no process leaked.
- The coverage comparison against the baseline of `8d9b7d8` found no violation and no relaxed
  condition. All 37 acceptance groups ran 3873 inner tests and skipped 21.

| Interpreter | Attempt | Started (UTC) | Load at start | Available MiB | Runner wall s | `time -v` elapsed | `time -v` user s | `time -v` system s | CPU | Verdict | Exit | Captured output |
|---|---:|---|---:|---:|---:|---|---:|---:|---:|---|---:|---|
| 3.12.16 | 1 | 2026-12-04T20:10:23Z | 0.30 | 8177 | 665.848 | 11:07.19 | 2859.49 | 846.11 | 555 % | `within` | 0 | `OUTPUT 98a05dea8d667b53a83d389b18b7ccbe \| sha256:a9aaf2c24d2230d8ee13c219f267efd6f3d6d3fc0c5cec202d16a49673ae6aec \| exit:0 \| capture:complete` |
| 3.12.16 | 2 | 2026-12-04T20:23:01Z | 0.90 | 8354 | 757.083 | 12:38.40 | 3053.70 | 886.81 | 519 % | `within` | 0 | `OUTPUT 696b5203ef895be3d1d82d88326ddd80 \| sha256:38c65c6a29c87ec818d8c4b53b9bf6968dea75ce01ed8289967eb58e47f34241 \| exit:0 \| capture:complete` |
| 3.12.16 | 3 | 2026-12-04T20:37:19Z | 0.90 | 8329 | 756.567 | 12:37.92 | 3055.40 | 886.82 | 520 % | `within` | 0 | `OUTPUT eede92f2d80e63b0db99e2caca8ff2c3 \| sha256:f430d5b1664b1762fca09322fda10376e699b0d873407f1ba05bbe506536c215 \| exit:0 \| capture:complete` |
| 3.14.4 | 1 | 2026-12-04T20:51:24Z | 0.83 | 8214 | 751.329 | 12:32.64 | 3141.54 | 904.85 | 537 % | `within` | 0 | `OUTPUT 9e19dd5f809c09731731536b97da0a06 \| sha256:d129168fe76647df69dbcac6ba9c8a4646228e41f1d2734b86899765a14267df \| exit:0 \| capture:complete` |
| 3.14.4 | 2 | 2026-12-04T21:06:10Z | 0.89 | 8274 | 750.493 | 12:31.84 | 3145.58 | 901.64 | 538 % | `within` | 0 | `OUTPUT e03b1fba2d5ab0678907f6044c990763 \| sha256:75684c30d7375c29d361f31a6623e3cc57df2aec2a1ffda39f78f6372f0e567c \| exit:0 \| capture:complete` |
| 3.14.4 | 3 | 2026-12-04T21:20:31Z | 0.86 | 8319 | 681.476 | 11:22.77 | 2999.49 | 877.73 | 567 % | `within` | 0 | `OUTPUT 1f252dc42fc374f66232e1c4643e91e1 \| sha256:cd7307499776d358f008eb082591f88e6ef07704cf31412792d8a0b2f6ed7516 \| exit:0 \| capture:complete` |

There were no non-qualifying attempts, and every wait for a quiet host ended within 111 s.

The first CPython 3.12.16 attempt and the third CPython 3.14 attempt were 70 to 90 s faster
than the other four. They also had a higher CPU share (555 % and 567 % against 519 to 538 %),
so they ran with less competing host activity. Their longer units took about 10 to 20 % less
time, not one unit alone.

Unit wall times, in seconds:

| Unit | 3.12.16 #1 | 3.12.16 #2 | 3.12.16 #3 | 3.14 #1 | 3.14 #2 | 3.14 #3 |
|---|---:|---:|---:|---:|---:|---:|
| `contract-validator` | 664.9 | 756.0 | 755.5 | 737.8 | 733.5 | 657.1 |
| `golden-runs` (4 shards) | 359.9 | 423.6 | 425.4 | 437.9 | 433.7 | 382.8 |
| `run-tests-suite` | 333.6 | 389.6 | 390.2 | 397.1 | 392.9 | 347.5 |
| `audit-instructions-suite` | 257.9 | 310.2 | 309.7 | 328.5 | 327.0 | 285.0 |
| `capture-output` | 181.5 | 225.8 | 227.1 | 233.1 | 232.0 | 198.3 |
| `controller-step` | 135.7 | 149.9 | 149.9 | 157.5 | 155.8 | 142.1 |
| `finalization-workflow` | 148.5 | 168.1 | 168.2 | 174.6 | 173.5 | 161.0 |
| `lint-instructions-suite` | 126.1 | 138.6 | 139.6 | 130.5 | 133.8 | 122.7 |
| `inventory-amendment` | 118.8 | 132.9 | 133.5 | 123.8 | 129.1 | 116.3 |
| `context-tiering` | 88.0 | 96.4 | 96.1 | 93.8 | 94.7 | 90.4 |
| `finalization-coordinator` | 77.4 | 78.7 | 79.1 | 77.6 | 80.4 | 78.7 |
| `context-pack` | 38.9 | 39.9 | 40.1 | 39.0 | 39.9 | 39.0 |
| `deploy-skills` | 19.2 | 19.6 | 20.6 | 20.2 | 20.7 | 19.4 |
| `finalization-safety` | 17.8 | 17.7 | 17.8 | 17.0 | 18.0 | 17.3 |
| `lint-instructions` | 15.6 | 16.2 | 15.8 | 16.4 | 16.6 | 15.9 |
| `knowledge-inventory` | 7.9 | 8.6 | 8.5 | 8.5 | 8.6 | 8.6 |
| `repo-set` | 3.7 | 3.5 | 3.4 | 4.1 | 4.0 | 3.7 |
| `spec-draft-contract` | 0.1 | 0.1 | 0.1 | 0.1 | 0.1 | 0.1 |
| `measure-context` | 0.5 | 0.5 | 0.4 | 0.3 | 0.5 | 0.4 |

The validator was the critical path in every attempt. Its whole process tree peaked at:

- 337.9, 347.9 and 318.4 MiB under CPython 3.12.16;
- 329.9, 357.8 and 388.4 MiB under CPython 3.14.

All of these are within its 576 MiB `memory_mib`. Memory admission did not bind, since at
least 8,177 MiB was available at every start.

Every attempt has three evidence files:

- `acceptance-<interpreter>-<attempt>.json`, the runner's report, which includes the coverage
  comparison;
- `acceptance-<interpreter>-<attempt>.stdout`, the runner's summary;
- `acceptance-<interpreter>-<attempt>.stderr`, the progress lines followed by the complete
  `/usr/bin/time -v` output.

The reports' sha256 values before the prefixes were replaced:

| Report | Original sha256 |
|---|---|
| 3.12.16 #1 | `945d43b71b1de45c1d96bd595a1a159738702df8613f996d832038c098fc0ff4` |
| 3.12.16 #2 | `70f264a49276c108a38dba6fc942dbe21feca2e896642539e3a7b3794b36a436` |
| 3.12.16 #3 | `214db8eaaddb99e39fa4a9fc345ccbce0cf733f2fdd747e2e1cb60e4640dcfd2` |
| 3.14 #1 | `a1569f140fa497f720aa4b81378e8c7007649352d66ac0a50357eae1efe45534` |
| 3.14 #2 | `c9b9eaca262f0c83bbb27a12b2bb447f9e64c99591ec5de3149532a6e44a1ab1` |
| 3.14 #3 | `2bb47c4f8d85e3213b2b616a6cd5f545dfac93b23e37ce0fc4be49fac84af8fb` |

## Earlier measurement

The same procedure first measured revision `4e37104` on the same day. All six attempts
qualified and passed, so that series also met the ceiling.

After it, an independent review of every test-file change in the delivery found one weakened
test in the controller suite. The test bounds how many bytes the controller helper may read
from the end of a context packet. An earlier change had derived that bound from the
fixture's trailing lines and added a spare 4096-byte chunk. With the spare chunk, a helper
that read one chunk more than it needs would still pass.

Two later changes tightened the bound to the whole chunks that hold exactly the bytes the
helper must read:

- `d546f90` removes the spare chunk;
- `2cf088c` counts only the bytes the helper needs.

The test now fails a helper that reads one chunk too many. Because the tightened test came
after the measured revision, both series were run again on `268f78e`, which carries it.

| Interpreter | Attempt | Started (UTC) | Load at start | Available MiB | Runner wall s | `time -v` elapsed | `time -v` user s | `time -v` system s | CPU | Verdict | Exit | Captured output |
|---|---:|---|---:|---:|---:|---|---:|---:|---:|---|---:|---|
| 3.12.16 | 1 | 2026-12-04T15:05:40Z | 0.61 | 8537 | 727.273 | 12:08.57 | 2954.77 | 849.92 | 522 % | `within` | 0 | `OUTPUT f2d049e3489b29a7c0b302e606a0b057 \| sha256:60dbcdb2e6f6e56abfcf8ed2dabb9bed8eeb5e619d5e829297cb90d5f0ea3b20 \| exit:0 \| capture:complete` |
| 3.12.16 | 2 | 2026-12-04T15:20:02Z | 0.79 | 8581 | 742.094 | 12:23.47 | 3010.74 | 869.30 | 521 % | `within` | 0 | `OUTPUT 80f001441bb4e9a234ca938245eca9c6 \| sha256:239d284d193b86776d214c4e1b81b0403b56056c2b508939926125450b554296 \| exit:0 \| capture:complete` |
| 3.12.16 | 3 | 2026-12-04T15:34:16Z | 0.82 | 8438 | 730.490 | 12:11.81 | 2939.11 | 855.83 | 518 % | `within` | 0 | `OUTPUT be7adf6fe0b5cc28f53163584df80536 \| sha256:d446b86fe75afd8a85387a3553670996f64c713d0d405340c0b108fd94de3dd5 \| exit:0 \| capture:complete` |
| 3.14.4 | 1 | 2026-12-04T15:48:02Z | 0.90 | 8033 | 760.969 | 12:42.35 | 3170.60 | 894.72 | 533 % | `within` | 0 | `OUTPUT 82fa51a74e2088d0f569ada411cdd0f9 \| sha256:8b49eec8a9d0fc85c489394e35b88dc41b8404fdda64708b0062337f10bc7387 \| exit:0 \| capture:complete` |
| 3.14.4 | 2 | 2026-12-04T16:03:08Z | 0.83 | 8114 | 745.760 | 12:27.10 | 3130.04 | 890.82 | 538 % | `within` | 0 | `OUTPUT 25abef020a5ace6067d6604905dde7b2 \| sha256:d79e69b2468e2a16a887c118d72d36393bbd1198c4c802b6a89fc2848eec05ef \| exit:0 \| capture:complete` |
| 3.14.4 | 3 | 2026-12-04T16:18:38Z | 0.79 | 8204 | 831.619 | 13:52.94 | 3252.58 | 915.58 | 500 % | `within-margin-warning` | 0 | `OUTPUT 05d53e8cd34424e471235d237a1016c0 \| sha256:385702d0b404e33ae4e813b8f456ef37d867e6dc222d1af040031652fb89579a \| exit:0 \| capture:complete` |

Every attempt of that series shares these values:

- quiet, cold and reference host;
- 19 of 19 units passed;
- no coverage violation, no relaxed condition and no leaked process.

There were no non-qualifying attempts. Before the third CPython 3.14 attempt, one wait ended
without a quiet host (load 1.21 after 151 s), and no run started then.

That third CPython 3.14 attempt started quiet (load 0.79) and qualified, so it counts and is
recorded as measured. In the middle of the run, other activity on the host raised the
one-minute load average to about 20. The CPU share fell to 500 %, every unit took 10 to 15 %
longer, and the run ended at 831.619 s, a margin warning below the ceiling.

The evidence files are:

- `report-<interpreter>-<attempt>.json`, `run-<interpreter>-<attempt>.stdout` and
  `run-<interpreter>-<attempt>.stderr` for each attempt;
- the original report sha256 values: 3.12.16 `aa97e904…`, `a249ce34…`, `7d92ed3a…`; 3.14
  `e4bd0b23…`, `12bfb2b9…`, `c4d51353…`.

The checks below, apart from the controller suite and the history, ran at `4e37104`, after
that series and before the re-measurement.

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
interpreter, on a quiet host, first at `4e37104` and again at `268f78e`, which carries the
tightened packet-read test:

| Revision | Interpreter | Result | Captured output |
|---|---|---|---|
| `4e37104` | 3.12.16 | `Ran 158 tests in 86.340s`, `OK` | `OUTPUT b482854f07401b4d23fcd912a8c4af98 \| sha256:467a85a6ca1bcbb9c3c9c4c0f87fa99084234ea153e20600ee513fab7c7fa047 \| exit:0 \| capture:complete` |
| `4e37104` | 3.14.4 | `Ran 158 tests in 90.182s`, `OK` | `OUTPUT 03768aa24e645fd7c5dd216ef7206564 \| sha256:358d5509f50e53ec9f2811e6461324357fb0f8abbb17348b41f6417ab3083921 \| exit:0 \| capture:complete` |
| `268f78e` | 3.12.16 | `Ran 158 tests in 85.058s`, `OK` | `OUTPUT ea67d3e7356a06f995f43ea13d86c0aa \| sha256:7ed2edb3f13cb9ba936f2f4b3d1568e98eaa9d5fd47afd8daddd217866143983 \| exit:0 \| capture:complete` |
| `268f78e` | 3.14.4 | `Ran 158 tests in 90.343s`, `OK` | `OUTPUT af1e2d3523a5b5455c00db8cfa913e78 \| sha256:695da5049c2c2326a11729bb17381590b69a363166fb654a06b4f0cc1b979186 \| exit:0 \| capture:complete` |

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
whose parent is the baseline revision `8d9b7d8`. Over `af4596d..268f78e`, 45 commits touch a
unit source, `tests/` or `scripts/validate-contracts.sh`:

- 25 are ancestors of `4436156`: the runner, coverage and prerequisite changes the baseline
  measured.
- 20 descend from it.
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

Over `af4596d..268f78e`, 44 commits change such files. Every one is covered by an
independent review record that contains the statement:

- 15 statements were written when their changes were reviewed:
  `a9a6404`, `7dcf50a`, `2f69994`, `b58be36`, `36a3bf4`, `797e4bf`, `9c060af`, `f08734b`, `108c686`,
  `d15a813`, `deff768`, `99deba7`, `a67a5f6`, `29827f1`, `098405a`.
- 27 statements come from a separate independent review of every remaining test-file change,
  dated 2026-12-04 and 2026-12-05:
  `2223c54`, `319025a`, `e28cb16`, `9f35c3a`, `b8dd087`, `fb3d931`, `41939d8`, `d14d464`, `1191ca9`,
  `9ffba9b`, `b53be9c`, `a242334`, `7e98acd`, `f2bf3b2`, `bd97e79`, `afb317b`, `dd7f0a6`, `44663a8`,
  `7a90852`, `fc68c2f`, `391ce93`, `cb8249e`, `3e5eb88`, `5bd1add`, `aec1f97`, `a9af138`, `8ff947d`.
- 2 statements cover the two commits that tightened the controller test: `d546f90` and `2cf088c`.

That separate review found one weakened test, in `afb317b`: the packet-read bound described
under [Earlier measurement](#earlier-measurement). Its statement covers `afb317b`, `d546f90`
and `2cf088c` together, compared with the test before `afb317b`, at every temporary-directory
length. A helper that reads one chunk more than it needs now fails, as it did before
`afb317b`. Every other statement found nothing deleted, weakened or reduced.

## Documentation

The measured times in the project runbook and [the operating manual](../USAGE.md#run-all-tests)
cite this record and give the walls of the acceptance series at `268f78e`.
`scripts/README.md` and `docs/GOLDEN-RUNS.md` state no measured run time, so they are
unchanged.
