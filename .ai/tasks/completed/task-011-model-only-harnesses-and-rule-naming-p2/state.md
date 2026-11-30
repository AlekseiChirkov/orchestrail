spec_path: .ai/specs/completed/011-model-only-harnesses-and-rule-naming.md
contract_version: 0.9.0
active_phase: 2
spec_phase_count: 2
flow: full

## Phases
- discovery: complete
- execution: complete
- validation: complete

- finalization: complete
## Spec Phases
- phase 1: complete — Harness infrastructure and inventory — .ai/tasks/completed/task-011-model-only-harnesses-and-rule-naming-p1
- phase 2: complete — Names, finalization and integrated verification — .ai/tasks/todo/task-011-model-only-harnesses-and-rule-naming-p2

## Task Analysis

→ archived to state-archive.md

### Assumptions

- Base source for Discovery is `69fa22e16fbd9157116190286df3b30f96b691ed`, whose parent
  `c7e986fbd79b01868efb8adc54dd1ba6ff379204` integrates the Phase 1 stack
  (source: Git ancestry, archived Phase 1 state and the specification roadmap).
- The source-of-truth prerequisite is validated. The sole audit report was accepted by the
  owner on 2026-11-18 and all nine listed findings are cited by applied specification
  amendments (source: archived prerequisite state, report acceptance and specification change log).
- The strict checker on the integrated base exits 1 with the single expected
  `usage-map-mismatch docs/USAGE.md:0` finding. A reference or naming check may expose additional
  migration work during the intermediate stage. Run the delivered checker without suppression
  and require exit 0 at the final tip (source: Phase 1 scope and reproduced baseline).
- Read-only baseline on 2026-11-26 found one registered root with no active task and 62 global
  skill entries and an always-on file for each harness. Neither adapter had a deploy manifest.
  These counts record observed files, without asserting a source revision for installed bytes
  (source: current registry, target paths and direct file inventory).
- No reserved-name listing is present in either declared adapter; use the specified names.
  Exercise prefixed resolutions only in isolated fixtures (source: DM-18 and harness tree).
- Use a new proof reader for the listed relocation with the current journal schema and original
  identity checks. The spec fixes all four paths and provenance commits (source: DM-21 and
  ADR-0025).
- Scope uses the existing two-phase boundary. Phase 2 delivers the remaining criteria and
  does not replay completed Phase 1 branches (source: REQ-48, phase sections, archived state).
- flow: full — gate: 1fail 2fail 3fail 4fail (broad source, contract, and verification changes;
  orchestrated delivery, several cross-cutting rules, and journal provenance).

- Route Phase 2 workers through the ordinary session default without a model or effort override. Preliminary recommendations remain advisory (source: user approval, 2026-11-26).

- Continue the stack autonomously and repair in-scope review findings before proceeding (source: user approval, 2026-11-26).

## Open Questions (batch)

None.

## Decomposition
- decomposition: complete
- subtasks: T-01, T-02, T-03, T-04, T-05, T-06, T-07

## Subtask Progress

T-01 | Inspect archived relocations | atomic-tests: green | atomic-execution: complete | atomic-validation: complete
  last_action: pav-close DONE — AC-54 verified independently, including equivalent paths and exact original binding
  target_files: scripts/check-phase-finalize.py, scripts/phase-finalize.py, scripts/finalization_relocation.py, scripts/finalization_archive.py, scripts/finalization_evidence.py, scripts/README.md
  blocker: none
  notes: tdd: integration — seven tests, AC-54 coverage 2/2
         tdd: red digest — read-only success → ArchivedRelocationChecks.test_all_archived_selectors_return_same_verified_inspection; fail closed → test_missing_evidence_keeps_existing_refusals, test_invalid_evidence_never_falls_back, test_changed_untracked_or_unsafe_files_are_refused, test_stale_history_or_competing_journal_is_refused; mutation refusal → test_every_mutating_command_refuses_archived_selectors, test_successful_inspection_never_authorizes_mutation
         tdd: red observed — /usr/bin/python3 scripts/check-phase-finalize.py ArchivedRelocationChecks; exit 1, 7/7 methods and 63 scenarios failed for missing relocation option or old alias refusal. Test SHA-256 44f490c971823876067edf878f7dab90ca052f4d61a7b33a911e95c620abb6d0. Output SHA-256 0d1c6fab68c1547702d7685beb2c83cf77771ca093642d1b95feac1a6c42303b.
         tdd: green observed — the same frozen focused suite passed 7/7 under isolated HOME and XDG roots. Test SHA-256 unchanged. Output SHA-256 d69777539014dbc00b15592fa064a924a2d775a8e08fa6ba9dfec8b41ae59736.
         verification: isolated standalone finalization suites passed 93 core, 23 safety and 80 workflow tests. Python syntax and Git diff whitespace checks passed. Disposable probes checked the exact 1 MiB evidence limit, grafted ancestry, excessive JSON nesting and repeated evidence options.
         verification: all four historical selectors returned identical verified-read-only results. All 78 durable journal, snapshot, archive and Git metadata file digests and all Git refs matched after each read-only call. Historical journal SHA-256 d35f03a7cabba39410d09490cab194804cbd68e6be2718e68f767fdc0adeb2bd. Response SHA-256 79257c9003bf68bd322066c83e8f74d179e28f02ac322db9cad8b93f474528f1.
         architecture: proposed a separate relocation proof reader entry and an inspect-only CLI boundary for the shared architecture record.
         validation: AC-54 ambiguity incomplete (important). A second valid journal that records the current specification with an interior dot component resolves to the same file but is missed by raw string comparison. The canonical spelling is refused as ambiguous. The equivalent spelling returned verified-read-only in an isolated fixture.
         validation: independent RED replay failed as expected in all 7 methods (63 scenarios). The frozen test bytes matched both checkpoints. Isolated GREEN passed 7 focused, 93 core, 23 safety and 80 workflow tests. Historical replay passed all 4 selectors with the same response and preserved 118 file digests and 22 refs. Bash and Python syntax checks and the task validator passed. ShellCheck was unavailable. The full validator is the integrated Phase 2 gate.
         tdd: repair red — test_equivalent_archive_claim_is_ambiguous, exit 1 at the ambiguity assertion. Original test methods unchanged. Repair test file SHA-256 3c3f98af7868c075ff8c81c9cbfbba02dd26d3a6f8456e2e96adab22b619e3fa and failed output SHA-256 71b9444e6df158c8fcb89d937d934eb64c106f43f3dfd2317782e5a0f2579605.
         tdd: repair green — isolated focused 8/8 and full core 94/94. Frozen test digest unchanged from the repair RED checkpoint. Core output SHA-256 8a9a86a9fe925f37eb0ac0c38d106136d231ec8f1f12f55c74ddf2faa626bf26.
         validation: AC-54 ambiguity repaired and independently verified at bd327c431c4b55096e73b68891f28dbe8443fc3d. The single new test independently failed on the repair RED checkpoint at the expected ambiguity assertion and all 8 focused tests passed on the repair tip. Every original test line is byte-identical, and the repair test file is unchanged between its RED and GREEN checkpoints. Separate probes passed all 16 competing-claim refusals and 8 exact-binding refusals. The four historical selectors returned the original response with 118 file digests and 22 refs preserved. Python 3.11 syntax and diff whitespace passed. The earlier independent 93 core, 23 safety and 80 workflow passes apply to 31685a0ffcb7df645d20a7958351eca7d2a134e7. The full validator remains pending at the integrated Phase 2 gate.
  branch: fix/inspect-archived-relocations
  base_branch: main
  base_commit: 69fa22e16fbd9157116190286df3b30f96b691ed
  commits: fbf34ceb23ae5c77bd896bae73488355c2f833c3 test(finalization): cover archived path inspection, 31685a0ffcb7df645d20a7958351eca7d2a134e7 fix(finalization): verify archived relocation during inspection, abab52609de3d2893e9bc60b6780c32d2c25ad4e test(finalization): cover equivalent archive claims, bd327c431c4b55096e73b68891f28dbe8443fc3d fix(finalization): count equivalent journal path claims
  pr: #160 draft

