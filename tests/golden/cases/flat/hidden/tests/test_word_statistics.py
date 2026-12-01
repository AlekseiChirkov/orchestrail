def test_words_with_tied_counts_are_sorted_alphabetically() -> None:
    from textstats.top import top_words

    assert top_words("pear plum apple pear", 3) == [("pear", 2), ("apple", 1), ("plum", 1)]


def test_tokenization_uses_unicode_casefold() -> None:
    from textstats.tokenize import tokenize

    assert tokenize("Straße STRASSE") == ["strasse", "strasse"]


def test_limit_larger_than_vocabulary_returns_all_words() -> None:
    from textstats.top import top_words

    assert top_words("plum plum", 8) == [("plum", 2)]
