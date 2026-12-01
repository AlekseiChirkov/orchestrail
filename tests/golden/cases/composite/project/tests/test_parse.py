from money import parse


def test_parse_module_is_importable() -> None:
    assert parse.__package__ == "money"
