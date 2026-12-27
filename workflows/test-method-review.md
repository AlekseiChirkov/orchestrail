---
description: Return an independent testing assessment without changing session records.
phase: utility
step: "-"
reads:
  - "<source>/docs/testing-methods-v1.md"
writes: []
called_by:
  - "user"
  - "test-method-select"
  - "test-method-evidence"
  - "deliver-spec"
loads:
  schema_version: 1
  mandatory:
    - path: rules/contract-test-policy.md
    - path: rules/contract-test-method.md
---
Load the sources in `loads:` per `contract-loads → ## Runtime resolution`.

Invocation: `/test-method-review <task-dir> [<leaf>] --phase omission|red|evidence|inventory|candidate`

## Guard

Use the installed source of `docs/testing-methods-v1.md` and its helpers.
Use the coordinator’s verified mode and guide under `contract-test-policy → ## Authority`.
Receive only the phase packet. Never look up a record or inspect a checkout yourself.

## Reviewer report

Omit the leaf only for inventory. Refuse inventory or candidate outside
delivery. Use only the assigned packet. Never send a session request,
write state, read withheld material or perform the coordinator's work.
Report exposure immediately for replacement under
`contract-test-method → ## Reviewers`. Validate these inputs and return
the indicated fields exactly as the guide specifies.

| Phase | Inputs | Output |
| --- | --- | --- |
| omission | Accepted sources, affected boundaries, existing checks, scope digest only | Independent assessment with defect, effect, recovery, assertion, reason and triggers, plus challenge and omissions |
| red | Plan, frozen tests and fixtures, baseline, native report | Digest, verdict, reasons for every guarantee, including preservation |
| evidence | Plan, tested tree, native reports, manual results, faults | Digest, verdict, reasons for every guarantee |
| inventory | Ordered manifest, task invariants, plans, proposed prerequisites and deferrals | Verdict, reason, task_review |
| candidate | One guarantee, planned merge tree, native report or manual result, earlier impact | Digest, verdict, reason, impact for a prior guarantee. Omit digest on reuse |

Withhold author risks, assessments and new tests during omission. Exclude
Implementer reasoning from evidence and earlier reviewer reasoning from
inventory and candidate. Except for omission use `accept` or `hold`.
On hold return findings without approval. The coordinator copies reports
unchanged, adding verified actor and qualification, blindness for seals and
equivalence and eligibility for reuse.
