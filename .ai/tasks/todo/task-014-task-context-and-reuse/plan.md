# Reusable project context and fresh task packets

## Subtasks

| ID | Name | Key Steps (summary) | Depends On | Status | Model (Claude) | Model (Codex) |
|----|------|---------------------|------------|--------|---|---|
| T-01 | Build and verify stable context packs | Freeze tests → implement → independently verify | — | in-progress | | gpt-6-astra |
| T-02 | Build and verify immutable role packets | Freeze tests → implement → independently verify | T-01 | not-started | | gpt-6-astra |
| T-03 | Define context packet consumption rules | Freeze tests → implement → independently verify | T-02 | not-started | | gpt-6-astra |
| T-04 | Wire context packs into workflow dispatch | Freeze tests → implement → independently verify | T-03 | not-started | | gpt-6-astra |
| T-05 | Document and verify context packet delivery | Freeze tests → implement → independently verify | T-04 | not-started | | gpt-6-astra |

## Execution Strategy

Run one leaf at a time on a stacked branch. Keep the RED checkpoint separate from implementation. A fresh validator checks the exact reviewed tip. Only the coordinator applies Git mutations and shared state deltas.

## Decomposition Decisions

| Subtask | Decision | Signals | Rationale |
|---|---|---|---|
| T-01 | leaf | S1=3, S2=1, S3=1, S4=false, S5=1 | Build the standard-library launcher and stable pack reader, deterministic renderer, manifest and atomic publisher. Design the common core for subsequent role parts without implementing those parts here. |
| T-02 | leaf | S1=3, S2=1, S3=1, S4=false, S5=1 | Add Task Contract, Execution View, basis, bounded Git evidence, requested-part verification and immutable content-addressed storage. Preserve the public stable pack behavior. |
| T-03 | leaf | S1=3, S2=1, S3=1, S4=false, S5=1 | Add the exact consumption, receipts, fallback, expansion, epoch, design-basis and trust contract. Use the rule owners delivered by instruction tiering and preserve the atomic bootstrap outside the specified insertion and any separately recorded equivalent framing compaction. |
| T-04 | leaf | S1=3, S2=1, S3=1, S4=false, S5=1 | Integrate stable pack check and build, packet dispatch and successor fallback, and design-basis capture after ADR creation. Preserve checkpoints and all frozen assertions. Refresh a dependency digest only where the frozen source guard hashes the legitimately changed workflow bytes. |
| T-05 | leaf | S1=3, S2=1, S3=1, S4=false, S5=1 | Document the delivered contracts, finish the architecture record and run the integrated acceptance, validation, instruction, deployment and offline regression checks. |
