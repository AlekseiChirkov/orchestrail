spec_path: .ai/specs/completed/020-cost-aware-decomposition.md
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
- flow: full — gate: 1fail 2fail 3fail 4pass. More than three files, new coverage invariants and new initial gate. No database migration. Fresh delivery requires full Discovery.
- Use main as the verified default because dev is absent. No prior task or testing policy applies.
- Keep repair observations optional until their producer ships. No economic recommendation or parallel readiness follows from a report.
- Keep historical plans intact. Use disposable workflow fixtures without external publication.

### Description Amendments
- 2026-12-20 Three frozen dependency fingerprints make direct changes to the two execution entry files incompatible with REQ-30 and AC-22.
- Original: Place initial verification instructions directly in spec-run and execution-execute.
- Amended: Both workflows must apply exactly the same gates via their existing mandatory execution control rule. Preserve the entry bytes, all original behavioral obligations and the default validator. Exercise the full load chain in the standalone checks.

## Open Questions (batch)
None.

## Decomposition
- decomposition: complete
- subtasks: T-01, T-02, T-03, T-04, T-05, T-06

## Subtask Progress

T-01 | Criterion coverage | atomic-tests: green | atomic-execution: complete | atomic-validation: complete
  last_action: All 15 tests passed after correcting false withdrawals in prose.
  target_files: scripts/decomposition.py, scripts/decomposition_engine.py, scripts/check-decomposition.py
  blocker: none
  branch: feat/criterion-coverage
  base_branch: main
  base_commit: 78fac02a352dc02c85ec1de1dbfd6673136c92fb
  commits: 518fae42d1cdb6139ddf861f019f60092083c962, 375120e28f64067936d32e4e1325335f1a51f6d6, 0ed16fd78acad2645d497d7ca2ebc33366d8d192, b2d9692b6ccc8ce67c918683b83702ba00a01aa4, 66b70d0516d09b38058f21f426bd20f7c4895940
  pr: https://github.com/AlekseiChirkov/orchestrail/pull/413
  notes: context-packet: implementer none — unavailable
         tdd: contract, integration — AC coverage 1/1
         tdd: red digest — AC-1 → test_coverage, test_owners, test_tags, test_descriptions, test_sources, test_deferral, test_withdrawal, test_shape, test_legacy, test_quick, test_offline, test_read_only, test_errors, test_runtime
         tdd: red output — python3 -I scripts/check-decomposition.py failed 14 assertions because the entry point was absent.
         context-packet: implementer successor none — no-packet
         tdd: green — 14 frozen tests passed twice.
         context-packet: validator none — unavailable
         AC-1 incomplete — arbitrary parenthetical prose causes false withdrawal of active criteria. Full review unavailable for publication.
         Preserved prior GREEN and review history. Restrict withdrawals to requirement references under DM-1.
         tdd: contract, integration — additive regression
         tdd: red digest — AC-1 → test_withdrawal_requires_requirement_references returned success with missing AC-04
         tdd: red output — focused regression failed before repair
         context-packet: implementer successor none — no-packet
         tdd: green — 15 frozen tests passed.
         verification: review T-01 check none — unavailable
         Full direct review passed. All 15 tests passed after correcting false withdrawals in prose.

T-02 | Sequential interface order | atomic-tests: green | atomic-execution: complete | atomic-validation: complete
  last_action: All 28 tests passed including ambiguous question and repository regressions.
  target_files: scripts/decomposition_engine.py, scripts/check-decomposition.py
  blocker: none
  branch: feat/interface-order
  base_branch: feat/criterion-coverage
  base_commit: 66b70d0516d09b38058f21f426bd20f7c4895940
  commits: bd7831548bc35e9f9a5bd4034e83628f81be30cc, b1257f95b38b31094e0e637fa71020149ebe595f, e01a26a0f5ad0ff4b251f96c66276f945a9a4a84, 0f3a1cd923a8f57560e08b218da402cd763f3874
  pr: https://github.com/AlekseiChirkov/orchestrail/pull/414
  notes: context-packet: implementer none — unavailable
         tdd: contract, integration — AC coverage 1/1
         tdd: red digest — AC-1 → Order tests for contracts, dependencies, files, fixes, interfaces, memberships, repositories and resources
         tdd: red output — python3 -I scripts/check-decomposition.py Order accepted invalid plans in 11 failing tests.
         context-packet: implementer successor none — no-packet
         tdd: green — 26 tests passed twice.
         context-packet: validator none — unavailable
         AC-1 incomplete — Reject duplicate empty question identifiers and invalid repository names.
         verification: review T-02 check none — unavailable
         Preserved prior GREEN and review history. Reject duplicate empty question identifiers and invalid repository names.
         tdd: contract, integration — additive regression
         tdd: red digest — AC-1 → test_empty_duplicate_question, test_invalid_repository_name
         tdd: red output — focused regression failed before repair
         context-packet: implementer successor none — no-packet
         tdd: green — 28 focused tests passed.
         verification: review T-02 check none — unavailable
         Full direct review passed. All 28 tests passed including ambiguous question and repository regressions.

T-03 | Structural alternatives | atomic-tests: green | atomic-execution: complete | atomic-validation: complete
  last_action: All 34 tests passed including the four combinations of decisions and outcomes.
  target_files: scripts/decomposition_engine.py, scripts/check-decomposition.py
  blocker: none
  branch: feat/structural-boundaries
  base_branch: feat/interface-order
  base_commit: 0f3a1cd923a8f57560e08b218da402cd763f3874
  commits: d1263f6019ea5739fb2f249f8869510705226b03, d2e49218a8b2bea82f75d453540c62b72a0c1792
  pr: https://github.com/AlekseiChirkov/orchestrail/pull/415
  notes: context-packet: implementer none — unavailable
         tdd: contract, integration — AC coverage 1/1
         tdd: red digest — AC-1 → Boundaries.test_body, test_cells, test_codes, test_economics, test_suppression, test_table
         tdd: red output — python3 -I scripts/check-decomposition.py Boundaries accepted invalid plans in all six tests.
         context-packet: implementer successor none — no-packet
         tdd: green — Six boundary tests and 34 total passed.
         context-packet: validator none — unavailable
         verification: review T-03 check none — unavailable
         Full direct review passed. All 34 tests passed including the four combinations of decisions and outcomes.

T-04 | Observed overhead | atomic-tests: green | atomic-execution: complete | atomic-validation: complete
  last_action: All 43 tests passed including missing evidence, review links and empty repair payloads.
  target_files: scripts/decomposition.py, scripts/decomposition_engine.py, scripts/check-decomposition.py
  blocker: none
  branch: feat/decomposition-observations
  base_branch: feat/structural-boundaries
  base_commit: d2e49218a8b2bea82f75d453540c62b72a0c1792
  commits: e531c8b9b93b001683289ca488b3818fcbeca239, f3a87e9d61a21978cf0f463855c69c44c4a023fb, 41f861a10667aa018aaa6fdabd9bfd4c96218fc0, fba2eb145b4380b60af081d7eb6385557d0acc80
  pr: https://github.com/AlekseiChirkov/orchestrail/pull/416
  notes: context-packet: implementer none — unavailable
         tdd: contract, integration — AC coverage 1/1
         tdd: red digest — AC-1 → Overhead.test_report, test_absent, test_attempts, test_errors, test_links, test_packets, test_reviews, test_status
         tdd: red output — python3 -I scripts/check-decomposition.py Overhead rejected the unsupported subcommand in all eight tests.
         context-packet: implementer successor none — no-packet
         tdd: green — 42 tests passed including eight observation cases.
         context-packet: validator none — unavailable
         AC-1 incomplete — Preserve the final space in repair prefixes when payload is empty.
         verification: review T-04 check none — unavailable
         Preserved prior GREEN and review history. Preserve the final space in repair prefixes when payload is empty.
         tdd: contract, integration — additive regression
         tdd: red digest — AC-1 → Overhead.test_repair_prefix_requires_space_before_empty_payload
         tdd: red output — focused regression failed before repair
         context-packet: implementer successor none — no-packet
         tdd: green — 43 focused tests passed.
         verification: review T-04 check none — unavailable
         Full direct review passed. All 43 tests passed including missing evidence, review links and empty repair payloads.

