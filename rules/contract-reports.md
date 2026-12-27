---
description: Render atomic reports with complete deltas and verified evidence
load: on-demand
---

# Atomic report contract

## RED report

Report fields — RED: Boundary | Task | Outcome | Mode | Test level | Acceptance criteria | Tests | Command | Expected | Observed | Test commit | Findings | Blockers | Decisions needed | Evidence | Next

Mode: `ordinary`, `characterize` or `n-a`. Tests names files and test identities or the
`tdd: red digest` location. Expected/Observed names failure classes and observations per
group. For characterization use `pins pass on unchanged code` / `<N> passing`.
For `n-a`, render these explicit field values:
- `Mode: n-a`
- `Expected: not applicable — <justification location>`
- `Observed: not applicable — <justification location>`
- `Test commit: not applicable — <justification location>`

For pre-TDD tasks, use `not applicable — pre-TDD task` in Mode and test fields.
Never invent RED or a test commit for either exemption.
Test commit: SHA, `pending — created by the orchestrator`, or `not applicable — <reason>`.

## GREEN report

Report fields — GREEN: Boundary | Task | Outcome | Changes | Frozen tests | Acceptance criteria | Checks | Uncovered criteria | Findings | Blockers | Decisions needed | Evidence | Next

Changes lists every changed path and current SHA-256, plus revision when Git is permitted;
otherwise `unknown — this role does not run git`. Frozen tests: `intact` or `amended`,
with every amendment record location.

## Check report

Report fields — Check: Boundary | Task | Outcome | Scope | Inputs | Acceptance criteria | Checks | Verified obligations | Unverified obligations | Findings | Verdict | Blockers | Decisions needed | Evidence | Next

Inputs names the description and diff range or provider. Verdict: `DONE` or `NEEDS WORK`.
Include every critical and important finding.

## Completion report

Report fields — Completion: Boundary | Task | Outcome | Last verified revision | Completed obligations | Remaining limitations | Branch | Pull request | Findings | Blockers | Decisions needed | Evidence | Next

Branch/Pull request uses the block's `branch:`/`pr:` values or `none`.

## Consuming reports

Report values: none | unknown — <reason> | not applicable — <reason>
Never elide in a report: deltas, branch instructions, errors, acceptance evidence.
Delta block: a fenced code block with info string delta, complete and unabridged; reject one that is unterminated, has a line that is only ... or …, or contains [truncated] or [omitted].
Evidence reference: EVIDENCE <path> | <scope> | sha256:<64 lowercase hex> | format:<name>@<version>
Evidence formats: text@1
Unverified evidence: a reference that fails verification is unavailable evidence, never a pass; reload the original or re-run the check.
Verify with: bash "$ORCHESTRAIL_HOME/scripts/measure-context.sh" evidence verify "<reference line>" --work <WORK_DIR> --task <task directory>
Unavailable verifier: if the command cannot run or exits with any status other than 0, the evidence is unavailable.

Render every field in canonical order as `<Field>: <value>`; use indented `- ` list items.
List fields: Acceptance criteria | Tests | Findings | Blockers | Decisions needed | Evidence
Put list entries on indented lines, never on the field line. Start Tests items with a
plain `WORK_DIR`-relative path followed by a space.
Never limit length or item count. Set Boundary to the form name. Precede the form with
the step-complete line; follow it with deltas; keep any run-log marker last, outside fences.
Reference specification, plan, state and logs by path instead of restating them.
Keep branch instructions, errors and acceptance evidence verbatim or as verified references.
Keep existing state writes, digest display, batch behavior and status gates unchanged.

Every shared-file delta in a report with a `Boundary:` field must use a complete `delta`
fence, including plan and composite updates returned through Completion. GREEN returns
no shared-file delta. The consumer rejects invalid blocks before applying changes and
verifies evidence before using it as acceptance proof. Outside orchestration, the user
consumes the report; there is no automated rejection step.

Evidence paths are `work:<relative path>` or `task:<relative path>`; use the worker's
WORK_DIR and parent task directory as bases. Use POSIX paths without `|`, `..` components
or leading `/`; never reference run-log files. Scope is `file` or an unambiguous heading
path without ` | `. Hash exact scope bytes; `text@1` requires strict UTF-8 without NUL.
