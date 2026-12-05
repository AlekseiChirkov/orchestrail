# Controller packet read bound under the test runner — before and after

Date: 2026-12-04. Interpreters: CPython 3.12.16 and CPython 3.14.4, each from a virtual
environment with `pytest`. Each suite or validator run was the only test suite running on
the host.

## What was wrong

`ControllerCompositionTests.test_attempt_and_message_packet_reads_are_bounded_from_file_end`
in `scripts/check-controller-step.py` checks that the `attempt` and `compose` commands read
only the end of a 1 MiB context packet. The helper reads the packet backwards in 4096-byte
chunks until it holds the four trailing lines, and the last of those lines is the manifest,
which embeds the fixture's absolute roots. The test allowed at most 8192 bytes, a constant
that encoded the length of the fixture path. With a temporary directory of 34 characters or
more the helper needs more than 4096 bytes, reads a second chunk, and the test failed with `16384 not less than or equal to 8192`. `scripts/run-tests.sh` gives each unit
the temporary directory `<run directory>/tmp/<unit>`, so the controller unit failed in every
runner run.

The test also counted each read twice. It patches `builtins.open`, `io.open` and
`os.fdopen`, and `os.fdopen` opens through the patched `io.open`, so the helper's stream
was wrapped twice. The fixed 8192 was one 4096-byte chunk counted twice.

## What changed

Only the test changed; `scripts/controller-step.py` and the runner did not.

- The bound is the byte length of the fixture packet's four trailing lines, rounded up to
  whole 4096-byte chunks, plus one chunk. The test asserts that four times the bound is
  still below the packet size, so a helper that reads the whole packet still fails.
- A stream that is already observed is not wrapped again, so each read is counted once.
- The offset check (every read starts within `bound` bytes of the end) and the total-size
  check use the derived bound instead of 8192.

## Observed reads

The trailing lines grow by 18 bytes for each character of the temporary directory.

| Temporary directory | Four trailing lines | Bound | Bytes read per command |
|---|---|---|---|
| unset (`/tmp`) | 3,583 | 8,192 | 4,096 |
| 32 characters | 4,087 | 8,192 | 4,096 |
| 33 characters | 4,105 | 12,288 | 4,096 |
| 35 characters | 4,141 | 12,288 | 8,192 |
| 121 characters | 5,689 | 12,288 | 8,192 |
| 240 characters | 7,831 | 12,288 | 8,192 |

The 32- and 33-character rows are the closest the fixture comes to the 4096-byte chunk
boundary: 32 characters stay within one chunk and keep the earlier bound, and 33 characters
cross it and raise the bound by one chunk. The helper still needs only one chunk at
33 characters because the first of the four lines is not needed in full. The packet
(1,052,170 to 1,056,418 bytes) is 86 to 128 times the bound in every row.

## Runs

