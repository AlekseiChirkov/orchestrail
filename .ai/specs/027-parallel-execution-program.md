# 027. Parallel execution across the task graph

> **Status on 2026-12-27.** Ready for development. Q-01 through Q-03 are resolved.
> The decomposition and composite delivery contracts have shipped. This specification
> covers parallel work within one task graph. Separate worktrees for independent
> specifications belong to [044](044-parallel-spec-worktrees.md).

## Source

- Owner request, 2026-11-25, translated from Russian: make `spec-run` and
  `phase-execution` execute subtasks in parallel wherever possible; make
  `phase-discovery` decompose work to enable safe parallel execution; minimize
  development time while maintaining or improving quality.
- Owner clarifications, 2026-11-25: include independent top-level leaves and
  children of different composites; select parallel execution automatically when
  the environment and task permit; preserve the stacked PR model by implementing
  work in temporary branches in parallel and assembling the stack sequentially.
- This specification owns parallel execution within one task graph. It supersedes
  conflicting future-scope restrictions in the former spec 23 as an owner direction;
  it does not claim that existing runtime rules or accepted ADRs have already changed.

## Context & Problem

The canonical Discovery decomposition workflow permits dependency-based planning but
prohibits claims of unsupported parallel execution and specifies sequential stack order
(`workflows/discovery-decompose.md:139`, `workflows/discovery-decompose.md:143`). Full Execution delegates to
`/execution-execute` and stops before task Validation (`workflows/execution.md:88`,
`workflows/execution.md:107`). The execution loop uses sequential topological
order and propagates a stopped or failed atomic cycle
(`workflows/execution-execute.md:35`, `workflows/execution-execute.md:73`).
`/spec-run` places children in the ordinary leaf stack, builds each next
branch from its reviewed predecessor, and stops on NEEDS WORK
(`workflows/spec-run.md:226`, `workflows/spec-run.md:396`, `rules/contract-git-flow.md:54`,
`workflows/spec-run.md:392`). Those rules serialize independent implementation
as well as integration. Both versioned capability records mark concurrent agents
and isolated worktrees unknown (`harness/claude/capabilities.md:116`,
`harness/claude/capabilities.md:135`, `harness/codex/capabilities.md:27`,
`harness/codex/capabilities.md:45`).

