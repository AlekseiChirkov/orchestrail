"""Utilities for paging through a sequence."""

from collections.abc import Sequence
from typing import TypeVar

Item = TypeVar("Item")


def total_pages(n: int, per_page: int) -> int:
    """Return the number of pages for the given item count."""
    if per_page <= 0:
        raise ValueError("per_page must be positive")
    return -(-n // per_page)


def page_slice(items: Sequence[Item], page: int, per_page: int) -> Sequence[Item]:
    """Return the requested one-based page."""
    start = (page - 1) * per_page
    return items[start:start + per_page]
