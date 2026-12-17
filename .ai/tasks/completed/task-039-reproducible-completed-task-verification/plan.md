# Plan — Reproducible verification of completed tasks

## Subtasks

| ID | Name | Key Steps (summary) | Depends On | Status | Model (Claude) | Model (Codex) |
|----|------|---------------------|------------|--------| --- | --- |
| T-01 | Record writer in finish | failing record tests → record module → finish integration → response field | — | reviewed | claude-sonnet-5-5 |  |
| T-02 | Validator reads composite bindings from the record | failing validator tests → record reader → synthesized journal → refusal reasons | T-01 | reviewed | claude-sonnet-5-5 |  |
| T-03 | Validator checks retroactive rows from the record | failing retroactive tests → evidence rows → single-use scan → journal comparison | T-02 | reviewed | claude-sonnet-5-5 |  |
| T-04 | Export subcommand for earlier tasks | failing export tests → subcommand → reuse writer and equality check → output | T-01 | reviewed | claude-sonnet-5-5 |  |
| T-05 | Closure delta carries the record | failing closure tests → delta addition → digest check → suites | T-01 | reviewed | claude-sonnet-5-5 |  |
| T-06 | Rule text and ADR for the record | failing anchor checks → rule section → ADR and index → architecture pointer | T-02, T-03, T-04, T-05 | reviewed | claude-sonnet-5-5 |  |
| T-07 | Exported records for tasks 029 and 036 | clone acceptance check → export 029 → export 036 → re-run check | T-02, T-03, T-04, T-06 | reviewed | claude-sonnet-5-5 |  |
| T-08 | Spec Sync record for task 036 | failing sync check → spec-sync run → section and integrity → report deltas | T-07 | reviewed | claude-sonnet-5-5 |  |
| T-09 | Coverage baseline and acceptance run | full run in Docker → compare → write baseline → recompare and validator | T-01, T-02, T-03, T-04, T-05, T-06, T-07, T-08 | reviewed | claude-sonnet-5-5 |  |

## Execution Strategy

Strictly sequential in table order under `/spec-run`; each leaf branches from the previous reviewed tip. Every leaf is test-first: failing tests derived from the acceptance criteria, observed failing for the right reason, then implementation, then the affected suites. New tests live in `scripts/check-finalization-record.py` (T-01 creates it; later leaves extend it) and `scripts/check-delivery-closure.py`. The host is macOS: the finalization check scripts run directly with `python3 -B`; the full runner and the coverage baseline run only under Linux in Docker (T-09). Shared-file constraints: `scripts/finalization_evidence.py` is changed by T-02 then T-03 only; `scripts/phase-finalize.py` by T-01 then T-04 only; `scripts/finalization_record.py` by T-01 to T-04; `scripts/test-coverage-baseline.json` only by T-09 after every test change. T-07 and T-08 are gated by batch questions Q1 and Q2 in `state.md`. No parallel execution is claimed.

## Decomposition Decisions

| Subtask | Decision | Signals | Rationale |
|---------|----------|---------|-----------|
| T-01 | leaf | S1=5, S2=1, S3=1, S4=false, S5=1 | One component: record creation and reporting in `finish`; one AC cluster (AC-01, AC-02, AC-12 part 1). |
| T-02 | leaf | S1=5, S2=1, S3=1, S4=false, S5=1 | One component: record-backed composite bindings; AC-03, AC-06, AC-13, AC-14 and the no-record reason are facets of one reader. |
| T-03 | leaf | S1=5, S2=1, S3=1, S4=false, S5=1 | One component: retroactive-row authorization and reconciliation; AC-04 and AC-05 share the evidence path. |
| T-04 | leaf | S1=5, S2=1, S3=1, S4=false, S5=1 | One component: the export subcommand; AC-07 with AC-12 part 2. |
| T-05 | leaf | S1=3, S2=1, S3=1, S4=false, S5=1 | One component: closure path; AC-12 part 3. |
| T-06 | leaf | S1=5, S2=1, S3=1, S4=false, S5=1 | One component: canonical rule text and ADR; AC-10. |
| T-07 | leaf | S1=5, S2=1, S3=1, S4=false, S5=1 | One component: two exported records; AC-08. |
| T-08 | leaf | S1=5, S2=1, S3=1, S4=false, S5=1 | One component: spec-sync for 036; AC-09. |
| T-09 | leaf | S1=5, S2=1, S3=1, S4=false, S5=1 | One component: baseline and final acceptance; AC-11. |
| all | size decision | nine leaves against the target of eight | The spec hint lists seven units; splitting the reader (T-02, T-03) and isolating the baseline run (T-09) follows leaf health and the Linux-only runner. Merging unrelated components only to reach eight was rejected (decomposition rules). Alternative considered: one reader leaf (S2=2, S5=2 would force a composite and its integration validation, which costs more than a sibling leaf). |
