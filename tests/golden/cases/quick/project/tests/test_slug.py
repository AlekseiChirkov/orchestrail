from slug import slugify


def test_slugify_joins_lowercase_words() -> None:
    assert slugify("  Red Fox, Jumps!  ") == "red-fox-jumps"


def test_slugify_returns_empty_for_punctuation() -> None:
    assert slugify("###") == ""
