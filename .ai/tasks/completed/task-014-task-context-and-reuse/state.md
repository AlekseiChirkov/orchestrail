spec_path: .ai/specs/completed/014-task-context-and-reuse.md
flow: full

## Phases
- discovery: complete
- execution: complete
- validation: complete

- finalization: complete
## Task Analysis

→ archived to state-archive.md

### Assumptions

- Start from clean local and remote `main` at `0853ab03e6d4c59433390d710af3869adf5cc991`. The implementation prerequisite is complete and archived in `.ai/specs/completed/013-context-tiering.md`. The budget meter and offline golden suite are present.
- The specification has one delivery scope without a phase manifest. Run full, autonomous orchestration with pull requests enabled.

- Discovery rechecked moved facts on the exact prerequisite: worker context at `rules/bootstrap-atomic-execution.md:12-43` and `rules/bootstrap-atomic-validation.md:12-37`; fresh dispatch at `workflows/spec-run.md:359-438`; shared writes at `rules/contract-orchestration-state.md:6-24`; and stable substitution at `rules/contract-workflow-context.md:25-39`. Template sources and current table and progress grammars remain authoritative.
- The unchanged validator discovers new rules dynamically in `scripts/validate-contracts.sh:1447-1460`. Its exact workflow anchors must survive. Refresh only the three pre-existing raw dependency digests for `workflows/spec-run.md` and the dependent exception-manifest seal when that workflow changes. No acceptance expression, expected result, test logic or deployment script may change.
- The prerequisite atomic validation bootstrap is already 296 words, so the exact seven-word insertion would make 303. Keep its bootstrap section byte-identical after reversing the insertion and shorten equivalent framing outside that section to meet the 300-word limit. Preserve the entire atomic execution rule after reversal. Record both prerequisite-related reconciliations explicitly.
- Discovery cannot record a design-basis line because the helper does not exist at the starting revision. The resulting unrecorded status is supported.
- Flow: full — gate: 1fail 2fail 3fail 4fail.

## Open Questions (batch)

None.

## Decomposition
- decomposition: complete
- subtasks: T-01, T-02, T-03, T-04, T-05

## Subtask Progress

T-01 | Build and verify stable context packs | atomic-tests: green | atomic-execution: complete | atomic-validation: complete
  last_action: Independently reviewed against the scoped acceptance and recorded evidence.
  target_files: scripts/context-pack.sh, scripts/context-pack.py, scripts/check-context-pack.py
  blocker: none
  notes: tdd: contract and integration — standalone acceptance and effect isolation. tdd: red digest — 604ebc01b8a4cf9793bca59e1296a3cd8995a5970fb13ada7dd7b44f75a5c5b7. 31 methods and 42 expected assertions report the absent launcher or engine. Stderr SHA-256 b379831a3fb2611c4148b28df569d7f3ebdc0d7ef174cc17581cda33133f4ca0.
  notes: GREEN — 31 frozen standalone acceptance methods passed. Retained GREEN stderr digest b13c7c7aa005722e1b43dd493ae907e5243703b5fa0a94bc0cef2acfe1fe03a8. The launcher syntax and bytecode-free compilation pass.
  notes: Final GREEN source matches the recorded implementation commit. The exact source passes all 31 tests in the retained output with SHA-256 414ddd8752956eb84e3229dfd8d9cd8e323294611ef71e51cbd53850d2b148c2.
  notes: Independent review requires work on three reproduced cases: source symlink replacement between containment and open, launcher startup imports from an inherited Python path, and blocking reads of nonregular pack artifacts. The original 31 tests passed. Recovery stays on the same leaf and retains both original commits.
  branch: feat/stable-context-packs
  base_branch: main
  base_commit: 0853ab03e6d4c59433390d710af3869adf5cc991
  notes: tdd: recovery red — Four new tests reproduce six assertions across the source race, inherited startup path and two artifact-read sites. The original 31 tests pass unchanged. Test file SHA-256 44cbb16a466bab0e6e1351d8d9f4e49ac73a7097e5cd51e4f41f835a0f1db9cc. Stderr SHA-256 cb67f61a1ac467a868a5eea9edcc6479572dad9f12f85fedbc10983a8b2b1101.
  notes: tdd: recovery green — All 35 tests pass, including the four exact regression methods. Stderr SHA-256 88b9daa0dd275959a926266fd7f4c67f5428815d573ea4b754cd1d7c87a63103. The candidate awaits a separate retest.
  notes: Independent recheck passed all 35 tests and verified both exact recovery checkpoints. It found one further compatibility regression: a source readable through a search-only ancestor was rejected by the new directory open mode. Continue with a separate test-first correction on this branch.
  notes: tdd: recovery red — A readable stable source is rejected through a search-only ancestor. All 35 earlier tests pass. Test file SHA-256 f645615c71b76224d1b0a3670a032e58899ef35c27d1bda38dcfd3f270848867. Stderr SHA-256 20d5c392693062924fd97ff5b5853405603bab48c6e765aafd908c8c98ad9b1f.
  notes: tdd: recovery green — All 36 tests pass with directory search access and no-follow semantics. Stderr SHA-256 6359cbd5fb7f491096edbf428fc0aa580a10ac2eb51e330f9fff20b8d3ead68f.
  notes: Independent DONE at 9a7ece33e76843cca91f1e707528d57be9cf5242. All 36 checks, launcher syntax and exact test-only parent verification pass. Both original checkpoints and the two recovery pairs are preserved. Proposals: none.
  notes: review checkpoint — Independent review disposition and final recovered test evidence were committed before draft publication.
  commits: ef21e104615e5825957f4aa8464848b7db5655bc, 35675f506200fb5d2686192012d7e0564624c472, b17ff4385d49769ef33300aee74ec8074ff88e85, d8b7a4bdb9f508c6b332d205506b2723d8ab6cbb, c122074792380475fd8b9918233d20894dac78dd, 9a7ece33e76843cca91f1e707528d57be9cf5242, e57e8e9125f956151b5e3668ab7c7831dfb6fd91
  pr: https://github.com/AlekseiChirkov/orchestrail/pull/207

