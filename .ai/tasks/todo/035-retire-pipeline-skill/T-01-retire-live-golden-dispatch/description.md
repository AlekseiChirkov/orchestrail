# Retire live dispatch of historical golden workflows

## Goal

Golden experiments preserve historical pipeline evidence and reject every executable retired selection before effects.

## Context

- Dependencies: —.
- Constraints: preserve historical identities and the existing approval and delivery gates.
- Reason: The retired workflow still identifies the shipped flat and quick evidence. Golden planning and execution share the resulting unit identity and existing offline data.
- Specification coverage: AC-10, AC-11, and AC-13.

## Scope

In scope: Live authorization, selection and plan reconciliation for experiments containing retired workflow entries.

Out of scope: Changes to fixture bytes, recorded digests, existing adapter authorization, or offline reporting.

Target files: scripts/golden_runner.py, scripts/golden_cases.py, tests/golden-runs.py

## Steps

1. Write focused tests for retirement, historical replay, and mixed experiments.
2. Reject selected retired live entries before preparing an experiment or adapter arguments.
3. Retain inert retired rows while preserving recorded imports and reject updates to old plans with retired adapter arguments.
4. Run the focused tests and the corresponding retained golden tests.

## Acceptance Criteria

- Given an otherwise eligible live selection resolving to a retired workflow, new runs, dry runs, retries and resumes reject it before experiment or adapter effects, including prefixed workflow names.
- Given a mixed approved plan, supported filtered live work alone dispatches and retired rows have null arguments. Recorded-only imports retain their existing identity and operation.
- Given an older plan containing retired adapter arguments, each update entry refuses without changing the plan, ledger or artifacts, and offline projections remain readable.

## Test Plan

- **Level:** integration
- **Scenarios:**
- Given an otherwise eligible live selection resolving to a retired workflow → new runs, dry runs, retries and resumes reject it before experiment or adapter effects, including prefixed workflow names.
- Given a mixed approved plan → supported filtered live work alone dispatches and retired rows have null arguments. Recorded-only imports retain their existing identity and operation.
- Given an older plan containing retired adapter arguments → each update entry refuses without changing the plan, ledger or artifacts, and offline projections remain readable.
- **Edge cases:** stale evidence, replay after interruption, unavailable tools, and ineligible input.
