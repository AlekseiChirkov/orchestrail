---
description: Analyse the run log across projects and report what to change in the workflows themselves — the only reader of the log store
phase: utility
step: "-"
reads:
  - "run-log"
  - ".ai/memory/state.md"
  - "<task-dir>/state.md"
writes:
  - "docs/analysis/*.md"
called_by:
  - "user"
loads:
  schema_version: 1
  mandatory:
    - path: rules/contract-phases.md
    - path: rules/contract-run-log-intervals.md
    - path: rules/contract-run-log-routing.md
    - path: rules/contract-run-log-values.md
    - path: rules/contract-run-log-writes.md
    - path: rules/contract-run-log.md
    - path: rules/contract-workflow-context.md
    - path: rules/procedure-run-log-lint.md
    - path: rules/procedure-run-log.md
---
Load the sources in `loads:` per `contract-loads → ## Runtime resolution`.

Invocation: `/retro [--since <YYYY-MM-DD>] [--pipeline <name>] [--project <path>] [--limit <N>] | /retro --delivery <binding> --project <root> --authority <file> --authority-key <key> --store <store> --reports <directory>`
Examples:
- `/retro` — everything in the store
- `/retro --since 2026-08-01 --pipeline spec-run` — one pipeline, one month
- `/retro --project ~/projects/acme-platform` — one repository
- `/retro --delivery …` — cost and acceptance of one closed delivery, under signed authority

Use `contract-phases → ## Capabilities` for the declared mechanisms and their fallback paths.

---

Analyze workflow behavior across projects using the run log; do not infer product quality.
This is the log store's only workflow reader. Recommend specific source edits; never apply
findings. Read-only analysis excludes historical repair, active-run metadata and deployment.

## Guard

1. With `--delivery` → follow only `## Delivery report`. Neither resolve nor list a store
   yourself: the route there checks the arguments, the binding and the authority first.
2. Resolve the store: `$ORCHESTRAIL_LOG_ROOT`, else the script-relative store reported by `bash <workflow-source>/scripts/log-step.sh path`. If absent →
   **stop**: "No run log at `<path>`. Pipelines write it via `scripts/log-step.sh`; nothing has been
   recorded yet."
3. Require access to list the runs directory. If unavailable, report the corpus as not
   measurable rather than empty. Validate filters in Step 1 before analysis.
4. Use the filtered loader count, not a separate unfiltered scan. Fewer than **5** selected
   runs → label every finding `weak evidence` and show the actual denominator.
5. Preserve an existing report at the chosen output path; use a timestamp suffix unless
   updating that report was explicitly requested.

---

## Step 1 — Load

Resolve `HELPER` to `<workflow-source>/scripts/log-step.sh` and `STORE` to the store
from the guard. Set `SINCE`, `PIPELINE`, `PROJECT`, and `LIMIT` from the invocation,
using empty strings for absent filters. Set `SELECTION` to an empty string too, because an
exported value would start the delivery mode of the loader. Expand `~` in the requested
project path; compare the resulting project and pipeline strings exactly. `--since` includes the
start date. Apply all filters before taking the newest `N` filenames for `--limit`;
without a limit select all matches. Require a positive integer limit and a valid
`YYYY-MM-DD` date when supplied.

Use the following loader with Bash and `jq`. It invokes `lint --all` once, intersects
violations by exact file path, and retains physical line numbers. Its stdout is a JSON
working dataset: save it to a temporary file, then aggregate with `jq`; never paste
raw records into the report or the conversation. Temporary snapshots are removed on
exit. This reads the store without repairing logs or creating active metadata.