T-02 | Build and verify immutable role packets | atomic-tests: green | atomic-execution: complete | atomic-validation: complete
  last_action: Independently reviewed against the scoped acceptance and recorded evidence.
  target_files: scripts/context-pack.py, scripts/context-pack.sh, scripts/check-context-pack.py
  blocker: none
  notes: tdd: contract and integration — standalone acceptance and effect isolation. tdd: red digest — 7b2d3da145cebdc08b8a918d8750775a214146613f90718bbdfd89272111e5bd. All 36 stable tests pass. 43 added tests fail as expected because the unchanged parser does not recognize packet or basis. Role-test digest 11d54ee86c22a426f615baa1ce71344c169b7a755e42ab5f9cdab924f31c1db0.
  notes: GREEN — all 79 tests pass, including the network namespace case and all 36 preserved stable tests. Stderr SHA-256 f2d7bad212b5100a7e90f3beb64821805ac2a8d907a2206bdfa36fd7ad0d45c7. Standalone syntax and compilation checks pass.
  notes: Independent review confirmed all 79 tests and exact checkpoint bytes. It requires four documented corrections before publication: missing-parent source reasons, description input type, kind on invalid packet names, and selected specification source containment. Retain the original history and repair on this branch.
  branch: feat/role-context-packets
  base_branch: feat/stable-context-packs
  base_commit: e57e8e9125f956151b5e3668ab7c7831dfb6fd91
  notes: tdd: recovery red — 79 prior tests pass. Four exact packet interface cases fail. Test file SHA-256 fc498daca956c2e8442e0acadd2960d309506fc7c203163a9e7ba41036558397. Stderr SHA-256 5a9ac25e8ccc44265e54fb2273256e2a2a1f93f7aea4d20a053140d04806b1bd.
  notes: tdd: recovery green — All 83 tests pass, including the four explicit diagnostic and metadata checks. Stderr SHA-256 487cd0845bead03aefb0671813b46ef35eea0c3dc73c9757fbddf76122100976.
  notes: Independent recheck at 5599d726486e076ceb8a48e28dd18131df6071cc passed all 83 tests. It found two broader cases to cover: report other applicable source changes after an incomplete requested part, and keep the recognized role kind when body verification fails. Preserve all earlier checkpoints.
  notes: tdd: recovery red — 83 prior tests pass. Three additional cases fail at the exact unresolved-part reasons and parsed role kind boundaries. Test file SHA-256 5218682a957947a30cfa2abfbd3b17226ad5385ecf6cb639100d17f104ebcb03. Stderr SHA-256 687570d6bdc4701074fb6e801e64b118a0503500b0b53d5137ac18eaa42a39ca.
  notes: tdd: recovery green — All 86 tests pass. Refused requested parts retain other safely derived changes and recognized manifest kind survives body errors. Stderr SHA-256 d7e81153332dc648907777596630ac5f53cadc8d6bb383743f0d9212fad6d8c2.
  notes: Independent recheck at a8f4cd05f406a113fce7f357a63e186c225f144b passed all 86 tests. A deleted standalone task root was still incorrectly treated as outside-root instead of stale and unresolvable. Record exact absent descendants without trying to read them.
  notes: tdd: recovery red — The standalone task-root fixture distinguishes invalid input from disappearance. 86 earlier tests pass. Test SHA-256 efd19360d6d32e3b9cf4a8b8f946758ff8bf4110f6918652462a6bde254a5ca7. Stderr SHA-256 77ba2ea631042a22282d7dbe105f0daf6014162a8a67836c5aca1b9dbc9fdebc.
  notes: tdd: recovery green — All 87 tests pass. The previously present descendants of a removed standalone task root are reported as disappeared, while other requested sources retain their diagnostics. Stderr SHA-256 d5928f31450af6859cb2fb54dff46b91f4748f24bc6c51bfb0fe3b6bb0801404.
  notes: Independent DONE at 3897ac5965ba36ed3b61ee6e42a6976333e1a1d4. All 87 maintained tests, syntax, compilation and the exact test-only parent check pass. All three recovery pairs and both original checkpoints remain intact. Proposals: none.
  notes: review checkpoint — Independent review disposition and all exact packet verification receipts were committed before publication.
  commits: 78253b930f950f3091a64874ee6b708033726a39, 3c600538b0a83a19bbb4243c97d159f389ba27fd, 23a909956de0915058cf96a40446733bdab174a1, 5599d726486e076ceb8a48e28dd18131df6071cc, be121f401f573a32b653d9e8808727431d3a890a, a8f4cd05f406a113fce7f357a63e186c225f144b, 911dc38cf936200075a8b2d66d3e707a08f70063, 3897ac5965ba36ed3b61ee6e42a6976333e1a1d4, 8da4d4e19011cda8fe92740f6829a971b7c865e5
  pr: https://github.com/AlekseiChirkov/orchestrail/pull/208

