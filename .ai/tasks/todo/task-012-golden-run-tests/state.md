spec_path: .ai/specs/012-golden-run-tests.md
contract_version: 0.9.0
flow: full

## Phases
- discovery: complete
- execution: in-progress
- validation: not-started

## Task Analysis
→ archived to state-archive.md

### Assumptions
- Base reconciliation (2026-11-30): resume reviewed Discovery from commit `39ff84f` on
  integrated `main` at `0128f5f`. Apply the canonical name map under specification A-34
  when leaf descriptions cite their historical names: `phase-pipeline` is `pipeline`;
  `pe-execute` is `execution-execute`. The originally reviewed descriptions and model
  recommendation evidence are retained. The design decision uses ADR-0031 because main
  allocated ADR-0030 to an intervening decision.
- Spec 011 is a declared prerequisite and its naming stage is not integrated (phase 1 awaits
  owner integration; phase 2 is in progress in another workspace) → Discovery proceeds; the
  delivery ships the names that exist at its base revision and follows spec A-34 for later
  renames (source: spec A-34 and Notes → Spec 011 coupling; `.ai/memory/state.md` Active
  Tasks; owner request of 2026-11-26 to run Discovery now).
- Delivery order → the eight parts of spec Notes → Delivery order; parts 1–3 form the
  offline regression suite and parts 4–8 the strategy evaluation (source: spec Notes;
  spec Readiness check 13).
- Suite runner → standalone `python3 -I tests/golden-runs.py` on the standard library
  `unittest`, not registered in `scripts/validate-contracts.sh` (source: spec A-02;
  ADR-0019 Decision 3; standalone-suite pattern of `scripts/check-repo-set.py`).
- `pytest` → needed only by case seeds, open tests and hidden checks, never by the suite
  runner; checks that need it report through REQ-35 (source: spec REQ-01, REQ-35, A-27).
- flow: full — gate: 1fail 2fail 3fail 4fail (far more than three files, a new public CLI and
  fixtures, eight delivery parts) (source: `rules/quick-flow.md:29-51`).

## Decomposition
- decomposition: complete
- subtasks: T-01, T-01a, T-01b, T-02, T-02a, T-02b, T-02c, T-02d, T-02e, T-03, T-03a, T-03b, T-03c, T-04, T-04a, T-04b, T-04c, T-04d, T-04e, T-05, T-05a, T-05b, T-05c, T-05d, T-06, T-06a, T-06b, T-07, T-07a, T-07b, T-07c, T-08, T-08a, T-08b, T-08c
- composites: T-01 (T-01a, T-01b); T-02 (T-02a, T-02b, T-02c, T-02d, T-02e); T-03 (T-03a, T-03b, T-03c); T-04 (T-04a, T-04b, T-04c, T-04d, T-04e); T-05 (T-05a, T-05b, T-05c, T-05d); T-06 (T-06a, T-06b); T-07 (T-07a, T-07b, T-07c); T-08 (T-08a, T-08b, T-08c)

## Model Selection
- selection: complete
- provider: openai
- claude_column: intentionally empty (session default). The owner fallback configuration names only an OpenAI identity and the catalog holds no independent quality evidence for any Anthropic model, so no Claude recommendation can be verified or preliminarily assigned; add an Anthropic profile to `model-fallback.json` and rerun `/pd-select-model` to populate it.
- catalog: user configuration at orchestrail/model-catalog.md (status fresh)
- catalog_refresh: 2026-11-24
- support: unknown — this Discovery ran in a Claude Code session; current OpenAI worker support, context and tool bounds were not observed (2026-11-26).
- economics: no comparable-task cost evidence was supplied; cost comparisons empty.
- scoring: C, A, V, R, Ver, Crit, RW per leaf as listed; hard floors: `financial` for approval, spend limits and the paid boundary; `security` for isolation; `core-invariant` for assertions, outcomes and the promotion verdict.
- T-01a: gpt-6.2-sol (preliminary, configured fallback), scores C3 A2 V3 R3 Ver4 Crit2 RW3, reasoning: medium (owner-configured fallback effort; support unverified). Unknown: independent quality, harness availability, context and tool bounds, comparable cost, actual worker identity.
  description_sha256: 5cbb4424a6a8a34d6106632ccd61c8ca14876c99e26a486da242e8373cb734fa
  plan_row_sha256: c71efd2ca3d8d03b7a2f43dd605ecf724175e927d27268490fb4c0aefd4ef022
- T-01b: gpt-6.2-sol (preliminary, configured fallback), scores C4 A2 V3 R4 Ver4 Crit2 RW3, reasoning: medium (owner-configured fallback effort; support unverified). Unknown: independent quality, harness availability, context and tool bounds, comparable cost, actual worker identity.
  description_sha256: efa5dd4213d6c8137aed8e34f7fe03db7775e34bd82867aff85c8077b1cdd6fc
  plan_row_sha256: 756f1f179d4974906b900c6b6822aed93e2af08f1494d0ad7cda87479c616786
- T-02a: gpt-6.2-sol (preliminary, configured fallback), scores C4 A2 V4 R4 Ver4 Crit2 RW3, reasoning: medium (owner-configured fallback effort; support unverified). Unknown: independent quality, harness availability, context and tool bounds, comparable cost, actual worker identity.
  description_sha256: daa5bbe8018cfed97134c72ea1ea99c00e76020b65de8e690819078a49336259
  plan_row_sha256: 269804d161c61fd7210f9e53b96334842db8c58e19104c65be30eae5cd5b7cad
- T-02b: gpt-6.2-sol (preliminary, configured fallback), scores C3 A2 V3 R4 Ver4 Crit2 RW3, reasoning: medium (owner-configured fallback effort; support unverified). Unknown: independent quality, harness availability, context and tool bounds, comparable cost, actual worker identity.
  description_sha256: 6508ac0853af0d579fc6dfbb55652191450cf844cbd98616c3e8b26c2a308217
  plan_row_sha256: 512f5dd6291f7b0a4f214794e14ab4ae04442f47794031aec211a013d7146451
- T-02c: gpt-6.2-sol (preliminary, configured fallback), scores C3 A2 V3 R4 Ver4 Crit2 RW3, reasoning: medium (owner-configured fallback effort; support unverified). Unknown: independent quality, harness availability, context and tool bounds, comparable cost, actual worker identity.
  description_sha256: caba3f972872a06d097c6fc1df08937ad84c891bf92e92185bcf1183422b8045
  plan_row_sha256: 8561c9701c2401c3b9ec14ee6c44d938767873b107bb8f78d148a95d4db20420
- T-02d: gpt-6.2-sol (preliminary, configured fallback), scores C4 A3 V4 R4 Ver4 Crit2 RW4, hard: core-invariant, reasoning: medium (owner-configured fallback effort; support unverified). Unknown: independent quality, harness availability, context and tool bounds, comparable cost, actual worker identity.
  description_sha256: e94ae2ffb4284072c1ac90ce140d5c560020a6fb1c260990622e0795cade3dc7
  plan_row_sha256: c0a836b10e2de855b87b83c0545f93164fb6d92b552b59ff6f12194eeca682d6
- T-02e: gpt-6.2-sol (preliminary, configured fallback), scores C3 A2 V3 R4 Ver4 Crit2 RW3, reasoning: medium (owner-configured fallback effort; support unverified). Unknown: independent quality, harness availability, context and tool bounds, comparable cost, actual worker identity.
  description_sha256: 994790d952f7a2ce50cd63978c3640b4676a5be801fd7f7c7eb133dd0049bee0
  plan_row_sha256: 91f393cb16fb41a01557cfaff5315acb59380a2fb7bc91d3f7134814625b4568
- T-03a: gpt-6.2-sol (preliminary, configured fallback), scores C4 A2 V3 R4 Ver4 Crit2 RW3, reasoning: medium (owner-configured fallback effort; support unverified). Unknown: independent quality, harness availability, context and tool bounds, comparable cost, actual worker identity.
  description_sha256: 3bd88ae9480b5922f1f525b7aeb2b360023259b614c3506bad25a2f3ea629633
  plan_row_sha256: 13e63618ed5b449df42fd611a23194b508fc766f149082697b80f8f9e713a481
- T-03b: gpt-6.2-sol (preliminary, configured fallback), scores C3 A2 V3 R4 Ver4 Crit3 RW3, hard: financial, reasoning: medium (owner-configured fallback effort; support unverified). Unknown: independent quality, harness availability, context and tool bounds, comparable cost, actual worker identity.
  description_sha256: c4b42c282b40c05540c86d62deac89314767fccca73352ed2e0cb48b939749b4
  plan_row_sha256: f638f1cbf5728de60b9fb78d350fc946cadc5d9620078500ac200d53ffc6683c
- T-03c: gpt-6.2-sol (preliminary, configured fallback), scores C4 A2 V4 R4 Ver4 Crit2 RW3, reasoning: medium (owner-configured fallback effort; support unverified). Unknown: independent quality, harness availability, context and tool bounds, comparable cost, actual worker identity.
  description_sha256: 6baeffb7fccb5a957e984ae45ecfe43c25758203dbe6b1376c59e0ac35696d83
  plan_row_sha256: 087177323506ec6a107c959ad1a8038a0fd7c43c5a697866c06ec74846cf0202
- T-04a: gpt-6.2-sol (preliminary, configured fallback), scores C3 A2 V3 R4 Ver4 Crit2 RW3, reasoning: medium (owner-configured fallback effort; support unverified). Unknown: independent quality, harness availability, context and tool bounds, comparable cost, actual worker identity.
  description_sha256: e086f45b66f7e494f2f954c20072366039911d313fac737a0cb943afd28f188b
  plan_row_sha256: bf6ad2af45a6999f7e1646a3703274da57cc4ecf746f2b313ccf7e5dd6472bf4
- T-04b: gpt-6.2-sol (preliminary, configured fallback), scores C4 A2 V4 R4 Ver4 Crit3 RW3, reasoning: medium (owner-configured fallback effort; support unverified). Unknown: independent quality, harness availability, context and tool bounds, comparable cost, actual worker identity.
  description_sha256: 78fb52759c12aae79f5185baef71b65c1a3f673f1e4ecd7fbbf76c0c52f0d4cc
  plan_row_sha256: 8afb2b28df5beeb0c7cd3626d357eb1c37c48dca9f6e2cc33eb03c766ca90f85
- T-04c: gpt-6.2-sol (preliminary, configured fallback), scores C4 A3 V4 R5 Ver3 Crit3 RW4, hard: security, reasoning: medium (owner-configured fallback effort; support unverified). Unknown: independent quality, harness availability, context and tool bounds, comparable cost, actual worker identity.
  description_sha256: 11d1044fa4e4e9864518ae871c445d82ceefbebca617563e79b24825613bfb6b
  plan_row_sha256: 100973c1860a6eb3860f58e2520b255fa913887fac7aac0f0e8191a2770c3f84
- T-04d: gpt-6.2-sol (preliminary, configured fallback), scores C3 A2 V3 R3 Ver4 Crit2 RW2, reasoning: medium (owner-configured fallback effort; support unverified). Unknown: independent quality, harness availability, context and tool bounds, comparable cost, actual worker identity.
  description_sha256: 7e58be694c37f14a935a22276ed0261f4ccf5999e530218efcedfac3c1bb5369
  plan_row_sha256: 36e92148b36d51ed8be77ce3f128c482f08c610c1b0a4ada708afb24d0f62e6c
- T-05a: gpt-6.2-sol (preliminary, configured fallback), scores C3 A2 V3 R4 Ver4 Crit2 RW3, reasoning: medium (owner-configured fallback effort; support unverified). Unknown: independent quality, harness availability, context and tool bounds, comparable cost, actual worker identity.
  description_sha256: 428a8f5d1ffe5aa3343f3b5d723aac72ad8d390cf3d679d89cc83b091cbe2e83
  plan_row_sha256: 65ad4fe2f88d39857c498e421d9ea70937ef354dfdd4e341aedad8ea22743c1f
- T-05b: gpt-6.2-sol (preliminary, configured fallback), scores C3 A2 V3 R4 Ver4 Crit3 RW3, hard: financial, reasoning: medium (owner-configured fallback effort; support unverified). Unknown: independent quality, harness availability, context and tool bounds, comparable cost, actual worker identity.
  description_sha256: 68a8074f0b8a80772bb68a4f069b0f7c75c38daada470aaf427e3cc21997ddb1
  plan_row_sha256: c98001ae4d404df8e0ab275951dbb6074d48ec42331046f08ee3753991fadfb4
- T-05c: gpt-6.2-sol (preliminary, configured fallback), scores C4 A2 V3 R4 Ver3 Crit2 RW3, reasoning: medium (owner-configured fallback effort; support unverified). Unknown: independent quality, harness availability, context and tool bounds, comparable cost, actual worker identity.
  description_sha256: 10d557b0feafa202764128fedb5e91d136334c5a307b513d1319a02a66fda417
  plan_row_sha256: e979eedb9bad6c7142e5b75fe5c52d4ac1e64c4292dae626eacd2ee6cdde8426
- T-05d: gpt-6.2-sol (preliminary, configured fallback), scores C4 A2 V4 R4 Ver4 Crit2 RW3, reasoning: medium (owner-configured fallback effort; support unverified). Unknown: independent quality, harness availability, context and tool bounds, comparable cost, actual worker identity.
  description_sha256: 621272b60467a7bf8f3eaa23575d674374e27d7d47e9db039d8145829dedc424
  plan_row_sha256: 9fffff0e49b561296bd4a712fcf5e4834ae7fd8d710bfc0e0bccdeda51d90fe2
- T-06a: gpt-6.2-sol (preliminary, configured fallback), scores C4 A2 V3 R4 Ver4 Crit2 RW3, hard: core-invariant, reasoning: medium (owner-configured fallback effort; support unverified). Unknown: independent quality, harness availability, context and tool bounds, comparable cost, actual worker identity.
  description_sha256: c7160a5cd4ba3980d3b555b80eb5c8ed66350c443a11012d8ca74a932821cae6
  plan_row_sha256: 7f9be801617ae314c3547c0e92d46d5f228e12ad904d52c093be63af2cdfdc25
- T-06b: gpt-6.2-sol (preliminary, configured fallback), scores C3 A2 V3 R4 Ver4 Crit2 RW2, reasoning: medium (owner-configured fallback effort; support unverified). Unknown: independent quality, harness availability, context and tool bounds, comparable cost, actual worker identity.
  description_sha256: 1f16a54cd859bf8fffd00178257905f96fe92a1fd6450602ca593131f4e1ef20
  plan_row_sha256: e8046c39bbbb1f01536954ee44ad37b621dd4e27354493fdcd864c1a12212c9d
- T-07a: gpt-6.2-sol (preliminary, configured fallback), scores C4 A2 V4 R4 Ver4 Crit2 RW3, reasoning: medium (owner-configured fallback effort; support unverified). Unknown: independent quality, harness availability, context and tool bounds, comparable cost, actual worker identity.
  description_sha256: f37ce52bde9d76fa68721d7f6b4555d664257060bb58cc310fe1bb07b2a7db2c
  plan_row_sha256: 9d6873726a32436f97fbe2e079a42f699ccb6ad8ca6a85aaba3534b0d6b4601b
- T-07b: gpt-6.2-sol (preliminary, configured fallback), scores C3 A2 V3 R4 Ver4 Crit2 RW3, reasoning: medium (owner-configured fallback effort; support unverified). Unknown: independent quality, harness availability, context and tool bounds, comparable cost, actual worker identity.
  description_sha256: eb3f180231939c4b9b6b9ca9a59dcd520b4c90328595dd9da3c76342d4b20778
  plan_row_sha256: 251eac10404406983f7586c3c8de080546fc1b1f2cf7a83565ffcaecd94c96e7
- T-07c: gpt-6.2-sol (preliminary, configured fallback), scores C4 A2 V3 R5 Ver4 Crit2 RW3, hard: core-invariant, reasoning: medium (owner-configured fallback effort; support unverified). Unknown: independent quality, harness availability, context and tool bounds, comparable cost, actual worker identity.
  description_sha256: c7489d4da39631027d5aa3847ce43c469d20877ed7850e8b17eef1d8a229f171
  plan_row_sha256: ba42bd68a433cc58317eca48b4a5835c1d5ac0ebb949de2e2a7d9cb5f93ef9ce
- T-08a: gpt-6.2-sol (preliminary, configured fallback), scores C3 A2 V2 R3 Ver4 Crit1 RW2, reasoning: medium (owner-configured fallback effort; support unverified). Unknown: independent quality, harness availability, context and tool bounds, comparable cost, actual worker identity.
  description_sha256: 905e19661e5dfe39c4273bc2cae99264664b2a09be8c4f74cb895224643c771e
  plan_row_sha256: f42f99330f15711b068f879679e1745d23ab934cc6f498933a28c9f596463d44
- T-08b: gpt-6.2-sol (preliminary, configured fallback), scores C2 A1 V3 R3 Ver4 Crit3 RW2, hard: financial, reasoning: medium (owner-configured fallback effort; support unverified). Unknown: independent quality, harness availability, context and tool bounds, comparable cost, actual worker identity.
  description_sha256: c5cd6da0f2bb24564dd4c1bae4404df402aa1adf1556404e00f0e1a3e70df412
  plan_row_sha256: 4ab47f0edd8e8b5a66656b161f3c45875a9b109111ae31ad95fcdb272ba69fd5
- T-08c: gpt-6.2-sol (preliminary, configured fallback), scores C2 A2 V3 R2 Ver4 Crit1 RW2, reasoning: medium (owner-configured fallback effort; support unverified). Unknown: independent quality, harness availability, context and tool bounds, comparable cost, actual worker identity.
  description_sha256: 12fb0f90df7bbcda0c2af3c270f00cf5bc49a296df9ab15fe9054a5f3eebd67e
  plan_row_sha256: f622cee541b56ce13abdcef7947796336462998756289583db065d9cce3e024a
Execution intent (2026-11-30): the owner delegated execution decisions for this run.
Model-specific routing is declined for all unstarted leaves; use session-default workers
without model or effort overrides. The previous preliminary recommendation remains
recorded above. The execution resolver stopped the explicit request for unknown worker
context and independent quality evidence. No model override is requested. Actual identity
and effort are unknown for default workers.

## Solution Design

### Variants
→ archived to state-archive.md

### Decision
Variant 1 — stage modules behind one CLI exchanging canonical JSON on disk. It is the layout
the specification names (A-03), reuses the repository's flat standard-library module
pattern, and gives every leaf one module of its own, so stacked leaves conflict only in the
dispatcher and the shared suite.

