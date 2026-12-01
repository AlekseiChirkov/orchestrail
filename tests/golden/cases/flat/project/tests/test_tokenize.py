from textstats import tokenize


def test_tokenize_module_is_importable() -> None:
    assert tokenize.__package__ == "textstats"
