spec_path: .ai/specs/completed/039-reproducible-completed-task-verification.md
contract_version: 0.9.0
flow: full

## Phases
- discovery: complete
- execution: complete
- validation: complete

- finalization: complete
## Task Analysis

→ archived to state-archive.md

### Assumptions
- Q1: owner confirmed the finalization journals of tasks 029 and 036 are genuine and authorized `export-record --authorize` for both → source: user (answer during delivery 2026-12-17).
- Q2: `/spec-sync` for archived task 036 runs inside this delivery as its own leaf; a failed criterion stops without writing (REQ-17) → source: user (answer during delivery 2026-12-17).
- Spec Decisions D-01 (tracked record, verified for completed tasks) and D-02 (outside the task directory) are binding → source: spec Decisions.
- Acceptance Criteria exist in the spec (AC-01..AC-14) → used as is (source: spec).
- Decomposition follows the spec's nonbinding hint (writer, reader, export, closure path, rule+ADR, exports, spec-sync) → to be settled in decomposition (source: spec Decisions hint).
- Execution is on macOS: the full validator takes about 27 minutes and `scripts/run-tests.sh` is Linux-only → leaf acceptance uses the targeted check scripts and `bash scripts/validate-task.sh`; the full validator runs once at the end (source: memory macos-validator-workaround).
- flow: full — gate: 1fail 2fail 3fail 4pass (more than 3 files; new invariant: record immutability and precedence; behaviour change to shipped finalization pipeline; no schema/migration). Fresh verified delivery child: full flow with the explicit route reason above (source: contract-delivery Child handoffs).

## Open Questions (batch)
None.

## Decomposition
- decomposition: complete
- subtasks: T-01, T-02, T-03, T-04, T-05, T-06, T-07, T-08, T-09

## Subtask Progress

T-01 | Record writer in finish | atomic-tests: green | atomic-execution: complete | atomic-validation: complete
  last_action: DoD met — record written before marker; no critical/important findings
  target_files: scripts/finalization_record.py, scripts/phase-finalize.py, scripts/check-finalization-record.py
  branch: feat/completed-task-finalization-record
  base_branch: main
  base_commit: 830af89d90c89694080a8fbf921bb1623fd144e8
  commits: 72837e5701bd956e7976328c0119d42eb4d4963a, f4927bbd318bd23a3f2f8a8e1f6910246e6b7034, 6c600d2cf8ef2fdf08b3add0356108fdf648da03
  pr: https://github.com/AlekseiChirkov/orchestrail/pull/374
  blocker: none
  notes:
         tdd: unit+integration — 20 tests, AC coverage AC-01, AC-02, AC-12 part 1; red digest d382ed47c675369a9280048a4b5b51cd73bfa435ab5282aafc4ead4d2ee409b9; red output: Ran 20 tests, FAILED (failures=3, errors=17)
         tdd: green output — check-finalization-record 20 OK; check-phase-finalize 196 OK; check-finalization-safety 28 OK; check-finalization-workflow 101 OK
         validation: DONE — AC-01, AC-02, AC-12 part 1 met; TDD audit clean (recordless full-review fallback, reason unavailable)
         proposals: Do Later — sweep stale temp files left by a hard kill; Optional — keep journal_revision definition consistent in export
         verification: review T-01 check none — unavailable

T-02 | Validator reads composite bindings from the record | atomic-tests: green | atomic-execution: complete | atomic-validation: complete
  last_action: DoD met — composite bindings come from the record for completed tasks; no critical/important findings
  target_files: scripts/finalization_evidence.py, scripts/finalization_record.py, scripts/check-finalization-record.py
  branch: feat/record-backed-composite-verification
  base_branch: feat/completed-task-finalization-record
  base_commit: 6c600d2cf8ef2fdf08b3add0356108fdf648da03
  commits: 9a28b018f46826d48343bfd8da868494d433e50f, 75232391ab396b0cce014ba54c5a3c5ea51ca898
  pr: https://github.com/AlekseiChirkov/orchestrail/pull/375
  blocker: none
  notes:
         tdd: unit+integration — 12 tests, AC coverage AC-03, AC-14, AC-13, AC-05 part 2, AC-06; red digest 9bac9adae0e7d78b88d39d2f5d5126ef324da341fe9af7f4f2b151ce055b2f9d; red output: Ran 32 tests, FAILED (failures=9, errors=2)
         tdd: green output — check-finalization-record 32 OK; check-phase-finalize 196 OK; check-finalization-safety 28 OK; check-finalization-workflow 101 OK; check-scoped-verification 3 failures unrelated (macOS non-UTF-8 path, shell exit code, architecture inventory 106 vs 108 owned by the rule and ADR leaf)
         validation: DONE — AC-03, AC-14, AC-13, AC-05 part 2, AC-06 met; TDD audit clean (recordless full-review fallback, reason unavailable)
         proposals: Optional — refuse a symlinked record file; narrow the no-persisted-record suffix; key the read cache on a content digest
         verification: review T-02 check none — unavailable

