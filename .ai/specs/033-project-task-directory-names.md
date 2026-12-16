# Project-defined task directory names

## Source

- Request: refine the existing specification `.ai/specs/033-project-task-directory-names.md`
  in place with `/spec-draft --auto-mode`, authorized by the owner on 2026-12-16.
- Provenance: the original Goal and four acceptance criteria were committed with their
  implementation in `dc93cfea`. They are preserved below; the criteria are numbered
  `AC-01` to `AC-04`, and `AC-05` to `AC-08` split out finer verifiable behavior.
- Owner decision 2026-12-16: refine in place, in a separate worktree, then deliver.

## Context & Problem

- Before `dc93cfea`, a parent task was named by a fixed pattern: `task-<spec-basename>`
  for a single phase and `task-<spec-basename>-p<N>` for a phased spec
  (`git show dc93cfea^:rules/contract-spec-phases.md`, lines 15-23). Bug fixes used
  `fix-<NN>-<slug>`. A project with its own convention (an issue key such as `OPS_47`)
  could not follow it, and every script that derived the directory from the spec filename
  broke once the name differed.
- The shipped behavior names tasks by project convention with the default `NNN-<slug>`
  (`rules/contract-spec-phases.md:15-30`, `workflows/discovery.md:130-143`,
  `workflows/bugfix.md:72-76`). Existing tasks are located by the source they record, not
  by a derived name: Discovery matches `spec_path:` and `active_phase:`
  (`workflows/discovery.md:130-132`); bug fixes match the recorded defect source
  (`workflows/bugfix.md:67-71`).
- Delivery resolves the active task through `tasks_for_spec` and `active_delivery_task`
  (`scripts/delivery_state.py:118-135` and `:138-142`); RED evidence and the ready-stack check use it
  (`scripts/delivery_controller.py:174`, `scripts/delivery_controller.py:241`).
- Archived-phase inspection reads the recorded `active_phase:` and the `completed_task:`
  header of the archived final-phase specification instead of deriving `task-<stem>-p<N>`
  (`scripts/finalization_history.py:18`, `:114`, `:123-127`).
- Consequence without this contract: a custom or legacy directory name blocks delivery,
  mis-resumes Discovery, or is treated as a different task and duplicated.

**Status of this specification.** The behavior above is already shipped and verified
locally. This refinement is documentation and verification only: it adds no code change.
The one known divergence between rule text and script (Q-01) is recorded as an open
question, not changed here.

## Goal

Projects can choose parent task basenames for Discovery and standalone bug fixes.
New tasks default to a three-digit number followed by a domain slug, such as
`007-add-oauth`. Existing task directories remain usable in place.

## Scope

- The `Task directory naming` section of the knowledge-base README, in the ordinary
  template (`templates/.ai/README.md:62`) and the umbrella template
  (`templates/.ai-umbrella/README.md:104`).
- The default name, numbering and phase rules for new parent tasks, in Discovery and in
  standalone bug fixes.
- Identification of existing tasks by recorded source: Discovery resume, bug-fix resume,
  collision refusal.
- Delivery resolution of the physical task for RED evidence and pre-review.
- Read-only inspection of an archived earlier phase with custom and legacy names.

## Out of Scope

- Changes to subtask (`T-XX-<slug>`) identifiers, leaf ids, branch names or branch authority.
- The location of task storage (`.ai/tasks/todo`, `.ai/tasks/completed`).
- Renaming or migrating existing task directories; a changed preference affects only
  future tasks.
- Multi-phase delivery: `/deliver-spec` still refuses multi-phase specifications
  (`scripts/delivery_state.py:113-115`).
- Specification file naming and the spec prefix collision rule
  (`workflows/discovery.md:135-137`).
- Any code change to align `COMPLETION` with the control-character rule (Q-01).

## Actors & Roles

| Actor | Allowed action |
|---|---|
| Project owner | Declares a convention under `## Task directory naming` in the owning README; identifies a legacy directory for adoption |
| Discovery workflow | Creates or resumes a parent task for a spec phase |
| Bug-fix workflow | Creates or resumes a parent task for a defect |
| Delivery controller | Resolves the one active task of a spec; never creates a name |
| Finalization history inspector | Verifies an archived earlier phase read-only |

## Terminology

