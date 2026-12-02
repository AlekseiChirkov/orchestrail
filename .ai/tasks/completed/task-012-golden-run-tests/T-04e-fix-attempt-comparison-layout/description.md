## Goal
Complete the documented artifact layout for accepted live attempts by publishing a private comparison directory even when the observed projection equals the reviewed expectation.

## Context
- Depends on the reviewed attempt execution, comparison, and variant switch changes.
- Independent integration replayed all five catalog pairs and two switched arms with local recording adapters. All seven attempts were accepted with comparison passed, and their expected comparison directory was missing.
- Follow the specification's experiment artifact layout and golden comparison requirements. Re-pin the source guard after the final source and test edits.
- Off-limits are expected projection writes, real providers, credentials, external network access, runtime installs, shared workflow or validator changes, and changes to frozen test methods.

## Scope
- Publish an empty comparison directory for a successful live comparison.
- Keep the existing unified diff for a mismatched or missing expected projection.
- Preserve the existing offline check output behavior.
- Touch only the comparison publisher, the standalone suite, and the two source guard pin files.

## Steps
1. Freeze a disposable accepted live replay that reproduces the missing comparison directory.
2. Publish the private directory for a successful live comparison and preserve the existing mismatch diff path.
3. Re-pin and verify the source guard, both standalone modes, and the full contract validator.
4. Re-run the independently checked runner integration scenarios after atomic review.

## Acceptance Criteria
- An accepted live reference replay exits 0 with compare passed and a real mode 0700 comparison directory that contains no diff.
- A projection mismatch still exits 1 and writes the expected unified diff in its attempt comparison directory.
- The successful standalone offline comparison output and reviewed expectation bytes are unchanged.
- The source guard and contract checks pass.

## Test Plan
- Integration test with a recording adapter. Observe the missing directory at RED and verify it after the repair.
- Reuse the existing mismatch and offline reference evidence for preservation.
- Re-run all five approved catalog replays and the enforced two-arm comparison.
