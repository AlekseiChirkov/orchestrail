# ADR-0061: Read commit entries with summaries in checkpoint records

## Status

Accepted

## Date

2026-12-25

## Related Task

- Task: direct owner request, no task directory
- Related files: `scripts/controller-step.py`, `scripts/check-controller-step.py`,
  `scripts/check-capture-output.py`, `scripts/composite_stack.py`, `scripts/repair-episode.py`

## Summary

The checkpoint helper reads the revision from each `commits:` entry, with or without a summary.
It checks a message before publication and can resume messages that earlier releases saved with
the summary text in `expected_parent`.

## Context

`contract-state-progress` records an entry as `<sha> <type>: <summary>`. The helper split the
field at every comma and used the last piece as the parent revision. After a valid RED and GREEN,
`compose` published a message that `render` refused with `journal-record-invalid`. The message is
immutable, so `reconcile` could only report `invalid` and stop.

## Decision

- `commit_revisions` is the only reader of the field in the helper. It accepts SHA-1 and SHA-256
  revisions, alone or with a summary that can hold commas. `none` and an empty field mean no
  commits.
- An entry without a full revision stays visible. `compose` refuses it with `block-invalid`.
- `compose` validates its result with the same check that reads saved messages.
- A saved message can hold a legacy parent text: a revision with its summary, or the end of a
  summary that holds commas. The first form names its revision. The second is accepted only when
  the subject of the recorded `head_revision` reproduces that text.
- Legacy files, their digests and repeated `compose` output keep their exact bytes. The commit
  check still binds the parent, the paths and the blob digests.

- The stack resolver and the repair helper also keep a summary with commas inside its entry.
  Each script stays independent and keeps its own support for abbreviated legacy entries.

## Alternatives

- **Write bare revisions only.** Rejected: existing state files already hold summaries.
- **Rewrite saved messages.** Rejected: journal records are immutable evidence.
- **Read the parent of a legacy message from current state.** Rejected: state can change after
  composition, so it does not prove which parent the message meant.

## Consequences

- Stopped runs with a legacy message resume through `reconcile` without a new attempt.
- A summary that holds a comma followed by a full revision is read as two entries. A wrong parent
  is then refused at the receipt.
- A legacy message whose text cannot be proved stays invalid.
