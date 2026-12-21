---
description: Preserve atomic progress, lifecycle markers and status translation.
load: on-demand
---

## Parent `state.md` — `## Subtask Progress` Format

One block per T-XX:

```
T-XX | <name> | atomic-tests: <status> | atomic-execution: <status> | atomic-validation: <status>
  last_action: <one line — what was done last>
  target_files: <comma-separated list of files modified, test files included — write even when empty>
  blocker: <none | description of blocker>
  notes: <key decisions or deviations — write even when empty>
  branch: <branch name — orchestrated mode only>
  base_branch: <branch this one was cut from — orchestrated mode only>
  base_commit: <sha of the branch point — orchestrated mode only>
  commits: <sha <type>: <summary>, ... — orchestrated mode only; the commit scope is a feature or module name, never a subtask identifier (see `contract-git-flow`)>
  pr: <canonical GitHub pull request URL or none — orchestrated mode only>
```

The five git fields appear only under `/spec-run`; ordinary manual runs omit them and no
reader may require them. See `contract-git-flow` for how they are produced and `contract-orchestration` for the
role that writes them.

Under `per-composite`, the root gives the composite the same five Git fields. Record its predecessor, captured base and ordered unique first-parent `commits:` including promotion, merges, repairs and metadata. Use `<sha> merge: <child domain name>` for merges. Record `validated_tip:` as the reviewed full SHA or `none`. Only verified replay sets `restack_delivery:` from `none` to the latest `<old-tip-sha> <new-base-sha> <new-tip-sha>`.
Children record the latest attempt on the composite base with `pr: none`, ordered commits through its tip and a `tdd: command — <command>` note for RED or pinned tests. On acceptance replace `none` in `merge_commit:` and `merge_base:` with the merge SHA and its first parent. Preserve historical evidence and the dated restack note after replay.

Status values for atomic-execution / atomic-validation: `not-started` | `in-progress` | `complete` | `blocked` | `skipped` | `failed`.
Status values for `atomic-tests`: `not-started` | `red` | `pinned` | `green` | `n-a` | `failed` — semantics in the `contract-tdd` rule. `pinned` is characterization mode: tests that pin existing behaviour and pass before a behaviour-preserving change; it transitions only to `green`. A block without the field is a pre-TDD task; read it as `not-started` and never error on its absence.

## Status Lifecycle Notes

- `not-started` → `red` when `/atomic-execution-tests` writes failing tests and observes them fail
  (`n-a` when the test-level gate returns `none` with a recorded justification).
- `red` → `green` when `/atomic-execution-implement` reaches Final Verification with the whole RED set
  passing and intact.
- `not-started` → `in-progress` when atomic-execution begins.
- `in-progress` → `done` when atomic-execution completes.
- `done` → `reviewed` when atomic-validation passes.
- `blocked` vs `deferred`: `blocked` is an external dependency issue (data, infra, upstream team); `deferred` is an explicit user decision to postpone.
- `not-reached` is set by `/execution-finalize` for subtasks present in `plan.md` but absent from `## Execution Report` (usually due to session interruption or earlier blocker).

## Key State-File Markers

Markers are read by orchestrators to determine continuation points:

- `## Task Analysis` — written by `/discovery-analyze`.
- `## Subtask Progress` — written and updated by `/atomic-execution-tests`, `/atomic-execution-implement`, `/atomic-execution-finalize`, `/atomic-validation-check`, `/atomic-validation-propose` (`notes:` only), `/atomic-validation-close`; git fields by `/spec-run` and `/restack`.
- `## Improvement Proposals (T-XX)` — written by `/atomic-validation-propose`, read by `/execution-finalize` step 5.
- `## Open Questions (batch)` — class-B ambiguities collected by `/discovery-analyze` in orchestrated mode, cleared by `/spec-run` after the human answers.
- `## Decomposition` with `decomposition: complete` — written by `/discovery-decompose`.
- `## Solution Design` with `### Decision` — written by `/discovery-design`.
- `## Execution Report` — written by `/execution-execute`, finalized by `/execution-finalize`.
- `## Contract Check` with optional `### Critical Failures Decision` — written by `/validation-contract`.
- `## Code Review`, `## Issue List` — written by `/validation-review`, `/validation-issues`.
- `## Fix-Tasks` with `fixes-created: complete` + `fixes-count: <N>` — written by `/validation-create-fixes`.
- `## Deferred` — written by `/validation-finalize`.

## Status Translation Table

When updating `plan.md` after atomic-execution or atomic-validation completes,
use this table to translate atomic status → plan.md Status column:

| Atomic status (## Subtask Progress) | plan.md Status column | When |
|--------------------------------------|-----------------------|------|
| `red` / `pinned` / `n-a` (atomic-tests) | `in-progress`      | After atomic-execution-tests — the subtask is underway, not done |
| `complete` (atomic-execution)        | `done`                | After atomic-execution-finalize |
| `complete` (atomic-validation)       | `reviewed`            | After atomic-validation-close |
| `blocked`                            | `blocked`             | Direct match |
| `skipped`                            | `not-reached`         | No atomic run occurred |
| `failed`                             | `blocked`             | Validation failed, needs fix-task |

Rule: `failed` has no direct plan.md equivalent — treat as `blocked` in plan.md
and record the failure reason in the `## Execution Report`.
