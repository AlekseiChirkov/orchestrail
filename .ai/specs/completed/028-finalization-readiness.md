---
status: done
completed_task: task-028-finalization-readiness
completed_at: 2026-11-30
---

# 028. Finalization readiness before PR review

## Source

The owner reported that finalization blocked closure of the already integrated InvestAI
pull request #19. Add a readiness gate before PR review and support its existing roadmap.

## Requirements

- Seed and document the roadmap in new projects. Recognize the exact existing
  `docs/ROADMAP.md` path. Preserve traversal, symlink, index and protected-path checks.
- Record one canonical contract check row per original invariant, off-limits constraint
  and acceptance criterion. Save dated commands, outputs and exact verified source SHAs.
- Preserve all ordered delivery SHAs including shared-branch repairs and final metadata.
  Use a canonical PR URL and compare with the hosting service's current head.
- Check Validation, the knowledge inventory and delivery history before marking a PR
  ready. Keep integration proof, recovery, cleanup and archival in Finalization.
- Preserve requirements, decision history, original Git history and the RED/GREEN evidence.
  Exercise Git cleanup and archival in disposable repositories.

## Verification

See [task evidence](../../tasks/completed/task-028-finalization-readiness/state.md)
and [the design decision](../../adr/0031-finalization-readiness.md).
