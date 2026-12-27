# Persisted composite bindings in finalization

> Delivered in [PR #363](https://github.com/AlekseiChirkov/orchestrail/pull/363) at `9695d44d`. All seven binding regression tests passed on 2026-12-27.

## Goal

Tree-based composite digests (a branchless composite hashes the current checkout, including project memory, the specification index, specification paths and selected scripts) go stale once finalization relocates the task and updates the knowledge records. Task state is protected after `prepare`, so the integration notes cannot be re-recorded and every later phase fails with `composite-incomplete`. Re-inspecting a completed task that used a retroactive binding fails the same way because the persisted retroactive decisions are not read. Finalization must verify each composite binding once, at `prepare`, persist that verified result in the journal, and let every later phase rely on the persisted result.

## Acceptance Criteria

- [x] Given a composite binding verified at `prepare`, when a file selected by the composite changes afterwards, then record, knowledge, archive, finish and inspect of the journaled task do not fail on that change.
- [x] Given no journal exists for the task, when a selected file changed after the binding was recorded, then the stale composite digest is still refused.
- [x] Given a journaled task whose retroactive binding was authorized at `prepare`, when the completed task is inspected without evidence, then the inspection passes and reports the persisted retroactive bindings.
- [x] Given no journal and no evidence, when a task with a retroactive binding is inspected, then the same refusal as before is returned.
- [x] Given a journal whose recorded verified digest differs from the digest in the task's integration notes, then the journal binding is refused as a composite-incomplete failure.
- [x] Given a journal written before this change, then its persisted retroactive rows are accepted only when their digest equals the digest in the task's notes.
- [x] The eligibility rule for retroactive binding and the validation of an unjournaled task are unchanged.

## Out of Scope

- Changing the review-marker eligibility rule for retroactive binding.
- Re-recording integration notes after `prepare`.
- Persisting any evidence other than composite bindings.

## Notes

Extends the delivery-bound evidence work in [036](036-delivery-bound-acceptance-evidence.md). The persisted result is stored in the journal list `composite_bindings` at the first `prepare` and is never replaced by later assessments.
