# Verified recovery

An optional command for `/spec-run` that saves what a worker or check is about to do, reuses
only what is proven, and shows after an interruption what is still open. It is off by default
and sends nothing to a provider. The rules are in
[External effects](../rules/contract-checkpoint-manual.md#external-effects), which also hold
without the command.

## Setup

Requires Git, Python 3.11 or newer and a single-repository run. Set these values in the shell
of the coordinator. `ORCHESTRAIL_VERIFIED_RECOVERY` counts only with the value `on`. Every
other value makes each action return 3 with the code `switched-off`, and nothing is read or
written.

Run the examples of this page in order, in the root of the repository. `TASK`, `HARNESS` and
`PIN` can be set beforehand.

```bash
export ORCHESTRAIL_VERIFIED_RECOVERY=on ORCHESTRAIL_OUTPUT_CAPTURE=off
WORK="$(git rev-parse --show-toplevel)"
TASK="${TASK:-.ai/tasks/todo/task-01-demo}"
HARNESS="${HARNESS:-$(command -v claude)}"
PIN="${PIN:-$(git rev-parse --path-format=absolute --git-common-dir)/task-01-demo.pin.json}"
RECOVERY="$ORCHESTRAIL_HOME/scripts/recovery.py"
```

`ORCHESTRAIL_OUTPUT_CAPTURE=off` is needed because only the direct output mode of
`scoped-verification.py` is supported. Otherwise `check` returns 3 with `capture-mode`.

## Actions

Each action reads one JSON object from standard input and prints one. Paths of options are
absolute.

| Action | Options | Effect |
|---|---|---|
| `pin` | `--pin` | Creates the only pin of the run. A repeat with the same request returns the saved one and measures nothing again |
| `prepare` | `--pin`, `--work` | Saves the intent of a worker if it may start |
| `settle` | `--work` | Saves the proven outcome of a worker |
| `check` | `--pin`, `--work`, optional `--limit` in seconds | Reuses or runs one check |
| `resume` | `--pin`, `--work`, `--task`, `--harness`, optional `--policy` or `--no-policy` of the repair | Reads everything and prints what is open. Writes nothing |
| `decide` | none | Judges one complete `recovery_request` without reading or writing anything |

| Exit | Meaning |
|---|---|
| 0 | Reuse, rerun or a completed step; for `check` usable evidence, not a passed check |
| 1 | Stop. For `check` also a result without evidence that counts |
| 2 | Invalid input, or the code `pin-exists`, `helper-not-pinned`, `not-a-repository`, `operation-missing` or `revision-conflict` |
| 3 | No decision: the switch is not on or a needed part is unavailable |

With 2 and 3 the object is a `recovery_refusal` with `code` and `message`, and it has no
decision. Codes with 3 are `switched-off`, `interpreter-unavailable`, `part-unavailable`,
`busy`, `capture-mode`, `children-handled`, `clock-behind`, `helper-unavailable`, `not-saved`,
`store-damaged`, `store-unsafe` and `failed`. Treat any other exit code, for example of a
missing interpreter, and any output that is not one JSON object like 3.

A refusal can follow a step that is already saved, for example when nobody reads the output.
Call the action again. It finds the saved intent and starts nothing twice.

### Pin the runtime

Pin once, before the first worker, check or request. Name at least one component of every
kind. The pin must name `scoped-verification.py` beside the command. Name its directory too,
because the other files there are used without being named.

```bash
python3 -I -B "$RECOVERY" pin --pin "$PIN" <<JSON
{"schema_version": 1, "kind": "recovery_pin_request", "release": "example-release",
 "components": [
  {"component_id": "check-helper", "kind": "helper",
   "location": "$ORCHESTRAIL_HOME/scripts/scoped-verification.py"},
  {"component_id": "scripts", "kind": "helper", "location": "$ORCHESTRAIL_HOME/scripts"},
  {"component_id": "rules", "kind": "rules", "location": "$ORCHESTRAIL_HOME/rules"},
  {"component_id": "profile", "kind": "profile", "location": "$ORCHESTRAIL_HOME/principles"},
  {"component_id": "git", "kind": "tool", "location": "$(command -v git)"},
  {"component_id": "harness", "kind": "harness", "location": "$HARNESS"}]}
JSON
```

Locations must be physical paths of the installation that runs the command, because a helper
is compared with the file that the command really uses. The directory of the pin file must be a
physical path too. Below a link, such as `/tmp` on macOS, `pin` returns 3 with `not-saved`.

Compiled Python files change a pinned directory. `delivery-session.py` started without `-B` adds
them below `scripts`, and every later step then stops with `runtime_changed`. Before you pin, remove
`__pycache__` from the directory. Start every Python program in it with `python3 -B`, also the
session, or set `PYTHONDONTWRITEBYTECODE=1`. If the files were added after the pin, end the programs
that use the directory and remove only the added `__pycache__`. The old pin then fits again.

Only `pin` creates the pin, and only the owner of the run calls it. Without a pin file `prepare`
and `check` stop with exit code 1 and `runtime_unknown`, and their `message` says so. `resume`
shows a hold for the runtime and creates nothing.

After an upgrade the pin stays. A moved helper, changed bytes or another version stop workers,
checks and requests with `runtime_changed` until the pinned runtime is restored or a new run
starts with a new pin. A read-back stays possible.

### Save a worker

Call `prepare` directly before the worker is created, also for a replacement. Start the worker
only if `decision.submission_allowed` is true. An equal repeat finds the intent and stops with
`effect_unknown`, because the first call may have started the worker.

```bash
python3 -I -B "$RECOVERY" prepare --pin "$PIN" --work "$WORK" <<'JSON'
{"schema_version": 1, "kind": "recovery_worker_request",
 "identity": {"project_id": "example", "task_id": "task-01-demo", "assignment_id": "T-01",
              "role": "implementer", "attempt_id": "T-01.implementer.1", "operation_id": "green"},
 "operation": {"type": "worker", "target": "T-01",
               "payload_digest": "0000000000000000000000000000000000000000000000000000000000000001",
               "external_reference": {"value": null, "reason": "not_external"}},
 "expected_effect": {"value": null, "reason": "not_described"},
 "snapshot": {"inputs": {"value": null, "reason": "not_measured"},
              "dependencies": {"value": null, "reason": "not_measured"},
              "requirements": {"value": null, "reason": "not_measured"},
              "policy": {"value": null, "reason": "not_measured"},
              "command": {"value": null, "reason": "not_measured"},
              "environment": {"value": null, "reason": "not_measured"}},
 "policy_generation": {"value": 1, "reason": null},
 "artifact": {"value": {"reference": "commits/test",
              "digest": "0000000000000000000000000000000000000000000000000000000000000002"},
              "reason": null},
 "obligations": [{"obligation_id": "AC-1", "role": "reviewer"}],
 "repair_budget": {"value": null, "reason": "no_repair"},
 "review": {"value": null, "reason": "not_reviewed"},
 "cost_reference": {"value": null, "reason": "not_reserved"}, "reason": null,
 "measurements": {"coverage": {"value": null, "reason": "not_measured"},
                  "duration": {"value": null, "reason": "not_measured"},
                  "expense_references": []},
 "grant": null, "purpose": "ordinary",
 "remaining_reservation": {"value": null, "reason": "not_reserved"}, "new_risk": false}
JSON
```

`artifact` is the last verified intermediate result, and `obligations` are the duties that are
still open. `resume` shows both after an interruption.

When the worker has reported, verify its effect and settle the operation. Evidence must be
observed after the saved step. Use `applied`, or `verified-unapplied` when it is proven that the
worker did nothing. The action settles workers only. A check settles itself, and a provider
operation is settled by the delivery controller.

```bash
SETTLED_AT="${SETTLED_AT:-$(python3 -c 'from datetime import datetime, timezone
print(datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%S.%fZ"))')}"
python3 -I -B "$RECOVERY" settle --work "$WORK" <<JSON
{"schema_version": 1, "kind": "recovery_settlement",
 "identity": {"project_id": "example", "task_id": "task-01-demo", "assignment_id": "T-01",
              "role": "implementer", "attempt_id": "T-01.implementer.1", "operation_id": "green"},
 "expected_revision": 1, "state": "applied",
 "evidence": {"source": "coordinator", "reference": "commits/feature",
  "digest": "0000000000000000000000000000000000000000000000000000000000000003",
  "authoritative": true, "target": "T-01",
  "payload_digest": "0000000000000000000000000000000000000000000000000000000000000001",
  "external_reference": {"value": null, "reason": "not_external"}, "observed_at": "$SETTLED_AT"}}
JSON
```

Repeat `settle` with the same evidence, also the same `observed_at`, and it returns the saved
record. The variable keeps the time for that. Unset it for the next worker. Other evidence for a
settled operation gives `revision-conflict`.

### Run or reuse a check

`check` calls `scoped-verification.py run`. That helper alone allows reuse, under the
conditions of [scoped verification](USAGE.md#scoped-verification). Name every file, tool,
policy and requirement that the check depends on and that Git does not track. Without at least
one `policy` and one `requirements` path the inputs count as unknown and nothing is reused.

```bash
python3 -I -B "$RECOVERY" check --pin "$PIN" --work "$WORK" --limit 600 <<JSON
{"schema_version": 1, "kind": "recovery_check_request",
 "identity": {"project_id": "example", "task_id": "task-01-demo", "assignment_id": "T-01",
              "role": "validator"},
 "review": {"value": "reviews/T-01/1", "reason": null}, "check": "test",
 "task": "$TASK", "ai_dir": null,
 "dependencies": [], "tools": ["git"],
 "policy": ["$ORCHESTRAIL_HOME/rules/contract-verification.md"], "requirements": ["$TASK/state.md"],
 "policy_generation": {"value": 1, "reason": null},
 "artifact": {"value": null, "reason": "none"},
 "obligations": [{"obligation_id": "AC-1", "role": "reviewer"}],
 "repair_budget": {"value": null, "reason": "no_repair"},
 "cost_reference": {"value": null, "reason": "not_reserved"}, "reason": null,
 "measurements": {"coverage": {"value": null, "reason": "not_measured"},
                  "duration": {"value": null, "reason": "not_measured"},
                  "expense_references": []},
 "grant": null, "purpose": "ordinary",
 "remaining_reservation": {"value": null, "reason": "not_reserved"}, "new_risk": false}
JSON
```

A verdict may use only a result with `evidence: current` and without a `blocker`. Exactly then
the exit code is 0. Exit code 0 means usable evidence and not a passed check. Read `command_status`:
a nonzero `code` in it is a finding, also of a reused check.

| `command_status` | Meaning |
|---|---|
| `exit` with `code` | The check ended. Only 0 is a passed check. Only this form can be current evidence |
| `signal` with `signal` | A signal ended the check. The outcome stays open and stops its review |
| `start-error` with `detail` | The check did not start. The blocker is `start-error` |
| `aborted` with `label` | The end of the check is not known. It is no evidence |
| `null` | This call has no result of the check, for example after a stop |

A reused check replaces no review: `independent_review` is always
`required`. One review has at most two launches of a check, and after a second change of the
inputs it records a blocker.

### See what is open

`resume` collects the checkpoint reconciliation, the repair status of every leaf, the delivery
record of the specification, the private journal and the measured runtime.

```bash
python3 -I -B "$RECOVERY" resume --pin "$PIN" --work "$WORK" --task "$WORK/$TASK" \
  --harness claude --no-policy <<'JSON'
{"schema_version": 1, "kind": "recovery_resume_request",
 "project_id": "example", "task_id": "task-01-demo",
 "policy_generation": {"value": 1, "reason": null}, "purpose": "ordinary",
 "remaining_reservation": {"value": null, "reason": "not_reserved"},
 "grants": [], "coverage": {"document": null, "reason": "not_supplied"}}
JSON
```

| Field | Use |
|---|---|
| `operations` | Every saved operation with its state and next action |
| `verified_references` | Last verified intermediate results, the newest first |
| `obligations` | Duties that are still open |
| `holds` | Reasons that stop work. Report each one |
| `next_actions` | What is due, read-backs first |
| `repair` | Used repair slots and at most one that is left |
| `authorizes_retry` | Always false. No output of `resume` is a grant |

Exit 0 means that the reading is complete, also with holds. A task without checkpoints or without
a delivery shows `checkpoint_absent` or `delivery_missing`. A delivery directory, record or
`spec_path` that cannot be read or matched, or that leads through a link inside the repository,
shows `delivery_refused` and stops every role, because an open request may be hidden there. Use
the coverage reason `not_supplied` only if no [coverage record](OBLIGATION-COVERAGE.md) was requested, and
`coverage_invalid` or `coverage_unavailable` after exit code 2 or 3 of that call.

### Judge one request

`decide` shows the decision for facts that you supply. This first request has no grant and
stops with exit code 1.

```bash
python3 -I -B "$RECOVERY" decide <<'JSON' || test "$?" -eq 1
{"schema_version": 1, "kind": "recovery_request", "project_id": "example",
 "operation": {"type": "provider", "target": "example/repository#7:main",
               "payload_digest": "0000000000000000000000000000000000000000000000000000000000000004",
               "external_reference": {"value": "merge:example/repository#7:main:0001", "reason": null}},
 "record": null, "used_grant_ids": [],
 "snapshot": {"inputs": {"value": null, "reason": "not_measured"},
              "dependencies": {"value": null, "reason": "not_measured"},
              "requirements": {"value": null, "reason": "not_measured"},
              "policy": {"value": null, "reason": "not_measured"},
              "command": {"value": null, "reason": "not_measured"},
              "environment": {"value": null, "reason": "not_measured"},
              "runtime": {"value": null, "reason": "not_measured"}},
 "policy_generation": {"value": 1, "reason": null}, "runtime": null, "receipt": null,
 "grants": {"submit": null, "read_back": null},
 "counters": {"launches": 0, "input_changes": 0, "attempts": 0}, "purpose": "ordinary",
 "remaining_reservation": {"value": null, "reason": "not_reserved"}, "new_risk": false,
 "now": "2026-01-31T10:00:00Z"}
JSON
```

| Decision | Meaning |
|---|---|
| `reuse` | The effect or the evidence is there. Continue without a new start |
| `rerun` | One start is allowed now |
| `stop` | Start nothing. `reason` names the cause and `next_action` the next step |

## Provider requests

The command sends none. Every request goes through the delivery controller. Add the object
`recovery` to the session actions `begin-publication`, `confirm-unapplied`,
`reconcile-publication` and `recover`. Its `pin` is the content of the pin file.

```json
{"schema_version": 1, "kind": "recovery_part", "project_id": "example", "task_id": "task-01-demo",
 "policy_generation": {"value": 1, "reason": null}, "pin": null, "grant": null,
 "purpose": "ordinary", "remaining_reservation": {"value": null, "reason": "not_reserved"},
 "snapshot": {"inputs": {"value": null, "reason": "not_measured"},
              "dependencies": {"value": null, "reason": "not_measured"},
              "requirements": {"value": null, "reason": "not_measured"},
              "policy": {"value": null, "reason": "not_measured"},
              "command": {"value": null, "reason": "not_measured"},
              "environment": {"value": null, "reason": "not_measured"},
              "runtime": {"value": null, "reason": "measured by the controller"}},
 "artifact": {"value": null, "reason": "none"}, "obligations": [],
 "repair_budget": {"value": null, "reason": "no_repair"},
 "review": {"value": "reviews/T-01/1", "reason": null},
 "cost_reference": {"value": null, "reason": "not_reserved"},
 "measurements": {"coverage": {"value": null, "reason": "not_measured"},
                  "duration": {"value": null, "reason": "not_measured"},
                  "expense_references": []}}
```

A lost reply, a timeout or a crash leaves the operation open. Read the live state back and
settle it. Never send the request again before that. A second attempt needs a proven
nonapplication, a new submit grant, an unchanged runtime and one of three attempts.

With an active testing policy the session itself refuses `begin-publication` without the part
while an effect is pending. With the part the controller answers with the code, the decision
and the operation key.

A pending effect without a recovery record is settled only without the part.

## Grants

A grant is a record that the owner supplies. The command never makes one. A submit grant allows
one attempt. A read-back grant can be used until it ends.

```json
{"schema_version": 1, "kind": "recovery_grant", "grant_id": "approval-1", "operation": "read-back",
 "project_id": "example", "target": "example/repository#7:main", "policy_generation": 1,
 "issued_at": "2026-01-31T10:00:00Z", "expires_at": "2026-01-31T12:00:00Z", "revoked": false,
 "authority": {"reference": "approvals/1",
               "digest": "0000000000000000000000000000000000000000000000000000000000000005"}}
```

Pass it as `grant` of a worker, check or provider request, or in `grants` of `resume`, which only
shows what it would allow. An ordinary check needs no grant. If it names one, the check is judged
without it but uses it up.

## Limits

**Trust.** Digests show equal bytes and never who wrote them. Whoever can write the local records
can forge them. Live use needs a host that the owner controls.

**Runtime.**

- `loaded`, the path of a used helper, is a statement of the calling program. The command states
  its own files and cannot tell what a worker loaded.
- A sibling helper file beside the command counts as loaded, also if this call did not use it.
- Each component has its own moment of measurement. A change between two moments is not seen.
- A detached child of a version probe may stay after the probe.
- A slow version probe can make another delivery find the shared lock busy. It can ask again.

**Checks.**

- A check that ignores the stop signal may survive the time limit. Its review stays stopped.
- Undeterminable inputs, such as a link out of the work tree, make every run stale and use up the
  launch limit.
- A renamed review reference gets a new launch budget. Keep the reference of a review.
- A change after the second look can start one counted check although reuse was decided.
- Only the direct output mode works.

**Records.**

- A removed journal row is noticed only if another row names it.
- About 5,000 operations is the limit of `resume`. Above it the call returns 2. Never cut the
  journal. Start nothing new and ask the owner.
- A recovery part has at most 64 KiB.
- `resume` cannot tell whether checkpoint and repair documents belong to another task. Name the
  right directory.
- A hard link to a specification is another file for `resume`. If `spec_path` names it, the result is
  `delivery_missing` although the delivery exists. Name the path that the delivery uses.
- The closure proof of the [finalization events](FINALIZATION-EVENTS.md) does not read the guarded
  attempts. A damaged or edited delivery record with an open attempt can therefore still count as a
  proven finish. Deliveries that the controller completed are judged correctly.

## Private data

The journal is in `orchestrail-recovery` of the Git common directory, readable only by its user,
shared by all worktrees and never committed. Provider records are in the delivery record. Store
references and digests there, never secrets. If the ID of a permit is secret, use its digest as
`grant_id`.

## Rollback

Set `ORCHESTRAIL_VERIFIED_RECOVERY=off`. `/spec-run` then works as before, and safe checks run
again. Nothing is deleted. An open effect stays pending: an ordinary request for it is refused,
and it is still settled by a read-back through the delivery controller. Keep
`orchestrail-recovery` and the pin file until every operation is settled.

Settle every open guarded request before you use an earlier release. Its session does not know the
recovery records. It settles the request alone, and the saved attempt then stays `uncertain` for good.
