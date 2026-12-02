# ADR-0033: Decisions for Task 013 — Instruction loading and evidence

## Status

Accepted

## Date

2026-12-02

## Related Task

- Task: [Instruction tiering](../tasks/completed/task-013-context-tiering/state.md)
- Related files: `scripts/lint-instructions.py`, `scripts/deploy-skills.py`, `workflows/spec-run.md`

## Summary

Use declarative instruction loads, a read-only measurement and evidence helper, an on-demand reference tier, and concise atomic report forms.

## Context

The instruction checker owns metadata and executable references. The deploy engine owns each installed rule and source revision. The tiering change needs a comparable baseline, the existing workflow stops and obligations, and independent evidence that reduced text still reaches every consumer.

## Decisions

### Decision 1: Share declaration parsing and measure separately

**What was decided:** Share the declaration parser between the instruction checker and the standalone analysis command. Keep workflow execution in the Markdown instructions and deployments in the existing owned engine.

**Why:** The two readers must agree on the same grammar. The instruction layer stays portable and auditable without a new execution runtime.

**Alternatives:** An integrated measurement linter would mix metadata and evidence responsibilities. Two independent parsers could disagree on the same declaration.

**Consequences:** Freeze the existing load graph in one clean revision, then compare both revisions with the delivered engine. Use owned reference skills for optional background and an explicit obligation map for moved policies.

**Related files:** `scripts/lint-instructions.py`, `scripts/measure-context.py`, `scripts/deploy-skills.py`

### Decision 2: Keep evidence exact in concise reports

**What was decided:** Use fixed fields at the four atomic boundaries. Keep shared deltas complete and bind externally held evidence to an exact path, scope and digest.

**Why:** A compact report must preserve the evidence and branch decisions used by the receiving workflow.

**Alternatives:** Repeated free-text summaries do not give the consumer a stable field or completeness contract.

**Consequences:** Reports need local evidence resolution and explicit handling for missing or invalid evidence. Existing task records retain their status and test history.

**Related files:** `rules/contract-reports.md`, `workflows/spec-run.md`

## Questions and Answers

No external questions and answers were recorded during this task.

## Rejected Options

An orchestration runtime, duplicate metadata grammars, and a new deployment ownership format.

## Implications for Future Work

Keep rule and reference responsibilities distinct. Extend declared load conditions and report evidence formats through their canonical definitions and validate backward compatibility.

## Verification

The full validator passed 874 checks and the unchanged offline suite passed 318 tests.
The instruction, context and deployment suites passed 87, 288 and 69 tests. Both clean
provider installations verify their owned objects. The four raw measurements meet
the half-baseline target with one engine and one baseline revision. The strict map
check accepts 178 rows across 137 changed sections.
[Measurement and installation evidence](../../docs/analysis/2026-12-02-context-tiering-measurement.md).

## References

- [Instruction tiering specification](../specs/completed/013-context-tiering.md)
- [Markdown workflows and no execution runtime](0001-task-unknown-markdown-only-no-runtime.md)
- [Naming and deployment contract](0029-task-011-instruction-contract-migration.md)