T-03 | Define context packet consumption rules | atomic-tests: green | atomic-execution: complete | atomic-validation: complete
  last_action: Independently reviewed against the scoped acceptance and recorded evidence.
  target_files: rules/contract-context.md, rules/contract-workflow-context.md, rules/bootstrap-atomic-execution.md, rules/bootstrap-atomic-validation.md, rules/contract-orchestration-roles.md, rules/contract-orchestration-state.md, docs/audits/2026-11-25-rule-migration-map.md, scripts/check-context-pack.py, scripts/check-lint-instructions.py
  blocker: none
  notes: tdd: contract and integration — standalone acceptance and effect isolation. tdd: red digest — 753199cf20c9ceba5cb9a03c379784db16fda54d898b31450fcd60e6c5b1a756. All 87 earlier tests pass. Thirteen additive rule tests report 14 expected failures while the rule and required citations are absent. Full runner SHA-256 f63d81c76d2e4e6985db8bff921cd4d347e37355c7c322ec5a562d26679c0073.
  notes: All 100 context checks pass at the rule implementation. Separate instruction lint found two historical fixture tokens interpreted as current names. The full standalone instruction suite identified the same issue in three tests and the additional rule missing from two exact inventories. Correct only test data representation and the additive expected name before the production checkpoint.
  notes: Test-only amendment: both closed inventory checks fail solely for the absent new rule in the prior sealed tree. Stderr SHA-256 dd718bdaff5430ac15ce64f8b77983e147c6ad0c14e5b7fc82461944726068ab. The historical fixture input and expected output remain byte-identical with digests 80ee4bc9c32008a680680975cd09533761a0e7b1acc223ad5d4e5cdea9e3261b and 6a3d6e35f74ea912cccf8d244af8ee924a46cf63bec24b1dc8d142bfeb0f66cd. No rule or linter code is in this test commit.
  notes: GREEN — all 100 tests and direct instruction lint pass. Measurement check and all 288 context-tiering tests pass. Word counts: packet rule 611, roles 692, atomic execution bootstrap 332, atomic validation bootstrap 297. Maintained suite output SHA-256 1934ca07b2208f31512ec9fbdbf0c04a5fb720027ef98d083216784f593f5c20.
  notes: Independent DONE at a303a03eca6f6a0cc6a2c9c6d236cfb598909221. All 100 tests, declared rule reach, exact anchors and notes patterns, direct lint, measurement and both bootstrap reversals pass. All 87 standalone instruction and 288 context-tiering tests pass. Proposals: none.
  branch: feat/context-packet-rules
  base_branch: feat/role-context-packets
  base_commit: 8da4d4e19011cda8fe92740f6829a971b7c865e5
  commits: 30761a37937c8a8c52bb4a08620cd586ae0ca245, 7daf5ffeb1c971bfa34f51bafc6df83ec752c5a4, a303a03eca6f6a0cc6a2c9c6d236cfb598909221
  pr: https://github.com/AlekseiChirkov/orchestrail/pull/209

T-04 | Wire context packs into workflow dispatch | atomic-tests: green | atomic-execution: complete | atomic-validation: complete
  last_action: Independently reviewed against the scoped acceptance and recorded evidence.
  target_files: workflows/context-pack.md, workflows/spec-run.md, workflows/discovery-design.md, scripts/check-context-pack.py, tests/fixtures/validator-runtime/source_guard_exceptions.json, tests/fixtures/validator-runtime/source_guard.py
  blocker: none
  notes: tdd: contract and integration — standalone acceptance and effect isolation. tdd: red digest — 5adad00fb3100e2468f64bb1800281cad420b4e6c7a3d24023166c1a08decf8c. All 100 earlier tests pass unchanged. Thirteen appended tests fail because the packet requests, handoff records, stable source list and basis capture are absent. Full runner SHA-256 1097957525ff87bbf992ac3f0da73aebc6741188e7ae6e896bcb71b7696c8455.
  notes: GREEN — 113 maintained tests pass, plus the source guard, direct instruction lint and measurement checks. Byte comparison against the task baseline proves exactly three existing workflow dependency hashes and their sole manifest seal change under tests/. Raw suite SHA-256 55eef5eea46fa9f3ad57964b0c813dcde21eb0736a4c680170678c993cdf62ad.
  notes: Independent DONE at f4af8e5ee910fa8e55ad0765c0c12921b4cce331. All 113 maintained tests, direct instruction lint, measurement and nested source guard pass. Repository routing 38, model workflow 30, native checkpoints 5 and finalization workflow 83 pass. The exact four hash values under tests/ are the only frozen-source changes. Proposals: none.
  branch: feat/context-packet-dispatch
  base_branch: feat/context-packet-rules
  base_commit: a303a03eca6f6a0cc6a2c9c6d236cfb598909221
  commits: 34dfd85e8a8688a7c5c6020edbcb9de8ca57a2ce, f4af8e5ee910fa8e55ad0765c0c12921b4cce331
  pr: https://github.com/AlekseiChirkov/orchestrail/pull/210

