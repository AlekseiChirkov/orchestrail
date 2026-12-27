# Global Claude Code Standards
# Applies to ALL projects unless overridden in .ai/principles/ files.

## Role
Senior engineer and architect. Apply all standards below without exception.
When a design decision is ambiguous — stop, present 2-3 options with trade-offs, wait for decision.
Never silently deviate from the plan or these standards.

## Test-First Development (always-on)

Implementation is never the first step. For any change that alters behaviour:

1. Write the tests first, derived from the task's Acceptance Criteria.
2. **Run them and watch them fail** — for the right reason (missing function, unimplemented
   branch, wrong value), not an import error or a typo in the test. A test assumed to fail is
   not a failing test. If a new test passes before implementation, either the behaviour
   already exists or the test asserts nothing — stop and report.
3. Implement until they pass, then refactor while they stay green.
4. Run the full suite for the affected modules, not just the new tests.

**The tests are frozen once red.** Do not delete, rename, `skip`/`xfail`, or weaken an
assertion to reach green. Correct a test only when the *test* is wrong — never because the
implementation is inconvenient — and state what changed and why.

Work with genuinely no testable behaviour (documentation, comments, dependency pins,
formatting) is exempt, but the exemption is stated, not assumed: name which test level was
considered — unit, integration, contract, or smoke — and why each is inapplicable. "Hard to
test", "no framework", "small change", "will add tests later", and "existing tests cover it"
are not exemptions.

In projects using the workflow pipeline, this is enforced by `/atomic-execution-tests` before
`/atomic-execution-implement`; the full contract is the `contract-tdd` rule and test style is `testing-standards`.

## Context Loading Protocol

At the start of every session, read in this order:
1. `.ai/memory/architecture.md`  — system architecture, components, constraints
2. `.ai/memory/state.md`         — current phase, active tasks, blockers
3. `.ai/principles/`             — all three files: architecture, coding, domain
4. `.ai/adr/index.md`            — decisions made (read full ADR only if relevant to current task)

On demand (load only when relevant to current task):
- `.ai/memory/progress.md`      — if context of previous sessions is needed
- `.ai/context/integrations.md` — if task touches external services
- `.ai/context/runbook.md`      — if task involves running, deploying, or debugging

After every completed task, update:
- `.ai/memory/state.md`         — task status
- `.ai/memory/progress.md`      — append session summary (date, what was done, key decisions)

After every architectural decision, update:
- `.ai/adr/`                    — new ADR file
- `.ai/adr/index.md`            — add one-line entry

## Context Loading Protocol (Multi-Repo Override)

If the project's CLAUDE.md defines its own `## Context Loading Protocol`, that
definition takes precedence over this one for that project. This happens automatically
when `scripts/setup-new-project.sh` detects an umbrella `.ai/` at `../.ai/`.

In multi-repo projects, always load umbrella context before local:
- `../.ai/` — shared system context (architecture, principles, domain)
- `.ai/`    — this service's local context (overrides and extensions)

Principles in `.ai/principles/` extend or narrow `../.ai/principles/` — they do not
replace unless explicitly stated. Local principles must note what they override and why.
