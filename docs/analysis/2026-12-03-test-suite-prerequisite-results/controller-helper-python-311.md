# Controller helper under Python 3.11 and later — before and after

Date: 2026-12-04. Interpreters: CPython 3.11.18 (`MISE_PYTHON_VERSION=3.11`, installed
with `mise install python@3.11` before any measured run), CPython 3.12.16
(`MISE_PYTHON_VERSION=3.12.16`) and CPython 3.14.10 (the default `python3`). Each suite run
was the only test suite running on the host.

## What changed

`scripts/controller-step.py` claims Python 3.11 or newer, but it annotated a parameter of
`journal_document` with `Context | None` before `class Context` is defined. Python 3.14
defers annotation evaluation, so the module imported there. Python 3.11 and 3.12 evaluate
annotations when the function is defined, so every command, `version` included, ended in
`NameError: name 'Context' is not defined`.

The annotation is now the string `"Context | None"`. Nothing else in the helper changed,
and no command's output changed: `version` prints the same bytes under all three
interpreters.

Two tests were added to `scripts/check-controller-step.py`. The first runs
`<running interpreter> -I scripts/controller-step.py version` from a directory outside the
checkout and checks its exit status, empty stderr and exact version document. The second
imports the helper under the running interpreter and resolves the annotations of every
function, class and method it defines, so that a forward reference hidden behind the first
one cannot pass.

## Runs

| Run | Interpreter | Outcome | Output reference |
|---|---|---|---|
| `version`, before | 3.11.18 | exit 1, `NameError` | not captured (direct run) |
| `version`, before | 3.12.16 | exit 1, `NameError` | not captured (direct run) |
| `version`, before | 3.14.10 | exit 0 | not captured (direct run) |
| Controller suite, before | 3.12.16 | 156 tests, 375 failed subtests and 2 errors, all from the `NameError`; exit 1 | `OUTPUT ec7443aa370ba5a8210fcb874ca019e0 \| sha256:ef4234482fa8021b09cf01fb97ba02c100fee4dd9624d339462f8da7cfe1cabd \| exit:1 \| capture:complete` |
| Controller suite, before | 3.14.10 | 156 tests, OK; exit 0 | `OUTPUT 54455651fbe2a1b759e4643a00600239 \| sha256:65e1e486bb68c04c7bca031d3399cbd2da49c431f2e2291d603f125c9b97a333 \| exit:0 \| capture:complete` |
| `version`, after | 3.11.18 | exit 0 | `OUTPUT fe1002fe06fccb5d2beba16571778b4d \| sha256:317a8f322ef3fa2705371013c46fe5257768852146a0b3daa7704b8baadbc7d8 \| exit:0 \| capture:complete` |
| `version`, after | 3.12.16 | exit 0 | `OUTPUT d0c9c77a22d34129a7b111c0bb5c2fb5 \| sha256:7fe62ac6ff2e2b539cd5edde6a5dda363ebfd648c1a933282250566e1c949a66 \| exit:0 \| capture:complete` |
| `version`, after | 3.14.10 | exit 0 | `OUTPUT 4809011c9ed62e3577adea0c0080cb72 \| sha256:861624bbfa774610524ae33c48c62c18aa69b0b5c4e0a36262685fef7efa4c76 \| exit:0 \| capture:complete` |
| Controller suite, after | 3.12.16 | 158 tests, OK; exit 0 | `OUTPUT 46e8df25979680cf03fdfd774167a0bb \| sha256:2dda34717fb362508079fd6905646647777c3de4373fcf8dc1826aa528dd89cb \| exit:0 \| capture:complete` |
| Controller suite, after | 3.14.10 | 158 tests, OK; exit 0 | `OUTPUT 87ace662fb638d31691ce07b0ecbf642 \| sha256:84b65704c8af33f9b7c0de511670a57485ea510c9f05b2a61d3c391d9e5e1276 \| exit:0 \| capture:complete` |
| Default contract validator, after | 3.12.16, `ORCHESTRAIL_TEST_RESULTS` set | 895 passed, 0 failed, 2 skipped; exit 0 | `OUTPUT da01e14bd4968f5cd5f8f35829cc6639 \| sha256:9866c2a62ab17014ebe9be7b92ee25f085eec9e06110301cac3347bf8ce2d40e \| exit:0 \| capture:complete` |

The three `version` documents after the change are byte-identical
(`sha256:ec065cd5e4fa17cf9c0412964ae04628bbf2430f177933c2ce5c78f55b6e3366`).

## Comparison

- Controller suite: 156 tests before, 158 after, which is the earlier count plus the two
  added tests. Under 3.14.10 the 156 earlier tests passed before and pass after.
- Contract validator results records: the "before" records are
  `validator-after-results.bin` in this directory, written by the validator results change.
  The tree measured there differs from the parent of this change only in planning files
  that the results do not depend on. The "after" run wrote 897 complete records, 895
  `PASS`, 0 `FAIL` and 2 `SKIP`. They are byte-identical to the before file
  (`sha256:f4e3c4878ee8fc7bd182bc8ec259fbd862a237f3b715244065f1a9dd974cc532`), and the
  acceptance group index equals `validator-after-groups.tsv` byte for byte. The controller
  suite is a standalone suite outside the validator, so no validator result was added.