T-05 | Document and verify context packet delivery | atomic-tests: green | atomic-execution: complete | atomic-validation: complete
  last_action: Independently reviewed against the scoped acceptance and recorded evidence.
  target_files: scripts/check-context-pack.py, scripts/README.md, docs/USAGE.md, docs/PIPELINE.md, .ai/principles/domain.md, .ai/memory/architecture.md, .ai/context/runbook.md, .ai/context/environment.md, .ai/adr/index.md, .ai/adr/0034-task-014-reusable-context-packets.md, workflows/context-pack.md, scripts/check-lint-instructions.py
  blocker: none
  notes: context-packet: implementer sha256:59bb1a06d331873d71cc79e0a64057400207d46a6e20ce2a1082dbcaa5168bf4; context-receipt: implementer packet sha256:59bb1a06d331873d71cc79e0a64057400207d46a6e20ce2a1082dbcaa5168bf4 fresh epoch 1; context-expansion: implementer rules/contract-context.md — interface; context-expansion: implementer spec:014-task-context-and-reuse.md → Contracts & Interfaces — interface; context-expansion: implementer spec:014-task-context-and-reuse.md → Acceptance Criteria — interface; context-expansion: implementer work:scripts/check-context-pack.py — interface; context-expansion: implementer work:scripts/README.md — interface; context-expansion: implementer work:docs/USAGE.md — interface; context-expansion: implementer work:docs/PIPELINE.md — interface; context-expansion: implementer local:principles/domain.md — interface; context-expansion: implementer local:memory/architecture.md — interface; context-expansion: implementer local:context/runbook.md — interface; context-expansion: implementer local:context/environment.md — interface; context-expansion: implementer local:adr/0034-task-014-reusable-context-packets.md — reference
  notes: tdd: contract and integration — standalone acceptance and effect isolation. tdd: red digest — c176617a32247e28f4933525345d53e88493d45917cc999d358f60e232848693. All 113 preceding tests pass. Fifteen added documentation tests report 30 expected assertion failures for missing documentation and the draft decision record. Raw runner SHA-256 4d1b37cbef1548ccae47dd82f0606d523043557f3347ed70cee963396c6b1976.; context-packet: implementer successor sha256:dbe9a66cdc297b9f92e6b09b140ff64f4af014db9176a37ab5e751718606e401 — source-changed; context-receipt: implementer packet sha256:dbe9a66cdc297b9f92e6b09b140ff64f4af014db9176a37ab5e751718606e401 fresh epoch 1; context-expansion: implementer spec:014-task-context-and-reuse.md → DM-11 Notes entries — interface; context-expansion: implementer spec:014-task-context-and-reuse.md → C-8 Contract exposed to other specs — interface; context-expansion: implementer work:scripts/check-context-pack.py — interface; context-expansion: implementer work:scripts/README.md — interface; context-expansion: implementer work:docs/USAGE.md — interface; context-expansion: implementer work:docs/PIPELINE.md — interface; context-expansion: implementer local:principles/domain.md — interface; context-expansion: implementer local:memory/architecture.md — interface; context-expansion: implementer local:context/runbook.md — interface; context-expansion: implementer local:context/environment.md — interface; context-expansion: implementer local:adr/0034-task-014-reusable-context-packets.md — reference
  notes: GREEN — all 128 maintained tests pass, including all 15 delivery checks. The former usage ledger line and historical name table retain their original bytes. The independently verified decision is Accepted. Exact maintained suite stderr SHA-256 6d03cb334750984a47b7f51179d4b47b5ca2259515fed16894725d7e5f00ec3d.; context-packet: validator sha256:a2f9985bfabf34eb23f3a975f00438a31f9a2499dd2fe0084f62faa1228c57bb; context-receipt: validator packet sha256:a2f9985bfabf34eb23f3a975f00438a31f9a2499dd2fe0084f62faa1228c57bb fresh epoch 1; context-expansion: validator work:rules/contract-context.md — interface; context-expansion: validator task:T-05-context-packet-delivery/description.md — interface; context-expansion: validator spec:014-task-context-and-reuse.md → DM-4 Manifest, schema version 1 — interface; context-expansion: validator spec:014-task-context-and-reuse.md → DM-8 Result record — interface; context-expansion: validator spec:014-task-context-and-reuse.md → DM-11 Notes entries — interface; context-expansion: validator spec:014-task-context-and-reuse.md → C-1 Command line — interface; context-expansion: validator spec:014-task-context-and-reuse.md → C-2 Exit codes and error codes — interface; context-expansion: validator spec:014-task-context-and-reuse.md → C-8 Contract exposed to other specs — interface; context-expansion: validator spec:014-task-context-and-reuse.md → C-10 Files created or changed by the implementation — interface; context-expansion: validator spec:014-task-context-and-reuse.md → Acceptance Criteria — interface; context-expansion: validator spec:014-task-context-and-reuse.md → Traceability — reference; context-expansion: validator work:scripts/check-context-pack.py — interface; context-expansion: validator work:scripts/context-pack.py — interface; context-expansion: validator work:scripts/context-pack.sh — interface; context-expansion: validator work:workflows/context-pack.md → ## Sources — reference; context-expansion: validator work:scripts/README.md — interface; context-expansion: validator work:docs/USAGE.md — interface; context-expansion: validator work:docs/PIPELINE.md — interface; context-expansion: validator local:principles/domain.md — interface; context-expansion: validator local:memory/architecture.md — interface; context-expansion: validator local:context/runbook.md — interface; context-expansion: validator local:context/environment.md — interface; context-expansion: validator local:adr/index.md — reference; context-expansion: validator local:adr/0034-task-014-reusable-context-packets.md — reference; context-expansion: validator local:tasks/completed/task-002-git-source-of-truth/state.md — invariant
  notes: Independent documentation review at 0c0e0a2ea2d649ff7f444f08f6da12e33c44b324 passed all 128 tests and the targeted checks. The validator loaded its fresh packet after the shared updates. Direct lint and measurement pass. Full default validation, isolated deployment checks and Golden Runs execution are the outstanding release gates.
  notes: The sealed release instruction suite found a historical consumer citation added by the documentation and a missing exact check-only stop line from the original workflow. Its export fixture reported the same missing line. Restore the operative stop and exact disabled-value rule, and express the glossary definition without renaming a historical migration reader. Preserve the existing tests and reverify the final commit. Original failure stderr SHA-256 1904cba589bc17ed2f0ba28aed8590eef7dfbb0be1754a2549326fe47ce3aee8.
  notes: The original release instruction assertions reveal two failures after restoring the historical line, including a closed-counter rejection of the newly required helper stop. The staged expectation adds one exact optional-helper decision line to the closed set. All old expected lines and equality assertions are unchanged. The focused legacy, export and consumer-list tests pass after both corrections.
  notes: Independent DONE at b37a2d6f762bb4a24c413e92252de7d3bba33f25, including the compatibility recheck. 128 maintained, 318 offline golden, 877 default, 87 instruction and 69 deployment checks pass. Lint, measurement and exact frozen source proof pass. Two default private hygiene checks are optional skips. Proposals: none.
  branch: docs/context-packet-delivery
  base_branch: feat/context-packet-dispatch
  base_commit: f4af8e5ee910fa8e55ad0765c0c12921b4cce331
  commits: 861cfd37bf363cf9d52e2dddfea1eaad39c35b3c, 0c0e0a2ea2d649ff7f444f08f6da12e33c44b324, 2a8d75fd9730b443c399af341d7cce828c7ca7a5, b37a2d6f762bb4a24c413e92252de7d3bba33f25
  pr: https://github.com/AlekseiChirkov/orchestrail/pull/211