T-02 | Installed name and bootstrap checks | atomic-tests: green | atomic-execution: complete | atomic-validation: complete
  last_action: Atomic validation complete — installed references and reservation input repairs independently verified
  target_files: scripts/check-lint-instructions.py, scripts/lint-instructions.py
  blocker: none
  notes: tdd: unit and contract — nine new tests plus existing reference and metadata controls
         tdd: red digest — collision checks → test_reports_equal_rule_and_workflow_stems, test_reports_collisions_after_adding_installed_prefixes, test_reports_casefolded_installed_workflow_names; bootstrap limits → test_requires_exact_ordered_bootstrap_headings, test_bootstrap_word_limit_includes_front_matter_and_fenced_code, test_bootstrap_size_exception_applies_to_the_named_rule_at_the_listed_count; kinds → test_requires_a_canonical_rule_kind_and_subject; reserved names → test_absent_reserved_listing_is_informational, test_reserved_command_requires_the_prefixed_workflow_and_invocation
         tdd: red observed — /usr/bin/python3 -I scripts/check-lint-instructions.py exited 1; nine new fixtures failed for missing checks, 27 existing cases passed. Test SHA-256 d8980f96b9bd2fc1afd6af5dfe168f36dd146f7dffa590c0b03deb509921efc5, output SHA-256 01807308d539165b952217902e8143f5d8ae4a71f3771aa10621c4942bcd2e5c.
         tdd: test amended — three existing controls now assert exact transitional kind/stem diagnostics and distinguish non-failing reservation information. Prior adapter, source-line and diagnostic assertions remain covered. Nine newly frozen RED methods and their helper remained byte-identical.
         tdd: green observed — isolated instruction suite 36/36 and deployment suite 69/69. Disposable staging installed exactly four canonical skills byte-for-byte. Strict fixture refused the uninstalled command and accepted the canonical fixture. Source lint remains at 21 exact migration findings and two information lines; later rule and command waves own them.
         verification: Python 3.11 syntax and Git whitespace checks passed. Production SHA-256 da7e346365c6c51705645ecaf32ffc2fb0c69a26f71514ab324a3d3df6d5c856.
         validation: AC-29 is incomplete (important). With the canonical prefixed workflow and matching map, a relative workflows/pipeline.md symlink to the prefixed workflow lets a caller of /pipeline pass strict lint. Disposable staging rejects the symlink as unsafe-target before producing any SKILL.md files. The executable-reference inventory accepts an in-tree symlink that deployment cannot install.
         validation: The new reservation reader blocks on a named pipe at harness/demo/reserved-names.txt (important). An otherwise valid isolated source fixture exceeded a one-second subprocess timeout. The reserved-name reader needs to reject a nonregular evidence input before attempting to read it.
         validation: Archived RED replay exited 1 with the nine expected failed methods and 27 passing controls. All nine methods and both new helpers are byte-identical at GREEN. The three amended prior controls preserve their metadata, adapter, line number, and diagnostic checks. Isolated GREEN passed 36 instruction and 69 deployment tests. A private sync stage with stubbed preflight checks installed exactly four canonical SKILL.md files byte-for-byte. Source lint exited 1 with 14 old rule kinds, six shared phase stems and one deferred usage-map mismatch, plus absent-listing information for Claude and Codex. Bash and Python syntax and Git whitespace checks passed. ShellCheck was unavailable. The full validator remains pending at the integrated Phase 2 gate.
         tdd: repair red — two isolated regressions failed for non-installable workflow resolution and reservation input blocking. New test blocks SHA-256 fdc5cd0a368ebc994b490b2917266830a41ca3c27816c3b287624680828da839. Existing tests unchanged.
         tdd: repair green — frozen tests unchanged. Isolated instruction suite 38/38 and deployment suite 69/69. Race and cached-read probes passed. Transitional checker output unchanged.
         validation: Repair independently verified at f131d3a9a15ad76c57708588216fab644156a07f. Archived repair RED failed both focused methods as expected, one for exit 0 on the uninstalled symlink and one for a two-second named-pipe timeout. Both methods passed unchanged at GREEN. All 48 prior functions are byte-identical and the full test suite file is identical from repair RED to GREEN at SHA-256 0b606d8ffe0f54550d3bc3c672fd974cf8251c03283257d65ae7c2cb91eb7b84. Independent isolated suites passed all 38 instruction and 69 deployment tests, including the valid-source and reservation controls. A direct probe confirmed ordinary bytes, refusal of a pipe swapped in at open and refusal of a symlink swapped in at open. Transitional checker output is byte-identical to the reviewed pre-repair output. Bash and Python syntax and Git whitespace checks passed. ShellCheck was unavailable. The full validator remains pending at the integrated Phase 2 gate.
  branch: feat/instruction-name-checks
  base_branch: fix/inspect-archived-relocations
  base_commit: bd327c431c4b55096e73b68891f28dbe8443fc3d
  commits: f5955d1ab65c429ecf3f403a07934b2edd1fd551 test(instructions): cover installed names and bootstrap limits, 3cc8684cb7d89572062dc767e62e2bf735772165 feat(instructions): validate installed names and bootstrap limits, f2f078cd93f34d1b26f2e3ac90d7e5be65b6b6d6 test(instructions): cover unsupported source types, f131d3a9a15ad76c57708588216fab644156a07f fix(instructions): require installable sources and regular listings
  pr: #161 draft

T-03 | Capability contract checks | atomic-tests: green | atomic-execution: complete | atomic-validation: complete
  last_action: pav-close DONE — canonical anchor, bootstrap table and behaviour checker criteria verified
  target_files: scripts/lint-instructions.py, scripts/check-lint-instructions.py, scripts/check-deploy-skills.py
  blocker: none
  notes:
         tdd: contract — five methods covering required anchor, canonical source, ordered bootstrap rows, behaviour rows, and extension keys.
         tdd: red digest — test_rule_resolution_requires_one_canonical_anchor_in_the_scan_set; test_phase_contract_requires_the_canonical_source; test_bootstrap_table_requires_exact_phases_and_existing_skills; test_capability_behaviour_table_requires_behaviours_workflows_and_fallbacks; test_capability_behaviour_extension_requires_a_record_in_every_harness.
         tdd: red observed — exit 1 from five new methods, 34 expected rejected-case failures. Frozen file SHA-256 e4713d66f941c681a0384bbf0209940c61860f03ed631e9a9fbb1fcfc1b24616; output SHA-256 79fca0cc7eb0095403e19a01d82aa9b0e8bba9e255384e49b5b059d04fd346b1.
         tdd: test amended — intentionally incomplete predecessor fixtures assert three exact missing-contract findings alongside every original expected diagnostic; frozen five new methods and helpers unchanged.
         tdd: green observed — instruction suite 43/43, deployment suite 69/69, five focused methods passed.
         verification: transitional source reports the exact original 21 findings plus three missing canonical phase contract diagnostics, and two informational lines. Output SHA-256 6657b64be2ed95919e68246e1870ff791bafbc1753e581d8da3a739d17d50ed7.
         validation: independent RED replay failed for all 34 rejected subcases across five frozen methods. The methods and fixture helper match byte for byte at RED and GREEN. Isolated instruction and deployment suites passed 43/43 and 69/69. Task validation and Bash syntax passed. ShellCheck was unavailable.
         validation: AC-08, AC-09 and AC-47 incomplete (important). Optional outer pipes in valid Markdown tables let a seventh bootstrap row, an undeclared capability key and an uninstalled workflow bypass their table diagnostics. An obsolete Rules file header without outer pipes or wrapped in inline code also passes. Reproduced in minimal source fixtures.
         validation: a canonical anchor hidden in a Markdown comment passes, while a commented duplicate Capabilities heading can reject an otherwise valid contract. The final integrated validator is a separate gate.
         Owner standing approval covers the in-scope Markdown-table and comment visibility repair; repair continues on the same branch.
         tdd: repair red — four focused Markdown methods failed at twelve expected assertions; previous method bytes unchanged. Test file SHA-256 6b0416e6ea8743402cc836e8a205ff63dfacc7d425c5e88238d6946cdc90b5b7.
         tdd: repair green — all four frozen methods pass, instruction suite 47/47, deployment suite 69/69, exact transitional diagnostics preserved. Python and Bash syntax and diff hygiene pass.
         Re-review verified the first Markdown repair and identified table continuations and separator variants requiring additional scoped regression coverage. Owner standing approval applies.
         tdd: second repair red — three table continuation, delimiter and exact header methods failed at nine expected assertions; prior methods unchanged. Test file SHA-256 3602ff9b202dd9627568b2868c19ad61018cf7cd95f9326e3cac864980907ef1.
         review: first repair replay preserved the previous 57 functions and fixed its four methods; instruction suite 47/47 and deployment suite 69/69 passed with byte-identical transitional findings. Separate Markdown boundaries needed the current repair.
         tdd: second repair green — three frozen methods and both standalone suites pass (50 checker, 69 deployment), exact transitional output and previous tests preserved.
         validation: independent second repair replay produced all nine expected RED failures in three methods and passed all three at GREEN. Previously frozen 61 function bodies match byte for byte. Clean committed source with isolated HOME and XDG passed 50/50 instruction checks and 69/69 deployment checks. Transitional diagnostics matched the recorded SHA-256 and stderr was empty. All previous table boundary, delimiter, emphasis and raw header findings are resolved.
         validation: AC-08 incomplete (important). Inserting a Markdown comment between the words of the canonical anchor leaves no exact source anchor line, but the checker strips the comment and returns zero. The required anchor needs to be both literal in the source and visible in the canonical section. A fully commented duplicate does not affect the active contract.
         The second independent review verified prior table cases and identified exact raw anchor preservation as the remaining issue.
         tdd: third repair red — one exact anchor test failed because comment filtering synthesized the anchor. Test file SHA-256 878ff2c13bd9fa2f91a89347b0b4b5534540d9a3286007e844be96461231dab0.
         tdd: third repair green — exact anchor and previous visibility tests pass; standalone 51 checker and 69 deployment tests passed with unchanged intermediate diagnostics.
         validation: Independent final replay reproduced the exact-anchor RED failure and passed the four focused anchor methods. The 64 existing function bodies and the new test file remained byte-identical across their checkpoints. Eight isolated probes confirmed exact source text, correct section placement, and uniqueness outside comments. The clean committed-source instruction and deployment suites passed 51/51 and 69/69. Transitional stdout remained byte-identical with empty stderr. Python and Bash syntax passed. All earlier table findings are resolved. AC-08, AC-09 and AC-47 checker criteria are met.
  branch: feat/capability-table-checks
  base_branch: feat/instruction-name-checks
  base_commit: f131d3a9a15ad76c57708588216fab644156a07f
  commits: ecd7b51b302be27268044a3f186820675641053c test(instructions): cover phase capability contracts, 798baafede4e65ab5f7dbbbb7137dae10bec42da feat(instructions): validate phase capability contracts, e22055a2c380d4066bead4eaae091baa254e4e8c test(instructions): cover Markdown table and comment syntax, c419de3304548cda22a8f2c9f1e01f348f4b35fe fix(instructions): validate visible Markdown table rows, 187471ec998a182800639ad0f62670fda19bb24a test(instructions): cover table boundaries and delimiters, c602a42b8b92245e47096ac5ceb1e20c7e600825 fix(instructions): preserve phase table boundaries and exact headers, c8c255917a5fe0479dd051bf6493ee56c3a6a601 test(instructions): cover the exact rule reference anchor, eece6f526912139650466f4c9f6a6bc9c8a18ba9 fix(instructions): require exact visible rule reference text
  pr: #162 draft

