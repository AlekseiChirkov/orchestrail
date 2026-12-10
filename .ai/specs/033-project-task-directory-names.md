# Project-defined task directory names

## Goal

Projects can choose parent task basenames for Discovery and standalone bug fixes.
New tasks default to a three-digit number followed by a domain slug, such as
`007-add-oauth`. Existing task directories remain usable in place.

## Acceptance Criteria

- The knowledge base that owns the task can specify its convention in the
  `Task directory naming` section of its README. Ordinary and umbrella project
  templates explain the setting.
- Without an override, a numbered spec supplies the number. Unnumbered work
  takes the next number across pending and completed tasks. A phased spec uses
  distinct directories and retains its assigned number across phases.
- Discovery resumes by the recorded specification and phase. Bug fixes resume
  by the recorded defect. An occupied destination or ambiguous recorded source
  stops creation before existing work can be overwritten.
- Delivery resolves the same physical task for RED evidence and pre-review.
  Archived phase inspection verifies the specification, phase and original
  recovery evidence with custom and legacy names.
- The public directory convention does not change internal leaf identifiers,
  branch authority, or the location of task storage.
