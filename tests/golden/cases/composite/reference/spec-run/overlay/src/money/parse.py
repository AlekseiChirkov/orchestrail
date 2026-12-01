"""Parse monetary amounts."""

import re


def parse_amount(text: str) -> int:
    """Parse a signed decimal amount into integer cents."""
    match = re.fullmatch(r"(-?)(\d+)(?:\.(\d{1,2}))?", text)
    if match is None:
        raise ValueError(f"Invalid amount: {text!r}")

    sign, whole, fraction = match.groups()
    cents = int(whole) * 100 + int((fraction or "").ljust(2, "0"))
    return -cents if sign else cents
