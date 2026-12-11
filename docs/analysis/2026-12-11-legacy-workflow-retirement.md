# Legacy workflow retirement verification

## Owner authorization

On 2026-12-11 the owner approved removal of the 16 exact runtime identities below after receiving this exact scope. All are `contract-validator` checks specific to the retired command. This decision covers their obsolete assertions. The Discovery naming and prefix-collision checks, the Execution composite stop, and the logging checks for supported producers retain their original coverage. The test unit and the acceptance-group workloads remain in place.

- `TDD: phase-pipeline registers pae-tests child#1`
- `TDD: phase-pipeline does not allow skipping the TDD step#1`
- `DOC: pipeline appears in docs/USAGE.md#1`
- `PIPE: phase-pipeline delegates task-directory naming to phase-discovery Step 0#1`
- `PIPE: phase-pipeline no longer computes the task directory itself#1`
- `PIPE: phase-pipeline names the multi-phase suffix it must not drop#1`
- `PIPE: the Pipeline Overrides region exists#1`
- `PIPE: pe-finalize step 5 is answered by the pipeline, not waited on#1`
- `PIPE: pv-contract's critical-failure gate is still a declared stop#1`
- `PIPE: Guard confirmations are still a declared stop#1`
- `BATCH: pipeline.md passes or receives --batch#1`
- `PIPE: pe-finalize's composite-failure stop appears in the Pipeline Overrides region#1`
- `LOG: pipeline declares its run logging#1`
- `LOG: pipeline opens the run through the helper#1`
- `LOG: pipeline names its pipeline correctly in run-start#1`
- `LOG: phase-pipeline keeps a single run across its child phases#1`

Any actual reduction outside this list still requires the existing approval process. A new check asserting retirement verifies a different behavior from an obsolete positive assertion.

## Independent review

The golden review verified all four frozen regression tests, retained historical evidence, and same-case selector coverage after an equivalent fixture adjustment. All 14 scoped methods passed using offline adapters. The deployment review reproduced the exact diagnostic and companion-preservation gaps, then independently verified the eight frozen retirement tests. The deployment suite passed all 77 tests in isolated roots. The standalone recovery review verified all five frozen contract checks, retained context evidence, and the absence of a tracked-clean or malformed-marker bypass. The independent source review matched all 16 removals across the approval, coverage record, and oracle amendment. The comparison ran 70 shared checks on both revisions. The two frozen linter cases, the retirement smoke check, and the historical filter assertions are byte-identical to their failing-check revision. Historical fixture bytes and the original inventory stayed intact. The version-warning prefix repair passed independent recheck, including all original assertions and the original-source reconstruction.

## Staged verification

An isolated Linux checkout at `1c89ee3f6e289b61d0763ddbb25cc3d6db893779` ran with a non-root test user and a UTF-8 locale. The complete contract validator returned 910 passed, zero failed, and two skipped. Staged sync generated both harness inventories. Both contain `deliver-spec`, and neither contains either retired name. The captured staged command log has SHA-256 `3160bef531db0dcae11b50fff7a6cfab797b2b2ed9eeb234488512371199590d`. The staged run did not install to personal harness directories.

## Review corrections

Independent review verified exact filename and directory identity, preserved case aliases and replaced objects, and checked that valid retired removals still succeed. The final isolated deployment suite passed 83 tests. The golden review checked both stored attempt writers and retained offline readers. The context and instruction suites passed 290 and 97 tests after fixing their fixture inputs. The [exact archived source](../audits/workflow-retirement-source.txt) preserves the historical instruction evidence outside the callable inventory.
