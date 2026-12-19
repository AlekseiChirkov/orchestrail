# Plan — Delivery recovery and abandonment

## Subtasks

| ID | Name | Key Steps (summary) | Depends On | Status | Model (Claude) | Model (Codex) |
|----|------|---------------------|------------|--------| --- | --- |
| T-01 | Discover unresolved deliveries | failing report tests → read-only listing → exclusion messages → pre-bind action | — | reviewed | claude-sonnet-5-5 |  |
| T-02 | Abandonment disposition | failing record tests → schema and validation → atomic abandon → exclusion and replay | T-01 | reviewed | claude-sonnet-5-5 |  |
| T-03 | Recovery lease and effect reconciliation | failing lease tests → recovery binding → effect reconciliation → structured blocker | T-02 | reviewed | claude-sonnet-5-5 |  |
| T-04 | Integrated change evidence | failing evidence tests → PR and ancestry proof → moved-path binding → deleted-branch rule | T-03 | reviewed | claude-sonnet-5-5 |  |
| T-05 | Recovery session and continuation | failing dispatcher tests → recover, abandon, recheck actions → authorization → continuation | T-04 | reviewed | claude-sonnet-5-5 |  |
| T-06 | Authority contract and workflow | failing anchor checks → rule section → workflow Guard → lint and tiering | T-05 | reviewed | claude-sonnet-5-5 |  |
| T-07 | End-to-end acceptance and records | failing scenario tests → ADR and index → architecture and runbook → suites | T-06 | reviewed | claude-sonnet-5-5 |  |
| T-08 | Keep the delivery rules within their limits | failing size expectation → rule split → oracle re-pin → validation record | T-07 | reviewed | claude-sonnet-5-5 |  |

## Execution Strategy

Strictly sequential in table order under `/spec-run`; each leaf branches from the previous reviewed tip. Every leaf is test-first: failing tests derived from the spec's acceptance criteria, observed failing for the right reason, then implementation, then the affected suites. New cases extend the registered delivery check scripts (`scripts/check-delivery-state.py`, `check-delivery-git.py`, `check-delivery-handoffs.py`, `check-delivery-workflows.py`); no new registered unit is added. The host is macOS: acceptance uses the targeted check scripts run directly with `python3 -B` and `bash scripts/validate-task.sh`; the full validator and `scripts/run-tests.sh` are not required per leaf. Shared-file constraints: `scripts/delivery_state.py` is changed by T-01 to T-05; `scripts/delivery_controller.py` by T-03 to T-05; `scripts/delivery-session.py` by T-01 and T-05; `rules/contract-delivery.md` and `workflows/deliver-spec.md` only by T-06; ADR, architecture and runbook only by T-07. No parallel execution is claimed.

## Decomposition Decisions

| Subtask | Decision | Signals | Rationale |
|---------|----------|---------|-----------| --- | --- |
| T-01 | leaf | S1=3, S2=1, S3=1, S4=false, S5=1 | One component: read-only blocker discovery; AC-01 and the REQ-11 refusal share one listing. | claude-sonnet-5-5 |  |
| T-02 | leaf | S1=2, S2=1, S3=1, S4=false, S5=1 | One component: the persisted abandonment record and its invariants; AC-04, AC-08 and the state side of AC-07. | claude-sonnet-5-5 |  |
| T-03 | leaf | S1=4, S2=1, S3=1, S4=false, S5=1 | One component: recovery lease and provider-effect reconciliation; AC-05 and the lease side of AC-07. | claude-sonnet-5-5 |  |
| T-04 | leaf | S1=5, S2=1, S3=1, S4=false, S5=1 | One component: evidence proof and path binding; AC-02 and AC-03 share the evidence verifier. | claude-sonnet-5-5 |  |
| T-05 | leaf | S1=4, S2=1, S3=1, S4=false, S5=1 | One component: session surface and continuation; AC-06 with the authorization gate. | claude-sonnet-5-5 |  |
| T-06 | leaf | S1=3, S2=1, S3=1, S4=false, S5=1 | One component: canonical rule and workflow text with anchor checks. | claude-sonnet-5-5 |  |
| T-07 | leaf | S1=5, S2=1, S3=1, S4=false, S5=1 | One component: end-to-end acceptance and decision records. | claude-sonnet-5-5 |  |
| all | size decision | seven leaves against the target of eight | State, recovery and surface are separable by interface; merging T-03 and T-04 would give S1=9 and mixed concerns (lease versus evidence), merging T-05 into T-03 mixes authorization with reconciliation. Eight or more was rejected as no further independent seam exists. |
