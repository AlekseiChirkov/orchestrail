from money import format


def test_format_module_is_importable() -> None:
    assert format.__package__ == "money"
