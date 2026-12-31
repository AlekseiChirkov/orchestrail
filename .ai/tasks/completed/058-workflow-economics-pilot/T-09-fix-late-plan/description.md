## Goal
Withhold support when work was observed before its plan was frozen, and keep the frozen content equal between the revisions of a series.

## Context
- Dependencies: T-08 (harm under a soft safeguard)
- Constraints: Python 3.11 standard library with annotations. Exact integers and Fraction for every amount, rate and bound. Synthetic, offline fixtures that do not depend on the clock. English files without planning identifiers. The rules of the recorded design stay as they are except for the change named here.
- Reason: All costs and decisions are from 3 March. With the plan of 1 March the series is `inconclusive` because of its delay limit. A second revision that is frozen on 8 March and only raises the limit gives `local_only` without a flag. The specification freezes scope and safety controls before observations.
- Exclusive resources: none

Off-limits: No trial, model call, paid run, network access, live data, deployment or edit of installed copies. No change to `scripts/testing_pilot.py`, `scripts/golden-eval.py`, `scripts/retro_delivery.py`, `scripts/retro_delivery_report.py`, `scripts/obligation_coverage.py` or to existing golden methods. No weaker existing test: a correction of a test needs a stated reason. No new check in the frozen validator inventory.

## Scope
- **In scope:** A flag for work before the freezing time, a digest of the frozen content in the report, its comparison between saved revisions, the guide.
- **Out of scope:** Proof of the real freezing time, which only the verifier of the plan authority can give.
- **Target files:** scripts/economics_view.py, scripts/economics_protocol.py, scripts/economics_decision.py, scripts/workflow-economics.py, scripts/check-economics-report.py, scripts/check-economics-protocol.py, scripts/check-economics-decision.py, docs/WORKFLOW-ECONOMICS.md

## Steps
1. Add failing tests: every kind of record of an assignment (attempt cost, decision, coverage record, outcome, event, repeat) with a time before `frozen_at`, and the reproduction with a raised limit and with `hard` set to false.
2. Any such work gives one flag that withholds support. Costs of the whole trial, its investment and the calibration may be older, and the guide says so.
3. A correction revision keeps the first `frozen_at` and the frozen content. Add `frozen_digest` to the report: the digest of the plan without `revision` and `authority`. The command refuses a later revision whose `frozen_digest` or `frozen_at` differs from the saved predecessor with one fixed code. First show from the design whether any recorded use needs another frozen content within one series; if so, stop and report it.
4. State as a limit that a pure view cannot know when a plan was really frozen, that a changed content with the old date is found only by the verifier of the authority or by comparing `frozen_digest`, and that `limits.max_attempts` is recorded and not enforced.

## Acceptance Criteria
- Work observed before the freezing time of its plan gives a flag and never support, for each kind of record. (covers: AC-19)
- A later revision with the first freezing time and equal frozen content keeps its outcome when only late evidence was added. (covers: AC-12)
- The command refuses a later revision with another frozen content or freezing time and leaves the saved one unchanged. (covers: AC-12)
- `validate_savings_view` refuses a finished report whose flag, freezing time and digest contradict each other as far as the report shows them. (covers: interface:savings-view)
- All existing tests pass. Every changed assertion is named with its reason.

## Test Plan
- **Level:** unit, integration, contract
- **Quick command:** `python3 -I -B scripts/check-economics-report.py`
- **Scenarios:**
  - AC-19 → Work observed before the freezing time of its plan gives a flag and never support, for each kind of record.
  - AC-12 → A later revision with the first freezing time and equal frozen content keeps its outcome when only late evidence was added.
  - AC-12 → The command refuses a later revision with another frozen content or freezing time and leaves the saved one unchanged.
  - interface:savings-view → `validate_savings_view` refuses a finished report whose flag, freezing time and digest contradict each other as far as the report shows them.
- **Edge cases:** a record at exactly the freezing time, a record without a known time, an investment before the plan, a repeat requested later, two revisions back, other time notations of the same instant