```bash
# Retrospective corpus loader.
set -euo pipefail
: "${STORE:?Set STORE to the resolved log store}"
: "${HELPER:?Set HELPER to scripts/log-step.sh}"
SINCE=${SINCE:-} PIPELINE=${PIPELINE:-} PROJECT=${PROJECT:-} LIMIT=${LIMIT:-}
if ! command -v jq >/dev/null 2>&1; then
  [[ -z ${SELECTION:-} ]] || exit 1
  ORCHESTRAIL_LOG_ROOT="$STORE" bash "$HELPER" lint --all >/dev/null 2>&1 || true
  printf '%s\n' '{"status":"unavailable","limitations":["jq unavailable; corpus and metrics not measurable"]}'
  exit 0
fi
if [[ -n $LIMIT && ! $LIMIT =~ ^[1-9][0-9]*$ ]]; then
  printf '%s\n' 'Invalid --limit: use a positive integer' >&2; exit 1
fi
if [[ -n $SINCE ]] && { [[ ! $SINCE =~ ^[0-9]{4}-[0-9]{2}-[0-9]{2}$ ]] ||
  ! jq -en --arg since "$SINCE" '($since|strptime("%Y-%m-%d")|mktime|strftime("%Y-%m-%d")) == $since' >/dev/null 2>&1; }; then
  printf '%s\n' 'Invalid --since: use a valid YYYY-MM-DD' >&2; exit 1
fi
if [[ -n ${SELECTION:-} ]]; then  # Only the delivery route sets the saved answer of its check.
  if [[ -n $SINCE$PIPELINE$LIMIT ]]; then
    printf '%s\n' 'Invalid selection: filters cannot be combined with a delivery' >&2; exit 2
  fi
  STORE=$(jq -ers 'select(length == 1) | .[0]
    | select(.status == "authorized" and (.runs|type) == "array") | .store.path
  ' < "$SELECTION" 2>/dev/null) || {
    printf '%s\n' 'Invalid selection: no authorized answer of the check' >&2; exit 2; }
  set -E; trap 'exit 1' ERR  # A killed tool is a failure and no interruption of the loader.
fi
scratch=$(mktemp -d "${TMPDIR:-/tmp}/retro.XXXXXX")
trap 'rm -rf "$scratch"' EXIT
snapshot() {
  local file
  [[ -z ${SELECTION:-} || ( -d $STORE/runs && -r $STORE/runs && -x $STORE/runs ) ]]
  shopt -s nullglob
  for file in "$STORE"/runs/*.jsonl; do
    if jq -Rs --arg file "$file" '
      {file:$file, readable:true, raw:., rows:
        (split("\n") | if last == "" then .[:-1] else . end
         | to_entries | map({line:(.key+1), record:(try (.value|fromjson) catch null)}))}
    ' "$file" > "$scratch/one" 2>/dev/null && [[ -s $scratch/one || -z ${SELECTION:-} ]]; then
      cat "$scratch/one"
    else
      jq -n --arg file "$file" '{file:$file,readable:false,rows:[]}'
    fi
  done | jq -s 'sort_by(.file)'
}
snapshot > "$scratch/before"
lint_exit=0
ORCHESTRAIL_LOG_ROOT="$STORE" bash "$HELPER" lint --all > "$scratch/lint" 2> "$scratch/warnings" || lint_exit=$?
snapshot > "$scratch/after"
# A missing/broken response is unavailable, never a clean result.
if ! jq -s 'if (map(select(.kind == "summary"))|length) == 1
                 and last.kind == "summary" then . else error("missing summary") end' \
  "$scratch/lint" > "$scratch/diagnostics" 2>/dev/null; then
  printf '%s\n' '[{"kind":"summary","status":"unavailable","files":0,"lines":0,"invalid_lines":0,"violations":0}]' > "$scratch/diagnostics"
fi
jq -n --slurpfile before "$scratch/before" --slurpfile after "$scratch/after" \
  --slurpfile lint "$scratch/diagnostics" --slurpfile selection "${SELECTION:-/dev/null}" \
  --arg since "$SINCE" --arg pipeline "$PIPELINE" \
  --arg project "$PROJECT" --arg limit "$LIMIT" --argjson lint_exit "$lint_exit" '
  $before[0] as $all | $lint[0] as $diagnostics | $diagnostics[-1] as $summary
  | $selection[0].runs as $pairs
  | ($diagnostics | map(select(.kind == "violation"))) as $global_bad
  | ($all | map(. as $run
      | ([.rows[].record | objects | select(.event == "run-start")][0] // {}) as $start
      | select(($since == "" or (($start.ts|type) == "string" and $start.ts[0:10] >= $since))
           and ($pipeline == "" or $start.pipeline == $pipeline)
           and ($project == "" or $start.project == $project)
           and ($pairs == null
             or any($pairs[]; .project == $start.project and .run_id == $start.run_id))))
      | sort_by(.file) | reverse
      | if $limit == "" then . else .[:($limit|tonumber)] end) as $selected
  | ($selected | map(.file)) as $files
  | ($global_bad | map(select(.file as $file | $files | index($file)))) as $bad
  | ($bad | unique_by([.file,.line])) as $invalid
  | ($lint_exit == 0 and $summary.status == "ok" and $before == $after
       and all($all[]; .readable)
       and $summary.files == ($all|length)
       and $summary.lines == ([$all[].rows|length]|add // 0)
       and $summary.violations == ($global_bad|length)
       and $summary.invalid_lines == ($global_bad|unique_by([.file,.line])|length)) as $verified
  | (if $verified then "ok"
     elif $summary.status == "unavailable" or $lint_exit != 0 then "unavailable"
     else "partial" end) as $status
  # A delivery accepts complete reads only. The one other state is a store that really changed.
  | if $pairs == null or $verified or ($status == "partial" and $before != $after
         and all($all[], $after[0][]; .readable))
    then . else error("a run could not be read, copied or checked") end
  | (if $verified then
       [$selected[] | .file as $file | .rows[]
        | select(.line as $line | all($invalid[]; .file != $file or .line != $line))
        | select(.record|type == "object") | {file:$file,line,record}]
     else [] end) as $usable
  | def quality: .record.event == "step" and .record.step == "leaf-quality";
    def first_pass($key):
      map(select(has($key)) | .[$key]) | length as $n
      | {n:$n, rate:(if $n > 0 then (map(select(. == "yes"))|length) / $n else null end)};
    def measured_total($key):
      map(select(has($key)) | .[$key]) | {n:length, sum:add};
    ($usable | map(select(quality)) | group_by([.record.run_id, .record.subtask])
      | map(max_by(.line).record)) as $leaves
  | [$selected[] | .file as $file
      | ([$invalid[] | select(.file == $file)]|length) as $excluded
      | select($excluded > 0 or ($verified|not))
      | {file:$file,invalid_lines:$excluded,reason:
          (if $verified then "incomplete telemetry: invalid lines excluded"
           else "incomplete telemetry: lint coverage unverified" end)}] as $incomplete
  | {status:$status, files:$files, total_runs:($files|length),
     weak_evidence:(($files|length) < 5),
     examined_lines:(if $verified then ([$selected[].rows|length]|add // 0) else null end),
     invalid_lines:($invalid|length), invalid_lines_exact:$verified,
     affected_runs:($incomplete|length), incomplete_runs:$incomplete,
     violations:($bad | group_by([.field,.code]) | map({field:.[0].field,code:.[0].code,count:length})),
     examples:($invalid | sort_by(.file,.line) | .[:5] | map({file,line})),
     usable_records:($usable | map(select(quality | not))),
     leaf_quality:($leaves | {red_first_pass:first_pass("red_first_pass"),
        green_first_pass:first_pass("green_first_pass"), rework:measured_total("rework"),
        reviewer_spawns:measured_total("reviewer_spawns"), closure_words:measured_total("closure_words")}),
     abandoned_runs:([$selected[] | select(.readable)
       | select(any(.rows[].record | objects; .event == "run-end")|not)]|length),
     unusable_closes:([$selected[] | .file as $file
       | select(any(.rows[].record | objects; .event == "run-end"))
       | select(any($usable[]; .file == $file and .record.event == "run-end")|not)]|length),
     unknown_close_runs:([$selected[]|select(.readable|not)]|length),
     selection_unverified_files:([$all[]
       | ([.rows[].record | objects | select(.event == "run-start")][0] // {}) as $start
       | select(($since != "" and ($start.ts|type) != "string")
           or ($pipeline != "" and ($start.pipeline|type) != "string")
           or ($project != "" and ($start.project|type) != "string"))]|length),
     limitations:(if $verified then [] else
       ["Lint coverage is incomplete or the store changed: examined selected lines are not measurable; known invalid counts are lower bounds; no unverified records enter metrics"] end)}
  + if $pairs == null then {} else {delivery_runs:[$selected[] | .file as $file
      | ([.rows[].record | objects | select(.event == "run-start")][0])
      | {file:$file, project, run_id}]} end
'
```

