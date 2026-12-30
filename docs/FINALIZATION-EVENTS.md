# Finalization events

The observer keeps one private event for each verified finish of a task, so that a later review
cannot miss it. It is off by default. It never starts, repeats or completes a finalization, and
the delivery and finalization scripts do not know it. It uses no network, no scheduler and no
run log.

| Script | Purpose |
|---|---|
| `scripts/retro_observer.py` | Runs a pass, shows the state and handles leases. You start every command yourself |
| `scripts/retro_hint.py` | Optional. Saves the output of a finish and leaves a pointer to it |

A finish counts as verified only through the exact response of `finish` that somebody saved, or
through the finalization receipt in a delivery record. A journal, a completion marker, an archive
or a hint alone proves nothing.

## Policy

Create a private directory (mode 0700) outside Git and outside the log store, and in it a policy
file with mode 0600:

```json
{
  "schema_version": 1,
  "kind": "observer_policy",
  "policy_id": "sample-policy",
  "revision": 1,
  "enabled": false,
  "project_id": "sample-project",
  "registry": "/absolute/private/registry",
  "checkouts": ["/absolute/checkout"],
  "tasks": [
    {"task_id": "sample-task", "aliases": [".ai/tasks/todo/sample"], "result_ids": []}
  ],
  "closures": [],
  "roster": null,
  "hints": false,
  "retention": {"confirmed": false, "reference": null},
  "interval_seconds": 3600,
  "lease_seconds": 600,
  "deadline_seconds": 3600
}
```

All fields are required and no others are accepted.

