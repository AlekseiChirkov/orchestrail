# Word statistics in three changes

This synthetic example is a hand-authored reference result of a correct run; not produced by a model run.
The public [flat case](../../../tests/golden/cases/flat/) supplies the data for the
`spec-run` reference workspace. No private session, customer data or usage measurements are included.

Start with the [specification](spec.md) and [plan](discovery/plan.md).
Follow one input, `Red, blue RED`, through the three changes.

1. [Tokenize](discovery/T-01-tokenize-words/description.md) produces `["red", "blue", "red"]`.
2. [Count](discovery/T-02-count-words/description.md) combines both spellings of red.
3. [Rank](discovery/T-03-rank-words/description.md) returns `[("red", 2)]` when the limit is one.

The [final state](state-after-execution.md) records the test and implementation commits.
Compare the [sample pull requests](pull-request.md) with the [step summary](run-log-summary.md).
Each red test precedes its implementation. The log supplies no reliable duration, token or cost data.

## Reproduce the checks

From a full checkout with the [host prerequisites](../../USAGE.md), run
`python3 -I scripts/check-example.py`. It independently rebuilds the recorded and current
committed sources, compares each copied byte and projected event, checks the
[paths and digests](provenance.json) and scans for private data patterns.
The [offline suite](../../../tests/golden-runs.py) separately tests the reference behavior.