Do not treat a missing violation as proof that a line was checked. The linter reports
aggregate examined counts, with no per-file clean-line coverage for `partial` results.
Consequently this loader excludes **all** selected records from metrics unless an `ok`
summary covers the unchanged complete snapshot. Preserve known selected violations even
when coverage is partial. Report `examined_lines: null` as **not measurable**, never zero;
label invalid-line and violation counts as **known lower bounds** in that case. A failure
outside the selected files may conservatively prevent metrics for the selected corpus;
state that limitation and rerun against a stable accessible store when possible.

If `jq` is missing, report lint **unavailable** and the corpus/metrics **not measurable**;
do not continue with guessed counts. If filters cannot be evaluated for files without a
readable start record, report `selection_unverified_files` and disclose that selection
is incomplete; selected-run counts and diagnostic totals are lower bounds for that
request. If the runs directory cannot be listed, its corpus count is **not measurable**,
even when the glob returned no paths. An unreadable selected file has unknown close status; it is not proof of
abandonment. A parseable physical `event: run-end` counts as present even when its fields
are invalid: report an **unusable close**, never abandonment. With incomplete coverage a
present close is also unverified and unusable. Keep physical close counts separate from
metrics over usable records; disclose the readable-run denominator and unknown closes.

Report the corpus before analysing it: total selected runs, date range, pipelines and
projects from usable starts (or **not measurable**), lint status, examined event lines,
known invalid lines, affected runs labeled **incomplete telemetry**, violation totals by
field/code, and up to five JSON-escaped `file:line` examples without raw field values.
Include abandoned runs, unusable closes, unknown close status, selection limitations,
and the below-five-runs warning. Do not copy `raw`, record bodies, notes, or blockers
into diagnostic examples. Escape paths when rendering them; control characters must not
create new report lines. Retain all run counts as corpus facts, never as implicit metric
denominators.

