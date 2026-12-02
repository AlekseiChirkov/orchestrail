---
description: Preserve behavior through pre-change characterization evidence
load: on-demand
loads:
  schema_version: 1
  mandatory:
    - path: rules/contract-tdd-green.md
---

## Characterization mode — behaviour-preserving work

Some legitimate work changes no behaviour by definition: extracting a module, renaming
across a boundary, replacing a library with an equivalent, or optimising a hot path. Its
Acceptance Criterion is "the system does exactly what it did before", and no failing test can
be derived from that — the behaviour already exists, so any test of it passes immediately.

Before this mode, such work fell into the `none` exemption, which is wrong twice over: it is
not untestable, and it is precisely the work where a regression is hardest to notice.

**The inversion.** Ordinary TDD pins the *requirement* with a test that fails until the code
is written. Characterization pins the *current behaviour* with a test that passes before the
change and must keep passing through it. The safety property is the same — the test is
written before the code is touched, and the code may not edit the test to succeed.

### When it applies

Run `/atomic-execution-tests --characterize` when **all three** hold:

1. The subtask's Acceptance Criteria assert preserved behaviour, not new behaviour.
2. The behaviour being preserved is observable today — it can be executed and asserted now.
3. No requirement changes. A refactor that also fixes a bug or adds a field is not
   behaviour-preserving; split it, and the new behaviour goes through ordinary RED.

If any one fails, this is ordinary work: use the standard gate. Characterization is **not** a
softer option for work that is merely hard to specify — that reasoning is how the `none`
exemption was abused, and it is no more valid here.

### The procedure

1. **Classify the level** with the ordinary test-level gate. Characterization is a mode, not
   a level; the tests are still unit, integration, contract, or smoke.
2. **Capture current behaviour.** Write tests asserting what the system does *now*, including
   behaviour that looks wrong. A characterization test records reality; a bug preserved
   through a refactor is a correct outcome, and a bug fixed by accident is an unrequested
   behaviour change. Where current behaviour is genuinely wrong, record it:
   `tdd: characterize — <test name> pins existing incorrect behaviour: <what is wrong>`
   and raise it as a finding. Do not fix it inside a refactor.
3. **Run them against the unchanged code. They must pass.** This is the mode's equivalent of
   observing RED, and it is just as mandatory: a characterization test that *fails* before
   the change means it does not describe current behaviour. Fix the test — never the code —
   and re-run.
4. **Set `atomic-tests: pinned`** and write one note:
   `tdd: characterize — <N> tests pin <what behaviour>, verified passing before the change`
5. **Coverage check before proceeding.** Every entry point and branch the change will touch
   must be covered. Refactoring code whose behaviour is unpinned is exactly the ordinary
   untested change this rule exists to prevent — name any gap, and either pin it or move it
   out of scope.

### During the change

The pinned set is frozen exactly as a RED set is — the prohibitions in `contract-tdd-green → ## GREEN — what implementation may and may not do` apply
without modification. One addition, and it is the important one:

**A pinned test that goes red during the change is a defect in the change, never a defect in
the test.** The correct response is to fix the code. Amending a pinned test requires the same
recorded justification as amending a RED test *and* an explicit statement of the behaviour
change being accepted — at which point the work is no longer behaviour-preserving and needs a
requirement, an Acceptance Criterion, and very likely an ADR.

`/atomic-execution-implement` sets `atomic-tests: green` when the change is complete and the whole pinned
set still passes. `pinned` → `green` is the mode's only legal transition.
