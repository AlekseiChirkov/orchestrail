# state-archive — task-011-model-only-harnesses-and-rule-naming-p2

Archived after discovery: complete.
Read by Validation-phase workflows when full context is needed.
Do not edit manually.

## Archived Task Analysis

### Goal

Phase 2 of 2 — Deliver the declared instruction naming scheme, preserve workflow and
finalization behavior through the rename, and verify both phases against the complete
specification in isolated fixtures.

### Affected Parts

- The instruction checker must enforce canonical names, ordered bootstrap contents, references,
  reserved names, and capability behavior against declared harness records.
- Rule sources move and split as mapped. The final command rename stage updates active references,
  executable invocations, the public table, tests, hooks, and deployment readers in the same stage.
- The finalization inspector gains narrowly scoped proof of the recorded task and spec relocation.
  The finalization rename retains durable journal authorization and historical logging compatibility.
- The frozen validator inventory needs source-bound amendments and independent semantics review.
  The existing migration record and project knowledge need the final mappings, evidence, and ADR.

### Codebase Analysis

- `scripts/lint-instructions.py` — checked the main invocation and stage order. Source metadata,
  harness records, references, map/table equality, and stale names already run. The final
  naming and bootstrap checks have no entry point in the current sequence.
- `scripts/deploy-skills.py` — checked the declared install targets, read-only project
  classification, and registry access. Stage verification can use the existing engine.
- `scripts/phase-finalize.py` — checked the inspect interface and the literal used in durable
  authorization. The new proof has to run without creating journals or cleanup receipts.
- `hooks/git_rails.py` — checked that the hook independently expects the same durable invocation.
- `tests/validator-runtime-oracle.py` and `tests/fixtures/validator-runtime/README.md` —
  checked approved paths and pin refresh instructions. The reconstruction must still match the
  frozen inventory after reversing recorded changes.
- `rules/workflow-reference.md` and `rules/workflow-globals.md` — checked current section
  boundaries and ownership for the split and capability table.
- `workflows/spec-run.md` — checked the current guard and noted that capability-first checks
  belong to the delivered workflow. Current orchestration uses the existing guard.
- Files read: 9/12 (7 entry points, 2 deeper).

### Open Questions

None about product behavior. Model routing readiness is tracked in the selection checkpoint.

## Archived Solution Design — Variants

1. **Staged changes through the existing owners.** Add the archived-path proof and
   checker cases where their interfaces already live. Move rule sources and retarget
   their consumers, then rename workflow commands in the last naming stage. Verify
   both waves through isolated installations, the frozen oracle and a single migration
   record. Intermediate checker findings are reported exactly until the mapped sources
   exist. The dependency order keeps the production naming transition reviewable.
2. **Shared migration framework.** Introduce a reusable rename and relocation layer
   used by checks, deployment and finalization. It could centralize a broad class of
   operations but would add permanent interfaces and expand the mutation authority
   and review surface for a fixed set of rules and a single historical relocation.

## Archived Solution Design — Rejected

A generalized journal migration or rename engine changes contracts outside the
specified use. One combined rename obscures the mandated rule/command boundary, while
per-file leaves would produce dangling consumers and require temporary names.
