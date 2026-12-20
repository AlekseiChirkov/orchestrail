---
description: Check sequential dependencies, repository routes and explicit file ordering
load: on-demand
---

## Sequential plan order

Express each named shared-file or interface ordering constraint as a `Depends On` edge.
Use only explicit `## Subtasks` paths for integration owners, consumers reaching
their producer and pairs of Discovery leaves sharing an explicit file in one
repository (require a path either way). Listed composite integration order alone
creates no sibling edge. Execution Strategy describes policies and displays
cross-repository edges without adding prerequisites.

Locate `ID` and `Depends On` by header name. Require unique valid IDs. Allow
blank, `—`, `-` or comma-separated distinct prerequisite IDs. Resolve every
reference including Coverage, Interfaces and children. Read composite membership
from `[composite]` progress blocks and their `children:` lines. Every child
must be a leaf belonging to one parent. Require consistency with `Type`
when present (leaf or composite). Without a composite block default to leaf.

For cycle checks alone, temporarily make each composite depend on every child
because integration requires their validation. Reject each cyclic strongly
connected component including self-edges. Never store these extra edges.

### Compare files

Resolve a single `working_dir:` in description Context from the description's
directory to an existing directory. Reject empty, duplicate or invalid fields.
Without `## Repositories` default an absent field to the project root containing
the nearest `.ai`. With that section require one row `Repo` uniquely declared
and a required field resolving to the same directory as `<project-root>/<Repo>`.
Report unresolved routes and skip their comparisons.

Read the first Scope line matching `^\s*-?\s*(\*\*)?Target files:(\*\*)?\s*(.*)$`.
Split the list on commas and both sides of `old -> new`. Trim whitespace
and surrounding backticks. Skip empty values, `—`, `-`, `none`, absolute
paths, globs (`*?[]{}`), parent segments, backslashes, trailing slashes and
existing directories. Remove repeated separators and dot segments. Compare
remaining exact relative paths case-sensitively even alongside imprecise entries.

### Integration fixes

A new-contract plan contains any of `## Coverage`, `## Interfaces`,
`### Boundary Alternatives` or `economics:`. For such plans identify D8 siblings
by exactly one `- Integration fix for: <composite ID>` in description Context
matching the recorded parent. Inspect ordinary IDs regardless of directory slug.
Reject malformed, duplicate or mismatched declarations without granting exemptions.

Keep these fixes and `-fix-<slug>` IDs in topology checks and overhead reports.
Exempt fixes from Discovery resource and file comparisons. Require tags and
coverage or interface checks for fixes only where explicitly named. Read
suffix-fix descriptions only when named.
