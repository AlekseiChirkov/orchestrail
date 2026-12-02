---
description: Verify source guidance before model selection.
load: on-demand
---

## Source guidance

Resolve the configured or already-verified source root before reading selection guidance.
Prefer `ORCHESTRAIL_HOME`; otherwise set invocation-local `SOURCE_ROOT` to an already-known,
verified absolute checkout path. This is not a new persistent configuration. Never infer
a source root from CWD or an installed skill's relative links. Use the same source root
for the helper, its siblings and `$SOURCE_ROOT/docs/MODEL-CATALOG.md`. Repository-relative
guide links below are conveniences for source readers; installed skills must use that
verified absolute path. The read-only preflight checks files and schema/rubric sections;
the caller remains responsible for the provenance of the configured or known checkout.



Missing source, helper, guide, schema or rubric makes guidance unavailable; preserve
session/plan/catalog and return through the caller's conservative unavailable path.
Never infer missing scores, schema, rubric or refresh candidates from memory or CWD.
Run this preflight before scoring, resolving or refresh research. An unusable prior
catalog does not block explicit refresh recovery when this required guidance is available.
Unavailable guidance never waives explicit-request eligibility or worker-role boundaries.
