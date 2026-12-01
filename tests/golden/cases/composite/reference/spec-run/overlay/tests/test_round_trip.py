from money import format, parse


def test_canonical_amounts_round_trip() -> None:
    parse_amount = getattr(parse, "parse_amount", None)
    format_amount = getattr(format, "format_amount", None)
    assert callable(parse_amount)
    assert callable(format_amount)
    for amount in ("0.00", "20.01", "-1.03", "-0.05"):
        assert format_amount(parse_amount(amount)) == amount