T-03 | Validator checks retroactive rows from the record | atomic-tests: green | atomic-execution: complete | atomic-validation: complete
  last_action: DoD met — retroactive rows checked from the record; no critical/important findings
  target_files: scripts/finalization_evidence.py, scripts/check-finalization-record.py
  branch: feat/record-backed-retroactive-checks
  base_branch: feat/record-backed-composite-verification
  base_commit: 75232391ab396b0cce014ba54c5a3c5ea51ca898
  commits: be0653ba2376986be304b95c8a5213cc509f378d, 9dc5160238c055fbd56f778b88bcacd4e8f207e2
  pr: https://github.com/AlekseiChirkov/orchestrail/pull/376
  blocker: none
  notes:
         tdd: unit+integration — 16 new tests (7 RED, 9 guards/controls), AC coverage AC-04, AC-05 first half; red digest d28998d2f07d0f30fd1437bc168fb9f5265b8a83535488d8b425371d356d1a2b; red output: Ran 48 tests, FAILED (failures=9)
         tdd: green output — check-finalization-record 48 OK; check-finalization-safety 28 OK; check-phase-finalize 196 OK; check-finalization-workflow 101 OK
         validation: DONE — AC-04, AC-05 first half met; TDD audit clean (recordless full-review fallback, reason unavailable)
         proposals: Optional — share the probe between cause and predicate; index foreign records if count grows
         verification: review T-03 check none — unavailable

T-04 | Export subcommand for earlier tasks | atomic-tests: green | atomic-execution: complete | atomic-validation: complete
  last_action: DoD met — export-record writes an exported record after the shared row check
  target_files: scripts/phase-finalize.py, scripts/finalization_record.py, scripts/check-finalization-record.py
  branch: feat/finalization-record-export
  base_branch: feat/record-backed-retroactive-checks
  base_commit: 9dc5160238c055fbd56f778b88bcacd4e8f207e2
  commits: 7c5cb126bdeeb348f4a12a332b77611c93f8891d, 330ee748f146e0d25e6d0b0242b99b6da82acabe
  pr: https://github.com/AlekseiChirkov/orchestrail/pull/377
  blocker: none
  notes:
         tdd: unit+integration — 17 tests, AC coverage AC-07, AC-12 part 2; red output: Ran 65 tests, FAILED (failures=25)
         tdd: green output — check-finalization-record 65 OK; check-finalization-safety 28 OK; check-phase-finalize 196 OK; check-finalization-workflow 101 OK (the last three ran before the final small edit to the export-only row check; revalidated by the validator)
         validation: DONE — AC-07, AC-12 part 2 met; TDD audit clean; four suites green on final code (recordless full-review fallback, reason unavailable)
         proposals: Do Later — export refuses surplus journal rows (stricter than REQ-15), decide at the export leaf for real tasks
         verification: review T-04 check none — unavailable

T-05 | Closure delta carries the record | atomic-tests: green | atomic-execution: complete | atomic-validation: complete
  last_action: DoD met — closure delta carries the finalization record; no critical/important findings
  target_files: scripts/delivery_closure.py, scripts/check-delivery-closure.py
  branch: feat/closure-carries-finalization-record
  base_branch: feat/finalization-record-export
  base_commit: 330ee748f146e0d25e6d0b0242b99b6da82acabe
  commits: 231573ec4f756cd5bfa896fe081cd94383975cae, aa6851daedfe0d9c1e60cc2e1d150033e220cb24
  pr: https://github.com/AlekseiChirkov/orchestrail/pull/378
  blocker: none
  notes:
         tdd: unit+integration — 12 tests, AC coverage AC-12 part 3; red output: Ran 21 tests, FAILED (failures=8, errors=3, macOS temp-directory teardown flake)
         tdd: green output — closure 21 OK; handoffs 16 OK; git 9, host 12, state 18, workflows 6, finalization-safety 28 OK
         tdd: test amended — check-delivery-handoffs.py expected closure path set now includes the finalization record path — REQ-20 adds it; assertion otherwise unchanged
         validation: DONE — AC-12 part 3 met; TDD audit clean (recordless full-review fallback, reason unavailable)
         verification: review T-05 check none — unavailable

