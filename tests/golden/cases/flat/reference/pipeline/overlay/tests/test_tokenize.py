from textstats import tokenize


def test_tokenize_module_is_importable() -> None:
    assert tokenize.__package__ == "textstats"


def test_tokenize_casefolds_unicode_and_splits_punctuation() -> None:
    split_words = getattr(tokenize, "tokenize", None)
    assert callable(split_words)
    assert split_words("Straße, STRASSE_42!") == ["strasse", "strasse", "42"]