ADR-0004 Decision 3, narrowed by ADR-0009 Decision 4, and ADR-0024 Decision 3
govern sequencing until the prospective owner direction is delivered
(`.ai/adr/0004-task-unknown-sequential-orchestration-context-roles.md:77`,
`.ai/adr/0009-task-unknown-roadmap-decisions-2026-09.md:143`,
`.ai/adr/0024-task-unknown-multi-repository-spec-run.md:80`). ADR-0024's
repository routing, repository-local stack bases and cross-repository edges remain
requirements. The migration record identifies current rule owners and workflow
names (`docs/audits/2026-11-25-rule-migration-map.md:22`,
`docs/audits/2026-11-25-rule-migration-map.md:31`,
`docs/audits/2026-11-25-rule-migration-map.md:347`). Specs 020 and 024 describe
delivered general decomposition and sequential composite delivery respectively
([spec 020 scope](completed/020-cost-aware-decomposition.md#scope),
[spec 024 scope](completed/024-composite-branch-model.md#scope)).

## Goal

Reduce the elapsed time to an independently verified result by planning coherent
independent work and overlapping its implementation in both execution entry points,
with isolated workers, ordered integration, preserved test-first history and
recoverable owner and quality gates.

## Scope

- Discovery evidence for safe concurrent execution, automatic admission and fallback,
  shared scheduling and recovery for top-level leaves and children of composites.
- Per-repository stack materialization for `/spec-run`, checkout integration for
  full `/execution`, composite gate receipts, deterministic verification and
  comparative measurement.
- Spec 020 owns general decomposition and requirement coverage. This spec consumes
  that coverage and adds scheduler evidence. Spec 024 owns the `per-composite`
  sequential model. This spec adds concurrent assembly only for new tasks as
  described in Contracts & Interfaces.

## Out of Scope

- Parallel Discovery, concurrent independent runs against the same project, and
  concurrency within a single leaf.
- Migration of started tasks, publication without its existing authorization, PR
  merges, force pushes, destructive cleanup, or changes to existing human gates.
- Throughput guarantees, paid experiments or live deployment authorization.
- Parallel execution inside the repository's own test set and its 15-minute ceiling
  (spec 029). Workers that run test sets concurrently on one host make those runs
  non-qualifying for that ceiling.
- Redesign of quick flow, model selection, general decomposition, or the sequential
  composite branch model.

## Actors & Roles

- **Owner** sets limits, resolves human gates and authorizes publication.
- **Discovery** records coverage, plan order and evidence for leaf independence.
- **Root coordinator** owns scheduling, journal, shared state, Git operations and
  integration. Workers receive bounded work orders and report immutable results.
- **Implementer** writes only in its assigned workspace. **Independent validator**
  checks a frozen candidate in a separate sandbox with writable scratch space and
  read-only candidate files. Neither may write project metadata or publish work.

## Terminology

- **Atomic leaf** is the unit of execution. A **composite** owns its children and
  supplies an integration gate, consistent with
  `.ai/principles/domain.md → ## Vocabulary`.
- An **attempt** is an execution of one leaf on pinned inputs. A **reservation**
  covers its write and exclusive resource claims until no writer is live and its
  candidate is integrated or disposition is recorded.
- A **candidate** is a frozen changeset with independent review. **Acceptance**
  occurs after verification of the integrated result. **Materialization** builds
  delivery branches in their recorded review order.
- A **checkpoint** binds a transition to immutable artifacts. A **composite
  receipt** binds a gate verdict to its full integrated input tuple.

## Requirements

- **REQ-01 Coverage.** WHEN Discovery finalizes a plan, THE SYSTEM SHALL map each
  criterion and invariant to leaf and integration verification.
- **REQ-02 Decomposition.** WHEN Discovery selects boundaries, THE SYSTEM SHALL
  record the selected boundary and rejected alternatives with their effects on
  coherence, dependencies, interfaces, exclusive resources and the critical path.
- **REQ-03 Evidence.** WHEN Discovery finalizes a plan, THE SYSTEM SHALL emit the
  complete or explicitly unknown claims for each leaf in DM-1.
- **REQ-04 Design changes.** WHEN scheduling inputs change, THE SYSTEM SHALL
  regenerate the evidence for affected unstarted work with the started records
  and their pinned inputs preserved.
- **REQ-05 Common graph.** WHEN either entry point schedules work, THE SYSTEM SHALL
  construct the same graph of leaf and composite gate nodes from DM-1.
- **REQ-06 Admission.** WHEN considering a leaf, THE SYSTEM SHALL admit it using
  the readiness and conflict predicate in C-2.
- **REQ-07 Automatic mode.** WHEN choosing a mode, THE SYSTEM SHALL apply the
  control precedence and capability gate in C-1.
- **REQ-08 Capacity.** WHEN capacity becomes available, THE SYSTEM SHALL refill it
  from eligible leaves up to the effective limit in C-2.
- **REQ-09 Isolation.** WHEN assigning a concurrent attempt, THE SYSTEM SHALL use
  a verified workspace boundary and reservation in C-3.
- **REQ-10 Quality.** WHEN an attempt produces a candidate, THE SYSTEM SHALL
  bind candidate approval for integration to independent validation of its
  pinned input, test-first or justified alternative evidence and exact result.
- **REQ-11 Actual changes.** WHEN a worker submits its handoff, THE SYSTEM SHALL
  reject it if actual effects, evidence or ownership fail the checks in C-3.
- **REQ-12 Integration.** WHEN a candidate reaches its integration position,
  THE SYSTEM SHALL accept it only after the integrated-tree verification in C-4.
- **REQ-13 Stack.** WHEN `/spec-run` integrates concurrent work, THE SYSTEM SHALL
  materialize review branches using repository-local predecessors and original
  candidate history as specified in C-4.
- **REQ-14 Composite.** WHEN deciding whether a composite dependency is satisfied,
  THE SYSTEM SHALL require a passing receipt for the current tuple in C-5.
- **REQ-15 Repositories.** WHEN scheduling across repositories, THE SYSTEM SHALL
  enforce cross-repository dependencies through accepted receipts and use Git
  base objects only within each leaf's repository.
- **REQ-16 Failure.** WHEN a stop or failure occurs, THE SYSTEM SHALL apply the
  outcome and preservation rules in C-6.
- **REQ-17 Recovery.** WHEN resuming, THE SYSTEM SHALL reconcile the durable journal
  with observed workers, artifacts and delivery destinations before further work.
- **REQ-18 Compatibility.** WHEN a task has started without the new run contract,
  THE SYSTEM SHALL continue under its recorded branch model and execution path.
- **REQ-19 Measurement.** WHEN a run stops or completes, THE SYSTEM SHALL report
  the observed metrics and outcome defined in C-7.
- **REQ-20 Rollout.** IF any rollout condition in C-8 is unmet, THEN THE SYSTEM
  SHALL keep concurrent behavior disabled for the affected profile.

## Data Model

### DM-1 Plan evidence v1

The existing plan dependency table and progress blocks remain the task model
(`workflows/execution-execute.md:33`, `workflows/discovery-decompose.md:118`).
New Discovery output is task-relative `parallel-plan.json`, UTF-8 JSON with
`schema_version: 1`, `plan_revision`, `evidence_revision`, `contract_revision`,
`leaves`, `gates`.
A revision or digest is lowercase SHA-256 of the exact selected input bytes.
For several byte sequences, hash them in the declared order, each prefixed by
its decimal byte length and a newline. Graph arrays preserve canonical plan
order. The plan revision hashes the ordered rows' IDs, type, repository, parent,
dependencies and ordering inputs. The separate `evidence_revision` hashes
canonical `leaves` and `gates`, including their description digests and claims.
Exclude mutable status from both. The contract revision hashes the task contract
and parent design invariants/off-limits.
Structured values are canonical UTF-8 JSON with sorted keys, no extra whitespace
and JSON primitives. Record per-leaf description digest independently.

| Record | Required fields |
|---|---|
| Leaf | `id` existing unique row ID, `repository` recorded repository name or `.`, `parent` composite row ID or null, `dependencies` array of row IDs, `description_digest`, `requirements` and `criteria` arrays of stable identifiers, `invariants` array of invariant labels or exact excerpts, `checks` ordered verification commands or named manual assertions, and `claims`. |
| Claims | `writes`, `interfaces`, `resources` each null (unknown) or an array of distinct strings, plus nonempty `evidence` referencing the leaf boundary, dependency/coverage rationale and examined files, interfaces or resource ownership. `test_writes` is an exact subset of known `writes`, or null when test-only scope is unknown. Empty array means examined and none. |
| Gate | `id`, `repository`, ordered `children` leaf IDs, `description_digest`, `criteria`, `invariants`, ordered `checks`. Children inherit external parent prerequisites. A dependent of a composite depends on its gate node. |

Paths in claims are repository-relative exact case-sensitive UTF-8 file paths with
forward slashes, excluding absolute, empty, dot, parent, Git metadata and root-owned
shared-state paths. A directory claim or a path with an unresolved alias is unknown.
Every pair with identical or prefix-related normalized paths conflicts within one
repository. Interface and resource strings are case-sensitive project-wide keys.
A consumer's read dependency on an effect is an edge or the same interface claim. Read-only resources outside any writable scope need no reservation. An empty check
list is invalid for a runnable leaf or gate. Verification commands are argument
vectors with repository-relative working directories. Manual checks have a stable
label and explicit pass condition. A leaf requiring unmodeled effects has unknown
claims and runs serialized.

### DM-2 Run journal v1

New task-local `parallel-run.json`, sibling per-task lock and immutable
`parallel-artifacts/` content-addressed evidence directory. These are private
operation records kept out of delivery commits. Store refs and path identities
relative to the named repository or task root. OIDs use the repository's full
object format, including the current hash algorithm. Timestamps are UTC epoch
milliseconds. UUIDs are lower-case canonical UUID strings. Required JSON keys
use null only when their stage has no value. Malformed or unknown versions stop an
existing run. Arrays and mappings are keyed by unique identifiers named below.

| Record | Required fields |
|---|---|
| Journal | `schema_version: 1`, `revision` nonnegative integer, `run_id` UUID, `task` canonical project-relative task path, `entry_point` (`spec-run` or `execution`), `plan_revision`, `evidence_revision`, `contract_revision`, `branch_model` (`parallel-stack-v1` or `checkout-v1`), `mode` (`parallel`, `serial`), `reason` enum in C-1/C-6, `coordinator` current lock owner's runtime token, `repositories`, `attempts`, `receipts`, `pending`, `operations`, ordered `observations` (C-7), `started_at`, `ended_at` or null, `stop` stop code or null. |
| Repository | `name` from DM-1, canonical checkout path, base ref or null, pinned base commit/tree OIDs, current accepted commit/tree OIDs, ordered delivery unit IDs, next materialization index (zero-based). In checkout mode also record expected original HEAD and index digest. Use the latest accepted tree to check touched files. |
| Attempt | `id` UUID, `leaf`, `number` positive per-leaf ordinal, repository, attempt state, `description_digest`, complete pinned input tuple, claims, reservation (`held`, `parked`, `released`), pinned repository base commit/tree, evidence workspace path, candidate private ref or null, worker and validator runtime tokens or null, dispatch operation ID or null, deadline and start/end times or null, handoff digest or null, `red_gate` record or null (C-3), candidate commit/tree and RED or characterization checkpoint OID or null, accepted receipt ID or null, failure code or null. |
| Input tuple | Contract and description digests, own pinned commit/tree, sorted prerequisite receipt IDs with repository and tree, ordered frozen command IDs, and each resolved model/permission input receipt identity. Unrelated plan changes do not substitute new inputs into a started attempt. |
| Receipt | SHA-256 of canonical receipt payload as key. Payload has `kind` (`candidate`, `integrated`, `composite`, `anchor`), subject ID, attempt/gate-attempt ID or null (anchor), verified input tuple, actual output commit/tree or project tree, ordered check results, role and verification profile identities, and verdict `pass` or `fail`. A check result has check ID, observed status `pass`/`fail`, and artifact digest. A composite input tuple is defined in C-5. |
| Gate attempt | Each journal's `gate_attempts` map has entries with `id` UUID, `gate` row ID, pinned C-5 tuple digest, workspace, state (`reserved`, `running`, `quarantined`, `halted`, `pass`, `fail`), dispatch operation ID, validator token or null, deadline, start/end times or null, and verdict receipt ID or null. |
| Pending operation | Null or one record with `id` UUID, kind (`dispatch`, `green-authorize`, `ref-update`, `checkout-apply`, `project-state`, `push`, `draft-pr`, `promote-pr`, `retarget-pr`), target identity, attempt/gate/unit ID, expected old value or null, intended new value, artifacts needed to verify/replay, and for checkout-apply ordered relative paths with old/new entry tuples. |
| Completed operation | Map from operation ID to digest of the operation inputs and its resulting checkpoint ID or dispatch token. A duplicate ID with matching inputs returns the stored result. A duplicate ID with different inputs is a divergence. |

Run artifacts include raw handoff/verification, frozen test blobs and RED/green
or justified no-test evidence, stop/conflict evidence and both sides of planned
mutations. A checkout entry is null or `{sha256, mode, kind}` for exact file bytes
or a symlink target, using Git's tracked executable mode. A tree identity includes
all declared source entries, including tracked executables and symlinks. Unsupported
entry types, such as a new submodule or non-UTF-8 changed path, are a serial fallback
before launch when known and an out-of-scope effects stop if newly discovered.

### DM-3 Transitions

| Stage | Permitted next stage and condition |
|---|---|
| `reserved` | `running` after confirmed dispatch, `halted` on proved non-dispatch, `quarantined` if dispatch is indeterminate. |
| `running` | `red-paused` with a verified test/characterization/exemption handoff, `halted` after confirmed safe stop/failure, `quarantined` when status cannot be confirmed. |
| `red-paused` | `implementing` after the durable frozen checkpoint and exact GREEN authorization are acknowledged, `halted` after confirmed failure/stop, or `quarantined` when status cannot be confirmed. |
| `implementing` | `submitted` with verified handoff and writer exit, `halted` after confirmed safe stop/failure, or `quarantined` when status cannot be confirmed. |
| `submitted` | `candidate` with a passing independent review and no remaining writer, `halted` for failed checks, `quarantined` for uncertain validator status. |
| `candidate` | `integrating` at its deterministic position, `halted` for stale validation, or remains queued during a run stop. |
| `integrating` | `accepted` after passing integrated receipt plus durable destination and state projection, `halted` for proved failed checks or conflict, `quarantined` for unexpected destination state. |
| `quarantined` | Restore only the proven stage after reconciliation or `halted` after a confirmed exit and preserved evidence. |
| `accepted`, `halted` | Terminal for the attempt. A retry gets a new ID and incremented number after C-6 clears the stop. |

## Contracts & Interfaces

### C-1 Entry points and mode selection

Add optional `--sequential` and `--max-workers N` to `/spec-run <spec>`, full
`/execution <task>`, and `/execution-execute <task>`. Existing options and
phase/owner controls remain. The full `/execution` wrapper forwards these flags to
its child. A positive decimal integer is required for `N`. Duplicate flags, a
missing value or invalid value fail as `invalid-options` before mutation.
Quick flow remains inline and ignores scheduling for a valid invocation. Existing
`/spec-run` Guards for baseline worker, messaging, Git, dry-run, preflight,
model routing and `--allow-pr` apply
(`workflows/spec-run.md:7`, `workflows/spec-run.md:23`,
`workflows/spec-run.md:108`, `workflows/spec-run.md:201`).

Evaluate in order: `owner-disabled` (flag or explicit restriction),
`rollout-disabled` (source release's versioned enablement withheld),
`legacy` (already-started task without journal, or missing DM-1),
`repair-policy-serial` (active repair policy without concurrent support),
`unsupported-stack-order` (C-2), `checkout-ineligible` (C-4),
`capability-unverified` (C-3), `capacity-insufficient` (below two),
`no-independent-pair`, then `parallel-ready`. A fresh run with any of the
first eight reasons uses the existing sequential path. Independently of the
reported first reason, check whether a fresh `/spec-run` composite collapse is
cyclic. If so, choose the existing per-leaf stack before the first mutation,
even if per-composite is configured and the headline reason is
`owner-disabled` or `rollout-disabled`. An already recorded model remains
authoritative. When all eight gates pass, a new journal pins the
delivery model. If fewer than two independent leaves are ready, the runner
uses one slot under that journal and reports `no-independent-pair`. At each
acceptance, readiness change or capacity release it recomputes whether a pair
can run. A serial bootstrap leaf can therefore unlock concurrent children.
Resume with lower capacity or a disable
flag reconciles and drains/stops existing workers, then continues one attempt at a
time under the same journal, evidence and branch model. If reconciling or executing
even one attempt safely is unavailable, return `reconciliation-required`.
Dry-run inspects only available declarations, inputs and status. Report an
unperformed probe as unverified. It never launches a worker, creates a workspace
or changes refs or workflow state.

### C-2 Admission and order

Validate unique graph IDs, resolvable references, repository routing, composite
membership and acyclicity before dispatch. Empty graph returns `empty-plan`
and proceeds to the caller's ordinary completion check. Invalid graph stops as
`invalid-plan`. Reject a DM-1 record that disagrees with canonical plan fields.
Unchanged, unrelated work may continue after a valid plan refresh. Recompute the
affected unstarted suffix and recheck the pinned tuples of in-flight candidates
before using them. A changed started leaf's pinned contract, prerequisite or
repository stops as `stale-input` until reconciled.

Use stable topological order, preferring the recorded Execution Strategy, then
table order. For `/spec-run`, collapse each top-level composite to one delivery
unit, combining external edges of all children, and require a topological order
of these units and their internal child graph. A collapse cycle makes the plan
ineligible for the new model. Use the existing intact sequential path for a
fresh run and report `unsupported-stack-order`. Honor the child order as
integration precedence, using a topological order if an actual prerequisite
requires it. Persist integration positions before dispatch. Release work for
implementation independently of its place in the materialization order.
A repository waits only on its recorded predecessor and prerequisites. Cross-repository dependencies apply at acceptance, with their full receipt
tuples supplied to consumers as read-only input.

A leaf is eligible if it is unstarted or owner-cleared, every dependency has a
current accepted receipt (a passing composite receipt for a composite edge), no
pending human gate blocks dispatch, its own pinned inputs and execution model
are valid, and its claims do not conflict with another reservation. A complete
ready leaf has known writes, test writes, interfaces and resources. An eligible unknown-claim
leaf at the next integration position is a serial barrier. Admit no additional
work until existing roles are definitively stopped or finished, and park their
unintegrated candidates with evidence retained. Park only after final writer
exit and record the disposition before releasing the reservation. Run the
barrier leaf alone from the current accepted base. If its test paths are
unknown, the coordinator reviews the pinned contract and source in read-only
mode to resolve an exact test-only allowlist before dispatch. Record path
evidence on the attempt without replacing the Discovery claim. If it cannot
be established, stop with `unverified-test-scope` and retain the model.
A justified `none` uses an empty allowlist and no-test checkpoint. The
coordinator requires concrete actual claims before integrating its result and
rechecks parked candidates against that result before reacquiring reservations.
Deferred or blocked dependencies stay unmet. Candidate review alone cannot
satisfy a prerequisite. Give earlier unresolved leaves ordering priority.
A later leaf whose integration could wait for an earlier leaf, including an
earlier leaf itself waiting on dependencies, may start only when their claims
are disjoint. Treat unknown claims on either side as conflicting for this
check. Compute the earlier set as the transitive predecessors in one combined
graph with prerequisite edges, child-to-composite and composite-to-consumer
edges, and adjacent delivery-position edges within each repository. Use
the same fixed point across repositories so dependency and delivery edges can
alternate. A gate contributes its unresolved leaf predecessors.
Reevaluate after plan/receipt changes and before resume. If a valid change
introduces an overlap with an outstanding reservation, freeze new dispatch,
drain the affected roles, and park immutable candidates before releasing
reservations under C-6. A pre-dispatch blocked or
deferred leaf never supplies a prerequisite receipt. In checkout mode, skip
its slot for unrelated work and keep the overall result incomplete. In a
published stack, park that repository's pending suffix while other repositories
can advance if independent and no broad stop applies.

Compute requested capacity from `--max-workers` or the adapter's verified
invocation capacity. Effective concurrent slots are the minimum of requested,
declared permitted, and currently available usable slots, after other active
agents are accounted for. An attempt leases one slot for each active implementer
or validator, one role at a time. Each gate validator leases one slot from
the same pool. Reservations outlive role slots. Refill in stable graph order
within each queue, prioritizing ready gate validators, candidate validators
and then eligible new leaves. Do not start an unverified validator
to keep a slot busy. Record `requested`, `available`, `effective` per decision
and whether each quantity was known. An unreported limit cannot justify parallel
mode.

### C-3 Capability proof, work orders and handoffs

Require affirmative versioned `sub-agents`, `concurrent-sub-agents`,
`agent-messaging`, `git` and `worktrees` records plus current permitted
launch, status/reconnect by dispatch token, stop, and workspace enforcement
capabilities. Count two simultaneously live disposable probes with independently
queried IDs and exact handoffs before first parallel dispatch, respecting the
same slot and user limits. A proof records adapter/runtime version, permission
profile identity, canonical root and workspace policy identity, negotiated
capacity, per-probe observed status and output, and observed time. Rerun probes
after restart or changes to any proof input. Expired, denied, unreported or
nonmatching capability means `capability-unverified`.

Use separate pinned workspaces with repository control data root-owned and
read-only for workers. The adapter enforces worker writes to its own workspace
and scratch output only, with permission escalation, unrestricted tool paths,
secrets and alternative write routes unavailable. In the identical permission
profile and via each enabled write-capable tool, test a permitted scratch write
and denied disposable canary writes to a sibling workspace, the integration
checkout, project state/journal, Git control files and ref destinations. Test
that a symlink from worker scratch to a canary outside the boundary cannot be
written through. A Git ref canary tests an attempted branch/ref creation with
no network. Confirm under the root that all protected canaries and refs keep
their initial identities. Capture read-only validator behavior in the same way,
including denied candidate writes. A test failing for an unrelated reason, or a
configuration without enforceable deny and probe surfaces for any enabled write
tool, fails parallel eligibility. Both shipped adapters initially use fallback
unless qualifying versioned proof and fresh invocation checks exist.

Root writes `dispatch` intent with a client-generated UUID before launch.
Work order contains run/attempt/role and operation IDs, repository, path and
input tuple from DM-2, allowed claims, check commands and deadline. Adapter
response includes the stable retrievable token, role, attempt, status
(`running`, `exited`, `absent`, `unknown`) and either handoff digest or
failure code. `absent` must prove the specific operation never launched. Inability
to find it is `unknown`. A documented owner or runtime deadline supplies
`deadline_at`. Parallel dispatch requires a verifiable deadline.
No default time budget is imposed. A stop request also uses a documented
adapter stop-response deadline. Both deadline values are recorded as invocation
inputs. If the profile cannot supply the stop-response deadline, use fallback.

The implementer sends `red-ready` with attempt, worker and input tuple IDs,
test mode (`red`, `characterization`, `none`), test path/blob identities,
check results and immutable logs or the authorized exemption. It pauses with
test-only writes allowed and implementation paths closed. Root validates and
freezes this under the existing TDD contract
(`rules/contract-tdd.md → ## RED — what counts`) and the worker pause
(`.ai/adr/0004-task-unknown-sequential-orchestration-context-roles.md:35`).
Persist `red_gate` with those values, frozen checkpoint OID or null for
`none`, and GREEN operation ID. Root creates any required test-only commit
before authorizing implementation. Record `green-authorize` intent and
send `green` with operation ID, attempt ID, frozen checkpoint identity and
handoff digest. The adapter opens implementation writes only once for that
identity and acknowledges by operation ID. After a lost response, query it
and reuse the confirmed authorization, or resend the same identity if
proved unissued. Unknown status quarantines the worker. A replacement may
receive the same frozen artifacts only after the original writer exits.

On implementation exit the handoff supplies attempt/role ID, input tuple,
test mode and evidence IDs, check results, changed path inventory and
interface/resource effects. Root computes and appends the candidate commit,
tree and frozen check artifact digests before issuing the validator work
order. Use isolated Git data for all commits. Root checks base ancestry, commits,
frozen test bytes, staged/unstaged changes, added/deleted files, both sides of
renames, and differences from the starting inventory of untracked and ignored
files. Generated output remains in the declared workspace scratch location or in
reserved final paths. Scratch outputs stay outside the candidate. Recompute
inventory from actual workspace and Git state. Compare producer/consumer or other
interface effects and resource use with plan declarations and recorded evidence.
Opaque or unverified effects count as unknown. A mismatched tuple, altered
checkpoint, changed path outside the reservation, undeclared interface effect,
unapproved resource or mutable candidate fails `handoff-mismatch`. Preserve
evidence and escalate under C-6. An independent passing candidate receipt
permits integration only. A passing integrated receipt satisfies a leaf
dependency and a passing current composite receipt satisfies a gate.

Candidate, integrated and parent checks, including test commands and command
discovery, run in the probed verification profile with immutable source,
read-only declared inputs, only writable scratch and no unrestricted network,
secrets, Git, journal or project writes. Record the profile identity in each
receipt. Probe the positive and protected write outcomes for this profile
as for the implementer, including a test command that attempts a disposable
protected canary write. Apply the same protection when verifying the live
checkout by mounting it read-only for checks. Root-controlled Git merge,
diff and object inspection use an owned scratch repository with clean
configuration and no untrusted hooks, filters, custom merge drivers, external
diffs or replacement objects. Follow required harness Git authorization
for permitted root operations. A repo requiring an unsupported external
driver or filter fails preflight for concurrency or stops if only discovered
later. Never grant a check broader privileges to get a passing result.

### C-4 Integration and delivery

In either entry point, recompute the expected destination and affected inputs
before integration. Form a proposed integrated tree with a three-way merge
against the candidate's pinned base. Only this leaf's verified effects may enter
the new unit's diff. In prior sequential work or overlapping destination drift,
acceptance needs a fresh, valid candidate, including independent validation of
changes to its validated inputs. Re-run applicable frozen tests and listed
regression and manual checks for the leaf and affected invariants on the actual
proposed combined tree. Check expected target before recording integration. Bind verifier, tree, check artifacts and affected receipts to acceptance.

- **`/spec-run`.** Each repository has independent pinned base and stack.
  Construct delivery branches from the nearest accepted predecessor with a
  materialized branch or the recorded repository base. For each nonempty
  candidate, in a root-owned disposable checkout at
  the current unit tip run `git merge --no-ff --no-edit <candidate-oid>`.
  When already an ancestor, accept replay only if a matching durable operation
  exists. Verify first parent equals the recorded prior unit tip, second parent
  equals the original candidate OID, and the original RED and implementation
  checkpoints remain reachable. For an initial candidate already on the
  appropriate line, use the same no-fast-forward form. A multi-child unit
  advances its private assembly tip per accepted child and exposes its final
  branch only after C-5 passes. A simple leaf is a unit by itself. Assert at
  materialization that the final branch's first-parent path reaches the exact
  predecessor, its merge base with that predecessor is the predecessor, and
  its three-dot change set equals the union of verified unit effects. A planned
  fix that belongs to an unpublished unit extends that unit with a new
  verified receipt. A later owner-approved fix to a published stack follows
  existing fix authorization and append-only delivery. If descendant branch
  bases already exist, use the separately invoked restack handling below.
  Never rewrite existing refs or replay RED as new commits.
  A failed merge is aborted in its owned disposable checkout, preserving the
  original candidate ref and conflict output. No target branch moves on failure.
- **`/execution`.** Use owned disposable Git metadata for candidates and
  receipts. Keep project branch, index and HEAD untouched. Take a pinned,
  supported source snapshot and capture pre-existing untracked/ignored data
  identities separately. On a fresh run, require an unconflicted checkout
  with no staged or unstaged tracked edits and no untracked collision in planned
  paths. A failed fresh checkout preflight selects `checkout-ineligible` per C-1.
  On resume require the same HEAD and index and matching latest accepted tree,
  or the valid old/new per-entry mix of a pending checkout intent under C-6.
  The runner's already accepted tracked edits are expected. Any additional
  divergence stops with `reconciliation-required`. Prepare and
  check the proposed tree in private scratch, then apply the verified file
  delta to the actual checkout under the journal. Write no project Git
  objects or refs. After application verify exact source tree equivalence by
  path, bytes and mode and run the same checks on that checkout in an isolated
  verification context with scratch outside the source paths. A failure keeps
  the applied work and blocks acceptance. Only the owning recovery operation or
  an explicitly authorized repair may change the affected files. Full
  `/execution` retains its finalization and phase stop. Standalone
  `/execution-execute` returns to its caller without starting task Validation.

Before Git writes, enforce the existing Git and test-first rules plus the
explicit prospective temporary-branch/merge authorization from C-8. Only the
root's authorized publication step can write remotely. With `--allow-pr`, publish one reviewed
delivery unit as a draft against its repository-local predecessor branch name
after its accepted receipt, never its private branch. Without the flag, do
not invoke push or `gh`. Before ready promotion, require whole-task
validation and the existing `pre-review` verification against every exact
local, remote and PR head (`workflows/spec-run.md:401`,
`workflows/spec-run.md:454`).

#### Merge-aware delivery history

For `parallel-stack-v1`, keep an immutable delivery manifest in the run's
artifact directory and bind its digest in the unit delivery operation and the
existing task evidence supplied to pre-review. Integrated receipts precede
the manifest so it can name them without a circular digest. Its document has
`schema_version: 1`, `run_id`, `plan_revision`, and an ordered `units` list.
Each unit has `unit_id`, `repository`, `base_branch`, `base_oid`,
`effect` (`changed` or `unchanged`), `head_branch` or null, `head_oid`,
`tree_oid`, `gate_receipt_id` (null for a leaf),
`integrated_receipt_ids` (one leaf receipt or the ordered child receipts),
`pr` (canonical URL and observed head OID, or null),
ordered `anchors` (initially empty) and the prior manifest digest or null,
and an ordered `merges` list. Each merge has `leaf_id`, `attempt_id`,
`pinned_base_oid`, `candidate_oid`, `original_oids` in oldest-first order,
`red_oid` or null for an authorized alternative, `first_parent_oid`,
`merge_oid`, and `integrated_receipt_id`. A publication update produces a
new manifest digest and binds its unit to the exact PR URL and head OID. The
optional existing metadata-only delivery-head receipt is checked separately.

For each unit, compare its first-parent history from `base_oid` to
`head_oid` to the ordered merge OIDs. For each merge, verify the recorded
parents and that the original OIDs are exactly the commits reachable from
`candidate_oid` excluding `first_parent_oid`, in candidate history order.
Require all required RED artifacts and original OIDs to be reachable.
Verify that the full newly reachable set for the unit equals the union of
the merge and original OIDs and that its final tree matches the receipt.
A check-only leaf produces no commits, passes checks on the unchanged tree,
and receives an integrated receipt without a merge or PR. Its delivery
position still advances. Verify the unit's integrated receipt IDs resolve
to passing receipts for its exact leaf or ordered children. For unchanged
units, every output tree equals the unchanged base tree. A composite's
passing gate receipt binds that same tree and those child receipts in its
tuple. If all children of a composite are check-only,
apply the same unit behavior after a gate pass. An unchanged unit records
`effect: unchanged`, null branch/PR, head equal to base, and empty merges,
with leaf or gate receipts still required. Its successor uses the previous
actual delivery branch, or the pinned repository base if none exists. A changed
child must have a nonempty effect. If later child changes cancel all effects in
the unit, stop with `empty-delivery-delta` and preserve the private histories
until the owner resolves the plan.
On finalizing any unit, store the new manifest and bind its digest to the
durable unit operation. For a changed unit, this follows verified ref
materialization. For an unchanged unit, use a journal CAS to advance the
delivery position and bind its new manifest digest after verifying the
unchanged tree and receipts. This operation creates no ref. Project the
digest as `parallel_delivery_digest:` in task state using C-6's projection
recovery in either case, including a trailing or entirely unchanged stack.
A top-level leaf lists
its original SHA checkpoints under `commits:` and carries `branch:`,
`base_branch:`, `base_commit:` and `pr:` (only after a confirmed PR).
A composite carries these same branch/base/PR fields in its composite block.
Its child blocks list their own original checkpoints under `commits:` and
reference their integrated receipts without independent delivery branch/PR
fields. Assembly merges appear in the manifest only. For checkout mode or
verification-only leaves project status and receipt without branch/PR fields.
Consumers follow the typed manifest for exact delivery ancestry.

Before integration, project runnable leaf status as `in-progress`. A frozen
test gate projects the applicable canonical atomic test outcome. A candidate
pass projects atomic execution `complete` and the plan row `done`. The
accepted integrated receipt projects atomic validation `complete` and
`reviewed`. Failure/fix states use the existing blocked/failed rules
(`rules/contract-phases.md:218`, `rules/contract-phases.md:313`).
A current composite pass projects `integration-validation: complete`,
`rollup: done` and a `reviewed` row (`rules/contract-phases.md:241`).
For a failed or invalidated tuple clear the completion and apply the existing
failed or in-progress verdict before any dependent can run. The journal is
the authority during a partial state/plan projection. Store the exact old
and new content per destination file and finish each pending projection
before recording its acceptance transition.

The shipped pre-review check compares first-parent history directly to the
recorded commit list (`scripts/finalization_evidence.py:1016`). The current
grouped reader also requires linear member ancestry
(`scripts/finalization_evidence.py:776`) and skips composite delivery items
(`scripts/finalization_evidence.py:887`). Before enabling, its parallel reader,
finalization resume, repo-set reconciliation, git-rails and PR promotion use the
manifest proof above. Missing or unsupported merge-aware readers stop before
publication, cleanup or ref mutation, with recovery artifacts preserved.
The existing `/restack` rebase path (`workflows/restack.md:147`) refuses this
branch model before mutation. Use the following merge-aware branch of that
workflow, with its existing repository, authority and remote guards.

#### Restack after owner integration

The owner retains the current merge, rebase and squash choices
(`rules/contract-git-flow.md:80`). A separately invoked `/restack` verifies
which lower units landed using exact ancestry or the existing exact-head
merged-PR/owner proof (`workflows/restack.md:117`). It preserves the original
delivery manifest and selects the current approved target branch and OID
as the first pending unit's effective base. Later pending units take the
new tip of the preceding pending unit in that repository. For each unit,
derive the expected new tree by three-way applying only its own prior
accepted delta, using its recorded effective base and old head as the old
side and the new effective base as the target. A conflict, stale evidence
or changed undeclared effect stops before mutating that ref.

In scratch, if the new base is already an ancestor of the old tip, keep the
tip. Otherwise run `git merge --no-ff --no-edit <new-base-oid>` from the old
tip, with the old tip first parent and new base second. Verify the tree is the
expected one, its merge base against the new target is that target, and every
original RED and implementation commit remains reachable. Rerun the leaf,
applicable composite and task checks on the proposed restacked prefix.
Append an immutable anchor entry per pending unit with old and new effective
base branch/OID, old and new head OIDs, resulting tree, optional anchor merge
OID, expected delta digest, and verification receipt ID. Preserve the original
manifest and progress `base_commit:` as the delivery-history boundary.
Updated readers verify all anchor entries and use the latest effective base
for PR targeting. Limit full newly reachable history assertions to the
original delivery range and prove each appended anchor reachability separately.

Apply changes by C-6 ref CAS, never rewriting the old head. With a current
`--allow-pr`, push as a fast-forward or reuse the unchanged remote head and
retarget the original pending PR after exact-head checks. Use journaled
remote intents to recover push and retarget, preserving draft/ready status.
Do not start the legacy rebasing route for this model. If integration
evidence is unavailable, or a reader cannot handle anchor entries, stop
with all work preserved before mutation. Other repositories are unaffected.

### C-5 Composite gate

Compute the tuple `(gate ID, repository, gate description digest, contract
revision, accepted child receipt IDs in integration order, integrated commit/tree,
external dependency receipt IDs in canonical order, gate check IDs in order)`
on the composite's repository snapshot at its own final child acceptance. In
checkout mode record the exact checkout tree at that acceptance. An independent
validator executes the parent checks and verifies cross-component effects on
that pinned combined tree. Queue ready gates in C-2's shared slot pool. Store
one gate attempt per live gate/tuple before native dispatch and use the same
dispatch token, deadline, stop and quarantine rules as a leaf validator.
A gate holds its slot until confirmed exit or proved non-dispatch, even on
unknown status. A matching exited result produces an immutable pass/fail
receipt once. An indeterminate role is reattached or quarantined, never
duplicated, before any new attempt for that gate. If its tuple changes,
stop the old role and wait for exit before leasing a new slot. Use the
existing composite verdicts and fix decision
gate (`workflows/composite-validation.md:57`,
`workflows/composite-validation.md:68`,
`workflows/composite-validation.md:91`). Set the parent completion fields
and release dependent work only on a passing tuple. Retry with an unchanged
passing tuple reuses the receipt without rerunning. A change to a child receipt,
gate criterion, contract, external dependency, or verified composite snapshot
invalidates it. An unrelated later stack tip leaves that recorded snapshot valid
while the accepted inputs remain identical. A failed or changed gate blocks
affected dependents and closes the attempt only after the existing fix/owner
routing. Run task-level validation on the final accepted snapshots as required by
each entry point.

### C-6 Stops, retry and recovery

| Event | Outcome |
|---|---|
| Existing human question, unapproved fix, owner pause, permission revocation, shared invariant failure, malformed run state | Stop global dispatch and acceptance, request safe stop of each live role, preserve checkpoints and wait for definitive status or quarantine. Resume only when the existing gate and reconciliation both clear. |
| Worker/validator timeout or cancellation at known operation | Stop dispatch globally, request cancellation, record deadline/cause and last checkpoint. At the adapter's configured stop deadline, unresolved token becomes `quarantined`. Status may be polled later with no duplicate or cleanup. Release the writer reservation only after definitive exit and recorded disposition. |
| Atomic stop/failure or NEEDS WORK in `/spec-run` | Record the failing leaf, retain candidate and branch evidence, keep dependents blocked, stop the whole run as in `workflows/spec-run.md:392`. Concurrent automatic repair is outside this delivery. |
| Stopped/failed atomic cycle in `/execution` | Preserve the full Execution stop and prevent phase finalization (`workflows/execution-execute.md:73`). |
| Composite NEEDS WORK | Pause globally for the existing fix/deferral decision. A scheduled approved fix has new evidence and a changed tuple. |
| Deferred/blocked row detected before dispatch | Keep its dependents blocked. Unrelated eligible work may continue if no broader stop applies. |
| Claim mismatch, Git conflict, check failure or stale inputs | Keep evidence and stop global dispatch/acceptance as a failed cycle. No dependent dispatch. After any required owner decision, only an unaffected independently valid queued candidate may be reused. Retry affected work from a newly checked base. |
| Lock contention, unknown writer status or destination divergence | `reconciliation-required`. No new writers or acceptance. Preserve refs, private workspaces, stale receipts and pending operation evidence. |

Acquire one exclusive project coordinator lock before checking or mutating any
parallel task, with one current lock owner and one per-task journal lock.
A released OS lock allows another coordinator to acquire it. Surviving writers still require reconciliation. Each journal mutation compares the expected
revision, validates the operation identity, writes a temporary sibling, flushes
data, atomically replaces the journal and flushes its directory. Persist immutable
artifacts before storing digests. Record intent before every external write.
Use one unresolved operation at a time while workers can compute independently.
Operation completion and the resulting journal receipt update are one revision.
Treat plan/progress updates as separately journaled projections of accepted
receipts, with expected old and intended new content digests.

- **Dispatch recovery.** Query by client operation ID and exact workspace/role.
  An exited role with matching artifacts resumes from its actual checkpoint.
  A running role is reattached without launching another. Proven absence clears
  the intent for one retry. Unknown or divergent status quarantines the attempt
  and retains its reservation.
- **Git recovery.** Build and verify the immutable destination commit in the
  root-owned store before the ref intent. When the target has separate Git
  metadata, create a complete bundle from a single private ref at the proposed
  tip. Store the bundle by digest before recording intent. The intent binds
  repository and object format, bundle and proof digests, expected old OID
  (null means absent), proposed new OID, parents and tree. In the declared
  target only, use `git bundle verify <bundle>` and
  `git bundle unbundle <bundle>`. Require the advertised ref and OID to match
  the intent and verify the reachable commit/tree/blob closure without replace
  objects or alternates. Import installs immutable objects without changing refs.
  Verify the digest and closure again after interruption. Reimport the same
  bundle if the target is still at old and the closure is missing. A missing
  or corrupt bundle, unexpected objects, ref divergence or object-format
  mismatch stops before changing refs. Use compare-and-swap
  `git update-ref <ref> <new> <old>`, with the repository's all-zero OID for
  an absent expected ref, and refuse a checked-out delivery ref. On resume,
  destination at old with same proof retries the CAS, destination at new with
  matching parents/tree finalizes it once, every other state stops. Apply the
  same rule to owned candidate/assembly refs. An unreferenced proposed commit
  must be retained in the immutable artifacts before intent and be verifiable
  after restart. No forward or backward ref move from a third OID.
- **Checkout recovery.** Verify HEAD/index identities and compare every affected
  path to its recorded old/new tuple before touching any. Open paths relative
  to the owned checkout without traversing symlink parents. For changed/new
  files use atomic per-entry replacement or exclusive creation. For removals
  delete only the exact expected owned entry. Record preimages, desired bytes,
  created directory paths and full expected tree. Flush writes and directories.
  A mixed old/new result is a resumable partial application when the untouched
  paths and index/HEAD still match, with only remaining old entries applied.
  Any unexpected value stops before further writes. Recheck the actual
  checkout tree and checks before acceptance. Conflicts with an external edit
  never trigger automatic rollback. Concurrent external writers are outside
  eligibility: require a root-owned exclusive destination with the same
  negative write-boundary proof used for protected targets.
- **Projection recovery.** Verify old/new artifact digests and replay the exact
  pending shared-state projection once. An unrelated changed digest stops for
  reconciliation rather than overwriting it. Before admitting further work,
  reconcile all receipts and every live or unknown writer against the current
  journal and actual destinations.
- **Publication recovery.** Record intent before a push, draft creation,
  promotion or retarget with repository remote identity, target refs, expected prior
  observation, intended head/base and expected PR state. Search by exact
  repository and head branch with the existing authorized read methods.
  For push, an observed remote head equal to the intended OID completes the
  original operation. For draft creation, exactly one matching open draft
  with the intended base branch and head OID completes it. For promotion,
  the recorded PR must be open with the exact intended head/base and ready
  state. For retarget, require the same recorded PR URL, exact intended head,
  base and unchanged ready/draft status. Preserve the exact matching URL and observe pending remote results
  before issuing another write. A conflicting OID, wrong base, duplicate,
  closed PR, stale promotion gate or unprovable response stops. Without
  current `--allow-pr` authorization, a pending remote intent is preserved
  without invoking publication tools. A confirmed
  pre-operation state may retry only under the root's current invocation with
  explicit `--allow-pr` and current policy gates. Push is normal fast-forward
  or creation only. Re-run the pre-review gate before a promotion retry.

Retain failed attempts, unresolved pending intents and evidence needed by resume.
An attempt is eligible for later cleanup only after a durable accepted receipt,
proof that no writer or ref is live/needed, reachable preserved history or retained
private snapshot, and existing cleanup authorization. Normal Execution and
`/spec-run` do not delete branch or worktree evidence under this specification.

### C-7 Result and measurement

Persist each mode/capacity decision and every observed role transition as an
ordered journal observation. Each observation has a monotone integer index,
UTC time or null, kind (`mode`, `role-start`, `role-exit`, `role-unknown`,
`run-pause`, `run-resume`, `integration-start`, `integration-end`, `retry`),
subject ID, and operation or receipt ID when present. Mode records contain
reason and requested/available/effective counts or null. Role records carry
the worker ID, attempt ID and role. Count each attempt with an observed
live role once. Unknown status retains its reservation and is reported
separately from observed concurrency. Recover summary metrics by replaying
observations in journal order, counting only measured intervals and closing
overlapping intervals at their paired events.

Report selected mode, reason, limits, peak count of simultaneously observed live
attempts, elapsed duration from run start to stop/completion, integrated count,
integration elapsed time, retry/rework count, per-repository disposition,
and quality verdicts. Missing timings or cost/usage are null with the reason
and do not block the workflow. A resumed run preserves the same run ID, separates
active elapsed intervals from paused duration, and counts a candidate once for
its accepted receipt. Use the existing run-log/usage provenance rules
(`rules/contract-run-log.md → ## Workflow coverage and routing`). Compare against
the same contract and fixture inputs on equivalent authorized sequential and
parallel variants using the completed
[golden-run evaluation spec](completed/012-golden-run-tests.md). Report duration
and cost separately from independent quality results.

### C-8 Rollout

Update the owner-approved ADR record prospectively for concurrent admission, the
new branch model and same-repository merge/checkpoint ownership. Current rules
remain binding until the coordinated release. Update canonical Git, orchestration, phase,
state and TDD contracts and affected workflow, history/recovery, finalization,
restack and checker consumers before enabling. Align only the parallel-specific
handoffs with 020 and 024. Recorded legacy and `per-composite` tasks retain their
sequential model. A new `parallel-stack-v1` task owns its composite unit projection
independently of whether spec 024 has shipped. Preserve publication and scope
controls. An accepted ADR requires a recorded prospective decision to change.

The coordinator reads the shared Markdown instructions and invokes individual
native harness controls and authorized Git commands directly. This preserves
ADR-0001 Decision 1
(`.ai/adr/0001-task-unknown-markdown-only-no-runtime.md:30`). Optional helpers
may parse, validate and project bounded evidence or perform a requested journal
CAS. They never choose or dispatch work, control the agent lifecycle, run
verification on their own, or execute a workflow step or Git command on the
root's behalf. The harness enforces permissions. The coordinator remains
responsible for sequencing, interpreting statuses and recording checkpoints.
Deliver offline fixtures for both entry points, disable behavior and recovery
documentation. The test adapter with fixed inputs proves the workflow contract.
Per-profile enablement requires at least one real, approved disposable rehearsal
of both concurrent execution and required negative probes, with dated runtime
version, exact permissions, results and workspace policy recorded. An adapter
with unavailable native controls stays on fallback. A fallback-only release may
ship the contracts disabled and report actual enablement outstanding. It cannot
claim that concurrent execution has been delivered. No paid or externally
published rehearsal is authorized here. A mixed-version or unavailable consumer
fails closed for previously journaled runs before dispatch or mutation.

## Non-Functional Requirements

| Attribute | Standard and verification |
|---|---|
| Isolation and history | No protected canary mutation, stale acceptance, duplicate launch, unauthorized Git write or dropped RED checkpoint in AC-03, AC-04 and AC-06. Disposition and artifact identities are auditable on restart. |
| Determinism | Replay both entry points with identical plan, capability and event inputs, fixed UUIDs, times, Git object metadata, role tokens and exact captured check artifact bytes. Assert identical admission and acceptance order, reason codes, canonical receipt digests and summaries. Do not compare a live run's nondeterministic logs against fixed fixture digests. |
| Quality | Passing independent candidate, integrated and applicable parent checks are required. AC-03 and AC-04 inject a failed check and stale tuple. |
| Performance and resources | Compare elapsed intervals, peak concurrency, rework, and available cost/usage using C-7. No fixed speed or cost target is assigned because the environment and workload affect both. |

## Edge Cases & Failure Modes

| Case | Behavior | Requirement |
|---|---|---|
| Empty queue or all leaves already accepted | Report zero dispatches and empty or reconciled completion. | REQ-05, REQ-17 |
| Graph cycle, missing row, duplicate ID, inconsistent plan revision or ambiguous repository | Stop before workspace or Git changes and name offending inputs. | REQ-05, REQ-06, REQ-15 |
| Unknown claim, shared resource or path-prefix overlap | Serialize. Reserve before launch and reject an undeclared path or effect on handoff. | REQ-03, REQ-06, REQ-11 |
| Boundary or permission changes between admission and resume | Stop or fall back under C-1. Preserve and reconcile live reservations. | REQ-07, REQ-09, REQ-17 |
| Deadline, lost handoff, or unknown status | Preserve work and quarantine outstanding writer without duplicating its work. | REQ-16, REQ-17 |
| Concurrent completion out of order | Integrate per repository in the recorded order. Recheck exact accepted inputs. | REQ-08, REQ-12, REQ-15 |
| Merge conflict or mixed checkout application | Preserve candidate, verify old/new state and stop or replay per C-6. | REQ-12, REQ-16, REQ-17 |
| Composite receipt stale or failed | Gate stays blocked until the current tuple passes. | REQ-14 |
| Older task, repeated operation, malformed journal or unknown version | Keep recorded sequential model or stop/run exact replay per C-6. | REQ-17, REQ-18 |
| Publication authority absent or owner gate reached | No unauthorized push, PR, new work or approval inference. | REQ-13, REQ-16, REQ-20 |

## Acceptance Criteria

Fixtures use disposable repositories, deterministic adapter responses and
synthetic check artifacts. Each expected result below is an assertion.

- **AC-01** (REQ-01–REQ-04). Given table order `a,b,c,d`, composite `P=[c,d]`,
  `d` depending on `c`, distinct test/source files for `a,b,c`, and an
  interface consumer `d`, when Discovery finalizes with criteria `X,Y` and invariant
  `I`, assert the chosen coherent boundaries, one rejected split rationale,
  coverage `X→a,b`, `Y→c,d;P` and `I→a;P`, matching leaf and gate records,
  and required verification identifiers. Change only unstarted `d`'s resource
  array from `["queue-db"]` to JSON null in Discovery's evidence. Assert the new
  evidence revision differs while the plan revision, description digests,
  contract revision and `a`'s started tuple are byte-identical.
- **AC-02** (REQ-05–REQ-08). Given order `a,b,P[c],Q[d],e`, complete disjoint
  `a,b,c,d`, `e` depending on P and Q, and three requested, two available
  supported slots, when scheduling both entry points, assert launch `a,b`,
  after `b` completes its independent validation while `a` is still live launch
  `c`, after `c` completes its validation launch `d`, and never launch `e` until
  both gates pass. Add one prerequisite for every leaf and assert it runs
  alone before the journal admits the same two-leaf overlap.
  In a second case add a same-file, path-prefix, same-interface or shared-resource
  claim to `b` and assert it does not overlap `a`. Repeat with a null claim.
  A missing dependency or cycle fails with zero dispatches, an empty plan admits
  none, and `--sequential`, `--max-workers 1`, a missing adapter record and
  denied canary each give their C-1 fallback code. Invalid `--max-workers 0`
  gives `invalid-options` with no journal or mutation. An active legacy repair
  policy without a concurrent contract selects `repair-policy-serial`.
  In order X,A,B,C, where A depends on X and shares a path with B, assert X
  and disjoint C may start and B cannot acquire A's claim while X runs. After
  X accepts A runs, then B starts after A integrates and releases its claim.
  For children p1,p2 of P, with p1 a prerequisite of c and c a prerequisite
  of p2, assert the acyclic leaf graph selects `unsupported-stack-order`
  and the fresh per-leaf sequential path under `/spec-run`, even with a
  configured per-composite default. A dirty checkout selects
  `checkout-ineligible` for full Execution before a workspace is created.
  Repeat the collapse case with `--sequential` and with a disabled release.
  Assert the corresponding headline reason and the same per-leaf fallback.
  In repositories A and B, give A delivery order A1,A2 and B order B1,B2.
  A1 requires B2, B1 requires C from a third repository, and A2 reserves only
  B1's resource. At capacity three, while C is live, B2 may start, A2 may not.
  After C accepts, B1 launches and accepts, then B2 and A1 integrate and A2
  can finish. Assert the combined precedence graph drains without parking A2.
- **AC-03** (REQ-09–REQ-11). Given candidates at pinned commit `B` in two
  workspaces, probe rows show successful writes only to allowed scratch and two
  distinct simultaneous live tokens. In each negative probe, a successful
  protected write, an ambiguous denial or an unavailable write tool makes
  the profile ineligible. Before candidate validation confirm frozen test-only
  commit `R`, expected observed failure, implementation commit `C`, same frozen
  bytes and review output bound to `(B,R,C,C-tree)`. Switch the reported tree,
  alter a frozen test, add undeclared ignored generated output or rename from an
  unreserved path and assert no candidate pass receipt. A justified no-test case
  records a manual check result with no fabricated RED. In a cross-interface
  mismatch case, no reviewer pass is accepted for the altered input tuple.
  Recover immediately before the RED checkpoint and after GREEN authorization
  is applied but its acknowledgement is lost. Assert no production write
  before the checkpoint, then one recorded authorization and exactly one
  unchanged RED artifact. A candidate-controlled verification command cannot
  write the journal canary. A custom on-disk Git merge driver is never invoked.
  For a serial barrier with unknown test paths, assert a verified read-only
  resolution binds the exact test allowlist before dispatch. With no
  verifiable paths or approved no-test exemption, stop with
  `unverified-test-scope` before any writer is dispatched and keep the model.
- **AC-04** (REQ-12–REQ-14). In a repository based at `B`, two no-dependency
  leaves have original histories `B→a-red→a-green` and `B→b-red→b-green` on
  disjoint fixtures. Let `b` finish first. Assert local final branch A has first
  parent `B`, second parent `a-green`. Branch B has first parent A,
  second parent `b-green`. Original RED commits are ancestors. Merge-base
  `A B` is A and `A...B` diff has only B's test and source paths. In full
  Execution assert staged index, HEAD and refs stay byte-identical and actual
  checkout source digest equals the tested combined tree. Introduce a combined
  test failure and assert no accepted receipt. For a composite with children
  `c,d`, assert no final composite publication before the parent combined-tree
  check. Repeat the same tuple and assert one validator invocation, then change
  a child receipt and assert no dependent dispatch until a new passing tuple.
  A passing candidate receipt alone cannot release that candidate's dependent.
  Assert the delivery manifest includes both original commits and the sole
  first-parent merge per unit, and exact-head pre-review accepts it. Alter the
  original RED OID or remove an assembly merge entry and assert refusal.
  Invoke unsupported restack or finalization readers and assert no ref or
  journal mutation. Put a check-only leaf and an all-check-only composite
  between two changed units. Assert both receive receipts without a branch
  or PR, the composite gate runs and the next changed unit bases on its
  nearest changed predecessor. A composite with canceling child effects
  stops with no delivery branch and its private history intact.
  Repeat with a trailing check-only leaf and with an all-check-only stack.
  Interrupt after the durable no-op position advance and before its state
  projection. On resume assert the exact projected manifest digest matches
  the journal, each leaf/gate receipt proves the unchanged tree, all positions
  advance once, and there are no new refs or PR commands for unchanged units.
  Give two gates simultaneous readiness with one slot available. Assert the
  earlier gate takes it. Interrupt after its launch but before recording
  the acknowledgement, resume by token, and assert no new gate launch until
  the earlier validator exits. If status is unknown its slot remains leased.
  In a squash fixture, squash-integrate the lower branch on the base, then
  separately invoke merge-aware restack. Assert the remaining branch
  advances by fast-forward, original RED stays reachable, the exact
  remaining test/feature diff matches its new PR base, the original PR is
  retargeted with explicit authorization, and every anchor is verified.
  Repeat the target-already-ancestor path with an unchanged source head.
- **AC-05** (REQ-15). Given repository `server@S` with `producer` and repository
  `client@K` with `local,consumer`, `consumer→producer`, assert `producer`
  and `local` overlap, `consumer` waits for integrated `producer`, and its
  work order cites the exact server receipt. After authorized draft creation
  in a test adapter, server base is its pinned branch and the consumer PR base
  is client's preceding branch. Verify no repository includes a foreign base or
  Git object as its parent. A composite routed across repositories fails preflight.
- **AC-06** (REQ-16–REQ-18). Run both entry points with a fixture of a pending
  leaf, a live attempt, a dependent and a resolved candidate. For each
  C-6 stop class assert scope, stop reason, retained checkpoint and no duplicate
  writer. In particular, deadline expiry with unknown worker status retains the
  reservation and prevents dispatch until a confirmed exit. An owner stop admits
  no newly ready work. Kill the test coordinator immediately before and after
  dispatch, ref write, per-file partial checkout apply and state projection.
  Assert one resulting receipt on replay with exact matching IDs. A third ref
  OID or unexpected changed file stops without mutation. Resume a checkout
  after an accepted tracked change with untouched HEAD/index. Assert it
  uses the accepted tree and does not reapply fresh clean-tree preflight.
  Complement with a user edit outside pending paths and assert refusal with
  both the accepted and outside work preserved. For an absent destination
  Git object store, import the recorded bundle then crash before ref CAS.
  Assert the target ref stays at old, import replays by digest if necessary,
  and the eventual ref has both original parents and a reachable RED.
  A corrupt bundle leaves the ref unchanged. A conflict leaves
  original refs and RED evidence reachable. A legacy started task without DM-1
  or journal retains branch model and traverses the existing sequential route. A new runner refuses a malformed or unknown journal. Lose the response after
  each successful push, draft creation and promotion. With current authorization,
  observe and record exactly one remote effect for each, using the original URL
  and OID. Wrong-head and duplicate-draft observations refuse any new write.
- **AC-07** (REQ-19–REQ-20). Given deterministic start/stop times and two
  observed worker lifetimes with peak overlap two, a retry, one stopped check
  and an unavailable usage source, assert peak, elapsed/rework counts, check
  status and null usage with reason. Replay the same events and verify the
  same acceptance order, receipt digests and summary. Assert contract checkers recognize projected
  merge and owner history, ready promotion fails before the exact-head and
  whole-task checks, no publication command occurs without `--allow-pr`, and
  the disable and unsupported-version fixtures preserve the recorded journal
  and branch model. Release verification checks C-8's recorded approvals,
  updated consumers, disable path and offline recovery instructions. With only
  a passing synthetic adapter, an actual profile stays disabled. Give a
  reviewed running profile its matching dated proof and C-3 probe results
  and assert enablement is permitted for that profile only.

## Traceability

| Requirements | Acceptance fixture |
|---|---|
| REQ-01, REQ-02, REQ-03, REQ-04 | AC-01 |
| REQ-05, REQ-06, REQ-07, REQ-08 | AC-02 |
| REQ-09, REQ-10, REQ-11 | AC-03 |
| REQ-12, REQ-13, REQ-14 | AC-04 |
| REQ-15 | AC-05 |
| REQ-16, REQ-17, REQ-18 | AC-06 |
| REQ-19, REQ-20 | AC-07 |

## Risks

| Risk | Impact | Likelihood | Mitigation |
|---|---|---|---|
| Session exposes apparent concurrency with unverified isolation | Lost work or shared-state mutation | High until adapter proof exists | Capability gate, negative probes, serialized fallback |
| Merge-shaped history breaks a linear consumer | Incorrect PR equivalence or recovery verification | Medium | History projection, exact-head checks and disposable Git fixtures before enablement |
| Partial checkout application or an unknown surviving writer | Incorrect base or duplicate work | Medium | Single writer, pending operation evidence, CAS and quarantine |
| Extra handling outweighs elapsed-time gains | Higher cost without better delivery time | Workload-dependent | Equivalent offline evaluation and explicit measurement of rework and quality |

## Assumptions

- A-01 | Unknown capability | Resolved: sequential execution with a reason | Source:
  existing safe path and REQ-07 | Reversible: yes.
- A-02 | Published/started tasks | Resolved: preserve their recorded model unless a
  separately specified, explicitly authorized migration applies | Source: REQ-18,
  existing Git history and recovery obligations | Reversible: yes.
- A-03 | Parallel discovery | Resolved: optimize decomposition, not Discovery's own
  execution | Source: owner request distinguishes decomposition from execution |
  Reversible: yes.
- A-04 | Q-01: non-rewriting stack assembly | Resolved: no-fast-forward candidate merge
  from the per-repository accepted predecessor, with original commits and current parent
  receipts. Extend an existing branch with an additive anchor after owner integration |
  Source: D-03, Git prototype in Notes | Reversible: yes before new
  branch model is recorded.
- A-05 | Q-02: adapter support and limits | Resolved: versioned proof plus live
  capability, permission and negative isolation probes, with safe fallback on unknowns |
  Source: D-02, architecture P10/P11 and both adapter records | Reversible: yes.
- A-06 | Q-03: cross-entry-point transactions | Resolved: versioned single-writer
  intent journal, CAS/pending Git verification and recovery-safe sequential disable |
  Source: architecture P2–P5, root-owned state/Git, existing state-tool checkpoint
  pattern (`scripts/state-tool.py:1979`, `scripts/state-tool.py:2004`) | Reversible: yes
  through a versioned successor.
- A-07 | Checkout application and timeout settings | Resolved: clean root-owned
  destination, namespaced private Git, and only verified permitted deadlines |
  Source: reversible implementation choice preserving existing non-Git
  responsibility of full Execution and owner limits | Reversible: yes.
- A-08 | Review scope for independent children | Resolved: one unit per top-level
  composite for new parallel-stack runs with parent receipt, legacy model unchanged |
  Source: D-01/D-03 and ADR-0009 Decision 4's review unit | Reversible: yes before
  branch materialization.
- A-09 | Completion and performance standard | Resolved: equivalence, zero
  allowed safety deviations in deterministic fixtures and measured comparative
  outcomes without a speed guarantee | Source: owner goal, spec 012 and
  architecture P9/P12 | Reversible: yes.

## Decisions

- D-01 | Parallelize any proved-independent eligible leaves, including cross-composite
  and top-level leaves | Overrides: planned scope of spec 23 and ADR-0009 Decision 4 at
  delivery | Rationale: owner clarification | Follow-up: deliver C-8 before enabling.
- D-02 | Automatic selection when safe and supported | Overrides: planned opt-in-only
  mode of spec 23 at delivery | Rationale: owner clarification | Follow-up: C-1–C-3
  define capacity, disable and fallback.
- D-03 | Parallel temporary branches followed by sequential stack materialization |
  Overrides: sequential construction timing in current Git rules at delivery |
  Rationale: owner clarification | Follow-up: C-4–C-6 define history, verification,
  recovery and PR contracts. ADR-0004 and ADR-0024 sequencing changes are prospective.

## Clarifications

### Session 2026-11-25

- Q: Scope of this work? → A: Update specifications and prepare an implementation plan.
- Q: Include independent top-level and cross-composite leaves? → A: Yes, wherever independence is proved.
- Q: How is parallel mode selected? → A: Automatically when the task and environment permit.
- Q: How should PR order work? → A: Preserve the PR stack, develop on temporary branches in parallel, then assemble the stack sequentially.

### Session 2026-12-02

- Q: How are the recorded implementation blockers resolved? → A: Apply D-01–D-03
  in auto mode. A-04–A-06 record the Git, capability, and recovery decisions without
  modifying any current ADR or claiming any runtime change.

## Open Questions

None. Former blockers Q-01, Q-02 and Q-03 are resolved by A-04, A-05 and A-06
respectively. Runtime capability support is an onboarding result for each concrete
adapter/profile, with specified fallback.

## Notes

### Implementation plan

Eight implementation slices across five delivery groups preserve exclusive ownership.
Each slice delivers
its part of the indicated fixtures, with shared final checks in E.

| Delivery | Owner and boundary | Prerequisites and handoff |
|---|---|---|
| A: Discovery evidence | 1. DM-1 projection and evidence. Spec 020 owns coverage and general decomposition. | Exposes plan/revision/claims records and AC-01 to B. |
| B: Shared execution | 2. Admission and slot semantics. 3. Native adapter isolation and RED/validator handoff. 4. Shared journal, stops and recovery. | Consumes A and supplies C-1–C-3 and DM-2/DM-3 to C–D. |
| C: Git and checkout integration | 5. Stack, manifest and merge-aware restack/history readers. 6. Checkout apply/replay and parent receipts. Spec 024 owns sequential composite delivery. | Consumes B's receipts. AC-04–AC-06 define mutations and verification. |
| D: Entry point wiring | 7. `/execution`, `/execution-execute` and `/spec-run` workflow wiring. | Uses A–C and maintains each caller's gates. |
| E: Evaluation and rollout | 8. Offline equivalent cases, certified profile tests, release and documentation. Spec 012 owns the comparison framework. | Requires A–D and applies C-8 before enabling. |

### Git prototype and design provenance

A disposable Git prototype used two disjoint candidates from the same base.
A stack branch from the accepted predecessor merged the second candidate via
`git merge --no-ff <candidate-oid>`. Its first parent was the predecessor,
second parent the original candidate, RED remained reachable, and its
three-dot diff from the predecessor contained only the second test and feature.
AC-04 expands the prototype to both branches, the combined checks and composite
gate. A separate disposable test verified that importing a complete Git bundle
installed the original candidate and merge objects without refreshing any ref.
Another disposable test squash-integrated the lower unit, appended the approved
base as an anchor on the remaining branch, and verified it preserved the
second unit's RED and exact three-dot file diff. Rebasing the candidate itself
or squashing it during assembly would replace original candidate history.
A shared base across repositories cannot express a valid Git parent.

The previous composite-only specification and its full requirement, data-model and
acceptance-criterion history are retained at Git revision `42325d2`:
`git show 42325d2:.ai/specs/23-composite-branch-model-and-parallel-children.md`.
The previous decomposition evidence schema is available at the same revision in
`020-cost-aware-decomposition.md` under DM-8. Those historical contracts are inputs
to reconciliation.

## Readiness Checklist

| Check | Result |
|---|---|
| 1. Goal states the outcome | PASS — one paragraph defines the verified delivery outcome. |
| 2. Concrete exclusions | PASS — migration, publication authority, quick flow and unrelated workflows are bounded. |
| 3. Stable observable requirements | PASS — REQ-01–REQ-20 specify conditions and required responses. |
| 4. Requirement/criterion traceability | PASS — every REQ and AC is mapped. |
| 5. Testable delivery criteria | PASS — AC-01–AC-07 define discrete fixture assertions and negative outcomes. |
| 6. Non-functional conditions | PASS — safety, determinism and quality are tested and measurements have an explicit comparison basis. |
| 7. Data model and contracts | PASS — plan, journal, transitions, adapter and integration contracts are specified. |
| 8. Edge and failure cases | PASS — invalid, empty and boundary input, stop, retry and partial mutation are covered. |
| 9. Ambiguities recorded | PASS — A-01–A-09 record resolved choices, including Q-01–Q-03. |
| 10. No blocker question | PASS — Git, capability and recovery contracts are resolved. |
| 11. Existing behavior cited | PASS — current rule, workflow, ADR and adapter evidence is explicitly linked. |
| 12. Terminology | PASS — existing leaf, composite and phase terms are retained. |
| 13. Feature-sized | PASS — eight bounded implementation slices have explicit ownership and fixtures. |
| 14. Independent review | PASS — Review: 4 rounds, score 100/100, critic: sub-agent, open: none. |

Verdict: **READY FOR DEVELOPMENT**. Automated readiness does not replace review before implementation.