T-04 | Canonical rule sources and public reference | atomic-tests: green | atomic-execution: complete | atomic-validation: complete
  last_action: Atomic validation complete — portable baseline, exact warning guard and capability authority verified
  target_files: .ai/context/environment.md, .ai/context/integrations.md, .ai/context/runbook.md, .ai/memory/architecture.md, .ai/principles/architecture.md, .ai/principles/coding.md, .ai/principles/domain.md, docs/MODEL-CATALOG.md, docs/PIPELINE.md, docs/README.md, docs/SPEC-RUN-QUICKSTART.md, docs/USAGE.md, docs/audits/2026-11-25-rule-migration-map.md, docs/audits/rule-migration-baseline.json, docs/name-map.json, harness/claude/always-on.md, harness/claude/capabilities.md, harness/codex/always-on.md, hooks/git_rails.py, principles/testing-standards.md, rules/bootstrap-atomic-execution.md, rules/bootstrap-atomic-validation.md, rules/bootstrap-discovery.md, rules/bootstrap-execution.md, rules/bootstrap-finalization.md, rules/bootstrap-validation.md, rules/contract-git-flow.md, rules/contract-language.md, rules/contract-orchestration.md, rules/contract-phases.md, rules/contract-quick-flow.md, rules/contract-run-log.md, rules/contract-state-files.md, rules/contract-tdd.md, rules/git-flow.md, rules/language.md, rules/orchestration.md, rules/phase-atomic-execution.md, rules/phase-atomic-validation.md, rules/phase-discovery.md, rules/phase-execution.md, rules/phase-finalize.md, rules/phase-validation.md, rules/procedure-blocker-reconciliation.md, rules/protocol-atomic-execution-conduct.md, rules/protocol-atomic-validation-conduct.md, rules/protocol-autonomous-decision.md, rules/protocol-discovery-conduct.md, rules/protocol-finalization-conduct.md, rules/protocol-subtask-classifier.md, rules/quick-flow.md, rules/run-log.md, rules/tdd.md, rules/workflow-globals.md, rules/workflow-reference.md, scripts/README.md, scripts/check-finalization-safety.py, scripts/check-finalization-workflow.py, scripts/check-lint-instructions.py, scripts/check-repo-set.py, scripts/lint-instructions.py, scripts/log-step.sh, scripts/validate-contracts.sh, scripts/validate-task.sh, templates/.ai/memory/state.md, templates/subtask-description.md, tests/fixtures/validator-runtime/inventory-amendment.json, tests/fixtures/validator-runtime/source_guard.py, tests/fixtures/validator-runtime/source_guard_exceptions.json, tests/git-rails.sh, tests/hook-install.sh, tests/hook-workflow-contract.sh, tests/log-step-hook.sh, tests/log-step.sh, tests/model-workflow.py, tests/state-tool.py, tests/validator-runtime-external-source-guard.py, tests/validator-runtime-oracle.py, tests/validator-runtime-version-isolation.py, tests/validator-runtime-warning.py, tests/workflow-instructions.py, workflows/PIPELINE.md, workflows/bugfix.md, workflows/compress-state.md, workflows/context-pack.md, workflows/onboard-legacy-project.md, workflows/pae-finalize.md, workflows/pae-implement.md, workflows/pae-tests.md, workflows/pav-check.md, workflows/pav-close.md, workflows/pav-propose.md, workflows/pd-analyze.md, workflows/pd-decompose.md, workflows/pd-design.md, workflows/pd-finalize.md, workflows/pd-select-model.md, workflows/pe-execute.md, workflows/pe-finalize.md, workflows/phase-atomic-execution.md, workflows/phase-atomic-validation.md, workflows/phase-composite-validation.md, workflows/phase-discovery.md, workflows/phase-execution.md, workflows/phase-finalize.md, workflows/phase-pipeline.md, workflows/phase-validation.md, workflows/pv-classify-fixes.md, workflows/pv-contract.md, workflows/pv-create-fixes.md, workflows/pv-execute-fixes.md, workflows/pv-finalize.md, workflows/pv-issues.md, workflows/pv-review.md, workflows/restack.md, workflows/retro.md, workflows/spec-draft.md, workflows/spec-run.md, workflows/spec-sync.md, workflows/suggest-commit-message.md, workflows/suggest-pr-description.md
  blocker: none
  notes:
         tdd: contract and integration — seven RuleSourceMigration methods, isolated installation plus source and inventory checks.
         tdd: red digest — test_bootstrap_registry_and_size_exceptions_match_delivery; test_blocker_reconciliation_and_discovery_conduct_have_one_authority; test_name_map_and_usage_declare_each_canonical_source; test_every_rule_section_has_its_canonical_owner_and_parent_digest; test_protected_body_and_status_stop_lines_survive_rule_migration; test_isolated_deployment_installs_canonical_rules_and_omits_the_reference; test_current_rule_readers_and_frozen_inventory_are_coherent.
         tdd: red observed — seven methods fail for missing rule wave with nine expected assertions. Test SHA-256 a4478aeac2b9259515a9de86281885628ad32eec417cc78e9f80cbbf8e7f3036, output SHA-256 e3bdd758781ed7cbedd0ffe0ce67b2f47a507080bd4bfcfd2ed64bff9d938adb.
         tdd: test amended — one rule reader harness now expects exact source-traced live command diagnostics until the command migration, and zero findings afterward. Its earlier zero-exit assumption was broader than the staged contract. Six other new test bodies were unchanged.
         tdd: green observed — seven focused, 58 standalone instruction, 69 deployment, four inventory amendment and 197 finalization tests passed. Both isolated adapters deployed 67 exact skills; all 228 protected markers and 15 dynamic validator labels matched.
         verification: latest exact transitional stdout SHA-256 eeedebfb2c5e5289cd624d98fec846d071f838c7890565f11f69703914c51fff, 231 scoped findings and two informational lines. Final exact oracle and source guard passed. Full isolated stage at /tmp/orchestrail-rule-final.okvcHb/sync.log continues; known candidate differences are separately verified.
         validation: independent RED replay yielded seven methods and nine expected failures. Isolated instruction, deployment and amendment suites passed 58/58, 69/69 and 4/4. All 228 protected lines matched exactly, including multiplicities, and the protected body matched. The exact source guard and all five external guard tests passed.
         validation: critical, AC-32/33 incomplete. Full isolated sync ended with 737 passes, two failures and two skips. The guard's warning function digest was updated without its positive warning-history fixture. The local guard regression rejected three invocations, failing both the nested source guard and the complete oracle.
         validation: important, AC-16/50 incomplete. The embedded Claude capability source still labels the deleted Git flow rule the canonical finalization policy. The exception record does not justify retaining a broken active instruction.
         validation: important, AC-30 incomplete for a clean source export. Three rule migration methods rely on the transient stacked Git base and raise missing-history errors when the standalone suite is run on the exported source. Keep the parent evidence available to isolated suites independently of the caller's Git history.
         Full private staging failed 2 of 739 required checks because the warning helper fingerprint excluded the immutable positive history fixture; the owner-approved repair also covers Git-free standalone verification and historical policy citation scope.
         tdd: repair red — new archive and historical authority tests fail as expected, and the existing legacy warning fixture refuses three approved calls. Test digest 862b8b7955baaa6cf43c27ea9ed56df1bb2c532f6371da7f79897dc20b9d7a9c.
         tdd: repair green — clean Git-free source passed 60 instruction, 69 deployment, 23 oracle and six historical guard tests. All exact warning pins and source guard pass. Bundled prior section evidence is verified against the integrated Git baseline, and the old capability bytes remain unchanged with historical framing.
         validation: independent repair RED replay reproduced both new test failures and the historical warning guard failure. The repair tests are unchanged between RED and GREEN. Git-free source at the repair commit passed all 60 instruction, 69 deployment, 23 oracle, six guard and five external guard tests, the exact source guard, Bash syntax and diff checks.
         validation: independently reconstructed 85 section digests, four section bodies and 228 protected lines from 59 byte-identical original files. The two unchanged historical fixtures and both exact warning digests were verified, and eight changed path, count or body probes were rejected. The capability change adds one verified authority frame and preserves all prior declaration bytes.
         validation: all repair findings closed at scoped atomic validation. Full committed staging is a separate publication gate and remains pending.
         Independent scoped re-review passed all material repairs. Full staging is running on committed 3b00477 in the isolated copy and remains pending before draft publication.
         Exact committed sync stage at 3b00477 exited 0. Full validator 739 passed, 0 failed, 2 optional skips. Each staged harness has exactly 67 skills byte-identical to the canonical sources.
  branch: refactor/canonical-rule-sources
  base_branch: feat/capability-table-checks
  base_commit: eece6f526912139650466f4c9f6a6bc9c8a18ba9
  commits: 34daab495165ae02830d94f7b4818ad553ab74b9 test(instructions): cover canonical rule sources and preserved contracts, 75510142c48897f1c0f84963edbc830c88574be6 refactor(instructions): move canonical rules and pipeline reference, 3b31eed31d97979c9f67b99f3df55352f2db62a2 test(instructions): cover portable migration evidence, 3b004777ead9a8ab4e001b2a8abe943630d301fe fix(instructions): preserve portable rule verification
  pr: #163 draft

