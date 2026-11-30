"""Build slugs from text."""

import re


def slugify(text: str) -> str:
    """Join runs of lowercase ASCII letters and digits with hyphens."""
    return "-".join(re.findall(r"[a-z0-9]+", text.lower()))
