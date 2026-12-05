# Suite watchdogs under CPU contention

Date: 2026-12-04. Host: 8 usable CPUs, Linux. Interpreters: CPython 3.12.16 (a virtual
environment) for the loaded runs, and CPython 3.12.16 and 3.14.4 for the unloaded runs.
Revision: `b39b4a50c335fc68b7d9632b38eda70fd3e26eb6`, with a clean tracked tree. Each suite
run was the only test suite running on the host.

## Why

A test-runner run of eleven units at eight jobs, with a load average of about 4, failed two
units. Both pass alone, and both failed only on fixed subprocess timeouts:

- the instruction suite (`scripts/check-lint-instructions.py`) on a direct call with a 30 s
  timeout (`… lint-instructions.py' timed out after 30 seconds`);
- the knowledge inventory suite (`scripts/check-knowledge-inventory.py`) on its identity
  check, with a 15 s timeout (`timed out after 15 seconds`).

Alone, the strict checker run over the repository takes about 10.4 s, and the identity check
about 8.8 s. With every CPU busy, such a command takes several times as long, so these limits
worked as speed limits, not as hang guards.

## What changed

- Every `timeout=` in both suites was classified, citing its line:
  - **Raised to the hang guard.** These are the five whole-repository calls of the
    instruction suite, which had 30 s timeouts: a deployment of the whole source, a nested
    suite run on a full export (twice), a deployment of the full export, and the strict
    checker over the repository. Their new value is the suite's existing hang guard,
    `CHECKER_TIMEOUT` (120 s).
  - **Raised to a new hang guard.** The knowledge inventory suite's identity check had a
    15 s timeout. Its new value is the suite's new named hang guard,
    `IDENTITY_CHECK_TIMEOUT` (120 s).
  - **Unchanged.**
    - A 2 s timeout that bounds a deliberately blocking FIFO fixture; that test fails on
      the timeout by design.
    - Three short calls on small fixtures, which take well under a second: a 5 s `bash -c`
      of one check expression, a 10 s logging call, and 8 s `git` commands on a tiny
      fixture repository.
- Two tests record the timeout each of these calls receives, by replacing the process
  runner with a recorder, and require it to be at least the hang guard:
  - `WholeRepositoryCommandWatchdogTests.test_whole_repository_commands_wait_for_the_whole_hang_guard`
  - `KnowledgeInventoryTests.test_identity_check_waits_for_the_whole_hang_guard`

  Before the change, both were committed and seen failing under both interpreters:
  `30 not greater than or equal to 120` and `15 not greater than or equal to 120`.
- No other timeout changed, and no assertion was weakened. The two tests were added. One
  assertion was corrected separately: it pinned a decision-record status that an accepted
  decision has since changed.

## How the load was made

A small harness started one `python3 -c 'while True: pass'` process for each usable CPU (8)
and waited 2 s. It then ran the suite three times in a row with `python3 -I <suite>`. Before
each run, it checked that all 8 busy loops were alive and recorded the load average and
`MemAvailable`. It recorded each run's exit status, duration and failing tests. It stopped
the busy loops in a `finally` block and reported that none was left. The per-run tables are
`lint-suite-loaded-runs.tsv` and `knowledge-inventory-loaded-runs.tsv` in this directory.

## Runs

| Run | Interpreter | Outcome | Output reference |
|---|---|---|---|
| Instruction suite, unloaded | 3.12.16 | 90 tests, OK; exit 0, 79.4 s | `OUTPUT d7bcfa399dae75d151d722530e7b7c7f \| sha256:e922ea88a064a91eba7511fb7f36a07dabc5ca4361ff940cc9f65570bee7d412 \| exit:0 \| capture:complete` |
| Instruction suite, unloaded | 3.14.4 | 90 tests, OK; exit 0, 79.3 s | `OUTPUT b26d7945eb00aa245b6dc58b8880d724 \| sha256:6cc7e74354f50d5869d1faf19fddc45efeac0c8d5da53d4f9126605e9a8fbef3 \| exit:0 \| capture:complete` |
| Knowledge inventory suite, unloaded | 3.12.16 | 4 tests, OK; exit 0, 9.0 s | `OUTPUT 3637838f37534c022ce0d33237166e72 \| sha256:9378640b2c024356d6d0020dba6dbfe45eeca839f0391edd9cf15b66be0d3b15 \| exit:0 \| capture:complete` |
| Knowledge inventory suite, unloaded | 3.14.4 | 4 tests, OK; exit 0, 9.3 s | `OUTPUT c05a94adc97e694704a95ca2a47607a6 \| sha256:832d62d947bbd1739fcbd43f6bb458b55e242621492593af4862c53bcce6dfc4 \| exit:0 \| capture:complete` |
| Instruction suite, 3 loaded runs | 3.12.16 | 3 of 3 exit 0, 90 tests OK each, 178.7–191.0 s | `OUTPUT 754c84b2a0a90ce9afe29fa8acad5ea1 \| sha256:b0132ce98f98e482b321f913a105757d02f89605c64a412a68465036baf6c959 \| exit:0 \| capture:complete` |
| Knowledge inventory suite, 3 loaded runs | 3.12.16 | 3 of 3 exit 0, 4 tests OK each, 10.2–14.9 s | `OUTPUT 32cc34de8a309ab438696c2a5f1ae2ec \| sha256:ea29a0c109d413775a4c3f95f6629f89f476bef78e304ad70711af047059818f \| exit:0 \| capture:complete` |

For the loaded runs, the output reference is the harness's own capture. Its stdout holds the
table rows.

## Loaded runs

### Instruction suite

| Run | Exit | Seconds | Tests |
|---|---|---|---|
| 1 | 0 | 178.694 | 90, OK |
| 2 | 0 | 190.981 | 90, OK |
| 3 | 0 | 188.701 | 90, OK |

### Knowledge inventory suite

| Run | Exit | Seconds | Tests |
|---|---|---|---|
| 1 | 0 | 10.223 | 4, OK |
| 2 | 0 | 10.978 | 4, OK |
| 3 | 0 | 14.915 | 4, OK |

All 8 busy loops were alive at the start of every run. During the instruction suite's runs,
the 1-minute load average rose from 5.6 to between 9.5 and 10.0. The knowledge inventory
runs started first, while the load average was still rising (0.9 to 6.1). In its third run
the whole suite took 14.9 s, close to the former 15 s limit of the identity check alone.

## Comparison

- Instruction suite: 89 tests before and 90 after, which is the earlier count plus the
  added test.
- Knowledge inventory suite: 3 tests before and 4 after, which is the earlier count plus the
  added test.
- Every earlier test passes after the change under 3.12.16 and 3.14.4.
