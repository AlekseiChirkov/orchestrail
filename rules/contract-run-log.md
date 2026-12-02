---
description: Preserve nonblocking logging, canonical vocabulary and telemetry privacy.
load: always
---

# Run Log Contract

Each orchestrator writes machine-readable evidence for every pipeline step to improve workflows.
The log is telemetry about **the process**, never a copy of the work product.

Consumed by `/retro`. Produced by `/spec-run`, `/pipeline`, `/discovery`,
`/execution`, `/validation`, `/finalization`. Finalization dry-run emits no telemetry; ordinary invocation retains inherited run ownership and nonblocking logging.

## The one rule that outranks the rest

**Logging never blocks, delays, or alters a pipeline.** If the helper is missing, the log
store is unwritable, or a call fails, the pipeline continues unchanged and says nothing
beyond one line in its final report. `scripts/log-step.sh` is written to exit `0` on every error
path for exactly this reason. A workflow must never stop, retry, or ask the user because a
log write failed, and must never let a logging concern change a decision it would otherwise
have made.

## Field vocabulary

### Runtime vocabulary

| Runtime key | Canonical JSON value |
|---|---|
| `count.fields` | ["stops", "escalations", "decisions", "questions", "fix_tasks", "amendments", "files"] |
| `count.maximum` | "9007199254740991" |
| `hook.required` | ["session_id", "agent_id", "checkpoint_id", "span_start_ms", "span_end_ms", "timing_source", "boundary"] |
| `hook.identity_pattern` | "^[A-Za-z0-9][A-Za-z0-9._:-]{0,127}$" |
| `hook.timing_source` | ["hook"] |
| `hook.boundary` | ["session", "subagent"] |
| `hook.span_kind` | ["work", "waiting"] |
| `run-end.outcome` | ["completed", "stopped", "failed", "abandoned"] |
| `step.gate` | ["pass", "fail", "n-a", "needs-work", "ready"] |
| `step.outcome` | ["ok", "blocked", "failed", "skipped", "deferred"] |
| `step.promoted` | ["yes", "no"] |
| `step.synthetic` | ["batch-gate", "subtask", "dry-run"] |
| `step.tests` | ["red", "green", "n-a", "failed", "not-run", "pinned"] |

### Legacy normalization

| Runtime key | Canonical JSON value |
|---|---|
| `alias.gate.NEEDS_WORK_EXACT` | "needs-work" |
| `alias.gate.NEEDS_WORK_PREFIX` | "^NEEDS WORK([[:space:]:-].*)$" |
| `alias.gate.PASS` | "pass" |
| `alias.gate.escalated` | "fail" |
| `alias.outcome.completed` | "ok" |
| `alias.outcome.implemented` | "ok" |
| `alias.outcome.needs-work` | "failed" |
| `alias.outcome.restarted` | "failed" |

## What must never enter the log

- Source code, diffs, file contents, test output, or command output.
- Secrets, tokens, credentials, connection strings, or personal data.
- Requirement text, spec prose, or the content of a decision. The log records *that* three
  decisions were made and *that* one escalated — `state.md` and the ADR record what they were.
- Paths outside the project root and the log store.

`note` and `blocker` are one clause each. If a clause needs more than a line, the place for
it is `state.md`, and the log carries the pointer implicitly through `task`.

## Relationship to the existing state files

The log does not replace anything. `state.md` remains the resumable state, `progress.md`
remains the chronological narrative, and neither is derived from the log. The log is the
only one of the three that is **structured, cross-project, and cheap to aggregate**, and it
is the only input `/retro` reads.

Nothing in a pipeline may read the log to decide what to do next. It is write-only during a
run; the sole reader is `/retro`, after the fact.

## Logging interface

Resolve `ORCHESTRAIL_HOME` and `ORCHESTRAIL_LOG_ROOT` per `procedure-run-log`.
`contract_version` remains an optional `run-start` field; old events remain valid.
Native routing: `contract-run-log-routing`;
correlated arguments include `--session-id`, `--agent-id`, `--checkpoint-id`,
`--span-start-ms`, `--span-end-ms`, `--timing-source` and `--boundary`.

Use `contract-run-log-writes → ## Validation and writes`.
Find `invalid_lines` and `unavailable` in `procedure-run-log-lint → ## Read-only lint`.
`contract-run-log-values` covers `1.0`, `1e0`, `raw:`, `NEEDS WORKING`, and `unknown`.