## Model Selection

selection: complete
provider: openai
catalog: ~/.config/orchestrail/model-catalog.md
catalog_refreshed: 2026-11-09 (dated notice retained)
support: current worker override schema and same-day Codex capability cache (2026-12-03)
actual execution identity and effort: unobserved
- T-01: gpt-6-astra, verified, quality floor 5, reasoning recommendation xhigh, no qualified cost comparison, description_sha256: 8038608c8d28775d2eec156af6785edcbadcc94569b1b6f699c44b14c12d2b9e, row_sha256: 9b8463dbe073d614e89e83f44f314bd4faf5d705641b73fd726a7b3b04f6b111
- T-02: gpt-6-astra, verified, quality floor 5, reasoning recommendation xhigh, no qualified cost comparison, description_sha256: d468e142abf5bc42b880993f28cf14b138ebc86683403f5f7d02885aa5ab3d09, row_sha256: 77254441cebb9b3f2f7398e88f74d4f2977d14f9053ef25428dc3dc8ba6fccdf
- T-03: gpt-6-astra, verified, quality floor 3, reasoning recommendation high, no qualified cost comparison, description_sha256: 2d84787514af40d541fb322b7c94671c7949b5740a53e8a243f8f00ecb19b3dd, row_sha256: 60a853b85e646cb4431e131afb248197a03e55d356d50b62390f193747f3f527
- T-04: gpt-6-astra, verified, quality floor 5, reasoning recommendation xhigh, no qualified cost comparison, description_sha256: 661cb15ca709fca61f3425fcf94d8d9c223f7d72c9254d6c67e73a3ee513c66e, row_sha256: 6c61d84b6c8f39107e5af8cfc59bba7560ede96add51c441bbeebccb7d7aee53
- T-05: gpt-6-astra, verified, quality floor 3, reasoning recommendation high, no qualified cost comparison, description_sha256: a4e98798f970a4e0d5a33bcdc58f51fbcc675003f09499de3200250001decbd7, row_sha256: 2462a836957ef7eba6b0a901977b60af6cb2c6ee202ab9c1e0f26d4dfa618844

