---
description: Write nonblocking lifecycle telemetry through the shared helper.
load: on-demand
---

## Contract version

`contract_version`: optional string on `run-start`, read from the root `VERSION`
file beside the logging helper in the workflow source checkout. Record its current
numeric `major.minor.patch` value. If VERSION is absent, unreadable, empty, or malformed,
omit the field and continue logging. Older events without `contract_version` remain
valid; readers accept its absence. Other event fields keep their existing meaning.

## Where the log lives

```
$ORCHESTRAIL_LOG_ROOT            # if nonempty — used verbatim
<helper-directory>/logs/    # otherwise, relative to scripts/log-step.sh
  runs/
    <ISO-timestamp>-<pipeline>-<run-id>.jsonl   # append-only, one JSON object per line
    <ISO-timestamp>-<pipeline>-<run-id>.md      # human-readable digest, written at run-end
  .active/<run-id>                              # open-run metadata; removed at run-end
  .gitignore                                    # `*` — the store is never committed
```

The store is **central and cross-project**: runs from every repository land in one place,
because the question the log answers ("what should change in the workflows?") is only
answerable across projects. Set `ORCHESTRAIL_HOME` to the shared workflow checkout in every consuming environment
so all workflows resolve the same helper and default store. `ORCHESTRAIL_LOG_ROOT` can select
another shared store; never substitute the current consumer project directory.

The store is local telemetry. It is not committed, not synced by `scripts/sync.sh`, and not copied
into a project.

## How a pipeline logs

Three calls, all through `scripts/log-step.sh` via the shell. **Agents never hand-write a JSON
line** — the helper stamps the time and derives every duration from its own previous write.
A duration written by a model is a guess, and a guessed number in a metrics store is worse
than a missing one.

Resolve the helper from the configured `ORCHESTRAIL_HOME` checkout. If that variable is
unset or the helper is not executable, skip logging for the whole run and note that once
in the final report. Keep the resolved `LOG_HELPER` and `RUN_ID` for all three calls.

**1 — At the start of the pipeline, before its first step (`scripts/log-step.sh run-start`):**

```bash
LOG_HELPER="${ORCHESTRAIL_HOME:+$ORCHESTRAIL_HOME/scripts/log-step.sh}"
RUN_ID=""
if [ -x "$LOG_HELPER" ]; then
  RUN_ID=$("$LOG_HELPER" run-start \
  --pipeline discovery \
  --project "$(pwd)" \
  --task .ai/tasks/todo/task-01-add-oauth \
  --spec .ai/specs/01-add-oauth.md \
  --flow full \
  --flags "--step-by-step") || RUN_ID=""
fi
```

Keep `RUN_ID` for the rest of the run. If the pipeline resumes in a later session, start a
new run — `/retro` correlates runs by `task`, so a resumed task reads as two runs of the
same task, which is itself a signal worth measuring.

**2 — Immediately after each step completes** (`scripts/log-step.sh step`), before moving to the next one:

```bash
[ -n "$RUN_ID" ] && "$LOG_HELPER" step --run "$RUN_ID" \
  --step discovery-analyze --outcome ok \
  --decisions 3 --questions 2 --stops 1 \
  --note "approximate; resolved 3 ambiguities from principles" || true
```

Log the step **after it finishes**, whatever the outcome — a step that failed, blocked, or
was skipped is the most valuable line in the file. A step that ends the run still gets its
own `step` line before `run-end`.

At each orchestrated leaf stop or close, also write
`"$LOG_HELPER" step --run "$RUN_ID" --step leaf-quality --subtask "$LEAF" --outcome "$RESULT"`
with the leaf ID and `blocked` or `ok`, respectively. Repeat on a later close. Append
only measured values for this leaf in this run. Use `--red-first-pass` and
`--green-first-pass` (yes/no) for RED accepted without return and first independent
verdict DONE. Omit inapplicable RED. Count returns after first GREEN (`--rework`),
leaf reviewer starts including replacements (`--reviewer-spawns`), and mandatory
worker instruction words from `scripts/measure-context.py` (`--closure-words`).
Exclude shared and candidate reviewers. Omit notes, paths and identities.

**3 — When the pipeline stops, for any reason (`scripts/log-step.sh run-end`):**

```bash
[ -n "$RUN_ID" ] && "$LOG_HELPER" run-end --run "$RUN_ID" \
  --outcome stopped --note "escalated: two ADRs conflict" || true
```

This includes a planned stop. `/discovery` completing normally is `--outcome
completed`; the batch gate in `/spec-run` handing control to the human is `--outcome
stopped`. A run left without `run-end` shows up in `scripts/log-step.sh active` and is counted by
`/retro` as an abandoned run — which is accurate, and deliberately visible.
