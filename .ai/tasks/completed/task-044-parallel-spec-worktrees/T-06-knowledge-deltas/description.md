## Goal
Recorded changes to shared knowledge files can be applied to any base commit with a result that depends only on recorded input.

## Context
- Dependencies: T-05 — provides the preceding behaviour and shared files
- Constraints: contracts C-8 and the requirements they name in `.ai/specs/044-parallel-spec-worktrees.md`; kernel locks only; existing records and version 1 receipts keep their meaning
- Reason: Rendering is pure and used by two later units
- Exclusive resources: none

Off-limits: the source checkout that serves live runs, deployed copies, processes, records and locks of other runs; no weakening of git-rails, base protection, forced push rules or exact head checks

## Scope
- **In scope:** delta file, operations, conflicts, replacements, rendering with link relocation
- **Out of scope:** Finalization journal, closure branches
- **Target files:** scripts/delivery_knowledge.py, scripts/finalization_archive.py, scripts/check-delivery-knowledge.py

## Steps
1. Define and validate the delta file
2. Apply each operation to its allowed files
3. Report conflicts without writing
4. Apply reviewed replacements
5. Reuse the archive link relocation on given file contents

## Acceptance Criteria
- Conflicts write nothing, replacements can change anchor or operation, and an absent section is created once (covers: AC-15, interface:knowledge-rendering)
- Rendering the same input twice returns identical bytes, keeps every existing progress and decision row, and writes no file (covers: interface:knowledge-rendering)

## Test Plan
- **Level:** unit
- **Scenarios:**
  - AC-15 → conflicts write nothing, replacements can change anchor or operation, and an absent section is created once
  - knowledge-rendering → repeated rendering is identical for newest-first and append order, and the input files stay unchanged
- **Edge cases:** empty delta, repeated key, absent section, both progress orders, invalid UTF-8
