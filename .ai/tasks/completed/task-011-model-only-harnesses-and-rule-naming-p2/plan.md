# Phase 2 plan

Scope: Phase 2 of 2 — Names, finalization and integrated verification.

## Subtasks

| ID | Name | Key Steps (summary) | Depends On | Status | Model (Claude) | Model (Codex) |
|---|---|---|---|---| --- | --- |
| T-01 | Inspect archived relocations | Prove relocation evidence → resolve inspect aliases → verify unchanged journals | — | reviewed |  |  |
| T-02 | Installed name and bootstrap checks | Freeze naming and bootstrap fixtures → implement checker rules → verify negatives | T-01 | reviewed |  |  |
| T-03 | Capability contract checks | Freeze capability fixtures → validate required rows and extensions → verify strict output | T-02 | reviewed |  |  |
| T-04 | Canonical rule sources and public reference | Pin section behavior → move and split rules → retarget rule readers and frozen checks | T-03 | reviewed |  |  |
| T-05 | Canonical workflow commands and compatibility | Pin command and compatibility contracts → rename commands last → verify all readers | T-04 | reviewed |  |  |
| T-06 | Instruction contract guidance and decision record | Freeze knowledge checks → update guidance and decision → verify complete records | T-05 | reviewed |  |  |
| T-07 | Integrated migration evidence | Check evidence completeness → independently verify integrated tree → record scoped verdicts | T-06 | reviewed |  |  |
| T-08 | Preserve completed-phase specification evidence | Pin closure regressions → verify historical inspection → verify archival and exact ledger | T-07 | reviewed |  |  |

## Execution Strategy

Sequential stacked leaves in table order. Validate each before branching the next from its tip.
Keep a single writer for the name map, usage table, frozen-inventory amendments and migration record.
Rule and reference-document moves precede the final workflow command rename. Retarget each
set of affected consumers in the same stage, including the active project knowledge files through
Orchestrator deltas. The command stage updates the capability table to the final workflow names.
Subsequent leaves complete guidance, verification and records. All runtime fixtures use temporary HOME and XDG paths and leave live installs alone.

## Decomposition Decisions

One review branch per coherent verification surface. Combining both naming waves would obscure
the required final command stage. Splitting each wave by individual source file would strand
active references and require temporary names. Checker rule validation and capability table
validation can be verified independently. Finalization proof is separately testable with old names.
The original two-part boundary is preserved. No paired producer/consumer tracks share multiple
independently sliceable capabilities under one frozen interface.

| Subtask | Decision | Signals | Rationale |
|---|---|---|---|
| T-01 | leaf | S1=4, S2=1, S3=1, S4=true, S5=1 | Resolve the recorded archived task and specification through inspect-only, independently verified relocation evidence. |
| T-02 | leaf | S1=4, S2=1, S3=1, S4=false, S5=1 | Enforce source kinds, collision-free installed names, and ordered bootstrap limits under the existing strict instruction checker. |
| T-03 | leaf | S1=4, S2=1, S3=1, S4=false, S5=1 | Validate the canonical rule reference, bootstrap table and capability behavior table against declared source and harness records. |
| T-04 | leaf | S1=5, S2=1, S3=1, S4=true, S5=1 | Move, split, and re-point the rule sources and pipeline reference while preserving every normative section and reader. |
| T-05 | leaf | S1=5, S2=1, S3=1, S4=true, S5=1 | Apply the final command naming stage and validate the complete executable, deployed, and historical compatibility surfaces. |
| T-06 | leaf | S1=4, S2=1, S3=1, S4=false, S5=1 | Document the delivered harness, naming, and inventory contracts in the required project knowledge and accepted architectural record. |
| T-07 | leaf | S1=4, S2=1, S3=1, S4=true, S5=1 | Produce the independently reviewed migration record and whole-spec verification on the complete post-rename source tree. |
