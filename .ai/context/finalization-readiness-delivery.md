# Finalization readiness

[Requirements](../specs/completed/028-finalization-readiness.md)

## Source and scope

The owner requested support for closing the integrated InvestAI pull request #19 and
a pre-review check for future deliveries. The original requirements are in the linked
specification. The [decision record](../adr/0031-finalization-readiness.md)
explains the shared format, delivery head binding and independent integration stage.

## RED

- Source before the fix was `0128f5fc250c42ca7e8c96f9cc743eace6a4c9ef`.
- The old SHA regex produced only the final element of a three-SHA comma-separated list.
- The real setup fixture completed and then failed because the roadmap was absent.
- Existing roadmap and shared-branch delivery fixtures failed because the helper did
  not offer a pre-review command.
- The test-first commit is `62f5593`; the setup and shared delivery assertions
  were retained through implementation.

## GREEN

- The real setup script seeded the roadmap, all project instructions pointed to it,
  and the resulting roadmap passed pre-review.
- Existing roadmap inventory passed at the exact path. Unknown, protected, traversal,
  symlink and staged paths failed. Pre-review left the index and task bytes intact.
- The Git fixture preserved all ordered SHA entries across an original delivery,
  a shared repair and its final tracked metadata commit. Pre-review rejected stale
  local/hosted tips, a missing middle commit, incompatible PR syntax, missing contract
  evidence and a stale verification source.
- The same fixture verified a local and leased remote branch deletion and preserved
  the task and original spec through normal post-merge archival. The integration
  stage required a dated receipt with real command output before cleanup.
- Consumer Git actions ran only in disposable repositories. Live InvestAI data
  was outside this implementation and verification scope.

## Full preflight follow-up

The first full run exposed two integration issues: the general task validator
applied the new evidence format to completed historical tasks, and the source
guard still pinned the previous reviewed dependency bytes. The phase-specific
validator now requires canonical evidence for active Validation, and the general
validator checks canonical records when present. Historical records retain their
original validation behavior. The seven dependency records were reviewed and
updated without changing the existing classified call sites.

In the primary checkout, the first synchronization's identity scan also found
duplicate identity ledger text in untracked finalization snapshots. The existing
local journal and stack recovery directories were excluded in the local Git
exclude file. Their contents were retained.