T-05 | Canonical workflow commands and compatibility | atomic-tests: green | atomic-execution: complete | atomic-validation: complete
  last_action: Scoped validation passed for exact journal authority and capability preflight order
  target_files: .ai/context/environment.md, .ai/context/integrations.md, .ai/context/runbook.md, .ai/memory/architecture.md, .ai/principles/architecture.md, .ai/principles/domain.md, README.md, docs/MODEL-CATALOG.md, docs/PIPELINE.md, docs/SPEC-RUN-QUICKSTART.md, docs/USAGE.md, docs/audits/2026-11-25-rule-migration-map.md, docs/name-map.json, harness/claude/always-on.md, harness/codex/always-on.md, principles/testing-standards.md, rules/bootstrap-atomic-execution.md, rules/bootstrap-atomic-validation.md, rules/bootstrap-discovery.md, rules/bootstrap-execution.md, rules/bootstrap-finalization.md, rules/bootstrap-validation.md, rules/contract-git-flow.md, rules/contract-orchestration.md, rules/contract-phases.md, rules/contract-quick-flow.md, rules/contract-run-log.md, rules/contract-state-files.md, rules/contract-tdd.md, rules/procedure-blocker-reconciliation.md, rules/protocol-atomic-execution-conduct.md, rules/protocol-autonomous-decision.md, rules/protocol-discovery-conduct.md, rules/protocol-finalization-conduct.md, rules/protocol-subtask-classifier.md, scripts/README.md, scripts/check-deploy-skills.py, scripts/check-finalization-safety.py, scripts/check-finalization-workflow.py, scripts/check-lint-instructions.py, scripts/check-phase-finalize.py, scripts/check-repo-set.py, scripts/finalization_archive.py, scripts/phase-finalize.py, scripts/setup-new-project.sh, scripts/validate-contracts.sh, scripts/validate-task.sh, templates/.ai-umbrella/README.md, templates/.ai/README.md, templates/.ai/context/runbook.md, templates/.ai/memory/state.md, templates/AGENTS.md, templates/subtask-description.md, tests/fixtures/validator-runtime/inventory-amendment.json, tests/fixtures/validator-runtime/source_guard.py, tests/fixtures/validator-runtime/source_guard_exceptions.json, tests/hook-install.sh, tests/hook-timing.sh, tests/hook-workflow-contract.sh, tests/log-step-hook.sh, tests/model-workflow.py, tests/validator-runtime-oracle.py, tests/workflow-instructions.py, workflows/adr-new.md, workflows/atomic-execution-finalize.md, workflows/atomic-execution-implement.md, workflows/atomic-execution-tests.md, workflows/atomic-execution.md, workflows/atomic-validation-check.md, workflows/atomic-validation-close.md, workflows/atomic-validation-propose.md, workflows/atomic-validation.md, workflows/bugfix.md, workflows/composite-validation.md, workflows/discovery-analyze.md, workflows/discovery-archive.md, workflows/discovery-decompose.md, workflows/discovery-design.md, workflows/discovery-finalize.md, workflows/discovery-select-model.md, workflows/discovery.md, workflows/execution-execute.md, workflows/execution-finalize.md, workflows/execution.md, workflows/finalization.md, workflows/onboard-legacy-project.md, workflows/pae-finalize.md, workflows/pae-implement.md, workflows/pae-tests.md, workflows/pav-check.md, workflows/pav-close.md, workflows/pav-propose.md, workflows/pd-analyze.md, workflows/pd-archive.md, workflows/pd-decompose.md, workflows/pd-design.md, workflows/pd-finalize.md, workflows/pd-select-model.md, workflows/pe-execute.md, workflows/pe-finalize.md, workflows/phase-atomic-execution.md, workflows/phase-atomic-validation.md, workflows/phase-composite-validation.md, workflows/phase-discovery.md, workflows/phase-execution.md, workflows/phase-finalize.md, workflows/phase-pipeline.md, workflows/phase-validation.md, workflows/pipeline.md, workflows/pv-classify-fixes.md, workflows/pv-contract.md, workflows/pv-create-fixes.md, workflows/pv-execute-fixes.md, workflows/pv-finalize.md, workflows/pv-issues.md, workflows/pv-review.md, workflows/spec-draft.md, workflows/spec-run.md, workflows/spec-sync.md, workflows/validation-classify-fixes.md, workflows/validation-contract.md, workflows/validation-create-fixes.md, workflows/validation-execute-fixes.md, workflows/validation-finalize.md, workflows/validation-issues.md, workflows/validation-review.md, workflows/validation.md
  blocker: none
  notes:
         tdd: contract and integration — seven CanonicalWorkflowMigration methods cover map and invocations, dispatch and capability cells, ordered refusal, isolated skill bytes, strict lint, audited fixes and journal/log compatibility.
         tdd: red digest — test_command_map_usage_and_invocations_agree; test_dispatches_and_capability_table_use_installed_commands; test_spec_run_stops_at_first_unavailable_sequential_capability_before_side_effects; test_isolated_export_installation_matches_all_resolved_sources; test_strict_checker_accepts_the_complete_migration; test_audited_pipeline_reference_rows_name_the_applied_command_fixes; test_finalization_retains_journal_authority_and_uses_the_new_log_name.
         tdd: red observed — seven methods failed at 20 expected assertions, no errors. Test SHA-256 a473c952be80caa6b8fdf531a398717b06af39b90336e298cba21ecb18d1f70a. Output SHA-256 b2e5c78c658168072ff1d76a51825dd1152e31cc5f192ec9892fba7c47f54db2.
         tdd: test amended — Guard prose assertion permits whitespace line wraps without changing the key ordering or literal refusal; old finalization event is generated by an isolated pre-migration producer, then read unchanged by the current producer. Amended RED replay failed all seven methods at 20 expected assertions, no errors.
         tdd: green observed — Git-free instruction suite 67/67, deployment 69/69, inventory oracle 23/23, amendment 4/4, scoped compatibility and hook suites passed. Strict lint reports zero findings; current script and validator pins verified.
         The prior protected marker test normalizes valid bare command name substitutions and asserts the only additional protected line is the required refusal. Persisted last_action and journal protocol values are preserved.
         validation: AC-51 incomplete (important). With a valid journal produced by the pre-migration helper and only its authorization invocation changed to finalization, the current inspect reports ready and authorized prepare and record accept the changed invocation. Record also rewrites the journal. Attempt refuses it. The same gap existed at the migration baseline. Valid old-authorization inspection and recording preserve the original authority, task/spec identity and plan.
         validation: AC-23 and the DM-4 instruction details are incomplete (important). The Guard orders checks before repository mode, while Repository mode still orders classification before anything else and calls Git. The canonical capability section omits explicit unavailable declaration states, dispatch-time offline permission verification and new evidence for changed declarations.
         validation: Original and amended RED each failed seven methods with 20 expected assertions and zero errors. The old and new helper/producer replays verified valid authority and byte-identical historical logs. Passed Git-free instruction 67/67, deployment 69/69, oracle 23/23, amendment 4/4, finalization instruction 5/5, hook-workflow 5/5, model workflow 30/30, source guard, strict lint, Bash/Python syntax and exact protected-line comparison. ShellCheck unavailable. Full committed validator and whole-spec signoff remain separate.
         Owner-authorized remediation continues for two accepted findings: exact stored authority before any finalization resume and complete offline capability contract with repository mode after the Guard.
         tdd: repair red — changed prior journal invocation was accepted by three resume commands; capability prose and repository mode requirement produced six expected failures. No other tests changed.
         tdd: repair green — journal and capability regressions pass with frozen tests byte-identical. Supported historical authorization intact; 21 extra isolated refusal checks preserve journal, snapshots and refs. Source syntax/oracle/guard, Git-free instruction 68, deploy 69, finalization core 95 and safety 23 passed. Complete finalization workflow suite is running.
         validation: Verified both scoped repairs at 64c0acadc6b2120d070d518000c779ae645c18c7. Repair RED independently reproduced six capability and three journal assertions with zero errors. The two test files are byte-identical from repair RED to GREEN, and existing test methods were unchanged by the repair.
         validation: A real journal prepared with the pre-migration helper resumed through inspect, prepare and record with authority, identity, plan and source evidence preserved. All 21 malformed-authority resume probes refused before changing the journal, snapshots, published receipts or Git refs. The canonical capability section and ordered Guard now satisfy the offline and evidence rules.
         validation: All 228 protected lines are preserved with only the required stop added. The 3,823-byte protected section matches after name substitutions. Git-free standalone instruction 68/68, deployment 69/69, and finalization instruction 5/5 passed. Strict lint, source guard and its allowlist, Bash and Python syntax, and exact guard pins passed. No batch proposals. Exact repaired full validator and whole-spec signoff remain at integrated validation.
         Independent scoped re-review passed. The full Bash validator at the pre-repair command candidate continues separately, and the fully repaired tip will be covered by the integrated stage.
         Clean complete Bash validator at command commit 157eb48 exited 0 with 739 passed, zero failed, two optional skips. The small repair at 64c0aca passed exact independent scoped revalidation. Whole repaired revision remains covered by integrated staging before promotion.
  branch: refactor/canonical-workflow-commands
  base_branch: refactor/canonical-rule-sources
  base_commit: 3b004777ead9a8ab4e001b2a8abe943630d301fe
  commits: e895fe00a8c326d36ff1c3318511056f0b676e3d test(instructions): cover the canonical workflow commands, 157eb489d754b9052d5259056ddbb950cba76748 refactor(instructions): use canonical workflow command names, cd8c630ab367723d2c40d8fff067dfa9e4e991b7 test(instructions): cover resume authority and capability ordering, 64c0acadc6b2120d070d518000c779ae645c18c7 fix(instructions): enforce resume authority and offline capability checks
  pr: #164 draft

