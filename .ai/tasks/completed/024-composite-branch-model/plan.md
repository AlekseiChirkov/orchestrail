## Subtasks

| ID | Name | Key Steps (summary) | Depends On | Status | Model (Claude) | Model (Codex) |
|----|------|---------------------|------------|--------|----------------|---------------|
| T-01 | Permanent stack order | Resolve membership and inherited dependencies → Project stable order and diagnose cycles → Persist selection and protect state fields → Compare legacy selection and fallback fixtures | — | reviewed |  | @session-default |
| T-02 | Child journal recovery | Validate the complete journal schema → Reconcile attempts with sanitized Git reads → Expose read-only helper commands and action table → Exercise every crash window and manual fallback | T-01 | reviewed |  | @session-default |
| T-03 | Verified child cleanup | Implement exact local deletion proof → Verify denial cases and independent cleanup paths → Align enforcement vocabulary and companion pins → Run hook and inventory regressions | T-02 | reviewed |  | @session-default |
| T-04 | Sequential integration | Wire worker receipts and tracked commits → Integrate reviewed children and rerun merged commands → Reconcile stopped independent reviews and siblings → Publish only the verified unit | T-03 | reviewed |  | @session-default |
| T-05 | Permanent delivery evidence | Use permanent candidates across readiness and cleanup → Verify original first-parent and metadata history → Map enabled testing obligations to candidate membership → Check missing refs and stale evidence | T-04 | reviewed |  | @session-default |
| T-06 | Replay generation verification | Preflight replay eligibility and retain historical evidence → Verify active generation bindings and leased publication → Exercise interrupted publication and post-merge recovery | T-05 | reviewed |  | @session-default |
| T-07 | Composite reference history | Check permanent ancestry and intervening task commits → Rebuild and compare reference fixtures for both models → Document verified sequential operations and recovery → Audit affected source guard dependencies | T-06 | reviewed |  | @session-default |
| T-08-fix-cleanup-contract | Cleanup contract compatibility | Verify installed handler → retain refusal and lease checks | T-07 | reviewed |  | @session-default |

## Execution Strategy

Sequential table order in one repository. The shared fixture suite grows at each reviewed boundary. Validation checks the complete stack.

## Decomposition Decisions

economics: structural-only

| Subtask | Decision | Signals | Rationale |
|---|---|---|---|
| T-01 | leaf | S1=4, S2=1, S3=1, S4=false, S5=1 | Permanent stack order has one isolated verification boundary around delivery-units. |
| T-02 | leaf | S1=4, S2=1, S3=1, S4=false, S5=1 | Child journal recovery has one isolated verification boundary around child-journal. |
| T-03 | leaf | S1=4, S2=1, S3=1, S4=false, S5=1 | Verified child cleanup has one isolated verification boundary around verified-child-cleanup. |
| T-04 | leaf | S1=4, S2=1, S3=1, S4=false, S5=1 | Sequential integration has one isolated verification boundary around child-integration. |
| T-05 | leaf | S1=4, S2=1, S3=1, S4=false, S5=1 | Permanent delivery evidence has one isolated verification boundary around permanent-delivery. |
| T-06 | leaf | S1=3, S2=1, S3=1, S4=false, S5=1 | Replay generation verification has one isolated verification boundary around verified-replay. |
| T-07 | leaf | S1=4, S2=1, S3=1, S4=false, S5=1 | Composite reference history has one isolated verification boundary around composite-examples. |

### Boundary Alternatives

| Alternative | Kind | Candidates | Outcome | Codes | Evidence |
|---|---|---|---|---|---|
| B-1 | merge | T-02 and T-03 | rejected | incompatible-risk | Journal diagnosis does not grant deletion authority. The hook must independently verify it. |
| B-2 | split | T-05 and T-06 | chosen | separate-acceptance | Original ancestry and linear replay require distinct evidence after deletion. |

## Coverage

| Criterion | Subtasks | Integration owner |
|---|---|---|
| AC-02 | T-02 | — |
| AC-04 | T-02, T-07 | task |
| AC-05 | T-04 | — |
| AC-08 | T-04 | — |
| AC-09 | T-02 | — |
| AC-11 | T-01, T-05 | task |
| AC-12 | T-04 | — |
| AC-19 | T-04 | — |
| AC-23 | T-03 | — |
| AC-24 | T-06 | — |
| AC-25 | T-02 | — |
| AC-26 | T-02 | — |
| AC-27 | T-04 | — |
| AC-28 | T-01 | — |
| AC-29 | T-04 | — |
| AC-30 | T-02 | — |
| AC-32 | T-02 | — |
| AC-34 | T-04 | — |
| AC-36 | T-04 | — |
| AC-37 | T-04 | — |
| AC-47 | T-02 | — |
| AC-48 | T-04, T-07 | task |
| AC-49 | T-02 | — |
| AC-50 | T-04 | — |
| AC-51 | T-05, T-06, T-07 | task |
| AC-52 | T-04 | — |
| AC-53 | T-06 | — |
| AC-54 | T-05 | — |

## Interfaces

| Interface | Producer | Consumers | Contract | Integration owner |
|---|---|---|---|---|
| stack-order | T-01 | T-02, T-04, T-05, T-06, T-07 | INV-1 | task |
| child-attempt | T-02 | T-03, T-04, T-07 | INV-2 | task |
| integrated-subject | T-04 | T-05, T-06, T-07 | INV-3 | task |
| delivery-chain | T-05 | T-06, T-07 | INV-4 | task |
