# Retire managed legacy skill files and project links

## Goal

Managed skill reconciliation removes only digest-owned obsolete skill files and exact retired project links.

## Context

- Dependencies: none. Upgrade and link reconciliation are independent of golden experiment safety.
- Constraints: preserve historical identities and the existing approval and delivery gates.
- Reason: Existing manifest digest checks and link-refresh eligibility protect user content. Project setup uses the same deployment engine. Historical installed names still need exact diagnostics.
- Specification coverage: AC-07, AC-08, and AC-09.

## Scope

In scope: Managed upgrade and project link retirement, exact name exclusion when creating links, and matching deployment diagnostics.

Out of scope: Deleting altered or unowned user content, resetting installation journals, and modifying personal installation directories.

Target files: scripts/deploy-skills.py, scripts/link-skills.sh, scripts/check-deploy-skills.py

## Steps

1. Write focused upgrade and linking fixtures that fail against the existing engine.
2. Use existing digest rules for obsolete installed skill files and preserve companion files.
3. Retire exact same-name links within eligible project setup and refresh and keep foreign or repointed links.
4. Exclude both names from generated links and run the focused deployment suite.

## Acceptance Criteria

- Given prior manifest ownership and an installation without either retired source, upgrade removes only digest-owned skill files, keeps companions, and an unchanged retry is a no-op.
- Given resolving or dangling retired links, eligible refresh and setup retire only exact targets. Fresh setup and manual linking generate neither name and foreign objects survive.
- Given modified, unowned or unsafe global objects, upgrade preserves them and reports their exact path or the existing safety stop.

## Test Plan

- **Level:** integration
- **Scenarios:**
- Given prior manifest ownership and an installation without either retired source → upgrade removes only digest-owned skill files, keeps companions, and an unchanged retry is a no-op.
- Given resolving or dangling retired links → eligible refresh and setup retire only exact targets. Fresh setup and manual linking generate neither name and foreign objects survive.
- Given modified → unowned or unsafe global objects, upgrade preserves them and reports their exact path or the existing safety stop.
- **Edge cases:** stale evidence, replay after interruption, unavailable tools, and ineligible input.