T-06 | Instruction contract guidance and decision record | atomic-tests: green | atomic-execution: complete | atomic-validation: complete
  last_action: Migration guidance and decisions reviewed
  target_files: scripts/check-lint-instructions.py, .ai/adr/0003-task-unknown-rules-as-prefixed-skills.md, .ai/adr/0018-task-06-1-bounded-validator-runtime.md, .ai/adr/0029-task-011-instruction-contract-migration.md, .ai/adr/index.md, .ai/context/environment.md, .ai/context/integrations.md, .ai/context/runbook.md, .ai/memory/architecture.md, .ai/principles/coding.md, .ai/principles/domain.md
  blocker: none
  notes:
         tdd: contract — four acceptance checks, AC-19 and AC-20.
         tdd: red digest — AC-19 → InstructionKnowledgeContract.test_migration_decision_preserves_prior_authority; AC-20 → test_guidance_names_canonical_deployment_inputs, test_domain_and_coding_define_the_instruction_contract, test_runbook_records_owner_controlled_rollback.
         tdd: red observed — four methods exited 1 at 8a21b15 with the expected missing decision, declarations, vocabulary and rollback. Frozen test SHA-256 05090658e2b19ab76bc9ecb458f9d00c70c6c59a8483cb58a3b969aa5c8a6783.
         tdd: green observed — the same four methods passed with the same frozen test SHA-256 at 5583cd7.
         Four unchanged guidance tests, isolated deployment and offline source checks passed. The 19 added local links resolved. The strict checker reports zero findings. ADR-0029 records 4.789 seconds on the exact isolated command-wave source.
         independent validation: RED 8a21b15 exited 1 with 44 expected assertion failures across four methods. The same test bytes passed at 5583cd7. Git-free isolated instruction and deployment suites passed 72 and 69 tests.
         independent validation: AC-19 and AC-20 passed. All 24 specification vocabulary terms and four rule kinds verified, six documents clear of legacy provider mentions, predecessor ADR sections preserved outside their scoped statuses. The strict checker reported zero findings and two notices.
         independent validation: Frozen runtime documentation check, shell syntax, Python compilation, 22 links, and Git diff whitespace passed. ShellCheck is unavailable. Full stack verification remains a task-level run. Evidence: /tmp/orchestrail-knowledge-independent.kzTeBg.
         Independent review at 5583cd7 passed 72 instruction and 69 deployment tests, strict lint with zero findings and two notices, all 22 verified links, and original decision bodies preserved. No in-scope findings or proposals. Receipts /tmp/orchestrail-knowledge-independent.kzTeBg.
  branch: docs/instruction-migration-contracts
  base_branch: refactor/canonical-workflow-commands
  base_commit: 64c0acadc6b2120d070d518000c779ae645c18c7
  commits: 8a21b1512967e2809ea2d100c69059a302b4d68e test(instructions): pin migration guidance contracts, 5583cd7aeb5b8baed613fd4472400352a43b64c4 docs(instructions): record migration contracts and rollback
  pr: #165 draft

T-07 | Integrated migration evidence | atomic-tests: green | atomic-execution: complete | atomic-validation: complete
  last_action: Record reviewed migration delivery and final guidance status
  target_files: scripts/check-lint-instructions.py, .ai/principles/architecture.md, docs/README.md, docs/USAGE.md, docs/audits/2026-11-25-rule-migration-map.md, harness/claude/always-on.md, rules/contract-run-log.md, rules/contract-state-files.md, tests/fixtures/validator-runtime/source_guard.py, tests/fixtures/validator-runtime/source_guard_exceptions.json, .ai/memory/state.md
  blocker: none
  notes:
         tdd: red digest — AC-17/27 current reader and section evidence; AC-32/39/49 preserved Phase 1 record and exact successor checks; AC-50 live spans; AC-51 exact retained source lines; AC-21/33 canonical command-family guidance. Five test methods reproduced 16 expected assertion failures at 44d4cf3, exit 1, with no errors. Frozen test SHA-256 7c44828d4aa0c8ec8189373b2057b196f567b2aede6dd59e8300bc23ed772471. RED receipt /tmp/orchestrail-evidence-red.nKPRJh/output.log SHA-256 241c4fa35f35ccec325185720241dedd24dbe0c8b1e3092ab67379c09a5b42b3.
         tdd: green observed — all five frozen evidence tests passed with unchanged source digest. The record has 102 exact section mappings including 85 original headings, 21 current reader groups, 15 successor contracts and 109 exact retained lines. The four command-family guides and two architecture principles now match the canonical source. Independent signature and stack validation are pending.
         Existing delivered-capabilities tests reproduced two subtest failures with one new executable /pipeline citation in the minimal fixtures. Replacing it with canonical prose preserved the command instructions and passed the prior negative plus all five frozen evidence tests. Failing receipt /tmp/orchestrail-evidence-standalone.ZMaLfb/check-lint-instructions.log; focused pass /tmp/orchestrail-evidence-replay.G0YX2G/focused.log, SHA-256 ba294cb8259d1fdd0363ba292e4b4c7942525c2c92def638f99665975c797c76.
         Independent oracle reproduced two unclassified Bash fixture calls at 9ce9f02 because the rule metadata changed the full-file dependency digest. The exact executable guide stayed byte-identical. Repair fcb03c4 refreshes the two dependency values and the outer reviewed manifest digest, without changing exception scope, plus fixes three historical audit coordinates. Repaired isolated oracle passed 23/23, supplemental guard suites 42/42 and frozen audit checks 5/5. Exact stage running at /tmp/orchestrail-verified-stack.BE1YUw.
         Independent atomic validation: RED 44d4cf3 reproduced all five methods and 16 expected failures. The pre-repair archive passed 77 instruction and 69 deployment tests. Repaired fcb03c4 matched the same frozen test SHA-256 and passed all 12 focused evidence and rule-source tests, all 23 frozen oracle tests, strict lint with two informational notices, Bash syntax, and all 95 core finalization tests in a local clone. ShellCheck is unavailable. All 102 row digests derive from 99 original sections, with 59 original source blobs verified at both revisions, and all historical reference coordinates now match the audit or the migration parent. The 102 row verdicts and the final semantic signature bind fcb03c4. Earlier Phase 1 evidence remains recorded. No improvement proposals. Exact integrated staging remains the parent gate. Independent receipts /tmp/orchestrail-independent-evidence.WhtJmt.
         Independent semantic review signed all 102 rows at fcb03c4, with zero proposals. Exact repaired oracle 23/23, focused evidence 12/12, strict checker zero findings, and clean Git 95 core finalization tests passed. The signed audit-only 07a8c67 delta passed the original exact identity check and relevant direct tests.
         Exact fcb03c4 standalone run passed 77 instruction and 69 deployment tests, strict lint with zero findings in 4.865 seconds, and unchanged metadata on seven real destination entries. Independent review passed 95, 23 and 80 finalization checks. Publication candidate 39339fd adds only the signed audit and factual memory record beyond the integrated stage subject. The exact publication candidate passed 12 focused audit checks, original identity and guard checks, strict lint, and the preserved archived task/spec diff.
  branch: docs/instruction-migration-evidence
  base_branch: docs/instruction-migration-contracts
  base_commit: 5583cd7aeb5b8baed613fd4472400352a43b64c4
  commits: 44d4cf31089fe92595ed586bd4dde9f145e71e05 test(instructions): pin migration evidence and guidance, d3735f6c76ba7833b12ae715783b642a2aa4778e docs(instructions): complete the migration evidence, 9ce9f02c03fa7b4fc3a4e921c51072819eb19cc3 docs(instructions): keep global guidance portable, fcb03c402e19b0e8bbfd35524db6ff0bc068afdc fix(instructions): reconcile evidence pins after the rename, 07a8c6769bd24559c27006de76f5f0f79570eab8 docs(instructions): record independent migration review, 39339fd08a5120d54587714e543f8dd6a675991e docs: record reviewed migration delivery
  pr: #166 draft

T-08 | Preserve completed-phase specification evidence | atomic-tests: green | atomic-execution: complete | atomic-validation: complete
  last_action: Completed-phase closure independently reviewed
  target_files: scripts/check-phase-finalize.py, scripts/README.md, scripts/finalization_archive.py, scripts/finalization_history.py, scripts/phase-finalize.py
  blocker: none
  notes: tdd: integration — six focused tests cover historical inspection with original/active-completed/archived specs, invalid metadata and bindings, exact ledger relocation with duplicate refusal, and the earlier handoff.
         tdd: red digest — six methods produced 13 expected assertions at 0ad5cd8 (exit 1). Frozen test SHA-256 b0b6f7ff9dd4a72c6f05fb85f8a6c2eae75dba6212346555d67a3682a3046d16. Output SHA-256 98aa33f466092b9a9d536a5b2cef84e551b6c26a7380d506f402763137802f31; raw /tmp/orchestrail-completed-phase-red.2iAMV4/red.log.
         tdd: green observed — six unchanged focused checks passed at 9703124; existing instruction suite exposed duplicate helper spellings in new documentation. Strict lint and 77 instruction tests passed after f703ad7.
         validation: independent review reproduced incomplete successor plan and fixed planning path defects. Four repair tests at 277b99a produced six expected failures, exit 1, SHA-256 964689ddd7d1554750efaf93f56095050e3443f0aed9e882073e92f570a2d39e. Log SHA-256 06cacab867646ca0b15fdbf6a59f80b9861d95c76a518e793f2b68126e820912.
         tdd: repair green — all ten frozen tests passed at 0522782. Log SHA-256 1a0c15c1d557ef513ab34a75175221437bb943f710a3e724bf486a8c0212a614. Independent exact recheck and whole-spec stage underway.
         independent validation: 0522782, ten exact test passes; repair RED replay six expected assertions. Actual historical replay verified original journal 373ac286c8deb60b02d89edacae37da7067e7e1aed1762cce23d6d1c092f4c98, 64 protected files and 37 refs unchanged. Strict lint, nested guard and syntax passed. No proposals. Receipts /tmp/orchestrail-closure-recheck.HePzHA.
  branch: fix/completed-phase-spec-replay
  base_branch: docs/instruction-migration-evidence
  base_commit: 39339fd08a5120d54587714e543f8dd6a675991e
  commits: 0ad5cd8a397f2b9afc12fb04c6b044198dfc85e8 test(finalization): cover completed phase evidence replay, 9703124685607e50b6f7da8bbbe53eab02baae96 fix(finalization): preserve completed phase evidence during archival, f703ad79a7ed433985b2fdb7bb9fec17f1200a92 docs(finalization): use the canonical helper reference, 277b99a3f1212321eec9232f201e086dc890db8d test(finalization): cover ledger discovery and unfinished successors, 052278245c53c09e7e006c4cb69f143c2b87e892 fix(finalization): verify complete successor scope and locate the ledger, 3e069a02796fbd1a67164c2c4c6227fb0a005e7a docs: record completed specification validation, 93b7d0192040bf349d098af6664c21ea6e828030 merge: reconcile hosted stack history
  pr: #169 draft