---

## Step 2 — Compute

Compute every metric below. A metric that cannot be computed because the field is absent is
reported as **not measurable**, with the reason — never estimated, and never quietly dropped.

For the legacy duration, count and outcome tables below, use **only** `usable_records`
for every metric numerator, denominator, grouping key,
duration, counter, and comparison window. Never rescan the physical JSONL files to fill
missing metric values or normalize an excluded alias. Physical close presence in Corpus
is the explicit exception: it describes file completeness, not a validated measurement.
When `status` is not `ok`, keep every Step 2 row and label it **not measurable — lint
coverage unverified**. A zero denominator is **not measurable**, not a zero rate.

Report `leaf_quality` separately. Use the last usable `leaf-quality` observation per run
and subtask, with each field's own contributing leaf runs (`n`). Give the observed
first-pass rates and the sums of rework, reviewer starts and mandatory instruction
words. Report null as unmeasured. Never count these events as work steps or include
them in run metrics, even for a stop followed by a close.

For each value show `n` (usable observations), the eligible run/step count, excluded
invalid/unverified lines, and missing-field observations. Split by pipeline/project
using usable record metadata only. Apply these denominator rules to all tables below:

- Durations and percentiles use usable records with an explicit numeric `duration_s`,
  separately for closes and steps. State the percentile convention; do not infer a missing
  close duration by summing steps. A valid close in an affected run still supplies its own
  duration, with the incomplete-telemetry label.
- Step counts use usable steps. Per-run means divide by runs with usable starts and
  observed steps; label affected counts as observed subtotals. A clean readable run with
  a usable start and no physical steps may supply an observed zero; an invalid step is
  never evidence of zero. Do not present incomplete subtotals as exact full-run totals.
- Each optional counter (`stops`, `escalations`, `decisions`, `questions`, `fix_tasks`,
  `amendments`) has its own measured-step set: usable steps where that field is present.
  Sum those values, including explicit zeros. For a per-run mean/rate, divide by distinct
  runs contributing that counter, using usable start metadata for grouping. Missing
  counters do not contribute a zero or a denominator run. State how many measured steps
  supplied each observed subtotal; claim a full-run total only if all its physical steps
  are usable and all carry that counter. Stop-producing-step rankings use this same
  measured set, including its zero observations in comparisons.
- First-pass rate uses runs with usable starts and closes, no excluded/unverified lines,
  and explicit `fix_tasks` on every physical step. Its numerator requires a completed
  close, no failed step, and zero summed fix tasks; its denominator is the number of runs
  meeting the observability requirements, including observed stopped/failed closes.
  Missing fix-task counts or unusable closes cannot imply success or failure.
