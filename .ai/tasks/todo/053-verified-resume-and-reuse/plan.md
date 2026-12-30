## Subtasks

| ID | Name | Key Steps (summary) | Depends On | Status | Model (Claude) |
|----|------|---------------------|------------|--------| --- |
| T-01 | Recovery record and decision | validate the record → key the operation → move states by revision → map external references → check grants and limits → return the decision | — | reviewed | @session-default |
| T-02 | Runtime pin and measurement | define the pin → resolve and hash each component → probe the harness version → compare with the pin → report every difference | — | reviewed | @session-default |
| T-03 | Private journal and guarded checks | open the private journal → save intent first → bind receipts to a snapshot → call the existing helper → count launches and changes → block unsafe results | T-01, T-02 | reviewed | @session-default |
| T-04 | Guarded provider operations | add the optional field → save intent with the pending effect → require grant and runtime → count attempts durably → settle by read-back → refresh pinned digests | T-01, T-02 | in-progress | @session-default |
| T-05 | Resume projection | read the supplied documents → separate roles → collect open work → project repair slots → add obligation gaps → order the next actions | T-01 | reviewed | @session-default |
| T-06 | Opt-in route, manual guard and interruption tests | add the command → add the switch to the resume path → add the manual guard → document use and rollback → register the suites → test every interruption point | T-03, T-04, T-05 | not-started | @session-default |

## Execution Strategy

T-01 and T-02 can run at the same time. After T-01 is reviewed, T-05 can run. After T-01 and T-02 are reviewed, T-03 and T-04 can run beside T-05, because they share only frozen interfaces and no file. T-06 runs last and owns the workflow, the rule, the documentation and the suite registration. The delivered history stays linear in the order of review: T-01, T-02, T-05, T-03, T-04, T-06. Each leaf runs its quick command. Heavy suites run once after T-06.

Cross-repository dependencies: none

## Decomposition Decisions

economics: structural-only

| Subtask | Decision | Signals | Rationale |
|---------|----------|---------|-----------|
| T-01 | leaf | S1=9, S2=1, S3=1, S4=false, S5=1 | The record and its decision form one state machine. Every rule reads the same identity, state and grant. |
| T-02 | leaf | S1=6, S2=1, S3=1, S4=false, S5=1 | Measurement of the used runtime is one fact with its own sources. It has no operation state. |
| T-03 | leaf | S1=8, S2=1, S3=1, S4=false, S5=1 | Intent, launch count and receipt binding are written in one order and fail together. |
| T-04 | leaf | S1=10, S2=1, S3=1, S4=false, S5=1 | Intent, request permission and settlement belong to one durable provider operation in one controller. |
| T-05 | leaf | S1=6, S2=1, S3=1, S4=false, S5=1 | Joining present documents is one read-only result and never writes a record. |
| T-06 | leaf | S1=10, S2=1, S3=1, S4=false, S5=1 | Command, switch, manual guard and end-to-end tests describe one public route. |

### Boundary Alternatives

| Alternative | Kind | Candidates | Outcome | Codes | Evidence |
|---|---|---|---|---|---|
| B-1 | merge | T-01 and T-02 | rejected | separate-results, incompatible-files | The decision reads a runtime state as plain input. The measurement reads files and versions and has no operation state. |
| B-2 | split | T-01 into record and decision | rejected | one-result | Both apply the same states, identity and grants. A change of a state changes the decision. |
| B-3 | merge | T-03 and T-04 | rejected | incompatible-files, incompatible-risk | A check may run again safely. A provider request may not. They store records in different places. |
| B-4 | split | T-04 and T-06 | chosen | separate-acceptance, architectural-boundary | The controller guard is accepted at a fake receiver. The switch and the manual guard change instructions and shared files. |

## Coverage

| Criterion | Subtasks | Integration owner |
|---|---|---|
| AC-01 | T-03, T-04, T-05, T-06 | T-06 |
| AC-02 | T-03, T-06 | T-06 |
| AC-03 | T-01, T-03 | T-03 |
| AC-04 | T-01, T-03 | T-03 |
| AC-05 | T-01, T-04 | T-04 |
| AC-06 | T-04 | — |
| AC-07 | T-05 | — |
| AC-08 | T-06 | — |
| AC-09 | T-01, T-03 | T-03 |
| AC-10 | T-01, T-04 | T-04 |
| AC-11 | T-01, T-05 | T-05 |
| AC-12 | T-04, T-05, T-06 | T-06 |
| AC-13 | T-01, T-04 | T-04 |
| AC-14 | T-02, T-03, T-04, T-06 | T-06 |

## Interfaces

| Interface | Producer | Consumers | Contract | Integration owner |
|---|---|---|---|---|
| recovery-record | T-01 | T-03, T-04, T-05, T-06 | INV-1 | T-06 |
| recovery-decision | T-01 | T-03, T-04, T-05, T-06 | INV-2 | T-06 |
| runtime-pin | T-02 | T-03, T-04, T-06 | INV-3 | T-06 |
| recovery-journal | T-03 | T-06 | INV-4 | T-06 |
| provider-recovery | T-04 | T-06 | INV-5 | T-06 |
| resume-projection | T-05 | T-06 | INV-6 | T-06 |
