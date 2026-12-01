---
status: done
completed_task: task-01-slug-length
completed_at: 2001-01-01
---

# Limit slug length

Add the optional argument `max_length: int | None = None` to `slugify(text)`.
Change only `src/slug/__init__.py` and `tests/test_slug.py`.

## Acceptance Criteria

- **AC-01** Preserve the existing output when `max_length` is omitted or
  `None`.
- **AC-02** Preserve a slug that already fits. For a longer slug, keep the
  complete leading words by truncating at the last hyphen at or before
  `max_length`. Omit the final hyphen.
- **AC-03** If the first word alone exceeds `max_length`, truncate that word
  to `max_length` characters.
- **AC-04** Raise `ValueError` for `max_length <= 0`.