T-06 | Rule text and ADR for the record | atomic-tests: green | atomic-execution: complete | atomic-validation: complete
  last_action: DoD met — record rule and ADR match the implemented behavior; no critical/important findings
  target_files: scripts/check-finalization-record.py, scripts/check-lint-instructions.py, rules/contract-git-finalization.md, rules/contract-git-finalization-evidence.md, workflows/finalization.md, workflows/deliver-spec.md, docs/USAGE.md, .ai/adr/0049-finalization-record-trust-model.md, .ai/adr/index.md, .ai/memory/architecture.md
  branch: docs/finalization-record-rule
  base_branch: feat/closure-carries-finalization-record
  base_commit: aa6851daedfe0d9c1e60cc2e1d150033e220cb24
  commits: 7126abe056584628801fb80aa88715e5015f0bc1, b40c5be40af859692ce174f157ff8de6cbc8681f
  pr: https://github.com/AlekseiChirkov/orchestrail/pull/379
  blocker: none
  notes:
         tdd: smoke — 6 checks, AC coverage AC-10; instruction-lint and ADR index have no standalone group, so the checks live in the record suite
         tdd: test amended — wording only (helper references reuse the shared constant) to satisfy the instruction lint; no assertion changed
         tdd: smoke — 6 checks, AC coverage AC-10 (REQ-18)
         tdd: red digest — AC-10 -> test_doc_rule_defines_the_record_once_under_one_heading, test_doc_rule_section_states_path_precedence_active_task_and_export_gate, test_doc_adr_exists_with_required_sections_and_is_indexed_once, test_doc_architecture_names_the_record_module_and_the_record_path, test_doc_architecture_inventory_matches_the_script_counts; guard -> test_doc_rule_text_carries_no_planning_identifier
         tdd: test amended — scripts/check-finalization-record.py — wording only to satisfy the instruction lint
         tdd: test amended — scripts/check-lint-instructions.py — the evidence-policy anchor tests read the moved section from its new rule file; the rule inventories list the new rule; no assertion weakened
         tdd: green output — record suite 71 OK, workflow suite 101 OK, safety 28 OK, deploy-skills 88 OK, doc class 6 OK, inventory test OK
         pre-existing: check-lint-instructions 1 failure (OracleContract pair, also fails at base commit on macOS); check-scoped-verification 2 failures (known)
         architecture: updated (inventory 77 rules / 108 Python files, record paragraph)
         validation: DONE — AC-10 (REQ-18) met; TDD audit clean (recordless full-review fallback, reason unavailable)
         proposals: Do Later — state the retroactive-suffix rule, the completed-task export precondition and row-source report in the record section
         open item for the final leaf: scripts/test-coverage-baseline.json lacks the 3 deploy validator checks added by the new rule
         verification: review T-06 check none — unavailable

T-07 | Exported records for tasks 029 and 036 | atomic-tests: green | atomic-execution: complete | atomic-validation: complete
  last_action: DoD met — AC-08 verified in a fresh clone without journals; no critical/important findings
  target_files: .ai/finalization-records/task-029-test-suite-optimization.json, .ai/finalization-records/task-036-delivery-bound-acceptance-evidence.json
  branch: feat/exported-finalization-records
  base_branch: docs/finalization-record-rule
  base_commit: b40c5be40af859692ce174f157ff8de6cbc8681f
  commits: a5a5569f10bce127a35e90b3cc32c4bfb50dd820
  pr: https://github.com/AlekseiChirkov/orchestrail/pull/380
  blocker: none
  notes:
         tdd: smoke — acceptance check in a clone with local main and no journals: RED before export (029: retroactive binding not authorized; 036: integration evidence is stale; both with 'no persisted record exists'); after export both PASS 'Validation evidence conforms to the finalization contract'
         export: authorized by the owner (batch Q1); 029 record sha256 023037e4574343f26609a5ff7e06293365338d300c06aba0d23ec5b9412a21c1, 036 record sha256 62b10718e4e1a7f46c24000a38335a4394fb8f0a7ee75ebd6a1aeaf1e44318d9
         validation: DONE — AC-08 met; rows equal the genuine journals (recordless full-review fallback, reason unavailable)
         verification: review T-07 check none — unavailable

