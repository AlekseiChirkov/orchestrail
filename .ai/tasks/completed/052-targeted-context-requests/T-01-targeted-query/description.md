## Goal
Decide one bounded request for an exact section or captured output range, with safe pages, fixed refusal reasons and denials that reveal nothing.

## Context
- Dependencies: none
- Constraints: Python 3.11 standard library with annotations. Synthetic, offline fixtures without waiting. English files without planning identifiers. The exact shapes and reason codes are in the parent state under Solution Design → Decision.
- Reason: Access, exact bytes and continuation form one security boundary that fails as a whole.
- Exclusive resources: none

Off-limits: No change to mandatory loads, full packet consumption or direct reading of modified files. No index, cache, durable store or additional access grant. No network, live activation, paid run, deployment or edit of installed copies. No new check in the frozen validator inventory.

## Scope
- **In scope:** Request, grant and cursor validation, authorization order, direct unique heading lookup, page boundaries, fallback, invalid and denied results, capture references, the second check before output.
- **Out of scope:** Opening files, the command line, receipts at handoff, repeated reads, registration and documentation.
- **Target files:** scripts/context_query.py, scripts/check-context-query.py

## Steps
1. Add `scripts/context_query.py` with the `QuerySource` protocol and `query(request, source, observe)`. Reuse the JSON primitives of `scripts/usage_telemetry_contract.py` as `scripts/retro_delivery.py` does. Open no file in this module.
2. Validate the request completely before any call of the source. Report malformed input, an unknown version and a damaged cursor as invalid. Split only the heading at ` → `, never a path.
3. Load the grant and compare its digest, caller, role, fields and exact paths. Resolve the target, every dependency and every rule path. Any failure or uncertainty returns only the denied status, before `read` is called once.
4. Compare the cursor with the authorization scope, the epoch and the remaining request in this order.
5. Read each file once, then check the pinned file, rules, dependencies and heading matches in the fixed order of the decision.
6. Cut the page at the byte limit, move back to a character start and never between CR and LF. Return invalid when the page cannot advance.
7. Handle an `OUTPUT` reference: keep its outcome visible and return the exact arguments of the existing capture reader for the authorized range.
8. Repeat grant, path resolution and reads immediately before output and compare them with the first pass. Call `observe` only when bytes are returned.
9. Write `scripts/check-context-query.py` with an in-memory source that counts and records its calls. Load the heading functions of `scripts/measure-context.py` for the `sections` answer.

## Acceptance Criteria
- An authorized section with multibyte characters, CRLF line endings and a nested heading, read with byte limits from 4 to its full size, yields consecutive ranges whose joined bytes and count equal the source section. (covers: AC-02)
- An indexed request, a missing or repeated heading, an unknown dependency list and a missing dependency each return fallback with its fixed reason and the next steps `direct_search` and `full_governing_contract`, without source text. (covers: AC-04)
- An unreadable grant on the first request, and a grant changed between two pages or between the first and second check of one call, return exactly the denied status. (covers: AC-05)
- A reference with `exit:1` returns the outcome, the error `command_failed` and reader arguments for the authorized range. Without a grant for this artifact the result is denied. (covers: AC-06)
- After a valid first page, a changed byte anywhere in the file returns fallback `source_changed` with `discard_partial` true, without content, range or cursor. (covers: AC-09)
- A forbidden path, an absent path outside the root, a path with `..` and an unverifiable link give identical results, and the source records no `read` call. (covers: AC-10)
- A direct request without any index returns the first bytes of the unique heading outside code fences. (covers: AC-11)
- `query` returns one of the five statuses with exactly the fields of the decision, and equal inputs give equal results except the transfer identity and time. (covers: interface:targeted-query)
- The query works with any object that fulfills the five methods of the protocol, and the suite proves the call order grant, resolve, read. (covers: interface:query-source)

## Test Plan
- **Level:** unit, contract
- **Quick command:** `python3 -I -B scripts/check-context-query.py` (target below 5 seconds)
- **Scenarios:**
  - AC-02 → An authorized section with multibyte characters, CRLF line endings and a nested heading, read with byte limits from 4 to its full size, yields consecutive ranges whose joined bytes and count equal the source section.
  - AC-04 → An indexed request, a missing or repeated heading, an unknown dependency list and a missing dependency each return fallback with its fixed reason and the next steps `direct_search` and `full_governing_contract`, without source text.
  - AC-05 → An unreadable grant on the first request, and a grant changed between two pages or between the first and second check of one call, return exactly the denied status.
  - AC-06 → A reference with `exit:1` returns the outcome, the error `command_failed` and reader arguments for the authorized range. Without a grant for this artifact the result is denied.
  - AC-09 → After a valid first page, a changed byte anywhere in the file returns fallback `source_changed` with `discard_partial` true, without content, range or cursor.
  - AC-10 → A forbidden path, an absent path outside the root, a path with `..` and an unverifiable link give identical results, and the source records no `read` call.
  - AC-11 → A direct request without any index returns the first bytes of the unique heading outside code fences.
  - targeted-query → `query` returns one of the five statuses with exactly the fields of the decision, and equal inputs give equal results except the transfer identity and time.
  - query-source → The query works with any object that fulfills the five methods of the protocol, and the suite proves the call order grant, resolve, read.
- **Edge cases:** empty, malformed, duplicate and unknown-version input, limit 1 before a multibyte character or CRLF, limit equal to and above the section size, section at the end of a file without a final newline, file that is not UTF-8, cursor of another caller, role, epoch or request, altered cursor payload, denied dependency, output reference with partial capture, source changed between both checks, two equal requests with different transfer IDs

### Deferred to the final check of the specification
Everything outside the quick command: the full contract validator, `scripts/check-context-tiering.py`, `scripts/check-context-pack.py`, `scripts/check-obligation-coverage.py`, `scripts/check-run-tests.py` and this suite on Python 3.12. The suite is registered by the integration leaf, so the completeness check of the test runner fails until then. Report these as not run.
