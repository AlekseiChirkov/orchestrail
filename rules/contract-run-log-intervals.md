---
description: Authenticate correlated event identities and receipt-confirmed intervals.
load: on-demand
---

## Correlated hook intervals

Use the ordinary `step` command with all fields in `hook.required` together:

```bash
bash "$ORCHESTRAIL_HOME/scripts/log-step.sh" step --run "$run_id" \
  --step "$skill" --outcome ok --session-id "$session_id" --agent-id "$agent_id" \
  --checkpoint-id "$checkpoint_id" --span-start-ms "$started_ms" --span-end-ms "$ended_ms" \
  --timing-source hook --boundary subagent
```

The CLI uses hyphens; stored JSON uses the underscore names in `hook.required`.
All identity strings must match `hook.identity_pattern` (1–128 ASCII letters,
digits, dots, underscores, colons or hyphens, starting with a letter or digit).
Any correlation field, including either optional field below, requires the entire
required set. The explicit run ID always selects active metadata; never select a
newest run or read historical events to discover attribution.

- `--span-start-ms` and `--span-end-ms` are executable clock stamps in Unix
  milliseconds, using the same canonical decimal syntax and inclusive bound as
  counts. End must be at least start; zero-length intervals are valid. The adapter
  stamps dispatch and completion; a model must never supply measured times.
- `--boundary session|subagent` names the observed boundary. `--step unknown` is
  permitted only for `session` with `agent_id` equal to `session_id`; the adapter
  must first establish that this session has one unambiguous active attribution.
- `--parent-checkpoint-id` optionally identifies a parent in the same run and
  session. A checkpoint is unique within that run/session, including across agents.
  Self-parenting is invalid. Parent completion may arrive later; the producer does
  not invent or require a historical parent event.
- `--span-kind work|waiting` optionally classifies observed elapsed activity or
  explicit waiting, defaulting to `work` on a correlated event. Work is elapsed
  activity, never CPU usage. Missing historical `span_kind` means `work` only when
  an otherwise valid correlated interval is present; gaps alone never imply waiting.

Every new event carries executable `ts_ms` in Unix milliseconds alongside legacy
`ts`. Start and end `ts_ms` supply precise run boundaries. Historical records may
omit it. Explicit span endpoints are authoritative for interval arithmetic;
correlated `duration_s` is their nonnegative difference rounded down to seconds.
Ordinary calls retain their existing since-last-write `duration_s` behavior.
Acceptance order sets `seq`; earlier-ending intervals may arrive after later ones.

Correlated writes require `jq`, `flock`, and the coreutils `truncate` command.
Unavailable dependencies warn and return no receipt. Workflow fallback selection
follows `contract-run-log-routing → ## Workflow coverage and routing`; a delivering checkpoint cannot
switch routes merely because a receipt is unavailable.
Legacy writes still work without jq; when flock is available, all step and close
writers acquire the same bounded per-run lock on the existing event file. Active
metadata is rechecked after locking. No historical content is read for correlation.

A successful correlated write prints exactly one JSON receipt, for example:

```json
{"kind":"accepted","run_id":"a1b2c3d4","session_id":"session-a","agent_id":"worker-a","checkpoint_id":"checkpoint-a","seq":1,"duplicate":false}
```

Match all four identity fields and a positive integer `seq` before treating a
checkpoint as accepted. Exit zero alone never proves acceptance. An identical retry
returns the original sequence with `duplicate:true` and appends nothing. A changed
normalized payload, including a different agent for the same run/session/checkpoint,
warns with no receipt or mutation. Equivalent omitted and explicit `span_kind work`
values are the same delivery. Deduplication reads only private active metadata and
lasts while the run remains active; delivery after close is rejected.

Validate before mutation, prepare complete receipt metadata, append the event under
the lock, then replace active metadata atomically before printing the receipt. A
recoverable append or metadata replacement failure emits no receipt and rolls back
that attempt's appended bytes so ordinary retry can persist one event. This is not
crash-proof exactly-once storage: process death, disk failure during rollback, or
partial operating-system writes can leave uncertain persistence. Do not infer a
receipt from such failures or repair history during attribution.
