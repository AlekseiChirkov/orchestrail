# Preserve a replacement retired skill file

## Goal

Retired skill cleanup preserves a same-directory replacement and reports the literal spelling of a preserved unowned skill file.

## Context

- Dependencies: T-07-fix-retirement-verification-fixtures.
- Reason: Independent task review reproduced a file replacement after digest verification. The held directory stays valid. An unowned case alias also received a synthetic uppercase diagnostic.

## Scope

In scope: a final file-identity check at deletion and observing the exact diagnostic filename.

Out of scope: replacing the deployment journal, changing ownership authority, live installation and unrelated filesystem changes.

Target files: scripts/deploy-skills.py, scripts/check-deploy-skills.py

## Steps

1. Observe the same-directory file replacement and exact filename regression from isolated fixtures.
2. Compare verified file identity at the deletion boundary while retaining existing path, journal and directory guards.
3. Use the observed directory entry name for preserved objects and verify original coverage.

## Acceptance Criteria

- A different file replacing the verified owned file in the held directory after its digest check survives with a safety diagnostic.
- An unowned lowercase skill filename on a case-insensitive volume is preserved and reported with its actual spelling.
- Exact proven existing retirement and retry continue to pass.

## Test Plan

- **Level:** integration
- **Scenarios:** deterministic file replacement, literal lowercase diagnostic and unchanged supported retirement.
- **Edge cases:** pathname reuse, matching directory descriptor and case-insensitive aliases.