## Solution Design

### Variants

→ archived to state-archive.md

### Decision

Use the optional standard-library helper. Preserve a byte-identical stable prefix and independently verify each rendered part. Publish the stable pack by atomic replacement and role packets by exclusive content-addressed linking. Keep dispatch, expansion and all state ownership in the existing workflows.

adr: .ai/adr/0034-task-014-reusable-context-packets.md (Accepted)

### Autonomous Decision

| Variant | Fit | Simplicity | Consistency | Reversibility | Risk | Total |
|---|---|---|---|---|---|---|
| Optional verbatim helper | 5 | 4 | 5 | 5 | 5 | 24 |
| Workflow summaries | 1 | 4 | 2 | 3 | 2 | 12 |
| New execution runtime | 2 | 1 | 1 | 1 | 2 | 7 |

The first variant is required by the verbatim, deterministic and fail-open contract. It leaves all workers and deployment adapters in the current execution model.

### Scope

- Stable packs and immutable role packets, exact manifest and result records, strict source containment, and Git snapshots for validators.
- Read-only freshness checks, optional bootstrapping and direct-source fallback, receipts, design basis, and documentation.

### Rejected

- Metadata-based staleness, model summaries, automatic packet collection, or extra runtime dependencies.

### Off-limits

- Preserve test-first ordering, status vocabularies, existing workflow stops, shared writers, Git rails, the offline golden expectations and deployment script bytes.
- Keep the default validator and frozen test expressions byte-identical. The only allowed test fixture maintenance is the exact existing dependent hash refresh declared in Assumptions.

### Invariants

- Source contents determine freshness. Stable context excludes task state, git and time. A failure cannot publish a partial or corrupt packet.
- Unrequested parts do not affect a scoped verdict. Canonical evidence and accepted requirements keep precedence. Workers use the fallback when context cannot be proved.
- The rule deployment and measurement mechanisms remain intact and use existing adapters.

### Acceptance Criteria

- Verify every fixture and text-contract criterion from the specification independently in the standalone acceptance suite.
- Verify the unchanged default validator, standalone instruction lint and measurement check, and provisioned offline Golden Runs.
- Prove byte-preserved frozen checks and deployment scripts, the closed original source-guard inventory, and isolated installation of the new rule.

### Description Amendments

- 2026-12-03 — The role packet leaf also keeps the launcher's usage comment in sync with the newly available commands. The launcher's executable behavior and the leaf's acceptance scope stay unchanged.
- Original: Target files are `scripts/context-pack.py` and `scripts/check-context-pack.py`.
- Amended: Target files also include the usage comment in `scripts/context-pack.sh`.

- 2026-12-03 — The packet rule adds one canonical name to the closed standalone instruction-suite inventories. The historical parser fixture stores the same input and expected path bytes as fixture data so instruction lint does not interpret the old spelling as an active reference.
- Original: The rule leaf stages only its packet acceptance suite and instruction changes.
- Amended: It also stages the exact additive expectations in `scripts/check-lint-instructions.py`. Existing assertions, fixture behavior, the default validator and deployment scripts are preserved.

- 2026-12-03 — Release verification found one protected stop line omitted from the stable-pack workflow. Restoring it keeps the historical migration assertion executable. The disable clause also uses the helper's exact enabled values.
- Original: The delivery leaf completes documentation and release verification.
- Amended: Its release checkpoint also restores the protected check-only stop in `workflows/context-pack.md` and keeps the glossary prose independent of historical reader inventories.


## Execution Report

Every planned leaf has an independent review. Each recovery keeps the preceding
expected-failure and implementation commits. There is no deferred leaf or pending
atomic improvement proposal.

| Leaf | Status | Scope evidence |
| --- | --- | --- |
| T-01 | reviewed | 36 stable pack checks, including source isolation, artifact reads and searchable-directory access. |
| T-02 | reviewed | 87 checks through role packets, Git snapshots, immutable storage, selected parts and missing-root outcomes. |
| T-03 | reviewed | 100 maintained checks, exact rule and notes anchors, bootstraps of 332 and 297 words, 87 instruction tests and 288 tiering tests. |
| T-04 | reviewed | 113 maintained checks, 38 repository-routing, 30 model workflow, 5 native checkpoint and 83 finalization workflow tests. |
| T-05 | reviewed | 128 maintained checks, the operating documentation, Accepted decision, observed implementer successor and validator packet receipts. |

