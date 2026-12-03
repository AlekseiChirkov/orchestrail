## Goal
The five check-running workflows tell workers to run eligible checks through the capture helper, read previews and cite OUTPUT references by one new on-demand output rule that each of them declares as a mandatory load.

## Context
- Dependencies: T-04 (the rule's `run`, `read` and `verify` instructions name delivered behaviour), T-05 (registered projects accept the wrapper form the rule prescribes).
- Constraints: spec 016 C-4 (rule text verbatim: front matter, three sections, nine anchored lines, S1–S5, nothing else, at most 700 words by `len(text.split())`), C-5 rows 1a–5 and the shared Reading output/Evidence sentence (insertions only; every existing sentence, anchor and frozen-check line retained), REQ-54 section-selected `loads:` entries under the delivered `contract-loads → ## Schema` grammar; spec 017 is not delivered, so rows 3a and 5 use spec 016's own text (REQ-51, REQ-53); spec 011 placement (kind `contract`, `load: on-demand`, no `docs/name-map.json` row, no `new`-list or `path_changes` amendment); `scripts/measure-context.sh check` must report no `rule-unreachable` or `textual-load-undeclared` finding, which is why the rule and its first loads land together; exact lines pinned by `scripts/check-context-tiering.py` (`test_delivered_form_citations_preserve_tdd_review_and_handoff_markers`) and `scripts/validate-contracts.sh` must remain whole lines.
- Closed inventories: `scripts/check-lint-instructions.py` enumerates the rule set exactly (around lines 1147 and 1685). Add `contract-output` to both expectations additively and record the change as a Description Amendment, as the reusable-context delivery did for `contract-context`; change no other assertion.
- Size stop: if any required text would push the rule over 700 words or a cited section over an applicable limit, stop and return the conflict to the specification through `/spec-sync` (C-4); never shorten, move or paraphrase an obligation.
- Reason: the rule and its workflow citations are one instruction-contract component with its own text-contract acceptance cluster.

Off-limits: no change to `scripts/validate-contracts.sh` or any file under `tests/`; no change to `workflows/spec-run.md` or the orchestration and checkpoint rules owned by the orchestrator-overhead specification; no workflow sentence removed or reworded; no status vocabulary, protected section, stop or test-first change.

## Scope
- **In scope:** new `rules/contract-output.md`; the C-5 insertions and `loads:` entries in `workflows/atomic-execution-tests.md`, `workflows/atomic-execution-implement.md`, `workflows/atomic-validation-check.md`, `workflows/bugfix.md`, `workflows/composite-validation.md`, including the `tdd: red output` line in both `/atomic-execution-tests` block templates; additive rule-inventory expectations in `scripts/check-lint-instructions.py`; text-contract suite cases.
- **Out of scope:** documentation, knowledge base and ADR (T-07); staged deployment gate (T-07); spec 017's replacement sentences.
- **Target files:** `rules/contract-output.md`, `workflows/atomic-execution-tests.md`, `workflows/atomic-execution-implement.md`, `workflows/atomic-validation-check.md`, `workflows/bugfix.md`, `workflows/composite-validation.md`, `scripts/check-lint-instructions.py`, `scripts/check-capture-output.py`

## Steps
1. Write `rules/contract-output.md` with exactly the C-4 front matter, the sections `## Capture`, `## Reading output` and `## Evidence`, the nine anchored lines verbatim one per line, and S1–S5 verbatim as separate paragraphs under their named sections.
2. Apply C-5 rows 1a–1e to `/atomic-execution-tests` Step 4 items 1 and 2, characterization item 1, both fenced templates (a last line aligned with `tdd: red digest`) and `## Report`, plus the shared Reading output/Evidence sentence after the first Capture instruction.
3. Apply C-5 row 2 to `/atomic-execution-implement` `## Final Verification` as a new paragraph after item 5, plus the shared sentence.
4. Apply C-5 rows 3a and 3b to `/atomic-validation-check` step 5 and the `green` TDD check, plus the shared sentence.
5. Apply C-5 rows 4a–4f to `/bugfix` Steps 1, the `## Reproduction` block note, 3, 4 and 5, plus the shared sentence, preserving the reproduction guard, justified `level: none`, observed-outcome and non-runtime clauses.
6. Apply C-5 row 5 to `/composite-validation` `## Context Bootstrap`, plus the shared sentence.
7. Declare `rules/contract-output.md` in each workflow's `loads.mandatory` with exactly the cited sections as a `sections` JSON array.
8. Add `contract-output` to the two closed rule inventories of `scripts/check-lint-instructions.py`.
9. Add the AC-31–AC-33 text-contract cases to the suite (whitespace-normalized comparison, anchor retention, one-word-changed fixture failing).
10. Run the suite, `bash scripts/measure-context.sh check --root .`, `python3 -I scripts/lint-instructions.py`, `python3 -I scripts/check-lint-instructions.py`, `python3 -I scripts/check-context-tiering.py` and `python3 tests/workflow-instructions.py`.

## Acceptance Criteria
- AC-01 (spec AC-31): `rules/contract-output.md` has front matter with exactly `description:` and `load: on-demand`, the three sections, each of the nine C-4 lines and S1–S5 verbatim on its own line, and at most 700 words by `len(text.split())` over the whole file; a fixture copy with one word changed in the `Search:` line fails the case.
- AC-02 (spec AC-32): after joining lines and collapsing spaces, the five workflows contain the shared Reading output/Evidence sentence, every C-5 resulting text (rows 3a and 5 as spec 016's text while spec 017 is undelivered) and every C-5 anchor; `/atomic-execution-tests` shows the `tdd: red output` line in both block templates; `python3 tests/workflow-instructions.py` reports no missing canonical section.
- AC-03 (spec AC-33): each of the five workflows declares `rules/contract-output.md` in `loads.mandatory` with exactly the sections it cites, and `bash scripts/measure-context.sh check --root .` reports no finding.
- AC-04: `python3 -I scripts/lint-instructions.py`, `python3 -I scripts/check-lint-instructions.py` and `python3 -I scripts/check-context-tiering.py` exit 0, and `git diff --name-only <base_commit>..HEAD -- scripts/validate-contracts.sh tests/` is empty.

## Test Plan
- **Level:** contract — text contracts of the rule and workflows asserted by the standalone suite, the context meter and instruction lint.
- **Scenarios:**
  - AC-01 → front matter, section and verbatim-line assertions; word count; mutated-fixture failure.
  - AC-02 → normalized containment of every C-5 text and anchor; template line presence; workflow-instructions check.
  - AC-03 → `loads:` parse with section sets; meter check without findings.
  - AC-04 → standalone lint and context suites pass; frozen-path diff empty.
- **Edge cases:** line wrapping inside inserted sentences, quotes and arrows in verbatim lines, duplicate section declarations, rule word count at the limit, a workflow citing a section it does not declare.
