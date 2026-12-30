## Goal
Offer the three decisions as optional local commands while every existing operation and the full reading route keep their behavior.

## Context
- Dependencies: T-01, T-02, T-03 (modules, suites and frozen interfaces)
- Constraints: Python 3.11 standard library with annotations. Synthetic, offline fixtures without waiting. English files without planning identifiers. The exact shapes and reason codes are in the parent state under Solution Design → Decision.
- Reason: Live files, exit codes, shared engines and guidance are accepted together after the decisions exist.
- Exclusive resources: none

Off-limits: No change to mandatory loads, full packet consumption or direct reading of modified files. No index, cache, durable store or additional access grant. No network, live activation, paid run, deployment or edit of installed copies. No new check in the frozen validator inventory.

## Scope
- **In scope:** `evidence query`, the live source, the `boundary` and `reads` commands, exit codes, suite registration, workflow reference, guide, rollback comparison and end-to-end checks.
- **Out of scope:** Calls that a workflow must make, recall logic of later specifications, a generated grant, deployment.
- **Target files:** scripts/measure-context.py, scripts/context-pack.py, scripts/context-pack.sh, scripts/check-context-query.py, scripts/check-context-boundary.py, scripts/check-context-reads.py, scripts/test-set.json, scripts/check-run-tests.py, scripts/README.md, workflows/context-pack.md, docs/CONTEXT-REQUESTS.md, docs/USAGE.md, docs/README.md, docs/reference/commands.md, docs/reference/manifest.json

## Steps
1. Before changing an engine, pin standard output and exit codes of the existing meter operations, including `evidence make`, `evidence verify` and `coverage` with both values of `--phase`, a `coverage_comparison`, invalid input (2) and a missing transform (3), and of `check`, `build`, `packet`, `verify` and `basis` on one synthetic root.
2. Add `query` as a third operation of `evidence` with the required `--input` and optional `--root`, `--work` and `--task`. Load `scripts/context_query.py` in this branch only, as `coverage_transform` does, and read the input with the limit and strict JSON of `read_coverage_input`. `query` has no `--phase` and refuses the two coverage records as malformed input.
3. Implement an own live source with `open_beneath`, the state comparison of `evidence_scope` and the existing heading functions. `LiveReader` stays unchanged and is not used, because it needs an instruction tree and keeps the first bytes. Refuse run logs with `run_log_path`. Use the existing `source_revision` for the revision. Resolve links completely and answer null when the resolved path leaves its base. Add no new subprocess call.
4. Map complete and page to exit code 0, fallback and denied to 1, invalid to 2, and a missing module, a missing interpreter or an internal error to 3. Print one JSON record with 0, 1 and 2, and nothing on standard output with 3. Print nothing on standard error for denied.
5. Add `boundary` and `reads` to `scripts/context-pack.py` through the table `MODULE_COMMANDS`, used directly after the disable switch and before `arguments`. Each handler loads its module by path. Implement `live_digest` with the existing regular file reader, which refuses links. Name both commands in the launcher usage line.
6. Run a real failing command through `scripts/capture-output.py` in a temporary repository and retrieve its hidden diagnostic with the returned arguments.
7. Register the three suites in `scripts/test-set.json` and in `ADDED_UNITS` and the starting values of `scripts/check-run-tests.py`, in the order query, boundary, reads after the last unit, which is `obligation-coverage` on the present base.
8. Add the section `## Supplemental lookup` to `workflows/context-pack.md` between Sources and Step 1, without a stop line, table row, front matter or invocation change, and end it with the fixed last line of the decision. Say that the coordinator runs `boundary` and gives a reviewer only `reviewer_view`. Write `docs/CONTEXT-REQUESTS.md` and link it. In `docs/USAGE.md` add lines only below the pinned identity line 289, in the packet section and after the paragraph about `coverage`.
9. Run `scripts/gen-docs.py --check`. Only if it reports a difference, regenerate the two reference files with `--write`.
10. Compare full reading, targeted reading and `ORCHESTRAIL_CONTEXT_PACKETS=off` on the same fixture, and compare the digests of all inputs before and after.
11. Add one case to `test_damaged_grant_denies` in `scripts/check-context-query.py`: a grant that lists an unsafe path beside the needed ones is denied. It passes on the present code. Prove it by removing the check in a copy.
12. State three limits in the guide: outcome and capture status come from the reference that the caller gives and are not compared with the manifest; a cursor with a deliberately replaced file digest equals a genuine cursor of the new file; the cursor holds the digest of the whole file even when the grant does not list `content_digest`. Turn an exception of the live source into exit code 3 without standard output.
13. State three more limits in the guide: a mandatory file that was delivered in several pages does not count as read; a conclusion written into the text of a fact, or a link to a file with the conclusion of the author, is shown to the reviewer, because the creator of the item answers for its content; the coverage record is copied without a new live check, so create it directly before the boundary check. State also that the reviewer view belongs to the named `reviewer` of the handoff: the check does not compare that name with the caller, so a second reviewer needs a handoff of their own. Print only the message of a refusal and never its cause, because the cause can quote a refused value.
14. State the limits of the read diagnosis in the guide: what a receipt proves, that only a transfer proves the bytes, and that packet deliveries are left out. Say also that a change between two reads is seen only through a read of the same path and range, and that a missing transfer ID of one read can hide that two reads shared one delivery. Add two paths that differ only in letter case to the lookalike paths of `scripts/check-context-boundary.py`.