T-05 | Plan verification gates | atomic-tests: green | atomic-execution: complete | atomic-validation: complete
  last_action: All 50 tests, instruction lint and context budget checks passed.
  target_files: rules/contract-decomposition-coverage.md, rules/protocol-decomposition-boundaries.md, rules/contract-decomposition-topology.md, rules/protocol-decomposition-verification.md, rules/contract-spec-phases.md, rules/contract-subtask-decomposition.md, workflows/discovery-analyze.md, workflows/discovery-decompose.md, workflows/discovery-design.md, workflows/discovery-finalize.md, workflows/spec-run.md, workflows/execution-execute.md, workflows/composite-validation.md, templates/subtask-description.md, scripts/check-decomposition.py
  blocker: none
  branch: feat/plan-verification
  base_branch: feat/decomposition-observations
  base_commit: fba2eb145b4380b60af081d7eb6385557d0acc80
  commits: ec52a21cc2ec492d89c7e542dc0b5118e88d7720, f6f35e998731e1db9b689f1576f21a8f40114243
  pr: https://github.com/AlekseiChirkov/orchestrail/pull/417
  notes: context-packet: implementer none — unavailable
         tdd: contract, integration — AC coverage 1/1
         tdd: red digest — AC-1 → test_boundaries, test_finalization, test_initial_gate, test_order, test_reconcile, test_started, test_writers
         tdd: red output — python3 -I scripts/check-decomposition.py Instructions failed seven assertions for missing rules, gates and plan protection.
         context-packet: implementer successor none — no-packet
         tdd: green — 50 checks, instruction lint, workflow instructions and context budget passed.
         context-packet: validator none — unavailable
         verification: review T-05 check none — unavailable
         Full direct review passed. All 50 tests, instruction lint and context budget checks passed.

T-06 | Decomposition guidance | atomic-tests: green | atomic-execution: complete | atomic-validation: complete
  last_action: All 55 tests passed including vocabulary, decision and command documentation.
  target_files: .ai/principles/domain.md, .ai/adr/0053-decomposition-contract.md, .ai/adr/index.md, .ai/memory/architecture.md, docs/USAGE.md, scripts/README.md, scripts/check-decomposition.py
  blocker: none
  branch: docs/decomposition-evidence
  base_branch: feat/plan-verification
  base_commit: f6f35e998731e1db9b689f1576f21a8f40114243
  commits: dc55edd83b5d108d285ce6bdefbc4455b7eba581, 478b4c509533604e58fd869c3cdfe2cc88b513af
  pr: https://github.com/AlekseiChirkov/orchestrail/pull/418
  notes: context-packet: implementer none — unavailable
         tdd: contract, integration — AC coverage 1/1
         tdd: red digest — AC-1 → Guidance.test_vocabulary, test_decision, test_reference, test_usage, test_policy
         tdd: red output — python3 -I scripts/check-decomposition.py Guidance failed five tests on vocabulary, accepted decision and operating references.
         context-packet: implementer successor none — no-packet
         tdd: green — All 55 checks passed.
         context-packet: validator none — unavailable
         verification: review T-06 check none — unavailable
         Full direct review passed. All 55 tests passed including vocabulary, decision and command documentation.

T-07-fix-execution-control | Execution control compatibility | atomic-tests: green | atomic-execution: complete | atomic-validation: complete
  last_action: Both entry files match the base. The source guard, 55 focused checks and 932 repository checks passed with two private-pattern skips.
  target_files: rules/contract-execution-control.md, workflows/spec-run.md, workflows/execution-execute.md, scripts/check-decomposition.py
  blocker: none
  branch: fix/plan-gate-loading
  base_branch: docs/decomposition-evidence
  base_commit: 478b4c509533604e58fd869c3cdfe2cc88b513af
  commits: cef90a29dfff2825bb732abaac4adf80cfc710b7, 03edb38c266ccdae7092a05c00a75ceb7bca8848, f2d030f99c6501bf8acd25d1c87190d9d4fab155, 1df3e06f4cabd607e7057c65593f78961677ed81
  pr: https://github.com/AlekseiChirkov/orchestrail/pull/419
  notes: approved issue 1
         tdd: test amended — test_reconcile — check mandatory Step 0 and Step 1 gate reachability because inline placement invalidates the frozen entry fingerprint.
         tdd: test amended — test_initial_gate — require the standalone strict gate through mandatory execution control instead of inline placement for the same reason.
         tdd: test amended — test_started — require the batch preservation link through mandatory execution control. Direct placement would break the pinned workflow.
         context-packet: implementer none — unavailable
         tdd: contract, integration — AC coverage 1/1
         tdd: red digest — AC-1 → test_reconcile, test_initial_gate, test_started mandatory load chain
         tdd: red output — python3 -I scripts/check-decomposition.py Instructions reported five failures because the mandatory execution control rule lacked the gates.
         context-packet: implementer successor none — no-packet
         tdd: green — All 55 checks, instruction lint, context budget and source guard passed.
         context-packet: validator none — unavailable
         verification: review T-07 check none — unavailable
         Full direct review passed. Both entry files match the base. The source guard, 55 focused checks and 932 repository checks passed with two private-pattern skips.

## Execution Report

- T-01: reviewed — Criterion coverage. Verify scoped acceptance identities, owners and exact description coverage offline.
- T-02: reviewed — Sequential interface order. Validate shared interfaces and dependency order across composites and local files.
- T-03: reviewed — Structural alternatives. Require structural evidence for each recorded boundary and reject unsupported economics.
- T-04: reviewed — Observed overhead. Summarize recorded attempts, reviews, packet sizes and repairs without estimating cost.
- T-05: reviewed — Plan verification gates. Apply the plan contract at Discovery and before initial execution while preserving started records.
- T-06: reviewed — Decomposition guidance. Explain decomposition obligations and how to inspect observed evidence.

- T-07-fix-execution-control: reviewed — Execution control compatibility. Both original entry files restored. The selection checkpoint retains execution key T-07. The classified assignment is displayed after reconciliation. No further dispatch.

No blocked, deferred or outstanding rows. Documentation proposals incorporated in the guidance update.

## Contract Check
contract-format: exact

### Invariants
| Invariant | Status |
|---|---|
| Every active criterion and shared interface has verifiable responsibility. | PASS: Criteria and owner tests |
| Initial execution requires resolved interfaces and valid sequential order. | PASS: Strict gate and dependency tests |
| Started evidence remains protected and historical plans retain their existing path. | PASS: Six preservation fixtures and legacy checks |
| Diagnostics are deterministic and offline. Observation gaps cannot become estimated costs. | PASS: Isolated read-only tests and missing observation cases |