- Gate failure rate groups usable steps with a present applicable `gate` (exclude `n-a`)
  by step; numerator is `fail` or `needs-work`, denominator is these applicable gate
  observations. Report the observed status distribution so `ready` is visible.
- Test distribution and `n-a` share use usable steps with `tests` present. Promotion rate
  uses usable quick-flow steps with `promoted` present; numerator is `yes`. Missing
  optional fields enter neither side of these ratios. Compare time windows only with
  the same eligibility rules and disclose each window’s exclusions and denominator.
- Blocked/failure concentration uses usable steps with their required outcome; give the
  usable-step denominator per group. Describe causes only where a usable record carries
  `blocker`, and disclose missing causes. Repeated-task counts use usable starts with an
  explicit nonempty task; absent task identifiers are not a shared task group.
- Abandonment uses the physical close classification from Corpus. Its denominator is
  readable selected run files, with unknown/unreadable closes reported separately.
  Present invalid or unverified closes remain unusable closes even when no usable close
  reaches metric inputs. Never divide this count by the number of usable close records.

For example, after saving the loader stdout to `$RETRO_DATA` in a temporary directory
outside the store, run this aggregation to check the observation denominators. Print
aggregates like these and the corpus object with `usable_records` removed; keep the
working dataset out of model context. These examples return null when no measurement
exists, rather than inventing a zero.

```bash
# Retrospective metric inputs.
jq '
  [.usable_records[].record | select(.event == "step")] as $steps
  | [$steps[] | select(has("stops"))] as $stops
  | [$steps[] | select(has("tests"))] as $tests
  | {stops:{sum:(if ($stops|length)>0 then ([$stops[].stops]|add) else null end),
            observations:($stops|length)},
     tests:{na:([$tests[]|select(.tests == "n-a")]|length), observations:($tests|length),
            na_share:(if ($tests|length)>0 then
              ([$tests[]|select(.tests == "n-a")]|length)/($tests|length) else null end)},
     close_durations:[.usable_records[].record
       | select(.event == "run-end" and has("duration_s")) | .duration_s]}
' "$RETRO_DATA"
```

### Explicit offline usage analysis

When usage analysis is requested, select its inputs explicitly and freeze a private corpus manifest before analysis. Record each selected input's kind, schema version, absolute path, byte size and SHA-256 digest, the scope, cutoff, scenario, versions, exclusions and bounded read limits. Keep the manifest and its selected bytes unchanged for a reproducible rerun. Obtain an independent signed analysis authority for that exact manifest and its evidence; a digest alone does not establish authenticity or completeness. Do not discover historical usage inputs from active workflows.

Invoke the analyzer with the frozen manifest, matching scenario and authority. Its standard output must be a pipe or socket; a trusted consumer must wait for a successful exit and validate the complete archive before retaining it:

```sh
python3 scripts/usage-telemetry.py analyze \
  --corpus-manifest /absolute/private/corpus.json \
  --scenario SCENARIO_ID \
  --authority /absolute/private/analysis-authority.json \
  --authority-key /etc/orchestrail/usage-authorities/authority.pem | trusted-consumer
```

The archive contains JSON, CSV and Markdown reports. Report missing evidence and coverage separately from measured zero; do not claim savings or complete cost from partial data. See `docs/USAGE-TELEMETRY.md` for trust and publication boundaries.

### Measured hook intervals

Run the timing helper from the same source checkout as `HELPER`, using the original
explicit file paths in the loader's selected `files` array. Save its JSON to
`RETRO_TIMING` outside the store. These are independent private byte snapshots checked
by that checkout's producer linter; never feed the loader's jq-reserialized numeric
records to the timing engine. Preserve the loader's filtering, eligibility, corpus and
physical close classifications. Report selection limitations from Step 1 even when
these explicit selected files can be examined independently.

```bash
# Exact timing inputs: selected original paths, with no implicit store discovery.
: "${RETRO_DATA:?Set RETRO_DATA to the saved corpus JSON}"
: "${RETRO_TIMING:?Set RETRO_TIMING to a temporary output path outside the store}"
: "${HELPER:?Set HELPER to the source checkout scripts/log-step.sh}"
mapfile -d '' -t timing_files < <(jq -j '.files[] | ., "\u0000"' "$RETRO_DATA")
bash "$(dirname -- "$HELPER")/run-log-timing.sh" -- "${timing_files[@]}" > "$RETRO_TIMING"
```

