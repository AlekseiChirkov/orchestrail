---
status: done
completed_task: task-01-money-amounts
completed_at: 2001-01-01
---

# Money amounts

## Invariant

Share integer cents across parsing and formatting. Parsing produces a Python
integer and formatting accepts that integer directly.

## Acceptance Criteria

- **AC-01** Add `parse_amount(text) -> int` in `src/money/parse.py`. Parse
  strings matching `^-?\d+(\.\d{1,2})?$` into integer cents. Raise
  `ValueError` for invalid strings.
- **AC-02** Add `format_amount(cents: int) -> str` in `src/money/format.py`.
  Return a decimal string with precisely two fractional digits and a leading
  minus sign for negative amounts.
- **AC-03** Verify the two modules together. For every canonical amount string
  `s`, `format_amount(parse_amount(s)) == s`. Canonical strings have two
  fractional digits, an unpadded integer part, and no minus sign on zero.
