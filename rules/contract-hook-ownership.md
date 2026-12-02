---
description: Preserve project attribution and exclusive checkpoint ownership.
load: on-demand
---

## Project activation and private ownership

Canonical registered roots are one per line in
`${XDG_CONFIG_HOME:-$HOME/.config}/orchestrail/projects`. Resolve dispatch and native
`cwd` against the most-specific canonical registered ancestor, independent of
registry order and duplicate entries. Compare on path-component boundaries and
support spaces. Unregistered projects exit immediately before reading transcripts,
private correlation or run-log state. The selected root must equal dispatch
metadata; a newly registered nested root cannot inherit a broader root's checkpoint.

Fresh report/dispatch schema versions use the exact JSON integer token `1`.
Private numeric values and acceptance receipt sequence numbers use canonical
unsigned decimal integer tokens (`0` or a nonzero digit followed by digits), bounded
by `count.maximum`. Validate original JSON tokens before numeric conversion;
fractional, exponent, negative and negative-zero encodings are invalid even when
jq would round them to an integer. Sequence numbers must also be positive.
Quoted strings are never treated as numeric tokens. Historical lint retains its
separate mathematical-integer compatibility; it does not broaden this fresh
protocol. Invalid cached numeric encodings cannot forward delivery or return
accepted status.

Private schema-version `1` records live beneath
`${XDG_STATE_HOME:-$HOME/.local/state}/orchestrail/hooks/`, with directory mode
`0700` and file mode `0600`. Store only explicit identity, project, start time,
expected skill, optional parent/waiting semantics, ownership, the frozen normalized
producer payload and any matching receipt. Never store conversation text. Revalidate cached payload identities, start, boundary,
kind, parent, result and end against the dispatch record before retry; validate any
accepted receipt before returning status. Corrupted state never selects another run.
Do not read historical event lines to attribute a completion.

`status --checkpoint ID` reads only this private correlation state and returns one
JSON object containing `state`, the dispatch tuple and a `receipt` only for
`accepted`. State transitions are serialized under the checkpoint lock:

- `pending` → `delivering`: freeze the first validated completion timestamp and
  complete normalized producer payload before attempting a correlated write.
- `delivering` → `accepted`: require a single acceptance receipt matching every
  tuple field and a positive integer sequence. Exit zero does not prove acceptance.
  Every retry forwards the identical frozen payload, including its original end
  timestamp; missing or mismatched receipts leave acceptance uncertain. Durable
  retries require the original native agent binding and unchanged outcome/tests/gate.
  Reject contradictory reports without forwarding. The first validated transcript
  evidence is retained by ownership, so an aged or rotated transcript is not rescanned.
- `pending` → `fallback` → `fallback-attempted`: validate all fallback arguments,
  claim ownership, then attempt one ordinary step with `note:"approximate"`.
  Late hooks cannot append after the claim. Ordinary persistence offers no receipt,
  so fallback never describes itself as accepted and is never attempted twice.

Use `fallback --checkpoint ID --step NAME --outcome VALUE` with optional `--tests`
and `--gate` when precise coverage is unavailable before delivery starts. Once
`delivering` begins, retry only the frozen correlated payload; never switch to a
legacy route. Process death, state-write failure, or a lost receipt can leave
persistence uncertain. Report that condition without inventing acceptance or
attempting another route. A closed run rejects late delivery and is never reopened.

Select prompt logging and suppressions through the canonical workflow contract:
`contract-run-log-routing → ## Workflow coverage and routing`.

`bash scripts/validate-contracts.sh --hook-adapter-only` runs the isolated native
adapter fixtures, including concurrent delivery, exact attribution and fallback
ownership, without touching real settings or logs.
