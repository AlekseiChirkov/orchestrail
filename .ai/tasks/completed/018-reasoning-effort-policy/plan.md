## Subtasks

| ID | Name | Key Steps (summary) | Depends On | Status | Model (Claude) | Model (Codex) |
|----|------|---------------------|------------|--------|----------------|---------------|
| T-01 | Effort input validation | Build isolated CLI and bounded readers → Validate requests and policy schemas → Exercise invalid and disabled inputs → Check deterministic fallback output | — | reviewed |  | @session-default |
| T-02 | Effort resolution | Parse capability evidence → Resolve identity and target precedence → Enforce escalation and baseline floors → Verify exact argument binding | T-01 | reviewed |  | @session-default |
| T-03 | Effort qualification | Verify evidence and owner approval → Bind report and manifest to the exact comparison → Check lowering and rejection paths | T-02 | reviewed |  | @session-default |
| T-04 | Dispatch and recovery | Bind provider complexity inputs → Define preflight and refusal handling → Protect audit records → Verify dispatch and recovery fixtures | T-03 | reviewed |  | @session-default |
| T-05 | Capability and usage guidance | Publish capability declarations and behaviour → Document schemas and runnable examples → Define vocabulary and index tools → Verify frozen consumers and shipped guidance | T-04 | reviewed |  | @session-default |

## Execution Strategy

Sequential table order. Each leaf extends the standalone suite. Verify the complete stack at task level.

## Decomposition Decisions

economics: structural-only

| Subtask | Decision | Signals | Rationale |
|---|---|---|---|
| T-01 | leaf | S1=4, S2=1, S3=1, S4=false, S5=1 | Effort input validation has one verification boundary around effort-inputs. |
| T-02 | leaf | S1=4, S2=1, S3=1, S4=false, S5=1 | Effort resolution has one verification boundary around effort-resolution. |
| T-03 | leaf | S1=3, S2=1, S3=1, S4=false, S5=1 | Effort qualification has one verification boundary around effort-qualification. |
| T-04 | leaf | S1=4, S2=1, S3=1, S4=false, S5=1 | Dispatch and recovery has one verification boundary around effort-dispatch. |
| T-05 | leaf | S1=4, S2=1, S3=1, S4=false, S5=1 | Capability and usage guidance has one verification boundary around effort-guidance. |

### Boundary Alternatives

| Alternative | Kind | Candidates | Outcome | Codes | Evidence |
|---|---|---|---|---|---|
| B-1 | merge | T-02 and T-03 | rejected | incompatible-risk | Evidence parsing has distinct trust and rejection cases. |
| B-2 | split | T-04 and T-05 | chosen | separate-acceptance | Dispatch transitions and deployed guidance have independent tests. |

## Coverage

| Criterion | Subtasks | Integration owner |
|---|---|---|
| AC-05 | T-01 | — |
| AC-06 | T-01 | — |
| AC-11 | T-01 | — |
| AC-15 | T-01 | — |
| AC-01 | T-02 | — |
| AC-02 | T-02 | — |
| AC-07 | T-02 | — |
| AC-10 | T-02 | — |
| AC-14 | T-02 | — |
| AC-04 | T-03 | — |
| AC-03 | T-04 | — |
| AC-08 | T-04 | — |
| AC-09 | T-04 | — |
| AC-17 | T-04 | — |
| AC-18 | T-04 | — |
| AC-12 | T-05 | — |
| AC-13 | T-05 | — |
| AC-16 | T-05 | — |

## Interfaces

| Interface | Producer | Consumers | Contract | Integration owner |
|---|---|---|---|---|
| policy-input | T-01 | T-02, T-03 | INV-1 | task |
| effort-decision | T-02 | T-03, T-04 | INV-2 | task |
| verified-lowering | T-03 | T-04 | INV-3 | task |
| dispatch-contract | T-04 | T-05 | INV-4 | task |
