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

The golden review verified all four frozen regression tests, retained historical evidence, and same-case selector coverage after an equivalent fixture adjustment. All 14 scoped methods passed using offline adapters. The deployment review reproduced the exact diagnostic and companion-preservation gaps, then independently verified the eight frozen retirement tests. The deployment suite passed all 77 tests in isolated roots. The standalone recovery review verified all five frozen contract checks, retained context evidence, and the absence of a tracked-clean or malformed-marker bypass. The final source and coverage amendment review is pending.
