## Goal
The repository records the change: the provisional decision record (already indexed with a title containing `delivery-bound`) updated to the implemented behaviour, current architecture memory, and the specification index.

## Context
- Dependencies: T-01, T-04
- Constraints: The record keeps its number and status Provisional (promotion belongs to the validation phase); records contain no planning identifiers; `.ai/memory/architecture.md` is updated only for the changed contract surface; documentation counts are refreshed in the same change.
- Reason: One component: knowledge records, verified by an anchor test.

Off-limits: Native-mode tasks gain no retroactive binding; no existing specification, task description or archived record is edited; the validator's frozen check inventory (`scripts/validate-contracts.sh`) and the test set definition are unchanged; git-rails hook behaviour and branch and pull-request deletion rules are unchanged; no criterion is executed by the helper (only `git` subprocesses); `.ai/tasks/todo/task-029-*`, `.ai/context/finalization/` and `.claude/` are not touched.

## Scope
- **In scope:** update of the existing provisional ADR (number 0048), architecture memory paragraphs for the helper option, journal field and instruction check, `.ai/specs/README.md` row, `docs/USAGE.md` or `docs/PIPELINE.md` readers, and an anchor test.
- **Out of scope:** Coverage baseline (T-06), code and workflow text.
- **Target files:** .ai/adr/index.md, .ai/memory/architecture.md, .ai/specs/README.md, docs/USAGE.md

## Steps
1. Add instruction-suite tests in `scripts/check-lint-instructions.py` asserting that the architecture memory names the `--composite-revision` option, the journal field `retroactive_bindings` and the criterion-kind check, that the specification index row for the specification exists, and (characterization, already green) that `.ai/adr/index.md` holds a row whose title contains `delivery-bound`.
2. Run them with the Docker command and observe the architecture-memory and specification-index tests fail for missing text, while the ADR-row characterization passes because the provisional record was written at design time.
3. Update the provisional decision record in place (the implemented behaviour, related files, alternatives) without changing its number; leave its status for the validation phase to promote, and keep its index row.
4. Update `.ai/memory/architecture.md` (finalization helper option, journal field, instruction check, inventory counts) and `.ai/specs/README.md`.
5. Grep `docs/` for readers of the changed contract and update them; run the instruction suite and the lint green.

## Acceptance Criteria
- Given `.ai/adr/index.md`, when the instruction suite reads it, then it contains an ADR row whose title contains `delivery-bound` (AC-12, REQ-15).
- Given the architecture memory and specification index, when read, then they describe the helper option, the journal field and the instruction check (REQ-15).

## Test Plan
- **Level:** contract; run `docker run --rm --entrypoint bash -v "/Users/alekseichirkov/Documents/Pet-Projects/orchestrail":/src:ro orchestrail-035-verifier:local -c 'git config --global --add safe.directory "*"; cp -a /src /work && cd /work && python3 scripts/check-lint-instructions.py && python3 scripts/lint-instructions.py'`
- **Scenarios:**
  - ADR row present with a title containing `delivery-bound` -> pass
  - Architecture memory names the new option and field -> pass
- **Edge cases:** Index table format, link validity, numbering collision.
