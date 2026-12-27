---
description: Preview local changes without starting the ordinary workflow.
load: on-demand
---

## Dry-run contract

1. **Reads.** Any project file and read-only git commands (`status`, `log`, `diff`, `show`,
   `rev-parse`, `ls-files`, `for-each-ref`) are allowed.
2. **No writes.** Use `GIT_OPTIONAL_LOCKS=0` for read-only Git commands. Project files, `.ai/`, task state, the index, branches, tags, stashes,
   commits, the project registry, deployed files and the model catalog stay unchanged;
   nothing is pushed and no pull request is created.
3. **Telemetry only.** The only write exception is optional, best-effort run-log telemetry
   under the workflow's own `--pipeline` value when it already logs runs: `run-start`, one
   `--step dry-run --outcome skipped --note approximate`, `run-end --outcome completed`. A dry
   run nested under a parent run logs nothing of its own.
4. **No execution.** No test, build, lint or project command runs; no sub-agent or
   additional model is started; no web request is made.
5. **Report.** The report has the headings `Inputs read`, `Would write`, `Would run`,
   `Uncertain`, `Next command`.
6. **Uncertain.** A step whose outcome needs execution, an unanswered question or an
   unavailable input is listed under `Uncertain` with its reason; questions are not asked.
7. **No resume state.** A dry run leaves nothing that a later resume reads.