## Acceptance Criteria
- A run with one optional lookup and a run without it print the same mandatory rows for the same packet and direct reads. (covers: AC-01)
- Pages of `evidence query` over a real multibyte file with CRLF and a nested heading join to the exact file bytes, using only the printed cursors. (covers: AC-02)
- `boundary` rejects a receipt after an uncommitted edit of a neighboring prohibition in a real file, and restoring the bytes gives the first output again. (covers: AC-03)
- Replacing the grant file between two pages prints exactly the denied record with exit code 1 and an empty standard error. (covers: AC-05)
- A failed command whose diagnostic lies outside the preview prints its outcome through the query, and the returned reader arguments retrieve the diagnostic. (covers: AC-06)
- A forbidden existing file, an absent file outside the root and a link that escapes the root print identical bytes, exit codes and standard error. (covers: AC-10)
- Three optional unchanged reads and one mandatory continuation passed to `reads` print two candidates and one exclusion, and all input files keep their digests. (covers: AC-12)
- The printed record equals the direct call with the same inputs except the transfer identity and time. (covers: interface:targeted-query)
- The live source fulfills the protocol for internal links, special files, a file changed during the call and headings in code fences. (covers: interface:query-source)
- The printed boundary record equals the direct call with live digests. `live_digest` gives null for a missing base, a link, a directory and a missing file. (covers: interface:context-boundary)
- The printed read assessment equals the direct call. (covers: interface:read-pairs)
- All pinned operations keep identical standard output and exit codes, also with engines copied without the new modules, and the disable switch returns 4 for both new packet commands. Role packets have equal bytes before and after both commands.

## Test Plan
- **Level:** integration, contract
- **Quick command:** `python3 -I -B scripts/check-context-query.py` (run the boundary and reads suites the same way, and `python3 -I scripts/check-run-tests.py DeliveredDefinitionTest`, all together below 30 seconds)
- **Scenarios:**
  - AC-01 → A run with one optional lookup and a run without it print the same mandatory rows for the same packet and direct reads.
  - AC-02 → Pages of `evidence query` over a real multibyte file with CRLF and a nested heading join to the exact file bytes, using only the printed cursors.
  - AC-03 → `boundary` rejects a receipt after an uncommitted edit of a neighboring prohibition in a real file, and restoring the bytes gives the first output again.
  - AC-05 → Replacing the grant file between two pages prints exactly the denied record with exit code 1 and an empty standard error.
  - AC-06 → A failed command whose diagnostic lies outside the preview prints its outcome through the query, and the returned reader arguments retrieve the diagnostic.
  - AC-10 → A forbidden existing file, an absent file outside the root and a link that escapes the root print identical bytes, exit codes and standard error.
  - AC-12 → Three optional unchanged reads and one mandatory continuation passed to `reads` print two candidates and one exclusion, and all input files keep their digests.
  - targeted-query → The printed record equals the direct call with the same inputs except the transfer identity and time.
  - query-source → The live source fulfills the protocol for internal links, special files, a file changed during the call and headings in code fences.
  - context-boundary → The printed boundary record equals the direct call with live digests. `live_digest` gives null for a missing base, a link, a directory and a missing file.
  - read-pairs → The printed read assessment equals the direct call.
  - Boundary → All pinned operations keep identical standard output and exit codes, also with engines copied without the new modules, and the disable switch returns 4 for both new packet commands. Role packets have equal bytes before and after both commands.
- **Edge cases:** missing, empty, oversized and special input file, duplicate JSON key, missing module file, coverage input given to the query, too deeply nested input, run log as source, absent task base, path with ` → `, internal link to an authorized and to an unauthorized file, link replaced between both checks, file outside a Git repository, two equal calls, switch value other than empty or on

### Deferred to the final check of the specification
Full contract validator, `scripts/check-context-tiering.py`, `scripts/check-context-pack.py`, `scripts/check-obligation-coverage.py`, `scripts/check-capture-output.py`, `scripts/check-run-tests.py`, `scripts/check-lint-instructions.py`, `scripts/check-deploy-skills.py`, `scripts/check-scoped-verification.py`, the generated reference check and the three new suites on Python 3.12. Run them once after all leaves and report them as not run until then.
