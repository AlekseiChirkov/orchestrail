"""Build slugs from text."""

import re


def slugify(text: str, max_length: int | None = None) -> str:
    """Join lowercase ASCII words, with an optional length bound."""
    if max_length is not None and max_length <= 0:
        raise ValueError("max_length must be positive")

    slug = "-".join(re.findall(r"[a-z0-9]+", text.lower()))
    if max_length is None or len(slug) <= max_length:
        return slug

    boundary = slug.rfind("-", 0, max_length + 1)
    return slug[:boundary] if boundary != -1 else slug[:max_length]
