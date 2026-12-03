---
description: Accept worker checkpoints through immutable records and verified receipts
load: on-demand
---

## Helper route

Checkpoint kinds: red | pinned | green | review
Checkpoint journal: attempts | reports | messages | proposals | receipts
Controller-step exit codes: 0 completed | 1 rejected | 2 invalid-invocation | 3 unavailable
Controller-step disable: ORCHESTRAIL_CONTROLLER_STEP=off

The Orchestrator alone saves records under `<task>/checkpoints/`; never rewrite, delete,
commit or compress them. Create directories with `mkdir -p` on first save. Preserve the
journal through archival. Agents never author helper records. Classify every outcome by
`contract-checkpoint-stops → ## Stop classes`.

```sh checkpoint-save
checkpoint_save() {  # checkpoint_save TMP FINAL KEEP_CONFLICT(yes|no)
  if ln -T -- "$1" "$2" 2>/dev/null; then rm -f "$1"; echo saved
  elif [ -f "$2" ] && cmp -s "$1" "$2"; then rm -f "$1"; echo duplicate
  elif [ -e "$2" ] || [ -L "$2" ]; then
    if [ "$3" = yes ]; then
      d=$({ sha256sum "$1" 2>/dev/null || shasum -a 256 "$1"; } | cut -c1-12)
      c="${2%.md}.conflict-$d.md"
      if ln -T -- "$1" "$c" 2>/dev/null; then rm -f "$1"
      elif [ -f "$c" ] && cmp -s "$1" "$c"; then rm -f "$1"; fi
    else rm -f "$1"; fi
    echo conflict
  else rm -f "$1"; echo link-failed; fi
}
```

`KEEP_CONFLICT=yes` for reports, `no` otherwise. Conflict publication never replaces an
existing copy; equal bytes reuse it. A collision or failed publication retains the incoming
temporary bytes and still returns `conflict`. Free-name linking failure is `link-failed`.
Write reports with the harness file-write tool to `<final>.tmp`: remove lines starting
`ORCHESTRAIL_REPORT_V1 ` or `ORCHESTRAIL_DISPATCH_V1 `, normalize LF, keep exactly one trailing
LF. Write helper stdout with `python3 -I … > <final>.tmp`; save only on exit 0.

Choose `review` for a Validator; `green` for an Implementer continuation or attempt without
a due test boundary: `n-a`, absent test field, or an earlier attempt's test receipt.
Otherwise use `inspect --leaf`: `pinned` → `pinned`; `red`, `failed`, `not-started` or `green`
→ `red`. Composition checks the return; never infer success from its forms.

Each numbered item is a separate Bash call; never combine a git command with another
step's write:

1. After the context packet and `context-packet:` entry, before each spawn/recreation,
   run `attempt`; save `attempts/<attempt_id>.json`. Pass an issued adapter checkpoint id
   as `--telemetry-ref`; create no new run-log record.
2. On the final response, choose its kind, save `reports/<event_id>.md`, then run `compose`
   and save `messages/<event_id>.json`. Preserve the complete evidence and delta checks
   of `contract-reports → ## Consuming reports` before accepting effects.
3. For `red`/`pinned`/`green`, commit exactly `stage_paths` and permitted bookkeeping under
   `contract-git-commits → ## Commits`; append the sha to `commits:`.
4. Apply `manual_deltas` under `contract-checkpoint-manual → ## Manual route`.
5. Run `render --emit json`; save `proposals/<event_id>.<proposal_seq>.json`. For nonempty
   `files`, run `render --emit patch` and save the corresponding `.patch`; both renders
   may share one call.
6. For a nonempty patch run `cd <apply_root> && git apply --check <patch> && git apply <patch>`.
   Failed check: repeat step 5 once against current bytes; a second failure → **stop**:
   "Checkpoint patch failed twice; reconcile current bytes before resuming."
7. Run `receipt --event E [--commit SHA] [--manual-applied] [--output-handoff-digest H]`;
   save `receipts/<event_id>.json`. Only then accept, report one progress line and continue
   the existing handoff, packet, PR and compression flow. Sequential runs pass no handoff
   digest options.

The git-field writes and manual deltas precede rendering so receipt digests include them.
On resume follow reconciliation actions; `record-commit` appends the found sha without
another commit, then resumes step 4. Every event gets a proposal, even with empty `files`.

While a worker runs, act only on its final response; the harness reporting it finished, failed or unknown without a response; a worker message needing a relay or an answer; an owner message; or a resume. Missing response: run `reconcile` and follow `await-or-recreate`; the manual route recreates from current artifacts. The Orchestrator never infers success from a missing response.
