# ADR-0057: Decisions for Task unknown — Optional task numbers in Git metadata

## Status

Accepted

## Date

2026-12-24

## Related Task

- Task: Direct owner request
- Related files: rules/contract-git-branches.md, rules/contract-git-commits.md, rules/contract-git-publication.md, hooks/git_rails.py

## Summary

The owner lifted the restriction on using task numbers in Git metadata. Descriptive branch names and change summaries remain usable without numbers.

## Supersedes

[ADR-0005](0005-task-unknown-pipeline-invisible-in-repository.md), Decision 3, only for task, subtask and specification numbers in Git metadata. The stacking, TDD, product content and attribution decisions remain in effect.

## Context

The earlier rule excluded task numbers from branches, commit messages and pull requests. The Git hook also denied subtask numbers in otherwise valid messages.

## Decisions

### Decision 1: Allow optional numbers across Git metadata

**What was decided:**
Allow numbers in branch names, commit scopes, subjects and bodies, and pull request titles and descriptions. Keep branch references explicit in stacked reviews.

**Why:**
The owner requested the ability to identify work by number. A descriptive summary keeps the change understandable independently.

**Alternatives:**
Requiring a number would prevent existing unnumbered workflows.

**Consequences:**
The hook accepts task references. It continues to reject decision identifiers and co-author trailers. Internal paths, tool attribution and product-content restrictions remain in force.

**Related files:**
- harness/claude/always-on.md
- harness/codex/always-on.md
- templates/AGENTS.md
- workflows/spec-run.md

## Questions and Answers

No separate questions were needed.

## Rejected Options

Keeping the restriction in the hook would contradict the public rules.

## Implications for Future Work

Use the recorded branch and stack order for integration regardless of the optional number.

## Verification

Six focused assertions reproduced the old refusal. Nine focused checks passed after the change. Independent review confirmed the sixteen validator label replacements and the Git message pattern test replacement. The pinned policy amendment reconstructs the earlier validator exactly for historical comparison.

## References

- tests/git-rails.sh
- scripts/validate-contracts.sh
- tests/fixtures/validator-runtime/git-metadata-amendment.json
