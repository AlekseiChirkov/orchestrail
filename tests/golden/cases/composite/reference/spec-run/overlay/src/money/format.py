"""Format monetary amounts."""


def format_amount(cents: int) -> str:
    """Format integer cents as a signed decimal with two fractional digits."""
    whole, fraction = divmod(abs(cents), 100)
    sign = "-" if cents < 0 else ""
    return f"{sign}{whole}.{fraction:02d}"
