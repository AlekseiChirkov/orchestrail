# InvestAI testing pilot · 20 December 2026

**Ordinary InvestAI and the enabled method each detected all six serious faults.
BMAD with TEA detected five.** The one miss exposed a gap in how the tests
checked a batch deadline. The enabled method showed no additional protection
over ordinary testing on this panel. Two full-risk tasks and incomplete effort
measurements support no wider rollout. Short performance remains unmeasured.

## Matched comparison

One task required safe rejection of invalid financial planning increments.
The other required a batch worker under load to stop admitting work when its
time budget expired. The load test queued 10,000 jobs with a virtual budget
of 128 seconds and one second per job. An independent evaluator froze both briefs, the public
interfaces, healthy references, six mandatory faults, acceptance criteria and
budget before authors began. Each risk class had three serious faults.

All arms used isolated copies of the same InvestAI backend at
`5d3f605412eef178ec742a67a63adc794ac1a843`, synthetic inputs, Python 3.13.18
and pytest 9.0.2 on macOS arm64. Each arm had one author, one independent
reviewer, 3,600 seconds for both tasks, up to two repair rounds per phase and
45 seconds per pytest invocation. Authors and reviewers independently chose
full testing for both tasks. They reviewed failing tests (RED) before code
changes and reviewed passing results (GREEN) before provisional acceptance.

- **Ordinary** followed InvestAI selection 1.0 and its existing review process.
- **Enabled** added testing methods v1 at
  `c63dee60d95fe1ed807756b7a913ad541869d9f4`. The coordinator retried setup
  after missing specification headings, collected tests and captured native RED
  results. An independent session approved the evidence before implementation.
  Validation, healthy runs, isolated fault checks and a GREEN rerun followed.
- **BMAD** used installed BMAD 6.12.0 Build in oneshot mode and TEA 1.27.2
  for design, acceptance tests and review. The team used the manual fallback
  for sequential backend work, with the coordinator arranging independent review.
  The team skipped TEA's API and browser scaffolding step and expressed the
  checks as executable backend assertions. After the reviewer requested
  operational test changes, the coordinator reran RED on the revised tests.

For ordinary and BMAD the coordinator repeated the authors' RED and GREEN
runs. The recorded times include setup retries, planning, review, rework and
reruns. No hosted provider or live service ran.

## Frozen results

The evaluator verified the sealed submissions against the same healthy and
faulty references. A detection required a healthy pass and failure of the
implicated assertion on the fault. All six submissions also passed the 30
existing controls in their respective copies. Tests and runtime below cover
only the new focused healthy suite. Guarantees count each distinct asserted
outcome once across parameter variations, excluding prior controls.

| Risk | Arm | Healthy | Detected | Missed | Serious misses | False failures | Inconclusive | Accepted | Seconds | Tokens | Tests | Guarantees | Runtime (s) | Routing errors |
| --- | --- | --- | ---: | ---: | ---: | ---: | ---: | --- | ---: | --- | ---: | ---: | ---: | ---: |
| Financial | Ordinary | Pass | 3 | 0 | 0 | 0 | 0 | Yes | 135 | Unknown | 21 | 14 | 0.051 | 0 |
| Financial | Enabled | Pass | 3 | 0 | 0 | 0 | 0 | Yes | 219 | Unknown | 48 | 13 | 0.056 | 0 |
| Financial | BMAD | Pass | 3 | 0 | 0 | 0 | 0 | Yes | 239.5 | Unknown | 51 | 14 | 0.063 | 0 |
| Operational | Ordinary | Pass | 3 | 0 | 0 | 0 | 0 | No | 135 | Unknown | 12 | 10 | 0.184 | 0 |
| Operational | Enabled | Pass | 3 | 0 | 0 | 0 | 0 | No | 219 | Unknown | 11 | 10 | 0.212 | 0 |
| Operational | BMAD | Pass | 2 | 1 | 1 | 0 | 0 | No | 239.5 | Unknown | 10 | 9 | 0.203 | 0 |

The panel confirmed **17 of 18 detections**. The BMAD suite checked expiry
at the deadline but missed admission after an overrun. A worker could
continue draining the backlog after exhausting its budget. Ordinary and
enabled tests caught that defect. Their allocated operational times were
104.5 and 20.5 seconds lower than BMAD's respectively. These differences
reflect the equal split of paired work. The incremental labor and token cost
of the specific protection remain unknown.

The evaluator confirmed the miss at 02:16:28 UTC, classified it as a local
test-design error and suspended operational acceptance across all arms.
Although all six submissions had provisional reviewer approval, only financial
work remained accepted at the common decision at 02:16:50 UTC. The selection
rule stayed unchanged.

## Effort at the common decision

Seconds measure wall time from paired intake through independent arm review,
counted once and allocated equally between tasks above. Each ratio divides
the entire arm time, including unaccepted work, by accepted tasks. The last
column measures intake through the common decision and includes waits for
other arms in the sequential run. Shared panel preparation took 116 seconds
and evaluation took 90 seconds. Evaluation is already in the last column.

| Arm | Accepted | Seconds | Seconds per accepted | Tokens | Tokens per accepted | Including waits (s) |
| --- | ---: | ---: | ---: | --- | --- | ---: |
| Ordinary | 1 | 270 | 270 | Unknown | Unknown | 1279 |
| Enabled | 1 | 438 | 438 | Unknown | Unknown | 1009 |
| BMAD | 1 | 479 | 479 | Unknown | Unknown | 570 |

## Recovery and limitations

At 02:18:22 UTC the evaluator lifted the operational hold after a separate
66-second recovery, including 1.016 seconds of pytest runtime. All 11 amended
healthy tests passed. Independent verification confirmed that a new assertion
checking the exact calls detected both the original fault and a fresh
representative fault. The frozen scores stand.

After recovery, ordinary and enabled each had two accepted tasks at 135 and
219 seconds per acceptance respectively. BMAD retained one acceptance.
Charging the repair to BMAD brings its elapsed effort to 545 seconds for that
acceptance. Shared panel overhead remains separate.

All roles inherited session defaults without overrides. Actual model versions,
reasoning settings, token usage and active labor were unavailable. This limits
comparability and prevents a cost-effectiveness conclusion. The observation
window ran from acceptance to the common evaluation close in isolated copies.
There was no deployment, production exposure or later observation of escaped
defects. Wider adoption would require representative follow-up work, separate
short-eligible tasks, comparable effort measurements and an owner decision.
