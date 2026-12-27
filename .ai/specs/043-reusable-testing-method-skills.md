# Reusable testing-method skills and complete delivery wiring

> **Status on 2026-12-27.** Planned. Both prerequisites have shipped.
> [019](completed/019-local-repair-and-escalation.md) provides bounded repair and
> [038](completed/038-testing-method-integration.md) provides the testing helpers.

## Source

- **Owner request, 2026-12-24 (translated from Russian).** After a comparison of the testing
  methodology in `MASTER_PRD.md` with the shipped workflows: "I accept option A. Review the
  existing specs. If they contain nothing related to this methodology, create a new spec that
  implements everything missing for option A."
- **Option A, as presented and accepted (translated from Russian).** "Thin skills over the
  current `testing_*.py`. The logic stays in one place, but the standalone mode needs a record
  store outside delivery."
- **Accepted gap list.** The same comparison named these gaps: RED evidence accepts only a plain
  `assert`; no reviewer dispatch is described; repair is not connected to testing evidence; the
  method skills and rules are absent; there is no standalone mode; fixes and composites have no
  explicit steps; quality metrics are absent; there is no conditional load on the policy; the
  workflow check looks only for words; and the short method is unmeasured.
- **Review of active specifications, 2026-12-24.** None covers these gaps.
  `019-local-repair-and-escalation.md` delivers the repair loop without testing evidence, and
  `completed/038-testing-method-integration.md` is the delivered base that this work extends.
- **Mode.** Autonomous authoring against main `2b2754d6`.

## Context & Problem

The delivered feature lets a project opt a fresh delivery into risk-based testing.

- `scripts/testing_policy.py`, `testing_methods.py`, `testing_evidence.py` and
  `testing_candidate.py` hold the policy, selection, evidence and candidate gates. Only the
  delivery session reaches them (`scripts/delivery-session.py:40-50`), and both method handlers
  require an active delivery stage (`scripts/testing_methods.py:172-177`).
- `MASTER_PRD.md:471-478` requires the same methods to run without a delivery parent, and
  `MASTER_PRD.md:713-727` names four skills. No `workflows/test-method-*.md` exists.
- The evidence parser accepts a marked source line only when it starts with `assert `
  (`scripts/testing_evidence.py:111-117`). Reports captured on 2026-12-24 with pytest 9.2.0
  showed that it refuses a `pytest.raises` block that did not raise and
  `unittest` assertion methods. Both are ordinary behavioral failures.
- It accepts one native pytest suite (`scripts/testing_evidence.py:90-91`). A Vitest 2 report has
  one suite per file and locates a failure by file and line, not by a marked source line.
- The guide asks the parent to use independent participants
  (`docs/testing-methods-v1.md`, `## Session and authority`), but no workflow says which worker
  to start, when, or with which inputs. The candidate gate compares its reviewer only with the
  author and exposed participants (`scripts/testing_candidate.py:20-26`), so the reviewer who
  approved a leaf can also approve its candidate.
- One sentence in `workflows/spec-run.md:346-349` covers fixes, repairs and composites.
  `workflows/validation-create-fixes.md`, `workflows/validation-execute-fixes.md` and
  `workflows/composite-validation.md` do not mention the methods.
- `/deliver-spec` starts `/spec-run --allow-pr` (`workflows/deliver-spec.md:80`) without the
  repair policy that `/spec-run` accepts (`workflows/spec-run.md:55-57`). Repair rules do not
  mention testing evidence.
- The condition registry has no testing-policy feature (`rules/contract-loads.md:32-38`).
- The run log has no per-leaf first-pass, rework or reviewer fields
  (`scripts/log-step.sh:43-65`). `/retro` reports a first-pass rate per run only
  (`workflows/retro.md:388`).
- `scripts/check-testing-workflows.py:67-79` checks that skills contain action names. It does not
  run the documented sequence.
- The pilot ledger accepts only one full-risk pair of tasks (`scripts/testing_pilot.py:44-45`),
  keeps its state in memory and always reports the short method as unmeasured
  (`scripts/testing_pilot.py:222`).

As a result, common test styles block an opted-in delivery, reviewer independence depends on
improvisation, and defects handled outside `/deliver-spec` cannot use the methods.

## Goal

Let any supported workflow apply the short and full testing methods through reusable skills
backed by the existing helpers, with defined independent reviewers, evidence that accepts
ordinary test styles, and renewed proof after repairs, while only a verified delivery can admit
work for integration and projects without the policy keep their current behavior.

## Scope

- Accepted native failure shapes for pytest and Vitest reports.
- Reviewer roles, dispatch points, inputs and separation.
- Four method skills, two rules and one load condition.
- Explicit method steps in planning, RED, GREEN, fix, repair, composite and Validation workflows.
- Repair activation for enabled deliveries and renewal of evidence after repair.
- A private advisory record store, and verified adoption of an advisory plan by a delivery.
- Per-leaf quality telemetry and its `/retro` summary.
- Short-method support and durable state in the pilot ledger, with a skill to run it.
- An offline scenario that runs the documented sequence, and reconciled documentation.

## Out of Scope

- Enabling the policy in any project, including InvestAI and this repository.
- Running a live pilot, or any other paid model run. The owner selects its tasks and budget.
- Rewriting the existing helpers, changing the selection triggers, or adding a policy version.
- Changing the repair limits, stop classes or escalation rules.
- Native report formats other than pytest JUnit and Vitest JUnit.
- Parallel scheduling, and the context-budget, session-core and loop-definition work in
  `MASTER_PRD.md`.
- Authenticating people, or proving that a reported command ran.

## Actors & Roles

| Actor | Allowed actions |
| --- | --- |
| Project owner | Declares the policy, authorizes policy reconciliation, selects pilot tasks and decides rollout. |
| Coordinator | The Orchestrator in an orchestrated run, otherwise the session that runs the workflow. Starts reviewers, prepares isolated checkouts, runs commands, and alone sends method requests. It may be the author, never a reviewer. |
| Author | The context that plans the leaf. Seals the author assessment. |
| Implementer | Writes the tests and product code. Its identity is recorded, and it never reviews the same leaf. |
| Leaf reviewer | Fresh worker or qualified person bound to one leaf. Performs the blind challenge, then reviews that leaf's evidence. |
| Shared reviewer | One worker or person per delivery or advisory task. Reviews evidence for leaves that need no blind challenge. |
| Candidate reviewer | One worker or person per delivery. Reviews the frozen inventory and the integration candidates. |
| Validator | Existing independent code reviewer. Its role does not change. |

