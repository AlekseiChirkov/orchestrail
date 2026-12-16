## Goal
The coding principles define the three criterion kinds and the marker syntax, the specification template shows them, the `/spec-draft` readiness gate requires no unmarked snapshot pattern, and the `/discovery-decompose` composite guidance requires each integration criterion to declare its kind.

## Context
- Dependencies: T-01a
- Constraints: Canonical definition lives once in `.ai/principles/coding.md` under `### Acceptance criterion kinds`; other files reference it with `file -> ## Section` cross-references; every file is English; text added to the template must pass the new check.
- Reason: One component: authoring and gate text, verified by anchor and phrase assertions.

Off-limits: Native-mode tasks gain no retroactive binding; no existing specification, task description or archived record is edited; the validator's frozen check inventory (`scripts/validate-contracts.sh`) and the test set definition are unchanged; git-rails hook behaviour and branch and pull-request deletion rules are unchanged; no criterion is executed by the helper (only `git` subprocesses); `.ai/tasks/todo/task-029-*`, `.ai/context/finalization/` and `.claude/` are not touched.

## Scope
- **In scope:** The `### Acceptance criterion kinds` section (invariant, pinned, measured definitions and marker syntax), a template example in `templates/spec.md`, the phrase `no unmarked snapshot pattern` in the `/spec-draft` readiness gate, the phrase `declares its kind` in the `/discovery-decompose` composite guidance, and anchor tests in `scripts/check-lint-instructions.py`.
- **Out of scope:** The check implementation (T-01a), `/composite-validation` text (T-04a), records, edits to existing specifications.
- **Target files:** .ai/principles/coding.md, templates/spec.md, workflows/spec-draft.md, workflows/discovery-decompose.md, scripts/check-lint-instructions.py

## Steps
1. Add anchor tests to `scripts/check-lint-instructions.py` asserting the heading `### Acceptance criterion kinds` in the coding principles, the phrase `no unmarked snapshot pattern` in `workflows/spec-draft.md`, the phrase `declares its kind` in `workflows/discovery-decompose.md`, and that the template contains a marker example that the T-01a check accepts.
2. Run the new tests and observe them fail for the missing anchors.
3. Write `### Acceptance criterion kinds` in `.ai/principles/coding.md` with the three kinds, the marker syntax, the measured-record path rule and the creation-time check scope, stating the canonical definition once.
4. Add the readiness-gate check to `workflows/spec-draft.md` and the kind declaration requirement to the composite criteria guidance of `workflows/discovery-decompose.md`.
5. Add a short criteria-kind note with a marked example to `templates/spec.md`.
6. Grep `docs/USAGE.md`, `docs/PIPELINE.md` and `templates/` for readers of the acceptance-criteria contract and update them in the same change; run the instruction suite and lint green.

## Acceptance Criteria
- Given the coding principles, the readiness gate, the decomposition guidance and the template, when the instruction suite reads them, then `### Acceptance criterion kinds`, `no unmarked snapshot pattern` and `declares its kind` are present and the template passes the check (AC-07, AC-12 partial, REQ-04, REQ-09).
- Given the instruction suite and lint run over the changed files, when they run, then no failure is reported.

## Test Plan
- **Level:** contract; run `docker run --rm --entrypoint bash -v "/Users/alekseichirkov/Documents/Pet-Projects/orchestrail":/src:ro orchestrail-035-verifier:local -c 'git config --global --add safe.directory "*"; cp -a /src /work && cd /work && python3 scripts/check-lint-instructions.py && python3 scripts/lint-instructions.py'`
- **Scenarios:**
  - Anchor heading, readiness phrase and decomposition phrase present -> pass
  - Template example marker accepted by the T-01a scanner -> pass
  - Removing any anchor in a fixture copy -> the anchor test fails
- **Edge cases:** Anchor text wrapped across lines, template placeholders, cross-reference syntax validity.