## Execution Report

- T-01 — reviewed. Exact read-only archive relocation and repaired competing-claim rejection. Draft PR #160.
- T-02 — reviewed. Installed name, collision, reservation and bootstrap validation. Draft PR #161.
- T-03 — reviewed. Canonical capability table, source anchors and declaration checks. Draft PR #162.
- T-04 — reviewed. Canonical rules, section preservation and isolated deployment. Draft PR #163.
- T-05 — reviewed. Canonical workflow commands and prior journal authority. Draft PR #164.
- T-06 — reviewed. Deployment guidance and scoped architecture decision. Draft PR #165.
- T-07 — reviewed. Independent section evidence and canonical guidance corrections. Draft PR #166.

All seven leaves are reviewed. Every required intermediate repair is recorded. No batch improvement proposals are pending.

### Completion metadata checkpoint

- The active specification is byte-bound by the completed Phase 1 finalization
  journal and its immutable snapshot. That journal records unfinished spec scope
  and has no authorized successor digest. The original task closure still needs
  to support inspection.
- The arbiter confirmed on 2026-11-26 that the canonical completion frontmatter
  would also shift the one exact approved identity occurrence from line 30 to 35.
  The disposable probe under /tmp/orchestrail-metadata-identity.Apno9J confirmed
  the unchanged spec passes and the prepended header fails the unchanged check.
  Refreshing the exact ledger location would still leave a journal mismatch.
- The closure repair passed independent review and exact staging. Spec metadata
  records full validation and the earlier checkpoint remains in the audit below.

## Model Selection
selection: complete
provider: openai
catalog: ~/.config/orchestrail/model-catalog.md
catalog_refreshed: 2026-11-24
support_observation: 2026-11-26 current collaboration.spawn_agent tool metadata lists the configured model and supported efforts. Context capacity and independent quality are unknown. No override has been issued.
fallback: owner-configured openai/gpt-6.2-sol, medium. All recommendations are preliminary. Actual identity and effort, and cost and quality optimality, are unverified.
- T-01: recommended openai/gpt-6.2-sol; confidence preliminary; scores: C=4 A=2 V=4 R=5 Ver=4 Crit=5 RW=4; quality floor: 5; evidence: configured fallback; context and independent quality unknown; reasoning recommendation: high based on cross-cutting invariants and subtle error risk; supported level observed in current tool metadata; description_sha256: 55d4fed910811cb9e1ab12758f7f10072b51c9ef129ca0fc16f246e43d80e749; row_sha256: ae52e79e8949a5430f107c813c911a4ba48e1505e2c498623f06e0811461658f
- T-02: recommended openai/gpt-6.2-sol; confidence preliminary; scores: C=3 A=2 V=3 R=3 Ver=4 Crit=3 RW=3; quality floor: 3; evidence: configured fallback; context and independent quality unknown; reasoning recommendation: medium based on bounded scope and directly observable checks; supported level observed in current tool metadata; description_sha256: 3643d290d6fe3dfd0d7f02576efc72b3b47dbf520b98e832c785aa84cb11feeb; row_sha256: 841740ad0d1762248bfb48576ddc2382590146f8829ea1b759c0140c5795c90e
- T-03: recommended openai/gpt-6.2-sol; confidence preliminary; scores: C=3 A=2 V=3 R=4 Ver=4 Crit=4 RW=3; quality floor: 5; evidence: configured fallback; context and independent quality unknown; reasoning recommendation: high based on cross-cutting invariants and subtle error risk; supported level observed in current tool metadata; description_sha256: 23e91265cd5ca3c7ff78f91485abf7a1520353f4d7d5e62e677a09950ecdcd56; row_sha256: a1b6f027979e77cd4dd8b43749e8bdbdc0afdcfff22dc53acea2378247799c55
- T-04: recommended openai/gpt-6.2-sol; confidence preliminary; scores: C=4 A=2 V=5 R=5 Ver=4 Crit=5 RW=5; quality floor: 5; evidence: configured fallback; context and independent quality unknown; reasoning recommendation: high based on cross-cutting invariants and subtle error risk; supported level observed in current tool metadata; description_sha256: 0b522582de27880afe6afe8b520a6796d6266724d0d979de478497dee7c8d126; row_sha256: 57502df20e75952efc007e0f06356554f50582eb8b765ead5097568b356c18c1
- T-05: recommended openai/gpt-6.2-sol; confidence preliminary; scores: C=5 A=2 V=5 R=5 Ver=4 Crit=5 RW=5; quality floor: 5; evidence: configured fallback; context and independent quality unknown; reasoning recommendation: high based on cross-cutting invariants and subtle error risk; supported level observed in current tool metadata; description_sha256: 12b368c5de0e75244aa3e4cce255b932dabcede234ee0aa633a201c025239290; row_sha256: bc693bffccbcf5a69993f53e402fe6ae38744bf633102b92c82d12f16f2a5663
- T-06: recommended openai/gpt-6.2-sol; confidence preliminary; scores: C=2 A=1 V=3 R=2 Ver=4 Crit=2 RW=2; quality floor: 2; evidence: configured fallback; context and independent quality unknown; reasoning recommendation: medium based on bounded scope and directly observable checks; supported level observed in current tool metadata; description_sha256: 5db5aaea9ae4307ec7fc1108d466344fd9d296193e9825062e435f25713042a3; row_sha256: 53ae9201de1cb50ba8f27ee61b1adcfa68390876fb96bc80dbc6354b7b2b5347
- T-07: recommended openai/gpt-6.2-sol; confidence preliminary; scores: C=4 A=2 V=5 R=5 Ver=4 Crit=5 RW=4; quality floor: 5; evidence: configured fallback; context and independent quality unknown; reasoning recommendation: high based on cross-cutting invariants and subtle error risk; supported level observed in current tool metadata; description_sha256: c4cf348ceea3e8d8bf61e75b69da90d9735d0f8c66fe04848eb123759236e7cc; row_sha256: 86e9e942fca3048b5ed6d56bee516f13c0d0acce7eb3a7728d8c1d981f2cf6ac

Execution intent: the owner authorizes session-default workers for every leaf. The Codex plan cells are intentionally empty. The previous preliminary model request was unresolved due to unknown context capacity and independent quality. Actual identity and effort are unknown.

## Solution Design

### Variants

→ archived to state-archive.md

### Decision

Use staged changes through existing owners. Keep the existing parser, checker and engine
interfaces and add focused verification at their relevant entry points. A shared source
map governs installation names. The finalized journal retains its recorded identity,
and the inspect-only compatibility path proves one permitted historical relocation.

ADR trigger: The binding adapter and deployment decisions are already accepted.
The delivery records the verified naming and compatibility migration in the one new
ADR required by the specification. The Discovery sequencing adds no durable interface.

### Autonomous Decision

| Variant | Simplicity | Reversibility | Codebase fit | Testability | Blast radius | Total |
|---|---|---|---|---|---|---|
| Staged changes through existing owners | 5 | 5 | 5 | 5 | 4 | 24 |
| Shared migration framework | 2 | 3 | 2 | 3 | 2 | 12 |

**Winner:** Staged changes through existing owners. Each affected interface keeps a
single authority and can be verified offline before and after the name change.
**Anti-overengineering check:** passed. Existing parsers and evidence surfaces cover
the requirements. The only new proof validates the concrete relocation in DM-21.
**Evidence:** Architecture principles P1, P3, P4 and P7. ADR-0009 sets the migration
direction, ADR-0018 protects the validator, and ADR-0025 defines finalization authority.
The integrated Phase 1 engine and schema-2 oracle already provide the needed interfaces.

Arbiter review: No unresolved Class B product intent. Each naming wave owns its own
active knowledge retargets under DM-17, and the command wave owns the final DM-4 workflow cells.

### Scope

#### In

Exact Section, Rule and Workflow maps, capability-based entry checks, strict final
checker and renamed deployment proof, frozen inventory correspondence, read-only recovery
of the verified relocation, and independently reviewed records for both phases.

#### Out

Live harness installation and cleanup, retired integration writes, workflow aliases,
parallel admission, public installer changes, specification renumbering, and historical
evidence rewrites.

### Rejected

→ archived to state-archive.md

### Off-limits

Original pre-integration boundary, retained for the audit:

Keep the original journals, snapshots, authorization values, Phase 1 verdicts and
frozen inventory baseline byte-identical. No real-home writes, production runs, Git
merge, protected ref push or finalization invocation. The existing local recovery store
is required evidence for inspection and remains machine-local.