## Terminology

| Term | Meaning |
| --- | --- |
| Guide | `docs/testing-methods-v1.md`, the normative procedure whose bytes the policy digest binds. |
| Delivery mode | A method run whose binding comes from the verified `/deliver-spec` parent. |
| Advisory mode | A method run without that parent. Its records never admit a candidate. |
| Advisory record | The private record that holds advisory decisions and evidence for one task. |
| Adoption | Copying an advisory selection and plan into a delivery after re-verification and independent confirmation. |
| Exposed | Recorded by the existing `expose` operation as having seen material that had to stay hidden. |
| Blind challenge | The reviewer's sealed assessment and omission list, made before seeing the author's risks or tests. |
| Observation | One recorded native run or manual result, as defined by the guide. |
| Post-implementation observation | A validation, healthy, fault or manual observation. |
| Reopen | Retiring a leaf's post-implementation observations after its product code changed. |
| Failure statement | The source statement in a test that the native report identifies as failed. |

The guide's terms leaf, guarantee, critical guarantee, scope and candidate keep their meanings.

## Requirements

### Native evidence

- REQ-01. WHEN a complete pytest report contains a failure that matches a row of
  [Accepted failure shapes](#accepted-failure-shapes), THE SYSTEM SHALL return its failure
  statement for comparison with the designated prediction.
- REQ-02. WHERE the frozen inputs select the Vitest report kind, THE SYSTEM SHALL read all file
  suites and take each failure statement from the frozen test file at the reported location.
- REQ-03. IF a report contains a skipped case, an error, an unlisted failure shape or more than one
  failure in a case, THEN THE SYSTEM SHALL refuse the observation and leave its guarantees
  unresolved.
- REQ-04. THE SYSTEM SHALL freeze a non-default report kind with the other effective inputs and
  treat an omitted kind as pytest without changing the digest of existing records.

### Independent reviewers

- REQ-05. WHEN calibration is enabled, the author's sealed assessment names a trigger or a
  participant was exposed, THE SYSTEM SHALL obtain a blind challenge from a fresh leaf reviewer
  before any new test for that plan revision is written.
- REQ-06. WHILE a leaf reviewer remains available, unexposed and bound to the current plan
  revision, THE SYSTEM SHALL use that reviewer for all evidence reviews of the leaf, unless the plan
  was adopted.
- REQ-07. WHEN a leaf needs no blind challenge and its plan was not adopted, THE SYSTEM SHALL obtain its evidence reviews from
  the shared reviewer.
- REQ-08. IF an actor recorded as a leaf's author or Implementer submits its evidence review, or an
  actor with any recorded role in an inventoried leaf submits an inventory or candidate verdict,
  THEN THE SYSTEM SHALL refuse the submission.
- REQ-09. IF no eligible reviewer is available, THEN THE SYSTEM SHALL hold the affected gate and
  name the missing role.

### Skills, rules and hooks

- REQ-10. THE SYSTEM SHALL provide `/test-method-select`, `/test-method-review`,
  `/test-method-evidence` and `/test-method-pilot` on every supported harness, using the existing
  helpers for every decision.
- REQ-11. THE SYSTEM SHALL keep the method procedure in the guide, activation and admissibility in
  `contract-test-policy`, and reviewer and hook obligations in `contract-test-method`.
- REQ-12. WHEN the effective policy is `v1`, THE SYSTEM SHALL apply the obligation listed for each
  workflow in [Workflow hooks](#workflow-hooks).
- REQ-13. WHILE the effective policy is `off`, THE SYSTEM SHALL let deliveries and workflow hooks
  load no method rule, skill or guide, start no testing reviewer and write no method record.

### Repair

- REQ-14. WHEN an enabled delivery starts development, THE SYSTEM SHALL pass
  `--repair-policy bounded-local` to `/spec-run`.
- REQ-15. WHEN product code of a leaf changes after a post-implementation observation, THE SYSTEM
  SHALL reopen the leaf and require new observations and reviews before acceptance.
- REQ-16. WHEN a repair or fix adds a test for an already planned leaf, THE SYSTEM SHALL amend that
  leaf's plan before the test is written and obtain its approval against the original pre-change
  baseline before product code changes.
- REQ-17. IF that test, run with the leaf's authorized collection stubs, neither fails at its
  predicted statement nor passes as preserved behavior on the original baseline, THEN THE SYSTEM
  SHALL stop the repair with its evidence preserved.

### Advisory mode

- REQ-18. WHEN a method skill or hook runs without a verified delivery binding, THE SYSTEM SHALL
  record its work in an advisory record marked `mode: advisory` with the resolving commit.
- REQ-19. THE SYSTEM SHALL apply the same selection, planning, RED and evidence checks in advisory
  mode as in delivery mode.
- REQ-20. IF a candidate operation is requested in advisory mode, THEN THE SYSTEM SHALL refuse it.
- REQ-21. IF the guide or effective declaration differs from the advisory record, THEN THE SYSTEM
  SHALL refuse further work on that record until a renewal archives its prior decisions.
- REQ-22. IF the policy declaration is malformed, duplicated or unsupported, THEN THE SYSTEM SHALL
  stop at the first method hook and name the invalid declaration.
- REQ-23. WHEN a delivery adopts an advisory plan, THE SYSTEM SHALL bind it only after every check
  in [Adoption checks](#adoption-checks) passes.
- REQ-24. THE SYSTEM SHALL NOT adopt advisory observations, reviews, continuations or acceptances.
- REQ-25. WHERE a user invokes a method skill directly while the policy is `off`, THE SYSTEM SHALL
  run it in advisory mode without activating workflow hooks.

### Quality telemetry

- REQ-26. WHEN an orchestrated leaf closes or stops in a run, THE SYSTEM SHALL emit a
  `leaf-quality` telemetry event with the measured fields in [Telemetry](#telemetry).
- REQ-27. IF a value was not measured or the write fails, THEN THE SYSTEM SHALL omit the value or
  event and continue the run.
- REQ-28. WHEN `/retro` reads these events, THE SYSTEM SHALL report each measure with its number of
  contributing leaf runs, and exclude the events from existing step and run metrics.

### Pilot

- REQ-29. WHERE a pilot protocol declares a short panel, THE SYSTEM SHALL compare short-eligible
  tasks under the existing matched rules and report their results separately from full-risk tasks.
- REQ-30. WHEN a pilot resumes in a new session, THE SYSTEM SHALL restore its state from a durable
  ordered ledger without accepting changed protocol bytes.
- REQ-31. THE SYSTEM SHALL report no rollout approval from a pilot result.

### Qualification and documentation

- REQ-32. THE SYSTEM SHALL run the documented method sequence offline through the real session and
  advisory commands for full, short, repaired, composite and adopted leaves.
- REQ-33. THE SYSTEM SHALL verify the installed skills of both harness packages against the same
  delivery source.
- REQ-35. IF an advisory acceptance names live files whose bytes or modes differ from the tested
  tree, THEN THE SYSTEM SHALL refuse the acceptance.
- REQ-36. IF a post-implementation observation fails or its review returns `hold`, THEN THE SYSTEM
  SHALL keep the leaf unclosed, retain the failed and earlier evidence, and stop the run naming the
  unresolved guarantee.
- REQ-37. THE SYSTEM SHALL perform the method steps of leaves, composites and quick tasks at the
  points in [Timing](#timing).
- REQ-34. THE SYSTEM SHALL update the operating manual, pipeline reference and
  `MASTER_PRD.md` to describe the delivered behavior and the resolved requirement conflict in D-05.

## Data Model

**Advisory record (new).** A JSON file in
`<git-common-dir>/orchestrail-testing-advisory/<key>.json`. The directory has mode `0700` and
files have mode `0600`. Writes are atomic and use a lock in that directory, separate from the
delivery lease. The existing delivery record size limit applies.

| Field | Type and rule |
| --- | --- |
| `schema_version` | Integer `1`. An unknown version is refused. |
| `mode` | String `advisory`. |
| `identity` | Object with canonical origin or `null`, physical root and project-relative task path. `key` is the SHA-256 of its canonical JSON. |
| `resolving_commit` | Full commit ID at record creation. Baselines must descend from it. |
| `declaration` | Effective declaration at creation or renewal: `off`, `v1/yes` or `v1/no`. |
| `testing_policy` | Object with `version`, `calibration`, `source`, `source_digest`, `digest` and `generation`. `reviewed_digest` is `null`. It has no integration branch. |
| `testing_methods`, `testing_evidence`, `testing_superseded`, `testing_history` | Same shapes and lifecycle as in the delivery record. |

Retained native reports use the existing content-addressed form in the advisory directory.
Records persist until the owner removes them. No workflow deletes them.

**Delivery record (existing, additive).** An adopted method entry gains
`adopted_from: {record, leaf, digest}` and the submitted `confirmation`. An evidence entry gains `implementers`, a list of distinct
actor names outside the designation digest. Records without these fields remain valid.

**Frozen inputs (existing, additive).** `report` is present only when it is `vitest-junit`. Observations
of that kind add `lockfile: {path, blob}` beside the inputs.

**Pilot ledger (new).** An append-only JSON Lines file at the path the operator supplies. Its first
row holds the protocol and its SHA-256. Each later row holds a sequence number, the previous row's
digest, the operation and its JSON arguments. State is rebuilt by replaying rows in order. The file
has mode `0600`, and each command holds an exclusive lock on it.

## Contracts & Interfaces

### Accepted failure shapes

For pytest, the failure statement is the last source line marked `>` in the failure detail, without
the marker and surrounding whitespace. A row matches only when every column matches.

| Shape | Statement starts with | Failure message starts with | Detail ends with |
| --- | --- | --- | --- |
| Plain assertion | `assert ` | `AssertionError` or `assert ` | `: AssertionError` |
| Expected exception not raised | `with pytest.raises(` or `pytest.raises(` | `Failed: DID NOT RAISE` | `: Failed` |
| Exception text mismatch | `with pytest.raises(` or `pytest.raises(` | `AssertionError` | `: AssertionError` |
| `unittest` assertion | `self.assert` or `with self.assert` | `AssertionError` | `: AssertionError` |

The existing form whose body equals its literal `assert ` message remains accepted. An unexpected
exception, including a different exception inside `pytest.raises`, remains refused.

For Vitest:

- The root is `testsuites`. Each child is one file suite. Counts in every suite and at the root
  must match the parsed cases. A missing root `skipped` count is valid only when no case is skipped.
- A case ID is `<classname>::<name>` and must be unique across the report.
- A failure has type `AssertionError`. Its first location line that names a file in the frozen
  `tests` list, resolved from the execution directory, supplies the statement. The statement is
  that source line without surrounding whitespace, read from the frozen bytes. It must contain
  `expect(`, `expect.` or `assert`.
- Each request names `lockfile`, a tracked dependency lockfile in the tested tree. The helper refuses
  a missing or untracked file and records its path and blob ID in the observation, outside the frozen
  inputs. A later pull request may therefore change dependencies without invalidating the frozen
  inputs of earlier leaves. Candidate `reuse` requires the same blob ID as the accepted observation.
- When new tests import a dependency that the baseline lockfile lacks, the leaf uses an authorized
  collection stub. Otherwise it lists the manifest and lockfile as fixtures, and planning is refused
  if a later pull request in the stack is planned to change them.
- The coordinator installs packages from that lockfile into a directory above the checkout, because
  an untracked file inside the checkout is refused (`scripts/testing_evidence.py:49`).

A designated prediction must equal the failure statement in both formats.

### Skills

| Invocation | Result |
| --- | --- |
| `/test-method-select <task-dir> [<leaf>] [--standalone] [--calibration yes\|no]` | Opens the leaf, collects required seals, selects and records the method and plan. |
| `/test-method-review <task-dir> [<leaf>] --phase omission\|red\|evidence\|inventory\|candidate` | Runs as the reviewer. Returns a report and sends no session request. Only `inventory` omits the leaf. |
| `/test-method-evidence <task-dir> <leaf> --phase red\|validation` | `red` designates cases, records the RED or preservation observation, obtains its review and records continuation. `validation` records and reviews post-implementation observations, then accepts. |
| `/test-method-pilot <config> --ledger <path>` | Runs one matched comparison through the pilot command. |

- Without `<leaf>`, selection processes every active leaf and composite in plan order.
- A quick task uses the leaf name `quick`.
- A verified delivery child uses delivery mode. Every other invocation uses advisory mode.
  `--standalone` states advisory mode explicitly and is refused inside a delivery child.
- `--calibration` applies only when an advisory record is created or renewed and no policy is declared. Its
  default is `no`. A conflict with a declaration is refused.
- Review phase `red` covers RED and preservation observations. Phase `evidence` covers
  post-implementation observations.
- Review phases `inventory` and `candidate` are refused in advisory mode.
- Each evidence phase resumes at its first unrecorded operation. `red` returns after continuation is
  recorded, and never changes product code. `validation` stops with "Testing continuation is not
  recorded for <leaf>. Run /test-method-evidence <task-dir> <leaf> --phase red." when RED approval
  is missing. A leaf whose guarantees are all manual uses only `validation`.

### Reviewer inputs and report

| Phase | Reviewer receives | Withheld |
| --- | --- | --- |
| `omission` | Accepted sources, affected boundaries, existing checks, scope digest | Author assessment, risk list, new tests, other assessments |
| `red` | Plan, frozen tests and fixtures, baseline, native report | Implementer reasoning |
| `evidence` | Plan, tested tree, native reports, manual results, fault descriptions | Implementer reasoning |
| `inventory` | Ordered manifest, task invariants, plans, proposed prerequisites and deferrals | Earlier reviewer reasoning |
| `candidate` | One guarantee, planned merge tree, native report or manual result, earlier impact | Earlier reviewer reasoning |

The reviewer returns these fields, and the coordinator copies them unchanged into the existing
request. The coordinator adds the actor name and attests `qualified`, `blind` for a seal, and
`equivalent` and `eligible` for `reuse`. A `reuse` has no `digest`.

| Phase | Report fields | Request that consumes them |
| --- | --- | --- |
| `omission` | `assessment` with `defect`, `effect`, `recovery`, `assertion`, `reason` and `triggers`; `challenge`; `omissions` | `testing-method`, `seal`, role `reviewer` |
| `red`, `evidence` | `digest`, `verdict`, `reasons` for every guarantee in the plan | `testing-evidence`, `review` |
| `inventory` | `verdict`, `reason`, `task_review` | `testing` in `accept-ready-stack`, or `testing-candidate`, `renew` |
| `candidate` | `digest`, `verdict`, `reason`, `impact` for a prior guarantee | `testing-candidate`, `review` or `reuse` |

Every phase except `omission` returns verdict `accept` or `hold`. A `hold` returns the findings to the
plan or evidence owner and submits no approval. On exposure the existing `expose` operation applies,
and a fresh reviewer replaces the participant.

### Plan amendment

An amendment uses the existing `amend` operation, which clears both assessments. The author reseals
for the new revision. When REQ-05 applies to that revision, a fresh reviewer who has not seen the
leaf's plan, tests or evidence performs the blind challenge and becomes its leaf reviewer. The
helper refuses later seals and reviews of that leaf by its superseded reviewer. The fresh reviewer counts as a
replacement. Existing tests may already be present in the checkout, but they are withheld from the
challenge. Every designated case, old and new, is then observed again on the original baseline.

### Load condition

`contract-loads` gains `Condition feature method.policy: off | v1`, with each value in its own code
span as in the existing rows. A delivery child reads the value from its verified binding. Any other
workflow reads the declaration in the runbook tracked at the checkout's `HEAD`. An absent section,
explicit `off`, untracked or absent runbook, repository without a commit, or directory outside Git
gives `off`. An invalid declaration follows REQ-22. The condition's
`on_unknown: load` keeps the existing conservative behavior.

### Workflow hooks

Every listed workflow loads `contract-test-method` conditionally on `method.policy == v1` and cites
the matching section. These citations replace the current enabled-delivery sentences.

| Workflow or rule | Obligation when the policy is `v1` |
| --- | --- |
| `discovery-decompose` | Select the method and accept the plan before writing each test plan. |
| `atomic-execution-tests` | Author tests from the accepted plan. Obtain RED or preservation approval before reporting continuation. |
| `atomic-execution-implement` | Require the recorded continuation before changing product code. |
| `atomic-execution-repair`, `contract-repair-loop` | Apply REQ-15 to REQ-17 at the RED and GREEN checkpoints. |
| `atomic-validation-close` | In the caller's session, require accepted evidence before closing the leaf. In a separate Validator, return closure as a delta; its Orchestrator requires accepted evidence before applying it. |
| `validation-create-fixes` | Select a method and plan for each dedicated or shared fix. |
| `validation-execute-fixes` | Require accepted evidence for each fix, and reopen each earlier leaf whose guarantee the fix affects. |
| `composite-validation` | Observe and accept combined guarantees separately from child evidence. |
| `validation-contract` | Require acceptance for every active leaf, fix and composite. |
| `contract-quick-execution` | Apply the methods to the inline contract as leaf `quick`, and reopen it after an inline repair. |
| `spec-run`, `execution-execute` | Start the assigned reviewers, recheck the policy before each dispatch and resume, obtain composite RED before the first child, and run post-implementation steps at the points in [Timing](#timing). |
| `deliver-spec`, `contract-delivery` | Bind the policy, pass the repair policy, start the candidate reviewer and require candidate approval. |

### Timing

| Step | Leaf or fix | Composite | Quick task |
| --- | --- | --- | --- |
| Selection and plan | Before its test plan | In Discovery, before any child test plan | After the inline contract, before tests |
| Test author | Its Implementer | A fresh Implementer that changes no product code, before the first child starts | The quick session |
| RED or preservation approval | Before its product code changes | On the original baseline, before the first child changes product code | Before product code changes |
| Post-implementation observation | After the independent DONE verdict | On the tree with all children integrated, after the composite checks pass | After GREEN, before `/validation-contract` |
| Acceptance | Before closure is applied | Before the composite is marked passed | Before the contract check passes |

Composite tests stay in the detached test snapshot while children are built, so they do not break
the children's checks. The same bytes are added after the last child and before composite validation:

- **`per-composite`:** after the last accepted merge, the Orchestrator commits them on the composite
  branch and records that commit through the journal's existing commit-intent procedure.
- **`per-leaf`:** closing the last child returns that the composite is ready instead of starting
  `/composite-validation`. The Orchestrator commits the tests on the last child's branch, then starts
  composite validation. With the policy `off`, the existing trigger is unchanged.
- **Uncommitted standalone work:** the coordinator adds the tests to the live files and to the product
  snapshot. It creates no branch commit.

A composite whose guarantees are all manual needs no test author or RED.

A NEEDS WORK repair precedes post-implementation observation. Reopening therefore applies to later
changes such as Validation fixes, composite repairs and inline quick repairs.

A failed observation or `hold` after DONE does not enter the bounded repair loop, which accepts only a
NEEDS WORK verdict. The run stops with "Testing evidence for <leaf> is unresolved: <guarantee>. Amend
its test plan or authorize a product fix, then resume." An amended plan follows
[Plan amendment](#plan-amendment). An authorized product fix returns the leaf to an Implementer and
then to a new independent verdict. If only the observation failed to run, it can be repeated.
The helper keeps its current behavior and stores no failed run. The coordinator retains the native
report and the reviewer's `hold` report in restricted private evidence, never in the run log.

### Isolated checkouts for uncommitted work

A standalone workflow may leave its changes uncommitted. The coordinator then creates a detached
linked worktree outside the live checkout and commits explicit paths there, never on a branch:

1. A baseline snapshot of the pre-change files, when they differ from `HEAD`.
2. A test snapshot that adds only tests, fixtures and authorized stubs.
3. A product snapshot with the implemented files.

These commits are never pushed and do not change the live branch, index or files. `/bugfix` keeps its
rule against committing for the user and names this exception. An advisory `accept` request adds
`live_paths`, the changed project-relative paths. The helper refuses a list that omits any path that
differs between the baseline and the tested tree, then compares bytes, modes or absence with the
tested tree under REQ-35. The coordinator removes a worktree it created after acceptance,
without force, and reports one that it cannot remove.

If the checkout cannot be created, the caller stops with "Isolated testing checkout is unavailable.
Allow a detached linked worktree or remove the testing policy."

### Session operations

Existing results keep their shapes. Changes to requests:

| Action and operation | Request change | Behavior |
| --- | --- | --- |
| `testing-evidence`, `designate` | Adds required `implementer` | Records the actor. |
| `testing-evidence`, `continue` | Adds optional `implementer` | Adds a replacement worker to the record. |
| `testing-evidence`, `reopen` (new) | `leaf`, `decision_digest`, `root`, `head`, `reason`, optional `implementer` | See below. |
| `testing-method`, `adopt` (new) | Common method fields without `revision`, plus `advisory: {record, leaf, digest}` and `confirmation: {actor, qualified, verdict, reason}` | See [Adoption checks](#adoption-checks). |

`reopen` requires a clean checkout at `head`, descended from the baseline. Its reference is the
accepted tree or, without an acceptance, the tree of the latest validation or manual observation.

- With no reference, it refuses with "no post-implementation evidence"; no reopening is needed.
- With a reference equal to the tree at `head`, it refuses with "no change since the last observation".
- Otherwise it removes the acceptance and the current post-implementation selections. It keeps past
  runs, reviews, RED and continuation, and retires every candidate history. A delivery in Integration
  must then use the existing `renew`.

For REQ-08, evidence review checks the leaf's current and superseded author and `implementers`.
Inventory and candidate verdicts check the authors, assessors, exposed participants, evidence
reviewers and `implementers` of every inventoried leaf in the current, superseded and archived
records. A replacement candidate reviewer is allowed. The helper trusts the names the coordinator
supplies.

`reopen` is also available in advisory mode. `adopt` and all candidate operations are delivery-only.

### Adoption checks

An advisory record outlives its task directory. Adoption serves an owner who planned a leaf in a
standalone task and later delivers that work from a specification. The source is another task: a
delivery refuses a specification that already has a task (`scripts/delivery_state.py:149-162`), and
adoption does not change that refusal. Source and target leaf names may differ. This use is
intentionally narrow: the delivery must build its scope manifest from the same sources. If the new
specification adds or changes an accepted source, the scope differs and the delivery selects afresh.

All of these must hold:

1. The delivery leaf has no sealed assessment.
2. The advisory record is readable, belongs to the same Git common directory and has the same
   canonical origin. A `null` origin does not match.
3. The advisory plan is complete and its digest equals the requested digest.
4. The scope digest equals the delivery leaf's scope, and the guide digest equals the bound one.
5. With bound calibration `yes`, both advisory assessments exist.
6. Repeating the existing selection and plan checks under the bound policy gives the same method and
   triggers.
7. The confirming actor accepts and has no recorded role in the advisory leaf.

Adoption copies the assessments, exposed participants, selection, guarantees and dispositions, assigns
a new revision and computes a new bound plan digest. The confirming actor becomes the reviewer for the
leaf's evidence, and counts as an assessor under REQ-08. A refusal leaves both records unchanged. All evidence is then produced in the delivery.

### Advisory command

`python3 <source>/scripts/testing-advisory.py --root <repository> --task <task-dir>
[--calibration yes|no]` reads one JSON request from standard input. Actions are `testing-method`,
`testing-evidence`, `status` and `renew`. It prints one JSON object with `ok` and `result`, or `ok`
and `error`. Exit codes are `0` for success, `1` for a refusal and `2` for invalid usage. `status`
returns the policy fields, leaf names and gate positions without assessments. `renew` archives the
current decisions, increments the generation and resolves the current guide and declaration. While the
declaration is `off`, `renew` keeps the stored calibration unless `--calibration` replaces it.

### Pilot command

`python3 <source>/scripts/testing-pilot.py <config> --ledger <path> <operation>` exposes the
existing ledger operations `begin`, `seal`, `finish`, `recover` and `report`. It reads operation
arguments as JSON from standard input and uses the advisory command's output and exit-code
conventions. In `seal`, `tests` is the base64 text of the test bytes.

A protocol without `panel` keeps the current full-risk rules. With `panel: short`:

- `tasks` has at least two entries. Keys are distinct lowercase kebab-case names.
- Each task adds a required `triggers` array using the guide's trigger names. It must be empty.
- Each fault has severity medium, low or minor.
- `report` sets `short` to `{tasks, totals}`, where `tasks` lists the task keys and `totals` has the
  existing per-arm totals. It stays `null` when the report is not comparable, and for other panels.

### Telemetry

`leaf-quality` joins the synthetic step names. The Orchestrator writes it with outcome `ok` for a
closed leaf and `blocked` for a stopped one. The event names the leaf in `subtask`. Values cover the
whole run so far. Readers use the last event for each run and subtask. A later session has its own
run, so `/retro` counts leaf runs, not distinct leaves.

| Field | Type | Meaning |
| --- | --- | --- |
| `red_first_pass` | `yes` or `no` | Whether the first RED checkpoint was accepted without returning to the Implementer. Omitted when no RED applies. |
| `green_first_pass` | `yes` or `no` | Whether the first independent leaf verdict was DONE. |
| `rework` | Count | Returns of the leaf to an Implementer after its first GREEN report. |
| `reviewer_spawns` | Count | Leaf reviewers started for this leaf, replacements included. Shared and candidate reviewers are excluded. |
| `closure_words` | Count | Mandatory instruction words loaded by the leaf's workers, from `scripts/measure-context.py`. |

The command options are the field names with hyphens. Existing readers accept logs without them.

## Non-Functional Requirements

| Attribute | Target | Verification |
| --- | --- | --- |
| Disabled parity | Zero method sources loaded, reviewers started and method records written; the same dispatch arguments to `/spec-run` as before | Fixture comparison with the pre-change source; direct skill use is excluded |
| Compatibility | Delivery records and pytest inputs written before this change stay readable and keep their digests and verdicts | Stored fixtures from the pre-change helpers |
| Reviewer cost | At most one leaf reviewer per leaf and one shared and one candidate reviewer per delivery, excluding replacements | Distinct reviewer names in the scenario's method records, and dispatch rules in the installed skills |
| Confidentiality | No assessment, assertion, path or reviewer identity in the run log; private modes on stored files | Log and file-mode checks |
| Host support | Helpers and checks pass on Linux and on the supported macOS host | Existing suites on both hosts |
| Suite time | The complete test set stays within its existing 15-minute ceiling | `scripts/run-tests.sh` on the reference host |
| Offline checks | No new check uses a model, provider or package download; report parsing uses captured fixtures | Execution without network access |

## Edge Cases & Failure Modes

| Case | Expected behavior | Requirement |
| --- | --- | --- |
| `pytest.raises` receives a different exception | Refuse as an error, not as RED | REQ-03 |
| Subtests report several failures in one case | Refuse; split the cases | REQ-03 |
| Vitest location names only a helper outside the frozen tests | Refuse; no statement can be bound | REQ-02, REQ-03 |
| Two Vitest files contain the same test name | Distinct IDs through the file name | REQ-02 |
| Reviewer sees withheld material | Expose the participant and use a fresh reviewer; keep the superseded record | REQ-05, REQ-06 |
| Reviewer session is lost after sealing | Reuse the seal for unchanged inputs; start a replacement for later reviews | REQ-06, REQ-09 |
| Leaf reviewer proposed as candidate reviewer | Refuse the verdict | REQ-08 |
| Repair changes no tracked bytes, or precedes any post-implementation observation | Refuse `reopen` with its reason and continue | REQ-15 |
| Live files change after an advisory product snapshot | Refuse acceptance and name the differing paths | REQ-35 |
| Repair test imports an API that the baseline lacks | Use the leaf's authorized stubs; stop if it still cannot be collected | REQ-17 |
| Repair needs a new test for a leaf that had a blind challenge | Amend, use a fresh reviewer and observe all cases again | REQ-05, REQ-16 |
| Critical fault is not detected after DONE | Hold closure and stop; amend the plan or authorize a fix | REQ-36 |
| Composite tests fail while children are incomplete | Keep them in the detached snapshot until the last child is integrated | REQ-37 |
| New tests import a dependency missing from the baseline | Use an authorized stub or freeze the manifest and lockfile as fixtures | REQ-02, REQ-17 |
| A later pull request changes the lockfile | Keep earlier inputs valid; observe the affected candidate guarantees again | REQ-02 |
| Fix affects a leaf accepted earlier | Reopen that leaf before Validation passes | REQ-12, REQ-15 |
| Two advisory commands run at once | Serialize by the advisory lock; refuse a stale revision | REQ-18 |
| Advisory work runs beside an active delivery | Separate records and locks; neither changes the other | REQ-18 |
| Interrupted advisory write | The previous complete record remains readable | REQ-18 |
| Hook runs in a directory outside Git or without a commit | Treat the policy as `off` and continue | REQ-13 |
| Skill is invoked directly in such a directory | Stop; tested trees cannot be identified | REQ-25 |
| Advisory guide differs from the delivery guide | Refuse adoption; run selection in the delivery | REQ-23 |
| Advisory plan has one assessment but calibration is on | Refuse adoption | REQ-23 |
| Delivery specification already has a quick or unowned task | Preserve the existing handoff; adopt nothing | REQ-23 |
| Leaf stops, resumes in the same run and closes | Readers use only the last event | REQ-26, REQ-28 |
| Telemetry helper or measurement is unavailable | Omit the unmeasured data and continue | REQ-27 |
| Pilot ledger is truncated or edited | Refuse to resume and name the first invalid row | REQ-30 |

## Acceptance Criteria

- AC-01 (REQ-01, REQ-03). Given captured pytest reports for each accepted shape and for an
  unexpected exception, a skipped case and repeated subtest failures, when the parser reads them,
  then it returns the marked statement for each accepted shape and refuses the others.
- AC-02 (REQ-02, REQ-03). Given a captured Vitest report with several files and matching frozen
  sources, when the parser reads it, then each assertion failure yields its source line, and a
  type error, skipped case, count mismatch or location outside the frozen tests is refused.
- AC-03 (REQ-04). Given stored inputs from before this change, when they are digested again without
  a report kind, then the digest is unchanged; when the kind changes after designation, then the
  observation is refused.
- AC-04 (REQ-05, REQ-06). Given a triggered, calibrated or exposed leaf, when tests are requested
  without a completed plan, then the helper refuses to designate them, and planning is refused
  without a sealed reviewer assessment; the installed planning and dispatch instructions place a
  fresh reviewer with only blind inputs before test authoring and reuse that reviewer afterwards.
- AC-05 (REQ-07). Given calibration is off and several unexposed leaves have no trigger, when the
  scenario completes them, then their records name one shared reviewer and contain no reviewer
  assessment.
- AC-06 (REQ-08). Given recorded author, Implementer, assessor, exposed and evidence-reviewer names,
  including names only in superseded or archived records, when each submits a verdict that REQ-08
  bars, then the helper refuses it; an unrecorded participant's identical verdict is accepted.
- AC-07 (REQ-09). Given a missing review, when continuation, acceptance, inventory or publication is
  requested, then the helper refuses it; the installed instructions stop and name the missing role.
- AC-08 (REQ-10, REQ-33). Given isolated Claude Code and Codex installations, when they are
  inspected, then all method skills and rules resolve and use helpers from the same source.
- AC-09 (REQ-11). Given the instruction sources, when they are checked, then each method obligation
  has one owning section and every citation to it resolves.
- AC-10 (REQ-12). Given both installed packages, when every row of the hook table is checked, then
  each workflow has the conditional load and cites the owning section before the action that its
  obligation guards; removing any one citation fails the check.
- AC-11 (REQ-13). Given an absent or `off` policy, an untracked runbook, a repository without a commit
  and a directory outside Git, when hook conditions are evaluated, then they are false, the resolved
  loads equal the unconditional baseline, and no method record is created.
- AC-12 (REQ-14). Given the installed delivery instructions, when the child invocation is resolved for
  enabled and disabled policies, then only the enabled one contains
  `--repair-policy bounded-local`.
- AC-13 (REQ-15). Given a leaf accepted before a Validation fix changes its product code, when it is
  reopened at the fix commit, then acceptance is refused until post-implementation observations are
  recorded and reviewed on the new tree, and the RED approval remains recorded; with no earlier
  observation or no changed tree, `reopen` is refused with its stated reason.
- AC-14 (REQ-16, REQ-17). Given a planned leaf, when a repair adds a test, then a new plan revision is
  required, and continuation is granted only if the test fails as predicted or passes as preserved
  behavior on the original baseline, including through an authorized stub; any other result is refused.
- AC-15 (REQ-18). Given a task without a delivery parent, when a method runs, then a private
  advisory record names its mode and resolving commit, and no delivery record or lease changes.
- AC-16 (REQ-19). Given identical method requests, when they run in both modes, then selection,
  planning, RED and evidence verdicts match.
- AC-17 (REQ-20). Given an advisory record with accepted evidence, when a candidate operation or
  `--phase candidate` is requested, then it is refused.
- AC-18 (REQ-21). Given advisory records created under `off` and `v1`, when the guide or effective
  declaration changes, then work is refused until `renew`, after which the prior decisions remain
  readable in its history.
- AC-19 (REQ-22). Given a duplicated or malformed declaration, when a standalone workflow reaches a
  method hook, then it stops before tests or product code change.
- AC-20 (REQ-23). Given an advisory plan from another task and a delivery started through its normal
  preflight, when the plan is adopted under a different leaf name, then a newly bound plan is
  recorded; when any single adoption check fails, then adoption is refused and both records are
  unchanged.
- AC-21 (REQ-24). Given an advisory leaf with accepted evidence, when its plan is adopted, then the
  delivery has no observation, review, continuation or acceptance for it, and continuation is refused.
- AC-22 (REQ-26, REQ-27). Given leaves that close, stop, and stop then close in one run, when the run
  log is read, then each transition has an event with only measured values; an unwritable log does not
  change the run's result.
- AC-23 (REQ-28). Given logs with and without the new events, when they are summarized, then each new
  measure uses the last event per run and subtask and states its contributing leaf runs, and existing
  metrics are equal in both cases.
- AC-24 (REQ-29, REQ-31). Given a complete short panel, when the pilot reports, then `short` holds its
  tasks and totals and rollout remains unapproved; a serious fault, a named trigger or a single task
  is refused before work begins.
- AC-25 (REQ-30). Given an interrupted pilot, when it resumes from its ledger, then the report
  equals that of an uninterrupted run; changed protocol bytes or an edited row are refused.
- AC-26 (REQ-32). Given a disposable repository and simulated provider, when the documented requests
  run through the real session and advisory commands, then the full, short, repaired, composite and
  adopted leaves reach verified publication, and omitting any required review is refused at that
  review.
- AC-27 (REQ-34). Given the updated documentation, when a reader checks activation, skill use,
  advisory limits and the status of the earlier design, then they match the shipped behavior and no
  page claims that the methods exist only inside delivery.
- AC-28 (REQ-25). Given an `off` policy, when a method skill's advisory request is sent directly, then
  it succeeds and records declaration `off`, and workflow hook conditions remain false.
- AC-29 (REQ-35). Given an advisory product snapshot, when a live file differs in bytes, mode or presence,
  or a changed path is not listed, then acceptance is refused and names it; when all match, then acceptance succeeds without
  changing the live branch, index or files.
- AC-30 (REQ-36). Given a DONE leaf, when its validation run fails, its fault is not detected or its
  reviewer returns `hold`, then `accept` is refused, earlier accepted RED, continuation and passing
  observations remain in the record, and the installed instructions retain the failed report privately
  and stop before closure with the named guarantee.
- AC-31 (REQ-37). Given the scenario's leaf, quick task and composites under both branch models, when each method step is
  requested before its prerequisite method step in the record, then the helper refuses it; the installed instructions
  place every step at its point in the timing table.
- AC-32 (REQ-02). Given a stack whose later pull request changes the lockfile, when an earlier Vitest
  leaf is checked on both candidates, then its frozen inputs are accepted on both, and `reuse` is
  refused where the lockfile differs.

## Traceability

| Requirement | Acceptance criteria |
| --- | --- |
| REQ-01 | AC-01 |
| REQ-02 | AC-02, AC-32 |
| REQ-03 | AC-01, AC-02 |
| REQ-04 | AC-03 |
| REQ-05 | AC-04 |
| REQ-06 | AC-04 |
| REQ-07 | AC-05 |
| REQ-08 | AC-06 |
| REQ-09 | AC-07 |
| REQ-10 | AC-08 |
| REQ-11 | AC-09 |
| REQ-12 | AC-10 |
| REQ-13 | AC-11 |
| REQ-14 | AC-12 |
| REQ-15 | AC-13 |
| REQ-16 | AC-14 |
| REQ-17 | AC-14 |
| REQ-18 | AC-15 |
| REQ-19 | AC-16 |
| REQ-20 | AC-17 |
| REQ-21 | AC-18 |
| REQ-22 | AC-19 |
| REQ-23 | AC-20 |
| REQ-24 | AC-21 |
| REQ-25 | AC-28 |
| REQ-26 | AC-22 |
| REQ-27 | AC-22 |
| REQ-28 | AC-23 |
| REQ-29 | AC-24 |
| REQ-30 | AC-25 |
| REQ-31 | AC-24 |
| REQ-32 | AC-26 |
| REQ-33 | AC-08 |
| REQ-34 | AC-27 |
| REQ-35 | AC-29 |
| REQ-36 | AC-30 |
| REQ-37 | AC-31 |

## Risks

| Risk | Impact | Likelihood | Mitigation |
| --- | --- | --- | --- |
| A wider parser accepts an infrastructure failure as RED | High | Medium | Closed shape table, captured negative fixtures and exact prediction match |
| Guide changes hold an enabled delivery | Medium | Low; no local project declared the policy on 2026-12-24 | Existing owner reconciliation; announce the change in the manual |
| The coordinator omits `reopen` after a repair | High | Medium | Explicit repair hook and scenario check; a changed candidate tree still needs new proof or reviewed impact |
| Advisory approval is mistaken for delivery admission | High | Low | Separate store, `mode` field, refused candidate operations and adoption checks |
| Offline checks cannot prove that a live model follows the instructions | Medium | Medium | Helper refusals guard every approval; a live run remains an owner-authorized evaluation |
| Reviewers add cost without better detection | Medium | Medium | Reuse one leaf reviewer, record spawns and keep the policy opt-in |
| Vitest changes its report format | Medium | Medium | Refuse unknown shapes; add captured fixtures before extending support |

## Assumptions

- A-01 | Normative location of the procedure | Resolved: the guide stays canonical, so the existing digest continues to bind it; rules and skills cite it | Source: `.ai/principles/architecture.md` P6 and ADR-0052 Decision 1 | Reversible: yes
- A-02 | Reviewer for leaves without a blind challenge | Resolved: one shared reviewer per delivery, because independent RED approval is still mandatory | Source: `MASTER_PRD.md` REQ-Q3 and Decision 7 | Reversible: yes
- A-03 | Number of candidate reviewers | Resolved: one per delivery, separate from all covered leaf reviewers | Source: `MASTER_PRD.md` Decision 7; smallest number that preserves separation | Reversible: yes
- A-04 | Repair limit | Resolved: keep the delivered local and escalated slots; the earlier design allowed the repair specification to refine its default of two | Source: `MASTER_PRD.md` REQ-Q5 and `rules/contract-repair.md:30` | Reversible: yes
- A-05 | Repair for ordinary deliveries | Resolved: unchanged, to keep disabled parity | Source: `MASTER_PRD.md` REQ-T2 | Reversible: yes
- A-06 | Policy source outside delivery | Resolved: the declaration tracked at `HEAD`; it selects advisory work only | Source: `MASTER_PRD.md` standalone feature-branch edge case | Reversible: yes
- A-07 | Advisory storage | Resolved: a private directory in the Git common directory, beside the delivery records | Source: existing pattern in `scripts/delivery_state.py` | Reversible: yes
- A-08 | Telemetry shape | Resolved: a separate synthetic event, because native hooks can own the named step events | Source: `rules/contract-run-log-routing.md` | Reversible: yes
- A-09 | Vitest version | Resolved: support the Vitest 2 report captured from the InvestAI dependency; refuse other shapes | Source: captured report, 2026-12-24 | Reversible: yes
- A-11 | Timing of post-implementation observations | Resolved: after an independent DONE verdict, so rejected code is not observed twice | Source: best practice, smallest number of runs | Reversible: yes
- A-12 | Reuse of advisory evidence | Resolved: adopt only the plan and observe all evidence again in the delivery | Source: `MASTER_PRD.md` REQ-T13; smallest safe choice | Reversible: yes
- A-13 | Failed evidence after DONE | Resolved: stop for the owner instead of extending the repair loop | Source: `rules/contract-repair-loop.md` scope; smallest reversible choice | Reversible: yes
- A-10 | Live short pilot | Resolved: deliver the capability; the live run stays a separate owner action | Source: `.ai/specs/README.md` gate G6 | Reversible: yes

## Decisions

- D-01 | Add thin skills over the existing helpers | Overrides: none | Rationale: owner choice; one implementation of each gate | Follow-up: record an ADR during implementation
- D-02 | Keep methods only inside delivery | Rejected: standalone defect and execution workflows would remain without them
- D-03 | Rebuild the methods from the earlier design | Rejected: it would replace verified behavior without a functional gain
- D-04 | Share one lock and record between advisory work and deliveries | Rejected: advisory work would block, or be blocked by, an unrelated delivery
- D-05 | Do not record a method when the policy is off | Overrides: the unconditional part of `MASTER_PRD.md` REQ-Q1 | Rationale: REQ-T2 forbids method records in that state | Follow-up: amend the earlier design under REQ-34

## Clarifications

### Session 2026-12-24

- Q: Should the missing methodology become thin skills over the current helpers (A), stay inside delivery only (B), or be rebuilt from the design (C)? → A: Option A.

## Open Questions

- Non-blocker: Which InvestAI tasks and budget will the owner choose for the short-method pilot? The answer is needed for the live run, not for this implementation.

## Notes

The work is large but shares one set of contracts. If it must be split, telemetry and the pilot
(REQ-26 to REQ-31) do not depend on the other requirements and can form a second specification.

Implementation hints, not requirements:

- The accepted failure shapes were observed in reports captured on 2026-12-24. Capture them again as
  checked-in fixtures before changing the parser.
- A workable order is evidence shapes; reviewer separation and `reopen`; rules, condition and
  hooks; skills and advisory store; adoption; repair wiring; telemetry; pilot and the end-to-end
  scenario with documentation.
- `testing_methods.handle` and `testing_evidence.handle` use only the lease's read, write, binding
  and directory members. An advisory lease with the same members can reuse them after the
  policy lookup and stage checks move behind a small authority interface.
- `scripts/check-testing-workflows.py` asserts sentences that REQ-12 replaces. Update those
  assertions with the hook citations in the same change.
- New check scripts and changed helper digests need the repository's existing test-unit and
  source-guard registration.

Related: [delivered testing methods](completed/038-testing-method-integration.md),
[bounded repair](https://github.com/AlekseiChirkov/orchestrail/blob/e1ee96c0698a384852a6544babdee0137b6e0fed/.ai/specs/019-local-repair-and-escalation.md),
[pilot result](../../docs/analysis/2026-12-20-testing-method-pilot.md).

## Readiness Checklist

**READY FOR DEVELOPMENT.** Automated readiness is not owner sign-off.

1. PASS. The goal is one paragraph describing the outcome.
2. PASS. Out of Scope names concrete exclusions.
3. PASS. Requirements have stable identifiers and EARS form.
4. PASS. Requirements and acceptance criteria map in both directions.
5. PASS. Acceptance criteria are binary invariants without snapshot patterns.
6. PASS. Non-functional targets name a measure and its verification.
7. PASS. Records, operations, commands and report fields are specified.
8. PASS. Error, empty, boundary, concurrency and resume cases are covered.
9. PASS. Resolved ambiguities are recorded as assumptions or decisions.
10. PASS. The only open question concerns the later live pilot and does not block implementation.
11. PASS. Existing-code claims have checked citations.
12. PASS. Terms are defined and agree with the project vocabulary.
13. PASS. The scope fits eight work groups, at the upper limit; Notes names a split boundary.
14. PASS. Review: 4 rounds, score 99/100, critic: sub-agent, open: none. The last minor finding was
    corrected after the final round.
