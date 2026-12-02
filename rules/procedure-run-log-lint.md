---
description: Inspect historical telemetry without changing its contents.
load: on-demand
---

## Read-only lint

Invoke `scripts/log-step.sh lint [<run-id>|--all]`. No argument means `--all`.
Select all `runs/*.jsonl`, including active runs, or every `*-<run-id>.jsonl` match;
selection does not depend on active metadata. Report no matches without failing.
Visit filenames lexicographically and physical lines in ascending line order.
Never rewrite JSONL, digests, or metadata, and never create an absent log store.

Every line must contain exactly one JSON object. Validate `event`; common `ts`,
`run_id`, `seq`, `pipeline`, `flow`; step `step` and `outcome`; run-end `outcome`;
and any supplied enum/count from the vocabulary tables. Required flow is nonempty.
Counts, sequence, duration, optional `ts_ms` and any span endpoints must be
mathematical nonnegative JSON integers within the bound. When any correlation field
is present, require the complete `hook.required` set on a step and validate identity
strings, interval order, hook enums, self-parenting and unknown-step attribution.
Historical records may omit all correlation fields and `ts_ms`. Other optional
fields retain their current meanings. Recognizable legacy aliases are violations,
not normalized historical data.

Stdout is newline-delimited JSON with one object per field violation:
`{"kind":"violation","file":"<path>","line":2,"field":"tests","code":"invalid-enum"}`.
Keys are stable and raw values never appear. Codes are `invalid-json`,
`invalid-object`, `missing-field`, `invalid-type`, `invalid-enum`,
`invalid-integer`, `empty-flow`, `invalid-correlation`, `invalid-id`,
`invalid-interval`, `self-parent`, and `ambiguous-unknown`.

Every invocation ends with exactly one summary object:
`{"kind":"summary","status":"ok","files":2,"lines":9,"invalid_lines":1,"violations":2}`.
`invalid_lines` counts distinct file/line pairs; `violations` counts individual issues.
`files` and `lines` count examined files and lines, excluding unreadable attempts.
Status is `ok`, `partial`, or `unavailable`; an empty corpus is `ok` with zeros.
Missing jq or unreadable files warn on stderr and report `unavailable` or `partial`,
never an apparently clean unchecked corpus. Lint requires jq; ordinary legacy
writes still support the optional-jq fallback. Lint exits zero even with violations.

`bash scripts/validate-contracts.sh --run-log-contract-only` checks the canonical
runtime tables without running unrelated smoke tests. The default validator includes
the same gate, and either mode exits nonzero on drift with the affected field named.
