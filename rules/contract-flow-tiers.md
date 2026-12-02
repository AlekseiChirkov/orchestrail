---
description: Select the governed quick or full workflow without weakening its gates.
load: on-demand
---

## Flow tiers (quick | full)

Every task runs in one of two tiers, recorded in the top-of-file `flow:` field. **`full`
is the default and is the complete, unchanged pipeline.** `quick` is a lighter but
still-governed path for small changes; the full specification, gate, and mid-flight
escalation live in the **`contract-quick-flow`** rule. Summary:

- A task qualifies for `flow: quick` **only if ALL four gate conditions hold** (else it is
  `full`, no exceptions): (1) 3 or fewer files, counting test files; (2) no new invariant;
  (3) no behaviour change to an already-shipped pipeline; (4) no DB schema change / no
  migration. Condition 1 is a count, not an estimate — the fourth file sends the task to
  `full`, and a quick task that discovers it mid-flight is promoted
  (see `procedure-quick-flow → ## Mid-flight escalation (quick → full)`).
  Condition 3 is the one that would have caught the 2026-07-22
  out-of-pipeline macro fix.
- The quick path SKIPS `/discovery-decompose`, `/discovery-design`, `/discovery-archive`, T-XX subtasks, and the
  separate `/validation-create-fixes` + `/validation-execute-fixes` cycle. It still MANDATES an inline
  contract in `state.md` (`## Contract (quick)` with `### Off-limits` / `### Invariants` /
  `### Acceptance Criteria`, written before any code), **the TDD step inline** (RED against
  the quick contract's Acceptance Criteria before implementation — see `contract-quick-flow`),
  `/validation-contract` + `/validation-review`, an ADR on the same trigger as the full path, and a
  `progress.md` entry.
- A quick task that breaches any gate condition mid-flight MUST be promoted to `full` and
  the promotion recorded in `state.md` — never silently finished. See `contract-quick-flow`.

This tier does not weaken **Never auto-advance between phases** or the ADR trigger.