Specification reconciliation (recorded for `/spec-sync`): edge case N-08 says a
normalization exception yields `technically-incomplete` and exit 8, while DM-10 states that
normalize and compare statuses never change the outcome. REQ-19 requires every negative
catalog entry, N-08 included, to yield an outcome other than `independently-accepted`, and
REQ-15 treats an unparsable source as `error`. The binding requirements win: a normalize
step `error` (an exception, not a golden mismatch) makes the attempt `technically-incomplete`
with exit 8, extending DM-10 row 4; a compare `failed` (`golden-mismatch`,
`missing-expected`) still never changes the outcome. The DM-10 sentence is to be amended
through `/spec-sync` after delivery.

adr: [ADR-0031](../../../adr/0031-task-012-golden-run-stage-modules.md) | status: Provisional — promoted by `/pv-finalize` after validation.

### Scope
#### In
- REQ-01–REQ-55 and AC-01–AC-46 of the specification, delivered as the 26 leaves of
  `plan.md` in eight composites.
- Offline `tests/golden-runs.py`, the test double, the five reference histories and the
  five reviewed expected results with `origin: synthetic-reference`.
- `docs/GOLDEN-RUNS.md` and index rows; source-guard re-pins.
#### Out
- Any paid or live model run, any live expected result, CI files, `scripts/sync.sh` or
  `scripts/validate-contracts.sh` registration, rule or workflow changes, run-log emission
  changes (Q-05), parallel children (REQ-55 rejects `parallel` ≠ 1), multi-repository runs,
  a sandbox implementation (Q-03).

### Rejected
→ archived to state-archive.md

### Off-limits
- `scripts/validate-contracts.sh`, `scripts/sync.sh`, every file under `rules/` and
  `workflows/`, any `.github/` file.
- Any real `claude` invocation or paid run; installing anything at run time.
- Planning identifiers (subtask ids, spec numbers, `.ai/` paths, REQ/AC ids) in product code,
  comments, test names or documentation.
- Writing under `tests/expected/` except through `accept-expected`.
- Deleting, skipping or weakening tests frozen by an earlier leaf.

### Invariants
- Only the Python standard library, `git` and an already installed `pytest` are used; every
  command runs as `python3 -I`.
- No adapter is invoked outside `golden-eval.py run` with an approved runnable manifest.
- Every JSON document is written canonically (sorted keys, UTF-8, strict parsing).
- Expected results change only through `check --update` and `accept-expected`.
- Each leaf leaves `bash scripts/validate-contracts.sh` and the source-guard suites passing.
- The suite never needs network access, credentials or a model.

### Acceptance Criteria
- `python3 -I tests/golden-runs.py` with `pytest` importable passes every test, and every
  specification criterion AC-01–AC-46 has at least one named test in it.
- Without `pytest`, the suite runs every check that does not need it, prints one diagnostic
  naming `pytest` and the provisioning command, and exits 3.
- `check` on each of the five catalog pairs exits 0 against the committed expected results.
- `validate-manifest` on `tests/golden/manifest-template.json` reports `valid: true,
  runnable: false`, and `run` with it exits 4 with an empty double ledger.
- `bash scripts/validate-contracts.sh` passes at the stack tip with no change to its own file.

### Autonomous Decision

| Variant | Simplicity | Reversibility | Codebase fit | Testability | Blast radius | Total |
|---|---|---|---|---|---|---|
| 1 Stage modules + CLI | 3 | 4 | 5 | 5 | 4 | 21 |
| 2 Package + pipeline object | 2 | 3 | 2 | 4 | 4 | 15 |
| 3 Single script | 4 | 2 | 3 | 2 | 3 | 14 |

Anti-overengineering check: Variant 1 introduces no abstraction absent from the codebase
(flat `scripts/*_*.py` modules with a CLI exist, e.g. `scripts/usage_telemetry_outcomes.py`,
`scripts/repo-set.py`); no penalty. Variant 2's package and pipeline object would address a
hypothetical typing need, so its Simplicity is already the lowest. Winner: Variant 1 (21).
Escalation threshold not reached: no external contract, secret or service is involved.

## Subtask Progress