T-08 | Spec Sync record for task 036 | atomic-tests: green | atomic-execution: complete | atomic-validation: complete
  last_action: DoD met — AC-09 met, validator 25 passed 0 failed; delta verified against code
  target_files: .ai/tasks/completed/task-036-delivery-bound-acceptance-evidence/state.md, .ai/specs/completed/036-delivery-bound-acceptance-evidence.md
  branch: docs/spec-sync-delivery-bound-evidence
  base_branch: feat/exported-finalization-records
  base_commit: a5a5569f10bce127a35e90b3cc32c4bfb50dd820
  commits: b6dce0435c4f85c1d453e9e20a2efeb067b9e831
  pr: https://github.com/AlekseiChirkov/orchestrail/pull/381
  blocker: none
  notes:
         tdd: smoke — validate-task before: 24 passed, 1 failed (no Spec Sync record); after: 25 passed, 0 failed
         spec-sync result: no failed criterion; 1 delta (implemented-differently: owner decision persisted as retroactive binding rows, not attestations)
         known limitation: the post-archive Spec Sync section changes the archived state, so the task's local journal integrity sub-check on the original state hash reports protected-content-changed; the full integrity call already failed on unrelated knowledge changes before
         validation: DONE — AC-09 met (recordless full-review fallback, reason unavailable); limitation extended: the spec edit also changes the spec hash so the journal requirements-changed sub-check differs too (local journal only, no consumer after archival; export-record does not call integrity)
         verification: review T-08 check none — unavailable

T-09 | Coverage baseline and acceptance run | atomic-tests: green | atomic-execution: complete | atomic-validation: complete
  last_action: execution finalized
  target_files: scripts/test-coverage-baseline.json
  branch: chore/coverage-baseline-and-acceptance
  base_branch: docs/spec-sync-delivery-bound-evidence
  base_commit: b6dce0435c4f85c1d453e9e20a2efeb067b9e831
  commits: 0f9c78dedc5150b9132730b6da9acaaae90e94b0, d9bc8931571c2222cca00924c30b4a20d1e7c042
  pr: https://github.com/AlekseiChirkov/orchestrail/pull/382
  blocker: none
  notes:
         amendment: scope extended with re-pinning the validator runtime source guard (tests/fixtures/validator-runtime/source_guard_exceptions.json and the guard manifest digest) because the integrated change modifies a pinned dependency of the classified executable reference; precedent 86c9f8e9; found by the first Linux full run (2 failing validator checks)
         re-pin reviewed: only scripts/finalization_evidence.py digest changed; no new subprocess use; guard passes; three oracle matches failures on macOS reproduce identically on the base checkout (Linux full run pending)
         linux full run on 0f9c78de (ubuntu 24.04 container): 28 units pass, 5 fail: contract-validator (oracle: frozen inventory mismatch), lint-instructions-suite, inventory-amendment, run-tests-suite (check-finalization-record.py not in scripts/test-set.json), golden-runs (13 failures; 5 also fail on base 830af89d in the same container)
         frozen inventory differences in resource test_codegraph_navigation_acceptance: finalization_evidence.py re-pinned (this change), finalization_record.py new reference (this change), check-codegraph-navigation.py drift (already on base; the 3 oracle tests fail on base)
         amendment 2: owner approved registering scripts/check-finalization-record.py in scripts/test-set.json and a frozen-inventory amendment covering this change's two differences plus the older check-codegraph-navigation drift
         inventory amendment and test-set registration applied (owner approved); oracle suite 27 OK and inventory-amendment suite 4 OK on host; remaining known failure: ValidatorRealRegionTest expects the baseline groups plus an appended codegraph group (fails on base too on macOS)
         acceptance: host bash scripts/validate-contracts.sh exit 0, Passed 917, Failed 0, Skipped 2; test_state_tool_acceptance PASS
         linux container full run on d9bc8931: 32 units pass, golden-runs and run-tests-suite fail with causes that also occur on base 830af89d (golden preflight mtime effects; ValidatorRealRegion group-list expectation); write-baseline refused (units did not pass); scripts/test-coverage-baseline.json unchanged — needs a reference Linux host
         validation: NEEDS WORK on the baseline half of the acceptance criterion only; owner decided to defer baseline regeneration to a reference Linux host (D-baseline-deferred); amendments verified mechanical; verification: review T-09 check none — unavailable


## Execution Report

