# Total page count drops the last page

With five items and a page size of two, `total_pages(5, 2)` returns two.
The partially filled third page is missing from the count.

Change only `src/pager/__init__.py` and `tests/test_pager.py`. Preserve the
existing tests and behavior of `page_slice`.

## Acceptance Criteria

- **AC-01** Use ceiling division so a partially filled page counts. Continue
  to return zero when `n == 0` and the page size is positive.
- **AC-02** Raise `ValueError` whenever `per_page <= 0`.
- **AC-03** Preserve the one-based `page_slice(items, page, per_page)` behavior,
  including a partial last page and an empty result past the end.