[composite] T-01 | Golden case catalog and reference builds | rollup: done | integration-validation: complete
  children: T-01a, T-01b
  blocker: none
  notes: Type 2 — 2 independently testable components with 2 criteria clusters (plan.md → ## Decomposition Decisions)
         Integration validation passed. All five references passed open and hidden tests. The Git root commits matched the seed files and modes, and all four case digests stayed unchanged. The standalone suite passed with pytest and exited 3 with one provisioning diagnostic without it.

T-01a | Golden case fixtures and catalog loader | atomic-tests: green | atomic-execution: complete | atomic-validation: complete
  last_action: Independently reviewed — offline catalog and all repair regressions verified
  target_files: tests/golden-runs.py, tests/fixtures/validator-runtime/source_guard.py, tests/fixtures/validator-runtime/source_guard_exceptions.json, scripts/golden_cases.py, tests/golden/cases/bugfix/case.json, tests/golden/cases/bugfix/hidden/defects.json, tests/golden/cases/bugfix/hidden/tests/test_page_boundaries.py, tests/golden/cases/bugfix/project/.ai/README.md, tests/golden/cases/bugfix/project/.ai/adr/index.md, tests/golden/cases/bugfix/project/.ai/context/runbook.md, tests/golden/cases/bugfix/project/.ai/gitignore, tests/golden/cases/bugfix/project/.ai/memory/architecture.md, tests/golden/cases/bugfix/project/.ai/memory/state.md, tests/golden/cases/bugfix/project/.ai/principles/architecture.md, tests/golden/cases/bugfix/project/.ai/principles/coding.md, tests/golden/cases/bugfix/project/.ai/principles/domain.md, tests/golden/cases/bugfix/project/.gitignore, tests/golden/cases/bugfix/project/CLAUDE.md, tests/golden/cases/bugfix/project/docs/defect-total-pages.md, tests/golden/cases/bugfix/project/pyproject.toml, tests/golden/cases/bugfix/project/src/pager/__init__.py, tests/golden/cases/bugfix/project/tests/test_pager.py, tests/golden/cases/composite/case.json, tests/golden/cases/composite/hidden/defects.json, tests/golden/cases/composite/hidden/tests/test_amounts.py, tests/golden/cases/composite/project/.ai/README.md, tests/golden/cases/composite/project/.ai/adr/index.md, tests/golden/cases/composite/project/.ai/context/runbook.md, tests/golden/cases/composite/project/.ai/gitignore, tests/golden/cases/composite/project/.ai/memory/architecture.md, tests/golden/cases/composite/project/.ai/memory/state.md, tests/golden/cases/composite/project/.ai/principles/architecture.md, tests/golden/cases/composite/project/.ai/principles/coding.md, tests/golden/cases/composite/project/.ai/principles/domain.md, tests/golden/cases/composite/project/.gitignore, tests/golden/cases/composite/project/CLAUDE.md, tests/golden/cases/composite/project/docs/money-amounts.md, tests/golden/cases/composite/project/pyproject.toml, tests/golden/cases/composite/project/src/money/__init__.py, tests/golden/cases/composite/project/src/money/format.py, tests/golden/cases/composite/project/src/money/parse.py, tests/golden/cases/composite/project/tests/test_format.py, tests/golden/cases/composite/project/tests/test_parse.py, tests/golden/cases/flat/case.json, tests/golden/cases/flat/hidden/defects.json, tests/golden/cases/flat/hidden/tests/test_word_statistics.py, tests/golden/cases/flat/project/.ai/README.md, tests/golden/cases/flat/project/.ai/adr/index.md, tests/golden/cases/flat/project/.ai/context/runbook.md, tests/golden/cases/flat/project/.ai/gitignore, tests/golden/cases/flat/project/.ai/memory/architecture.md, tests/golden/cases/flat/project/.ai/memory/state.md, tests/golden/cases/flat/project/.ai/principles/architecture.md, tests/golden/cases/flat/project/.ai/principles/coding.md, tests/golden/cases/flat/project/.ai/principles/domain.md, tests/golden/cases/flat/project/.gitignore, tests/golden/cases/flat/project/CLAUDE.md, tests/golden/cases/flat/project/docs/word-statistics.md, tests/golden/cases/flat/project/pyproject.toml, tests/golden/cases/flat/project/src/textstats/__init__.py, tests/golden/cases/flat/project/src/textstats/counts.py, tests/golden/cases/flat/project/src/textstats/tokenize.py, tests/golden/cases/flat/project/src/textstats/top.py, tests/golden/cases/flat/project/tests/test_counts.py, tests/golden/cases/flat/project/tests/test_tokenize.py, tests/golden/cases/flat/project/tests/test_top.py, tests/golden/cases/quick/case.json, tests/golden/cases/quick/hidden/defects.json, tests/golden/cases/quick/hidden/tests/test_slug_length.py, tests/golden/cases/quick/project/.ai/README.md, tests/golden/cases/quick/project/.ai/adr/index.md, tests/golden/cases/quick/project/.ai/context/runbook.md, tests/golden/cases/quick/project/.ai/gitignore, tests/golden/cases/quick/project/.ai/memory/architecture.md, tests/golden/cases/quick/project/.ai/memory/state.md, tests/golden/cases/quick/project/.ai/principles/architecture.md, tests/golden/cases/quick/project/.ai/principles/coding.md, tests/golden/cases/quick/project/.ai/principles/domain.md, tests/golden/cases/quick/project/.gitignore, tests/golden/cases/quick/project/CLAUDE.md, tests/golden/cases/quick/project/docs/slug-length.md, tests/golden/cases/quick/project/pyproject.toml, tests/golden/cases/quick/project/src/slug/__init__.py, tests/golden/cases/quick/project/tests/test_slug.py
  blocker: none
  notes: tdd: unit — 15 tests, AC coverage 7/7, plus separately invoked source guard smoke
         tdd: red digest — AC-25 → test_suite_runs_other_checks_and_exits_three_without_pytest; Catalog shape → test_catalog_matches_case_and_workflow_contracts, test_case_loader_rejects_unknown_versions_and_malformed_fields; Seed self-containment → test_seeds_declare_unreleased_packages_and_numbered_criteria, test_seed_and_hidden_tests_only_import_offline_dependencies, test_seed_open_tests_pass_before_any_workflow_edits, test_materialized_seed_preserves_digest_and_ignores_local_context; Defect mapping → test_defect_catalog_maps_each_hidden_test_once, test_defect_loader_rejects_unmapped_and_multiply_mapped_tests; Parallel validation → test_case_loader_rejects_unsupported_parallel_values_with_case_and_workflow; Tree digest → test_tree_digest_is_path_independent_and_skips_only_git_and_bytecode_directories, test_tree_digest_refuses_external_broken_and_directory_links, test_case_and_seed_digests_cover_distinct_trees; Guard maintenance → test_nested_validator_source_guard; Strict JSON edge cases → test_strict_json_rejects_duplicates_nonfinite_and_non_integer_numbers, test_canonical_json_sorts_keys_and_encodes_compact_utf8
         Observed 15 failing methods with 30 assertion failures including subtests and no errors; suite SHA-256 29b4d77053ab98957b1db64ad419533800e65e7c7a217e5c7703e61381d3c9ab.
         Verification: 15 golden tests passed. The standalone suite without pytest exited 3, with 13 passing checks and two gated checks. The source guard, 42 companion tests, and 23 inventory oracle tests passed. The full contract validator reported 739 passed, 0 failed and two skipped. Bash syntax checks passed.
         Independent validation: verified frozen RED evidence, 15 golden tests, the source guard and its companion suites, and full contracts. Review found a standard-library test gated by pytest, unmapped class test methods accepted, and Git refusing symlinked ignore files in seed checkouts.
         tdd: red digest — Standard-library checks run without pytest → test_stdlib_suite_check_is_run_by_an_interpreter_without_pytest; Class-qualified hidden tests map to one defect → test_hidden_class_test_must_have_one_defect_mapping; Seed ignore rules apply after preserving symlinks → test_seed_context_is_ignored_in_a_symlink_preserving_copy
         Observed 11 assertion failures across the three review tests, with no errors; suite SHA-256 05f9d93c66a881c7f896bba04d0132416b136f50791107e701c0a8afa8ab8c2b.
         tdd: test amended — test_suite_runs_other_checks_and_exits_three_without_pytest — run this standard-library check with or without pytest, selecting the nested checks explicitly to prevent recursion. All existing assertions were retained.
         Repair verification: 18 golden tests passed. Without pytest, 17 checks passed and one pytest-dependent check was gated; one diagnostic and exit 3. Source guard, 42 companion tests, and 23 inventory oracle tests passed. Exact-tree contract rerun pending.
         Independent recheck verified both pytest modes, regular Git ignore files in all four seeds, the three repair tests, and unchanged original assertions. Actual pytest collects methods on unittest.TestCase subclasses even when the class name lacks the Test prefix. The static defect loader must recognize that case.
         tdd: red digest — unittest direct, aliased, and locally inherited hidden methods require class-qualified defect mappings → test_hidden_unittest_cases_require_class_qualified_defect_mappings
         Actual pytest collected all four expected IDs in the fixture. The loader silently accepted their absence and refused the complete mapping. The observed RED test had two assertion failures and no errors; suite SHA-256 f790d105249cddc173ed67084c6c82a3b276e9c1d4e112c1c9ea786f87a452f6.
         Unittest regression now passes alongside the prior frozen set. The suite passed 19 tests with pytest; without pytest, 18 tests passed, one pytest-dependent test was gated, and the process printed one diagnostic and exited 3. The exact source validator is running.
         Independent validation passed on 8101b60, including an actual pytest collection comparison for five direct, aliased and inherited unittest nodes. The loader accepted the complete map and rejected each individually omitted test. The full contract run passed 739 with 0 failures and two optional skips.
         Do Later: compare actual collected hidden test identifiers with the static defect mapping in the evaluator when supporting dynamically generated test nodes.
  branch: feat/golden-case-catalog
  base_branch: main
  base_commit: 0128f5fc250c42ca7e8c96f9cc743eace6a4c9ef
  commits: e5a3cf2e8b59bd78bd4b3db89e339c63325d7683 test(golden-runs): cover the offline case catalog, 1add1bd4a960d2f228ee1ef1b7cbeba785216fe8 feat(golden-runs): add the offline case catalog, ffe1746934ad8343c3f1db2d3b6873faab361c9f test(golden-runs): cover dependency and seed behavior, 53abbad8e1da4a646e61d8a9bc16c8b3a2c00108 fix(golden-runs): honor offline checks and seed rules, 7c66c0fe7c646f7061ab5372e8168de666b959f1 test(golden-runs): cover hidden unittest methods, 8101b603953f231c40806e791dfbc83e8c6249b7 fix(golden-runs): recognize hidden unittest test cases
  pr: #171 draft

T-01b | Deterministic reference builder and reference histories | atomic-tests: green | atomic-execution: complete | atomic-validation: complete
  last_action: Independently reviewed — deterministic reference builds and repaired workflow artifacts verified
  target_files: scripts/golden-eval.py, scripts/golden_cases.py, tests/fixtures/validator-runtime/source_guard.py, tests/fixtures/validator-runtime/source_guard_exceptions.json, tests/golden-runs.py, tests/golden/cases/bugfix/reference/bugfix/history.json, tests/golden/cases/bugfix/reference/bugfix/overlay/.ai/tasks/completed/fix-01-total-pages/state.md, tests/golden/cases/bugfix/reference/bugfix/overlay/.ai/tasks/todo/fix-01-total-pages/state.md, tests/golden/cases/bugfix/reference/bugfix/overlay/src/pager/__init__.py, tests/golden/cases/bugfix/reference/bugfix/overlay/tests/test_pager.py, tests/golden/cases/composite/case.json, tests/golden/cases/composite/project/.ai/specs/01-money-amounts.md, tests/golden/cases/composite/project/docs/money-amounts.md, tests/golden/cases/composite/reference/spec-run/history.json, tests/golden/cases/composite/reference/spec-run/overlay/.ai/specs/01-money-amounts.md, tests/golden/cases/composite/reference/spec-run/overlay/.ai/tasks/todo/task-01-money-amounts/T-01-parse-and-format-amounts/description.md, tests/golden/cases/composite/reference/spec-run/overlay/.ai/tasks/todo/task-01-money-amounts/T-01a-parse-amounts/description.md, tests/golden/cases/composite/reference/spec-run/overlay/.ai/tasks/todo/task-01-money-amounts/T-01b-format-amounts/description.md, tests/golden/cases/composite/reference/spec-run/overlay/.ai/tasks/todo/task-01-money-amounts/plan.md, tests/golden/cases/composite/reference/spec-run/overlay/.ai/tasks/todo/task-01-money-amounts/state.md, tests/golden/cases/composite/reference/spec-run/overlay/src/money/format.py, tests/golden/cases/composite/reference/spec-run/overlay/src/money/parse.py, tests/golden/cases/composite/reference/spec-run/overlay/tests/test_format.py, tests/golden/cases/composite/reference/spec-run/overlay/tests/test_parse.py, tests/golden/cases/composite/reference/spec-run/overlay/tests/test_round_trip.py, tests/golden/cases/flat/case.json, tests/golden/cases/flat/project/.ai/specs/01-word-statistics.md, tests/golden/cases/flat/project/docs/word-statistics.md, tests/golden/cases/flat/reference/pipeline/history.json, tests/golden/cases/flat/reference/pipeline/overlay/.ai/specs/01-word-statistics.md, tests/golden/cases/flat/reference/pipeline/overlay/.ai/tasks/todo/task-01-word-statistics/T-01-tokenize-words/description.md, tests/golden/cases/flat/reference/pipeline/overlay/.ai/tasks/todo/task-01-word-statistics/T-02-count-words/description.md, tests/golden/cases/flat/reference/pipeline/overlay/.ai/tasks/todo/task-01-word-statistics/T-03-rank-words/description.md, tests/golden/cases/flat/reference/pipeline/overlay/.ai/tasks/todo/task-01-word-statistics/plan.md, tests/golden/cases/flat/reference/pipeline/overlay/.ai/tasks/todo/task-01-word-statistics/state.md, tests/golden/cases/flat/reference/pipeline/overlay/src/textstats/counts.py, tests/golden/cases/flat/reference/pipeline/overlay/src/textstats/tokenize.py, tests/golden/cases/flat/reference/pipeline/overlay/src/textstats/top.py, tests/golden/cases/flat/reference/pipeline/overlay/tests/test_counts.py, tests/golden/cases/flat/reference/pipeline/overlay/tests/test_tokenize.py, tests/golden/cases/flat/reference/pipeline/overlay/tests/test_top.py, tests/golden/cases/flat/reference/spec-run/history.json, tests/golden/cases/flat/reference/spec-run/overlay/.ai/specs/01-word-statistics.md, tests/golden/cases/flat/reference/spec-run/overlay/.ai/tasks/todo/task-01-word-statistics/T-01-tokenize-words/description.md, tests/golden/cases/flat/reference/spec-run/overlay/.ai/tasks/todo/task-01-word-statistics/T-02-count-words/description.md, tests/golden/cases/flat/reference/spec-run/overlay/.ai/tasks/todo/task-01-word-statistics/T-03-rank-words/description.md, tests/golden/cases/flat/reference/spec-run/overlay/.ai/tasks/todo/task-01-word-statistics/plan.md, tests/golden/cases/flat/reference/spec-run/overlay/.ai/tasks/todo/task-01-word-statistics/state.md, tests/golden/cases/flat/reference/spec-run/overlay/src/textstats/counts.py, tests/golden/cases/flat/reference/spec-run/overlay/src/textstats/tokenize.py, tests/golden/cases/flat/reference/spec-run/overlay/src/textstats/top.py, tests/golden/cases/flat/reference/spec-run/overlay/tests/test_counts.py, tests/golden/cases/flat/reference/spec-run/overlay/tests/test_tokenize.py, tests/golden/cases/flat/reference/spec-run/overlay/tests/test_top.py, tests/golden/cases/quick/case.json, tests/golden/cases/quick/project/.ai/specs/01-slug-length.md, tests/golden/cases/quick/project/docs/slug-length.md, tests/golden/cases/quick/reference/pipeline/history.json, tests/golden/cases/quick/reference/pipeline/overlay/.ai/specs/01-slug-length.md, tests/golden/cases/quick/reference/pipeline/overlay/.ai/tasks/todo/task-01-limit-slug-length/state.md, tests/golden/cases/quick/reference/pipeline/overlay/.ai/tasks/todo/task-01-slug-length/state.md, tests/golden/cases/quick/reference/pipeline/overlay/src/slug/__init__.py, tests/golden/cases/quick/reference/pipeline/overlay/tests/test_slug.py
  blocker: none
  notes: tdd: unit — 9 tests, with Git and log integration checks and the source-guard smoke check
         tdd: red digest — Hostile Git isolation, seed, deterministic refs and trees → test_hostile_git_config_and_date_base_preserve_reference_trees; Deterministic run log and no remotes → test_catalog_run_logs_preserve_order_and_step_values; Pass the five reference pairs' open and hidden checks → test_catalog_reference_workspaces_pass_all_open_and_hidden_tests; Committed helper home → test_helper_home_matches_the_committed_source_tree; Invalid parallel settings create no output → test_invalid_parallel_does_not_create_output; Minimum interpreter and one JSON object → test_dispatch_requires_python_311_and_emits_one_json_object; History, merges, substitutions and modes → test_history_resolves_merge_ids_and_keeps_executable_modes; Canonical state and dependency ordering → test_catalog_artifacts_record_workflow_completion; Source guard re-pin → test_reference_sources_satisfy_nested_validator_guard
         Observed 24 expected assertion failures over nine methods, with no errors or skips; all 19 existing tests passed. Test file SHA-256 a4d5c19f64a9bd0f202cbf68964c6bf7b6017a72a507b2cfe81cf610f0ba1a58.
         tdd: test amended — test_hostile_git_config_and_date_base_preserve_reference_trees and test_history_resolves_merge_ids_and_keeps_executable_modes — Git 2.53 emits equivalent UTC Z and +00:00 representations; normalize both to aware ISO datetimes without changing the expected instants or identity assertions.
         Scoped verification: 28 tests passed with pytest. Without pytest, 26 passed, two dependency-bound checks were gated, one diagnostic was emitted, and the process exited 3. Five open/hidden fixture pairs passed and seed replay confirmed expected failures against the unfinished seed.
         Contract check found canonical UTC millisecond history/CLI timestamps were rejected. Preserve current whole-second/offset input compatibility and add the canonical date form in a separate test-first repair. Git commit dates are stored in whole seconds.
         tdd: red digest — Catalog histories use canonical UTC millisecond date strings → test_catalog_history_dates_use_utc_millisecond_timestamps; Accept millisecond history and CLI dates while preserving deterministic Git seconds and unchanged trees → test_reference_accepts_millisecond_dates_from_history_and_cli
         Observed seven expected assertions over two methods with no errors or skips; suite SHA-256 4feeaec6791319919c34ef717165de2d07dd4484cdd57a053408f194d0063d8d.
         Scoped repair verification: 30 tests passed with pytest. Without pytest, 28 passed, two dependent tests were gated, one diagnostic was printed, and exit 3 observed. Direct source guard, companion suites, and 23-test oracle passed. Canonical validation rerun pending. Milliseconds are parsed and normalized to UTC, with standard Git dates stored to whole seconds.
         Independent check replayed both RED checkpoints and verified all existing GREEN evidence, including the five open and hidden suites and actual RED in the five reference test commits. It found two missing guarantees: the shipped history JSON was pretty-printed, and an output path under a case changed its digest. Both require test-first repairs before composite closure.
         tdd: red digest — Canonical history JSON bytes → test_catalog_histories_are_canonical_json_bytes; Discovery can resolve every case spec → test_case_workflow_prompts_resolve_discovery_specs; Output must leave the selected case, other cases and catalog intact → test_reference_output_cannot_mutate_the_selected_case, test_reference_output_cannot_mutate_a_different_case_or_the_catalog; Applicable workflow artifacts are complete → test_reference_artifacts_follow_applicable_workflow_contracts
         Observed 46 expected assertion failures over five methods with no errors or skips. Full workflow finalization requires Test Plan, canonical plan structure, Spec Sync, and Code Review layout. Standalone bugfix uses its own completion path and TDD targets. Real runner prompts must resolve specs inside the canonical seed .ai/specs directory. Test file SHA-256 91c6b4f1cc2b21f9163d3c2602414e4d673ef13f1b20b4b8975db2b6e849b871.
         Repair verification: 35 golden tests passed with pytest. Without pytest, 33 passed, two dependency checks were gated, one diagnostic was printed, and exit 3 was observed. Direct guard, companion suites, inventory oracle and the three full task artifact validations passed. The exact-tree full check is running.
         The preceding contract invocations overlapped later test edits and therefore failed the stale inventory guard and oracle. Those stale runs are excluded from the candidate verdict.
         Exact contract verification on 8960183 passed 739 checks with 0 failures and two optional private hygiene skips. Independent replay reproduced all 46 repair RED assertions and verified that the GREEN commit preserved those test bytes. All five disjoint builds passed open and hidden tests and kept the four catalog case digests unchanged.
  branch: feat/golden-reference-builder
  base_branch: feat/golden-case-catalog
  base_commit: df16ef143314b756a93f2d6cd48e2df21563d0dc
  commits: 4292d13a1910b57aa00325dda037e008733246a5 test(golden-runs): cover deterministic reference builds, cd39c7a866956bc31e75d2e08faa4e5f5de4f26d feat(golden-runs): build deterministic reference histories, 8b5bca89234dfc49c8ce9fc279cb9cde2b400dcd test(golden-runs): cover millisecond reference timestamps, fd86515bd88301693abbce8a372df80caaa6e1cb fix(golden-runs): accept canonical reference timestamps, 81215344ffcfd3cc85b5b8d796b23b3b64f4a6e2 test(golden-runs): cover reference artifacts and output safety, 89601830ee1bd8ac724701e38127807891a24392 fix(golden-runs): preserve case files and workflow records
  pr: #172 draft

[composite] T-02 | Offline semantic check and golden comparison | rollup: done | integration-validation: complete
  children: T-02a, T-02b, T-02c, T-02d, T-02e
  blocker: none
  notes: Type 2 — 5 independently testable components with 5 criteria clusters (plan.md → ## Decomposition Decisions)
         integration validation passed — Exact product 69851b810e7e8feb5e86d003a8abdfc12b51396d. All five catalog pairs exited 0 with independently accepted outcomes, passing comparisons, and byte-identical canonical facts and projections on repeat. The launch audit observed published assertions backed by seed replay before final hidden tests. All in-scope negative cases yielded their required results, including a rejected hidden-only failure with a matching projection. The five reviewed projection and review pairs were unchanged, and the adapter ledger stayed empty. The offline suite passed 111 tests with pytest. Without it, 67 passed and 44 were gated, with one diagnostic and exit 3. The full contract validator passed 739, failed none, and skipped two optional hygiene checks. Log SHA-256 870e534de01574b4b097cedd7e0fdc04bdbab22a844fbe6144e3e098dbe2fa2b.

T-02a | Capture and fact extraction | atomic-tests: green | atomic-execution: complete | atomic-validation: complete
  last_action: Independently reviewed — capture, deterministic facts, and offline evidence verified
  target_files: scripts/golden-eval.py, scripts/golden_capture.py, scripts/golden_cases.py, scripts/golden_semantics.py, tests/fixtures/validator-runtime/source_guard.py, tests/fixtures/validator-runtime/source_guard_exceptions.json, tests/golden-runs.py
  blocker: none
  notes: tdd: integration — 11 tests covering capture, extraction, deterministic facts, and dependency behavior, with existing source-guard smoke during verification
         tdd: red digest — Capture and facts layout → test_check_captures_and_extracts_every_catalog_reference, test_check_prints_default_output_and_records_an_absent_log_store, test_check_records_failed_open_tests_as_facts; Seed comparison → test_check_rejects_a_seed_commit_that_differs_from_the_case; Extraction failures name their source → test_check_reports_invalid_and_ambiguous_task_sources; TDD digest names and applicable source → test_check_extracts_only_digest_test_names_across_notes_entries, test_check_reports_duplicate_digest_definitions_at_head; Branch model variants → test_check_reads_explicit_legacy_and_absent_branch_models; Canonical facts determinism → test_check_writes_byte_identical_canonical_facts; Parallel rejection before output → test_check_rejects_parallel_case_before_writing_output; Missing pytest preserves independent facts → test_check_reports_missing_pytest_after_collecting_available_facts
         Observed 21 assertion failures across 11 methods and no errors; all existing 35 test bodies unchanged. Test file SHA-256 e53823de37f12ca369ba7c7a217d8121da72c84cb51b3f144be57cacd26841b7.
         Scope clarification: resolve digest test names against captured Git HEAD for workflows declaring commits and against final captured files for non-committing workflows, where final test edits are deliberately uncommitted.
         Scoped verification: 46 golden tests passed with pytest. Without pytest, 35 passed and 11 were gated, one provisioning diagnostic was emitted, and exit 3 was observed. Direct source guard, 25 regressions, five external-source checks and 23 inventory-oracle checks passed. The exact full validator is running.
         Disposable probes verified original workspace and case paths remain unchanged, protected output roots are refused, extra tracked local context in the seed is rejected, Git worktree pointers are refused for incomplete captures, malformed logs name their source, and explicit venv interpreters keep declared python3 open-test argv working with a host-only PATH.
         Independent review verified the frozen test bytes and source-guard classification. It found that the suite gated independent checks, wrong observed flow lost the facts needed to reject it, a malformed completed Contract Check could appear empty, changed paths omitted cache files, open tests inherited caller settings and HOME, duplicate Issue List IDs inflated counts, and corrupt run-log encoding did not identify its source file.
         Seed comparison remains exact: all tracked files in the captured seed commit are compared against the expected project files outside .ai. Observed readiness cannot rely on extra tracked local context.
         tdd: red digest — Dependency-independent capture checks run without pytest → test_review_dependency_independent_capture_checks_run_without_pytest; Preserve mismatch facts and require matching-flow records → test_review_flow_mismatches_preserve_facts_and_matching_flows_require_records; Refuse malformed completed contract → test_review_complete_validation_rejects_a_renamed_contract_table; Keep bytecode changes in raw facts without changing tree digests → test_review_bytecode_cache_path_is_changed_without_affecting_tree_digest; Isolate HOME and open-test environment → test_review_open_tests_use_private_home_and_an_allowlisted_environment; Reject ambiguous issue numbers → test_review_duplicate_issue_numbers_are_ambiguous_within_or_across_lists; Identify the unreadable log source → test_review_invalid_utf8_run_log_names_the_exact_jsonl_file
         Observed 18 expected assertion failures over seven methods without errors. The two controls for malformed matching-flow records already behaved correctly. All 46 earlier methods remained unchanged. Test file SHA-256 d7df7ba54156ca22dd67b85c86acd80f6f6698af0fe147c3574a3af93daf0c49.
         tdd: test amended — test_check_captures_and_extracts_every_catalog_reference — Preserve every pytest-backed open-test assertion when available and verify skipped-command evidence plus all original capture/extract assertions without pytest.
         tdd: test amended — test_check_rejects_a_seed_commit_that_differs_from_the_case — Run dependency-independent capture and extraction without pytest, require exit 3 where appropriate, and retain the original evidence assertions.
         tdd: test amended — test_check_reports_invalid_and_ambiguous_task_sources — Run dependency-independent capture and extraction without pytest, require exit 3 where appropriate, and retain the original evidence assertions.
         tdd: test amended — test_check_extracts_only_digest_test_names_across_notes_entries — Run dependency-independent capture and extraction without pytest, require exit 3 where appropriate, and retain the original evidence assertions.
         tdd: test amended — test_check_reports_duplicate_digest_definitions_at_head — Run dependency-independent capture and extraction without pytest, require exit 3 where appropriate, and retain the original evidence assertions.
         tdd: test amended — test_check_reads_explicit_legacy_and_absent_branch_models — Run dependency-independent capture and extraction without pytest, require exit 3 where appropriate, and retain the original evidence assertions.
         tdd: test amended — test_check_writes_byte_identical_canonical_facts — Run dependency-independent capture and extraction without pytest, require exit 3 where appropriate, and retain the original evidence assertions.
         tdd: test amended — test_check_prints_default_output_and_records_an_absent_log_store — Run dependency-independent capture and extraction without pytest, require exit 3 where appropriate, and retain the original evidence assertions.
         Exact scoped verification: 53 tests passed with pytest. Without pytest, 49 passed and four dependent tests were gated, one diagnostic printed, and exit 3 observed. Direct guard, 25 regressions, five external-source checks, and 23 inventory-oracle checks passed. The previous obsolete validator was cancelled, and the final exact-source validator is running.
         tdd: red digest — Require the selected bugfix workflow's canonical kind marker → test_review_bugfix_requires_its_kind_marker
         Observed two assertion failures in the new test, including an absent kind and a malformed kind. Prior 53 methods stayed unchanged. Test file SHA-256 56921f6215b1f98b4e99afb686e70e29f1a7cb95e8ece3d03ae79fc98718683c. The obsolete validator was cancelled before the final exact rerun.
         The selected bugfix entry requires its canonical kind marker. Canonical bugfix and wrong-tier gate-stop evidence remain valid, and ordinary workflows keep nullable kind. A custom alias with entry bugfix also rejects a missing marker.
         Final scoped verification passed 54 tests with pytest. Without pytest, 50 passed and four true dependency checks were skipped, one diagnostic was printed, and exit 3 was observed. Direct source guard, 25 regressions, five external checks and the 23-test inventory oracle passed. Exact full validation is running.
         Exact full contract validation on 9b6baa4 passed 739 checks with zero failures and two optional private hygiene skips. Independent review confirmed all repaired evidence and preserved all frozen acceptance assertions. No improvement proposals were raised.
  branch: feat/golden-run-capture
  base_branch: feat/golden-reference-builder
  base_commit: 0c47278020010329ba7e55d30c685997a1816fc3
  commits: 70c959235303361eb863a5a9463ce4a3c8b5db9b test(golden-runs): cover capture and fact extraction, 5d4addeabc7e739dffbc2c85acae2aa095d02577 feat(golden-runs): capture workspaces and extract facts, 112c2d5e321e4a32069047c8a7d0e1c0d9032d83 test(golden-runs): cover capture review findings, fb9701f71b3c29fa483e33a62d75b7ddf1d87908 fix(golden-runs): preserve capture evidence and isolate tests, 42e66ef10be80fbc82c765630c3d1f468b3d393d test(golden-runs): require the bugfix state marker, 9b6baa4b625badec8e2dab59def4f93250272bb4 fix(golden-runs): validate captured bugfix state markers
  pr: #173 draft

T-02b | Semantic projection normalization | atomic-tests: green | atomic-execution: complete | atomic-validation: complete
  last_action: Independently reviewed — canonical semantic projection and compatibility verified
  target_files: scripts/golden-eval.py, scripts/golden_normalize.py, tests/golden-runs.py, tests/fixtures/validator-runtime/source_guard.py, tests/fixtures/validator-runtime/source_guard_exceptions.json
  blocker: none
  notes: tdd: unit — 7 tests including integration over built references and the separate source guard smoke
         tdd: red digest — Stable projection across dates and locations → test_projection_is_byte_identical_across_dates_and_locations; Unique commit and branch aliases → test_projection_preserves_unique_aliases_for_each_reference, test_projection_resolves_only_unique_hex_commit_ids_with_seven_or_more_digits; Absolute source-root path normalization → test_projection_normalizes_absolute_leaf_paths_with_the_original_workspace_root, test_projection_reduces_synthetic_facts_to_ordered_semantic_values; Exact ordered fields without free text → test_projection_has_the_reference_field_set_without_free_text, test_projection_reduces_synthetic_facts_to_ordered_semantic_values; Malformed facts produce a normalization error → test_check_reports_normalization_error_for_conflicting_criterion_facts
         Observed 15 expected failures across seven methods and zero errors. The host run observed two expected unit failures and five genuine pytest-dependent skips. All 54 earlier tests were preserved. Test file SHA-256 56d07cd9029d7fae4e964f6ff5e12c3c66b5b52c2fdd6f51b0d07fd86fee5e17.
         Scoped verification: 61 golden tests passed with pytest. Without pytest, 52 passed and nine dependency-bound tests were gated, one provisioning diagnostic printed, and exit 3 observed. Exact source guard, companion suites and 23 inventory-oracle checks passed. All frozen test bytes remained unchanged.
         A direct missing-pytest check retained capture and facts, recorded a null open-test exit code, skipped the projection with reason pytest-unavailable, and exited 3 without producing a projection file. Exact isolated full validation is running.
         Independent review reproduced the expected RED failures and verified test hashes, scope, and the guard re-pin. It found that a symlinked workspace root causes physically internal paths to be labeled external, and invalid quick levels, run-end outcomes, or composite member identifiers can bypass the free-text boundary. Separate test-first fixes are pending.
         tdd: red digest — Physical and symlink roots yield identical paths → test_projection_treats_physical_and_symlink_workspace_paths_equivalently; Invalid quick level becomes a normalize diagnostic → test_check_reports_normalization_error_for_an_invalid_quick_test_level; Invalid machine-value fields do not enter the projection → test_projection_rejects_invalid_closed_fact_values
         Observed nine expected assertion failures over three methods with no errors. Without pytest, unit subtests reproduced five failures and two dependent CLI scenarios were gated. All 61 earlier methods stayed unchanged. Test file SHA-256 936b95ddda489157feeec8ceee925101ff938395e4c6d933a9cc4afddf37d84b.
         Exact scoped verification: 64 tests passed with pytest. Without pytest, 53 passed and 11 dependency-bound tests were gated, one diagnostic printed, and exit 3 observed. The exact guard and its companion/oracle runs passed. No frozen test bytes changed.
         The corrected CLI resolves physical and aliased workspace roots to the same internal paths while keeping external basenames. Closed projection values now validate supplied evidence and preserve intentionally missing optional values. The obsolete validator was cancelled and the exact isolated validator is running.
         Independent recheck confirmed that the earlier repair handles aliased workspace roots and malformed closed values. The logger accepts nonempty stop step names unchanged, so treating the names as a closed grammar broke valid logs. Full-path resolution also replaced a recorded internal file symlink name with its target. The next repair retains logger spelling and compares workspace roots without rewriting their internal relative path.
         tdd: red digest — Internal file symlink paths keep their workspace-relative spelling → test_projection_preserves_internal_file_symlink_paths; Valid recorded step names pass through unchanged while notes are omitted → test_projection_preserves_logged_stop_names_and_omits_notes
         Observed four expected failures over two methods without errors. All 64 earlier test methods stayed unchanged. Test file SHA-256 2a30f241661b210306e42de4473dd7305a66a351ce21eb814e674aab66a27117. The obsolete validator was stopped and its log preserved.
         tdd: test amended — test_projection_rejects_invalid_closed_fact_values — Replace the two noncontract step-name grammar fixtures with an empty string and a JSON integer. The logger rejects empty names, stores nonempty strings verbatim, and the test keeps the same ValueError and diagnostic assertions.
         Final scoped verification passed 66 tests with pytest. Without pytest, 53 passed and 13 dependency-bound tests were gated, one diagnostic printed, and exit 3 observed. Exact source guard, companion suites and 23 inventory oracle tests passed. Final isolated contracts are running.
         Exact full contract validation on a278b92 passed 739 checks with zero failures and two optional private hygiene skips. The validator's recorded exit was 0 and all five source fingerprints matched. Its enclosing tool wrapper subsequently returned 1. Independent review confirmed normalization, prior evidence, and the two genuine test-fixture amendments. No proposals were raised.
  branch: feat/golden-semantic-projection
  base_branch: feat/golden-run-capture
  base_commit: 17d720789d19000e82ed4e484e1ace8284fdedcd
  commits: 3d31b4cc063199cbd6ffe4f5957c362aef4e619c test(golden-runs): cover semantic projection normalization, 252b24011c1f5f791b51a90968357522d9b92ebf feat(golden-runs): normalize semantic projections, 221c75a56aa60d9b552f6d6bee73005222400dd5 test(golden-runs): cover workspace aliases and projection values, 8f8fe86ca31ee13296ea18f281a3b4908b24833c fix(golden-runs): canonicalize workspace aliases and values, 45e0498556ac2e76b74242fe55d40c72c500c6a3 test(golden-runs): preserve recorded step and symlink names, a278b9293b01acbebb54627749b867fe8564cb3b fix(golden-runs): preserve projection input spelling
  pr: #174 draft

T-02c | Hidden checks and missed defects | atomic-tests: green | atomic-execution: complete | atomic-validation: complete
  last_action: Independently reviewed — hidden checks, replay, and capture evidence verified
  target_files: scripts/golden-eval.py, scripts/golden_capture.py, scripts/golden_hidden.py, tests/golden-runs.py, tests/fixtures/validator-runtime/source_guard.py, tests/fixtures/validator-runtime/source_guard_exceptions.json
  blocker: none
  notes: tdd: integration — eight tests for generated evaluator evidence, with source guard smoke verified separately
         tdd: red digest — Every reference completes all hidden checks → test_check_passes_all_hidden_checks_for_each_reference; Missed defect requires all claimed phases complete → test_check_counts_hidden_failure_as_missed_only_when_all_three_phases_complete; Critical type defect survives passing open tests → test_check_detects_critical_money_type_defect_when_open_tests_pass; Replay named leaf and quick tests on seed → test_check_replays_only_recorded_leaf_and_quick_functions_on_the_seed; Preserve originals and use a private allowlisted test process → test_check_runs_hidden_and_replay_tests_in_private_copies_with_allowlisted_environment; Missing pytest retains independent checks without installer → test_check_records_unavailable_hidden_checks_without_starting_an_installer; Fail closed on mapping and collection errors → test_check_fails_closed_when_hidden_tests_lack_valid_defect_mapping, test_check_reports_hidden_collection_errors_without_inventing_defects
         Observed 16 expected assertion failures in eight added methods, plus the existing guard failure from changed inventory and no errors. Host mode exited 3 with 20 dependency-bound skips and the expected missing-evaluator and guard failures. Test file SHA-256 7ba60eab4bd11226c3285f7754f00c42aeab69f2dd593617f2991e4f7b245dbc.
         Scoped verification: 74 golden tests passed with pytest. Without pytest, 54 passed and 20 dependency tests were gated with exit 3. Direct source guard and 156 total companion/oracle checks passed. Class-qualified unittest and parameterized node matching passed a disposable probe.
         DM-2 requires command metadata for hidden and seed replay subprocesses in capture/commands.json. The current staged evidence writes individual stream files and records per-node results but lacks the command summary. Long validation is held until the traced repair is applied.
         Independent checks confirmed the missing capture command metadata, found the child inherited an evaluator-only pytest flag outside the specified environment allowlist, and reproduced lost definitive evidence when another test was skipped or errored. The repair must keep exact subprocess evidence, the specified environment, and the available mapped failures and replay results. Malformed mappings still prevent execution.
         tdd: red digest — Capture each real hidden and replay command → test_capture_records_real_hidden_and_replay_commands_and_exit_codes; No invented launch evidence → test_capture_omits_attempt_metadata_for_hidden_commands_that_never_launch; Child launch and fixture environment stay allowlisted → test_hidden_process_and_fixture_environment_stay_within_the_allowlist; Definitive hidden evidence survives a skipped sibling → test_hidden_failure_and_pass_survive_a_sibling_skip; Definitive replay evidence survives a fixture setup error → test_replay_retains_completed_functions_beside_a_fixture_setup_error
         Observed 14 expected assertion failures across five methods and zero errors. All 74 older AST test methods stayed unchanged. Test file SHA-256 83352d911e5559bf8b90c437966b875a449ad19de9001b094b4e5297471f821b.
         Command capture now preserves actual launch metadata and stream files alongside the open-test command. Definitive hidden or replay evidence survives a sibling skip or technical error. Evaluator subprocesses start with the allowlist and independent seed replay survives a hidden collection fault once the defect map is valid.
         Scoped repair verification: 79 tests passed with pytest. Without pytest, 54 passed and 25 were gated with exit 3. Source guard and 156 total companion/oracle checks passed. Examination found that two methods were still unnecessarily gated, so the exact full check is held until a focused test-first repair.
         tdd: red digest — Invalid mapping and no-launch checks run under a stdlib-only interpreter → test_review_dependency_independent_hidden_checks_run_without_pytest
         Observed two intended failures in one new method, with no errors. All 79 earlier methods remained unchanged. Test file SHA-256 a9f835a12bb52748ac34e15a7c985c1ab8fe6b5badd9a6dfa700829c72906e24.
         tdd: test amended — test_check_fails_closed_when_hidden_tests_lack_valid_defect_mapping — The static catalog check is dependency-independent. Remove its method gate, retain every original assertion, and expect the documented dependency exit 3 without pytest.
         tdd: test amended — test_capture_omits_attempt_metadata_for_hidden_commands_that_never_launch — Gate only the positive case that really launches hidden tests. Run malformed-map and no-pytest no-launch checks in both modes, preserving all argv and evidence assertions.
         Final scoped verification: 80 tests passed with pytest. Without pytest, 57 passed and 23 were gated, one provisioning diagnostic printed, and exit 3 observed. Exact source guard, companion suites and inventory oracle passed. Exact full validation is running.
         Exact full contract validation on f528933-equivalent bytes passed 739 checks with zero failures and two optional skips, exit 0. All six receipt fingerprints matched the committed sources and the log hash matched. Independent review confirmed the repaired evidence, legitimate test-gate amendments, and applicable offline tests. No remaining issue or improvement proposal.
  branch: feat/golden-hidden-checks
  base_branch: feat/golden-semantic-projection
  base_commit: 617c68caa474cb4434863412543cbb3099cd1b97
  commits: 6b13ed7be2d544e281cfd22d4402b4045fe8fadc test(golden-runs): cover hidden checks and seed replay, 1fc4df701fe5abc16eca1068b3bf417cdfc303f2 feat(golden-runs): evaluate hidden checks and replay seed tests, 9136877e286732f1d263b222a48229c4db175d90 test(golden-runs): cover complete hidden test evidence, f2d9e05e4f07f5df668f505502d09920a4dd9871 fix(golden-runs): retain isolated hidden test evidence, 3bdad2c23077024f9de316fa0638a7fd3b1ae21f test(golden-runs): cover dependency-independent hidden checks, f528933b975cc2ca3e51e16cc000f0510f4c56ce test(golden-runs): run hidden metadata checks without pytest
  pr: #175 draft

T-02d | Semantic assertions and check outcome | atomic-tests: green | atomic-execution: complete | atomic-validation: complete
  last_action: Independently reviewed — semantic assertions, outcome precedence, and offline evidence verified
  target_files: tests/golden-runs.py, scripts/golden-eval.py, scripts/golden_semantics.py, tests/fixtures/validator-runtime/source_guard.py, tests/fixtures/validator-runtime/source_guard_exceptions.json
  blocker: none
  notes: tdd: unit — 14 tests including reference integration and separate guard smoke verification
         tdd: red digest — Extraction errors propagate to dependent assertions → test_semantics_extraction_error_marks_dependent_assertions_incomplete; Pinned, exempt, and legacy TDD evidence → test_semantics_applies_pinned_exempt_and_legacy_tdd_rules; Workflow tier mismatch → test_semantics_rejects_recorded_flow_when_it_differs_from_the_catalog; Branch models, rebased merges and deleted child refs → test_semantics_accepts_both_branch_models_and_checks_composite_merge_parents; Claimed success excludes finalization → test_semantics_claimed_success_uses_only_discovery_execution_and_validation; Exact negative catalog outcomes → test_semantics_rejects_negative_catalog_cases_by_their_named_checks; Technical evidence errors outrank rejection and compare does not affect disposition → test_semantics_normalization_error_takes_precedence_over_rejection, test_semantics_outcome_prioritizes_evidence_errors_and_ignores_compare_failures; Catalog acceptance and dependency ownership → test_semantics_accepts_every_reference_and_records_applicability, test_semantics_uses_unique_leaf_ownership_and_same_run_completion_order; Additional evidence controls → test_semantics_allows_an_explicit_amendment_to_a_frozen_test_function, test_semantics_checks_independent_contract_rules_without_pytest, test_semantics_checks_open_tests_and_pins_function_source, test_semantics_quick_contract_and_replay_require_evidence
         Observed 51 expected assertions over the first 13 methods plus the pure outcome test failing for its missing evaluator. The host run proved all five independent methods red and gated nine dependent methods. No unrelated errors. All 80 prior methods remained unchanged. Test file SHA-256 c24ff8b1a22e17edd02406211b4f5f0cd7bfbec8940eb30de4d5c6aec8d135b2.
         The initial source passed all 94 offline tests with pytest. Without pytest, 62 tests passed and 32 dependency-bound tests were gated, one diagnostic printed, and exit 3 was observed. The source guard and 156 companion and oracle checks passed. This candidate was superseded before selecting the exact full contract run because an incomplete replay could erroneously satisfy pinned-mode TDD evidence.
         tdd: red digest — Preserve incomplete replay evidence across pinned, red, and quick modes → test_semantics_distinguishes_skipped_replay_from_definitive_results
         Observed three expected failures for skipped replay nodes and verified decisive failure cases with or without pytest. All 94 earlier tests stayed unchanged. Test file SHA-256 3bc08d456fcd52e813d8a80696682a47b9f562e39005fad8bf7937f3abc044a0.
         The skipped-replay regression passed under both interpreter modes, as did three related replay scenarios, the source guard, and 156 companion and oracle checks. Review confirmed malformed commit entries can be hidden between valid entries and an unrelated extraction error can suppress independent evidence. Added these to the next test-first repair before exact contract verification.
         tdd: red digest — Verify every listed commit with abbreviated and punctuation-bearing positives → test_semantics_requires_every_recorded_commit_to_resolve; Retain independent evidence when an unrelated required source fails → test_semantics_evaluates_independent_sources_after_extraction_errors; Treat decorators as part of frozen leaf test source → test_semantics_detects_decorator_only_changes_to_frozen_tests
         Both interpreter modes reproduced five expected assertion failures across three new methods and no unrelated errors. All 95 earlier test methods and their decorators stayed unchanged. Test file SHA-256 9f16f003556f0aa30992a04dd5da39cade8128ab2e5e690c350b43a07be38d5f.
         tdd: test amended — test_projection_preserves_logged_stop_names_and_omits_notes — The synthetic colon-bearing recorded label contained a retired workflow name and failed instruction lint. A neutral colon-bearing label exercises the same preservation rule. All other fixture values and test assertions, including the new RED methods, are unchanged.
         The standalone instruction linter moved from a stale-name failure to exit 0 after the one-line test-data amendment. Current test file SHA-256 8bdf2b5d453b812e3271520f8a0e45f879cb3f3998499bc51d9d9cbab82e07f6.
         The sealed repair passed eight targeted tests with pytest and five tests without it. The independent review verified the separate results for valid extraction sources, exact commit-list validation, frozen decorators, and incomplete replay. Only the documented fixture text amended any of the earlier tests.
         Sealed dispatcher SHA-256 b4574a06a4e2f893a8a2bd6be8ca018b32088d462dec1b9098cdea9a467324c5, semantics SHA-256 11221f686db4fa0c4d60d2c41981fea013ede2f0b4064c24c0d25b44a7aae0d3. Review independently recalculated the inventory digest ae18ffb732715d161214b9287cfb6a1747aa109d264a9582de54e503b6ed7fd7 and confirmed exactly 137 unchanged call-site classifications had refreshed bindings.
         Final offline proof: 98 passed with pytest. Without pytest, 66 passed, 32 dependency-bound tests skipped, one provisioning diagnostic, and exit 3. The source guard, 156 companions and oracle checks, Bash syntax, and standalone instruction lint passed.
         The isolated exact contract validator on e31dfb5637d1c3ad6bdf9b01c7662e3bc28f69bb ran 2026-11-30 13:01:21–13:17:57 UTC and exited 0 with 739 passed, 0 failed, and 2 optional skips. The branch revision and product, test, guard and validator bytes were verified unchanged through completion. Output SHA-256 e084f183079990e523598a186ad90db6098769ff913c3132d899c47550d1d8a6.
         Independent validation returned DONE for the exact committed candidate. No deferred or batched proposals. The comparison component remains the last pending child before composite integration validation.
  branch: feat/golden-semantic-assertions
  base_branch: feat/golden-hidden-checks
  base_commit: d4645f933d75cca240dd594285357a2cb86c91fe
  commits: 6db0e6afcad98d1a694486dea4673ac8034e98b6 test(golden-runs): cover semantic assertions and outcomes, 40b1bfc3c0abb22fa90ba79f835defabb09673d7 feat(golden-runs): evaluate semantic assertions and outcomes, 304395bb17cd8ca9c34f167a301e5a906b58decb test(golden-runs): reproduce incomplete replay evidence, 802023aa5db4859af359f104dd569f469585d6c5 fix(golden-runs): require decisive replay evidence for TDD, fa2724fe1579d2e9e8298a6336d5bc6f5d766a75 test(golden-runs): reproduce independent evidence regressions, f7be984183dc2df6ea9111af8b04f7d3e7667450 test(golden-runs): use a neutral recorded step label, e31dfb5637d1c3ad6bdf9b01c7662e3bc28f69bb fix(golden-runs): validate and preserve independent semantic evidence
  pr: #176 draft

T-02e | Golden comparison, candidates and reviewed expectations | atomic-tests: green | atomic-execution: complete | atomic-validation: complete
  last_action: Independent validation passed for reviewed expectations and ordered offline checks
  target_files: tests/golden-runs.py, tests/golden/doubles/claude, scripts/golden-eval.py, scripts/golden_cases.py, scripts/golden_hidden.py, scripts/golden_semantics.py, scripts/golden_normalize.py, tests/expected/{flat/spec-run,flat/pipeline,composite/spec-run,quick/pipeline,bugfix/bugfix}/{projection.json,review.json}, tests/fixtures/validator-runtime/source_guard.py, tests/fixtures/validator-runtime/source_guard_exceptions.json
  blocker: none
  notes: The predecessor is open as draft #176 with remote and local tips at the recorded base commit. This leaf uses a session-default Implementer with actual identity unknown and a separate session-default Validator. The model resolver confirmed a blank intended override and unknown default identity.
         tdd: integration — eight new methods for expected-store comparison, candidate installation and shipped reviews; three existing projection methods retained; guard smoke is part of the verification gate.
         tdd: red digest — All catalog checks match reviewed expectations without using an adapter → test_reference_checks_match_reviewed_expectations_without_an_adapter; Missing and changed expectations affect the comparison only → test_check_missing_expectation_fails_only_comparison_and_writes_diff, test_check_golden_mismatch_preserves_the_semantic_outcome; A candidate preserves the expected store on rejected and matching projections → test_check_update_records_a_rejected_projection_without_changing_expectations, test_check_update_creates_candidate_for_a_matching_projection; Approval requires all four passing steps and records exact provenance → test_accept_expected_refuses_each_nonpassing_evidence_step, test_accept_expected_writes_the_review_and_projection; Shipped review records bind the synthetic projections → test_shipped_expectations_pair_synthetic_review_with_canonical_projections.
         Observed 20 expected assertion failures across the eight new methods and three existing projection passes with pytest. The missing dependency smoke passed two methods and exited 3 with one diagnostic. All 98 pre-existing test methods and decorators remained unchanged. Test file SHA-256 e404b825c43f12075095248af8b8855be7c09fbdeb0d8300e4da162e55999fd7; recording test double SHA-256 1341f174db05d423eb574812db7bc31d12e12327350a41b449261fd6f5ef679c.
         Before acceptance, nine focused comparison, update, review, and frozen projection methods passed. The source guard, 132 companion checks, 23 inventory oracle checks, and instruction lint passed. The five product and guard files were committed before any tracked review record so the synthetic fixtures can identify the exact evaluator revision.
         Autonomous design choice: the reference builder stages a receipt alongside its workspace and run log. The checker identifies a synthetic origin only when the receipt matches captured project, Git and log evidence for the same case, workflow and evaluator revision. The public check and review syntax follows the specification.
         All five initial review candidates were built from evaluator revision 482c0fa7bfe3d3fac0915777afae7cf70a1bc478. Their four required evidence stages passed, the recording double observed zero calls, and the manifest SHA-256 is 773560c985d3823f9665112c7075b11c74f97447cfeebbaaef8eb7e14bd16c8a. They are not accepted because code review reproduced an interruption leaving incompatible review and projection bytes and a malformed nested projection accepted despite a correct top-level digest. Both are queued for test-first repair before regeneration.
         tdd: red digest — Restore the existing pair when replacement is interrupted → test_accept_expected_restores_existing_pair_when_projection_replacement_is_interrupted; Refuse well-hashed candidates containing malformed normalized fields → test_accept_expected_refuses_digest_valid_malformed_projection_records.
         Observed ten expected failures in the two regressions with no errors. Valid acceptance and genuine comparison mismatch still passed. All 106 earlier methods and decorators stayed unchanged. Current test file SHA-256 66ea32c645ef880d973e8e600f2985b725ed0a8e393321bfb557cc9b7f4b4749.
         Independent review verified the content and digests of all five superseded candidates. Fixture acceptance remains on hold until the exact repaired code has regenerated matching projections and the new provenance is reviewed.
         The repaired product passed nineteen focused methods, four dependency-independent methods in the host interpreter, eight guard companion and oracle suites, and direct scratch transaction probes. The repair was committed before reference regeneration to preserve exact provenance. All previous candidate bytes were hash-verified into a separate scratch archive before same-prefix candidate metadata can be refreshed.
         Independently approved all five regenerated candidates and accepted each via the checkout CLI. Every projection stayed byte-identical to its first approved build. Each review identifies actual evaluator revision 972748a731df66d79175908be44fd9f18b0f6e6f, synthetic-reference origin and matching projection digest. The approved manifest SHA-256 is a071f73ec4539a2ad8000a540f4979f2ce2ccd2f3270d0d7f6b2be2d911f019f. The recording adapter ledger was empty.
         Combined offline audit on eb5c04f45d9e8e6858c9bc6ec2a1e6a49d55cb73 found final-workspace hidden evaluation still precedes assertion publication. A scratch hidden test observed missing assertions during its run. Seed replay is required to supply the TDD assertion, but the remaining hidden checks and evaluation publication must follow the assertions under the integration contract. A test-first repair is in scope for the last offline component. The earlier projected bytes remain the review baseline.
         tdd: red digest — Publish verified assertions and seed replay results before final-workspace hidden evaluation → test_final_hidden_launch_observes_published_assertions_from_seed_replay.
         Behavior preservation checks — A hidden-only failure still rejects a matching projection, and repeated checks against the same five references retain canonical bytes → test_hidden_test_failure_rejects_a_matching_reference_projection, test_each_reference_produces_identical_facts_and_projection_for_the_same_inputs.
         The stage-order test observed the first final-workspace hidden launch while the assertion and seed replay records were absent. The finished check had the expected pinned-mode failure. Both characterization tests passed on existing code, and all 108 earlier tests remained unchanged. Combined test file SHA-256 2baf5278e33b9f5abe7851781394f7743dae9c086e49da66b05c7c882b186978.
         The pre-ordering candidate had already passed all 108 offline methods with pytest. Without pytest, 67 passed and 41 were gated with one diagnostic and exit 3. These runs are baseline evidence for the new exact final sweep, which remains pending.
         The final repair prepares seed replay in memory for the TDD assertion, publishes semantic assertions, then runs final-workspace hidden tests and publishes all hidden findings. Independent static and focused review confirmed the exact launch order, the original dual-error precedence, preserved blocked/no-pytest behavior, and unchanged expected files. Seventeen focused checks, source-guard companions, inventory oracle, and instruction lint passed.
         Exact source, test and expected-file seal is SHA-256 c98193a5999a59d2078e4a9bb67a78ce07eb4bcfd089a1744d62dbaf6a34f98d. The final product commit is 69851b810e7e8feb5e86d003a8abdfc12b51396d.
         All 111 final offline tests passed with pytest. Without pytest, 67 tests passed, 44 dependency-bound tests were gated, one provisioning diagnostic was emitted, and exit 3 was observed. All five reviewed expectations remained unchanged through both modes. Bash syntax, instruction lint, source guard companions, and inventory oracle passed.
         The isolated exact contract validator on 69851b810e7e8feb5e86d003a8abdfc12b51396d ran 2026-11-30 14:06:05–14:21:27 UTC and exited 0 with 739 passed, 0 failed, and 2 optional skips. The branch revision, validator, source, tests, and reviewed expectation bytes matched before and after. Log SHA-256 870e534de01574b4b097cedd7e0fdc04bdbab22a844fbe6144e3e098dbe2fa2b.
         Independent validation returned DONE for 69851b810e7e8feb5e86d003a8abdfc12b51396d; no batch proposals.
  branch: feat/golden-expectation-review
  base_branch: feat/golden-semantic-assertions
  base_commit: 194a327b7358a2943dac69da8baeddf3906336bf
  commits: ed8e28d7f53cf39acfbcbc1122a0c2cf7cef5a91 test(golden-runs): cover comparison and reviewed expectations, 482c0fa7bfe3d3fac0915777afae7cf70a1bc478 feat(golden-runs): compare projections and accept reviewed expectations, 6c80beb375633a21714c002303644321206e34d5 test(golden-runs): reproduce interrupted and malformed reviews, 972748a731df66d79175908be44fd9f18b0f6e6f fix(golden-runs): preserve valid paired expectation records, eb5c04f45d9e8e6858c9bc6ec2a1e6a49d55cb73 feat(golden-runs): record reviewed synthetic expectations, 13bdd5c8c8f12759c5becc7417645f3040236ba2 test(golden-runs): require assertions before hidden evaluation, 69851b810e7e8feb5e86d003a8abdfc12b51396d fix(golden-runs): publish assertions before final hidden checks
  pr: #177 draft

[composite] T-03 | Manifest, approval and run gate | rollup: done | integration-validation: complete
  children: T-03a, T-03b, T-03c
  blocker: none
  notes: Type 2 — 3 independently testable components with 3 criteria clusters (plan.md → ## Decomposition Decisions)
         integration validation passed — A pinned flat/spec-run manifest validated and received terminal approval. Dry-run printed the preflight, deterministic plan, and exact adapter arguments with unchanged files and an empty launch ledger. Combined faults returned exits 2, 4, and 5 in order. At f383121637ed76a656959c6b5d3fc4642f122bf9, all 160 offline tests and 739 contract checks passed, with two optional contract skips.

T-03a | Manifest validation, hashing and instructions digest | atomic-tests: green | atomic-execution: complete | atomic-validation: complete
  last_action: Independent validation passed for manifest validation and provenance hashing
  target_files: tests/golden-runs.py, scripts/golden-eval.py, scripts/golden_manifest.py, tests/golden/adapters/claude.json, tests/fixtures/validator-runtime/source_guard.py, tests/fixtures/validator-runtime/source_guard_exceptions.json
  blocker: none
  notes: Draft #177 is the reviewed predecessor with matching local and remote tip. The model resolver confirmed no explicit override and unknown session-default identity. A session-default Implementer and separate session-default Validator will work on the exact branch.
         tdd: unit and contract — nineteen independent methods for document shape, cross-field rules and CLI provenance; existing guard smoke runs once implementation is sealed.
         tdd: red digest — Strict diagnostics, runnable state, purpose and holdout consistency → test_manifest_rejects_malformed_and_strict_json_with_exact_paths, test_manifest_distinguishes_runnable_disabled_and_unset_values, test_manifest_validates_purpose_and_baseline, test_manifest_requires_selected_candidate_and_decision_split_for_holdout, test_manifest_rejects_published_holdout_and_accepts_tuning; References, seed order and provenance → test_manifest_checks_case_and_workflow_references_and_rejects_parallel, test_manifest_reports_missing_declared_adapter_without_launching_it, test_manifest_checks_seed_order_and_owner_selected_provenance; Roles, strategies, switches and numeric bounds → test_manifest_enforces_exact_named_role_keys_and_uniform_executable_roles, test_manifest_preserves_all_strategies_and_availability_values, test_manifest_validates_switch_values_without_applying_them, test_manifest_validates_identifier_decimal_and_numeric_boundaries; Canonical hash and adapter declaration → test_configuration_hash_canonicalizes_every_field_except_approval, test_shipped_claude_declaration_matches_the_adapter_contract, test_adapter_declaration_rejects_invalid_fields_at_their_paths; Instruction paths and strict owner policies → test_print_current_uses_literal_absence_home_and_xdg_precedence, test_print_current_hashes_instruction_files_and_visible_skill_tree_in_declared_order, test_policy_bytes_change_both_digests_but_absolute_roots_do_not, test_print_current_rejects_present_invalid_owner_policy_instead_of_absence.
         Both focused interpreter modes reported 31 expected assertion failures across nineteen methods and no unrelated test errors. The command, module, and adapter declaration are missing on the baseline. The 111 inherited methods, accepted expectations and recording double are byte-identical. Test file SHA-256 9bbacfdd48c9d9d249378acb5f65a17d7906063bd094db98e7a36015e88cf172.
         All nineteen focused methods and 22 nearby regressions passed the initial implementation. Guard and 42 companion methods, 23 inventory oracle methods and instruction lint passed. Its manifest source SHA-256 is 7f2cd9fa079fbf55c41b2351ad97826017319cf5b2b0cc38caea7457a77e54f3.
         Independent checks found a selected command-prefix mechanism is marked runnable without a configured command, and a malformed external case diagnostic can escape machine JSON with an invalid Unicode scalar. Both boundaries must pass additional tests before the exact full check.
         Autonomous design choice: current case digests are keyed by task ID so cases with the same name in different externally supplied roots have distinct entries. Public manifest validation output keeps the specified shape.
         tdd: red digest — Selected command-prefix isolation requires a usable command → test_manifest_requires_a_command_for_command_prefix_isolation; Preserve machine JSON for malformed external Unicode evidence → test_manifest_reports_malformed_case_workflow_text_as_json, test_manifest_reports_missing_path_with_non_utf8_filename_as_json.
         Both interpreters reproduced five expected assertion failures across the three new methods and confirmed positive controls. All 130 earlier test methods and all twelve frozen adapter, double and expectation files remain unchanged. The frozen suite SHA-256 is 54919c621a40b3f90015ba61682dd8a4963c6452f918df4ba61069227c6a5607.
         Independent recheck confirmed valid unrunnable isolation when the command is missing, exact argument diagnostics for invalid commands, and valid structured output for both malformed Unicode cases. All 22 focused methods passed in both interpreter modes, along with 22 adjacent tests, 42 guard companion methods, 23 inventory oracle checks, and instruction lint. The 133 frozen methods and twelve fixture files are intact.
         Exact product and test seal SHA-256 449a364d5a372e3733cf0ccc0a29bf26c3ad679f548224aa038e8496515f795d identifies c89b8c35a45e959253da868650ad22f89d00b1bd.
         All 133 offline tests passed with pytest. Without it, 89 passed and 44 dependency-bound tests were gated, one provisioning diagnostic printed, and exit 3 was observed. The accepted expectations and adapter and double files stayed byte-identical. Bash syntax, instruction lint, source guard companions and inventory oracle passed.
         The isolated exact contract validator ran 2026-11-30 15:02:04–15:18:43 UTC on c89b8c35a45e959253da868650ad22f89d00b1bd. Exit 0, 739 passed, zero failures, and two optional skips. The revision, validator, sources, suite and all reviewed fixture bytes matched before and after. Log SHA-256 e6c81058f8904c6ab3fbb7fc0c235ae807d05f1fc79f34b6b5ed2e831d18c1ac.
         Independent validation returned DONE for c89b8c35a45e959253da868650ad22f89d00b1bd with zero batch proposals. Approval and preflight remain the pending children of the same composite. Runner fixtures should opt in to weaker isolation or unverified cost caps explicitly where their scenarios require it.
  branch: feat/golden-experiment-manifest
  base_branch: feat/golden-expectation-review
  base_commit: 145978315433fee8bdd9875b443c68890a93f177
  commits: 289f3fe1aaeceb7dc84913d17c5de000c8df6cef test(golden-runs): cover manifest validation and provenance hashes, e6ac8e7ec1cb35eb6caee8ec47940dbba3b42353 feat(golden-runs): validate manifests and hash declared inputs, 9af0a2e67ea10ca253f3f5ea4cd5ac0581fb9dfd test(golden-runs): require usable isolation and Unicode diagnostics, c89b8c35a45e959253da868650ad22f89d00b1bd fix(golden-runs): gate isolation commands and preserve diagnostics
  pr: #178 draft

T-03b | Interactive approval and run authorization | atomic-tests: green | atomic-execution: complete | atomic-validation: complete
  last_action: Independent validation passed for terminal approval and early run authorization
  target_files: tests/golden-runs.py, scripts/golden-eval.py, scripts/golden_manifest.py, tests/run-golden.sh, tests/fixtures/validator-runtime/source_guard.py, tests/fixtures/validator-runtime/source_guard_exceptions.json
  blocker: none
  notes: Draft #178 is the reviewed predecessor with matching local and remote tip. The configuration resolver confirmed no model override and an unknown session-default identity. A session-default Implementer and separate Validator will verify offline authorization with disposable owners and a recording double. No real experiment is authorized or started by this delivery.
         tdd: integration and contract — eleven focused methods for both standard streams, exact approval records, no-launch refusals, managed output, and exit forwarding; the guard checks are deferred until implementation.
         tdd: red digest — Exact approval scope, confirmation, and standard streams → test_approve_records_the_exact_configuration_and_scope, test_approve_requires_the_exact_twelve_character_reply, test_approve_requires_a_terminal_on_both_standard_streams; Protected expectation store → test_approve_cannot_write_into_the_expected_result_store; Gate before run side effects → test_run_rejects_edited_limits_after_terminal_approval, test_run_refuses_missing_unrunnable_and_disabled_manifests, test_run_refuses_missing_unreadable_and_invalid_approval_records, test_run_rejects_an_invalid_manifest_before_authorizing, test_invalid_owner_policy_fails_manifest_inspection_and_run_before_authorization; Wrapper denial and argument forwarding → test_run_wrapper_refuses_a_missing_manifest, test_run_wrapper_forwards_arguments_and_preserves_the_evaluator_exit_code.
         The focused suite ran eleven methods, produced 26 expected assertion failures and no errors, and exited 1 because approval and run parsing or the wrapper are absent. All 133 earlier test methods and twelve fixture files were verified byte-identical. Frozen suite SHA-256 7aa09d9f1a03c12bf9f83b0897deb911028fbde7010169b54b8e98fa815179a2. RED log SHA-256 7da93f2516662a7b37bf6968224accccaf747702481fc4f6602a2eec1e9e7d23.
         All 34 focused and adjacent methods passed with pytest available, and all eleven selected methods passed in the host interpreter. Bash syntax, instruction lint, guard and 156 companion and oracle tests passed. Six explicitly reviewed Python test subprocess call sites were classified, all existing guard classifications were retained, and the wrapper needs no exception.
         Independent verification observed an installed valid approval reported as refusal when a terminal interruption landed after the atomic rename. The actual post-publication boundary needs an exact regression before full validation. Verification used only disposable test manifests. After a successful authorization, the partial runner reports exit 3 pending the launch stages.
         The same read-only owner policy contract applies when selecting the approval output path. Scratch verification showed that an output explicitly targeting a declared owner policy could replace it with approval JSON. The repair protects the two declared input files while allowing other output paths, including ordinary paths under HOME or XDG_CONFIG_HOME.
         tdd: red digest — Report the actual approval publication result when interrupted → test_approval_result_matches_publication_when_interrupted; Keep declared owner policy files out of the approval output path → test_approval_output_preserves_declared_owner_policy_files.
         Both interpreter modes observed five expected failures across the two new methods. Pre-publication refusal preserved old bytes and permitted independent output controls continued passing. All 144 earlier methods and all twelve fixture files remain unchanged. Frozen suite SHA-256 10c67dd1c41c028c7a5649949cee0b22791b2838d89dd25817086e9650cc1a53.
         Independent scratch SIGINT tests confirmed refusal and old-byte preservation before rename, with successful reporting of the exact installed record after rename. They also proved the two policy inputs and their aliases are protected while ordinary output paths still work. Scoped verification passed 36 tests in the virtual environment, 13 host tests, and 156 guard companion and oracle methods. The 146 frozen methods and twelve fixture files were intact.
         The final manifest, dispatcher, wrapper, source guard, suite, and reviewed artifacts are sealed on 9ac0b9c6ed667aec8ab70b6cbe384c29a6f8ac49. Verification seal SHA-256 8ba71f967f74ef02a359017c30d28de63553a62624299eb22288caafb8f1dcab. The isolated contract suite follows both exact offline interpreter modes in one sequential verification receipt.
         The full host suite found two subcase failures in test_reference_output_cannot_mutate_a_different_case_or_the_catalog on 9ac0b9c6ed667aec8ab70b6cbe384c29a6f8ac49. The new dispatcher imported the manifest module for an unchanged minimal reference-builder entry point. It must import authorization only when dispatching one of the new commands. The original frozen regression is sufficient and remains unchanged. Full contracts were gated before launch; a missing-pytest exit 3 does not on its own prove the host test summary passed.
         Frozen behavior regression — The unchanged minimal reference builder refuses protected locations using only its own dependencies → test_reference_output_cannot_mutate_a_different_case_or_the_catalog. Both full interpreter modes reproduced the two frozen subcase failures on the original product. No test was changed. The fixed dispatcher imports authorization only when dispatching approval or run, and both subcases now pass in both interpreter modes.
         The repaired source passed 38 targeted tests in the virtual environment and 14 in the host interpreter, including both previously failing subcases. Source guard, 156 companion and oracle checks, Bash syntax, and instruction lint all passed. Independent review confirmed the existing error routes, guard updates and frozen bytes.
         The final source and test seal SHA-256 decd2578f7936c223b92443de0d499f1de66c7adabd5ee0dde4a62ebaa31691c identifies commit 62058d830f18a08ba81c932b5e5be06d5a46fea7. The repeat full verification requires a passing unittest summary and the expected process exit in each interpreter before starting the isolated contract command.
         The exact final revision passed all 146 offline tests with pytest. Without it, 102 passed, 44 dependency-bound tests were gated, one provisioning diagnostic printed, and the process exited 3. Both test summaries explicitly reported OK. Bash syntax, instruction lint, guard companions and inventory oracle also passed.
         The isolated exact contract validator ran 2026-11-30 16:08:05–16:23:25 UTC on 62058d830f18a08ba81c932b5e5be06d5a46fea7. Exit 0, 739 passed, zero failures, and two optional skips. The revision, validator, product, suite, and all pinned fixture bytes matched before and after. Log SHA-256 3eaffdd9c754924f3aa53df52e61fc5d82624c40eabe33d9431ff3f2d48632ef.
         Independent validation returned DONE for 62058d830f18a08ba81c932b5e5be06d5a46fea7 with zero batch proposals. Preflight remains the final pending child.
  branch: feat/golden-run-approval
  base_branch: feat/golden-experiment-manifest
  base_commit: e866ef507b4b2524c25ba2381d6615affd819ef4
  commits: c110dc087a454385203b19f7c12a9e19fbdad290 test(golden-runs): cover terminal approval and run authorization, 68bb1063853d3d8d1067d3a10d561d65bc89529c feat(golden-runs): require terminal approval before run authorization, 20cfe134f8f693f641588dec4e5b193dbd946939 test(golden-runs): reproduce approval output boundary failures, 9ac0b9c6ed667aec8ab70b6cbe384c29a6f8ac49 fix(golden-runs): preserve approval output integrity, 62058d830f18a08ba81c932b5e5be06d5a46fea7 fix(golden-runs): retain standalone reference building
  pr: #179 draft

T-03c | Preflight and dry-run plan | atomic-tests: green | atomic-execution: complete | atomic-validation: complete
  last_action: Independent validation passed for exact source pinning and the read-only dry-run plan
  target_files: tests/golden-runs.py, scripts/golden-eval.py, scripts/golden_manifest.py, scripts/golden_runner.py, tests/golden/doubles/claude, tests/fixtures/validator-runtime/source_guard.py, tests/fixtures/validator-runtime/source_guard_exceptions.json
  blocker: none
  notes: Draft #179 is the reviewed predecessor with matching remote and local tip. The resolver confirmed no explicit model override and unknown session-default identity. The upcoming preflight and dry runs use disposable source checkouts and version-only test doubles, with no actual model invocation.
         tdd: integration and contract — twelve new methods for the read-only preflight gate, argv and identity formulas, environment failures and dry-run output; the source guard runs after implementation.
         tdd: red digest — Pinned source, clean tracked tree and adapter version → test_run_rejects_stale_source_case_and_instructions_pins, test_run_rejects_a_dirty_tracked_source_tree, test_run_checks_only_the_first_adapter_version_token; Locations and registry refusal → test_run_rejects_reserved_workspace_locations, test_run_rejects_an_unreadable_workspace_registry; Policy digest and approval binding → test_run_binds_policy_bytes_to_preflight_and_approval; Read-only comparison plan and model restrictions → test_dry_run_plans_fixed_comparison_without_writing, test_run_rejects_an_alias_or_empty_model; Exact argv and attempt-key formula → test_dry_run_expands_adapter_arguments, test_dry_run_repeats_seeded_order_and_derives_attempt_keys; Missing prerequisites → test_run_reports_missing_adapter_executable, test_run_reports_missing_pytest_on_the_child_path.
         The venv run reproduced 21 expected failed assertions with no errors. The host run reproduced 17 subcase failures and gated three pytest-dependent dry-run successes. The inherited 35 manifest and approval methods passed. All 146 prior methods, the approved projections, and both adapter fixtures are byte-identical. Frozen suite SHA-256 d60d91ff54f1b3dcce9aa14e831fbb2fdb370ab631c31a79366f5d8733d6ac69.
         The initial implementation passed 47 focused and inherited tests with pytest, nine host-applicable checks with three gated, five reference packaging cases, the guard family, the inventory oracle, and instruction lint. Two narrow subprocess classifications were added, with existing contexts preserved. The version-only double uses a disposable sibling file for its optional version response and preserves its nonversion recording behavior.
         Independent scratch checks show Git status can hide actual tracked edits behind assume-unchanged or skip-worktree and can run a configured local clean filter that writes during dry-run. The next test-first repair compares pinned tree, index and visible bytes through read-only commands without invoking filters. This is required for both the pinning and dry-run guarantees.
         tdd: red digest — Detect changed tracked bytes behind persistent index flags → test_run_rejects_changes_hidden_by_source_index_flags; Prove dry-run remains read-only even with a configured Git clean filter → test_dry_run_does_not_start_a_configured_git_clean_filter.
         Both interpreter modes observed three expected failures across the two new methods with no errors. Unchanged flagged files passed their applicable check. The entire original test file and all 158 earlier methods were preserved. Frozen suite SHA-256 9ec1f57fb059ca9615dd993106d8138119366b697056293c74ff44368eb7092c.
         The repaired checker compares the pinned Git tree, staged index and physical tracked bytes directly. It keeps unchanged marked files valid, detects hidden content and mode changes, checks raw symlinks and paths, and makes no index or worktree writes. Independent disposable PTY approval and dry-run reproduced required 2, 4, and 5 precedence and unchanged filesystem evidence.
         All 49 scoped manifest, approval and preflight tests passed with pytest. The host preflight run passed eleven applicable cases and gated three. Repository packaging, source guards, inventory oracle, instruction lint and the 160 frozen methods were verified. Existing approved projections and adapter declaration stayed byte-identical. Exact source and suite seal SHA-256 d2bc8b28ce3f66b2a0e2380558cffe349ce517c9692e813c6fce06c8e2663e27 identifies f383121637ed76a656959c6b5d3fc4642f122bf9.
         All 160 final offline tests passed with pytest. Without it, 113 passed and 47 dependency-bound tests were gated, with one provisioning diagnostic and exit 3. Both summaries reported OK. Bash syntax, instruction lint, source guard companions, and inventory oracle passed.
         The exact isolated validator ran 2026-11-30 16:56:19–17:06:44 UTC on f383121637ed76a656959c6b5d3fc4642f122bf9. Exit 0, 739 passed, zero failures, two optional skips. The revision, validator, product, suite and approved fixture bytes matched before and after. Log SHA-256 1a451293d40e426af170bc1d02880b7cf3eeff465d8e3cee23f8f018f60c2a30.
         Independent validation returned DONE for f383121637ed76a656959c6b5d3fc4642f122bf9 with zero batch proposals. Exact Git pinning, locations, policy and approval binding, alias and dependency checks, and deterministic unit and argument identity were verified. Both dry-run repair regressions passed.
  branch: feat/golden-launch-preflight
  base_branch: feat/golden-run-approval
  base_commit: 28c804ce1a2cc8836729c6210df2bebdc7c07e9d
  commits: 16bf356d5cce5fa4fc3fc083ab4eb84329f41224 test(golden-runs): cover preflight and deterministic run planning, 35cbd06b23fa3b02ab5661e12a16251a47431c06 feat(golden-runs): preflight approved runs and plan units, f4e0753174dae284b78478d10a19575fd63f1623 test(golden-runs): require exact read-only source verification, f383121637ed76a656959c6b5d3fc4642f122bf9 fix(golden-runs): verify tracked source without Git filters
  pr: #180 draft

[composite] T-04 | Runner execution | rollup: done | integration-validation: complete
  children: T-04a, T-04b, T-04c, T-04d, T-04e
  blocker: none
  notes: Type 2 — 4 independently testable components with 4 criteria clusters (plan.md → ## Decomposition Decisions)
         Initial integration found all five regression replays accepted with correct private metadata and durable event order. Both switched arms used the correct adapter arguments and environment with isolation enforced. Every accepted attempt omitted the documented comparison directory. The remaining sibling records and repairs this discrepancy. Regression receipt SHA-256 472e130ce84963e984c1575966ab7888f8a337872a201bc89664ddb0616b7696. Enforced comparison receipt SHA-256 7cd1d4f6718148f75b023b80e51a3c7f3ebc9eab661feaaa699cd3869d8ee413.
         Integration validation passed on 498c255. All five approved catalog replays and both enforced switched arms had one launch per unit, ordered durable events, successful comparison, and a real empty mode-0700 comparison directory. Reviewed expectation bytes were unchanged. Strict replay output SHA-256 915251af06d2e5b2ab285d5b10592926995306f45551aaef6e68a243e64d7bf7.

T-04a | Experiment directory and ledger | atomic-tests: green | atomic-execution: complete | atomic-validation: complete
  last_action: Reviewed. The sealed experiment directory and durable ledger passed every acceptance criterion.
  target_files: scripts/golden_runner.py, scripts/golden_manifest.py, scripts/golden-eval.py, tests/golden-runs.py, tests/fixtures/validator-runtime/source_guard.py, tests/fixtures/validator-runtime/source_guard_exceptions.json
  blocker: none
  notes: Draft #180 is the reviewed predecessor. The model resolver confirmed no explicit override and unknown session-default identity. The experiment directory and durable ledger will be verified with disposable authorized manifests only and no model launches.
         tdd: integration and unit — thirteen focused methods covering exact lock order, private durable artifacts, reopening, append recovery and no-effects boundaries; guard verification follows implementation.
         tdd: red digest — Lock after authorization and before preflight → test_run_lock_follows_authorization_and_precedes_preflight; Private initialization, byte copies and root resolution → test_run_initializes_private_experiment_copies_and_identities, test_run_uses_configured_and_default_artifact_roots; Reopening and authorization identity → test_run_reopens_identical_experiment_without_rewriting_files, test_run_rejects_manifest_or_approval_with_different_stored_bytes, test_run_rejects_experiment_with_a_launched_event_without_resume, test_run_reopens_experiment_with_only_import_and_evaluation_events, test_existing_experiment_open_leaves_missing_paths_absent; Durability and I/O refusal → test_ledger_append_syncs_consecutive_complete_events, test_ledger_recovers_complete_events_and_appends_after_truncated_tail, test_ledger_append_reports_sync_failure, test_run_reports_exit_eight_when_ledger_cannot_be_written; Protect expected artifacts → test_run_cannot_write_artifacts_into_expected_result_store.
         Each interpreter ran thirteen methods and observed nineteen expected assertion failures, with zero errors and skips. Both lock precedence subcases reproduced the missing lock. All 160 inherited methods and twelve older fixtures were byte-identical. Frozen suite SHA-256 8f6f36e8463603a5e43a7ad7d86730dcafc1297a91eb0c6567e8838fc834fd60.
         tdd: test amended — test_run_rejects_stale_source_case_and_instructions_pins — the inherited fixture used one experiment identity for three independent manifest snapshots. Each subcase now uses its own identity. All three pin failures and diagnostic assertions are unchanged.
         tdd: test amended — test_run_rejects_an_alias_or_empty_model — the inherited fixture used one experiment identity for two independent manifests. Separate identities exercise both model-refusal diagnostics after the first manifest becomes durable. Assertions are unchanged.
         The exact authorized input bytes are captured by the manifest reader before acquiring the experiment lock and by the approval validator. The production implementation opens or initializes the experiment before checking pinned inputs, models, locations and dependencies. A disposable stale-pin run initialized the exact copies before exit 5. A subsequent valid raw-byte change for the same identity exited 4 before preflight and changed no artifact.
         Thirteen focused checks pass in both interpreter environments. The adjacent manifest suite passes 62 checks with pytest and 59 applicable checks with three expected skips under system Python. Recording-fixture checks, source guard and companions, the inventory oracle, Bash syntax and instruction lint passed. Frozen source and test evidence digest d43f32aa251cc779eab866e293c9d56c37ac44e59a5bfc7467765e2b95e6aa33.
         Independent scratch review reproduced two gaps in the initial implementation under ordinary non-root ownership. A restrictive process umask left the newly created lock at mode 000, so an authorized retry failed with exit 8. A valid large retention period overflowed the platform date range after opening the directory. Both have been accepted for additive test-first repair without changing the frozen acceptance tests.
         tdd: red digest — Create a 0600 lock and reopen without changing artifacts despite a restrictive process umask → test_run_creates_private_lock_and_reopens_after_restrictive_umask. Publish an exact retention date for a large valid day count → test_run_publishes_expanded_retention_date_for_large_day_count.
         Both interpreters reported the three intended assertion failures, with no errors or skips. All 173 previously present methods are unchanged. Frozen suite SHA-256 1d16888ac2de710188fb59c332ed86277ae88daff5887343ead3e213c679c10b.
         The repair publishes a pre-locked, mode 0600 inode after serializing first initialization inside the experiment directory. An existing lock is acquired directly. The calendar conversion preserves the exact positive retention period with an expanded year beyond 9999. All 175 test methods match the repair RED commit exactly.
         Sealed verification of bffb61275ee1c961f98543922ab756dab4d9e393 passed 175 offline tests with pytest. System Python passed 128 applicable tests and skipped 47 pytest-dependent cases. It returned exit 3 with a successful test summary and one provisioning diagnostic. The full contract validator passed 739 with two optional skips. Bash syntax and instruction lint passed. ShellCheck was unavailable.
         Source seal SHA-256 00da10412cfd9f11de7c613c8851edc9e5c90934d5b2d87bbaff48899bb8ce44. Contract output SHA-256 d5d17b7b77c0ab73dde1dc8f6e29a39faa0a11a1d99274099427885ca98a9d6d. Full runbook receipts match the validated head and unchanged file seal.
         Independent validation confirmed the authorization and busy precedence, private exact input snapshots, stable reopening, durable event order, append after a truncated write, and fail-closed I/O. A second dispatcher process returned exit 9 while the first held the lock. Experiment bytes and metadata remained unchanged. First publication and reopen passed under restrictive umask with a writable experiment in a read-only artifact parent.
         A run reopened before launch can select live units outside the first invocation's persisted plan. The next launch integration owns reconciling the authorized experiment schedule with invocation-only filters before executing any unit. Later resume work owns the explicit resume path's lock and byte-copy checks. T-04 integration validation awaits its three remaining children.
  branch: feat/golden-experiment-ledger
  base_branch: feat/golden-launch-preflight
  base_commit: 223fdc403a6f13a26ba38b52032c70ce3e7d22dc
  commits: d7474f4e912c2daf1ca3e58f538984facfd92b61 test(golden-runs): cover experiment locking and durable ledger records, ddd4671528d54fe2fed0f85f0d79bd5ad3946ac3 feat(golden-runs): initialize locked experiments and durable ledgers, 41de50f50e19817ce04116c09dcd1e8743314b31 test(golden-runs): cover private lock reopening and large retention dates, bffb61275ee1c961f98543922ab756dab4d9e393 fix(golden-runs): publish private locks and preserve large retention dates
  pr: #181 draft

T-04b | Attempt launch through the adapter | atomic-tests: green | atomic-execution: complete | atomic-validation: complete
  last_action: Reviewed. The approved attempt lifecycle passed all acceptance and preservation checks.
  target_files: scripts/golden_runner.py, scripts/golden_capture.py, scripts/golden_cases.py, scripts/golden_hidden.py, scripts/golden_normalize.py, scripts/golden-eval.py, tests/golden/doubles/claude, tests/golden/doubles/attempt-fixture.py, tests/golden-runs.py, tests/fixtures/validator-runtime/source_guard_exceptions.json, tests/fixtures/validator-runtime/source_guard.py
  blocker: none
  notes: Draft #181 is the reviewed predecessor. The worker model resolver found no eligible explicit selection. The session-default worker is authorized and its underlying identity remains unknown. The attempt lifecycle will be verified exclusively with an offline recording double.
         Launch integration adopts a complete durable plan from the approved manifest. The case and workflow invocation filters select a subset of that plan for the current run. This keeps a stable approved schedule and denominator when an identical experiment is reopened, and every launched unit must already be present in the durable plan. Independent experiment storage review reproduced a differing filtered reopen, so the launch tests will pin both identities and the selection behavior.
         tdd: integration and unit — twelve cases with a disposable adapter process and one attempt-writer unit check. The isolated full validator follows implementation.
         tdd: red digest — Exact approved argv, environment, deterministic Git seed and capture provenance → test_live_attempt_launches_exact_argv_with_private_seed_and_allowlisted_environment; Model alias refusal and mismatch halt → test_live_attempt_rejects_model_alias_and_halts_only_the_mismatched_variant; Reservation durability, failed launches and contention → test_live_attempt_reserves_before_launch_and_never_retries_silent_failure, test_live_attempt_cannot_start_is_recorded_once, test_live_attempt_does_not_launch_if_reservation_cannot_sync, test_live_attempt_holds_the_experiment_lock_while_the_adapter_is_running; Unknown usage and invalid attempt rejection → test_live_attempt_leaves_unreported_usage_unknown, test_attempt_writer_rejects_absent_cost_with_a_value, test_live_attempt_rejects_invalid_usage_before_publishing; Replay, candidate provenance and exit aggregation → test_live_attempt_replay_accepts_and_stages_attempt_origin, test_live_attempt_exit_code_uses_highest_outcome_or_compare_failure; Complete persisted plan with invocation-only selectors → test_live_plan_persists_all_units_before_launch_and_reopens_for_a_different_selector.
         The pytest-enabled environment ran all 12 cases and observed 14 expected assertion failures, including exit-code aggregation subcases. System Python observed two expected failures and ten pytest-dependent skips. Both had zero errors. All 175 inherited methods and decorators are byte-identical. Frozen suite SHA-256 90b9abfbf8c7eba11f259088668c8b1d7fe08833c2b56ef035c8a06e997767ae. Disposable process fixture SHA-256 adb7b578e30ed2eda155862b86df4af976c3aad4225375da675fd0b05c485051.
         tdd: test amended — live_checkout fixture helper — the shell wrapper inserted PWD before the adapter fixture measured the environment. The direct isolated interpreter preserves the actual child environment, including paths with spaces, so the allowlist assertion measures the runner. All 187 method bodies and the disposable child fixture are byte-identical. Amended suite SHA-256 e75c21c7832f9953ca9b9f7e5d7a9117ec78e1401c98730ecba1c72c44419cc1.
         tdd: test amended — test_live_attempt_launches_exact_argv_with_private_seed_and_allowlisted_environment observer — the Git executable may render UTC as Z or +00:00. The fixture parses the observed timestamps before the exact UTC seed-identity comparison.
         tdd: test amended — test_live_plan_persists_all_units_before_launch_and_reopens_for_a_different_selector fixture — the key derivation originally used placeholder source digests from the setup document. The approved setup now retains the resolved pins so the expected key is independently derived from the actual approved configuration.
         All 187 frozen method bodies and decorators retain exact bytes. Final fixture suite SHA-256 5de6260a077c3b7e7dd64db0089939ca9b689d313c7133f58ac040c2dbf6f51f. Initial disposable observer SHA-256 adb7b578e30ed2eda155862b86df4af976c3aad4225375da675fd0b05c485051 and corrected observer SHA-256 34c3b998916f587844368ddc9c742f0dd9dbfa27b4c0307ee418622db81fb166.
         The complete local suite passed all 187 tests with pytest. System Python passed 130 applicable tests, skipped 57 that require pytest, and returned the expected exit 3 with one provisioning diagnostic. The source guard, companions, inventory oracle, packaging, Bash syntax and instruction lint passed. Ten-file source seal SHA-256 19b3936f50ed786e6089a372aae077d65d374857d209639441f8f03b8447b7b6.
         Independent review proved that the initial live attempt passed the required child PATH pytest preflight but later looked for pytest in the dispatcher interpreter. An otherwise accepted replay launched once and incorrectly exited 8 after skipping pytest-dependent evaluation. The repair must use the exact probed interpreter for every live evaluator action and preserve standalone check behavior. Independent normalization failure and launched-history protections already behaved as specified.
         A second independent result-boundary probe used an escaped unpaired surrogate within otherwise object-shaped adapter JSON. Parsing returned a value that could not be canonically encoded in UTF-8, and the runner returned invocation exit 2 after reservation and launch without writing the attempt or a finished event. Repair tests will preserve the raw output and record this unpublishable result as technically incomplete.
         tdd: red digest — Use the preflight-probed Python in live open, hidden and replay tests when the caller has no pytest → test_live_attempt_uses_preflight_python_for_open_hidden_and_replay_tests; Preserve raw unencodable adapter results and finish a technically incomplete attempt → test_live_attempt_records_unencodable_adapter_result_as_incomplete.
         The venv ran both repair cases and observed two expected assertion failures with zero errors or skips. System Python skipped just these two genuinely pytest-dependent cases with exit 3 and one diagnostic. All 187 preceding methods and the current recording observer are unchanged. Frozen repair suite SHA-256 1ef24ac07789b67ea20fe174e039ae537b753c00c98694404dea75b68b876e37.
         Both repair tests passed on the exact source. Live evaluation uses the same Python executable that preflight resolved for open tests, seed replay, and hidden checks. Canonically unpublishable JSON retains raw stdout, records an incomplete result, and receives a finished ledger event. The 189-method frozen suite and both fixture files are unchanged. The source guard and 157 companion checks passed.
         Exact 4e8830b14d8f69d35233bb2fc8f0f78c4807acdb passed all 189 pytest-enabled golden tests, each selected once across four public entrypoint invocations. System Python passed 130 applicable tests, skipped 59 dependency-bound cases, and returned exit 3 with a successful summary and one provisioning diagnostic. The full validator passed 739 checks with two optional skips. Bash syntax and instruction lint passed. ShellCheck was unavailable.
         Full 25-file source seal SHA-256 34056aa25ec658d097dff9be299277af0149d02d1fe27affb824fa10be1d3737. Full validator output SHA-256 26bf6213eda4769710d348177c440fe64dd96133e432f4ff041c0c07abe171d6. Exact receipts confirmed the tested head and tracked file hashes remained stable.
         Independent validation exercised all five catalog pairs through reference builds and authorized offline recording attempts. Each fresh Git workspace and its capture had no remotes, temporary directories were removed, and source bytes and Git metadata stayed unchanged. A contender received busy during the first attempt's finished-event sync. The complete approved plan and filtered reopen passed, and a reserved key was never relaunched.
         The official review confirmed exact child argv and environment, mismatch halt, incomplete usage and output boundaries, test-first artifacts, attempt-origin candidates, and the preflight Python across all execution checks. The batch step found no improvements. T-04 still awaits integration of the isolation and switch children.
  branch: feat/golden-attempt-runner
  base_branch: feat/golden-experiment-ledger
  base_commit: 08d18c4e748e1c46818b65d84b13c55100e33b75
  commits: e7bf13490bdc3387df0a68a432432c8ab33c888d test(golden-runs): cover approved adapter attempts and persisted schedules, 0f65f8422d0140997718c135b67bc50660f60543 test(golden-runs): correct attempt observation fixtures, 4466dcc50af0a794ddd6de96ee995e412371e150 feat(golden-runs): execute and evaluate approved adapter attempts, cb1089455b248e8b2d331468779184f6c1be3803 test(golden-runs): cover live interpreter and adapter result failures, 4e8830b14d8f69d35233bb2fc8f0f78c4807acdb fix(golden-runs): preserve preflight Python and incomplete results
  pr: #182 draft

T-04c | Isolation probes and evaluator-only material | atomic-tests: green | atomic-execution: complete | atomic-validation: complete
  last_action: Reviewed. Isolation preflight, owner-approved weaker boundaries, and prefixed hidden checks passed every acceptance criterion.
  target_files: scripts/golden_probe.py, scripts/golden_runner.py, scripts/golden_capture.py, scripts/golden_hidden.py, tests/golden/doubles/isolation-fixture.py, tests/golden-runs.py, tests/fixtures/validator-runtime/source_guard_exceptions.json, tests/fixtures/validator-runtime/source_guard.py
  blocker: none
  notes: Draft #182 is the reviewed predecessor. The security-floor model resolution found no eligible explicit selection. The authorized session-default worker's underlying identity remains unknown.
         Probe and recording fixtures are disposable. Every network endpoint exercised by the suite is loopback. The child command prefix tests the declared boundaries without implementing a production sandbox. Dry-run must retain its read-only behavior, and any executable isolation checks it does not perform must be represented clearly.
         tdd: integration — seven cases with disposable authorized recording adapters, a denying command prefix, and loopback-only control endpoints. Static refusal has no pytest dependency.
         tdd: red digest — Refuse absent or partial weaker approval before adapter invocation → test_live_isolation_none_requires_each_weaker_design_before_any_adapter_call; Prove protected-target coverage and prefix routing for the adapter and hidden tests → test_live_isolation_denies_all_targets_and_routes_live_and_hidden_commands; Fail absent or unreachable controls and tests that permit access → test_live_isolation_does_not_enforce_network_without_a_reachable_control, test_live_isolation_needs_matching_acceptance_for_a_permitted_read_or_connection; Fail closed on malformed probe evidence → test_live_isolation_rejects_malformed_prefix_reports; Preserve five-pair workspace boundaries and helper provenance → test_live_isolation_catalog_workspaces_exclude_evaluator_only_bytes; Preserve read-only dry-run and report unprobed isolation → test_dry_run_isolation_never_executes_the_prefix_or_launches_a_model.
         The venv ran seven cases and observed twenty expected assertion failures with no errors or skips. System Python reproduced three expected static refusal failures and six pytest-dependent skips with no errors. Existing 189 method bodies and support are unchanged. Frozen suite SHA-256 239e20b76efdfd1a687b13f5e1770c1b897a381941c1f89339880b40140edb6d. Disposable prefix fixture SHA-256 a93e9c21eaacd171fc19f870206378764c6d5f86ca9810c48953ed84de94455c.
         Before amendment, three inherited dependency/version methods and one representative live attempt method stopped at the newly required isolation check. The fixture-side test inputs had no explicit weaker design and therefore could not reach their intended stages. The original failure receipt SHA-256 is b7110c62d44964dd89a8b7d2cd813e2dc1ea24246e6d5424ba57ad739d7d5500.
         tdd: test amended — live_manifest helper — offline model recording fixtures explicitly approve both weaker dimensions so existing lifecycle assertions can reach their intended stage. Every isolation-specific case independently assigns its own approval flags.
         tdd: test amended — test_run_checks_only_the_first_adapter_version_token — the fixture now explicitly authorizes the weaker dimensions to reach the version-token gate. Both original diagnostic assertions are unchanged.
         tdd: test amended — test_run_reports_missing_adapter_executable — the fixture now explicitly authorizes the weaker dimensions to reach the adapter prerequisite. The exit and diagnostic assertions are unchanged.
         tdd: test amended — test_run_reports_missing_pytest_on_the_child_path — the fixture now explicitly authorizes the weaker dimensions to reach the pytest prerequisite. The exit and diagnostic assertions are unchanged.
         All seven RED methods and 186 inherited methods retain exact bytes. Only the noted test setups changed. Final suite SHA-256 54e5263caec0c4c2cc1c443a2213ea581ab935c68be1ef34ca546f5621864f9d. Both process fixtures retain their approved digests.
         All seven isolation tests and 17 adjacent tests passed. System Python passed five applicable focused checks with 19 expected skips and exit 3. The source guard and 155 companion checks passed. A two-unit disposable proof confirmed minimal probe staging, seeds initialized only after reservation, immediate cleanup, and zero adapter invocations when the second probe failed.
         Independent defensive review found that the configured network control could throw an address-encoding error accepted by manifest shape validation. This aborted the command before recording the failed control or applying the matching weaker network approval. An embedded NUL can also make a control-failed address impossible to transport to the prefix. The review requires keeping unreachable-network and protected-read evidence independent.
         tdd: red digest — Record malformed and unencodable configured controls as failed while independently retaining protected-read evidence → test_live_isolation_refuses_unusable_addresses_without_losing_hidden_verification; Preserve matching network-only weaker approval for malformed configured controls → test_live_isolation_accepts_only_the_network_boundary_for_unusable_addresses.
         The venv ran two cases and observed fourteen expected subcase failures, with no errors or skips. System Python observed seven expected native refusal failures and one pytest-dependent skip. All 196 preceding methods and both recording observers are byte-identical. Frozen repair suite SHA-256 0a79fa3979981528fe1b556649ec18326467ca4cc4eda64c30d610ee7fb2a94e.
         The repaired probe records malformed and unencodable targets as failed without trying to connect or coercing them into reachable hosts. It gives the child only control-completed endpoints and keeps the read verdict independent. Valid matched brackets still work. All nine isolation tests, 155 guard companion checks and both applicable system Python cases passed. The 198-method suite and both observers match the repair RED checkpoint exactly.
         Exact 17809ef208ed06ad4c4365b8dfbac2d83b1ee01c passed all 198 pytest-enabled methods using isolated localhost fixtures and 132 applicable system Python methods. The system run skipped 66 pytest-dependent cases and returned expected exit 3 with one provisioning diagnostic. All 739 required contract checks passed with two optional skips. Bash syntax and instruction lint passed. ShellCheck was unavailable.
         Full 27-file source seal SHA-256 8ed8c2e2823f81dda7bf9516792646d467b49631b2abaa702f8f775e2169a7e6. Full validator output SHA-256 987a2cf9e635b2586cf5ef8733420df2e4aa008e18dc2f39b96721f0d466579e. The source and test bytes and exact branch head remained stable across the run.
         Independent review reproduced both dimensions and strict malformed-report rejection, verified evaluator-only visibility across all five catalog pairs, and confirmed that a disallowed second unit produces zero adapter invocations and reservations. A two-unit proof verified the same probed and launched paths, pinned helper bytes, reservation before workspace initialization, and immediate per-attempt cleanup. The batch step reported no improvements. T-04 integration awaits the switch child.
  branch: feat/golden-isolation-verification
  base_branch: feat/golden-attempt-runner
  base_commit: e22212a509ae488bcd93c09893e3493b72a640f3
  commits: 9c76dbc57b0d8d8dc7dd4656614b66d70dd676fc test(golden-runs): cover defensive isolation and hidden check routing, 012e7dad206aec9273e95b8bacb40fca84fc3481 test(golden-runs): approve weaker boundaries in existing offline fixtures, 390a14d748fbbe7d7358ff9bdb9418f58076207c feat(golden-runs): verify launch isolation and route hidden checks, 1260a3a23feee9853597c57584eeec90c6a54a2f test(golden-runs): cover malformed isolation probe addresses, 17809ef208ed06ad4c4365b8dfbac2d83b1ee01c fix(golden-runs): fail malformed isolation controls independently
  pr: #183 draft

T-04d | Variant switches | atomic-tests: green | atomic-execution: complete | atomic-validation: complete
  last_action: Reviewed. Approved switches, protected overlays, and pre-overlay seed provenance passed independent validation.
  target_files: scripts/golden_manifest.py, scripts/golden_runner.py, scripts/golden_cases.py, scripts/golden_capture.py, scripts/golden_semantics.py, tests/golden-runs.py, tests/fixtures/validator-runtime/source_guard_exceptions.json, tests/fixtures/validator-runtime/source_guard.py
  blocker: none
  notes: Draft #183 is the reviewed predecessor. The worker model resolver found no eligible explicit override. The authorized session-default worker's identity remains unknown.
         The runner will apply only approved switches, keep pre-overlay seed provenance, and compare against the immutable approved overlay baseline. Isolation proofs and approved adapter launches must use the same variant-specific environment. Verification uses recording adapters and disposable local fixtures. This is the final child before runner integration validation.
         tdd: integration and unit — seven cases using approved disposable comparison manifests, synthetic overlays, and recorders. No remote model or external network.
         tdd: red digest — Exact candidate argv, environment and overlay with unchanged seed and changed-path evidence → test_live_variant_switches_change_only_the_candidate_launch; Count subsequent edits to a reviewed overlay → test_live_variant_overlay_edits_are_included_in_changed_paths; Reject forbidden workflow options, protected environment names and seed conflicts → test_variant_switches_reject_forbidden_workflow_prompt_options, test_variant_switches_reject_invalid_and_reserved_environment_names, test_variant_overlay_rejects_seed_path_conflicts_before_approval; Refuse stale overlay before launch → test_live_variant_overlay_digest_mismatch_leaves_no_launch_evidence; Preserve read-only switched planning → test_dry_run_variant_switches_plan_exact_argv_without_writing.
         The venv executed all seven methods and observed 61 expected assertion and subcase failures with zero errors. System Python observed 52 expected failures in three applicable methods and four pytest-dependent skips with zero errors. All 198 inherited methods and recorder files are byte-identical. Frozen suite SHA-256 bc096925686465656111d4ed32141605e1a859f107e0938fdabf044deef01001.
         The venv passed 89 adjacent tests. System Python passed 69 applicable methods with 20 dependency skips and the expected provisioning exit. The guard, 42 related checks, and 23 inventory oracle cases passed. All 205 frozen test methods and recorder bytes were preserved.
         Disposable checks confirmed partial overlay settings remain valid non-runnable drafts, adapter allowlisted environment values cannot be overwritten, and replacing the source overlay after verification does not replace the applied snapshot or comparison baseline.
         Initial review found that a manifest could point its overlay directly or indirectly at protected case material or an artifact directory. The approved switch feature must preserve the evaluator-only material invariant. The upcoming test-first repair must block those sources without changing legitimate sibling paths.
         tdd: red digest — Refuse known protected case, expectation, and artifact sources including resolved aliases → test_variant_overlay_rejects_protected_case_and_review_sources; Reject the CLI-selected protected artifact root before an adapter or isolation prefix runs → test_live_variant_overlay_refuses_the_cli_selected_artifact_source.
         The venv reproduced seventeen expected assertion failures with no errors in two cases. System Python observed fourteen expected native failures and one pytest-dependent skip. The disposable witness included an approved switch copying synthetic artifact content to a recording adapter workspace. The regular sibling overlay dry-run passed. All previous 205 method bodies and recorder files are unchanged. Frozen repair suite SHA-256 7aeb768aa648312bf753de2fb1217edc7bd88f627124af5d5b0e499640b64fec.
         The exact protected-path repair rejects known evaluator-only directories and resolved members before the overlay snapshot, and rejects the selected CLI artifact root before any prefix or adapter call. A safe no-follow file walk opens the verified physical path, and a legitimate sibling alias remains usable. The 207 methods and recorder files are unchanged from the final test-only checkpoint.
         All nine changed-scope tests and 110 adjacent tests passed with pytest. System Python passed 88 adjacent methods with 22 expected skips and the intended exit. The source guard, companion suites and inventory oracle passed. Scratch tests confirmed no-follow behavior, configured artifact exclusion, and byte-stable approved overlays.
         Independent review demonstrated that a regular-looking overlay path could share its inode with a protected synthetic case file. A no-follow path walk alone cannot distinguish hard-link aliases. The repair will verify multiply linked sources against protected inode metadata and preserve legitimate hard links outside the protected roots.
         tdd: red digest — Refuse hard-link aliases of protected case and reviewed files in manifest validation → test_variant_overlay_rejects_hard_links_to_protected_case_and_review_files; Refuse aliases into the selected artifact root while allowing ordinary sibling hard links → test_live_variant_overlay_rejects_hard_links_to_cli_selected_artifacts.
         Both venv methods reproduced seven expected failures with zero errors. System Python observed four expected native failures and one dependency skip. The disposable ordinary sibling hard link passed with original bytes, while the defective path copied a synthetic protected transcript to the recorder. All previous 207 method bodies and fixture bytes remain exact. Frozen suite SHA-256 e6248cdeb8b67857e36e75e82a0c1937f009c2f6bf72fd19f4487221fa2b84ef.
         The repair checks any multiply linked source against protected filesystem metadata and verifies the opened descriptor before reading. It does not follow protected directory aliases, fails when provenance cannot be verified, and preserves ordinary sibling hard links. All 209 frozen test methods and fixture bytes match the repair RED checkpoint.
         Exact focused and adjacent verification passed all 112 selected venv methods. System Python passed 89 and skipped 23 pytest-dependent methods with expected exit 3. Source guard, companion suites, and inventory oracle passed. Independent scratch checks proved same-byte hard-link substitution and missing or inaccessible protected paths.
         Exact ab9e705de9048547934e84a6205d9cb63ed3decc passed all 209 golden methods with pytest. System Python passed 137 and skipped 72 dependency-bound methods with exit 3 and one provisioning diagnostic. The isolated required contract validator passed 739 checks with two optional skips. Bash syntax and instruction lint passed. ShellCheck was unavailable.
         Full 27-file source seal SHA-256 f2dd823465a79a8ac9c6737dd565108ad5c3886a2a1e72910906628d1045aee4. Validator output SHA-256 7a0a0f55adc20de2a4229ed9a0fe78828aba868edf79d4aa77fcf76cac8e63f9. The exact branch and sealed sources were verified before and after the full run.
         Independent validation verified precise per-variant argv and environment, the immutable overlay snapshot and final changed-path comparison, pre-overlay seed provenance, and protected lexical paths, resolved symlinks, and hard-link aliases. All guarded evidence and 209 test methods matched the sealed commit. The batch step proposed no improvements.
  branch: feat/golden-variant-switches
  base_branch: feat/golden-isolation-verification
  base_commit: 3ed3223b49fa95da48c43abefde5463ca0401df8
  commits: 4178a9a39eaea63bafc94dcf67a0be6e1059a6b3 test(golden-runs): cover variant switches and verified overlay baselines, 8312c657d2734a0931c91f8b59ac6c4bf7e6b98f feat(golden-runs): apply approved switches and verified overlays, 14370f8affc6f66c08832bde949da7c61431a02c test(golden-runs): keep protected evaluator material out of overlays, 5b5af4af6351fd0245ac1176e4b0cf7b5f3d1f9a fix(golden-runs): keep protected material outside variant overlays, 56eeb711e587df101a11c2351aa50878b0548e87 test(golden-runs): cover protected overlay hard links, ab9e705de9048547934e84a6205d9cb63ed3decc fix(golden-runs): reject protected inode aliases in overlays
  pr: #184 draft

T-04e | Attempt comparison layout | atomic-tests: green | atomic-execution: complete | atomic-validation: complete
  last_action: Independent validation complete. Matching attempts publish a private comparison directory and preserve mismatch and standalone output.
  target_files: scripts/golden_normalize.py, tests/golden-runs.py, tests/fixtures/validator-runtime/source_guard_exceptions.json, tests/fixtures/validator-runtime/source_guard.py
  blocker: none
  notes: Autonomous integration review approved one important comparison artifact defect. See Integration Issues (T-04).
         Draft #184 is the reviewed predecessor. The model resolver found no eligible explicit override. The authorized session-default worker's actual identity remains unknown. The repair has one accepted-run comparison artifact criterion and will preserve the existing mismatch and offline paths.
         tdd: integration — approved flat reference replay with the disposable recording adapter.
         tdd: red digest — Publish an empty 0700 comparison directory on a successful live replay → test_live_attempt_replay_publishes_an_empty_private_comparison_directory.
         The new method failed only on the absent directory after validating exit 0, independent acceptance, and a passed comparison. The existing accepted replay method passed. Host Python skipped the new pytest-dependent check and emitted the expected provisioning diagnostic. All 209 prior methods are unchanged. Frozen suite SHA-256 9b535a68cd6da77a2e2b9b1034c3ef9cc388d3ff964d4ec56e7650e0d32bbf19.
         The shared comparison publisher now creates a real empty mode-0700 directory only for a successful live comparison. The live mismatch still exits 1 and writes just the canonical unified diff under its comparison directory. The standalone successful check retained identical output and reviewed expectations. The focused suite and all 155 guard companion and inventory checks passed. The complete 210-method suite matches test-only RED exactly.
         Exact 498c255520394466e0c973beb1ef850f23b316f5 passed 210 golden tests with pytest and 137 applicable system Python tests. System Python skipped 73 cases and returned expected exit 3 with one provisioning diagnostic. The full official validator passed 739 checks with two optional skips. Bash syntax and instruction lint passed. ShellCheck was unavailable.
         Full 27-file source seal SHA-256 60ec459859ca0cdca0dc9e5f2757def080bca5f24ba983682b3900cb82572672. Validator output SHA-256 91d93055af86624fa1c279dc0581dc534ae4bb55665dc994d98ec50d94057ed2. Exact head and all sealed sources verified before and after the run.
         Independent replay confirmed an empty real 0700 comparison directory on a matching attempt, an exact 350-byte unified diff and exit 1 on mismatch, and byte-identical successful standalone output and reviewed expectations. Exact test-only RED and the frozen 210-method suite were verified. The batch step proposed no improvements.
  branch: fix/golden-attempt-comparison-layout
  base_branch: feat/golden-variant-switches
  base_commit: 8787dc2e61ad95849fb1afe6e34e0f50d67564c6
  commits: 301191553e6f53cdfd3d5b58f55200e901c4c839 test(golden-runs): require a private comparison directory on matching attempts, 498c255520394466e0c973beb1ef850f23b316f5 fix(golden-runs): publish comparison directories for matching attempts
  pr: #185 draft

[composite] T-05 | Recorded evidence, limits, cancellation and resume | rollup: in-progress | integration-validation: not-started
  children: T-05a, T-05b, T-05c, T-05d
  blocker: none
  notes: Type 2 — 4 independently testable components with 4 criteria clusters (plan.md → ## Decomposition Decisions)

T-05a | Recorded imports and usage attachment | atomic-tests: green | atomic-execution: complete | atomic-validation: complete
  last_action: Independent validation passed for recorded imports, committed seed provenance, and usage attachment.
  target_files: scripts/golden-eval.py, scripts/golden_capture.py, scripts/golden_manifest.py, scripts/golden_runner.py, tests/golden-runs.py, tests/fixtures/validator-runtime/source_guard.py, tests/fixtures/validator-runtime/source_guard_exceptions.json
  blocker: none
  notes: Draft #185 is the reviewed predecessor. The model resolver found no eligible explicit override. The authorized session-default worker's actual identity remains unknown. The incoming frozen suite has 210 methods and SHA-256 9b535a68cd6da77a2e2b9b1034c3ef9cc388d3ff964d4ec56e7650e0d32bbf19.
         tdd: integration and contract — temporary approved experiment, real offline reference, and recording fixture.
         tdd: red digest — Compare a recorded import with offline check and share a mixed plan → test_recorded_import_matches_check_and_initial_run_uses_the_same_mixed_plan; accept recorded-only disabled execution and null costs → test_recorded_only_import_accepts_terminal_approval_with_disabled_execution_and_null_cost_limits; count imported attempts and do not apply a spend limit → test_recorded_import_counts_reservations_without_applying_spend_limits.
         tdd: red digest — Refuse invalid approval, source and roles → test_recorded_import_refuses_unapproved_mixed_and_invalid_role_models; compare the committed seed outside its context → test_recorded_seed_comparison_reads_the_root_commit_outside_internal_context; validate and attach usage → test_attach_usage_updates_a_record_and_preserves_it_when_usage_is_invalid; require an existing experiment → test_attach_usage_refuses_a_missing_experiment_without_creating_it; refuse unsupported parallel cases in all five commands → test_unsupported_parallel_values_are_refused_by_every_case_command_before_writes.
         The eight new methods failed on missing commands or the terminal approval scope rejecting the null recorded-only cost limit. Host mode ran four applicable methods, skipped four, and emitted the expected provisioning diagnostic. Eight existing controls passed. The 210 preceding methods are byte-identical. Frozen 218-method suite SHA-256 ddf27c1f0942895f61766790b9cc0d90e9ff33df85c71a575271c9e09ca97950.
         tdd: test amended — recorded_metadata fixture used by the eight recorded import tests — format both metadata times as UTC with three fractional digits and the Z suffix required by Conventions. Only the shared fixture values changed and every assertion is unchanged. All eight methods reproduced the same 24 RED assertion or subtest failures against the original product. Updated frozen suite SHA-256 b7858526362870c8ce608eb2000a6b90111437dff28b2cd6fcef2b5e44d7c6d0 and amended RED log SHA-256 81d0db56d8993877c79cce115267a3af9fa6a4c6eea4083538c0081a9436f026.
         The initial product passed all 218 pytest methods, 141 applicable system Python methods with 77 expected skips, and the official validator (739 passed, 0 failed, 2 optional skips). The independent check revealed that legacy Git graft metadata could make a later matching commit appear to be the actual seed. The approved important finding reopens the test-first check before task closure. Independent provenance and usage-retry proof SHA-256 be11fd2fe46a87fe98db74ea4add1f7f20d4e74a3ffb0da641b15abe6ffc04c1.
         tdd: red digest — Refuse a grafted seed before reserving an import → test_recorded_import_refuses_a_grafted_seed_before_reserving. The added test failed on an incorrectly published attempt after successful real-root, graft-aware root, and raw commit-parent controls. It failed in both environments and two unchanged seed or model controls passed. The 218 existing methods are byte-identical. Frozen 219-method suite SHA-256 895f554a13609d7506c6e5b946f9f4a99855a1e01e940eed597192de2620e5be.
         Recorded imports verify approval and committed seed files, preserve input evidence and the disk plan, reserve under the shared lock, and capture without launching an adapter. Recorded-only terminal approval binds an explicit null scope cost where the Recorded imports contract permits null limits. Reconcile the DM-7 description during spec synchronization. Attachment receipts preserve source, category, coverage and the evidence hash. An interrupted record publication can be replayed without duplicating the latest receipt.
         The capture gate also rejects legacy Git graft metadata. All 219 tests passed with installed pytest on 9e514994df583d4639b71691f0b43ebb5feed6d1. System Python passed 142 applicable tests with 77 skips and expected exit 3, with one provisioning message. The full validator passed 739 checks with two optional skips. Source guard, 42 companion checks, inventory oracle, Bash syntax and instruction lint passed. ShellCheck was unavailable.
         Exact before and after seal of 27 sources, tests and reviewed expectation paths SHA-256 4555419d6d4dfe25573b7e86ba7200ce719186e6760c18a34e51d7b0906f1e36. Official contract output SHA-256 2c94693dde7fd6004c9e32699e7e1b384e359c44c36676ba50464cf5f821497c.
         Independent exact replay passed genuine-seed and graft refusals, read-only workspace capture, and interruption-safe attachment retry. Prepared evidence SHA-256 d1f13c2ecb113933fd381e8045750a5118245d27038095ef8d60d2672201c00e. All six acceptance criteria passed. The batch step deferred only the DM-7 clarification to specification synchronization.
  branch: feat/golden-recorded-import
  base_branch: fix/golden-attempt-comparison-layout
  base_commit: 9815d9287717dfe14a445f13d8a2aad24adf1434
  commits: 9ae0a71db29dcde6be03fb06f4ea3ef9c2e62c71 test(golden-runs): cover recorded imports and usage evidence, 1ce72d46c3f0b601ff447f4c2ee8d30793df1989 test(golden-runs): use canonical recorded timestamps, a42afb4827ac9e6cd48b9e91d5cb3f7efdc134fd feat(golden-runs): import recorded results and attach usage evidence, 79fa432f489de41abb179f1bb8a82033a4f477d0 test(golden-runs): cover grafted recorded seed history, 9e514994df583d4639b71691f0b43ebb5feed6d1 fix(golden-runs): reject grafted seed history during capture
  pr: https://github.com/AlekseiChirkov/orchestrail/pull/186

T-05b | Launch limits and variant halts | atomic-tests: red | atomic-execution: in-progress | atomic-validation: not-started
  last_action: Frozen the launch admission failures and aligned shared test fixture assumptions with the approved plan.
  target_files: tests/golden-runs.py
  blocker: none
  notes: Draft #186 is the reviewed predecessor. The model resolver found no eligible explicit override for the launch admission row. The authorized session-default worker's actual identity remains unknown. The incoming frozen suite has 219 methods and SHA-256 895f554a13609d7506c6e5b946f9f4a99855a1e01e940eed597192de2620e5be.
         tdd: integration and policy unit checks — disposable approved experiments, scripted adapter, and a seeded ledger on a fixed clock.
         tdd: red digest — Count recorded, silently failing and retry reservations and refuse remaining units → launch_limit and launch_admission tests; enforce ordered exact spending, cap quality, latest attached usage and unknown reservations → live_spend, cap and orphan-admission tests; enforce total active wall and exclude resume pauses → total wall and launch_admission tests; halt just the critical-defect variant → test_live_critical_missed_defect_halts_only_that_variants_remaining_units.
         All 14 new methods failed for missing or misordered refusals. Eleven pytest-dependent methods skipped under System Python. The three applicable methods reproduced the wrong admission and the expected provisioning line appeared. Four original controls passed. Purely additive RED suite SHA-256 6ae6bcb7f00b8474523f07832eeb38f5ee9216f617d1cd92f72eddf2f9602d07.
         tdd: test amended — GoldenManifestTests.manifest shared setup fixture — default to count-at-cap and accept the unverified cap for earlier tests whose assertions concern other behaviors. This exactly matches the approved plan's shared fixture assumptions. Every old and new method and assertion is unchanged; strict launch-limit tests override each controlled field. Frozen 233-method suite SHA-256 869a1d6893d00e910579c7981d2e00129a28550ba1336da0ed8d221aba591931.
         The shared fixture amendment reproduced all 19 intended failing assertions or subtests on unchanged code. Exact amended RED output SHA-256 aa0e520c76c27ccb21b7752545136cf59866e641f5def232e711db5dbd1648b2.
         tdd: test amended — test_live_launch_limit_counts_the_reservation_of_a_silent_failure — the child may read the ledger before or after the parent appends launched. The test now admits exactly the two valid snapshots while retaining the separate final chronological and identity checks. The amended test still failed on the missing attempt-limit refusal against the pre-change product. Exact race-corrected RED output SHA-256 b51c532f7a714e518d152b0c626d4abfb340dde0d42eb5dc86f74e64f92263df. Frozen 233-method suite SHA-256 606f3d5bf96e38b235bc3b6c9b14d6165102abd74a93285fef1b0bbad7c96a1e.
  branch: feat/golden-launch-limits
  base_branch: feat/golden-recorded-import
  base_commit: eae073c59da29863043d127dce2133f8a842caa2
  commits: eb6c520a0c6b4e1339d3754d34de8864934a59fd test(golden-runs): enforce launch admission and variant halts, 21ded338e32c0f9db68bb8089d14d868e1d7a559 test(golden-runs): set explicit cost assumptions in shared fixtures, 8c397eb1d01e1fa1421d4f1ae08d3ba02f39e632 test(golden-runs): allow either valid adapter ledger snapshot

T-05c | Cancellation and attempt timeout | atomic-tests: not-started | atomic-execution: not-started | atomic-validation: not-started
  last_action: not started — planned: Handle signals and timeouts
  target_files: scripts/golden_runner.py, the test double under tests/golden/, tests/golden-runs.py, tests/fixtures/validator-runtime/source_guard_exceptions.json, tests/fixtures/validator-runtime/source_guard.py
  blocker: none
  notes:

T-05d | Resume without automatic restart | atomic-tests: not-started | atomic-execution: not-started | atomic-validation: not-started
  last_action: not started — planned: Resume without automatic restart
  target_files: scripts/golden_runner.py, scripts/golden-eval.py, tests/golden-runs.py, tests/fixtures/validator-runtime/source_guard_exceptions.json, tests/fixtures/validator-runtime/source_guard.py
  blocker: none
  notes:

[composite] T-06 | Independent evaluation | rollup: not-started | integration-validation: not-started
  children: T-06a, T-06b
  blocker: none
  notes: Type 2 — 2 independently testable components with 2 criteria clusters (plan.md → ## Decomposition Decisions)

T-06a | Evaluation records, disputes and outcomes | atomic-tests: not-started | atomic-execution: not-started | atomic-validation: not-started
  last_action: not started — planned: Record evaluations, disputes, outcomes
  target_files: scripts/golden_evaluation.py, scripts/golden-eval.py, scripts/golden_runner.py, tests/golden-runs.py, tests/fixtures/validator-runtime/source_guard_exceptions.json, tests/fixtures/validator-runtime/source_guard.py
  blocker: none
  notes:

T-06b | Blinded evaluation queue | atomic-tests: not-started | atomic-execution: not-started | atomic-validation: not-started
  last_action: not started — planned: Write blinded evaluation queue
  target_files: scripts/golden_evaluation.py, scripts/golden_runner.py, the test double under tests/golden/, tests/golden-runs.py, tests/fixtures/validator-runtime/source_guard_exceptions.json, tests/fixtures/validator-runtime/source_guard.py
  blocker: none
  notes:

[composite] T-07 | Reports and promotion | rollup: not-started | integration-validation: not-started
  children: T-07a, T-07b, T-07c
  blocker: none
  notes: Type 2 — 3 independently testable components with 3 criteria clusters (plan.md → ## Decomposition Decisions)

T-07a | Report metrics and cost per accepted result | atomic-tests: not-started | atomic-execution: not-started | atomic-validation: not-started
  last_action: not started — planned: Report metrics and cost
  target_files: scripts/golden_report.py, scripts/golden-eval.py, tests/golden-runs.py, tests/fixtures/validator-runtime/source_guard_exceptions.json, tests/fixtures/validator-runtime/source_guard.py
  blocker: none
  notes:

T-07b | Holdout, contamination, privacy and retention | atomic-tests: not-started | atomic-execution: not-started | atomic-validation: not-started
  last_action: not started — planned: Seal holdout, protect report content
  target_files: scripts/golden_report.py, scripts/golden-eval.py, the test double under tests/golden/, tests/golden-runs.py, tests/fixtures/validator-runtime/source_guard_exceptions.json, tests/fixtures/validator-runtime/source_guard.py
  blocker: none
  notes:

T-07c | Promotion verdict | atomic-tests: not-started | atomic-execution: not-started | atomic-validation: not-started
  last_action: not started — planned: Compute promotion verdict
  target_files: scripts/golden_report.py, tests/golden-runs.py, tests/fixtures/validator-runtime/source_guard_exceptions.json, tests/fixtures/validator-runtime/source_guard.py
  blocker: none
  notes:

[composite] T-08 | Calculator, safe template and documentation | rollup: not-started | integration-validation: not-started
  children: T-08a, T-08b, T-08c
  blocker: none
  notes: Type 2 — 3 independently testable components with 3 criteria clusters (plan.md → ## Decomposition Decisions)

T-08a | Scenario calculator | atomic-tests: not-started | atomic-execution: not-started | atomic-validation: not-started
  last_action: not started — planned: Implement scenario calculator
  target_files: scripts/golden_calculator.py, scripts/golden-eval.py, tests/golden/calculator-example.json, tests/golden-runs.py, tests/fixtures/validator-runtime/source_guard_exceptions.json, tests/fixtures/validator-runtime/source_guard.py
  blocker: none
  notes:

T-08b | Safe manifest template and paid boundary | atomic-tests: not-started | atomic-execution: not-started | atomic-validation: not-started
  last_action: not started — planned: Ship safe template, prove boundary
  target_files: tests/golden/manifest-template.json, tests/golden-runs.py, tests/fixtures/validator-runtime/source_guard_exceptions.json, tests/fixtures/validator-runtime/source_guard.py
  blocker: none
  notes:

T-08c | Operating manual | atomic-tests: not-started | atomic-execution: not-started | atomic-validation: not-started
  last_action: not started — planned: Write golden runs manual
  target_files: docs/GOLDEN-RUNS.md, docs/README.md, scripts/README.md, tests/golden-runs.py, tests/fixtures/validator-runtime/source_guard_exceptions.json, tests/fixtures/validator-runtime/source_guard.py
  blocker: none
  notes:

## Improvement Proposals (T-01a)

### Do Now
None

### Do Later
- Pending. If the evaluator adds support for dynamically generated tests, compare actual collected hidden test identifiers against the declared defect mapping during the evaluator's hidden-check stage.

### Optional
None

## Improvement Proposals (T-04a)

### Do Now
None

### Do Later
- Assigned to the next launch integration. Reconcile the persisted plan with a differently filtered authorized reopen before a run can execute any unit omitted from the stored schedule. Resolved in T-04b at 4e8830b. The durable plan contains all approved units, and invocation filters select only matching units for the current execution.

### Optional
None

## Integration Issues (T-04)

### Approved
1. Record the private comparison directory on successful attempts (important). Each accepted catalog replay and both accepted comparison arms omitted the DM-9 comparison directory. The switch comparison and isolation proof otherwise passed. The autonomous run approved an additive repair and froze its scope to the attempt layout, preserving mismatch diffs and offline check behavior. Resolved by reviewed T-04e. The exact independent integration replay passed for all seven accepted attempts.

### Deferred
None
