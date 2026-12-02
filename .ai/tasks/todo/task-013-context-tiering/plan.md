# Instruction tiering delivery

## Subtasks

| ID | Name | Key Steps (summary) | Depends On | Status | Model (Claude) | Model (Codex) |
|----|------|---------------------|------------|--------| --- | --- |
| T-01 | Validate instruction load metadata | Freeze tests → implement → verify | — | reviewed |  | gpt-6-astra |
| T-02 | Measure and validate the instruction graph | Freeze tests → implement → verify | T-01 | reviewed |  | gpt-6-astra |
| T-03 | Verify exact report evidence and obligation maps | Freeze tests → implement → verify | T-02 | reviewed |  | gpt-6-astra |
| T-04 | Capture the baseline instruction closure | Freeze tests → implement → verify | T-03 | reviewed |  | gpt-6-astra |
| T-05 | Require concise atomic reports with exact evidence | Freeze tests → implement → verify | T-04 | reviewed |  | gpt-6-astra |
| T-06 | Split Git, logging, and state instruction contracts | Freeze tests → implement → verify | T-05 | reviewed |  | gpt-6-astra |
| T-07 | Apply the instruction tiers and preserve atomic obligations | Freeze tests → implement → verify | T-06 | reviewed |  | gpt-6-astra |
| T-08 | Deploy reference skills and verify the measured reduction | Freeze tests → implement → verify | T-07 | reviewed |  | gpt-6-astra |

## Execution Strategy

Run one leaf at a time in dependency order. Do not rewrite the baseline after its commit; record its full identity and station the measurement revision before adding proof documents.
Keep the test checkpoint separate from implementation. The coordinator alone applies shared state, knowledge and Git updates.

## Decomposition Decisions

| Subtask | Decision | Signals | Rationale |
|---------|----------|---------|-----------|
| T-01 | leaf | S1=3, S2=1, S3=1, S4=false, S5=1 | One independently verified acceptance boundary, with the preceding leaf providing its governed inputs. |
| T-02 | leaf | S1=3, S2=1, S3=1, S4=false, S5=1 | One independently verified acceptance boundary, with the preceding leaf providing its governed inputs. |
| T-03 | leaf | S1=3, S2=1, S3=1, S4=false, S5=1 | One independently verified acceptance boundary, with the preceding leaf providing its governed inputs. |
| T-04 | leaf | S1=3, S2=1, S3=1, S4=false, S5=1 | One independently verified acceptance boundary, with the preceding leaf providing its governed inputs. |
| T-05 | leaf | S1=3, S2=1, S3=1, S4=false, S5=1 | One independently verified acceptance boundary, with the preceding leaf providing its governed inputs. |
| T-06 | leaf | S1=3, S2=1, S3=1, S4=false, S5=1 | One independently verified acceptance boundary, with the preceding leaf providing its governed inputs. |
| T-07 | leaf | S1=3, S2=1, S3=1, S4=false, S5=1 | One independently verified acceptance boundary, with the preceding leaf providing its governed inputs. |
| T-08 | leaf | S1=3, S2=1, S3=1, S4=false, S5=1 | One independently verified acceptance boundary, with the preceding leaf providing its governed inputs. |

The chosen boundaries isolate syntax, graph analysis, evidence, baseline, reports, two rule families and deployment proof. A single rule-and-tooling leaf would prevent an independent baseline. A finer split would add stack boundaries without separating acceptance responsibilities.
