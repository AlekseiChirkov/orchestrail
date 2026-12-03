---
description: Limit checkpoint deltas to their role and declared composite ownership
load: on-demand
---

## Operation policy

Own leaf means the message's leaf. Own composite means the block whose actual `children:`
list contains that leaf; an identifier's spelling proves no membership. Check this policy
before `contract-delta-operations → ## Delta operations` idempotence.

| Checkpoint / role | Allowed operations and transitions |
|---|---|
| `red`, `pinned` / implementer | none |
| `green` / implementer | `plan-status` own leaf `not-started`/`in-progress` → `done`; own composite from `not-started`, `in-progress`, `done`, `blocked` to `in-progress`, `done`, `blocked`; `block-field` own composite `rollup` (any vocabulary value → any) and `blocker`; `block-notes-append` own composite; `request`. |
| `review` / validator | `plan-status` own leaf `done` → `reviewed` for `DONE`, or `done` → `blocked` for `NEEDS WORK`; own composite `done`/`in-progress` → `reviewed` only when preceding operations leave `integration-validation: complete`, and `reviewed`/`done` → `in-progress`; `block-field` own composite `integration-validation` (any vocabulary value → any, including reverting to `not-started`), `rollup` (any vocabulary value → any) and `blocker` (any text → any); `block-notes-append` own composite; `section-append` for own leaf's Improvement Proposals or own composite's Integration Issues; `request`. |

An unlisted operation/target is `op-not-allowed`; an unlisted transition is
`transition-not-allowed`. When `from` equals `to`, allow the transition whenever the operation,
target and field are allowed for that checkpoint; then check idempotence against current bytes.
Use the status vocabularies in `contract-phases → ## Canonical Status Formats`.

Always reject as `protected-field`: any leaf block field, git fields, `children:`, any block
or row other than own leaf and own composite, or removal of any line. Free-text changes stay
subject to the existing shared-file ownership and report-evidence gates.
