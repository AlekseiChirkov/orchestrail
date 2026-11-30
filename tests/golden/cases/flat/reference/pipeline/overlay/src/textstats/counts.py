"""Count words."""

from collections import Counter

from .tokenize import tokenize


def word_counts(text: str) -> dict[str, int]:
    """Count each token in the text."""
    return dict(Counter(tokenize(text)))