- completed: T-01..T-09, all `reviewed`; nine stacked branches, one draft pull request each (#374..#382).
- blocked: none. deferred: regeneration of the coverage baseline (runner refuses a report with failing units; the failures also occur on the base commit in the container) — owner decision D-baseline-deferred.
- not-reached: none.
- amendments approved by the owner during delivery: re-pin of the validator source guard, registration of the record suite in the test set, frozen inventory amendment (D-guard-repin, D-inventory-amendment).
- verification: host full validator 917 passed, 0 failed; targeted suites green; Linux container run 32 of 34 units pass, the two failing units fail identically on the base commit.
- improvement proposals: retained pending for post-delivery review (spec-run).

## Model Selection
- selection: complete
- provider: anthropic
- catalog: unavailable (~/.config/orchestrail/model-catalog.md missing); refreshed: none
- support evidence: not observed; the worker tool exposes a model override enum without exact identifiers, so availability, context and tools are unknown (2026-12-17)
- confidence: preliminary — configured fallback from ~/.config/orchestrail/model-fallback.json (anthropic claude-sonnet-5-5, profile by quality floor); unknowns: catalog-unlisted, harness-unavailable, quality-unknown, traits-unknown, reasoning-effort-support-unverified, cost-quality-optimality-unverified
- actual execution identity: unknown until separately observed
- T-01: floor 3; recommendation claude-sonnet-5-5; confidence preliminary; reasoning medium (heuristic, support unverified); description sha256:25c69636dfb3e6176bf67a1774394981aa2682718ec6d97ccba9c227300a18ff; plan-row sha256:77cbe970c1432035d9288fee9d5c2381455359608952e6b17768a2944a46a520
- T-02: floor 3; recommendation claude-sonnet-5-5; confidence preliminary; reasoning medium (heuristic, support unverified); description sha256:ba7bd5ec1acb5c0c82fe20666349ba8f0e51803c3393c67bf74f9a2155df882d; plan-row sha256:f07ee084421438f4def97b422782218bd29ad697f93e13064e3a524789249f75
- T-03: floor 4; recommendation claude-sonnet-5-5; confidence preliminary; reasoning high (heuristic, support unverified); description sha256:4cfee1e3d23f0593c4fa9eaa43d765e84187fca34804ef69dbc5c80768c75110; plan-row sha256:d87d516b790eb40349222c3dd23a2e1a2f5ea0c7e331aff95911c1a887cec21d
- T-04: floor 3; recommendation claude-sonnet-5-5; confidence preliminary; reasoning medium (heuristic, support unverified); description sha256:7f7a1e1cb76d269329824e4ce4d2488a3741f35aaa4c140086e44453dbbe0ebd; plan-row sha256:ec8bcbbdbeb421e3e41e045ed50a50ceefb80e1fa65956f73667e6fffb59fe05
- T-05: floor 2; recommendation claude-sonnet-5-5; confidence preliminary; reasoning low (heuristic, support unverified); description sha256:025070161d707c512980e7c655f3b147e859398c98ace22b339d676fb4791464; plan-row sha256:61415972fce8933e0aefbcf9449eff7d0fb8c252da87693a82fdfbe97adb0624
- T-06: floor 2; recommendation claude-sonnet-5-5; confidence preliminary; reasoning low (heuristic, support unverified); description sha256:ff6c8af430c2bf13503121816377f69bb000e7d14729eb16a088d9ff9009468e; plan-row sha256:d09b2ac7c17cb739143e4f4a31dc82cb31c9484109859789d28c7fbbd83b205d
- T-07: floor 3; recommendation claude-sonnet-5-5; confidence preliminary; reasoning medium (heuristic, support unverified); description sha256:e9c1e7cb739963f12dc636ebe47cb19ef7eaf35cc2abed96bbdc0a52ee4758ee; plan-row sha256:77937187858ac6263285c9dd36cbd4f7a6751ab6b98e6ee5046957fa1ca14c24
- T-08: floor 2; recommendation claude-sonnet-5-5; confidence preliminary; reasoning low (heuristic, support unverified); description sha256:d66ec2924928e4ebb90879df736e325dc643682403e44106c06ab7a8f1d8cf71; plan-row sha256:382a30ae1a09c102e1a9ab50a2ea5397b665762e3d6a05200f940414fa89e218
- T-09: floor 2; recommendation claude-sonnet-5-5; confidence preliminary; reasoning low (heuristic, support unverified); description sha256:ce9cc0590a2c86fdd96a14a2989157a644e3fe8b542439762a60c1277761d70c; plan-row sha256:ed06a2a4cf7e5ac70ec99ed7ce7886aefba5ac8b6b1dd578004150964251037f

## Solution Design

### Variants
→ archived to state-archive.md

### Decision
Variant 1. The record is a tracked immutable file outside the task directory (D-01, D-02 of the specification); the validator reads it only for completed tasks and keeps re-derivation for active tasks. `finish` writes it before the completion marker through the same module, `export-record` writes it for earlier tasks, and the delivery closure carries it by the `finalization_record` field of the accepted `finish` result.
adr: deferred to the rule-and-ADR leaf — the trust-model ADR is a deliverable of the specification (REQ-18) and is authored test-first there; allocating a provisional record now would duplicate it.

### Scope
#### In
- Record module, writer in `finish`, validator reader (composite and retroactive rows), journal/record reconciliation, export subcommand, closure path, rule text and ADR, exported records for tasks 029 and 036, spec-sync of task 036, coverage baseline and acceptance run.
#### Out
- Deploying the harness, changing which composites are eligible for retroactive binding, relaxing or narrowing any check, hand-editing completed tasks, persisting evidence other than bindings and retroactive decisions, changing the finalization-path behavior of specification 037.

### Rejected
→ archived to state-archive.md

### Off-limits
- No existing assertion of the three finalization suites or `tests/state-tool.py` is edited, removed, skipped or weakened.
- The check on active tasks and `scripts/sync.sh` are unchanged.
- No Git write command is run by the helper or the validator.
- `.ai/context/finalization/` journals are never modified or committed.
- No integration note, decision or Spec Sync text of a completed task is hand-edited.

### Invariants
- A record is immutable: rows that differ from the stored rows are refused and the bytes never change.
- A record is written before the completion marker and `finish` fails when the write fails.
- An unsuffixed binding of a completed task with a record is never re-derived from the tree.
- A retroactive row is always checked through the pinned-revision derivation, single use and reachability.
- An active task ignores any record.

### Acceptance Criteria
- A completed task with a record and no journal validates identically in a fresh clone and in the primary checkout.
- Tasks 029 and 036 print no `[FAIL] Validation evidence conforms to the finalization contract` line in a clone without `.ai/context/finalization`.
- Task 036 prints no `[FAIL] the spec was reconciled after validation` line after a completed spec-sync.
- Delivery closure lists each finalized task's record path with the digest reported by `finish`.
- `bash scripts/validate-contracts.sh` exits 0 with the state-tool acceptance group passing.

### Autonomous Decision
| Variant | Simplicity | Reversibility | Codebase fit | Testability | Blast radius | Total |
|---|---|---|---|---|---|---|
| Variant 1 | 4 | 4 | 5 | 4 | 4 | 21 |
| Variant 2 | 2 | 3 | 2 | 4 | 2 | 13 |
| Variant 3 | 3 | 3 | 2 | 3 | 4 | 15 |

**Winner:** Variant 1 — it reuses the existing validator seams and checks without a new abstraction.
**Anti-overengineering check:** passed (Variant 1 adds one small module for a current, concrete need; Variant 2's abstraction addresses only a hypothetical future).
**Evidence:** `.ai/principles/architecture.md` P3 (additive contracts), P4, P6; specification 037 and ADR-0048 (binding rules reused unchanged); `scripts/finalization_evidence.py:857-936` seams; specification Notes hint.

## Contract Check
contract-format: exact

### Invariants
| Invariant | Status |
|-----------|--------|
| A record is immutable: rows that differ from the stored rows are refused and the bytes never change. | PASS: immutability and refusal tests in check-finalization-record.py (71 OK, re-run on the host at HEAD d9bc8931) |
| A record is written before the completion marker and `finish` fails when the write fails. | PASS: T-01 write-ordering and write-failure tests in the same suite; check-phase-finalize 196 OK at T-01 and in the host full run |
| An unsuffixed binding of a completed task with a record is never re-derived from the tree. | PASS: T-02 tests (AC-03, AC-13, AC-06) in the record suite; 71 OK |
| A retroactive row is always checked through the pinned-revision derivation, single use and reachability. | PASS: T-03 and T-04 guard tests (export refuses an unchecked row) in the record suite; 71 OK |
| An active task ignores any record. | PASS: AC-05 part 2 / AC-14 tests in the record suite; 71 OK |

### Acceptance Criteria
| Criterion | Status |
|-----------|--------|
| A completed task with a record and no journal validates identically in a fresh clone and in the primary checkout. | PASS: record suite (AC-03, AC-13) green; T-07 clone-without-journals run PASS |
| Tasks 029 and 036 print no `[FAIL] Validation evidence conforms to the finalization contract` line in a clone without `.ai/context/finalization`. | PASS: T-07 recorded RED before export and PASS for both after export (records at .ai/finalization-records/); host full validator 0 failed |
| Task 036 prints no `[FAIL] the spec was reconciled after validation` line after a completed spec-sync. | PASS: T-08 validate-task 24 passed/1 failed before, 25 passed/0 failed after; host full validator 0 failed |
| Delivery closure lists each finalized task's record path with the digest reported by `finish`. | PASS: check-delivery-closure (21 tests incl. 12 new) and check-delivery-handoffs 16 OK at T-05; both pass in the host full run |
| `bash scripts/validate-contracts.sh` exits 0 with the state-tool acceptance group passing. | PASS: host output validate-host.out at HEAD d9bc8931: Passed 917, Failed 0, Skipped 2, exit 0, `[PASS] test_state_tool_acceptance`. Baseline regeneration half deferred by owner decision D-baseline-deferred (not a failure of this criterion as written) |

### Off-limits
| Constraint | Status |
|------------|--------|
| No existing assertion of the three finalization suites or `tests/state-tool.py` is edited, removed, skipped or weakened. | PASS: git diff 830af89d..HEAD shows 0 removed lines in check-phase-finalize.py, check-finalization-safety.py, check-finalization-workflow.py and tests/state-tool.py is untouched |
| The check on active tasks and `scripts/sync.sh` are unchanged. | PASS: scripts/sync.sh has no diff; active-task behavior covered by the AC-05/AC-14 tests |
| No Git write command is run by the helper or the validator. | PASS: no git write verb in added lines of finalization_evidence.py or phase-finalize.py; finalization_record.py has no subprocess or git use |
| `.ai/context/finalization/` journals are never modified or committed. | PASS: no diff under .ai/context/finalization in the stack |
| No integration note, decision or Spec Sync text of a completed task is hand-edited. | PASS: the only completed-task edit is the Spec Sync section of task 036 produced by the owner-authorized spec-sync leaf (T-08); no integration note or decision changed |

### Check Findings
- check-finalization-record.py, check-finalization-safety.py: exit 0 on the host (71 and 28 OK); the full validator exit 0 (917 passed, 0 failed). No failed check.
- Evidence gap (not a failed check): scripts/test-coverage-baseline.json was not regenerated (needs a reference Linux host; owner decision D-baseline-deferred). Linux container units golden-runs and run-tests-suite fail identically on base 830af89d (environmental).
verification: review task contract none — unavailable

## Code Review

### Findings
1. scripts/finalization_record.py (read_record) — a symlinked record file is not refused on the read path (write refuses symlinks); the reader could follow a link out of the tree. Edge case, no known exploit because records are tracked and reviewed. optional
2. scripts/finalization_record.py (write_record) — a hard kill between mkstemp and unlink leaves a `.<name>.*.tmp` file in the record directory; nothing sweeps it. optional
3. scripts/finalization_evidence.py — the no-persisted-record suffix match is broader than needed and the record read cache is keyed on path, not content digest (carried T-02 proposals). optional
4. scripts/phase-finalize.py (export_record) — export refuses surplus journal rows, stricter than REQ-15 (carried T-04 proposal); the rule text should state the retroactive-suffix rule, the completed-task export precondition and the row-source report (carried T-06 proposal). optional
5. scripts/test-coverage-baseline.json — not regenerated: the runner refuses to write while golden-runs and ValidatorRealRegion fail in the container (same failures on base 830af89d); needs a reference Linux host. Owner decision D-baseline-deferred; the specification does not require the baseline. Evidence gap, optional (Do Later).
6. Pre-existing, not introduced here: check-lint-instructions OracleContract pair and check-scoped-verification 2-3 failures on macOS (reproduce on base); host full validator is green. optional (informational)

No check failed. Test integrity: amendments (T-05 handoff path set, T-06 wording, T-09 inventory amendment and source-guard re-pin) each state a reason that blames the test or an owner-approved mechanical change, not the implementation; no assertion weakened (0 removed lines in the three finalization suites). Every Acceptance Criterion has a test or a recorded smoke run. Security: record paths validated (no separators, symlink and directory refusals, exclusive link creation), export requires --authorize and a journal bound to the task; no new subprocess use.

### Summary
6 findings: 0 critical, 0 important, 6 optional.
verification: review task review none — unavailable

## Issue List

Issue list (all optional; split recorded as automatic under the batch override: approve critical/important, defer optional):
1. Reader follows a symlinked record file — Problem: read_record does not refuse a symlinked record. Solution: refuse symlinks on read like on write. Priority: optional
2. Stale temporary file after a hard kill — Problem: no sweep of `.<name>.*.tmp` in the record directory. Solution: sweep or ignore on next write. Priority: optional
3. Broad no-persisted-record suffix and path-keyed read cache — Problem: carried T-02 proposals. Solution: narrow the suffix; key the cache on content digest. Priority: optional
4. Export strictness and rule text gaps — Problem: export refuses surplus journal rows (stricter than REQ-15); rule text omits the retroactive-suffix rule, export precondition and row-source report. Solution: decide at the next export; extend the record section. Priority: optional
5. Coverage baseline not regenerated — Problem: scripts/test-coverage-baseline.json unchanged; runner refuses while container units fail identically on base. Solution: regenerate on a reference Linux host. Priority: optional (owner decision D-baseline-deferred)
6. Pre-existing macOS failures — Problem: OracleContract pair and check-scoped-verification failures reproduce on base. Solution: out of scope here. Priority: optional

### Approved
None.

### Deferred
All six items below are closed; see `## Deferred Resolution`.

1. Reader follows a symlinked record file
    Reason: optional; automatic split.
2. Stale temporary file after a hard kill
    Reason: optional; automatic split.
3. Broad no-persisted-record suffix and path-keyed read cache
    Reason: optional; automatic split.
4. Export strictness and rule text gaps
    Reason: optional; automatic split.
5. Coverage baseline not regenerated
    Reason: optional; owner decision D-baseline-deferred, needs a reference Linux host.
6. Pre-existing macOS failures
    Reason: optional; reproduces on base 830af89d, not introduced by this change.

## Fix-Tasks
fixes-created: complete
fixes-count: 0
Created: none

## Deferred

(none)

## Deferred Resolution

Resolved on 2026-12-18 by owner instruction ("keep the export strictness, record the old failures as
a separate specification, keep the baseline item as won't do, fix the rest autonomously"). The six
items formerly listed under `## Deferred` are all closed; nothing optional remains open for this task:

- [1] Reader followed a symlinked record file — fixed test-first: `read_record` refuses a symbolic
  link at the record path or at either record directory, like `write_record`.
- [2] Stale temporary file after a hard kill — fixed test-first: a write sweeps temporary files of the
  same record older than one hour and never touches a recent one or another record's.
- [3] Broad no-persisted-record suffix and path-keyed read cache — fixed test-first: the suffix is
  added only to stale-evidence refusals; the read cache is keyed on file identity, change time,
  modification time and size, so a rewrite that restores size and modification time is read again.
- [4] Export strictness and rule text gaps — the strictness is kept by owner decision (a journal with
  rows the notes do not use is never exported); the rule text now states the retroactive-suffix rule,
  the completed-task export precondition and the `row_sources` report.
- [5] Coverage baseline not regenerated — closed as won't do by the owner on 2026-12-17; no follow-up.
- [6] Pre-existing macOS failures — moved to its own specification (042) because they are outside this
  task's scope.

## Final Verification
verification-record: {"observed_at": "2026-12-17T22:32:00+06:00", "provenance": "independent task-level validator, separate from the implementers; host validator output read and the four finalization suites rerun by the validator", "coverage": "whole delivered stack on the recorded tip: record writer, record-backed composite and retroactive verification, export subcommand, closure record path, rule text and ADR, exported records of tasks 029 and 036, Spec Sync record of task 036. Full host validator was run once at this tip (917 passed, 0 failed, 2 skipped; output read, not rerun). The coverage baseline was not regenerated (owner decision D-baseline-deferred; needs a reference Linux host); spec AC-11 is the passing validator. Working tree differs from the tip only by uncommitted knowledge files (task and project state, spec change log).", "source_tips": {".": "d9bc8931571c2222cca00924c30b4a20d1e7c042"}, "commands": [{"argv": ["bash", "scripts/validate-contracts.sh"], "exit_code": 0, "stdout": "Passed: 917 Failed: 0 Skipped: 2 (recorded host run at this tip; All required contracts valid.)", "stderr": ""}, {"argv": ["python3", "-B", "scripts/check-phase-finalize.py"], "exit_code": 0, "stdout": "Ran 196 tests in 499.988s OK", "stderr": ""}, {"argv": ["python3", "-B", "scripts/check-finalization-workflow.py"], "exit_code": 0, "stdout": "Ran 101 tests in 637.221s OK", "stderr": ""}, {"argv": ["python3", "-B", "scripts/check-delivery-closure.py"], "exit_code": 0, "stdout": "Ran 21 tests OK", "stderr": ""}, {"argv": ["python3", "-B", "scripts/check-delivery-handoffs.py"], "exit_code": 0, "stdout": "Ran 16 tests in 54.658s OK", "stderr": ""}]}
earlier-failed-attempt: `python3 -B scripts/check-delivery-closure.py` failed intermittently on this host in 5 of 7 runs (1 to 4 errors per run, a different test each time), every error an `OSError: [Errno 66] Directory not empty` raised by temporary-directory cleanup after the assertions passed; the same cleanup error occurs on the base commit 830af89d (1 of 3 runs, 9 tests), so it is a pre-existing host flake and not a behavior failure. The run recorded above passed in full. `python3 -B scripts/check-delivery-handoffs.py` hit the same cleanup error once (1 error in the first run) and passed on rerun.

## Spec Sync
sync: complete
synced_at: 2026-12-17T00:00:00+00:00
deltas: 2 (implemented-differently: 1, not-implemented: 0, implemented-beyond: 1)
spec: .ai/specs/completed/039-reproducible-completed-task-verification.md
