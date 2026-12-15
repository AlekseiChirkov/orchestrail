## Goal
`inspect` and `prepare` report accepted retroactive bindings in `retroactive_bindings` (empty list when none), `prepare` records them in the journal with composite id, decision id, digest and provenance, and the trust limitations state that the verdict predates the binding and was not re-verified.

## Context
- Dependencies: T-03a
- Constraints: Existing result fields are unchanged; the journal entry additionally keeps project root, task name and the decision revision so later commands and the archive audit work without re-supplied evidence; journal schema validation in `scripts/finalization_archive.py` must accept the new optional field; no migration of existing journals.
- Reason: One component: output and persistence of accepted retroactive bindings in the coordinator.

Off-limits: Native-mode tasks gain no retroactive binding; no existing specification, task description or archived record is edited; the validator's frozen check inventory (`scripts/validate-contracts.sh`) and the test set definition are unchanged; git-rails hook behaviour and branch and pull-request deletion rules are unchanged; no criterion is executed by the helper (only `git` subprocesses); `.ai/tasks/todo/task-029-*`, `.ai/context/finalization/` and `.claude/` are not touched.

## Scope
- **In scope:** `retroactive_bindings` in `response`, persistence in `prepare`, carry-over on later commands, the trust limitation text, and tests.
- **Out of scope:** Authorization logic (T-03a, T-03b), archive audit lookup (T-03d), workflow text.
- **Target files:** scripts/phase-finalize.py, scripts/finalization_evidence.py, scripts/check-phase-finalize.py

## Steps
1. Write tests in `scripts/check-phase-finalize.py`: `inspect` lists `{composite, decision, subject_digest}`, a task without retroactive bindings reports `[]`, `prepare` writes the journal list with composite id, decision id, digest and provenance, a later command without evidence still reports it from the journal, and the trust limitations contain the not-re-verified statement.
2. Run them with the Docker command and observe failures for the right reason.
3. Expose the accepted bindings from the helper's assessment to `phase-finalize.py` and add the field to `response`.
4. Persist the journal list in `prepare` and read it back on later commands; extend journal validation to allow the field.
5. Add the trust-limitation line to the rebuilt limitations list.
6. Run the whole finalization suites green.

## Acceptance Criteria
- Given a recorded-repository composite with a recorded complete verdict, no binding and a valid owner decision, when the helper runs `inspect`, then it lists the binding in `retroactive_bindings` (AC-08, REQ-13).
- Given an accepted retroactive binding, when `prepare` creates the journal, then the journal's `retroactive_bindings` holds the composite id, decision id, digest and provenance text (AC-13, REQ-16).
- Given an accepted retroactive binding, when the helper result is produced, then its trust limitations include a statement that the verdict predates the binding and was not re-verified (AC-14, REQ-17).

## Test Plan
- **Level:** unit and integration; run `docker run --rm --entrypoint bash -v "/Users/alekseichirkov/Documents/Pet-Projects/orchestrail":/src:ro orchestrail-035-verifier:local -c 'git config --global --add safe.directory "*"; cp -a /src /work && cd /work && python3 scripts/check-phase-finalize.py'`
- **Scenarios:**
  - inspect with binding -> list entry
  - inspect without binding -> `[]`
  - prepare -> journal holds composite, decision, digest, provenance
  - trust_limitations contains the statement
- **Edge cases:** Journal without the field (older journals), repeated prepare, adopted preexisting archive, several composites.
