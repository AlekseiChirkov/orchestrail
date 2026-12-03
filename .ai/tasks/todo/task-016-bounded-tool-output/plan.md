# Bounded tool output with full local evidence

## Subtasks

| ID | Name | Key Steps (summary) | Depends On | Status | Model (Claude) |
|----|------|---------------------|------------|--------|---|
| T-01 | Capture a check once with a bounded preview | launcher and options → pre-launch refusals and store safety → launch once and drain → manifest, preview layout and publication → limits and exit mapping | — | not-started | |
| T-02 | Keep capture outcomes truthful under interruption and failure | timeout and signal forwarding → write-error accounting → unpublished and internal-error paths → sync and preview-delivery failures | T-01 | not-started | |
| T-03 | Surface failing records first in captured previews | parser identifiers → four DM-5 parsers and auto-selection → counts and long lines → diagnostics block and next pointer | T-01 | not-started | |
| T-04 | Retrieve and verify exact captured bytes | read and verify grammar → safe store opening and strict manifest → verified range response → read log with lock and repair → verify result | T-01, T-02, T-03 | not-started | |
| T-05 | Recognize the capture wrapper in git rails | F4 hook fixture → pins observed on the unchanged hook → prefilter forwarding → wrapper grammar and nested inspection → capability record | T-01 | not-started | |
| T-06 | Guide workers to capture and cite check output | output rule verbatim → five workflow insertions → section-selected loads → closed rule inventories → text-contract cases | T-04, T-05 | not-started | |
| T-07 | Document bounded output and pass the delivery gates | documentation cases → usage, runbook, scripts index, domain terms, architecture → Accepted decision record → validator, meter, lint, offline and staging gates | T-01, T-02, T-03, T-04, T-05, T-06 | not-started | |

## Execution Strategy

Strictly sequential stacked execution in plan order T-01 → T-07, one branch and pull
request per leaf, each cut from the previous leaf's branch (the first from `main`).
Every leaf keeps the RED checkpoint (test files only) separate from its implementation.
T-05 is ordinary RED for the hook decisions that change; the decisions it must preserve
are pins added and observed against the unchanged hook before its first code change.

Shared-file constraints: T-01–T-04 extend the same `scripts/capture-output.py` and
`scripts/check-capture-output.py` in order, so no two of them may run concurrently;
T-05 and T-06 also append suite cases to `scripts/check-capture-output.py`. T-07 edits
knowledge files (`.ai/principles/domain.md`, `.ai/memory/architecture.md`,
`.ai/adr/index.md`, a new ADR) as product deliverables required by the specification;
the Orchestrator remains the single writer of task `state.md` and `plan.md`.

Parallel-delivery overlap: the orchestrator-overhead specification, delivered in
parallel, also edits `workflows/composite-validation.md` (`loads:` list),
`scripts/check-lint-instructions.py` (the same closed rule inventories), `docs/USAGE.md`,
`scripts/README.md`, `.ai/context/runbook.md`, `.ai/principles/domain.md`,
`.ai/memory/architecture.md` inventory counts and `.ai/adr/index.md`, and may take the next
ADR number. Whichever stack integrates second rebases those hunks additively.

## Decomposition Decisions

| Subtask | Decision | Signals | Rationale |
|---------|----------|---------|-----------|
| T-01 | leaf | S1=12, S2=1, S3=1, S4=false, S5=1 | One component (a capture run through the launcher) whose criteria all exercise `run` and `limits`; preview rendering stays here because every run criterion (limit sweep, byte accounting, determinism) observes it through the public `run` interface. |
| T-02 | leaf | S1=8, S2=1, S3=1, S4=false, S5=1 | Interruption and failure handling is testable in isolation through signals and the declared seams; splitting it from T-01 keeps both leaves within one atomic cycle. |
| T-03 | leaf | S1=8, S2=1, S3=1, S4=false, S5=1 | Diagnostic extraction plugs into the existing `parse` seam and excerpts budget; its criteria (selection, counts, record placement) form one cluster. |
| T-04 | leaf | S1=7, S2=1, S3=1, S4=false, S5=1 | Retrieval and verification are one read-only component; it also completes the read and verify parts of earlier criteria because those subcommands do not exist before it. |
| T-05 | leaf | S1=8, S2=1, S3=1, S4=false, S5=1 | The hook lives in another module with its own end-to-end fixture. Its preserved decisions are pins inside the leaf rather than a separate characterization leaf, because a pins-only leaf would have no implementation commit (`contract-git-commits → ## Commits` requires at least two). |
| T-06 | leaf | S1=10, S2=1, S3=1, S4=false, S5=1 | The rule and its five citing workflows must land together: an unloaded on-demand rule is a `rule-unreachable` meter finding that sync preflight rejects. |
| T-07 | leaf | S1=8, S2=1, S3=1, S4=false, S5=1 | Documentation and the integrated delivery gates are meaningful only on the complete tree; the specification's fifth implementation stage. |

Rejected alternatives: (a) five leaves following the specification's implementation-order
hint literally — rejected because stage 1 would hold about twenty criteria and every
failure path, and stage 2's `limits` and rendering are needed by stage 1's limit sweep;
(b) a separate characterization-only leaf for the hook pins — rejected for the two-commit
rule above; (c) rule and workflows as separate leaves — rejected for the reachability
finding above; (d) a composite for the engine — rejected because each engine part already
satisfies leaf health (S2=1, S5=1) and the stack is strictly sequential.