Require Python 3.11 or newer and jq for timing. Missing dependencies, missing or
ambiguous boundaries and unverified lint remain **not measurable** with their safe
reason codes. Show timing coverage separately: selected files, examined physical LF
lines, invalid lines, violation count and exact versus lower-bound counts. An `ok`
lint status means complete checks; invalid observations still make affected run results
partial. Global unavailable timing has `runs:null`; an unavailable run has
`metrics:null`. Keep other eligible retrospective analyses usable.

Read millisecond totals and endpoints as decimal strings. Ratios are exact
`numerator_ms`/`denominator_ms` string pairs; use Python integer/Decimal arithmetic for
any display rounding and label the rounding rule. Never send these totals through jq
arithmetic. Each run's `wall_ms` comes from one unambiguous usable start/end pair;
zero wall time has no ratio. Do not derive a wall denominator from step sums.

| Timing measure | Meaning and denominator |
|---|---|
| `inclusive_work_span_ms` | Sum of individual work intervals; includes nesting and parallel spans. |
| `work_union_ms` / `observed_union_ms` | Inclusive work union / union of work and explicit waiting. |
| `exclusive_work_union_ms` | Union after subtracting all direct children, including waiting, in eligible graph components. |
| `coverage_ratio` / `active_work_coverage_ratio` | Observed union / wall; exclusive active union / wall. |
| `gaps` | Explicit half-open endpoint pairs in the observed-union complement. Gaps are not waiting. |
| `inclusive_waiting_span_ms` / `waiting_union_ms` | Explicit waiting sum / union; waiting can overlap another actor's active span. |
| `excess_work_span_ms` / `wall_overlap_ms` | Inclusive work multiplicity above its union / time covered by at least two raw spans. |
| `parallel_worker_overlap_ms` | Time with exclusive work from at least two distinct session/actor pairs; union each actor first. |
| Worker `exclusive_work_ms` | Additive exclusive work per session/actor, which can exceed wall when summed across workers. |
| Named step totals | Inclusive and exclusive work spans by step; exclude `unknown` from named summaries. |

Work spans measure elapsed activity, never CPU work. Checkpoint identity is scoped by
run/session/checkpoint, regardless of actor. Identical normalized copies collapse once;
report duplicate counts and generated timestamp/sequence variation counts. Conflicts
exclude the whole key. Parent references, containment and cycles are resolved across
all keys before exclusion, retaining invalid keys as non-measuring dependency evidence.
A damaged connected component has unavailable exclusive/worker metrics; independent
valid roots still provide partial measurements. Opaque rejected identity evidence
makes the file's exclusive graph unverified while individually eligible raw intervals
can remain measurable. A worker or named step containing any quarantined work span
has an unavailable complete exclusive total. Overlapping checkpoints on one actor
make its additive worker duration unavailable; valid segment unions and distinct-actor
parallel overlap remain measurable. Explain partial totals using keyed run diagnostics.

Label runs with `approximate:true` as **approximate**. Eligible prompt/legacy steps
without a measured hook interval remain approximate even without an explicit note.
The explicit note is exactly `approximate` or has the case-sensitive prefix
`approximate; `; do not trim, case-fold or substring-match it. Preserve stored bytes
and never print note contents. Rejected hook rows stay excluded and acquire no fallback
interval. Gaps alone do not establish approximation, and `approximate:false` never
proves full or named coverage. Unknown session spans can measure observed coverage
without identifying a workflow step.

A fully covered sequential run has no overlap and differs from wall time by at most
five percent, checked with exact integers; list any gaps. Nested/parallel span sums
and worker totals have their own denominators. Include eligible span/group counts,
excluded observations, graph limitations and source labels with every timing table.

**Throughput** — cost is not measured by duration; absent cost/token fields remain not measurable.

| Metric | From |
|---|---|
| Median and p90 wall-clock per run, per pipeline | `run-end.duration_s` |
| Median duration per step name | `step.duration_s` grouped by `step` |
| The five slowest steps by median | same |
| Steps per run, per pipeline | count of `event: step` |

**Autonomy** — the pipelines claim to run unattended; this is where the claim is tested.