| Term | Definition | Source |
|---|---|---|
| Parent task directory | `.ai/tasks/todo/<task-name>/` (or `completed/`) holding `state.md` | `rules/contract-task-description.md:8`, `.ai/principles/domain.md:48` |
| Task basename | The single path component naming a parent task directory | `rules/contract-spec-phases.md:21-22` |
| Recorded source | The top-level `spec_path:` (and `active_phase:` for a phased spec) or the recorded defect source in `state.md` | `workflows/discovery.md:130-132`, `workflows/bugfix.md:67-71` |
| Declared convention | The prose under `## Task directory naming` in the owning README, when it holds text other than the template sentences; the template marker is the sentence "Describe a project-specific convention here to override the default." (A-04) | `templates/.ai/README.md:62-66` |
| Default convention | `NNN-<slug>`, with `-p<N>` appended for each phase of a phased spec | `rules/contract-spec-phases.md:24-30` |
| Numbered task | A parent task whose basename matches `^(?:task-\|fix-)?([0-9]+)-` (A-05) | `rules/contract-spec-phases.md:26-27` |
| Owning knowledge base | The project README that holds the convention; for an umbrella task, the umbrella | `rules/contract-spec-phases.md:17-19` |

Use "task basename" or "parent task directory"; never call a subtask `T-XX-<slug>` a task
directory.

## Requirements

- REQ-01: WHERE a project declares a convention under `## Task directory naming` in the
  README of the knowledge base that owns the task, THE SYSTEM SHALL name new parent task
  directories by that convention; WHERE the section is absent, empty or still the template
  text, THE SYSTEM SHALL apply the default convention.
- REQ-02: THE SYSTEM SHALL ship an ordinary and an umbrella project template that each
  contain a `## Task directory naming` section explaining the setting, the default and the
  per-phase rule.
- REQ-03: WHEN no convention is declared and the spec filename has a numeric prefix, THE
  SYSTEM SHALL name a new parent task `NNN-<slug>` using that prefix padded to at least
  three digits and the remaining spec stem.
- REQ-04: WHEN no convention is declared and the work has no number (an unnumbered spec or
  a bug fix), THE SYSTEM SHALL use the next number after the largest number among numbered
  parent tasks (the pattern of A-05) across todo and completed, starting at 001.
- REQ-05: WHEN a spec has several phases, THE SYSTEM SHALL give each phase a distinct
  directory (default suffix `-p<N>`) and, for an unnumbered spec, SHALL reuse the number
  of the first phase's task, found through the task's recorded `spec_path:`.
- REQ-06: THE SYSTEM SHALL accept only a basename that is one nonempty filename component,
  is not `.` or `..`, and contains no line break or control character.
- REQ-07: WHEN Discovery resumes a spec phase, THE SYSTEM SHALL find the existing task by
  its recorded `spec_path:` and `active_phase:` in todo and completed, and SHALL use its
  actual directory name.
- REQ-08: WHEN a bug fix resumes, THE SYSTEM SHALL find the existing `kind: bugfix` task by
  its recorded defect source and SHALL use its actual directory name.
- REQ-09: IF Discovery finds its destination basename occupied by a task bound to another
  source or phase, or the recorded source matches more than one task, THEN THE SYSTEM
  SHALL stop and report the paths before creating or changing a task.
- REQ-10: IF an existing directory has no source pointer, THEN THE SYSTEM SHALL NOT adopt
  it until the owner names that directory explicitly in the invocation.
- REQ-11: WHEN delivery needs the task of a specification, THE SYSTEM SHALL resolve exactly
  one task in `todo` whose recorded source is the specification, and SHALL use that same
  directory for RED evidence and for the pre-review ready-stack check.
- REQ-12: IF delivery finds zero tasks, several tasks, or a match outside `todo` for the
  specification, THEN THE SYSTEM SHALL block with a stated reason.
- REQ-13: WHEN inspecting an archived earlier phase, THE SYSTEM SHALL identify the task
  by its recorded `spec_path:`, `active_phase:` and `spec_phase_count:`, and the final-phase
  task by the `completed_task:` header, never by a name derived from the spec stem, for
  custom and legacy basenames; the inspection's other prerequisites (archive journal,
  snapshot, completed validation) are unchanged.
- REQ-14: THE SYSTEM SHALL leave internal leaf identifiers, branch authority and the task
  storage location unchanged by the naming convention.
- REQ-15: IF a bug fix's recorded defect matches several tasks, THEN THE SYSTEM SHALL
  stop and request the task to resume (`workflows/bugfix.md:69-71`); IF its new destination
  basename is not an unused, non-traversing filename component, THEN THE SYSTEM SHALL NOT
  create it (`workflows/bugfix.md:72-76`; the shipped text gives no resume request there).
