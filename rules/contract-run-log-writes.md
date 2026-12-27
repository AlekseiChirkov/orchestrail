---
description: Preserve validation and correlated event acceptance.
load: on-demand
---

## Validation and writes

Validate the complete argument set before opening files for writing or changing
sequence, timestamps, or active metadata. Unknown flags, missing operands, duplicate
flags, missing required arguments, invalid enums, counts, or unsafe run identifiers
reject the whole invocation. A flag cannot consume the next flag as its operand.
Run identifiers must be exactly eight lowercase hexadecimal characters, checked
before metadata path lookup. Every rejection produces exactly one single-line stderr
warning naming the field/argument and reason code, without the raw value.

Invalid starts create no active run or JSONL file. Invalid steps append nothing and
leave sequence, last accepted timestamp, and metadata unchanged; the next accepted
step uses the next consecutive sequence and measures from the last accepted event.
A `leaf-quality` measurement advances only the sequence. It carries no duration,
project path, task path or hook metadata and preserves the work clock.
Use the `hook.identity_pattern` syntax for its subtask ID and the exact decimal
count rules for rework, reviewer starts and instruction words.
Invalid ends do not append, rewrite a digest, or remove active metadata; a later
valid close remains possible. Successful close removes active metadata only after
persisting the closing JSONL line; a digest failure warns without undoing that close.

All helper paths exit zero. Failed operations emit no success-shaped stdout.
`run-start` prints its run ID only after start persistence and usable metadata;
successful legacy `step` and `run-end` print nothing. Correlated steps use the
receipt contract below. Filesystem failures warn once and
remain non-blocking; transactional rollback of partial operating-system writes is
not required. Existing `path` and `active` behavior remains available.
