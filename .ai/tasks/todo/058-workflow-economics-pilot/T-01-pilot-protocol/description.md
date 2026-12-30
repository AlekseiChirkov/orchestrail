## Goal
Validate one frozen plan and derive from it the complete assignment register, the control and order gates, actual exposure, contrast admission and the single authorized repeat.

## Context
- Dependencies: none
- Constraints: Python 3.11 standard library with annotations. Exact integers and Fraction for every amount, rate and bound. Synthetic, offline fixtures that do not depend on the clock. English files without planning identifiers. Exact record shapes, formulas and worked examples are in the parent state under Solution Design → Decision.
- Reason: The population and its controls must be fixed before any cost or outcome exists, so they have their own input, identity rules and refusals.
- Exclusive resources: none

Off-limits: No trial, model call, paid run, network access, live data, deployment or edit of installed copies. No access to the testing-method reserve and no change of `scripts/testing_pilot.py` or its policy. No change to the behavior or output of existing golden methods, delivery reports or coverage records. No float in a decision, no dropped or replaced draw, and no new check in the frozen validator inventory.

## Scope
- **In scope:** Plan version 1, joint keys, strata, assignment and result identities, balanced order, control gate, reading modes, exposure, contrast admission, holdout use and the repeat of a disrupted block.
- **Out of scope:** Expenses, acceptance, statistics, the final verdict, files and commands.
- **Target files:** scripts/economics_protocol.py, scripts/check-economics-protocol.py

## Steps
1. Validate `economics_plan` version 1 with exact fields. Refuse an unknown version, an unsupported stage, a negative or non-canonical amount, a repeated ID, a cell weight that is not positive and weights that do not sum to one.
2. Compare control and candidate and require that `treatment_factors` lists exactly the names that differ. Check the allowed names, the plain names for the main role and the suffixed names for other roles, the number of names and the required arms of each stage, and equal permissions in all arms.
3. Derive each cell from the joint key. Require null for the model when the model of any role is a treatment factor and a value for every other field. Derive the sampling stratum of a block from its sorted distinct cell IDs.
4. Validate blocks. A task unit receives every required arm and needs isolation evidence. A team or project unit receives one arm, and the units of its block cover every required arm.
5. Build the register with one row for each key of series, project, task, frozen input, arm and repetition. Derive the assignment and result IDs from the canonical key, so equal plans give equal registers.
6. Rank the blocks of a stratum by the seeded hash and assign the permutations of the arm order in turn. Report the use of every permutation and refuse an order in which one is unused or the uses differ by more than one.
7. Check controls for the four classes interface, documentation, repair and multi_task_closure. A missing class, missed hidden fault, rejected correct alternative or unknown observation blocks the series.
8. Check reading modes. All arms bind the same digest of mandatory inputs. An ordinary practice that differs from full permitted reading needs its own control arm.
9. Classify actual exposure by cache state and mode violation without changing the assigned arm. Admit a contrast only by the stage rules, with an unused holdout and an exact release digest for a confirmatory stage.
10. Plan one repeat of a disrupted block for all its arms with new linked assignments, only for an external cause, once, with authority and within the remaining budget.

## Acceptance Criteria
- For each of the four classes, a control that misses its hidden fault, rejects the correct alternative, has an unknown result or is absent gives `controls` not passed with its control ID. Four good controls pass. (covers: AC-01)
- Six blocks with the modes full, preset_sections and targeted use each of the six orders once. Five blocks give `order_unbalanced`. A different digest of mandatory inputs gives `mandatory_inputs_differ`, and a different ordinary reading practice without its own arm gives `ordinary_control_missing`. The gate passes with other settings of a reviewer in the control arm, because it checks reading only. (covers: AC-04)
- Cold, repeated and unknown cache states and a mode violation appear in separate groups, and every row keeps its assigned arm and assignment ID. (covers: AC-05)
- A joint contrast is refused while a contributing factor has no finished single-factor trial, a doubtful contributor is still included, or the holdout family was used for tuning. It is admitted after both trials, the removal and a fresh family. (covers: AC-06)
- A confirmatory stage whose only evidence is the tuning sample of another candidate digest gives `release_not_exact`. (covers: AC-19)
- A disrupted triple inside the budget gives three new rows, one for each arm, with `repeat_of` links and unchanged original rows. A second repeat, an internal cause or a cost above the budget is refused. (covers: AC-23)
- A plan with the one factor `effort:reviewer` is valid in the stages single_factor and confirmatory. An undeclared difference gives `factor_undeclared`, a listed name without a difference `factor_unchanged`, and two names in the stage single_factor or different permissions are refused. A changed model of the main role is named `model`, and `model:<main_role>` gives `factor_name_invalid`. (covers: AC-06)
- `validate_plan` returns the plan unchanged or raises `ValueError`. `plan_digest` returns 64 lowercase hexadecimal digits, refuses an invalid plan and changes with every changed value. `build_register` and every gate return the recorded shapes. All of them give the same bytes for any order of input lists. (covers: interface:pilot-protocol)

## Test Plan
- **Level:** unit, contract
- **Quick command:** `python3 -I -B scripts/check-economics-protocol.py` (target below 10 seconds for the whole suite)
- **Scenarios:**
  - AC-01 → For each of the four classes, a control that misses its hidden fault, rejects the correct alternative, has an unknown result or is absent gives `controls` not passed with its control ID. Four good controls pass.
  - AC-04 → Six blocks with the modes full, preset_sections and targeted use each of the six orders once. Five blocks give `order_unbalanced`. A different digest of mandatory inputs gives `mandatory_inputs_differ`, and a different ordinary reading practice without its own arm gives `ordinary_control_missing`. The gate passes with other settings of a reviewer in the control arm, because it checks reading only.
  - AC-05 → Cold, repeated and unknown cache states and a mode violation appear in separate groups, and every row keeps its assigned arm and assignment ID.
  - AC-06 → A joint contrast is refused while a contributing factor has no finished single-factor trial, a doubtful contributor is still included, or the holdout family was used for tuning. It is admitted after both trials, the removal and a fresh family.
  - AC-19 → A confirmatory stage whose only evidence is the tuning sample of another candidate digest gives `release_not_exact`.
  - AC-23 → A disrupted triple inside the budget gives three new rows, one for each arm, with `repeat_of` links and unchanged original rows. A second repeat, an internal cause or a cost above the budget is refused.
  - AC-06 → A plan with the one factor `effort:reviewer` is valid in the stages single_factor and confirmatory. An undeclared difference gives `factor_undeclared`, a listed name without a difference `factor_unchanged`, and two names in the stage single_factor or different permissions are refused. A changed model of the main role is named `model`, and `model:<main_role>` gives `factor_name_invalid`.
  - pilot-protocol → `validate_plan` returns the plan unchanged or raises `ValueError`. `plan_digest` returns 64 lowercase hexadecimal digits, refuses an invalid plan and changes with every changed value. `build_register` and every gate return the recorded shapes. All of them give the same bytes for any order of input lists.
- **Edge cases:** empty plan, unknown version, duplicate task or block, weight zero, cell key with a treatment factor, block across two cells, team block without one arm, missing threshold, reused holdout, equal repeat request

### Deferred to the final check of the specification
Full contract validator, `tests/golden-runs.py`, `scripts/check-run-tests.py`, `scripts/check-lint-instructions.py`, `scripts/check-deploy-skills.py`, `scripts/check-capture-output.py`, `scripts/check-context-pack.py`, `scripts/check-scoped-verification.py`, `scripts/check-finalization-record.py`, the source guard with its regression suites and all new suites on Python 3.12. Run them once after all leaves and report them as not run until then.