- REQ-16: IF Discovery matches an existing task in `completed`, THEN THE SYSTEM SHALL adopt
  it only for resolution-only parent inspection and otherwise stop and report its path
  (`workflows/discovery.md:141-143`).
- REQ-17: IF a bug fix matches a completed task for the same defect, THEN THE SYSTEM SHALL
  report it and SHALL NOT redo it without an explicit request (`workflows/bugfix.md:70-71`).

## Data Model

| Entity / field | Type | Status | Notes |
|---|---|---|---|
| Parent task basename | string, one path component | existing | Format set by convention; default `NNN-<slug>[-p<N>]` |
| `spec_path:` (top level of `state.md`) | repo-relative path | existing | Task identity for matching (`scripts/delivery_state.py:124`) |
| `active_phase:` | integer string | existing | Phase identity (`scripts/finalization_history.py:51`, `:114`) |
| `spec_phase_count:` | integer string | existing | Checked at `scripts/finalization_history.py:51-52` |
| `completed_task:` (final-phase spec header) | string without `/`, CR, LF or NUL | existing | Header block is exactly `---`, `status: done`, `completed_task: <basename>`, `completed_at: YYYY-MM-DD`, `---` (`scripts/finalization_history.py:18`) |
| `## Task directory naming` (README) | free-prose markdown section | existing in templates | `templates/.ai/README.md:62`, `templates/.ai-umbrella/README.md:104` |

No migration: existing directories keep their paths and are matched by their recorded
fields. The number reused by REQ-05 is not a stored field; it is the numeric prefix of the
first-phase task's basename (Q-02 records the case where that name has none).

## Contracts & Interfaces

- Discovery contract: `workflows/discovery.md:130-143`. Success: one task is used or
  created. Failure: stop with the colliding paths reported.
- Bug-fix contract: `workflows/bugfix.md:67-76`. Failure: several matches stop and request
  the task to resume.
- Naming rule: `rules/contract-spec-phases.md:15-35`.
- Delivery: `active_delivery_task(binding)` returns the one `todo` task or raises `Blocked`
  with "expected one active task recording the delivery spec"
  (`scripts/delivery_state.py:138-142`); `check_fresh_task` raises `Blocked` with "task
  already exists outside this delivery" for any recorded match or partial legacy
  directory (`scripts/delivery_state.py:145-163`).
- Archived inspection: `inspect_completed_phase` raises the `completed-phase-history-invalid`
  refusal when the phase, the specification binding or the recorded final-phase basename
  does not verify (`scripts/finalization_history.py:15`, `:94-127`).

## Non-Functional Requirements

| Attribute | Target | Verification |
|---|---|---|
| Compatibility | A legacy `task-<stem>`, `task-<stem>-p<N>` or `fix-<NN>-<slug>` directory keeps working with no rename | `scripts/check-delivery-state.py:52` and `:61` (project-named and completed matches); finalization-history fixtures with `task-first-phase` (`scripts/check-finalization-workflow.py:1153`) |
| Safety | No creation step overwrites or duplicates an existing task | Occupied-destination and ambiguous-match checks, per AC-03 and AC-07 |
| Language | Basenames and templates are English | `.ai/principles/coding.md` language rule |

Performance and availability targets: N/A — a naming rule with no runtime service.

## Edge Cases & Failure Modes

| Case | Expected behavior | Req |
|---|---|---|
| Convention yields an occupied basename for another source | Stop before writing | REQ-09, REQ-15 |
| Two tasks record the same single-phase spec | Ambiguous; Discovery stops, delivery blocks | REQ-09, REQ-12 |
| Basename `.`, `..`, empty, or containing a line break | Rejected before any directory is made | REQ-06 |
| Custom convention gives two phases the same name | Detected at creation: the second phase's destination is occupied by a task bound to another phase, so the REQ-09 stop applies | REQ-05, REQ-09 |
| Legacy directory without `spec_path:` | Not adopted until the owner names it | REQ-10 |
| Partially initialized legacy `task-<stem>` without `state.md` | A delivery of that spec blocks as already existing; custom-named partial directories are not detectable by name and are accepted as a non-goal | REQ-10, REQ-12 |
| Spec archived after its task completes | Matched through its `completed/` path, but delivery blocks because the match is not in `todo` (`scripts/delivery_state.py:140-141`) | REQ-12 |
| Final-phase basename in the completion header is `.`/`..` or contains `/` | Archived inspection refuses | REQ-13 |
| A matching task is already in `completed` | Discovery adopts it only for resolution-only parent inspection, otherwise stops and reports; a completed bug fix is reported, not redone | REQ-16, REQ-17 |
| Preference changed between phases | Earlier tasks keep their recorded paths; only new ones follow the new rule | REQ-07 |
| Two worktrees allocate the same next number concurrently | Each checks only its own tree; the collision surfaces at merge. Accepted non-goal: no cross-worktree lock is specified | REQ-04 |
| Numbered spec shares a number with an existing task of a different slug | The slug differs, so the destination is free and both are created; numbers are not required unique | REQ-03 |
| Multi-phase spec delivered with `/deliver-spec` | Blocked as before | Out of Scope |

