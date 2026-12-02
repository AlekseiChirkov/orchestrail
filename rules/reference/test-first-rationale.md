---
description: Explain why tests precede implementation
---

## Why the order matters

Correct tests + wrong code → the tests catch the bug.
Wrong tests + correct code → the wrong thing was built and nobody knows.

Tests written after the implementation are shaped by the code that already exists: they
document what was built, not what was required. Writing them first is what makes them a
check on the requirement rather than a description of the outcome.