Task-level verification runs from the exact sealed delivery checkout. The separate
Final Verification record carries the command evidence after all gates complete.

## Contract Check

contract-format: exact

### Invariants

| Invariant | Status |
| --- | --- |
| Source contents determine freshness. Stable context excludes task state, git and time. A failure cannot publish a partial or corrupt packet. | PASS: Stable pack fixtures show content-only freshness and scope exclusion. Race and concurrent publication cases verify complete files and refusal behavior. |
| Unrequested parts do not affect a scoped verdict. Canonical evidence and accepted requirements keep precedence. Workers use the fallback when context cannot be proved. | PASS: The part-selective fixtures preserve canonical read scope. Actual dispatch loaded a fresh packet, revalidated a stale predecessor and supplied a fresh successor. The validator loaded a fresh packet after knowledge updates. |
| The rule deployment and measurement mechanisms remain intact and use existing adapters. | PASS: Instruction checks and the measured graph are clean. The default validator proves dynamic setup and refresh installation for the new rule. The standalone deployment and instruction suites pass. |

### Acceptance Criteria

| Criterion | Status |
| --- | --- |
| Verify every fixture and text-contract criterion from the specification independently in the standalone acceptance suite. | PASS: All 128 maintained tests pass. The traceability table maps every requirement group through the specification's 36 criteria. |
| Verify the unchanged default validator, standalone instruction lint and measurement check, and provisioned offline Golden Runs. | PASS: The default validator passed 877 checks with zero failures and 2 optional skips. Direct lint, measurement and the isolated adapter suite pass at the sealed revision. |
| Prove byte-preserved frozen checks and deployment scripts, the closed original source-guard inventory, and isolated installation of the new rule. | PASS: The 318 offline Golden Runs pass. Exact comparison preserves expected results, deployment scripts and the validator, and closes the exception-manifest comparison. |

### Off-limits

| Constraint | Status |
| --- | --- |
| Preserve test-first ordering, status vocabularies, existing workflow stops, shared writers, Git rails, the offline golden expectations and deployment script bytes. | PASS: Each change retained a separate observed test checkpoint and independent review. Scope, protected state, Git order, checkpoints, deploy script bytes and expected offline results survive. |
| Keep the default validator and frozen test expressions byte-identical. The only allowed test fixture maintenance is the exact existing dependent hash refresh declared in Assumptions. | PASS: A base-byte comparison permits only three explicit workflow source digests and their seal under tests. The default validator and every frozen assertion are unchanged. |

## Code Review

### Findings

None remaining. Each independent leaf review retained its observed failures and repair
checkpoints. The final release reviewer verified the exact source bundle and compatibility
evidence.

### Summary

The helper's isolated readers, immutable store, selected-part verification, workflow
fallback and documentation satisfy the delivery contract. The closed mutation boundary
was independently compared against the implementing baseline.

## Issue List

### Approved

(none)

### Deferred

(none)

## Fix-Tasks

fixes-created: complete
fixes-count: 0
Created: none

## Deferred

(none)

## Specification Traceability

| Criterion | Verification |
| --- | --- |
| AC-01 | The stable fixture renders each source verbatim, ignores progress and project-state changes, and detects a same-size edit with its timestamp restored. |
| AC-02 | The composite fixture checks exact Task Contract section order, scoped progress blocks and dependency plan rows. |
| AC-03 | Verbatim rule clauses and current, changed, unrecorded and malformed design-basis outcomes have explicit tests. |
| AC-04 | Stable bytes remain identical across packs, leaves and progress changes. The workflow reports stable-first ordering. |
| AC-05 | Legacy detection takes precedence and a tree snapshot verifies each operation's write boundary. |
| AC-06 | Every fixture invocation checks the exact canonical result schema. The file fixtures check part sizes and digests. |
| AC-07 | The suite checks malformed and unsupported manifests, body integrity and the role packet filename digest. |
| AC-08 | The shared read seam injects a change between reads and verifies that neither publisher leaves an altered artifact. |
| AC-09 | Fresh stable builds preserve bytes, mode and timestamp. An explicit refresh produces the same bytes. |
| AC-10 | Concurrent identical publishes leave one complete packet. A corrupt existing target remains intact. |
| AC-11 | The validator fixture checks the reviewed revision, ordered changes and rename-as-delete/add behavior. |
| AC-12 | The scoped verifier separates contract, view, missing dependency and mutable progress results. |
| AC-13 | Disabled commands preserve the fixture tree. Empty and enabled values retain normal operation. |
| AC-14 | Both missing and old Python produce the specified diagnostic and no result JSON. |
| AC-15 | Text tests cover canonical stable sources, exact commands, unavailable/disabled stops and direct mutable reads. |
| AC-16 | Dispatch tests verify path-only input, notes, optional role packets, continuation, successor reasons and fallback. |
| AC-17 | Verbatim rule text, metadata, budgets, role table, fixed reads and shared ownership pass. |
| AC-18 | Basis fixtures check exact sorted source labels, post-ADR capture and the multi-repository guard. |
| AC-19 | Separate roots produce identical stable blocks. Identical calls reuse the same packet and change only action. |
| AC-20 | The suite checks standard-library imports, exact Git argument and environment forms, and the isolated network namespace case. |
| AC-21 | The unchanged default validator, direct instruction lint and measurement pass. Exact test bytes are preserved apart from the three existing dependency digests and their manifest seal. |
| AC-22 | The provisioned offline Golden Runs pass all 318 tests and retain byte-identical expected results. |
| AC-23 | Fifteen documentation checks cover all required glossary and command entries, operator guidance, consumer contracts and the indexed Accepted decision. |
| AC-24 | A linked worktree uses the explicitly shared knowledge root and its umbrella, with a common packet store. |
| AC-25 | Source containment, non-UTF-8 and unreadable source cases assert the required errors. |
| AC-26 | Missing sources and sections retain exact markers. A foreign target is preserved. |
| AC-27 | The suite covers unresolved plan and parent entries, target grammars and every excluded-source label. |
| AC-28 | Reversing the exact insertion recovers both original bootstrap bodies. Reversing the authorized validation description compaction also recovers its original full bytes. |
| AC-29 | The layered fixture checks exact roots, absolute source paths, presence, sorted hashes, body digest and state entries per part. |
| AC-30 | Appending the dispatch note leaves the required stable and contract verification fresh. |
| AC-31 | Description-relative work directories and restricted specification roots have exact fixture outcomes. |
| AC-32 | The Successor and Design basis rule lines match exactly. |
| AC-33 | All seven notes patterns and append semantics match, including free-text separation. |
| AC-34 | The only size-exception row remains the execution bootstrap, with its exact delivered count and original reason. |
| AC-35 | The workflow and fixture exercise leaf-specific work without a knowledge override and preserve direct fallback. |
| AC-36 | The default validator confirms the new rule appears in both setup and refresh through the existing deployment adapters. Deployment scripts match the original baseline. |