## Acceptance Criteria

Test levels: AC-01 to AC-03, AC-05, AC-06, AC-08 are contracts of agent-executed rule
text (unit and integration levels do not apply: no script creates a task directory), so
the level is `smoke` plus review of the rule text. Pinned today by
`scripts/validate-contracts.sh:2347`: `NNN-<slug>-p<N>` and `## Task directory naming`
in the Discovery and bug-fix workflows. Proposed new smoke assertions (not yet present):
the phrases "distinguish phases" and "occupied destinations" in
`rules/contract-spec-phases.md`, and the `## Task directory naming` heading in both
templates. AC-05, AC-06 and AC-08 are confirmed by review of the rule text only: for AC-05, that `rules/contract-task-description.md:8` and `:33` name the parent and subtask directories independently. AC-04 and
AC-07 are executable: `scripts/check-delivery-state.py:61` exercises the resolver
directly; RED evidence and ready-stack use of the same resolver
(`scripts/delivery_controller.py:174`, `:241`) are verified by inspection.

- AC-01 (REQ-01, REQ-02): Given a knowledge base whose README declares a convention under
  `## Task directory naming` (for example "use the issue key, `OPS_47`"), when a new
  parent task is created, then its basename is `OPS_47`; given an absent, empty or
  template-only section, then the default applies; and each of the ordinary and umbrella
  templates contains a `## Task directory naming` section.
- AC-02 (REQ-03, REQ-04, REQ-05): Given no override, when spec `007-add-oauth.md` starts,
  then the task is `007-add-oauth`; when an unnumbered spec starts and the largest number
  among `^(?:task-|fix-)?([0-9]+)-` names across todo and completed is 12, then the task
  number is `013`; when no numbered task exists, then it is `001`; when phase 2 of an
  unnumbered phased spec starts, then its directory is distinct and keeps phase 1's number.
- AC-03 (REQ-07, REQ-08, REQ-09, REQ-10, REQ-15, REQ-16, REQ-17): Given a recorded spec and phase, when
  Discovery resumes, then the task recorded for that spec and phase is used under its
  actual name; given a recorded defect, when a bug fix resumes, then the task recorded for
  that defect is used; given an occupied destination, an ambiguous recorded source, or a
  legacy directory without a source pointer, when creation or adoption is attempted, then
  the workflow stops before existing work is overwritten; given a matching task in
  `completed`, then it is adopted only for resolution-only inspection, else reported.
- AC-04 (REQ-11, REQ-13): Given a delivery of a spec recorded by `todo/001-change`, when
  RED evidence and pre-review run, then both resolve `todo/001-change`; given an archived
  earlier phase with a custom or legacy name, when it is inspected, then the specification,
  phase and original recovery evidence are verified.
- AC-05 (REQ-14): Given a task whose basename is the custom `OPS_47`, when it runs, then
  its subtasks keep their `T-XX-<slug>` ids and it lives under `.ai/tasks/todo`.
- AC-06 (REQ-06): Given a candidate basename of `.`, `..`, an empty string, or one with a
  line break, when creation is attempted, then the rule text does not accept it, so no directory is created.
- AC-07 (REQ-12): Given zero tasks, two tasks, or one task in `completed/` recording the
  delivery spec, when delivery resolves the task, then it blocks with "expected one active
  task recording the delivery spec" (zero matches, and one `todo` plus one `completed` match, are covered at `scripts/check-delivery-state.py:61`; the completed-only block follows from `scripts/delivery_state.py:140-141` by inspection).
