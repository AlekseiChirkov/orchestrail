---
description: Compare matched testing methods with a durable private ledger.
phase: utility
step: "-"
reads:
  - "<source>/docs/testing-methods-v1.md"
  - "*"
writes:
  - "*"
called_by:
  - "user"
loads:
  schema_version: 1
  mandatory:
    - path: rules/contract-test-policy.md
    - path: rules/contract-test-method.md
---
Load the sources in `loads:` per `contract-loads → ## Runtime resolution`.

Invocation: `/test-method-pilot <config> --ledger <path>`

## Guard

Use the installed source of `docs/testing-methods-v1.md` and its helpers.
Follow `contract-test-policy → ## Authority`. Never infer a verified delivery
from a task path. Hold a missing prerequisite and report the first refusal.

## Comparison

Use only an authorized protocol and budget. This comparison grants no
candidate or rollout approval. Preserve the supplied configuration bytes.
Use `python3 <source>/scripts/testing-pilot.py <config> --ledger <path> <operation>`
with one JSON argument object on stdin. Start or resume by replaying the
same private ledger. Stop on changed inputs or a damaged row.

Run each matched arm through `begin`, `seal` with base64 test bytes,
and `finish`. Use `recover` for an interrupted arm and `report` with `{}`
for the comparison. Require exit zero and `ok: true` each time. Keep the
optional short panel separate from full-risk results and report the
helper's comparability, tasks, totals and limitations unchanged.
