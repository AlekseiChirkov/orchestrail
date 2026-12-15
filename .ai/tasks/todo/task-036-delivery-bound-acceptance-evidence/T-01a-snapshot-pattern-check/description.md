## Goal
The instruction lint fails with `<path>:<line>: snapshot pattern in acceptance criterion` or `<path>:<line>: malformed criterion marker` for in-scope specifications, and passes on correctly marked text and on out-of-scope files.

## Context
- Dependencies: none
- Constraints: Pure standard-library Python; reuse `InstructionLint`, fence and comment helpers of `scripts/lint-instructions.py`; scope is `templates/spec.md` and `.ai/specs/[0-9][0-9][0-9]-*.md` with numeric prefix 036 or higher only; completed specifications, lower-numbered specifications and task descriptions are never scanned.
- Reason: One component: a deterministic scanner of criterion items.

Off-limits: Native-mode tasks gain no retroactive binding; no existing specification, task description or archived record is edited; the validator's frozen check inventory (`scripts/validate-contracts.sh`) and the test set definition are unchanged; git-rails hook behaviour and branch and pull-request deletion rules are unchanged; no criterion is executed by the helper (only `git` subprocesses); `.ai/tasks/todo/task-029-*`, `.ai/context/finalization/` and `.claude/` are not touched.

## Scope
- **In scope:** Criterion item extraction (a `- ` or `* ` line, optional `[ ]`/`[x]`, indented continuations, up to the next `##` heading; numbered items and tables ignored), the two snapshot patterns, the marker grammar (`[pinned @ <hex 7-40>]`, `[measured @ <hex 7-40>]`), the requirement that a measured item contains a repository-relative path, scope selection, and the error messages with line numbers.
- **Out of scope:** Changing validator inventory, authoring text or workflow files (other children), scanning task descriptions.
- **Target files:** scripts/lint-instructions.py, scripts/check-lint-instructions.py

## Steps
1. Add a test class to `scripts/check-lint-instructions.py` with fixture repositories: unmarked id range and `exactly <integer>` quantity in an in-scope item, the same text marked, the same text in an out-of-scope file, malformed token, measured marker without a path, empty Acceptance Criteria section, numbered item and table row (not scanned).
2. Run the new tests with the Docker command and observe them fail because the check does not exist (not because of an import or typo).
3. Add the criterion-item extractor and scope selector to `scripts/lint-instructions.py`.
4. Add the snapshot-pattern and marker checks emitting the two exact messages with the item's first line number, and wire them into the lint `main`.
5. Run the new tests green, then run the complete instruction suite and the lint over the real repository (false-positive check) and fix findings that are real defects of the check, never by weakening a frozen test.

## Acceptance Criteria
- Given fixture specifications inside and outside the check scope, when the lint runs, then it fails on an unmarked id range or `exactly <integer>` quantity in an in-scope criterion item, passes the same text when marked, and passes it in an out-of-scope file (AC-06, REQ-07, REQ-08).
- Given a criterion item with a measured marker and no repository-relative path, or any marker not of the form `[pinned @ <token>]` or `[measured @ <token>]` with a 7 to 40 hexadecimal token, when the lint runs, then it fails with the matching message and line (AC-04, REQ-04, REQ-05, REQ-07).
- Given the real repository at delivery, when the lint runs over every in-scope file, then it reports no failure (non-functional low false positives).

## Test Plan
- **Level:** unit and smoke; run `docker run --rm --entrypoint bash -v "/Users/alekseichirkov/Documents/Pet-Projects/orchestrail":/src:ro orchestrail-035-verifier:local -c 'git config --global --add safe.directory "*"; cp -a /src /work && cd /work && python3 scripts/check-lint-instructions.py && python3 scripts/lint-instructions.py'`
- **Scenarios:**
  - Unmarked `U-01-U-19`, `AC-01..AC-10`, `exactly 5` in an in-scope item -> fails with `<path>:<line>: snapshot pattern in acceptance criterion`
  - The same item with `[pinned @ abc1234]` -> passes
  - `[pinned @ ]`, `[measured @ xyz]`, `[pinned @ abc12]` -> fails with `malformed criterion marker`
  - `[measured @ abc1234]` without a path -> fails; with `docs/analysis/record.md` -> passes
  - Same text in a specification numbered 035, in `.ai/specs/completed/` and in a task description -> passes
  - Lint over the real repository -> exit 0
- **Edge cases:** Empty or absent Acceptance Criteria section, fenced code blocks and comments, numbered items, tables, continuation lines, multiple items sharing one line number base, CRLF input.
