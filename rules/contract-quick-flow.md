---
description: Explain quick-flow tiers and checked fictional teaching outcomes
load: on-demand
---


# Quick-Flow tier

Every task runs in one of two tiers, recorded in the top-of-file `flow:` field of the
task `state.md`:

- `flow: full` — the default. The complete Discovery → Execution → Validation pipeline,
  unchanged. When in doubt, this is the tier.
- `flow: quick` — a lighter but still-governed path for small changes that clear the
  `protocol-quick-flow-gate → ## The escalation gate`. It removes ceremony, never the contract.

This rule does not weaken `contract-phase-control → ## Phase control`, it does not
weaken the ADR trigger, and it does not weaken `contract-execution-control → ## Execution control`. It
only removes decomposition and the separate fix-cycle.

The quick gate allows **3 or fewer files, counting test files**.

Canonical quick execution: `contract-quick-execution`. Flow setting and promotion: `procedure-quick-flow`.
Explanatory context: `ref-quick-flow-rationale`.

## Worked example A — rejected by the gate (export pipeline changes)

A fictional export service already ships downloadable archives. A proposed change
rebuilds its archive manifest, caches a new manifest format, and changes the download
page to render that format. It touches `export_builder.py`, `export_cache.py`,
`export_view.tsx`, and `tests/test_export_builder.py`.

Gate evaluation:
- Condition 1 (≤3 files): **FAIL** — four files, including the test file.
- Condition 2 (no new invariant): **FAIL** — "each archive entry appears once" and
  "cached manifests match generated archives" are new invariants.
- Condition 3 (no shipped-pipeline behaviour change): **FAIL, decisively** — the change
  alters generated output, persisted cache data, and rendering in a shipped pipeline.
- Condition 4 (no migration): pass.

Any one failure sends it to `full`; three fail. **Verdict: `flow: full`.** The full path
requires a task directory, a contract naming those invariants under `### Invariants`,
decomposition, tests observed failing before implementation, `/validation-contract` + `/validation-review`,
an **ADR** for the material design decisions, and a `progress.md` entry.

## Worked example B — legitimately quick (log-level fix)

In a fictional queue-monitoring service, lower the diagnostic snapshot log line in
`queue_diagnostics.py` from `INFO` to `DEBUG`. The snapshot remains available for
troubleshooting without appearing in routine logs.

Gate evaluation:
- Condition 1 (≤3 files): **pass** — one file.
- Condition 2 (no new invariant): **pass**.
- Condition 3 (no shipped-pipeline behaviour change): **pass** — a log-level change is
  explicitly outside the behaviour-change definition; the queue monitor's inputs,
  outputs, persisted data, and control flow are untouched.
- Condition 4 (no migration): **pass**.

**Verdict: `flow: quick`.** Path: write `## Contract (quick)` — Off-limits: "do not change
sampling or retry control flow"; Invariants (existing, not new): "failed samples preserve
the previous snapshot"; Acceptance Criteria: "diagnostic snapshot no longer logged at
INFO; DEBUG line present; existing queue-monitor tests still green" — then the inline TDD
step, then implement, run `/validation-contract` + `/validation-review`, and add the `progress.md` entry.
No ADR is needed because the adjustment makes no reader-relevant design decision.

TDD step for this example: the gate returns `none` — a log-level change alters no input,
output, persisted data, or control flow, so there is no behaviour to assert. `## TDD (quick)`
records `level: none`, `red-observed: n-a — log-level change only; unit/integration/contract
have no behaviour to assert, smoke has no validating tool for log levels`. The Acceptance
Criterion "existing queue-monitor tests still green" is then covered by the regression run,
not by a new test.