| Field | Meaning |
|---|---|
| `policy_id`, `revision` | Name and version of the policy. Raise `revision` with each change |
| `enabled` | Permits passes and new leases |
| `project_id` | Identity of the project. A registry belongs to one project |
| `registry` | Absolute path of an existing private directory (mode 0700), one for each project |
| `checkouts` | Absolute physical paths of all worktrees of the project whose evidence counts. `cd <checkout> && /bin/pwd -P` prints the path. See [Limits](#limits-of-the-evidence) |
| `tasks` | Stable task ID, its relative task paths and the results of its assignments |
| `closures` | Finishes that you name yourself, with the paths of their evidence |
| `roster` | Absolute path of the assignment roster, or null |
| `hints` | Permits the hint script to write and the pass to read hints |
| `retention` | Confirms that the evidence is kept, with a reference to your rule |
| `interval_seconds` | How often you intend to run a pass. Nothing starts it for you |
| `lease_seconds`, `deadline_seconds` | Length of a lease, and age at which an assignment without a heartbeat counts as interrupted |

An entry of `closures` has the fields `project_id`, `task_id`, `mode`, `response`,
`delivery_record`, `journal`, `state`, `archives`, `parent_run` and `corrections`. The mode
`standalone` uses `response`, and `managed` uses `delivery_record`. Test an entry with
`check --candidate <file>`, where the file is private too (mode 0600). This needs no policy and
stores nothing.

## Start

1. Get the [approvals](#required-approvals). Create the registry directory and the policy.
2. Confirm `retention` and set `enabled` to true.
3. Run a pass:

   ```bash
   python3 -I scripts/retro_observer.py reconcile --policy /absolute/private/policy.json
   ```

4. Read `closures`, `gaps`, `triage` and `reasons` of the result. Repeat the pass at your interval.
   An equal pass changes nothing.

| Exit code | Meaning |
|---|---|
| 0 | A pass found nothing open, `status` found nothing open in the registry and the roster, or the operation was accepted |
| 1 | Open items or a refused operation. The reasons name them |
| 2 | Invalid input |
| 3 | The registry is busy or unavailable |

Provisional deliveries, reconciliation items, held effects and open interruptions give 1 too. A
busy lock is tried three times without a pause. After the answer `busy` run the pass again.

### Optional hints

Set `hints` to true in the policy and `ORCHESTRAIL_OBSERVER_POLICY` to its absolute path in the
environment of the session. Then two workflows have one more step:

- A standalone finalization passes the output of `finish` through `retro_hint.py relay`. The relay
  prints the output first. Then it saves the exact bytes in `responses` and a pointer in `hints`.
- A delivery runs `retro_hint.py managed` once after its finalization receipt is saved. The next
  pass finds the receipt in the delivery record. Publication needs no other hint, because every
  pass reads the record again.

Without the variable both workflows run as before. The script writes nothing if the policy is
disabled, has `hints` off, does not confirm the retention with a reference or does not list the
checkout, or if the registry is inside a Git repository. It takes no lock, stops the save after one
second, prints no message and exits with 0. So a missing hint is no error message. Look for the
finish in the next pass.

The hint script checks only these conditions, the names of the policy fields and the modes of the
files. A pass checks the whole policy, so it can refuse a policy under which a hint was saved. Run
a pass after each change of the policy.

Only the condition in the workflow keeps the relay out of a finalization that a delivery started.
The script cannot see who called it. It recognizes a dry run by its response and saves nothing.

Output above 16 MiB is passed on, but not saved.

The relay ignores SIGHUP, SIGINT, SIGQUIT and SIGTERM after Python has started, but any other signal
that ends a process can end it before the output is complete, for example SIGKILL or SIGUSR1. Output
is also lost if the relay cannot start. Then run `finish` again without the relay. This is safe under
these conditions:

- `finish` needs the present revision of the journal. The first call changed it, so take `revision`
  from a new `inspect`.
- In the checkout of the finalization it checks everything again. If nothing changed, it returns a
  complete response again and keeps the finalization record. If something changed, it is blocked and
  names the cause.
- In a specification worktree on another branch that contains the integrated tip, it answers from
  the complete journal and writes nothing.
- After the worktree is removed it cannot answer any more.

To keep the repeated response for the observer, run it through the relay later in the same way, or
save the exact output yourself in a private file and name it in `closures`.

## Status, claim and result

`status --policy <file>` shows the registry and what is open in it and in the roster. It does not
read the evidence. Only a pass finds unresolved sources and finishes without a proof, so `status`
can end with 0 while a pass ends with 1. It changes nothing and works under a disabled policy.

A consumer reviews one version of an event:

1. `claim --policy <file> --event <event ID> --version <number>` returns a token and its expiry.
2. Before work that must not run twice, `start-effect` records it with `--effect <name>`. Start the
   work only if the exit code is 0. `settle-effect` records its outcome with the same
   `--effect <name>` and `--evidence-digest <SHA-256>`.
3. `save-result` stores the bytes of a private file named by `--result`.
4. `acknowledge` with `--result-digest <SHA-256>` marks the version as done.

Steps 2 to 4 also take `--policy` and `--event`. All of them except `settle-effect` take
`--version` and `--token` too. `--token` is visible in the local process list while the command
runs.

If new evidence arrives during the lease, a new version becomes pending and the old token is
refused. After the expiry the next pass ends a lease as done if its result is stored, otherwise the
version is pending again. An event with an unsettled effect is never leased again by itself. Settle
the effect with evidence first.

Count finishes by event ID and not by rows. An entry of `closures` keeps its own row beside a
hint for the same finish.

## Triage of assignments

A pass compares the roster with the signals of the assignments. A lost session gives one
provisional item, never a finish. A later finish is linked to it, and the lost signal stays visible.

A finished project keeps its entries in the roster, marked `closed`. The registry does not store
that an assignment was closed, so without the roster its interruptions are open again and every
pass reports `roster_incomplete`.

The sweep does not report an attempt without expected phases, signals and watermark, or a stream
without a watermark.

## Corrections

Put a late defect or a proven reopening into `corrections` of the entry in `closures`. If the
finish has a delivery record, put it on the `managed` entry. A correction on a `standalone` entry
beside it gives `facts_incomparable`, and a later closure then stays `reopening_unproven`.

Register a reopening with a pass before the task is finished again. The second finish replaces the
journal at the same place, and its closure replaces the state file. After that the correction is refused,
for example with `journal_changed` or `state_changed`, and the second finish stays
`reopening_unproven`.

`recorded_at` is the time of the reopening and not of its registration. It is later than the first
finish and earlier than the start of the second finalization.

Once its finish and its corrections are registered, you can remove an entry from `closures`. If the task
is finished again, remove it, because the entry then becomes unresolved in every pass.

### Late reopening

If the task was finished again before its reopening was registered:

1. Wait until the cleanup removed the worktree of the second finish. While its journal is in place, the
   first finish gives `journal_changed`. Keep the archives of both cleanups.
2. Get a checkout of the first closure. The first command lists every commit that changed the archived
   state file, with the latest one first. These are the closures and also each commit that moved the task
   back. A closure contains the file, so
   `git -C <checkout> show <commit>:<completed-task>/state.md` prints it. For a commit that moved the task
   back this command fails. Take the closure that belongs to the first finish. With another commit
   the pass gives `state_changed`, or `state_missing` if the file is not there. `<completed-task>` is the
   relative path of the archived task, and `<closure-checkout>` a new physical path outside every other
   checkout:

   ```bash
   git -C <checkout> log --format='%H %cI %s' -- <completed-task>/state.md
   git -C <checkout> worktree add --detach <closure-checkout> <commit>
   ```

3. Add `<closure-checkout>` to `checkouts`. Name the first finish in `closures` with its response or
   delivery record, `<closure-checkout>/<completed-task>/state.md` as `state`, the archives of the
   specification as `archives` and the reopening in `corrections`.
4. Run a pass. It registers the reopening and then the second finish, if its response or receipt is kept.
5. Remove the entry and `<closure-checkout>` from the policy. Then you can remove this worktree.

## Retention

Keep the registry, the saved responses, the delivery records, the journals and the cleanup archives
for as long as somebody can review or dispute a finish. The observer deletes nothing. A lost hint
costs nothing if its response is still in `responses`, or if an entry in `closures` names the response
or the delivery record. A pass finds a delivery record only through a hint or an entry. A response that is
lost before a pass registered its finish leaves a standalone finish unresolved, and nobody may write
a replacement. If the journal is lost too and nothing else names the finish, no pass shows it.

## Repair of a damaged registry

With `registry_damaged` or `unsupported_version` the registry refuses every write. Nothing repairs
it automatically.

1. Stop all commands and copy the whole registry directory.
2. Restore the missing or damaged file from a retained copy, unchanged. Proofs and results have
   their SHA-256 as name, so you can check them.
3. If there is no copy, keep the damaged directory, name a new empty one in the policy, copy
   `responses` and `hints` into it with their modes, and run a pass. Finishes with retained evidence come back.
   Results, leases and effects do not. Before a review runs again, find out whether its earlier
   effects happened.

A file `.report-<32 hex digits>.tmp` directly in the registry directory is the rest of an
interrupted hint. No pass reads it, and you may remove it when no hint is being saved.

Other names in `hints` and `responses` are reported as invalid, except an empty staging file
`.report-<32 hex digits>.tmp`.

## Clock confirmation

If the time goes back, the registry marks its clock as `uncertain`, and claims, recovery and triage
are suspended. Correct the clock of the host. Then confirm it with the registry revision that
`status` shows:

```bash
python3 -I scripts/retro_observer.py confirm-clock --policy /absolute/private/policy.json --revision 7
```

A clock that is only too fast cannot be detected.

## Limits of the evidence

- A digest proves equal bytes. It does not prove who wrote them.
- A complete journal of a listed task in a listed checkout is a gap with `finish_response_missing`,
  also if nothing else names the finish. Such a row has `journal` as source. It creates no event. It
  disappears when the finish is registered. A damaged or unreadable journal is a gap too, and a listed
  checkout whose journals cannot be read is one gap.
- One finish can have two rows. A hint, an entry or another source without the digest of the journal
  can also mean an earlier finish or another task, so its row stands beside the row of the journal.
  The same happens if the journal grew after the finish and before the first pass: the saved response
  gives `journal_changed` and the journal `finish_response_missing`. Only a refused source that names
  the digest of the same journal shows the gap in its own row instead.
- A pass does not find a finish of a task that is not in `tasks`, or in a checkout that is not in
  `checkouts`. It reads only the fixed places of the journals and searches nothing. If the checkout
  of a finish was removed and no listed checkout has a copy of its journal, only a saved response, a
  receipt, a hint or an entry in `closures` can show the finish.
- The name of a journal comes from the physical path of its checkout. An existing checkout that is listed
  through a symbolic link, in other letter case or in another Unicode form is one gap with
  `checkout_not_physical`, and no journal is read through it. An entry of `closures` whose `journal` or
  `state` is below such a path has the same cause, also in `check`. If a directory above a checkout cannot
  be listed, a pass finds a link in its path, but no other letter case or Unicode form. It does not
  recognize a second mount of the same directory.
- After the cleanup the digest in the response or receipt chooses the journal among the archives. If two
  intact archives hold different bytes of the same closure, its finish stays unresolved with
  `journal_changed`. If you know which one the cleanup of this finish made, name only that archive in
  `closures`.
- Finishes from before the observer was enabled are shown too. To settle one, name its evidence in
  `closures`, or leave its task out of the policy. An entry without a saved response or a receipt
  stays a gap, and without the task no later finish of it is found either.
- A hint without a response digest and without a delivery record stays unresolved in every pass,
  because it can mean a later finish that nobody else named.
- The cost of an event is always provisional. The final cost belongs to the delivery report.
- The state is only as recent as the last pass.
- The text at the start of [the verifier](../scripts/retro_closure.py) lists what a proof does not
  show.

## Required approvals

These need separate decisions of the owner: enabling the policy, the retention rule, the interval,
the sources of evidence, any scheduler, and hints in live sessions. Do not enable hints before
these suites pass on the integrated revision:

- `scripts/check-delivery-cleanup.py`
- `scripts/check-delivery-integration.py`
- `scripts/check-finalization-safety.py`
- `scripts/check-finalization-worktree.py`

## Rollback

1. Unset `ORCHESTRAIL_OBSERVER_POLICY`. The workflows run as before from the next command on.
2. Set `enabled` to false. New passes and leases are refused. `status` and the end of leased work
   stay available.
3. Keep the registry directory. It holds results that no other file has.
4. Bind finishes by hand in the delivery report again. It never needed the observer.
