## Goal
The knowledge base records the refined task-directory-names specification as delivered, and every existing check that reads those records still passes.

## Context
- Dependencies: none
- Constraints: documentation only; no change to workflows, rules, scripts or templates; English only; no planning identifiers or tool attribution in committed text; project knowledge follows the repository tracking policy.
- Reason: the single unit of work; the specification file itself is already refined and reviewed.

Off-limits: `workflows/`, `rules/`, `scripts/`, `templates/`, `tests/`, the frozen validator inventory, and the text of the specification file.

## Scope
- **In scope:** the roadmap entry for the specification in `.ai/specs/README.md`, the active-work line in `.ai/memory/state.md`, and one appended session entry in `.ai/memory/progress.md`.
- **Out of scope:** any behavior change, new ADR, spec rewording, closure of other tasks.
- **Target files:** `.ai/specs/README.md`, `.ai/memory/state.md`, `.ai/memory/progress.md`

## Steps
1. Update the roadmap entry in `.ai/specs/README.md` under "Project task directory conventions" to state that the specification is refined with numbered requirements and acceptance criteria, keeping the link target unchanged.
2. Update the active-work line for the specification in `.ai/memory/state.md` to state the refined, independently reviewed status, in English, without internal identifiers.
3. Append a dated session entry to `.ai/memory/progress.md` describing the refinement, the review result and the delivery.
4. Run `bash scripts/check-spec-draft.sh` and `bash scripts/validate-contracts.sh` and confirm no new failure compared with the starting tip.

## Acceptance Criteria
- `.ai/specs/README.md` still links `033-project-task-directory-names.md` and its entry says the specification is refined.
- `.ai/memory/state.md` has exactly one line linking the specification and it states the refined status.
- `.ai/memory/progress.md` ends with one new entry dated 2026-12-16 that names the specification.
- `bash scripts/check-spec-draft.sh` prints `[PASS] spec-draft review contract`.
- `bash scripts/validate-contracts.sh` reports no failure that is absent at the starting tip.

## Test Plan
- **Level:** none
- **Scenarios:**
  - Each criterion is verified after the change by reading the three records and running the two existing check scripts; no new executable behavior is introduced.
- **Edge cases:** link targets unchanged; no duplicate state line.
- **Justification (only when Level is none):** unit — no function or module is added or changed; integration — no component interaction changes; contract — no interface, schema or rule text changes (the specification file is frozen input, not an altered contract); smoke — the two existing check scripts are run as verification of the records, and a new smoke check for prose records would assert nothing beyond the text edit itself. The change is documentation and project-knowledge records only.