- Preserve the original journals, snapshots, authorization values, Phase 1 verdicts and frozen inventory.
- Keep technical validation isolated and use separate authority for integration and post-merge finalization.

The owner authorized integration and separate post-merge closure on 2026-11-30.

### Invariants

- Only exact, externally verified aliases resolve the relocated evidence in inspect.
- Missing evidence or unsafe paths fail closed and yield no mutation authorization.
- Protected section content and behavior, stop vocabulary, test history, and frozen labels persist.
- Update the affected callers, staged files, name map rows and references together.
- The final complete checker and both standalone suites exit 0. Run verification offline.
- The canonical records describe declared harness capabilities. Actual session operations
  additionally depend on live tool access and permission.

### Acceptance Criteria

- AC-08–AC-17, AC-19–AC-21, AC-29, AC-33, AC-39, AC-42, AC-47 and AC-50–AC-54
  pass in the delivered tree or the specified isolated fixtures.
- The rest of AC-23, AC-27 and AC-44, and all delivered-tree conditions deferred by
  Phase 1, pass. AC-28 verifies the unchanged phased boundary.
- The strict checker, standalone suites, full validator and exact frozen inventory
  reconstruction pass. Isolated staging exposes only the declared names.
- The migration record is complete and independently signed with verified parent hashes,
  supported exceptions, exact superseded rows and retained protocol lines.

## Pull Request Stack