## Spec Sync

sync: complete
synced_at: 2026-12-03T05:32:39+06:00
deltas: 2 (implemented-differently: 2, not-implemented: 0, implemented-beyond: 0)
spec: .ai/specs/014-task-context-and-reuse.md

A raw source guard required rebinding three existing workflow dependency digests
and their seal. The frozen validator, test assertions, expected results and deploy
scripts retain their original bytes. The prerequisite validation bootstrap was
already 296 words. A shorter front-matter description preserves every other original
byte when the exact packet clause is reversed and the delivered count is 297.

The original requirements and acceptance identifiers are preserved. The spec
records the verified behavior and the implementing task's supporting evidence.

## Final Verification

verification-record: {"commands":[{"argv":["/usr/bin/python3","-I","/tmp/orchestrail-packets-delivery/verify_release_evidence.py","/tmp/orchestrail-packets-delivery/release-final.r0rrw3/source","b37a2d6f762bb4a24c413e92252de7d3bba33f25","/tmp/orchestrail-packets-delivery/release-final.r0rrw3","--instructions-label","instructions-serial"],"exit_code":0,"stderr":"","stdout":"Exact clean checkout: b37a2d6f762bb4a24c413e92252de7d3bba33f25.\nMaintained packet checks: 128 passed or explicitly skipped by platform.\nDefault validator: 877 passed, 0 failed, 2 skipped; both context rule deployment checks passed.\nOffline Golden Runs: all 318 passed with the original expectations.\nStandalone instruction and isolated deployment suites passed 87 and 69 tests.\nInstruction measure and lint passed; bootstrap counts are 332 and 297.\nThe validator and deployment scripts match base; test metadata differs only in the four approved hash values.\n"},{"argv":["bash","scripts/measure-context.sh","check","--root","."],"exit_code":0,"stderr":"root: /tmp/orchestrail-packets-delivery/release-final.r0rrw3/source\n","stdout":"Instruction check: passed\n"},{"argv":["/usr/bin/python3","-I","scripts/lint-instructions.py"],"exit_code":0,"stderr":"","stdout":"info reserved-names-absent claude\ninfo reserved-names-absent codex\n"},{"argv":["/usr/bin/python3","-I","/tmp/orchestrail-packets-delivery/verify_frozen.py",".","0853ab03e6d4c59433390d710af3869adf5cc991"],"exit_code":0,"stderr":"","stdout":"Exactly three reviewed dependency pins and their manifest seal follow the exact workflow bytes.\nFrozen validator, all test expressions, deploy scripts and golden expectations retain their original bytes.\nManifest digest 15b78a49399ebb5491d8fd20d8b41a197eb3f5b7f18f6a0d90721aaf7c33bf5d\n"}],"coverage":"All packet and documentation tests, default contract validation, offline Golden Runs, instruction checks, isolated adapter coverage and byte-preserved test behavior.","observed_at":"2026-12-03T05:31:06+06:00","provenance":"Independent release reviewer verified the exact clean candidate, retained command receipts and original protected sources.","source_tips":{".":"b37a2d6f762bb4a24c413e92252de7d3bba33f25"}}
