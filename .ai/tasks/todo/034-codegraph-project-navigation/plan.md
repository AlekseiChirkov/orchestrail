## Subtasks

| ID | Name | Key Steps (summary) | Depends On | Status | Model (Claude) | Model (Codex) |
| --- | --- | --- | --- | --- | --- | --- |
| T-01 | Verify and provision CodeGraph releases | Platform metadata → integrity-checked installation → safe offline reuse | — | not-started |  | gpt-6.2-astra |
| T-02 | Build confined source snapshots | Root binding → file eligibility → verified source projection | T-01 | not-started |  | gpt-6.2-astra |
| T-03 | Coordinate private index generations | Private generation ownership → Git lease → recoverable publication | T-01, T-02 | not-started |  | gpt-6.2-astra |
| T-04 | Serve bounded graph navigation | Resolve scope and deadlines → run provider → validate and serialize evidence | T-01, T-02, T-03 | not-started |  | gpt-6.2-astra |
| T-05 | Deploy graph navigation to both harnesses | Managed helper reference → staged and live adapters → graph-first policy | T-04 | not-started |  | gpt-6.2-astra |
| T-06 | Verify release and discovery evidence | Fixed discovery traces → real release matrix → fresh-session evidence | T-04, T-05 | not-started |  | gpt-6.2-sol |

## Execution Strategy

Build and review each leaf in dependency order on the same ordered branch stack. Commit failing contract fixtures before implementation and verify the retained fixture set on each leaf. Run the actual four-platform and harness session evidence at the end of the stack.

## Decomposition Decisions

| Subtask | Decision | Signals | Rationale |
| --- | --- | --- | --- |
| T-01 | leaf | S1=4, S2=1, S3=1, S4=false, S5=1 | One verified release lifecycle, exercised without a live provider in the deterministic test suite. |
| T-02 | leaf | S1=4, S2=1, S3=1, S4=false, S5=1 | One eligible source snapshot contract across enumeration, safe opens and projection. |
| T-03 | leaf | S1=4, S2=1, S3=1, S4=false, S5=1 | One managed index lifecycle covering generation identity, locking and recovery. |
| T-04 | leaf | S1=4, S2=1, S3=1, S4=false, S5=1 | One direct CLI interface for project preparation and query evidence. |
| T-05 | leaf | S1=4, S2=1, S3=1, S4=false, S5=1 | One global navigation policy delivered through the existing ownership transaction. |
| T-06 | leaf | S1=4, S2=1, S3=1, S4=false, S5=1 | One end-to-end verification path with runbook and reproducible observations. |