| Leaf | Base | Branch | Published tip | PR | State |
| --- | --- | --- | --- | --- | --- |
| T-01 | `main` | `fix/inspect-archived-relocations` | `bd327c431c4b55096e73b68891f28dbe8443fc3d` | [#160](https://github.com/AlekseiChirkov/orchestrail/pull/160) | Merged |
| T-02 | `fix/inspect-archived-relocations` | `feat/instruction-name-checks` | `f131d3a9a15ad76c57708588216fab644156a07f` | [#161](https://github.com/AlekseiChirkov/orchestrail/pull/161) | Merged |
| T-03 | `feat/instruction-name-checks` | `feat/capability-table-checks` | `eece6f526912139650466f4c9f6a6bc9c8a18ba9` | [#162](https://github.com/AlekseiChirkov/orchestrail/pull/162) | Merged |
| T-04 | `feat/capability-table-checks` | `refactor/canonical-rule-sources` | `3b004777ead9a8ab4e001b2a8abe943630d301fe` | [#163](https://github.com/AlekseiChirkov/orchestrail/pull/163) | Merged |
| T-05 | `refactor/canonical-rule-sources` | `refactor/canonical-workflow-commands` | `64c0acadc6b2120d070d518000c779ae645c18c7` | [#164](https://github.com/AlekseiChirkov/orchestrail/pull/164) | Merged |
| T-06 | `refactor/canonical-workflow-commands` | `docs/instruction-migration-contracts` | `5583cd7aeb5b8baed613fd4472400352a43b64c4` | [#165](https://github.com/AlekseiChirkov/orchestrail/pull/165) | Merged |
| T-07 | `docs/instruction-migration-contracts` | `docs/instruction-migration-evidence` | `39339fd08a5120d54587714e543f8dd6a675991e` | [#166](https://github.com/AlekseiChirkov/orchestrail/pull/166) | Merged |
| T-08 | `docs/instruction-migration-evidence` | `fix/completed-phase-spec-replay` | `93b7d0192040bf349d098af6664c21ea6e828030` | [#169](https://github.com/AlekseiChirkov/orchestrail/pull/169) | Merged |

## Contract Check

### Invariants

| Criterion | Status | Evidence |
| --- | --- | --- |
| Only exact, externally verified aliases resolve the relocated evidence in inspect. | PASS | The exact historical relocation and the distinct completed-phase history probes verified their separate provenance. |
| Missing evidence or unsafe paths fail closed and yield no mutation authorization. | PASS | All bad-authority, ambiguity, incorrect completion and mutating-history selectors refuse. |
| Protected section content and behavior, stop vocabulary, test history, and frozen labels persist. | PASS | The full instruction suite confirmed protected sections and marker lines, and the prior phase snapshot and journal stayed intact. |
| Update the affected callers, staged files, name map rows and references together. | PASS | Strict instruction checks and staged source assembly confirm canonical names, references and packaging. |
| The final complete checker and both standalone suites exit 0. Run verification offline. | PASS | Strict lint, 77 instruction and 69 deployment tests passed with isolated HOME and XDG. |
| The canonical records describe declared harness capabilities. Actual session operations | PASS | The actual ordered capability and fallback checks pass without asserting unavailable session operations. |

### Acceptance Criteria

| Criterion | Status | Evidence |
| --- | --- | --- |
| AC-08–AC-17, AC-19–AC-21, AC-29, AC-33, AC-39, AC-42, AC-47 and AC-50–AC-54 | PASS | The original acceptance matrix, unchanged prior branch tips and 10 exact closure regressions passed. |
| The rest of AC-23, AC-27 and AC-44, and all delivered-tree conditions deferred by | PASS | The integrated matrix, split Git ancestry, protected stop vocabulary and new operation limits passed. |
| The strict checker, standalone suites, full validator and exact frozen inventory | PASS | The exact staged source tree passed 739 required contracts, 208 finalization checks, isolated deployment and strict lint. |
| The migration record is complete and independently signed with verified parent hashes, | PASS | The signed 102-row migration record and existing frozen before/after pins passed their checked surfaces. |

### Off-limits

| Criterion | Status | Evidence |
| --- | --- | --- |
| Preserve the original journals, snapshots, authorization values, Phase 1 verdicts and frozen inventory. | PASS | Prior original task and journal files remained byte-identical. The only old-identity update before archive is its exact operational line locator. |
| Keep technical validation isolated and use separate authority for integration and post-merge finalization. | PASS | The validation stage used disposable destinations. The separately authorized integration/post-merge operation has its own receipts. |

### Original Invariants evidence

| Invariant | Result |
| --- | --- |
| Exact provenance and one prior claim control archived relocation | Pass. Four supported selectors return the same verified read-only result. Ambiguous, altered and mutating cases refuse. |
| Protected sections and original authority survive | Pass. All 228 protected lines survive. The only new such line is the required capability refusal. The protected section's 3,823 bytes match after canonical substitutions. |
| Installation, names and records agree | Pass. Both stages contain 67 byte-identical skills and the complete assembled always-on instructions. Strict lint, frozen amendment verification and the signed audit agree. |

### Original Acceptance Criteria evidence

| Criteria | Verification |
| --- | --- |
| AC-02–AC-05 | Integrated Phase 1 and the standalone deployment suite cover isolated declared targets and a third adapter, retired object reporting without mutation, ordered registered roots, active-task deferral and force behavior, and ownership lifecycle. |
| AC-06–AC-07 | Standalone instruction fixtures cover legacy exclusions and 0 legacy findings on the delivered tree, valid metadata, invalid scalar encoding and invocation declarations. |
| AC-08–AC-11 | Standalone checker cases verify the exact resolution anchor, six-row bootstrap registry, five capability behavior rows, collision and casefold errors, exact two-section order, and 316/315-word exception fixtures. The record names the delivered 325-word exception. |
| AC-12–AC-17 | Canonical section ownership, three equal blocker cases, discovery text, reference grammar and suffix cases, absence of the obsolete PIPELINE skill, rule namespace and aggregate section evidence pass in the instruction suite. The independent audit covers all 85 original headings at their original parent digests. |
| AC-19–AC-21 | The accepted decision and six updated knowledge files pass the frozen guidance checks. All 29 commands, exact map rows and invocation targets pass. The reservation fixture recognizes the prefixed command and rejects the obsolete name. |
| AC-22–AC-23 | Isolated always-on products equal the expected assembly, required adapter files and original capability text are checked. The sequential Guard covers the declared required operations, live access, permission and fallback before processing repositories or writes. Negative capability fixtures pass. |
| AC-24–AC-27 | Deployment fixtures cover unsafe symlinks, ownership conflicts, active consumer protection, held locks and recoverable journals without residual temporary files. Both AST guards and redirected HOME/XDG checks pass. The independently reviewed section table covers the migrated source headings. |
| AC-28–AC-29 | Commit 1963cc4 records the split before Phase 1 execution. The preserved plan documents 17 Phase 1 leaves and two composites without a recursive split. Phase 1 interim instructions and the command wave preserve the setup path, and the reservation fixture rejects the old command. |
| AC-30–AC-33 | Three standalone Python entry points remain outside the Bash validator and ordinary sync. Both fixture suites and the strict checker pass. The oracle preserves exact path and contract changes, approved labels and order. All registered workflow, hook and Git-rails contract checks pass in the isolated stage. |
| AC-34–AC-38 | Isolated fixtures cover body-only always-on word counts, Python 3.10 refusal before writes, leftover skill behavior, exact source revisions, and active/inactive task classification. Both original always-on moves are visible through Git rename history with only path/name updates after the move. |
| AC-39–AC-41 | The indexed migration record passes. Both adapters declare the six capability records in order and pass malformed record tests. The engine refuses a malformed second adapter before any change for the first. |
| AC-42–AC-43 | The 228 protected lines and exact protected section body survive the name substitutions, plus the one required preflight refusal. Fixtures compare the installer result for Claude and the declared unavailable state for Codex. |
| AC-44–AC-47 | The checker and deployment fixtures cover the named diagnostics, failure write boundaries, ownership conflict guidance, and alternate capability keys requiring records for every harness. |
| AC-48–AC-49 | The frozen oracle accepts the authorized split target and rejects an absent or wrong-class target and unauthorized requirements. The exact usage table and audit successor rows agree with the map and amendment. |
| AC-50–AC-51 | Actual workflow and rule spans cover the accepted reference repairs. Pre-migration finalization resumes under original durable authority and changed authority is refused. New telemetry uses the canonical name. Exact old protocol and fixture lines are listed. |
| AC-52–AC-53 | The frozen oracle checks schema compatibility and its approved inventory extension. Exact identity, path relocations, archive fallback, ambiguity and tracking checks pass without resetting the baseline. |
| AC-54 | Isolated tampering, incorrect selector, competing-claim and no-write cases pass. Four actual supported selectors returned the same verified read-only result with 36 scoped files and 34 refs unchanged in the latest replay. |

AC-01 moved to the accepted prerequisite audit. AC-18 was withdrawn. Neither is counted as a new delivery.

### Original Off-limits evidence

| Constraint | Result |
| --- | --- |
| Preserve original journals, snapshots, archived task bytes and frozen authority | Pass. The original archived task, active spec, exact ledger, and read-only relocation receipts passed the exact publication checks. |
| Keep live rollout, integration and cleanup separate | Pass. The stage and both standalone suites used private HOME and XDG roots. The timestamp receipt shows seven live destination metadata entries stayed identical. |
| Preserve the frozen required check identities and outcomes | Pass. The isolated Bash gate returned 739 passed, zero failed and two optional private-hygiene skips. |

## Code Review

### Findings

1. The earlier journal and operational identity ledger blocked whole-spec closure. The completed-phase inspection, distinct phase eligibility and exact archive locator passed independently reviewed repairs.

- All in-scope implementation findings were repaired and independently checked.
  Covered defects include equivalent archive claims, source type and Markdown
  authority, prior authorization on resume, portable harness prose, pinned
  guard digests, and historical citation coordinates.
- Git whitespace checks passed from the migration base. The preceding Phase 1
  archival commit still contains the original final blank line in preserved
  evidence. Bash and Python syntax checks passed. ShellCheck was unavailable.

### Initial closure checkpoint (resolved)

The existing Phase 1 journal binds the active spec's full bytes to its original
snapshot and carries no authorized successor digest. A disposable reproduction
showed that the canonical completion header moves the exact approved identity
occurrence from physical line 30 to 35 and the unmodified Bash identity check
refuses it. The spec remains byte-identical. Validation finalization and draft
promotion were blocked at this metadata checkpoint during the original run.

### Summary

0 unresolved critical or important findings. One approved closure issue resolved and independently reviewed.

## Issue List

### Approved

1. Preserve completed-phase evidence through whole-spec closure. Approved by the owner on 2026-11-30 and independently verified.

### Deferred

None.

## Fix-Tasks

fixes-created: complete
fixes-count: 1
Created: T-08-fix-completed-phase-replay

### Fix Classification

| Issue | Severity | Gate 1 | Gate 2 | Gate 3 | Gate 4 | Grouping | Branch |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Preserve completed-phase evidence | important | fail — helper, tests and documentation | fail — evidence invariant | fail — historical inspection and archive | pass — original journal schema retained | dedicated | T-08-fix-completed-phase-replay |

## Deferred

(none)

## Spec Sync

sync: complete
synced_at: 2026-11-30T12:31:39+06:00
deltas: 0 (implemented-differently: 0, not-implemented: 0, implemented-beyond: 0)
spec: .ai/specs/011-model-only-harnesses-and-rule-naming.md

The verified scope requires no requirement-body change. The canonical completion
header and exact current-line locator were added after verified reconciliation.

## Final Verification

- Date: 2026-11-26 (Asia/Bishkek). The signed migration subject is fcb03c402e19b0e8bbfd35524db6ff0bc068afdc.
  The published tip is 39339fd08a5120d54587714e543f8dd6a675991e.
- Clean detached staging on the signed subject exited 0. Bash contracts returned
  739 passed, zero failed and two optional private-hygiene skips. The bundled
  finalization suites passed 95 core, 23 safety and 80 workflow checks. Both
  harnesses staged 67 byte-identical skills and their complete assembled instructions.
- Exact standalone checks at the signed subject passed 77 instruction, 69 deployment
  and 23 frozen-oracle tests. Strict lint reported zero findings and two informational
  reservation notices in 4.865 seconds. The dedicated interval preserved metadata on
  all seven observed real destination entries.
- The published tip adds only the independently signed audit and factual project
  execution record. Its clean clone passed 12 audit and source checks, the original
  Bash identity check, strict lint, the nested source guard and Git whitespace checks
  for the changed surface. The active spec and original archived task are byte-identical.
- Stage output SHA-256 d3a0c882cfdd1ce5485e3b385c5ff0494335c0f4b0848858391e3ed96c2b6a20. Staged byte comparison
  SHA-256 656c9a0246abd95a9765d3235d306438ee8c86769618f2698086a08aaa0cce08. Receipts are at /tmp/orchestrail-verified-stack.BE1YUw,
  /tmp/orchestrail-readonly-test-receipts.VvPCvr and /tmp/orchestrail-publication-proof.5lNYMv.
- Historical relocation, metadata conflict, Git history, and remote pull request
  receipts are under /tmp/orchestrail-spec-controller.NdtuPL.

### 2026-11-30 closure follow-up

Independent atomic validation passed all ten frozen repair and original
regressions at 052278245c53c09e7e006c4cb69f143c2b87e892. Real Phase 1 inspection
preserved its journal, protected files and Git refs. Full staged checks ran on
the isolated prepared commit cdf5b35bb4298cdfa36741be3d50802f336c47ef and exactly match the tree of published
commit 3e069a02796fbd1a67164c2c4c6227fb0a005e7a. The tree is 2a16333083ece8c6d54fec9a4de8c4ef3f292333. The full contract count was 739 passed, zero
failed, two optional skips. The finalization suites passed 105 core, 23 safety
and 80 workflow checks. Standalone instruction and deployment tests passed
77 and 69 respectively. Strict lint and staged byte comparison passed.
Stage output SHA-256 85d4efff872a526b51ebec9f3b6c6c758ed4388efb0e8f8ba39e40a9e904647b.
The underlying receipt is /tmp/orchestrail-closure-session.36ibis/reviewed-stage.

## Hosting Integration

All eight PRs were verified merged at integration tip
2ba93324043ae5210d22354a095f07f65ee0de3c on 2026-11-30. The staged tree exactly
matches the merged tree 2a16333083ece8c6d54fec9a4de8c4ef3f292333. The hosting
service rebuilt six intermediate branch tips after the first merge. Each
rewritten tip has the same tree as the original and both sets of commits are
reachable from main. The reconciliation merge added both ancestry chains
without changing reviewed content.

The local verified pack for the hosted branch rewrite is stored at
.ai/context/stack-recovery/2026-11-30-instruction-migration/rebased-recovery.pack.
Its SHA-256 is e5214f2e4acde6757a1c611502bf17c8594ac45dbc3f3dfa24dd8845574cc719.
The six exact hosted refs were removed with compare-and-delete leases after the verified pack and Git ancestry checks. Live origin advertisements confirmed their absence. Original leaf audit fields remain preserved.

| PR | Authoritative merged head | Integrated commit |
| --- | --- | --- |
| [#160](https://github.com/AlekseiChirkov/orchestrail/pull/160) | bd327c431c4b55096e73b68891f28dbe8443fc3d | ce23169c6b98ff8032f5f481e4d372437496b2e3 |
| [#161](https://github.com/AlekseiChirkov/orchestrail/pull/161) | 9d52937e669f6b4cc0af7abb4eb24c277c7151a7 | c21c80a60bfe07fec7619e25e409398d47bf1608 |
| [#162](https://github.com/AlekseiChirkov/orchestrail/pull/162) | d5f6d7da7803de298d7aecb00630a627d9928987 | c21c80a60bfe07fec7619e25e409398d47bf1608 |
| [#163](https://github.com/AlekseiChirkov/orchestrail/pull/163) | 931d2cedfbc34254c325f5c54d2abf70d8ca8673 | c21c80a60bfe07fec7619e25e409398d47bf1608 |
| [#164](https://github.com/AlekseiChirkov/orchestrail/pull/164) | ba065005ef579885be4eb17db464a06485129a72 | c21c80a60bfe07fec7619e25e409398d47bf1608 |
| [#165](https://github.com/AlekseiChirkov/orchestrail/pull/165) | 256aef0d4acc328d582955cbfece7e5f26bf3eb2 | c21c80a60bfe07fec7619e25e409398d47bf1608 |
| [#166](https://github.com/AlekseiChirkov/orchestrail/pull/166) | da4fbbf4f02e59cba574b8c8b2106dc817a230d4 | c21c80a60bfe07fec7619e25e409398d47bf1608 |
| [#169](https://github.com/AlekseiChirkov/orchestrail/pull/169) | 93b7d0192040bf349d098af6664c21ea6e828030 | 2ba93324043ae5210d22354a095f07f65ee0de3c |

## Merged Source Verification

On 2026-11-30, fresh isolated staging ran on exact merged main
2ba93324043ae5210d22354a095f07f65ee0de3c, tree
2a16333083ece8c6d54fec9a4de8c4ef3f292333. Required contracts passed 739
with zero failures and two optional private-hygiene skips. Finalization
passed 105 core, 23 safety and 80 workflow tests. Instruction and deployment
standalone results were 77 and 69 tests. Strict lint had zero findings.
Both staged harness inventories contained 67 source-identical skills and
their assembled always-on files matched.

The stage wrapper, separate stdout/stderr and exact source receipts are
retained at /tmp/orchestrail-closure-session.36ibis/integrated-stage.
Stage output SHA-256 5ed7f7ae95d4fc6dcae8cb0825d3063682771ce31afe67d3091852b9275334b3.
The archival helper's verification and independent observations are bound
to this exact merged revision and the raw task-state digest.
