# state-archive — task-013-context-tiering

Archived after discovery: complete.
Read by Validation-phase workflows when full context is needed.
Do not edit manually.

## Archived Task Analysis

### Goal

Make instruction loads explicit and verifiable, deploy an on-demand reference tier, and require compact atomic reports backed by exact evidence. Halve mandatory instruction words for both measured execution workflows on each supported harness while preserving existing obligations and verification.

### Affected Parts

- Instruction front matter, resolution, measurement, evidence and obligation validation.
- Workflow load declarations, atomic reports, top-level rule splits and always-on declarations.
- Reference-skill ownership, staged and live deployment preflights, frozen-check source paths and offline acceptance evidence.

### Codebase Analysis

- `scripts/lint-instructions.py` owns front-matter fields and executable references. The new declaration parser must be shared with the meter without changing unrelated metadata behavior.
- `scripts/deploy-skills.py` enumerates the top-level instruction sources and records deployed ownership and source revision.
- `scripts/sync.sh` runs contract and finalization validation ahead of provider and hook changes. The new gate belongs after those validations on both paths.
- `scripts/validate-contracts.sh` uses frozen expressions and existing path masks. Grouped assertions must continue to read the complete section they check, and contract-change entries keep their current targets.
- `tests/fixtures/validator-runtime/inventory-amendment.json` uses schema 2. `tests/golden-runs.py` supplies the separate offline suite.
- `rules/contract-git-flow.md` contains the safety table, owner approvals and stack contract. Its current section boundaries feed frozen readers.
- Files read: 7/12 (4 entry-points, 3 deeper).

### Open Questions

None requiring an owner decision. The safety table and frozen readers must be verified together during the rule split. Q-08 supplies a default.


## Archived Solution Design — Variants

1. Share declaration parsing with instruction lint and place the read-only graph, measurement and evidence interface behind a standalone command. Preserve a genuine staged baseline and separate policy splits by consumer. This keeps normal workflow loading independent of the optional helper, with some complexity in verifying old paths.
2. Teach the instruction linter to select and record every workflow closure and migrate the deployment contract with it. This would centralize validation but couple distinct source- and evidence-validation responsibilities and expand the reference lint surface.
3. Duplicate the parser in the meter and the linter. This would avoid cross-script imports but leave overlapping grammars free to disagree under deployment.


## Archived Solution Design — Rejected

Do not duplicate the grammar because the same metadata must pass both entry points. Keep execution and evidence outside the linter because ordinary instructions need no new mandatory runtime.
