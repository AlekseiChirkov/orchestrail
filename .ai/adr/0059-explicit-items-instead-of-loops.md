# ADR-0059: Explicit items instead of shell loops

## Status

Accepted

## Date

2026-12-25

## Related Task

- Task: direct owner request, no task directory
- Related files: `harness/claude/always-on.md`, `harness/codex/always-on.md`,
  `hooks/git_rails.py`, `scripts/validate-contracts.sh`, `tests/git-rails.sh`

## Summary

An agent does not repeat shell commands with loops. It names every item in one command, or runs
one plain command per item.

## Context

The git hook decides before a command runs and sees only its text. In a loop the items are often
known only at run time, so the hook denies git and gh writes there. Agents still wrote such loops
and lost time on denials. The owner also wants to see every changed item in the command itself.

## Decision

- The always-loaded instructions of both harnesses forbid loops, `xargs` and `find -exec` for
  repeating a command, for every program and not only for git.
- Unknown items are listed first and then named.
- Code in files and commands that a workflow prescribes are exempt.
- The hook's advice for an unsupported form says to name every item.
- The contract validator checks that both harness texts keep the rule.

## Alternatives

- **Let the hook expand loops with literal values.** Rejected: it adds parsing and new bypasses,
  and the explicit form is just as short.
- **Let the hook deny every loop.** Rejected: the hook governs git, gh and production commands, and
  read-only loops are harmless.

## Consequences

- Outside git, gh and production commands the rule is textual only.
- The Claude instructions stay within their word limit because repeated sentences were removed. The
  ambiguity section was merged into the role.