| Metric | From |
|---|---|
| Human stops per run, per pipeline | sum of `stops` |
| Which steps produce the stops | `stops > 0` grouped by `step` |
| Escalation rate | measured `escalations` / contributing usable runs |
| Autonomous decisions per run | sum of `decisions` |
| Questions asked per run | sum of `questions` |

**Quality**

| Metric | From |
|---|---|
| First-pass rate — runs completing with no `failed` step and no fix-tasks | `outcome`, `fix_tasks` |
| Fix-tasks per run and per project | sum of `fix_tasks` |
| Gate failure rate per gate | `gate` grouped by `step` |
| Test-level distribution | `tests` values across steps |
| `n-a` share — how often the TDD gate returned `none` | usable `tests == "n-a"` / usable steps with `tests` |
| quick→full promotion rate | `promoted == "yes"` |
| Amendments per run | sum of `amendments` |

**Reliability**

| Metric | From |
|---|---|
| Abandoned runs — no `run-end` | runs missing the closing line |
| Blocked steps, and what blocked them | `outcome == "blocked"`, `blocker` |
| Repeated runs of the same task | runs grouped by `task` with count > 1 |
| Failure concentration | failed steps / usable steps by name; show blocked/skipped outcomes separately |

---

## Step 3 — Find what to change

A finding names a specific source file and edit, with measured evidence and limitations.
Call it strong only with at least three occurrences or a clear majority of the selected
corpus; fewer than five selected runs always remains weak evidence. Missing measurements
cannot establish that a workflow adds no value.

Check these questions; report findings or a brief limitation, not a repeated questionnaire:

1. Which steps consume the most measured time, and what observed outputs justify it?
2. Where do measured stops/escalations concentrate; is the stop declared by the workflow?
3. Which gates fail most; does evidence distinguish bad input from a faulty gate?
4. How do test-level/`n-a` distributions change across comparable measured windows?
5. What do measured quick→full promotions reveal? Zero promotions alone does not establish
   whether quick flow is unused, strict or well calibrated.
6. Which evidenced blockers recur and suggest a missing preflight prerequisite?
7. Are repeated task runs explained by observed interruption/resume behavior? Repetition
   alone does not prove a resume defect.
8. Which unmeasurable question needs an additional `contract-run-log → ## Field vocabulary` field?

Separate observations from hypotheses. A gate always passing/failing is a review signal,
not proof of miscalibration. Describe blocker causes only where usable evidence supports
them, without copying raw notes or private field values into the report.

---

## Step 4 — Report

Write `retro-<YYYY-MM-DD>.md` in the log store root (never in a project), using the Guard's
collision rule. Write only the report; preserve historical logs unchanged:

```markdown
# Retro — <date range>

## Corpus
<selected runs, usable date range/pipelines/projects, lint status (ok/partial/unavailable),
examined event lines or not measurable, known invalid lines (exact/lower bound),
affected runs labeled incomplete telemetry, violations by field/code,
up to five escaped file:line examples without raw values,
physical abandoned/unusable/unknown closes and their readable-run denominator,
selection/coverage limitations; the warning if below 5 runs>

## Metrics
<the tables from Step 2, values filled with usable observation/run denominators,
invalid/unverified exclusions, missing-field counts, and incomplete-run effects;
not-measurable rows kept with their reason; measured hook interval tables include
wall/union/exclusive/worker denominators, gaps, explicit waiting, overlap, exact ratios,
approximate source labels and partial or unavailable graph/lint coverage>

## Findings
Ranked by expected improvement, worst first.

### R<N> — <one-line title>  [strong | weak evidence]
**Evidence:** <the numbers, with the run count they rest on>
**Diagnosis:** <what in the workflow produces this>
**Change:** <the specific file and the specific edit>
**Cost of not doing it:** <what continues to happen>

## What is working
<Metrics that improved or are healthy. Named explicitly so the next retro does not
"fix" them.>

## Not measurable
<Questions the log cannot answer, and the field that would answer each.>
```

Then report to the user: the corpus including lint coverage and exclusions, the top three
findings (or fewer when supported), and the report path.

Then **stop** without applying recommendations.

---

## Delivery report

Only for `--delivery`. Steps 1–4 do not apply.

