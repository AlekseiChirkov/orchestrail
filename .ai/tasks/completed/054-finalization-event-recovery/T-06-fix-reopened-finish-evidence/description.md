## Goal
Register a second finish of a reopened task from its retained evidence, and never hide a finish because of the spelling of a checkout path.

## Context
- Dependencies: T-05 (the reviewed observer, hints and guide)
- Constraints: Python 3.11 standard library with annotations. Synthetic, offline fixtures. English files without planning identifiers. The stored files, the policy format and the result shapes stay as they are, except for one new cause where the design allows a cause.
- Reason: A reopened specification gets its worktree path again, so both finishes share one journal name. After both cleanups the pass offers two archives, and the proof refuses them because they differ, although the accepted finish names the digest of one of them. A checkout listed through a symbolic link gives another journal name, so its finish is missing without a message. The guide does not say when a reopening must be registered.
- Exclusive resources: none

Off-limits: No weaker proof and no choice by time, order or name of an archive. No registration without the complete evidence. No change to finalization, delivery or cleanup. No repair and no rewriting of the owner policy. No weaker existing test. No new check in the frozen validator inventory. No activation, network, deployment, live data or edit of installed copies.

## Scope
- **In scope:** The choice of the archived journal in the proof, the check of listed checkout paths, their tests and the guide sections about sources, corrections and limits.
- **Out of scope:** New policy fields, new commands, the registry and the assignment sweep.
- **Target files:** scripts/retro_closure.py, scripts/retro_observer.py, scripts/check-retro-closure.py, scripts/check-retro-observer.py, docs/FINALIZATION-EVENTS.md

## Steps
1. Add failing tests for two finishes at one place with two cleanup archives: for a response, a hint and a delivery receipt, in both orders of the archives, for the older and the newer finish.
2. Choose the archived journal whose digest is the revision of the accepted finish. Refuse when no archive has it. Keep every other comparison of the proof.
3. Add failing tests for a listed checkout whose path is not physical: a link as last part, a link in a parent, and a link that leads to a second entry of the same checkout.
4. Name such a checkout as a visible gap or refuse the policy, whichever the design already uses for an unusable checkout. A pass over it never ends as complete, `check` names it too, and the relay still changes no output. A checkout that no longer exists keeps its present treatment.
5. Say in the guide: the path must be physical and how to print it, a reopening must be registered by a pass before the next finish, the way out for an owner who is late, and that an entry in `closures` can be removed once its finish is registered. Correct the sentence about the lost hint if it is still not exact.
6. Test the steps for a late owner as the guide states them.

## Acceptance Criteria
- After two finishes of a reopened task at one place and the cleanup of both, a retained response, hint or receipt with its own archive is registered as the right generation, for any order of the archives. (covers: AC-06)
- An archive with another digest never proves a finish, and without the right archive the finish stays visible as unresolved. (covers: AC-06)
- A listed checkout whose path is not physical is named by a pass and by `check`, and neither ends as complete. (covers: interface:observer-pass)
- The relay gives byte-identical output and its exit code for such a checkout. (covers: AC-09)
- The guide gives the order for a reopening and the steps for a late owner, and these steps work as written.
- All existing tests pass without a changed assertion.

## Test Plan
- **Level:** integration, contract
- **Quick command:** `python3 -I -B scripts/check-retro-observer.py`
- **Scenarios:**
  - AC-06 → After two finishes of a reopened task at one place and the cleanup of both, a retained response, hint or receipt with its own archive is registered as the right generation, for any order of the archives.
  - Wrong archive → An archive with another digest never proves a finish, and without the right archive the finish stays visible as unresolved.
  - observer-pass → A listed checkout whose path is not physical is named by a pass and by `check`, and neither ends as complete.
  - AC-09 → The relay gives byte-identical output and its exit code for such a checkout.
  - Guide → The guide gives the order for a reopening and the steps for a late owner, and these steps work as written.
- **Edge cases:** two archives with equal bytes, an archive that is damaged or a link, three finishes at one place, an archive of another task, a policy that lists the physical and the linked path, a removed checkout below a linked parent
