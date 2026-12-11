# Retire the legacy pipeline skill

## Subtasks

| ID | Name | Key Steps (summary) | Depends On | Status |
|---|---|---|---|---|
| T-01 | Retire live dispatch of historical golden workflows | Resolve dispatch by workflow entry, make retired rows inert, and preserve historical experiment reads | — | reviewed |
| T-02 | Retire managed legacy skill files and project links | Keep ownership paths safe, retire exact project targets, and report preserved legacy objects | — | reviewed |
| T-03 | Preserve guarded standalone recovery | Diagnose the first unusable capability and route valid fresh or resumed quick tasks | — | reviewed |
| T-04 | Remove the retired workflow from active instructions | Remove the entry and exclusive behavior and reconcile the exact verification inventory | T-01, T-02, T-03 | reviewed |
| T-05-fix-retired-skill-path-spelling | Protect case-distinct legacy skill paths | Preserve case-distinct user objects even if a stale obsolete manifest path resolves to the same inode. | T-04 | reviewed |
| T-06-fix-historical-golden-attempts | Protect historical golden experiment writes | Reject evaluation and usage attachment to an experiment whose stored plan contains executable retired units. | T-05-fix-retired-skill-path-spelling | reviewed |
| T-07-fix-retirement-verification-fixtures | Reconcile retained retirement verification fixtures | Restore disposable source dependencies and exact historical/current assertions | T-06-fix-historical-golden-attempts | reviewed |
| T-08-fix-replaced-retired-skill-files | Preserve a replacement retired skill file | Verify file identity immediately before removal and report literal leftover filenames | T-07-fix-retirement-verification-fixtures | reviewed |
| T-09-fix-migration-audit-uniqueness | Read the canonical migration audit entry once | Test unique receipts against the canonical audit and preserve the coverage oracle | T-07-fix-retirement-verification-fixtures, T-08-fix-replaced-retired-skill-files | reviewed |
| T-10-fix-retained-fixture-inputs | Preserve verification of isolated source fixture inputs | Preserve isolated source inputs, exact guide assertions, and the current source inventory | T-07-fix-retirement-verification-fixtures, T-09-fix-migration-audit-uniqueness | reviewed |

## Execution Strategy

Run the leaves sequentially in table order, honoring the listed dependencies. Preserve test-only commits before implementation and obtain independent review at each boundary. Closing the active command relies on the separate golden and deployment protections.

## Decomposition Decisions

| Subtask | Decision | Signals | Rationale |
|---|---|---|---|
| T-01 | leaf | S1=4, S2=1, S3=1, S4=false, S5=1 | One retirement boundary with tightly coupled evidence. |
| T-02 | leaf | S1=4, S2=1, S3=1, S4=false, S5=1 | One retirement boundary with tightly coupled evidence. |
| T-03 | leaf | S1=4, S2=1, S3=1, S4=false, S5=1 | One supported recovery boundary for both stack entry paths. |
| T-04 | leaf | S1=4, S2=1, S3=1, S4=false, S5=1 | Active source removal and its pinned verification changes must pass together. |
