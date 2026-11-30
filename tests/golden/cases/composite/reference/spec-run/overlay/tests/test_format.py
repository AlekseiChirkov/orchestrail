from money import format


def test_format_module_is_importable() -> None:
    assert format.__package__ == "money"


def test_format_amount_keeps_sign_and_two_fractional_digits() -> None:
    format_amount = getattr(format, "format_amount", None)
    assert callable(format_amount)
    assert format_amount(-5) == "-0.05"
    assert format_amount(2300) == "23.00"
    assert format_amount(0) == "0.00"
