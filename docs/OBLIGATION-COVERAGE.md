# Obligation coverage

`coverage` is an optional operation of the instruction meter. It answers two questions
about one task. Before an action: has the acting role read everything that it must read?
After an action: is every obligation also proven, and did an independent list confirm that
none was forgotten? It can also compare two finished records.

The operation is off by default. No workflow, rule or hook calls it. It reads files and
prints one JSON record. It writes no file and uses no network and no clock.

## Run it

```bash
python3 -I scripts/measure-context.py coverage --input /absolute/input.json \
  --phase before --root . --work . --task /absolute/task-directory
```

| Option | Meaning |
|---|---|
| `--input` | One JSON file of at most 16 MiB: a `coverage_input`, or a `coverage_comparison` with the phase `after` |
| `--phase` | `before` or `after` the action |
| `--root` | Directory with `rules/`, `workflows/` and `harness/`. The default is the checkout of the meter |
| `--work`, `--task` | Directories of the project and of the task |

Paths in the input start with `root:`, `work:` or `task:`. A path whose option is absent is
refused.

| Exit code | Causes |
|---|---|
| 0 | The decision is `complete`, or the two arms are `equal` |
| 1 | The decision is `gaps`, or the arms are `denied` or `unknown`. A file that changed during the call is a gap with the reason `source_unavailable` |
| 2 | Invalid input: malformed, too large or too deeply nested JSON, a repeated key, a missing input file, a missing or wrong base option, two names for one file, an unknown workflow, harness, feature or value (also in the condition of a listed obligation), a malformed condition, a loaded instruction file that is not UTF-8, or a broken load declaration (see [Loads](#rules-for-callers)) |
| 3 | No decision was possible: the interpreter or the transform is unavailable, an instruction file cannot be opened or changed during the call although the result would be complete, or the operation refused its own result |

With 2 and 3 there is no standard output. Never read 3 as a decision about coverage.

## Input

All fields are required and no others are accepted. An observation is `{value, reason}`,
where exactly one of the two is null. A reference is `{path, heading}`, and a null heading
means the whole file. A heading may be a path such as `## Limits → ### Scope`. A path may
leave out levels, so `### Scope` names the same section if the file has it only once.

| Field | Contents |
|---|---|
| `project_id`, `task_id`, `record_id`, `revision` | Identity of the record |
| `cutoff` | UTC time. Nothing may be observed later |
| `delivered_revision` | Observation of the revision that the evidence must be about |
| `action` | Role, phase, boundary and purpose of the action. Research and protective actions name an authority document, and research also a remaining reservation |
| `scopes` | For each role and phase: attempt, epoch, actor, workflow, harness, authorized paths, the pinned release and sources, and what is in effect and revoked now |
| `features` | Observations of the features that load conditions use. A feature with a value must be registered. A feature without a value has no effect, whatever its name is |
| `author`, `review` | The obligation lists of the author and of an independent reviewer. `review` may be null before an action |
| `interfaces`, `changes` | Changed interfaces with all parties, and each change with its route |
| `receipts`, `transfer_observation`, `transfers` | What each role read, and the observed deliveries |
| `evidence`, `waivers` | Results of checks, decisions and approvals, and exclusions with an authority document |
| `measurements` | Optional amounts. They are shown and never decide anything |

The phases are `research`, `specification`, `planning`, `tests`, `implementation`, `review`,
`repair`, `closure` and `memory`. The text at the start of
[the transform](../scripts/obligation_coverage.py) describes the rules, and its validators
define every field exactly.

This first call for a planner has no receipts yet:

```json
{
  "schema_version": 1, "kind": "coverage_input",
  "project_id": "example", "task_id": "example-task", "record_id": "planning-1", "revision": 1,
  "cutoff": "2026-01-02T00:00:00Z",
  "delivered_revision": {"value": null, "reason": "not_delivered"},
  "action": {"action_id": "plan", "boundary": "entry", "role": "planner", "phase": "planning",
             "purpose": "ordinary", "authority": null, "remaining_reservation": null},
  "scopes": [{
    "role": "planner", "phase": "planning", "attempt_id": "planner-1", "epoch": 1,
    "actor": "worker-a", "workflow": "discovery-design", "harness": "claude",
    "authorized_paths": ["root:docs/OBLIGATION-COVERAGE.md"],
    "pin": {"policy": "policy-1", "release": "release-1", "model": "model-a", "sources": []},
    "effective": {"policy": "policy-1", "release": "release-1", "model": "model-a",
                  "revoked": []}}],
  "features": {},
  "author": {"actor": "worker-a", "shared_at": "2026-01-01T00:00:00Z", "obligations": [{
    "obligation_id": "know-the-limits", "role": "planner", "phase": "planning",
    "source": {"path": "root:docs/OBLIGATION-COVERAGE.md", "heading": "## Limits"},
    "condition": null, "proof": "reading", "interfaces": [], "depends_on": [],
    "surfaces": []}]},
  "review": null, "interfaces": [], "changes": [], "receipts": [],
  "transfer_observation": {"value": null, "reason": "not_observed"},
  "transfers": [], "evidence": [], "waivers": [], "measurements": {}
}
```

With `--phase before` it returns 1. `missing` names `know-the-limits` with the reason
`receipt_missing`, and every load of the workflow with `source_unauthorized`. Add the paths
of these loads to `authorized_paths` and call again. The rows in `expected` then hold the
current digest of each source. Pin the loads with these digests, give the sources to the
role and record one receipt for each. The next call returns 0.

## Result

| Field | Meaning |
|---|---|
| `decision` | `complete` or `gaps` |
| `expected` | Every obligation with its source, condition, reading, technical and procedural state |
| `covered`, `missing`, `stale`, `conflicting`, `pending` | Each expected obligation is in exactly one of these |
| `excluded` | Obligations with a condition known to be false or a current waiver |
| `gaps` | Problems that belong to no single obligation, such as a changed pin |
| `for_review` | Missing and contradictory obligations for an independent review |
| `scopes` | Pin state and the sources that a resumed worker may still use |
| `routes`, `interfaces` | Result for code and documentation separately, and the changed interfaces |

A comparison returns `equivalence`, its reasons and the missing, extra, disputed and stale
obligations of each arm.

## Rules for callers

**One name for each file.** If two paths of the input or of the derived loads lead to the
same file, the input is refused, because the checks compare names. This includes links and
a directory that holds the file. When `--root` and `--work` are the same tree, name
instruction files with `root:` everywhere, as the derived loads do. When `--work` is a
worktree, point `--root` at the same worktree, so that both name the same files.

**One owner for each obligation.** Name the source of one obligation ID with the same heading
in every list and for every role. Two spellings of one section are an `owner_conflict`. A
waiver for a contract must name its ID exactly as `expected` prints it.

**Loads.** The operation adds the workflow file, the always-loaded sources of the harness
and everything they load. An unknown condition counts as required. A list that also names
such a load must use the ID `load:<path>` and repeat the condition text exactly:

- One condition keeps its declared text.
- Conditions on one way to the file are sorted and joined with `and`.
- Several ways are sorted and written as `(first) or (second)`.
- A file that is also loaded without a condition has the condition null.

Copy the text from `expected` or `excluded` instead of writing it by hand. The conditions
of all listed obligations are read in this form: comparisons joined with `and`, or several
ways in sorted order. Any other text is refused, and so is a feature or value that is not
registered. A registered feature that the record does not observe makes a condition unknown.

Pin a load as the whole file, with a null heading. Otherwise the scope has the difference
`load_unpinned`.

A declaration that names a missing or repeated section is broken, whatever its condition is.
The message names the declaring file, the loaded file and the heading. A loaded file that is
missing is a gap with the reason `source_missing`. If its condition is known to be false, no
gap would show the problem, so the declaration counts as broken.

**Authorized paths.** Every role from the implementation on must read the contract files of
all changed interfaces, so its authorized paths must contain them. Followed dependencies can
name more files. Authorize them for the role of the row, and call again until no new ones
appear.

**Dependencies.** With a recorded change, an obligation also depends on what the owners of its
dependencies depend on. An owner counts if its section is the dependency or a part of it. The
position in the file decides this, not the spelling of the heading. `expected` prints one
spelling of each section. A receipt or an input of evidence may use another one, if it names
exactly the same part of the file.

**Interfaces.** Give each restriction an ID of its own. If a party lists a general ID such as
`run-tests`, every change with an obligation of that ID must name the interface. If a party
lists a load that no workflow of the record declares, it stays open with the reason
`obligation_unlisted` until a list names it. If only a
party lists a load for a role, its row joins the conditions of other workflows. This text is
for display and can hold ways inside ways, which a list may not repeat. Do not copy it into
a list. Copy the rows whose `origins` contain `derived`.

**Changes.** From the review on, each surface of a change needs an obligation.

- One obligation may close several surfaces or sites of the same route, but never of both.
- A surface that is planned for a later phase leaves its route `pending` while the decision
  can already be `complete`.
- A waiver can exclude any surface except a required publication.
- The value `unknown` of `after_finding` is reserved and case sensitive. `Unknown` is an
  ordinary finding.

**Evidence.** Name the owner section and every dependency with its digest. For a surface,
name the whole changed file and the dependencies that are followed from it. The row in
`expected` lists them as `depends_on`, without their digests. The meter prints the digest of
a section or, without `--section`, of a whole file. For a `root:` path give the directory of
`--root` as `--work`:

```bash
python3 -I scripts/measure-context.py evidence make --work . \
  --path work:docs/OBLIGATION-COVERAGE.md --section "## Limits"
```

**Review list.** After an action the list in `review` must be independent. Otherwise the
result has one of the gaps `review_absent`, `review_changed`, `review_empty`,
`review_dependent` or `review_late`.

- `digest` is the SHA-256 of the UTF-8 bytes of the obligations as compact JSON: keys sorted,
  no spaces, no escapes for non-ASCII text, and the obligations sorted by their own compact
  JSON. The order inside an obligation, such as in `depends_on`, counts. This command prints
  it for a file that holds only the array of obligations:

```bash
python3 -I -c 'import hashlib, json, sys; c = lambda v: json.dumps(v, ensure_ascii=False, sort_keys=True, separators=(",", ":")); print(hashlib.sha256(c(sorted(json.load(open(sys.argv[1], encoding="utf-8")), key=c)).encode()).hexdigest())' obligations.json
```

- `sealed_at` must not be later than `shared_at` of the author.
- `actor` must differ from the actor of `author` and from the actor of every scope with the
  phase `implementation` or `repair`. Only the names are compared.

**Comparisons.** A `coverage_comparison` has the fields `schema_version` (1), `kind`,
`baseline`, `arms`, `treatment_differences` and `resources`. `baseline` has the form of
`review`. `arms` holds the printed `after` records as `control` and `candidate`, and
`resources` holds measurements for both, which may be `{}`. A treatment difference is
`{name, control, candidate}`. Both arms need the same project, task, cutoff, and role and
phase of the action, but different `record_id` values. `sealed_at` of the baseline must not
be later than its `work_started_at`.

Check both arms with the same sealed list as their `review`. This baseline must also list
the derived loads, because each arm is compared with this list alone. Copy them from the
rows of a first call whose `origins` contain `derived`, with their conditions.

## Limits

- A digest proves equal bytes. It does not prove who wrote a record, so a result grants no
  authority. Live use needs records from a source that the owner controls.
- Only what is recorded can be checked. An interface, consumer or change that nobody records
  is not found.
- A role without a scope is not expanded. The record can be complete although nobody in that
  role read the contracts.
- A deleted file cannot be read. Its surfaces close only through a waiver or an obligation
  whose condition is known to be false.
- An owner whose heading is missing or repeated is followed only by the text of the heading.
  If a waiver or a false condition excludes this owner, or if it belongs to a later phase, the
  unreadable heading does not block the check.
- Two arms are compared without their files. A waived contract counts for every heading that
  can mean the same section. It is no difference if the arm still requires this section under
  another heading, and both records show the same bytes at the same place. In doubt the result
  is `denied`, for example if the arms have different versions of the file.
- A contract that names a whole file and one that names the heading around all of its text
  count as two. If one arm waives the first and the other requires the second, or the reverse,
  the result can still be `equal`.
- Only UTF-8 text can be read. A binary file, a run log and a link that leaves its base
  directory are gaps with the reason `source_unavailable`.
- A file with `|` in its name cannot be read, because evidence references use this character
  as a separator. It is also a gap with the reason `source_unavailable`. Rename the file or
  name another source.
- A path with a control character is refused with exit code 2, and so is the path of a
  contract that holds ` → `.
- A byte order mark at the start of a file hides its first heading. Name the whole file or
  remove the mark.
- Two checkouts are different files. If `--root` and `--work` are separate checkouts of one
  repository, a change in one is not recognized as a change of the contract in the other.
  Use the same checkout for both.
- A finished record from an earlier form of the transform is refused. Run the check again.

## Use in a delivery report

The [delivery report](../scripts/README.md) does not read these records and is unchanged. To
refer to a finished record, use its `record_digest` as the `evidence_digest` of a coverage
claim or a quality decision, and keep the record. The digest identifies the record. The
verifier of the report still judges whether it is acceptable.

## Rollback

Stop calling the operation. It leaves no state behind, and records in your own storage stay
readable JSON. The other operations of the meter do not need `scripts/obligation_coverage.py`.