Set `DELIVERY`, `PROJECT`, `AUTHORITY`, `AUTHORITY_KEY`, `STORE` and `REPORTS` from the
invocation, and `SINCE`, `PIPELINE` and `LIMIT` to the given filters or to empty strings, so
that the check rejects a filter. Set `HELPER` as in Step 1. Save the loader block of Step 1
unchanged to a private temporary file and set `LOADER` to its path. Save these assignments
with the following block to a second private file and run it with Bash 5.1 or later, never in
the calling shell:

```bash
# Guarded delivery route.
set -euo pipefail
unknown() { printf 'delivery route: %s\n' "$1" >&2; exit 3; }
trap 'exit 130' INT; trap 'exit 143' TERM; trap 'exit 129' HUP
tools=$(dirname -- "$HELPER")
command="$tools/retro_delivery_report.py"
[[ -r $command ]] && command -v python3 >/dev/null || unknown "python3 and $command are required"
inputs=(--delivery="$DELIVERY" --project="$PROJECT" --authority="$AUTHORITY"
        --authority-key="$AUTHORITY_KEY" --store="$STORE")
[[ -z $SINCE ]] || inputs+=(--since="$SINCE")
[[ -z $PIPELINE ]] || inputs+=(--pipeline="$PIPELINE")
[[ -z $LIMIT ]] || inputs+=(--limit="$LIMIT")
selection=$(python3 -I -- "$command" check "${inputs[@]}")
command -v jq >/dev/null || unknown 'jq is required'
extract=''
trap '[[ -z $extract ]] || rm -rf -- "$extract"' EXIT
extract=$(mktemp -d "${TMPDIR:-/tmp}/delivery.XXXXXX") || unknown 'TMPDIR is not usable'
place=$(cd -- "$extract" && pwd -P)
while [[ -n $place ]]; do
  for store in "$STORE" "${ORCHESTRAIL_LOG_ROOT:-$STORE}" "$tools/../logs"; do
    # The parent of a linked runs directory is protected like the store itself.
    if [[ -e "$place/.git" || "$place" -ef "$store" || "$place" -ef "$store/runs/.." ]]; then
      printf '%s\n' 'Set TMPDIR to a directory outside every store and repository' >&2; exit 2
    fi
  done
  place=${place%/*}
done
printf '%s\n' "$selection" > "$extract/selection" || unknown 'TMPDIR is not usable'
code=0
SELECTION="$extract/selection" STORE="$STORE" HELPER="$HELPER" TMPDIR="$extract" \
  SINCE='' PIPELINE='' PROJECT='' LIMIT='' bash -- "$LOADER" > "$extract/dataset" || code=$?
[[ $code -lt 128 ]] || exit "$code"
[[ $code -eq 0 ]] && jq -es 'length == 1 and (.[0].status | . == "ok" or . == "partial")' \
  "$extract/dataset" >/dev/null 2>&1 || unknown 'the loader failed and nothing was published'
python3 -I -- "$command" publish "${inputs[@]}" --reports="$REPORTS" < "$extract/dataset"
```

The route ends at the first command that fails. Never continue by hand, and never read a run
to explain a refusal. `docs/USAGE-TELEMETRY.md → ## Delivery reports` explains the inputs,
exit codes, corrections, limits and rollback.

- Exit 2 → **stop**: "Delivery report rejected: `<reason>`." The owner corrects the input or
  signs a new authority. If the message asks for another `TMPDIR`, set only that.
- `delivery route: <message>` with exit 3 → a tool is missing or the loader failed, and this
  attempt saved nothing. Remove the cause before the repetition.
- Any other nonzero exit → the outcome is unknown and a report may already be saved. Repeat
  the same route once with the same inputs. `existing` means that the report was saved
  before. A second failure → **stop** and report the reason.
- Exit 0 → read the saved report that the answer names. Report its status, gaps, known cost,
  accepted results and withheld prices with their reasons. If `runs.selected_count` is below
  **5**, label every finding `weak evidence`.

Claim a saving only by comparing reports that are both `comparable`. Delete both private files,
then **stop**.

---

## Honesty rules

- **A number with a small denominator is labelled.** "50% of runs" over four runs is two
  runs; say so.
- **Correlation is not diagnosis.** If a step is slow, say it is slow; claim a cause only
  when the log carries it (`blocker`, `outcome`, `gate`).
- **Do not manufacture findings to fill the section.** A window with nothing worth changing
  is a legitimate and useful result — say so in one line.
- **The log records the process, not the work.** Never infer code quality from it.
