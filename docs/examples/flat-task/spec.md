---
status: done
completed_task: task-01-word-statistics
completed_at: 2001-01-01
---

# Word statistics

## Acceptance Criteria

- **AC-01** Add `tokenize(text)` in `src/textstats/tokenize.py`. Return the
  result of `re.findall(r"[^\W_]+", text.casefold())`.
- **AC-02** Add `word_counts(text)` in `src/textstats/counts.py`. Use
  `tokenize` and return a dictionary from word to count.
- **AC-03** Add `top_words(text, n)` in `src/textstats/top.py`. Use the word
  counts and return at most `n` pairs of words and their counts. Sort by
  count descending, then word ascending. Return an empty list for `n <= 0`.

Change one module and its corresponding test file for each criterion.
