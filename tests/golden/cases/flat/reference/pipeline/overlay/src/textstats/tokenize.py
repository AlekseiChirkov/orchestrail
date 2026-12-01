"""Tokenize text."""

import re


def tokenize(text: str) -> list[str]:
    """Split casefolded text into runs of letters and numbers."""
    return re.findall(r"[^\W_]+", text.casefold())
