spec_path: .ai/specs/029-test-suite-optimization.md
contract_version: 0.9.0
flow: full

## Phases
- discovery: complete
- execution: not-started
- validation: not-started

## Task Analysis
→ archived to state-archive.md

### Assumptions
- Task tier → `flow: full — gate: 1fail 2fail 3fail 4pass` (far more than 3 files; new invariants: ceiling guard and coverage baseline; behaviour change to the shipped contract validator; no schema or migration) (source: `protocol-quick-flow-gate → ## The escalation gate`).
- Phase scope → single-phase spec (no `## Phase N` headings); task directory `.ai/tasks/todo/task-029-test-suite-optimization` (source: `contract-spec-phases → ## Multi-Phase Spec Rules`).
- Base revision → the worktree base `af4596d` replaces the spec's verification revision `1c048be` for citations; only capture and finalization suites changed in between, so C-7 method counts for U-12 and U-19 may differ and are re-counted by the profile (source: `git diff --stat 1c048be..af4596d`).
- DM-5 evidence for prerequisite review records (REQ-20 last sentence) → the validator results file and group logs (REQ-43a) land before the controller and lint prerequisites, so their review records can carry DM-5 records before and after; for the REQ-43a change itself, "before" is the parent revision's stdout result lines (status and description equal what DM-5 records), "after" is the DM-5 file plus byte-identical stdout (source: REQ-20, DM-5 definition, `scripts/validate-contracts.sh:589–613`).
- Evidence location → DM-5 before/after files and stress or measurement evidence are committed under `docs/analysis/` beside the dated records, following the 2026-12-02 context-tiering JSON evidence precedent; the independent review record is the Validator's verdict in this task's validation record, which DM-4 allows (source: `docs/analysis/2026-12-02-context-tiering-*.json`; DM-4 review record definition).
- `approval_reference` in `scripts/test-coverage-baseline.json` → never names an `.ai/` path; it names the stack pull request review or comment URL when one exists, otherwise a tracked `docs/` record that quotes the reviewer's verdict (source: `.ai/principles/architecture.md → P8`; DM-4 allows a URL or a tracked path).
- Order of the parallel scheduler → after the baseline profile, as the spec's implementation order hints and because unit-level parallelism is listed among the optimization levers that REQ-45 requires a baseline record before; the sequential forms of AC-29, AC-30, AC-31 and AC-33 are tested with the runner core and their concurrent clauses with the scheduler (source: spec Notes → Implementation order and lever table; REQ-45).
- Process ownership before the profile → per-unit `user_seconds`/`system_seconds` and `peak_tree_rss_mib` (REQ-64) are required content of the REQ-45 record, so isolation, attribution and RSS sampling land in the runner core (source: REQ-45, REQ-64, REQ-36 "with isolation").
- Validator memory at four slots → the profile records the validator's sequential peak as provisional; the validator concurrency work runs `run-tests.sh --only contract-validator --jobs 4` and updates the budget table, which AC-41 checks on the final record (source: REQ-46 update clause; AC-41).
- Profile leaf RED → smoke level observed through the runner's own validating commands (for example `--compare-coverage` exiting 2 on the missing baseline); no committed RED test, because any failing test in a unit source at the baseline revision blocks REQ-20's every-unit-passed condition (source: `contract-tdd-tests → ## Test-level gate`; REQ-20).
- "Merged" in REQ-20, REQ-45 and REQ-46 → the order in which commits enter the strictly sequential branch stack; the stack is expected to be integrated with merge commits as earlier deliveries were, which keeps the baseline `revision` commit reachable (source: `.ai/memory/state.md → ## Known conditions` "integrated in dependency order using merge commits"; ADR-0005).
- REQ-51 outcome → if 10 consecutive loaded runs pass, no code changes and the leaf records evidence only (`atomic-tests: n-a` with justification); a failure first commits a reproduction for the identified cause, then the fix; the stress is repeated on the delivery revision for the acceptance record (source: REQ-51, AC-44, REQ-57).
- CPython 3.11 for AC-46 → provisioned with `mise install python@3.11` outside any measured run; unavailable provisioning fails AC-46 and is reported as a blocker, never skipped (source: spec A-34).
- Interpreters during the run → suites run with `MISE_PYTHON_VERSION=3.12.16` or through the provisioned virtual environments with `pytest` (3.12: `…/scratchpad/pytest-venv/bin/python`; 3.14: `…/scratchpad/venv314/bin/python`, both under the orchestrating session's scratchpad); the scratchpad can be wiped, so a lost venv is recreated by the spec A-35 procedure (source: memory "mise python shim", "Scratchpad wiped"; spec A-35).
- Heavy-run policy → never run two heavy suites at once; the full contract validator (about 20–25 min) runs alone; it is run where a leaf changes the validator, a file under `tests/` or ledger-pinned documentation, where a criterion requires a complete run (DM-5 before/after, profile, AC-55, acceptance), and once on the final tree; runner-only leaves rely on `scripts/check-run-tests.py` and focused checks (source: `.ai/context/runbook.md:28`; owner memory 2026-12-03 "avoid redundant full-validator runs until spec 029 is delivered" and 2026-11-18 "run the complete validator once a subtask is GREEN").
- Acceptance record commit → the measured revision is the delivery tree; the record commit adds only `docs/analysis/<date>-test-suite-acceptance.md`, its evidence, its index line and, when values differ, refreshed measured numbers in the documentation; documentation-only changes do not alter unit work, and the leaf's own validator run re-checks correctness (source: REQ-55, REQ-57; `.ai/principles/coding.md → Documentation` "numbers updated in the same change").
- Decision points where the run stops and reports the profile to the owner → (1) the profile's budget table cannot plan a makespan ≤ 720 s per reference interpreter without a `removed`, `skipped`, `count-reduced` or `unit-removed` change; (2) after the levers, a parallel measurement on a quiet host still exceeds 900 s under either interpreter with no lever left that avoids owner approval; (3) the acceptance series cannot reach three consecutive qualifying passes without such a change. Independently reviewed `reduced-scale` and `clock-injected` changes do not need that stop (source: spec Edge Cases last row; Notes "If the ceiling cannot be met …"; D-05).
- Frozen-inventory discipline → every leaf that edits the validator or a shell/Python file under `tests/` re-pins the source guard by the fixture README procedure in the same change, records outer-result changes as schema-2 amendments and refreshes moved identity-ledger rows (source: REQ-44; C-5; `tests/fixtures/validator-runtime/README.md`; `.ai/principles/coding.md → Documentation`).
- Shared files → this worker writes only the task directory; the provisional ADR, `.ai/memory/state.md` and `.ai/memory/architecture.md` updates are returned as deltas for the Orchestrator, and the delivery ADR of REQ-56 is likewise applied by the Orchestrator from the documentation leaf's delta (source: `contract-orchestration-state → ## Shared-file discipline`).
- Run logging → this Discovery runs as a `/spec-run` worker; the parent owns the run log, so no independent discovery run is opened (source: `/discovery → ## Run Logging` "A parent-owned run uses the parent's routing").

- Orchestrator capability guard → the always-on records declare `sub-agents`, `agent-messaging` and `git` as `state: unknown` (no versioned verification), which the `/spec-run` Guard treats as a stop; the orchestrating session had already spawned workers, continued a retained worker by message across three rounds and run git on 2026-12-03, so the owner's explicit request to run `/spec-run` proceeds on that observed session evidence; the records themselves stay `unknown` (source: owner request of 2026-12-03; observed session tools).
- Checkpoint route → manual (`ORCHESTRAIL_CONTROLLER_STEP=off`), because this delivery changes `scripts/controller-step.py` itself (REQ-52) (source: `contract-checkpoint-manual → ## Manual route`).
- Model selection → empty model intent for every leaf; every worker is a session-default worker without a model override or identity claim (source: `/spec-run` Step 2 default-worker path).

## Open Questions (batch)
None

## Decomposition
- decomposition: complete
- subtasks: T-01, T-01a, T-01b, T-01c, T-01d, T-01e, T-02, T-02a, T-02b, T-03, T-04, T-04a, T-04b, T-05, T-06, T-07, T-07a, T-07b, T-08, T-09, T-09a, T-09b
- composites: T-01 (T-01a, T-01b, T-01c, T-01d, T-01e); T-02 (T-02a, T-02b); T-04 (T-04a, T-04b); T-07 (T-07a, T-07b); T-09 (T-09a, T-09b)

## Subtask Progress

[composite] T-01 | Sequential test runner | rollup: not-started | integration-validation: not-started
  children: T-01a, T-01b, T-01c, T-01d, T-01e
  blocker: none
  notes: classifier — S2=5, S5=5: definition, bootstrap, execution/reporting, process ownership and ceiling/host each have their own verifiable done-state and AC cluster; nested as Type 2

T-01a | Test-set definition, launcher and completeness guard | atomic-tests: not-started | atomic-execution: not-started | atomic-validation: not-started
  last_action: created by discovery-decompose
  branch: feat/test-set-definition
  base_branch: main
  base_commit: af4596d24fcad9a031a92c85086163775c8a1fdf
  target_files: scripts/run-tests.sh, scripts/run-tests.py, scripts/test-set.json, scripts/check-run-tests.py
  blocker: none
  notes:

T-01b | Unit bootstrap | atomic-tests: not-started | atomic-execution: not-started | atomic-validation: not-started
  last_action: created by discovery-decompose
  target_files: scripts/run_tests_unit.py, scripts/check-run-tests.py
  blocker: none
  notes:

T-01c | Sequential execution and reporting | atomic-tests: not-started | atomic-execution: not-started | atomic-validation: not-started
  last_action: created by discovery-decompose
  target_files: scripts/run-tests.py, scripts/check-run-tests.py
  blocker: none
  notes:

T-01d | Process ownership and watchdogs | atomic-tests: not-started | atomic-execution: not-started | atomic-validation: not-started
  last_action: created by discovery-decompose
  target_files: scripts/run-tests.py, scripts/check-run-tests.py
  blocker: none
  notes:

T-01e | Wall clock, host facts, conditions and ceiling verdicts | atomic-tests: not-started | atomic-execution: not-started | atomic-validation: not-started
  last_action: created by discovery-decompose
  target_files: scripts/run-tests.py, scripts/check-run-tests.py
  blocker: none
  notes:

[composite] T-02 | Coverage invariant tooling | rollup: not-started | integration-validation: not-started
  children: T-02a, T-02b
  blocker: none
  notes: classifier — S2=2, S5=2: the static inventory (AC-18) and baseline writing/comparison/history (AC-19–AC-22, AC-52, AC-56) are separately verifiable; nested as Type 2

T-02a | Static test inventory | atomic-tests: not-started | atomic-execution: not-started | atomic-validation: not-started
  last_action: created by discovery-decompose
  target_files: scripts/run-tests.py, scripts/check-run-tests.py
  blocker: none
  notes:

T-02b | Coverage baseline writing, comparison and history guard | atomic-tests: not-started | atomic-execution: not-started | atomic-validation: not-started
  last_action: created by discovery-decompose
  target_files: scripts/run-tests.py, scripts/check-run-tests.py
  blocker: none
  notes:

T-03 | Validator results file, group logs and opt-in timing | atomic-tests: not-started | atomic-execution: not-started | atomic-validation: not-started
  last_action: created by discovery-decompose
  target_files: scripts/validate-contracts.sh, tests/fixtures/validator-runtime/inventory-amendment.json, tests/fixtures/validator-runtime/source_guard.py, tests/fixtures/validator-runtime/source_guard_exceptions.json, .ai/tasks/completed/task-002-git-source-of-truth/state.md, scripts/check-run-tests.py, docs/analysis/<date>-test-suite-prerequisite-results/
  blocker: none
  notes:

[composite] T-04 | Baseline prerequisites | rollup: not-started | integration-validation: not-started
  children: T-04a, T-04b
  blocker: none
  notes: classifier — S2=2, S5=2: the controller helper repair (AC-46) and the lint suite contention check (AC-44) are independent components jointly required by the baseline; nested as Type 2

T-04a | Controller helper under Python 3.11 and later | atomic-tests: not-started | atomic-execution: not-started | atomic-validation: not-started
  last_action: created by discovery-decompose
  target_files: scripts/controller-step.py, scripts/check-controller-step.py, docs/analysis/<date>-test-suite-prerequisite-results/
  blocker: none
  notes:

T-04b | Lint suite under CPU contention | atomic-tests: not-started | atomic-execution: not-started | atomic-validation: not-started
  last_action: created by discovery-decompose
  target_files: scripts/check-lint-instructions.py, docs/analysis/<date>-test-suite-prerequisite-results/
  blocker: none
  notes:

T-05 | Baseline profile, budget and coverage baseline | atomic-tests: not-started | atomic-execution: not-started | atomic-validation: not-started
  last_action: created by discovery-decompose
  target_files: scripts/test-conditions.json, scripts/test-coverage-baseline.json, scripts/test-set.json, docs/analysis/<date>-test-suite-baseline.md, docs/analysis/<date>-test-suite-baseline/, docs/README.md
  blocker: none
  notes:

T-06 | Parallel scheduling and sharding | atomic-tests: not-started | atomic-execution: not-started | atomic-validation: not-started
  last_action: created by discovery-decompose
  target_files: scripts/run-tests.py, scripts/check-run-tests.py, scripts/test-set.json
  blocker: none
  notes:

[composite] T-07 | Validator acceptance concurrency | rollup: not-started | integration-validation: not-started
  children: T-07a, T-07b
  blocker: none
  notes: classifier — S2=2, S5=2, S4=true: the scheduler core proven on stub groups (AC-35, AC-37, AC-50, AC-51) and its integration with the 37 real groups (AC-36, AC-38, AC-40) are separately verifiable; nested as Type 2

T-07a | Acceptance scheduler core | atomic-tests: not-started | atomic-execution: not-started | atomic-validation: not-started
  last_action: created by discovery-decompose
  target_files: scripts/validate-contracts.sh, scripts/check-run-tests.py, tests/fixtures/validator-runtime/inventory-amendment.json, tests/fixtures/validator-runtime/source_guard.py, tests/fixtures/validator-runtime/source_guard_exceptions.json
  blocker: none
  notes:

T-07b | Validator integration of the scheduler | atomic-tests: not-started | atomic-execution: not-started | atomic-validation: not-started
  last_action: created by discovery-decompose
  target_files: scripts/validate-contracts.sh, scripts/check-run-tests.py, tests/fixtures/validator-runtime/inventory-amendment.json, tests/fixtures/validator-runtime/source_guard.py, tests/fixtures/validator-runtime/source_guard_exceptions.json, .ai/tasks/completed/task-002-git-source-of-truth/state.md, docs/analysis/<date>-test-suite-baseline.md, scripts/test-set.json
  blocker: none
  notes:

T-08 | Suite optimization levers and budget verification | atomic-tests: not-started | atomic-execution: not-started | atomic-validation: not-started
  last_action: created by discovery-decompose
  target_files: scripts/test-set.json, tests/golden-runs.py, scripts/check-inventory-amendment.py, tests/git-rails.sh, scripts/check-capture-output.py, scripts/validate-contracts.sh, scripts/test-coverage-baseline.json, tests/fixtures/validator-runtime/, docs/analysis/<date>-test-suite-baseline.md
  blocker: none
  notes: target files are candidates; the baseline budget's lever plan determines the actual set

[composite] T-09 | Documentation, decision record and acceptance | rollup: not-started | integration-validation: not-started
  children: T-09a, T-09b
  blocker: none
  notes: classifier — S2=2, S5=2: documentation with the decision record (AC-47) and the acceptance measurement (AC-48, AC-55) are separately verifiable; nested as Type 2

T-09a | Documentation and decision record | atomic-tests: not-started | atomic-execution: not-started | atomic-validation: not-started
  last_action: created by discovery-decompose
  target_files: .ai/context/runbook.md, scripts/README.md, docs/USAGE.md, docs/GOLDEN-RUNS.md, scripts/check-run-tests.py, .ai/tasks/completed/task-002-git-source-of-truth/state.md
  blocker: none
  notes: the ADR file, its index row and the ADR-0018 status line are returned as a delta for the Orchestrator

T-09b | Acceptance measurement and record | atomic-tests: not-started | atomic-execution: not-started | atomic-validation: not-started
  last_action: created by discovery-decompose
  target_files: docs/analysis/<date>-test-suite-acceptance.md, docs/analysis/<date>-test-suite-acceptance/, docs/README.md, .ai/context/runbook.md, scripts/README.md, docs/USAGE.md, docs/GOLDEN-RUNS.md
  blocker: none
  notes:

## Model Selection

selection: complete
provider: anthropic (Claude Code session; the Orchestrator spawns workers through its sub-agent tool)
mode: session default for every leaf — conservative path following the recorded precedent of the bounded-output task (same orchestrating session lineage); the helper wrote empty `Model (Claude)` and `Model (Codex)` columns, and no model identity is written to either
catalog: ~/.config/orchestrail/model-catalog.md
catalog_refreshed: 2026-11-09 (dated notice, 24 days old)
support: unknown — exact identities, context windows and tool bounds of candidate workers were not directly observed on 2026-12-03 (the sub-agent tool exposes only the aliases sonnet, opus, haiku and fable); every catalog model is `harness-unavailable`
fallback: owner configuration names only `openai/gpt-6.1-terra` with effort `high` (quality 4); it is cross-provider for the Claude column and below quality floor 5 of T-01b, T-01d, T-02b, T-03, T-05, T-07a, T-07b and T-08 (helper status `stopped`); for the other leaves the helper returns it as preliminary
recovery: add an Anthropic fallback profile (and a quality-floor-5 profile) to `~/.config/orchestrail/model-fallback.json`, or record observed worker identities, then rerun bulk `/discovery-select-model`
economics: no qualified comparable-task cost evidence; `cost_comparisons` empty
actual execution identity and effort: unobserved
- T-01a: session default; the helper's preliminary fallback `openai/gpt-6.1-terra` is not written to the Claude column (floor 2, no hard category, traits heavy-reasoning; scores C3 A2 V2 R3 Ver3 Crit2 RW2), reasoning recommendation high (owner-configured fallback effort; preliminary, support unverified), description_sha256: 39321781283bd434ca3f517abf36379ae00e5689c61446785d05ab015b961ee0, row_sha256: af5122838be02801bb4492471d5834a34828b6b74128a90061a8db07076f279d
- T-01b: session default, no verified or preliminary recommendation (floor 5, `core-invariant`, traits heavy-reasoning; scores C4 A2 V2 R4 Ver3 Crit3 RW3; helper status `stopped`: the configured fallback is below the floor and every Anthropic candidate is `harness-unavailable`), reasoning recommendation high (owner-configured fallback effort; preliminary, support unverified), description_sha256: 71a547286de3bf83bd6b6b28fc0f962ead3bacbb684d1509b0481247b0c33f96, row_sha256: 0dbf71b50cdaa63e68cb0bb6e0a9a02964b7a62e3b6743fd6feacde4cf5ac002
- T-01c: session default; the helper's preliminary fallback `openai/gpt-6.1-terra` is not written to the Claude column (floor 3, no hard category, traits heavy-reasoning; scores C4 A2 V3 R3 Ver3 Crit3 RW3), reasoning recommendation high (owner-configured fallback effort; preliminary, support unverified), description_sha256: 13d42f808ea8decc81fe36c1c4a1a7190b943b808deae1a5fea17d1e2fd8d191, row_sha256: e804450ac4509ca16a8d2b94d8440f794d238294e9b11579014f476adc8419a1
- T-01d: session default, no verified or preliminary recommendation (floor 5, `high-blast-radius`, traits heavy-reasoning; scores C5 A2 V3 R4 Ver3 Crit3 RW4; helper status `stopped`: the configured fallback is below the floor and every Anthropic candidate is `harness-unavailable`), reasoning recommendation high (owner-configured fallback effort; preliminary, support unverified), description_sha256: 70c40b62f285cf293cdfcf3af248f1ab8f7934db6424bb5647b4f7b83c4a8f51, row_sha256: dd3729580c9949cc7a5c50bab9f683b8c10dd3eb115e5ec970ed76e235491cf9
- T-01e: session default; the helper's preliminary fallback `openai/gpt-6.1-terra` is not written to the Claude column (floor 3, no hard category, traits heavy-reasoning; scores C3 A2 V2 R3 Ver4 Crit3 RW2), reasoning recommendation high (owner-configured fallback effort; preliminary, support unverified), description_sha256: 29746e34e7c925f7a8859e1b78f30b6554c2b3dd33457bbd82954031eff3c8f0, row_sha256: ea974e96d899239fae5bc71eee46349152a4cb81b18b5130abc8123184b07dd1
- T-02a: session default; the helper's preliminary fallback `openai/gpt-6.1-terra` is not written to the Claude column (floor 3, no hard category, traits heavy-reasoning; scores C3 A2 V2 R3 Ver4 Crit3 RW2), reasoning recommendation high (owner-configured fallback effort; preliminary, support unverified), description_sha256: 34c8fa7db5a021792fb81bace38367d4afa7401f64ee903eb88192250678be35, row_sha256: 6fc76ab9b3a41d09c8d55432fcec3651d78efc9d093dddbf40bc3a9d6b13ea25
- T-02b: session default, no verified or preliminary recommendation (floor 5, `core-invariant`, traits heavy-reasoning; scores C4 A2 V3 R4 Ver3 Crit4 RW3; helper status `stopped`: the configured fallback is below the floor and every Anthropic candidate is `harness-unavailable`), reasoning recommendation high (owner-configured fallback effort; preliminary, support unverified), description_sha256: 4dd9eeefba6cffce97dc6de85d0e567ee07a188fdc5d0bc3c9f508476841b6f0, row_sha256: 9ac3716470b7fc14b9b047bde521a04ba87ffe5696d6acbc6ab15f4ff21f19b7
- T-03: session default, no verified or preliminary recommendation (floor 5, `core-invariant`, traits heavy-reasoning; scores C4 A3 V4 R4 Ver3 Crit4 RW4; helper status `stopped`: the configured fallback is below the floor and every Anthropic candidate is `harness-unavailable`), reasoning recommendation high (owner-configured fallback effort; preliminary, support unverified), description_sha256: 8114fc20d1fc8515c748f069e9296222c1318301beb31d840c586ce9dc1405fd, row_sha256: 155b4cf38d74dc3d4809df960caa5f0c122049b88f6bf39a751c9c37f902dc30
- T-04a: session default; the helper's preliminary fallback `openai/gpt-6.1-terra` is not written to the Claude column (floor 2, no hard category, no trait; scores C2 A1 V2 R2 Ver4 Crit2 RW2), reasoning recommendation high (owner-configured fallback effort; preliminary, support unverified), description_sha256: ac98cf3a5f43133ea4cb91e2eb8651f64b879c47784159eaf11192d3d05fe72c, row_sha256: d02da0457093b6ed6ec54caeeab4660168b25834bbeb4df8f5d3926ec4f0a6a6
- T-04b: session default; the helper's preliminary fallback `openai/gpt-6.1-terra` is not written to the Claude column (floor 3, no hard category, traits heavy-reasoning; scores C3 A3 V2 R3 Ver3 Crit2 RW2), reasoning recommendation high (owner-configured fallback effort; preliminary, support unverified), description_sha256: ce2995d9c515b02603eca9e35c0a9f73d61ae17dd92375a427580f68229235bd, row_sha256: 09642721b8f46111d4fb21f7a2637725920a63958a1d8a132858950bfbaf812b
- T-05: session default, no verified or preliminary recommendation (floor 5, `architecture`, `core-invariant`, traits heavy-reasoning; scores C4 A3 V4 R4 Ver2 Crit4 RW4; helper status `stopped`: the configured fallback is below the floor and every Anthropic candidate is `harness-unavailable`), reasoning recommendation high (owner-configured fallback effort; preliminary, support unverified), description_sha256: f4715aa9267829bc4b2516f3a062ea175e4efeb1e0dd98dc083f041275ef523c, row_sha256: d378469bed79da8b78e21fbfb770cd0c9190cff44ec9b7d50b35b9cc1554f430
- T-06: session default; the helper's preliminary fallback `openai/gpt-6.1-terra` is not written to the Claude column (floor 3, no hard category, traits heavy-reasoning; scores C4 A2 V3 R4 Ver3 Crit3 RW3), reasoning recommendation high (owner-configured fallback effort; preliminary, support unverified), description_sha256: 0712a6d4df2199c12b40ffb7d29996fa9d84bdf8409a6832a15a54ba7df656a1, row_sha256: 77e2e39bd846cf91e6a0ff9e7ecb439ed1bc046ea3eeab3a5e14993695f669bf
- T-07a: session default, no verified or preliminary recommendation (floor 5, `core-invariant`, `high-blast-radius`, traits heavy-reasoning; scores C5 A3 V4 R5 Ver3 Crit4 RW4; helper status `stopped`: the configured fallback is below the floor and every Anthropic candidate is `harness-unavailable`), reasoning recommendation high (owner-configured fallback effort; preliminary, support unverified), description_sha256: 19f88376def0e3868f4df0f576b6292e0218ecf11f2561138e34b54b63022391, row_sha256: cad2911e8ee72810a411f922fa3d5e6e1da5b82b28b9d4446c42feee0f59b626
- T-07b: session default, no verified or preliminary recommendation (floor 5, `core-invariant`, traits heavy-reasoning; scores C5 A3 V4 R5 Ver3 Crit4 RW4; helper status `stopped`: the configured fallback is below the floor and every Anthropic candidate is `harness-unavailable`), reasoning recommendation high (owner-configured fallback effort; preliminary, support unverified), description_sha256: 5406c4fc81a843f5ee85b1d8f7dd5b0c70bde59d49dac520d6fc83a7d73a6dd5, row_sha256: 4e864be549f0c27b1ec91bea04d212a5783a8cfb612a30d53bf9465a715a8fe8
- T-08: session default, no verified or preliminary recommendation (floor 5, `core-invariant`, traits heavy-reasoning; scores C4 A4 V4 R4 Ver3 Crit4 RW4; helper status `stopped`: the configured fallback is below the floor and every Anthropic candidate is `harness-unavailable`), reasoning recommendation high (owner-configured fallback effort; preliminary, support unverified), description_sha256: e7ae4e193da902a3b00cfef69619720fe7c9284cd05f79c90453c52f3fa19432, row_sha256: ccfe800637ae0534c414ee0e85ebb2595ab4c5cb0e11d026dbfabd042283e3fb
- T-09a: session default; the helper's preliminary fallback `openai/gpt-6.1-terra` is not written to the Claude column (floor 2, no hard category, no trait; scores C2 A2 V3 R2 Ver4 Crit2 RW2), reasoning recommendation high (owner-configured fallback effort; preliminary, support unverified), description_sha256: 00388e350d177863b474ea86e87b3290e723b593d9c1811e2774a088f5fb16f2, row_sha256: 84465a99a7fa79683aa471b113d2d098d08ba761b668ef404a056e0467e463b0
- T-09b: session default; the helper's preliminary fallback `openai/gpt-6.1-terra` is not written to the Claude column (floor 3, no hard category, traits heavy-reasoning; scores C3 A2 V3 R3 Ver2 Crit3 RW3), reasoning recommendation high (owner-configured fallback effort; preliminary, support unverified), description_sha256: 28564ada5868ce524baf5f9e185d4e30a2427e0bc5a43cac9cd19439551bb2ea, row_sha256: 3f20ac617189cd82b7e6fa62139c4cbe9d74f19ed2002bc6c40a364de472c89d

## Solution Design

### Variants
→ archived to state-archive.md

### Decision
Variant 1. It is the only variant that satisfies the spec's requirements as written (REQ-01–REQ-67, C-1–C-8) while leaving `scripts/sync.sh` and the validator's existing contract unchanged; it follows the launcher pattern of `scripts/measure-context.sh`, the standalone-suite placement of ADR-0029 Decision 3 and the bounded-concurrency design of ADR-0018 Decisions 2–3 with D-02's timing; and it makes the owner's stop condition explicit at three decision points (T-05 step 8, T-08 step 9, T-09b step 7). Decomposition: nine top-level subtasks, seventeen leaves, executed strictly sequentially in plan order.
adr: triggered (new runner and its placement, coverage invariant, ceiling guard D-01/D-04, validator concurrency and timing D-02, interpreter policy D-06, reduced-scale rule D-05) — no provisional record during Discovery because `.ai/adr/` is an Orchestrator-owned shared file; T-09a returns the Accepted ADR required by REQ-56 (next free number, currently 0037) and the ADR-0018 status change as a delta for the Orchestrator.
design-basis: v1 local:adr/index.md=8f35d5c2185b96927c73e02b64057d9db3137ac3e88af0a14b465c3536604f14; local:principles/architecture.md=0d3c81b3aa7c0a3bae451ddfbb9701e8e8c5bf261f5c1197b255e95118a783c8; local:principles/coding.md=b5cf4c24c7b142ec9226198cb663dfc2692881c76d2deb90fb41a29019215d93; local:principles/domain.md=14eca00aa079726365a2113a71669c9cea85a93850ae6c54d4179631ee503fdf; spec:029-test-suite-optimization.md=06c99502808c49f10f2fff2cf2bd81900c054db8269f2efc5ca6bd324da046c8

### Scope
#### In
- Test-set definition, completeness guard, launcher, engine and unit bootstrap (REQ-01–REQ-12, REQ-59).
- Ceiling measurement, verdicts, busy-host warning and host record (REQ-13–REQ-17, REQ-66, REQ-67).
- Coverage invariant: records, static inventory, baseline, comparison, approved changes, history guard, automatic comparison, review obligation (REQ-18–REQ-23, REQ-62, REQ-63, REQ-65).
- Runner scheduling, isolation, attribution, signals, watchdogs, sharding, sequential fallback, tree RSS (REQ-24–REQ-37, REQ-64).
- Validator concurrency and timing under the frozen inventory, guard and ledger (REQ-38–REQ-44, REQ-60, REQ-61).
- Profile, budget and levers (REQ-45–REQ-50, REQ-53, REQ-54); prerequisite repairs (REQ-51, REQ-52).
- Documentation, ADR, acceptance record and unchanged sync preflight (REQ-55–REQ-58).
#### Out
- Cross-run result reuse and scoped check selection (spec 017); pipeline, agent or worktree parallelism (spec 027).
- Spec 008's identity-scan read-error correction; remote CI, containers, the Docker git matrix, paid or live golden runs, deployment.
- Changes to `scripts/sync.sh`, the runbook `test:`/`lint:`/`build:` keys, the 3.11 Python floor, migration to pytest, third-party dependencies other than `pytest` for the golden suite.
- Per-test wall-time assertions; retries; medians of runs.

### Rejected
→ archived to state-archive.md

### Off-limits
- `scripts/sync.sh` must not change (`git diff 1c048be -- scripts/sync.sh` stays empty).
- The runbook `## Commands` keys `test:`, `lint:` and `build:` keep their current values.
- No test is deleted, skipped, sampled, renamed or weakened, and no assertion, table row, `subTest` parameter set or work-determining literal is reduced, without a REQ-22-complete approved change of the permitted kind.
- No `removed`, `skipped`, `count-reduced` or `unit-removed` change is made without the owner's approval; the run stops and reports instead.
- No byte before the warning call at `scripts/validate-contracts.sh:583` changes.
- No new exception in the nested-run guard admits a complete contract validator run.
- No third-party dependency other than `pytest` for the golden suite; no change to the Python 3.11 minimum.
- No result reuse across test runs except interpreter bytecode removed by a cold start.
- No retry of a failed, timed-out or crashed unit, shard or acceptance attempt.
- No wall-time assertion inside an individual test; watchdogs stay watchdogs.
- No planning identifier, `.ai/` path or tool attribution in product files, commit messages, branch names or pull requests.
- No edit of deployed copies under `~/.claude` or `~/.codex`; no write by the runner outside its run directory and lock.
- No heavy suite runs concurrently with another heavy suite on the host during delivery measurements.

### Invariants
- Every unit of `scripts/test-set.json` runs exactly once per full test run and no unit or test executed before the change disappears from a full run.
- The coverage baseline is committed before any later change to a unit source, a file under `tests/` or the contract validator, and every later baseline version keeps every committed identity, count and approved change unless a complete approved change permits otherwise.
- The contract validator's stdout with one job equals its stdout with four jobs byte for byte, and its no-argument command, summary block, exit rule and every focused flag keep their behaviour.
- Every edit to the validator or to a shell or Python file under `tests/` carries its schema-2 amendment (for outer-result changes), a reviewed source-guard re-pin and refreshed identity-ledger rows in the same change.
- The validator, oracle, characterization, warning, nested-guard and identity suites pass on every leaf that touches their inputs.
- Fixture tests coordinate through handshake files, never timing, and fixture runs execute in their own temporary git checkouts.
- Each leaf's tests are written and observed RED before implementation, except where the leaf's Test Plan records a justified smoke or `none` level.

### Acceptance Criteria
- AC-01: every DM-1 violation makes `run-tests.sh` exit 2 naming `scripts/test-set.json`, the JSON path and the rule, with no unit started.
- AC-02: `run-tests.sh --list` prints exactly U-01–U-19 in order with the budget table's slots and shards, and `excluded` holds exactly `scripts/audit-git-matrix/run.sh`.
- AC-03: the completeness test fails naming an extra `scripts/check-*.py` or an unreferenced top-level `tests/*.py` and passes after a unit, exclusion or validator reference is added.
- AC-04: a fixture run with one failing unit leaves exactly one line in each unit's counter file.
- AC-05: a missing source, a 3.10 interpreter or a missing required `pytest` exits 3 with the matching `ERROR:` line (and provisioning line) and starts no unit.
- AC-06: a unit sees the virtual-environment prefix of `ORCHESTRAIL_TEST_PYTHON`, the report's `interpreter.path` equals it, and a relative value exits 2.
- AC-07: unit statuses `pass`, `fail`, `missing-dependency`, `empty`, `error` and `timeout` are assigned as specified, and a non-Linux platform exits 3 with `ERROR: Linux is required`.
- AC-08: stdout holds only the C-3 block with results in test-set order, and stderr holds the progress lines.
- AC-09: every `report.json` validates against DM-3 and its absolute path is the summary's `Report:` value.
- AC-10: a failing unit's last 60 lines follow its excerpt header and the run directory remains.
- AC-11: every C-2 outcome yields its exit code with the specified precedence.
- AC-12: a held lock makes a second run in the same checkout exit 5 with the holder's pid, while a second worktree runs.
- AC-13: `wall_seconds` and `boottime_seconds` have three decimals and differ by 0 to 1.000 s.
- AC-14: wall times 900.001, 900.000, 810.001 and 810.000 s on quiet and busy reference hosts produce exactly the verdicts, stderr lines and exit codes of spec AC-14.
- AC-15: each REQ-16 condition yields its verdict and reason, exit depends only on units and coverage (SIGINT exits 130), and the sequential banner appears twice.
- AC-16: `reference`, `quiet`, `cold_start` and foreign-process counts follow DM-1 and the definitions, run descendants never count, and a foreign suite appearing mid-run turns `quiet` false.
- AC-17: coverage records hold normalized unittest outcomes, one record per check unit and per DM-5 line, and validator inner counts 7 and 2 for the fixture.
- AC-18: `--static-inventory` lists every fixture method in DM-4 identity forms with correct labels and skip markers without running any test.
- AC-19: `--write-baseline` writes a DM-4 baseline only from a clean passing full report of `HEAD` (refusing otherwise), and the delivery history commits the baseline before every later change to a unit source, `tests/` or the validator, with the review records of the REQ-43a, REQ-51 and REQ-52 changes holding before/after DM-5 records and test counts.
- AC-20: `--compare-coverage` reports each REQ-21 violation kind, accepts equivalent `--jobs 1` and `--jobs 3` reports, and relaxes only DM-7 conditional identities within `max_extra_skips`, treating `unknown` as differing and evaluating conditions in the unit environment.
- AC-21: incomplete or wrongly approved records exit 2 naming the index, and complete owner `removed` and `reduced-scale` records by either approver are accepted.
- AC-22: a baseline unit missing from the test set is `unit-missing` unless a complete `unit-removed` change exists.
- AC-23: invalid `--jobs` or `ORCHESTRAIL_TEST_JOBS` values exit 2 naming the source, 1000 clamps to 64, and affinity 6 with a 2-CPU quota defaults to 2.
- AC-24: running slots never exceed `jobs`, and the validator unit receives its effective slots in `ORCHESTRAIL_TEST_JOBS`.
- AC-25: an exclusive unit never overlaps another unit, and units sharing a resource token never overlap.
- AC-26: memory admission keeps the sum of running `memory_mib` within 80 % of `MemAvailable` unless a unit runs alone.
- AC-27: free slots start the admissible unit with the largest `expected_seconds` without waiting for running units.
- AC-28: each unit gets a distinct private `TMPDIR` removed afterwards, and `private` units get private HOME/XDG, an empty git global file and the caller's hygiene pattern path.
- AC-29: each unit's log files hold only its own lines with `--jobs 2` and `--jobs 1`, the runner's streams hold none, and results are equal.
- AC-30: marked leaked descendants stop when their unit ends, unmarked orphans stop when the run ends, `leaked_processes` counts both, and the caller's process group receives no signal.
- AC-31: SIGINT or SIGTERM stops all owned processes within 5 s, marks running units `interrupted` and unstarted units `not-run`, writes the report and exits 130 or 143.
- AC-32: a unit over its `timeout_seconds` is `timeout` while other units continue, and the run exits 1.
- AC-33: `--sequential` runs units one at a time in order without shards, passes `ORCHESTRAIL_TEST_JOBS=1` to the validator and yields `not-enforced`.
- AC-34: each test runs in exactly the shard its digest selects, the shard union equals an unsharded run, shards respect `jobs`, and unit CPU times sum over shards.
- AC-35: invalid `ORCHESTRAIL_TEST_JOBS` makes the default validator exit 2 after the warning and before any result, focused flags ignore it, and the prefix digest at `:4769` is unchanged.
- AC-36: with four jobs, result blocks appear in original order with unchanged text, excerpts and counters, and every group runs once.
- AC-37: the acceptance region starts after earlier checks, hygiene starts after every group tree ends, no group descendant survives, and SIGINT exits 130 with no summary.
- AC-38: with one job the groups run in the validator's own shell without a supervisor, and its stdout equals the four-job stdout.
- AC-39: `ORCHESTRAIL_TEST_TIMINGS=1` adds exactly one `time_ms` line per result, `ORCHESTRAIL_TEST_RESULTS` writes one DM-5 record per result and complete group logs, and stdout is otherwise unchanged.
- AC-40: oracle, characterization, warning, nested-guard and identity suites pass on the delivery revision, every amendment difference carries before, after, requirement and reason, and the guard admits no complete validator run.
- AC-41: the baseline record holds every unit's per-interpreter wall, user, system and peak RSS, validator `time_ms` and inner counts, 20 slowest tests per unit, resource and scale inventories, host facts, revision, the four-slot validator memory run, a budget with predicted makespan ≤ 720 s per interpreter, and the 10 loaded runs for any unit made non-exclusive.
- AC-42: a suite with shared setup fails in teardown when a test writes into the shared fixture and passes otherwise.
- AC-43: a second run opens no path of the first run's directory, every `clock-injected` record names a passing retained real-time test, and every scale value is unchanged or covered by a complete `reduced-scale` record.
- AC-44: the lint suite passes 10 consecutive runs under one busy loop per usable CPU, with a prior failing reproduction committed if any run failed.
- AC-45: every single-pass replacement produces byte-identical results and diagnostics on the current tree and the characterization fixtures.
- AC-46: `controller-step.py version` exits 0 under CPython 3.11, 3.12.16 and 3.14, and the controller suite passes under each reference interpreter.
- AC-47: the runbook, `scripts/README.md`, `docs/USAGE.md` and `docs/GOLDEN-RUNS.md` state the REQ-55 items without the 34–52 minute claim, the Accepted ADR records D-01–D-06, ADR-0018's status names it, and `scripts/sync.sh` is unchanged.
- AC-48: under each reference interpreter, three consecutive qualifying runs of the delivery revision exit 0 with verdict `within` or `within-margin-warning`, no coverage violation, `/usr/bin/time -v` elapsed ≤ 15:00.00 and equal unit statuses, with every attempt recorded.
- AC-49: the bootstrap matches direct execution in exit code and outermost tests for every fixture form, ignores nested runners, merges duplicate ids and preserves the import path rule.
- AC-50: a group's output replays on its own streams at its block, and a group whose worker record is missing prints `acceptance worker record missing` and makes the validator exit 1 while later groups still run.
- AC-51: an acceptance group absent from the `parallel` table never runs concurrently with another group.
- AC-52: a full run against a baseline with a newly skipped test exits 6 with the violation in the report and stdout, and `--only` performs no comparison.
- AC-53: every change that modified a test file has an independent review record containing the REQ-63 statement.
- AC-54: a unit whose two children hold 100 MiB each reports `peak_tree_rss_mib` ≥ 200.
- AC-55: complete default validator runs with one and four jobs have identical stdout without `time_ms` lines and identical results files, every group log yields inner counts, and both runs are recorded.
- AC-56: the history check and `--write-baseline --previous` fail on a later baseline version that silently drops a test, an approved change, a count or a pass outcome, pass with complete approved changes, and fail with `baseline history unavailable` without history.

### Autonomous Decision
| Variant | Simplicity | Reversibility | Codebase fit | Testability | Blast radius | Total |
|---|---|---|---|---|---|---|
| Variant 1 | 2 | 4 | 5 | 5 | 3 | 19 |
| Variant 2 | 3 | 2 | 1 | 3 | 1 | 10 |
| Variant 3 | 3 | 4 | 2 | 3 | 3 | 15 |

**Winner:** Variant 1 — the only variant meeting the specified requirements while keeping the sync preflight and the validator's existing contract unchanged, with per-step deterministic fixtures and explicit rollback.
**Anti-overengineering check:** passed — the runner and the validator scheduler are new abstractions, but each solves a current, concrete problem stated in the spec (the owner's 15-minute requirement, REQ-01–REQ-44); no element serves only a hypothetical need.
**Evidence:** spec 029 C-1–C-8 and Rejected alternatives; ADR-0018 Decisions 2–3; ADR-0020; ADR-0029 Decisions 2–3; `.ai/principles/architecture.md` P3, P7, P8; `.ai/principles/coding.md → Shell scripts`; `scripts/measure-context.sh` launcher pattern; `.ai/tasks/completed/task-008-test-suite-runtime/state.md:76–77` (failed DEBUG timing and cgroup ownership).