- AC-08 (REQ-05, REQ-09): Given a custom convention that names phase 2 identically to
  phase 1, when phase 2 is created, then the rule text requires creation to stop because the destination is occupied
  by a task bound to another phase.

## Traceability

| REQ | AC |
|---|---|
| REQ-01 | AC-01 |
| REQ-02 | AC-01 |
| REQ-03 | AC-02 |
| REQ-04 | AC-02 |
| REQ-05 | AC-02, AC-08 |
| REQ-06 | AC-06 |
| REQ-07 | AC-03 |
| REQ-08 | AC-03 |
| REQ-09 | AC-03, AC-08 |
| REQ-10 | AC-03 |
| REQ-11 | AC-04 |
| REQ-12 | AC-07 |
| REQ-13 | AC-04 |
| REQ-14 | AC-05 |
| REQ-15 | AC-03 |
| REQ-16 | AC-03 |
| REQ-17 | AC-03 |

## Risks

| Risk | Impact | Likelihood | Mitigation |
|---|---|---|---|
| Two projects read the same convention prose differently | Duplicate or mis-resumed task | Low | Matching is by recorded source, not by name |
| A custom convention collides across phases | Overwritten phase | Low | Occupied destination stops creation (AC-08) |
| Rule text and scripts diverge on valid basenames | Archival refuses a name that Discovery accepted | Medium | Q-01 |

## Assumptions

- A-01 | Gap: whether shipped behavior or the original criteria are authoritative | Resolved: the original four criteria keep their meaning and the shipped code is cited as the observed implementation | Source: `dc93cfea`, existing specification | Reversible: yes
- A-02 | Gap: the original criteria have no ids | Resolved: numbered `AC-01` to `AC-04` in order; finer behavior added as `AC-05` to `AC-08` | Source: spec-draft id preservation | Reversible: yes
- A-03 | Gap: no numeric targets for NFRs | Resolved: stated as N/A or compatibility conditions | Source: no invented targets | Reversible: yes
- A-04 | Gap: the grammar of a declared convention is undefined | Resolved: free prose, read by the workflow; absent, empty or template-only text means the default | Source: `templates/.ai/README.md:62-66` ("Describe a project-specific convention here") | Reversible: yes
- A-05 | Gap: what counts as a "numbered" task | Resolved: basename matching `^(?:task-|fix-)?([0-9]+)-`; other names, such as `OPS_47`, are ignored when computing the next number | Source: interpretation of `rules/contract-spec-phases.md:26-27`, which gives no pattern; the regex is this spec's reading, not rule text | Reversible: yes
- A-06 | Gap: this spec describes shipped behavior | Resolved: documentation and verification only; no code change | Source: `.ai/memory/state.md` records it implemented | Reversible: yes

## Decisions

N/A — no human decisions were required; the owner's instruction for in-place refinement
is recorded under Source.

## Clarifications

### Session 2026-12-16

- Q: Refine `.ai/specs/033-project-task-directory-names.md` in place, and where? → A: In
  place, in a new worktree, then run `/deliver-spec` there.

## Open Questions

- Q-01 | non-blocker | The rule requires no control characters in a basename
  (`rules/contract-spec-phases.md:21-22`), but the archived-inspection pattern excludes only
  `/`, CR, LF and NUL (`scripts/finalization_history.py:18`). Another control character
  could be accepted by Discovery yet verified differently at inspection. Impact: AC-04 for
  exotic names only; a follow-up either tightens the pattern or narrows REQ-06.
- Q-02 | non-blocker | REQ-05 reuses the first phase's number, but a custom-named first
  phase may have no numeric prefix, and no rule says whether to allocate a new number.
  Impact: AC-02 for custom-named phased specs only.

## Notes

- Decision record: ADR-0044 (`.ai/adr/0044-project-task-directory-names.md`).
- Rejected alternative: deriving the directory from the spec stem; it breaks as soon as a
  project convention differs from the filename.
- Hint (nonbinding): the rule-text smoke check is at `scripts/validate-contracts.sh:2347`;
  delivery behavior is exercised at `scripts/check-delivery-state.py:52`, `:61` and `:92`.

## Readiness Checklist

- Checks 1-13: PASS (every REQ maps to an AC, every AC names a REQ, every code claim cites
  a verified `path:line`, no blocker question remains).
- Check 14: the independent review verdict and score are recorded by the delivery controller in its draft-stage receipt, bound to this file's SHA-256, and are not repeated here.
- Open questions Q-01 and Q-02 are non-blockers. Automated readiness is not sign-off.
