---
description: Classify every open finding against unchanged intent.
load: on-demand
---

## Classification

Classify conservatively: when you cannot show that a finding is local, use contract-divergence.

Only the active Validator writes `<task>/repairs/drafts/<leaf_id>.classification.json` after publishing NEEDS WORK. Replace the draft for a new verdict. Bind the sequence and SHA-256 of exact immutable review file bytes. The Orchestrator passes that review and `--draft` to classify. Include every field below, with null for unused reproduction test or check.

```json
{"schema_version": 1, "kind": "repair_classification_draft", "leaf_id": "T-03",
 "review": {"seq": 2, "file_sha256": "sha256:…"},
 "findings": [{"finding": "T-03/F1", "class": "local-defect",
   "reproduction": {"kind": "failing-check", "test": null, "check": "test"},
   "expected": "parse_amount returns Decimal('1.50') for '1.5'", "question": null}]}
```

| Field | Rule |
|---|---|
| `findings[].finding` | Every id with status `open` in the record, exactly once, in record order |
| `class` | `local-defect`: wrong behaviour inside the leaf's files under an unchanged contract; `test-missing`: an unchanged criterion lacks a test; `missing-context`: the fix depends on a fact that exists in project artifacts but not in the leaf contract; `test-basis`: a frozen test is wrong or would have to change; `infrastructure`: an environment, tool or network failure without a proven code defect; `contract-divergence`: architecture, an ambiguous criterion, an interface or shared contract; `hard-stop`: security, data integrity, Off-limits or an invariant |
| `reproduction.kind` | `frozen-test` (a named frozen test fails; `test` = `<path>::<name>`; it *exists* when `path` is in the frozen set and the file exists; the name is not checked), `failing-check` (the record finding's `check` is non-null and names `check`), `new-test` (a new failing test must precede the fix), `coverage` (a new test closes a coverage gap and may pass), `inspection` (no executable form) |
| `expected` | Non-empty single line: the correct behaviour and its source (criterion or finding) |
| `question` | Non-empty single line iff `class` is `missing-context`, else `null` |

Permitted reproduction kinds by class and test mode:

| Class | `ordinary` | `pre-tdd` | `characterize` | `n-a` |
|---|---|---|---|---|
| `local-defect`, `missing-context` | `frozen-test`, `failing-check`, `new-test` | `failing-check`, `new-test` | `frozen-test`, `failing-check` | `failing-check`, `inspection` |
| `test-missing` | `coverage` | `coverage` | none (ineligible) | none (ineligible) |
| any other class | — (ineligible) | — | — | — |

Do not override eligibility, owner decisions, scope or a missing review. Submit every missing-context question before reserving. Save only cited answers in `repairs/context/<next_attempt_id>.json` and supply `--context-answers`. An uncited answer follows the Class B stop. Reclassify a rejected review before considering escalation.