| Run | Interpreter | Temporary directory | Outcome | Output reference |
|---|---|---|---|---|
| Packet-read test, before | 3.12.16 | 35 characters | `AssertionError: 16384 not less than or equal to 8192`; exit 1 | `OUTPUT 9964acff7af0fd438de70941afc520e5 \| sha256:b220a19e67509d67776c398f9d9e10da098c21d0427842036547906c7d1f0034 \| exit:1 \| capture:complete` |
| Packet-read test, before | 3.14.4 | 35 characters | the same assertion; exit 1 | `OUTPUT 7ffa441b3fb5e804f1520573a7921fa4 \| sha256:dcfbc542d016acd7b71927c1af560cf4f9d379494cf13e3973814c1bd461bbd0 \| exit:1 \| capture:complete` |
| Controller suite, before | 3.12.16 | unset | 158 tests, OK; exit 0 | `OUTPUT c4a9d4fab46e0b70e1b9cee006ded048 \| sha256:35795e06c7d14f4fa946957524b4c92ba7f20f81497d0b537fc602164ac8b218 \| exit:0 \| capture:complete` |
| Controller suite, after | 3.12.16 | unset | 158 tests, OK; exit 0 | `OUTPUT dc7206c003163dab67e0422d533e4bdb \| sha256:3da684b740a239c580806d3d5faa79f27f76994f32601b9b056e3954cbab8995 \| exit:0 \| capture:complete` |
| Controller suite, after | 3.12.16 | 35 characters | 158 tests, OK; exit 0 | `OUTPUT aa6fbae3818596aff09269eefa214e9f \| sha256:066a491e4c1c01c3b0991d7ac7b439a584a75b38e9742995c733b8ddb646f9b5 \| exit:0 \| capture:complete` |
| Controller suite, after | 3.12.16 | 121 characters | 158 tests, OK; exit 0 | `OUTPUT 304763a11e4016395d99ba02ddc7c8a8 \| sha256:668ce1487e1d48c81b2af7d731d6f62e8183a6da5310a4a556407af148779262 \| exit:0 \| capture:complete` |
| Controller suite, after | 3.12.16 | 240 characters | 158 tests, OK; exit 0 | `OUTPUT 64f6b0dbc6d6ec2461298936fd8506ae \| sha256:7667e2fe5ef71fa738bc0d0fd951e92f1a27d067d6add3de7260d38384c009ef \| exit:0 \| capture:complete` |
| Controller suite, after | 3.14.4 | unset | 158 tests, OK; exit 0 | `OUTPUT a8430ab48206de07b3e88dc4bf5c2a62 \| sha256:84b33769480df2b70a0cb50c72f2b9f10a09f1cfc54560c328412fae413fe5c5 \| exit:0 \| capture:complete` |
| Controller suite, after | 3.14.4 | 35 characters | 158 tests, OK; exit 0 | `OUTPUT 7eca51fd367dca7374c4bfc6ce2b39c9 \| sha256:b173da6df349cc9971694c7e1c3161a7bbd9e721a6af6d7221945ff4cf839e73 \| exit:0 \| capture:complete` |
| Controller suite, after | 3.14.4 | 121 characters | 158 tests, OK; exit 0 | `OUTPUT 78e58f3e0e9ed3c398857f066c8c0ebe \| sha256:78fd87bbe61487169d4f697361d08aa17a6611edeb97fc52edf374cf47db1b65 \| exit:0 \| capture:complete` |
| Controller suite, after | 3.14.4 | 240 characters | 158 tests, OK; exit 0 | `OUTPUT 2d0e510a41b7fb1f49b3c6ecc59287f4 \| sha256:44c5b9068427e5680fa50122fa326ea36ebb694e7f368b91fdc21d7bcad0de61 \| exit:0 \| capture:complete` |
| Whole-packet helper copy, after | 3.12.16 | unset | the offset check fails on reads from byte 0; exit 1 | `OUTPUT a076f0bce6fa717db5ada424f7d30e21 \| sha256:092b7ab92f70d2f535497bd802136bc38602e5fa4ae5e6ed5e1257b2ab37a274 \| exit:1 \| capture:complete` |
| Whole-packet helper copy, after | 3.12.16 | 35 characters | the same failure; exit 1 | `OUTPUT 5374e1d62a1a407c30e918b5d8de86e9 \| sha256:513075115ea79fdf38dee6a3742319ce143b68e4c250af60b4b1bacd10e3a62e \| exit:1 \| capture:complete` |
| Whole-packet helper copy, after | 3.14.4 | unset | the same failure; exit 1 | `OUTPUT 12a0893563de2a9b85ccf1ba343dfd82 \| sha256:44f886131d34a76cc73053a0b478cd7d9ec20aec327cd18728844688a5c837b3 \| exit:1 \| capture:complete` |
| Whole-packet helper copy, after | 3.14.4 | 35 characters | the same failure; exit 1 | `OUTPUT a8e1b01d56e387b5ef7eb70e3c21539e \| sha256:f15e11a9aaf524f488b608bd253c493372f25e9f5e74d6d10be8388fdb5a4e40 \| exit:1 \| capture:complete` |
| `run-tests.sh --sequential --only controller-step,lint-instructions-suite`, after | 3.12.16 | runner per-unit directory | both units `pass` (88 and 158 tests); exit 0 | `OUTPUT 964c8247a0cd71f3679130a0680fe458 \| sha256:8010e8c31eb0c796f0552d688c62bce9234227e2fda50ed8dfc1c7678e302496 \| exit:0 \| capture:complete` |
| `run-tests.sh --sequential --only controller-step,lint-instructions-suite`, after | 3.14.4 | runner per-unit directory | both units `pass` (88 and 158 tests); exit 0 | `OUTPUT b3c445029439312db820a832a84f677b \| sha256:6b2f78ed0ae425c26344b3d18fe21112b627b8663361df77bfcc70a99c92c152 \| exit:0 \| capture:complete` |
| Default contract validator, after | 3.12.16, `ORCHESTRAIL_TEST_RESULTS` set | unset | 895 passed, 0 failed, 2 skipped; exit 0 | `OUTPUT 2e13c800c4e9243289d886861b17fade \| sha256:1d246f2a4368aacf49057f67f7d31da462631f14d91d1206a990df0ce1ed050d \| exit:0 \| capture:complete` |

The whole-packet helper copy is a scratch copy of `scripts/controller-step.py` whose
packet reader reads the file from the start in 4096-byte chunks; the amended test was
pointed at it without other changes. The runner commands used `ORCHESTRAIL_TEST_PYTHON`
naming each virtual environment and a new report directory whose path was 161 and
157 characters long.

## Comparison

- Controller suite: 158 tests before and 158 after; no test was added, removed, renamed or
  skipped. The one amended test fails before the change under a 35-character temporary
  directory and passes after it under every temporary directory and both interpreters,
  and it still fails against a helper that reads the whole packet.
- Instruction suite: 88 tests in both runner runs, the count recorded by the instruction
  suite change; this change does not touch it.
- Contract validator results records: the "before" records are `validator-after-results.bin`
  in this directory, which the controller helper and instruction suite changes also found
  unchanged. The "after" run wrote 897 complete records (895 `PASS`, 0 `FAIL`, 2 `SKIP`).
  They are byte-identical to the before file
  (`sha256:f4e3c4878ee8fc7bd182bc8ec259fbd862a237f3b715244065f1a9dd974cc532`), and the
  acceptance group index equals `validator-after-groups.tsv` byte for byte. The controller
  suite is a standalone suite outside the validator, so no validator result was added or
  changed.
