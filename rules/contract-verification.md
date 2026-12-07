---
description: Scoped verification — coverage, checks, reuse, records and recheck
load: on-demand
---

## Review procedure

Availability: use the scoped-verification helper only when ORCHESTRAIL_HOME is set, the helper is readable and its version subcommand exits 0, and only when every file of the review lies in the git work tree of --work; the checks resolve to its local runbook and working directory, and wrapping preserves every check’s authorization and native controls. Otherwise follow full review and append the verification none entry with its reason.
Order: run every defined check with run --reuse, then prepare, review and record. After publication, write the leaf or composite verdict or upsert the task review section. The task review record carries a null verdict. Append the verification entry last. Never run build. When the caller owns publication, return the draft for the coordinator handoff.
Obligations: every obligation prepare lists ends verified, carried, unverified or failed; only verified or carried counts as met.
Checks: with or without the helper, a defined test, lint or typecheck check that exits non-zero is a finding of at least important severity naming that check; a defined check that cannot start, is ended by a signal or loses its captured output is a blocker: set blocker:, write no verdict, append the none entry with reason blocked, and stop.
Mutation: compare working-tree inputs before and after each check, using receipt tree digests or native path, mode and byte snapshots. Before publishing a result, confirm each required check still matches the current inputs. After the first change, refresh stale results and repeat affected inspection. Execute any check at most twice. A second input change in the same review or a result that stays stale blocks the review with no verdict and no further launch.
Record: the review publisher runs record before writing a verdict. Correct or widen a refused draft once. On a second refusal, finish in full scope using the fallback procedure.
Fallback: use a full review. Retain current check evidence. Execute a check through its permitted native path after a verified preflight refusal before any check launch attempt. Block on a known start error or a possibly started check without usable evidence. On record conflict read the latest publication and leave it intact.
Handoff: return the draft and state delta when the caller owns publication. The caller checks the pinned review identity and workspace, saves the draft, and records before applying the delta. One fresh reviewer may correct a refused draft.
Tier: the only verification tier is standard; any other tier needs a recorded owner decision backed by an independent comparison.

Use permitted capture with the resolved runbook when available, otherwise execute directly.
A known `start-error` blocks even with `started: false`; incomplete checks or possibly
started checks with no usable outcome block without replay. Native snapshots cover tracked
and non-ignored input paths, modes and bytes outside the task directory in every command
worktree. With no Git worktree, snapshot review and command directories natively; an
unverifiable snapshot proves no current result. On conflict resume the latest persisted
state without a competing draft or marker. Use full review on `ORCHESTRAIL_SCOPED_VERIFICATION=off`;
otherwise invoke `python3 -I "$ORCHESTRAIL_HOME/scripts/scoped-verification.py"`.

## Reviewer inputs

Reviewer inputs: read all obligations, the complete change manifest, the scoped paths in full, judged evidence paths, test files, TDD notes and any prior record. Keep the Implementer's reasoning, report and self-assessment outside review.

## Reuse

Reuse: only the helper decides reuse, for identical inputs; a refused, damaged or conflicting receipt means the check runs again.
Declaration: list a check in reusable: only when the receipt captures every material input. Run checks that depend on unaccounted tools, ignored files, clocks, randomness or external services fresh.

## Recheck

Recheck: give each open prior finding exactly one outcome. In finding-led scope review all fix-diff paths and listed obligations; carry only carry-eligible obligations.
Expansion: use the full scope when prepare requires it or when any fix-diff path changes an interface or a shared invariant or has unknown impact; you may widen, never narrow.
Merged results: review a composite in full on its current combined tree; a child's verdict never stands for it.
