def test_parser_and_formatter_share_integer_cents() -> None:
    from money.format import format_amount
    from money.parse import parse_amount

    cents = parse_amount("904.27")
    assert type(cents) is int
    assert cents == 90427
    assert format_amount(cents) == "904.27"


def test_negative_amount_smaller_than_one_preserves_its_sign() -> None:
    from money.format import format_amount
    from money.parse import parse_amount

    assert parse_amount("-0.05") == -5
    assert format_amount(-5) == "-0.05"
