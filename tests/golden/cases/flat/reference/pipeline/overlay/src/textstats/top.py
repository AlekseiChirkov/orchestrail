"""Rank words by frequency."""

from .counts import word_counts


def top_words(text: str, n: int) -> list[tuple[str, int]]:
    """Return up to n words ordered by frequency, then alphabetically."""
    if n <= 0:
        return []
    return sorted(word_counts(text).items(), key=lambda pair: (-pair[1], pair[0]))[:n]