### Acceptance Criteria
| Criterion | Status |
|---|---|
| AC-01 (REQ-01, REQ-15, REQ-16, REQ-22) — Given F0, when `verify` runs, then it exits 0 with `status: pass`, `criteria.source: spec-ids`, `criteria.ids: ["AC-01","AC-02","AC-03"]` and `violations: []`; given F0 without the AC-02 row, a row `AC-09`, or a second AC-01 row, then violations `criterion-uncovered` (`AC-02`), `criterion-unknown` (`AC-09`) and `criterion-duplicate-row` (`AC-01`) respectively. | PASS: F0 canonical verification |
| AC-02 (REQ-03, REQ-04, REQ-06) — Given F0 variants where B-1 (chosen merge) lacks `compatible-risk`; a chosen split with codes `uncertainty`; a chosen split with code `cheaper-model`; a rejected merge with no codes; the section body `None — single module`; the body `None —`; when `verify` runs, then results are violation `boundary-row-invalid` (`B-1`), pass, violation, violation, pass and violation (`### Boundary Alternatives`) respectively. | PASS: Boundary codes and cells |
| AC-03 (REQ-05, REQ-33) — Given F0 without the `economics:` line, with `economics: calibrated`, with the line twice, or with the line after the classifier table, when `verify` runs, then each yields `economics-line-invalid`. When the delivered text is checked, then `## Structural boundaries` prescribes the exact marker and prohibits cost, token, probability and duration estimates in plans and descriptions. | PASS: Economics marker and boundary instructions |
| AC-04 (REQ-07, REQ-13, REQ-35) — Given the baseline and delivered rules, when their classifier bodies are compared, then `## Autonomous Subtask Classifier` is unchanged. When Discovery's writing instructions are inspected, then `Depends On` carries each named shared-file and interface ordering constraint, the cross-repository summary is derived from those edges, and listed composite integration order alone requires no sibling edge. In F0, the two children with no dependency between them remain valid. | PASS: Classifier unchanged, explicit order verified |
| AC-05 (REQ-08, NFR-01) — Given the delivered tree, when imports are scanned by AST, then both helper files use only standard-library modules and neither imports `subprocess`, `socket`, `urllib`, `http`, `ssl` or `multiprocessing`. When entry-point references are checked, then no validator, sync or CI invokes the helper or suite, only `verify` appears in the changed Discovery/batch workflows, and the usage documentation directs alternate policy evaluation to the completed golden-run process. The structural rule forbids splitting solely for a cheaper model. | PASS: Offline imports and golden policy |
| AC-06 (REQ-18) — Given F0 variants: AC-02 owner `—`; AC-02 owner `T-01`; AC-02 owner `task` with T-03's `AC-02` tag removed; AC-03 listing T-02 and T-01 with owner T-02 (T-01's criteria also tagged `AC-03`); AC-02 listing only composite T-03 with owner `—`; the interface owner `T-02` (no dependency path from T-02 to T-03a); the interface owner `T-03`; then results are `owner-missing` (`AC-02`), `owner-invalid` (`AC-02`), pass, pass, `owner-missing` (`AC-02`), `owner-invalid` (`interface:token-schema`) and `owner-invalid` (`interface:token-schema`) respectively. | PASS: Coverage and interface owners |
| AC-07 (REQ-17) — Given F0 with the `AC-02` reference removed from T-03a's tag, F0 with `(covers: AC-01)` added to a criterion of T-02, and F0 unchanged (T-03 tagged `AC-02` as owner only), then the results are violation `tag-missing` (`T-03a AC-02`), violation `tag-unlisted` (`T-02 AC-01`) and pass respectively. Removing the otherwise eligible composite owner T-03's `AC-02` tag gives only `tag-missing` (`T-03 AC-02`) for that fixture. | PASS: Party and owner tags |
| AC-08 (REQ-02, REQ-09, REQ-10, REQ-11, REQ-40, REQ-41) — Given F0 variants in strict mode with `pending-design`, `INV-3`, or `pending:Q1`, when `verify` runs, then the respective violations are `interface-contract-pending`, `interface-contract-unknown` and `interface-contract-pending`. Given F0 with `pending:Q1` and one matching question, the pre-batch mode passes. Removing or duplicating the question gives `interface-question-unknown`. In a two-interface case with both rows pointing to one invariant, both yield `interface-contract-shared`. Removing T-02's prerequisite T-01 gives `interface-order-missing` for `interface:token-schema T-02`. Listing T-01 as its own consumer gives `interface-party-invalid`. When delivery instructions are inspected, they require one question entry for a provisional contract, one invariant per answered interface and the strict gate before any branch in fresh and resumed execution. Given an answered fixture with the invariant appended and its contract updated, strict verification passes. At Validation, give the batch a letter-only answer `(a)`, then interrupt an orchestrated F0 run after recording the answer and exact shape, after clearing the batch, after writing the invariant, after updating the contract, and after a failed strict check separately. Resume each fixture and require no branch or execution-worker call before a passing strict gate, exactly one invariant with the saved shape verbatim, and no repeated request for a persisted answer. A failed strict check still blocks a subsequent resume with no new evidence. Standalone execution of a provisional plan stops before starting a worker. Repeat for direct user and verified delivery decisions. Require correct provenance, matching receipt and no replay when parent authority is missing. | PASS: Contract checks and ten interruption resumes |
| AC-09 (REQ-12, REQ-44) — Given F0 with T-03a and T-03b both targeting `src/app.py` in the same repository, when `verify` runs, then it reports `shared-file-unordered` with subject `src/app.py T-03a T-03b`. An additional glob in either leaf's target line preserves that diagnostic. Adding T-03a as T-03b's prerequisite, routing the leaf to another repository, or replacing the second exact file with `src/` each passes. Listing `./src//app.py` or listing the file as one side of a rename still reports the same unordered path. A validation fix targeting the same file as a previously delivered leaf passes the Discovery checks without resource or dependency declarations for that fix. Given a bare-ID D8 child revisiting an existing file, its correct DM-10 declaration likewise exempts it. A wrong parent or duplicate declaration reports `fix-origin-invalid`, and a Discovery child with a directory slug starting `fix-` and no declaration is still checked. The D8 writer and its delta both produce the declaration under C-5. With declared repositories, missing, duplicate, nonexistent or mismatched `working_dir:` and an undeclared `Repo` each yield `repository-unresolved`; two valid routes to different directories produce no unordered-file violation. | PASS: Files, repositories and fix origins |
| AC-10 (REQ-14) — Given F0 variants with missing dependency T-07, cell `T-01 (schema)`, a T-02/T-03 cycle, or T-01 depending on itself, when `verify` runs, then the respective topology violations are `id-unresolved` (`T-07`), `depends-on-malformed` (`T-02`), `graph-cycle` (`T-02 T-03 T-03a T-03b`) and `graph-cycle` (`T-01`). The cyclic variants produce no path-dependent violations. Adding a child to two composite blocks yields `composite-membership-invalid` for the child's ID. Given T-03a explicitly depends on its own composite T-03, the result contains `graph-cycle` for `T-03 T-03a`; a new external leaf depending on T-03 with a valid unique description and resource line passes. | PASS: Dependency cycles and membership |
| AC-11 (REQ-19) — Given F0 with AC-03 `withdrawn — amendment` (T-02's `AC-03` tag removed) and no amendments section, then `withdrawal-unrecorded` (`AC-03`); with `### Description Amendments` with `- Amended: withdraw AC-03` under the existing amendment contract, pass. Merely mentioning AC-03 in an amendment still yields `withdrawal-unrecorded`; given a multi-phase F0 whose spec has AC-01–AC-03 in the preamble's `## Acceptance Criteria`, a `## Phase 1` and a `## Phase 2` section without criteria, `state.md` lines `active_phase: 1` and `## Spec Phases` with `- phase 1: in-discovery — Core — <dir>` and `- phase 2: deferred — Later — —`, and AC-03 `deferred — phase 2` (tag removed), with a matching cited phase assignment, passes. Missing the assignment, referencing the active phase, a nonexistent phase even if a status line names it, or an earlier phase marked deferred each yields `deferral-invalid` (`AC-03`). | PASS: Amendments and deferral |
| AC-12 (REQ-15, REQ-42) — Given spec variants: items without ids (three items); mixed ids; duplicate `AC-01`; an `Acceptance Criteria` heading only inside a fenced block with Assumptions with two items beginning `DC-1` and `DC-2`; no criteria and no DC ids; a multi-phase spec with criteria in phases 1 and 2 and `active_phase: 2`; a heading `## 12. Acceptance criteria` with items `AC-01`, `AC-02`; a heading `## Acceptance Criteria` whose body is one paragraph; then `criteria` is `spec-ordinals` `["SPEC-1","SPEC-2","SPEC-3"]`; `spec-ordinals`; `spec-ordinals` with `notes: ["duplicate-ids"]`; `derived` `["DC-1","DC-2"]`; `none` with violation `criteria-absent`; scope `phase 2` with only preamble and phase-2 items; `spec-ids` `["AC-01","AC-02"]`; and `spec-ordinals` `["SPEC-1"]` with `notes: ["unstructured"]`; every other case has `notes: []`. Given the source withdrawal forms in DM-1 and `**AC-14** — Withdrawn` alongside an active item, only the active ID belongs in Coverage. With all items withdrawn, the supplied `DC-<n>` items are the derived criteria; without them report `criteria-absent`. When the analyzer text is inspected, it writes one distinctly labeled assumption item for each criterion derived in full-flow mode. | PASS: Source IDs, withdrawals and derived criteria |
| AC-13 (REQ-20) — Given F0 with T-02's resources line removed, duplicated, or `- Exclusive resources: none, port 8080`, then `resources-line-invalid` (`T-02`) each time; with `- Exclusive resources: port 8080`, pass. | PASS: Resource declarations |
| AC-15 (REQ-22, NFR-02–NFR-04) — Given F0, two `verify` runs print identical bytes and leave every fixture and temporary helper directory entry unchanged, including bytes, mode and mtime for files and no added or removed entries. Apply the same snapshot assertion to two `overhead` runs. An unknown option, a repeated `--task`, a missing `plan.md` and a non-UTF-8 `plan.md` each exit 2 with empty stdout and one stderr line matching C-2 that contains no fixture text; `ast.parse` of `scripts/decomposition.py` with `feature_version=(3, 7)` succeeds; running the entry in-process with `sys.version_info` patched to `(3, 10, 0)` exits 3 with `unavailable: python` before the engine is loaded; and an engine replaced (in a temporary copy) by one raising `RuntimeError` exits 2 with `internal-error: RuntimeError`. | PASS: Read-only snapshots and runtime diagnostics |
| AC-16 (REQ-23) — Given the delivered workflows and rules, when the full-flow finalization instructions are read, then the C-5 gate precedes compression and completion, exits 1 and 2 stop with the C-4 or C-2 diagnostic, and exit 3 and unavailable helper fall back to the same manual checks. The only allowance for pending contracts is the pre-batch orchestrated path. The canonical verification rule maps every C-4 code to its responsible step. | PASS: Finalization gates and manual fallback |
| AC-17 (REQ-25, REQ-26) — Given F0 after execution with a spec 015 DM-10 summary file (T-01 attempts 1/1), `verification/reviews/T-01/1.json` (a valid 017 DM-7 `review_record` object, `scope: full-leaf`, two checks `executed`) and `2.json` (likewise valid, `scope: finding-led`, one `executed`, one `reused`), T-01 notes with two `context-packet:` entries, spec 014 DM-8 records for both digests, a valid composite `full-integration` record for T-03, and `## Repair Episodes` holding `- T-01.E1 \| opened \| …`, `- T-01.E1.A1 \| reserved \| slot local \| …` and `- T-01.E1 \| closed \| …` lines, when `overhead` runs with both options, then T-01 shows `attempts {"implementer":1,"validator":1}`, `reviews {"records":2, "scopes":{"finding-led":1,"full-leaf":1},"checks_executed":3,"checks_reused":1}`, `packets.count` 2 with per-part byte sums equal to the records, `repairs {"episodes":1,"attempts":{"local":1, "escalated":0},"closed":1}`, T-02 shows `repairs` with all zeros, `sources` lists both files with their SHA-256 sorted by `input`, and `not_reported` is `["cost","tokens","tool_output_bytes"]`. T-03 reports one `full-integration` record. Rerunning on identical evidence produces byte-identical stdout with no raw note text. | PASS: Observed overhead report |
| AC-18 (REQ-26) — Given the same task without options, without `verification/`, with no `context-packet:` entries and without `## Repair Episodes`, then every leaf has `attempts`, `reviews`, `packets` and `repairs` `null`, `unavailable` holds one entry per leaf and field with reasons `controller-summary-absent`, `no-records`, `no-packet-entries` and `no-repair-ledger`, `sources` is `[]`, and none of those absent observations is represented as a zero. Given a records file missing one digest, `packets.bytes` is `null` with `context-record-missing`; given a summary naming `T-09`, exit 2 `summary-mismatch`. A summary with the same leaf IDs and a different `task_id` also exits 2 `summary-mismatch`. A malformed explicit option file exits 2 with `input-invalid` and empty stdout. A wrong-scope review record at `2.json` makes that subject's `reviews` null with `review-record-invalid:2.json`. A duplicate packet digest with conflicting counts makes the aggregate bytes null with `context-record-conflict` while preserving the count. Invalid, missing and duplicate validation statuses yield null with no-validation-status and expose no raw text. | PASS: Missing and malformed evidence, links and statuses |
| AC-19 (REQ-27) — Given the archived task 007 and its archived specification under a temporary root in their existing relative layout, when explicitly verified the result contains `section-missing` for Coverage, Interfaces and Boundary Alternatives, and `economics-line-invalid`, with no `criterion-uncovered`. When the updated batch instructions are checked, then they preserve the completed legacy path whenever all four new artifacts are absent and apply the full contract if any is present. For the legacy fixture, the standalone initial execution path and Validation keep their existing behavior without requiring any 020 record. AC-08 covers the separate standalone gate for new-contract tasks. | PASS: Legacy verification and automatic bypass |
| AC-20 (REQ-28) — Given a task with `flow: quick` and no `plan.md`, `verify` exits 0 with `status: not-applicable` and `violations: []`; and `rules/contract-quick-flow.md` is unchanged by the delivery (`git diff <base> -- rules/contract-quick-flow.md` empty, where `<base>` is `git merge-base HEAD main` of the delivery branch; this part is checked at Validation, not by the suite). | PASS: Quick result and unchanged quick rule |
| AC-21 (REQ-29) — Given the delivered tree, then `workflows/discovery-decompose.md`, `workflows/discovery-design.md`, `scripts/decomposition.py` and `scripts/decomposition_engine.py` contain neither `effort-input` nor `quality_floor`, and no DM-7 or DM-9 key contains `complexity`. | PASS: Method policy absence and schema inspection |
| AC-22 (REQ-30, REQ-36) — Given the implementation branch, when compared with its merge base as in AC-20, then the diff under the frozen validator paths and `tests/` is empty. In updated C-5 rules, workflows and templates the only removed baseline line is the one containing the shared-file sentence, whose adjacent parallelism sentence remains. All C-5 anchors remain, and both `python3 tests/workflow-instructions.py` and `bash scripts/validate-contracts.sh` exit 0. | PASS: Baseline diff, workflow instructions and 932 passing contracts |
| AC-23 (REQ-31, REQ-01, REQ-06, REQ-20, REQ-43) — Given the delivered tree, when the contract is inspected, then each of C-5's current rule headings resolves uniquely, including the protection list in contract-spec-phases and Decomposition Rules in contract-subtask-decomposition, the protected plan list contains both tables, the boundary subsection and marker, and the workflows cite their canonical rules. The decompose instructions require the DM-2 table, a DM-3 section with a table or `None`, and DM-6, analyze requires prefixed `DC-<n>` items, and the subtask template gives DM-4 and DM-5 syntax. The merge-code list is defined once. | PASS: Canonical headings, writers and protected plan checks |
| AC-24 (REQ-24) — When the standalone suite checks the delivered text, then decompose, design and batch reconciliation each link to the canonical started-record rule, which covers both status sources, all five preserved record categories and the pre-write stop. At Validation, run each writer against an authorized disposable F0 rerun where T-01 has a started status and the proposed change touches a protected row, covers tag, resource declaration, or invariant text/ordinal. Require a blocker naming the affected record, no write call targeting it, and byte equality for its owning files (plan, description or state). A proposal affecting only unstarted records proceeds under the existing Guard. | PASS: Thirty protected proposals and six unstarted controls |
| AC-25 (REQ-32, REQ-37, REQ-38) — Given the delivered tree, then `.ai/principles/domain.md` has vocabulary rows (lines starting `\| **<term>** \|`) for Spec criterion, Coverage, Covers tag, Integration owner, Interface contract and Boundary alternative; `.ai/adr/index.md` has a row with status `Accepted` whose title contains "decomposition"; `.ai/memory/architecture.md` and `scripts/README.md` contain `scripts/decomposition.py`; and `docs/USAGE.md` contains `decomposition.py overhead`, `--controller-summary` and `--context-records`. | PASS: All five guidance tests |
| AC-26 (REQ-39, REQ-18) — Given F0 variants: an `## Interfaces` name `Token_Schema`; two rows named `token-schema`; `Contract` `TBD`; a `## Coverage` `Subtasks` cell `T-01 and T-02`; owner `T-01` on a withdrawn row with valid amendment and no covers tag; a second `## Coverage` heading; a `## Coverage` header `\| Criterion \| Leaves \| Owner \|`; owner `task` for AC-01 with the `AC-01` item removed from the Solution Design criteria; owner `task` for AC-01 with F0's Solution Design criteria; then results are `cell-invalid` (`## Interfaces Token_Schema`), `cell-invalid`, `cell-invalid`, `cell-invalid`, `cell-invalid`, `section-duplicate` (`## Coverage`), `table-malformed` (`## Coverage`), `owner-invalid` (`AC-01`) and pass respectively. In the otherwise valid withdrawn-owner fixture, the full violation set is the single `cell-invalid` for the Coverage row. | PASS: Coverage and interface shape, duplicate and owner cases |

### Off-limits
| Constraint | Status |
|---|---|
| Frozen validation inventory, quick behavior, scheduling, classifier signals, and existing history. | PASS: Base diff excludes frozen files. No scheduling or classifier changes. Original history retained. |

### Check Findings
Historical failure, AC-22. At 478b4c50 the full run passed 930 checks, failed the source guard and runtime oracle and skipped two private patterns. Both failures identify the same three dependency mismatches. All 55 standalone tests passed. Frozen validator files remain byte-identical.
The correction at 03edb38c passed both previously failing checks, the complete suite and focused review.
Disposable manual workflow checks used F0 snapshots, direct answers and simulated delegated receipts. Interrupted after recording, clearing, appending, binding and failed strict verification for each route. Resumed with one exact invariant and no new request. Missing authority and unchanged failed checks remained blocked. No branch or execution worker was launched. Five protected proposals for each writer and status source left target bytes unchanged. Unstarted controls succeeded.
verification: review task contract none — unavailable

## Code Review
### Findings
1. Pre-branch check placement conflicts with pinned workflow dependencies
    Severity: important. Resolved by T-07-fix-execution-control. Direct edits invalidate the model and golden-run example bindings. Restore both files and require the same protocol through mandatory execution control.

### Summary
The first six independent reviews passed after corrections. Combined verification and independent review of the dedicated correction passed. No remaining findings.
verification: review task review none — unavailable

## Issue List
### Approved
1. Pre-branch check placement conflicts with pinned workflow dependencies
    Reason: Preserve the existing frozen validator and both initial execution paths.

### Deferred
(none)

## Fix-Tasks
fixes-created: complete
fixes-count: 1
Created: T-07-fix-execution-control

### Fix Classification
| Issue | Severity | Gate 1 | Gate 2 | Gate 3 | Gate 4 | Grouping | Branch |
|---|---|---|---|---|---|---|---|
| #1 Pre-branch check placement conflicts with pinned workflow dependencies | important | fail | pass | fail | pass | dedicated | T-07-fix-execution-control |

## Deferred
(none)

## Final Verification
The original complete run at 03edb38c passed 932 checks. Pre-review required fresh evidence after the decision update and separate fix description commit. All checks passed again at 1df3e06f.
verification-record: {"observed_at":"2026-12-20T14:22:36Z","provenance":"Direct parent verification of the reviewed stack including decision and fix description. Final output excerpts with full logs outside the tree.","coverage":"macOS arm64 with Pixi Python, two jobs. 932 passed, two private-pattern skips, 55 standalone checks. ShellCheck unavailable. Manual disposable workflow exercises without live service calls.","source_tips":{".":"1df3e06f4cabd607e7057c65593f78961677ed81"},"commands":[{"argv":["python3","-I","scripts/check-decomposition.py"],"exit_code":0,"stdout":"","stderr":".......................................................\n----------------------------------------------------------------------\nRan 55 tests in 6.317s\n\nOK"},{"argv":["python3","tests/workflow-instructions.py"],"exit_code":0,"stdout":"","stderr":""},{"argv":["python3","-I","scripts/lint-instructions.py"],"exit_code":0,"stdout":"info reserved-names-absent claude\ninfo reserved-names-absent codex","stderr":""},{"argv":["bash","scripts/measure-context.sh","check","--root","."],"exit_code":0,"stdout":"Instruction check: passed","stderr":"root: /Users/alekseichirkov/Documents/Pet-Projects/orchestrail"},{"argv":["bash","scripts/validate-contracts.sh"],"exit_code":0,"stdout":"=== Contract Validation ===\n  Passed: 932\n  Failed: 0\n  Skipped: 2\n\nAll required contracts valid.","stderr":"..\n----------------------------------------------------------------------\nRan 2 tests in 0.450s\n\nOK"}]}

## Spec Sync
sync: complete
synced_at: 2026-12-20T13:57:36Z
deltas: 1 (implemented-differently: 1, not-implemented: 0, implemented-beyond: 0)
spec: .ai/specs/020-cost-aware-decomposition.md

All 42 active requirements and 25 criteria reconciled. Description Amendments and approved issue 1 move entry instructions into mandatory execution control. The scope and strict gate are unchanged.

## Model Selection
selection-openai: {"decisions":{"T-01":{"confidence":"preliminary","description_sha256":"dead13f748727e259a46ac7a93d7f15cca70a19a27db41bd1f46a84f4ebeb8a4","effort":null,"evidence":["Codex active invocation and worker capabilities","Codex fresh worker dispatch with no overrides"],"kind":"session-default","model":null,"observation_date":"2026-12-20","observed_default":null,"provider":"openai","reasons":["No verified candidate with current support and requested effort","Observed permitted session route"],"route_observation":"Codex fresh worker dispatch with no overrides","row_sha256":"52b064628c4bbd95a15012ab282762118d458596a5b261a99c8b2b47e47a453b","status":"selected","unknowns":["verified-effort-support-unconfirmed","inherited-effort","quality-unknown","default-identity-unknown"]},"T-02":{"confidence":"preliminary","description_sha256":"388a5827ec306f78abca071cd038259ba0ed33d6a8f1e2a1422e2f45d1fcab8b","effort":null,"evidence":["Codex active invocation and worker capabilities","Codex fresh worker dispatch with no overrides"],"kind":"session-default","model":null,"observation_date":"2026-12-20","observed_default":null,"provider":"openai","reasons":["No verified candidate with current support and requested effort","Observed permitted session route"],"route_observation":"Codex fresh worker dispatch with no overrides","row_sha256":"3ffbe8d21de93f08154136c1df54f15cebd0e5f7812b8409395ea05c8cec7f6a","status":"selected","unknowns":["verified-effort-support-unconfirmed","inherited-effort","quality-unknown","default-identity-unknown"]},"T-03":{"confidence":"preliminary","description_sha256":"57d7bb996eb1f909a7954ad3316b206ddfacdb5af03fc15d9b27a8ee8a36111d","effort":null,"evidence":["Codex active invocation and worker capabilities","Codex fresh worker dispatch with no overrides"],"kind":"session-default","model":null,"observation_date":"2026-12-20","observed_default":null,"provider":"openai","reasons":["No verified candidate with current support and requested effort","Observed permitted session route"],"route_observation":"Codex fresh worker dispatch with no overrides","row_sha256":"7c3780f372a3d0c3d71bb1cb5fb22edd7094b825fd36db6dff2f507fa80df4f9","status":"selected","unknowns":["verified-effort-support-unconfirmed","inherited-effort","quality-unknown","default-identity-unknown"]},"T-04":{"confidence":"preliminary","description_sha256":"f2b26c7e20d27ced1e093cbd0121743bd6f06cd34908d75dd43acbf36d582301","effort":null,"evidence":["Codex active invocation and worker capabilities","Codex fresh worker dispatch with no overrides"],"kind":"session-default","model":null,"observation_date":"2026-12-20","observed_default":null,"provider":"openai","reasons":["No verified candidate with current support and requested effort","Observed permitted session route"],"route_observation":"Codex fresh worker dispatch with no overrides","row_sha256":"31a81fae76ec9d418f2456e5a7e0bcb2fc4979012e15f271b970780f6d01f0a9","status":"selected","unknowns":["verified-effort-support-unconfirmed","inherited-effort","quality-unknown","default-identity-unknown"]},"T-05":{"confidence":"preliminary","description_sha256":"adc4f000f14ef7100c9bd2d9e5c091a194d8286c659480d8200318ef2bb80679","effort":null,"evidence":["Codex active invocation and worker capabilities","Codex fresh worker dispatch with no overrides"],"kind":"session-default","model":null,"observation_date":"2026-12-20","observed_default":null,"provider":"openai","reasons":["No verified candidate with current support and requested effort","Observed permitted session route"],"route_observation":"Codex fresh worker dispatch with no overrides","row_sha256":"52097270b3d65af0201ee2432202c34187c4ec04b9e81ebab881f8ee2b618136","status":"selected","unknowns":["verified-effort-support-unconfirmed","inherited-effort","quality-unknown","default-identity-unknown"]},"T-06":{"confidence":"preliminary","description_sha256":"3969aa24acccfba8eef0e99dd64a897aa5991fcb707562c9f7de023965e64097","effort":null,"evidence":["Codex active invocation and worker capabilities","Codex fresh worker dispatch with no overrides"],"kind":"session-default","model":null,"observation_date":"2026-12-20","observed_default":null,"provider":"openai","reasons":["No verified candidate with current support and requested effort","Observed permitted session route"],"route_observation":"Codex fresh worker dispatch with no overrides","row_sha256":"431cc8c1927f44ca67aadf23d02ab5018ae7776bd9f4112f7f63d07729efe2b5","status":"selected","unknowns":["verified-effort-support-unconfirmed","inherited-effort","quality-unknown","default-identity-unknown"]},"T-07":{"confidence":"preliminary","description_sha256":"bfdcc4bbd64b2dccda42817611344155dde445c5c631ed77eece6a0e070db205","effort":null,"evidence":["Codex active invocation and worker capabilities","Codex fresh worker dispatch with no overrides"],"kind":"session-default","model":null,"observation_date":"2026-12-20","observed_default":null,"provider":"openai","reasons":["No verified candidate with current support and requested effort","Observed permitted session route"],"route_observation":"Codex fresh worker dispatch with no overrides","row_sha256":"5b69acc9d7c921715d1d2c05d77ad073e2cc1165868c98799f3786f443a5f054","status":"selected","unknowns":["verified-effort-support-unconfirmed","inherited-effort","quality-unknown","default-identity-unknown"]}},"provider":"openai","selection":"complete"}

## Solution Design

### Variants
→ archived to state-archive.md

### Decision
Use an isolated CLI and pure plan projection. Resolve identities once and report structural violations without rewriting state.
adr: ADR-0053 (Accepted) — .ai/adr/0053-decomposition-contract.md

### Scope
#### In
New full plans, sequential verification and optional observed overhead.
#### Out
Parallel scheduling, production estimates and legacy conversion.

### Rejected
→ archived to state-archive.md

### Autonomous Decision
| Variant | Simplicity | Reversibility | Codebase fit | Testability | Blast radius | Total |
|---|---|---|---|---|---|---|
| Read-only projection | 5 | 5 | 5 | 5 | 5 | 25 |
| Separate mutable index | 2 | 2 | 2 | 3 | 2 | 11 |

**Winner:** Read-only projection preserves the plan as authority.
**Anti-overengineering check:** passed. No cache or third-party parser.
**Evidence:** P2, P4 and the read-only helper contract.

### Off-limits
- Frozen validation inventory, quick behavior, scheduling, classifier signals, and existing history.

### Invariants
- Every active criterion and shared interface has verifiable responsibility.
- Initial execution requires resolved interfaces and valid sequential order.
- Started evidence remains protected and historical plans retain their existing path.
- Diagnostics are deterministic and offline. Observation gaps cannot become estimated costs.

### Acceptance Criteria
- AC-01 (REQ-01, REQ-15, REQ-16, REQ-22) — Given F0, when `verify` runs, then it exits 0 with `status: pass`, `criteria.source: spec-ids`, `criteria.ids: ["AC-01","AC-02","AC-03"]` and `violations: []`; given F0 without the AC-02 row, a row `AC-09`, or a second AC-01 row, then violations `criterion-uncovered` (`AC-02`), `criterion-unknown` (`AC-09`) and `criterion-duplicate-row` (`AC-01`) respectively.
- AC-02 (REQ-03, REQ-04, REQ-06) — Given F0 variants where B-1 (chosen merge) lacks `compatible-risk`; a chosen split with codes `uncertainty`; a chosen split with code `cheaper-model`; a rejected merge with no codes; the section body `None — single module`; the body `None —`; when `verify` runs, then results are violation `boundary-row-invalid` (`B-1`), pass, violation, violation, pass and violation (`### Boundary Alternatives`) respectively.
- AC-03 (REQ-05, REQ-33) — Given F0 without the `economics:` line, with `economics: calibrated`, with the line twice, or with the line after the classifier table, when `verify` runs, then each yields `economics-line-invalid`. When the delivered text is checked, then `## Structural boundaries` prescribes the exact marker and prohibits cost, token, probability and duration estimates in plans and descriptions.
- AC-04 (REQ-07, REQ-13, REQ-35) — Given the baseline and delivered rules, when their classifier bodies are compared, then `## Autonomous Subtask Classifier` is unchanged. When Discovery's writing instructions are inspected, then `Depends On` carries each named shared-file and interface ordering constraint, the cross-repository summary is derived from those edges, and listed composite integration order alone requires no sibling edge. In F0, the two children with no dependency between them remain valid.
- AC-05 (REQ-08, NFR-01) — Given the delivered tree, when imports are scanned by AST, then both helper files use only standard-library modules and neither imports `subprocess`, `socket`, `urllib`, `http`, `ssl` or `multiprocessing`. When entry-point references are checked, then no validator, sync or CI invokes the helper or suite, only `verify` appears in the changed Discovery/batch workflows, and the usage documentation directs alternate policy evaluation to the completed golden-run process. The structural rule forbids splitting solely for a cheaper model.
- AC-06 (REQ-18) — Given F0 variants: AC-02 owner `—`; AC-02 owner `T-01`; AC-02 owner `task` with T-03's `AC-02` tag removed; AC-03 listing T-02 and T-01 with owner T-02 (T-01's criteria also tagged `AC-03`); AC-02 listing only composite T-03 with owner `—`; the interface owner `T-02` (no dependency path from T-02 to T-03a); the interface owner `T-03`; then results are `owner-missing` (`AC-02`), `owner-invalid` (`AC-02`), pass, pass, `owner-missing` (`AC-02`), `owner-invalid` (`interface:token-schema`) and `owner-invalid` (`interface:token-schema`) respectively.
- AC-07 (REQ-17) — Given F0 with the `AC-02` reference removed from T-03a's tag, F0 with `(covers: AC-01)` added to a criterion of T-02, and F0 unchanged (T-03 tagged `AC-02` as owner only), then the results are violation `tag-missing` (`T-03a AC-02`), violation `tag-unlisted` (`T-02 AC-01`) and pass respectively. Removing the otherwise eligible composite owner T-03's `AC-02` tag gives only `tag-missing` (`T-03 AC-02`) for that fixture.
- AC-08 (REQ-02, REQ-09, REQ-10, REQ-11, REQ-40, REQ-41) — Given F0 variants in strict mode with `pending-design`, `INV-3`, or `pending:Q1`, when `verify` runs, then the respective violations are `interface-contract-pending`, `interface-contract-unknown` and `interface-contract-pending`. Given F0 with `pending:Q1` and one matching question, the pre-batch mode passes. Removing or duplicating the question gives `interface-question-unknown`. In a two-interface case with both rows pointing to one invariant, both yield `interface-contract-shared`. Removing T-02's prerequisite T-01 gives `interface-order-missing` for `interface:token-schema T-02`. Listing T-01 as its own consumer gives `interface-party-invalid`. When delivery instructions are inspected, they require one question entry for a provisional contract, one invariant per answered interface and the strict gate before any branch in fresh and resumed execution. Given an answered fixture with the invariant appended and its contract updated, strict verification passes. At Validation, give the batch a letter-only answer `(a)`, then interrupt an orchestrated F0 run after recording the answer and exact shape, after clearing the batch, after writing the invariant, after updating the contract, and after a failed strict check separately. Resume each fixture and require no branch or execution-worker call before a passing strict gate, exactly one invariant with the saved shape verbatim, and no repeated request for a persisted answer. A failed strict check still blocks a subsequent resume with no new evidence. Standalone execution of a provisional plan stops before starting a worker. Repeat for direct user and verified delivery decisions. Require correct provenance, matching receipt and no replay when parent authority is missing.
- AC-09 (REQ-12, REQ-44) — Given F0 with T-03a and T-03b both targeting `src/app.py` in the same repository, when `verify` runs, then it reports `shared-file-unordered` with subject `src/app.py T-03a T-03b`. An additional glob in either leaf's target line preserves that diagnostic. Adding T-03a as T-03b's prerequisite, routing the leaf to another repository, or replacing the second exact file with `src/` each passes. Listing `./src//app.py` or listing the file as one side of a rename still reports the same unordered path. A validation fix targeting the same file as a previously delivered leaf passes the Discovery checks without resource or dependency declarations for that fix. Given a bare-ID D8 child revisiting an existing file, its correct DM-10 declaration likewise exempts it. A wrong parent or duplicate declaration reports `fix-origin-invalid`, and a Discovery child with a directory slug starting `fix-` and no declaration is still checked. The D8 writer and its delta both produce the declaration under C-5. With declared repositories, missing, duplicate, nonexistent or mismatched `working_dir:` and an undeclared `Repo` each yield `repository-unresolved`; two valid routes to different directories produce no unordered-file violation.
- AC-10 (REQ-14) — Given F0 variants with missing dependency T-07, cell `T-01 (schema)`, a T-02/T-03 cycle, or T-01 depending on itself, when `verify` runs, then the respective topology violations are `id-unresolved` (`T-07`), `depends-on-malformed` (`T-02`), `graph-cycle` (`T-02 T-03 T-03a T-03b`) and `graph-cycle` (`T-01`). The cyclic variants produce no path-dependent violations. Adding a child to two composite blocks yields `composite-membership-invalid` for the child's ID. Given T-03a explicitly depends on its own composite T-03, the result contains `graph-cycle` for `T-03 T-03a`; a new external leaf depending on T-03 with a valid unique description and resource line passes.
- AC-11 (REQ-19) — Given F0 with AC-03 `withdrawn — amendment` (T-02's `AC-03` tag removed) and no amendments section, then `withdrawal-unrecorded` (`AC-03`); with `### Description Amendments` with `- Amended: withdraw AC-03` under the existing amendment contract, pass. Merely mentioning AC-03 in an amendment still yields `withdrawal-unrecorded`; given a multi-phase F0 whose spec has AC-01–AC-03 in the preamble's `## Acceptance Criteria`, a `## Phase 1` and a `## Phase 2` section without criteria, `state.md` lines `active_phase: 1` and `## Spec Phases` with `- phase 1: in-discovery — Core — <dir>` and `- phase 2: deferred — Later — —`, and AC-03 `deferred — phase 2` (tag removed), with a matching cited phase assignment, passes. Missing the assignment, referencing the active phase, a nonexistent phase even if a status line names it, or an earlier phase marked deferred each yields `deferral-invalid` (`AC-03`).
- AC-12 (REQ-15, REQ-42) — Given spec variants: items without ids (three items); mixed ids; duplicate `AC-01`; an `Acceptance Criteria` heading only inside a fenced block with Assumptions with two items beginning `DC-1` and `DC-2`; no criteria and no DC ids; a multi-phase spec with criteria in phases 1 and 2 and `active_phase: 2`; a heading `## 12. Acceptance criteria` with items `AC-01`, `AC-02`; a heading `## Acceptance Criteria` whose body is one paragraph; then `criteria` is `spec-ordinals` `["SPEC-1","SPEC-2","SPEC-3"]`; `spec-ordinals`; `spec-ordinals` with `notes: ["duplicate-ids"]`; `derived` `["DC-1","DC-2"]`; `none` with violation `criteria-absent`; scope `phase 2` with only preamble and phase-2 items; `spec-ids` `["AC-01","AC-02"]`; and `spec-ordinals` `["SPEC-1"]` with `notes: ["unstructured"]`; every other case has `notes: []`. Given the source withdrawal forms in DM-1 and `**AC-14** — Withdrawn` alongside an active item, only the active ID belongs in Coverage. With all items withdrawn, the supplied `DC-<n>` items are the derived criteria; without them report `criteria-absent`. When the analyzer text is inspected, it writes one distinctly labeled assumption item for each criterion derived in full-flow mode.
- AC-13 (REQ-20) — Given F0 with T-02's resources line removed, duplicated, or `- Exclusive resources: none, port 8080`, then `resources-line-invalid` (`T-02`) each time; with `- Exclusive resources: port 8080`, pass.
- AC-15 (REQ-22, NFR-02–NFR-04) — Given F0, two `verify` runs print identical bytes and leave every fixture and temporary helper directory entry unchanged, including bytes, mode and mtime for files and no added or removed entries. Apply the same snapshot assertion to two `overhead` runs. An unknown option, a repeated `--task`, a missing `plan.md` and a non-UTF-8 `plan.md` each exit 2 with empty stdout and one stderr line matching C-2 that contains no fixture text; `ast.parse` of `scripts/decomposition.py` with `feature_version=(3, 7)` succeeds; running the entry in-process with `sys.version_info` patched to `(3, 10, 0)` exits 3 with `unavailable: python` before the engine is loaded; and an engine replaced (in a temporary copy) by one raising `RuntimeError` exits 2 with `internal-error: RuntimeError`.
- AC-16 (REQ-23) — Given the delivered workflows and rules, when the full-flow finalization instructions are read, then the C-5 gate precedes compression and completion, exits 1 and 2 stop with the C-4 or C-2 diagnostic, and exit 3 and unavailable helper fall back to the same manual checks. The only allowance for pending contracts is the pre-batch orchestrated path. The canonical verification rule maps every C-4 code to its responsible step.
- AC-17 (REQ-25, REQ-26) — Given F0 after execution with a spec 015 DM-10 summary file (T-01 attempts 1/1), `verification/reviews/T-01/1.json` (a valid 017 DM-7 `review_record` object, `scope: full-leaf`, two checks `executed`) and `2.json` (likewise valid, `scope: finding-led`, one `executed`, one `reused`), T-01 notes with two `context-packet:` entries, spec 014 DM-8 records for both digests, a valid composite `full-integration` record for T-03, and `## Repair Episodes` holding `- T-01.E1 | opened | …`, `- T-01.E1.A1 | reserved | slot local | …` and `- T-01.E1 | closed | …` lines, when `overhead` runs with both options, then T-01 shows `attempts {"implementer":1,"validator":1}`, `reviews {"records":2, "scopes":{"finding-led":1,"full-leaf":1},"checks_executed":3,"checks_reused":1}`, `packets.count` 2 with per-part byte sums equal to the records, `repairs {"episodes":1,"attempts":{"local":1, "escalated":0},"closed":1}`, T-02 shows `repairs` with all zeros, `sources` lists both files with their SHA-256 sorted by `input`, and `not_reported` is `["cost","tokens","tool_output_bytes"]`. T-03 reports one `full-integration` record. Rerunning on identical evidence produces byte-identical stdout with no raw note text.
- AC-18 (REQ-26) — Given the same task without options, without `verification/`, with no `context-packet:` entries and without `## Repair Episodes`, then every leaf has `attempts`, `reviews`, `packets` and `repairs` `null`, `unavailable` holds one entry per leaf and field with reasons `controller-summary-absent`, `no-records`, `no-packet-entries` and `no-repair-ledger`, `sources` is `[]`, and none of those absent observations is represented as a zero. Given a records file missing one digest, `packets.bytes` is `null` with `context-record-missing`; given a summary naming `T-09`, exit 2 `summary-mismatch`. A summary with the same leaf IDs and a different `task_id` also exits 2 `summary-mismatch`. A malformed explicit option file exits 2 with `input-invalid` and empty stdout. A wrong-scope review record at `2.json` makes that subject's `reviews` null with `review-record-invalid:2.json`. A duplicate packet digest with conflicting counts makes the aggregate bytes null with `context-record-conflict` while preserving the count. Invalid, missing and duplicate validation statuses yield null with no-validation-status and expose no raw text.
- AC-19 (REQ-27) — Given the archived task 007 and its archived specification under a temporary root in their existing relative layout, when explicitly verified the result contains `section-missing` for Coverage, Interfaces and Boundary Alternatives, and `economics-line-invalid`, with no `criterion-uncovered`. When the updated batch instructions are checked, then they preserve the completed legacy path whenever all four new artifacts are absent and apply the full contract if any is present. For the legacy fixture, the standalone initial execution path and Validation keep their existing behavior without requiring any 020 record. AC-08 covers the separate standalone gate for new-contract tasks.
- AC-20 (REQ-28) — Given a task with `flow: quick` and no `plan.md`, `verify` exits 0 with `status: not-applicable` and `violations: []`; and `rules/contract-quick-flow.md` is unchanged by the delivery (`git diff <base> -- rules/contract-quick-flow.md` empty, where `<base>` is `git merge-base HEAD main` of the delivery branch; this part is checked at Validation, not by the suite).
- AC-21 (REQ-29) — Given the delivered tree, then `workflows/discovery-decompose.md`, `workflows/discovery-design.md`, `scripts/decomposition.py` and `scripts/decomposition_engine.py` contain neither `effort-input` nor `quality_floor`, and no DM-7 or DM-9 key contains `complexity`.
- AC-22 (REQ-30, REQ-36) — Given the implementation branch, when compared with its merge base as in AC-20, then the diff under the frozen validator paths and `tests/` is empty. In updated C-5 rules, workflows and templates the only removed baseline line is the one containing the shared-file sentence, whose adjacent parallelism sentence remains. All C-5 anchors remain, and both `python3 tests/workflow-instructions.py` and `bash scripts/validate-contracts.sh` exit 0.
- AC-23 (REQ-31, REQ-01, REQ-06, REQ-20, REQ-43) — Given the delivered tree, when the contract is inspected, then each of C-5's current rule headings resolves uniquely, including the protection list in contract-spec-phases and Decomposition Rules in contract-subtask-decomposition, the protected plan list contains both tables, the boundary subsection and marker, and the workflows cite their canonical rules. The decompose instructions require the DM-2 table, a DM-3 section with a table or `None`, and DM-6, analyze requires prefixed `DC-<n>` items, and the subtask template gives DM-4 and DM-5 syntax. The merge-code list is defined once.
- AC-24 (REQ-24) — When the standalone suite checks the delivered text, then decompose, design and batch reconciliation each link to the canonical started-record rule, which covers both status sources, all five preserved record categories and the pre-write stop. At Validation, run each writer against an authorized disposable F0 rerun where T-01 has a started status and the proposed change touches a protected row, covers tag, resource declaration, or invariant text/ordinal. Require a blocker naming the affected record, no write call targeting it, and byte equality for its owning files (plan, description or state). A proposal affecting only unstarted records proceeds under the existing Guard.
- AC-25 (REQ-32, REQ-37, REQ-38) — Given the delivered tree, then `.ai/principles/domain.md` has vocabulary rows (lines starting `| **<term>** |`) for Spec criterion, Coverage, Covers tag, Integration owner, Interface contract and Boundary alternative; `.ai/adr/index.md` has a row with status `Accepted` whose title contains "decomposition"; `.ai/memory/architecture.md` and `scripts/README.md` contain `scripts/decomposition.py`; and `docs/USAGE.md` contains `decomposition.py overhead`, `--controller-summary` and `--context-records`.
- AC-26 (REQ-39, REQ-18) — Given F0 variants: an `## Interfaces` name `Token_Schema`; two rows named `token-schema`; `Contract` `TBD`; a `## Coverage` `Subtasks` cell `T-01 and T-02`; owner `T-01` on a withdrawn row with valid amendment and no covers tag; a second `## Coverage` heading; a `## Coverage` header `| Criterion | Leaves | Owner |`; owner `task` for AC-01 with the `AC-01` item removed from the Solution Design criteria; owner `task` for AC-01 with F0's Solution Design criteria; then results are `cell-invalid` (`## Interfaces Token_Schema`), `cell-invalid`, `cell-invalid`, `cell-invalid`, `cell-invalid`, `section-duplicate` (`## Coverage`), `table-malformed` (`## Coverage`), `owner-invalid` (`AC-01`) and pass respectively. In the otherwise valid withdrawn-owner fixture, the full violation set is the single `cell-invalid` for the Coverage row.
