from money import parse


def test_parse_module_is_importable() -> None:
    assert parse.__package__ == "money"


def test_parse_amount_returns_cents_and_rejects_invalid_text() -> None:
    parse_amount = getattr(parse, "parse_amount", None)
    assert callable(parse_amount)
    assert parse_amount("-0.05") == -5
    assert parse_amount("23.4") == 2340
    assert isinstance(parse_amount("0"), int)
    for invalid in ("", "1.234", "+1", "1.0f", " 1"):
        try:
            parse_amount(invalid)
        except ValueError:
            continue
        raise AssertionError(f"Accepted an invalid amount: {invalid!r}")
