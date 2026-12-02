---
description: Preserve the parent task plan table and optional columns.
load: on-demand
---

## Parent plan table



```
## Subtasks

| ID   | Name | Key Steps (summary)                              | Depends On | Status       |
|------|------|--------------------------------------------------|------------|--------------|
| T-01 | ...  | create variables.tf → terraform fmt → validate   | —          | not-started  |
| T-02 | ...  | ...                                              | T-01       | not-started  |
```

`Key Steps` — short inline list (separated by `→`) of the main steps of the subtask.
Example: `create variables.tf → terraform fmt → validate outputs`.
Detailed steps live in `T-XX/description.md → ## Steps`.
