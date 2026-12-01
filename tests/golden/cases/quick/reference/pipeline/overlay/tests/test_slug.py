from slug import slugify


def test_slugify_joins_lowercase_words() -> None:
    assert slugify("  Red Fox, Jumps!  ") == "red-fox-jumps"


def test_slugify_returns_empty_for_punctuation() -> None:
    assert slugify("###") == ""


def test_slugify_preserves_default_output() -> None:
    assert slugify("  Red Fox, Jumps!  ", max_length=None) == "red-fox-jumps"


def test_slugify_preserves_complete_words_when_limited() -> None:
    assert slugify("Red Fox Jumps", max_length=7) == "red-fox"
    assert slugify("Red Fox Jumps", max_length=6) == "red"
    assert slugify("Red Fox", max_length=8) == "red-fox"


def test_slugify_shortens_an_overlong_first_word() -> None:
    assert slugify("Oranges Apples", max_length=4) == "oran"


def test_slugify_rejects_nonpositive_limits() -> None:
    for limit in (0, -1):
        try:
            slugify("Oranges", max_length=limit)
        except ValueError:
            continue
        raise AssertionError(f"Accepted a nonpositive length: {limit}")
